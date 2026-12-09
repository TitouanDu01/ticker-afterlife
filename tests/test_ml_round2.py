import json

import numpy as np
import pandas as pd
import pytest

from ticker_afterlife import ml


def extended(a, b):
    return dict(zip(ml.RAW_FEATURES, ml.raw_comparison_features(a, b)))


def test_original_numeric_disagreement_survives_lossy_legacy_normalization():
    # Protect backward compatibility: old model coefficients still receive the
    # old vector. A versioned new representation recovers original digits.
    legacy = dict(zip(ml.FEATURES, ml.features("Example 12 Inc", "Example 34 Inc")))
    assert legacy["digits_mismatch"] == 0
    raw = extended("Example 12 Inc", "Example 34 Inc")
    assert raw["original_digits_mismatch"] == 1
    assert raw["original_digit_jaccard"] == 0
    assert raw["digits_both_present"] == 1


def test_form_aliases_and_class_markers_are_comparisons_not_labels():
    assert extended("Example Inc", "Example Incorporated")["legal_form_disjoint"] == 0
    assert extended("Example Inc", "Example LLC")["legal_form_disjoint"] == 1
    assert extended("Example N.V.", "Example NV")["legal_form_disjoint"] == 0
    assert extended("Example Class A Common Stock", "Example Class B Common Stock")["share_class_disjoint"] == 1
    assert extended("Example Ltd /CA", "Example Ltd /US")["slash_tag_disjoint"] == 1
    assert extended("Example Ltd", "Example")["legal_forms_both_present"] == 0
    # Nothing in this extractor forces a label or assigns a real jurisdiction.
    assert len(ml.pair_features("Example Inc", "Example LLC", "raw_v2")) == len(ml.FEATURES + ml.RAW_FEATURES)


def test_raw_comparisons_are_symmetric_and_schema_is_explicit():
    a, b = "Old Example 12 Inc Class A /CA", "Example 34 LLC Class B /US"
    assert ml.raw_comparison_features(a, b) == ml.raw_comparison_features(b, a)
    assert np.isfinite(ml.raw_comparison_features(a, b)).all()
    with pytest.raises(ValueError, match="Unknown feature set"):
        ml.pair_features(a, b, "unregistered")


def test_diagnostic_pairs_never_enter_any_training_fit_and_test_folds_stay_paired(monkeypatch):
    pairs = pd.DataFrame([
        {"a": str(a * 9 + b), "b": "name", "cik_a": str(a + 1), "cik_b": str(b + 1),
         "label": int(a == b), "kind": "positive" if a == b else "negative"}
        for a in range(9) for b in range(9)
    ])
    diagnostic = {1, 2, 74}
    pairs.loc[list(diagnostic), "kind"] = "hard_same_ticker"
    monkeypatch.setattr(ml, "pair_features", lambda a, b, feature_set: [float(a)] + [0.] * (len(ml.feature_names(feature_set)) - 1))
    trained = []

    class LR:
        def __init__(self, **kwargs):
            pass
        def fit(self, x, y):
            return self
        def predict_proba(self, x):
            return np.tile([.4, .6], (len(x), 1))

    class GB(LR):
        def fit(self, x, y):
            trained.append(set(x[:, 0].astype(int)))
            return self

    monkeypatch.setattr(ml, "LogisticRegression", LR)
    monkeypatch.setattr(ml, "HistGradientBoostingClassifier", GB)
    predictions = []
    for feature_set in ("baseline", "raw_v2"):
        table, _ = ml.evaluate(pairs, folds=3, feature_set=feature_set,
                               exclude_kinds_from_training=("hard_same_ticker",))
        predictions.append(table.attrs["predictions"])
        metadata = table.attrs["validation"]
        assert metadata["all_pairs_scored_once"]
        assert metadata["training_excluded_kinds"] == ["hard_same_ticker"]
        assert sum(s["excluded_training_pairs"] for s in metadata["splits"]) > 0
    assert all(train.isdisjoint(diagnostic) for train in trained)
    pd.testing.assert_frame_equal(predictions[0][["pair_position", "validation_split"]],
                                  predictions[1][["pair_position", "validation_split"]])


def test_versioned_saved_model_roundtrip_and_legacy_json_support(tmp_path):
    pairs = pd.DataFrame({"a": ["Alpha 1 Inc", "Beta 2 LLC", "Alpha 1 Inc", "Beta 2 LLC"],
                          "b": ["Alpha 1 Incorporated", "Beta 2 LLC", "Gamma 9 Corp", "Delta 8 Ltd"],
                          "label": [1, 1, 0, 0]})
    for feature_set in ("baseline", "raw_v2"):
        target = tmp_path / (feature_set + ".json")
        fitted = ml.fit_and_save(pairs, .5, feature_set=feature_set, output_path=target)
        stored = json.loads(target.read_text())
        assert stored["features"] == ml.feature_names(feature_set)
        assert ml.predict(stored, "Alpha 1 Inc", "Alpha 1 Incorporated") == ml.predict(fitted, "Alpha 1 Inc", "Alpha 1 Incorporated")
        if feature_set == "baseline":
            legacy = {k: v for k, v in stored.items() if k not in ("schema_version", "feature_set")}
            assert ml.predict(legacy, "Alpha 1 Inc", "Beta 2 LLC") == ml.predict(stored, "Alpha 1 Inc", "Beta 2 LLC")
    stored["feature_set"] = "baseline"
    with pytest.raises(ValueError, match="feature schema"):
        ml.predict(stored, "A", "B")
