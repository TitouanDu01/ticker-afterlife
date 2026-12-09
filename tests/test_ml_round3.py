import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from ticker_afterlife import ml, research_lexical as lexical


def load_runner():
    path = Path(__file__).resolve().parents[1] / "scripts/evaluate_ml_round3.py"
    spec = importlib.util.spec_from_file_location("evaluate_ml_round3", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_qgram_and_token_bags_preserve_multiplicity_and_empty_names_add_no_evidence():
    assert lexical._dice(lexical._grams("AAA", 2), lexical._grams("AA", 2)) == pytest.approx(2 / 3)
    values = dict(zip(lexical.EXTRA_FEATURES, lexical.extra_features("Example Example Labs", "Example Labs")))
    assert values["raw_token_bag_dice"] == pytest.approx(4 / 5)
    assert values["raw_token_bag_containment"] == 1
    assert lexical.extra_features("", "") == [0.] * len(lexical.EXTRA_FEATURES)
    assert lexical.extra_features("", "Different Inc") == [0.] * len(lexical.EXTRA_FEATURES)


def test_initialism_is_symmetric_stateless_comparison_not_identity_override():
    for a, b in [("IBM Inc", "International Business Machines"), ("Alpha Beta LLC", "Another Bank Inc")]:
        values = lexical.extra_features(a, b)
        assert values == lexical.extra_features(b, a)
        assert len(values) == 10
        assert np.isfinite(values).all() and np.logical_and(np.asarray(values) >= 0, np.asarray(values) <= 1).all()
    abbreviated = dict(zip(lexical.EXTRA_FEATURES, lexical.extra_features("IBM Inc", "International Business Machines")))
    assert abbreviated["core_initialism_name_match"] == 1
    collision = dict(zip(lexical.EXTRA_FEATURES, lexical.extra_features("Alpha Beta LLC", "Another Bank Inc")))
    assert collision["core_initials_equal"] == 1
    assert lexical.features("Example 12 Inc", "Example 34 LLC")[:28] == ml.pair_features("Example 12 Inc", "Example 34 LLC", "raw_v2")
    # The extractor has no labels, fitted vocabulary, CIKs, tickers or corpus input.
    assert len(lexical.feature_names()) == 38


def dense_pairs():
    frame = pd.DataFrame([
        {"a": f"Issuer {a}", "b": f"Issuer {b}", "label": int(a == b),
         "kind": "positive" if a == b else "negative", "cik_a": str(a + 1), "cik_b": str(b + 1)}
        for a in range(9) for b in range(9)
    ])
    frame.loc[[1, 74], "kind"] = "hard_same_ticker"
    return frame


def test_both_learners_exclude_all_diagnostics_and_both_endpoint_issuers(monkeypatch):
    pairs = dense_pairs()
    training = []
    monkeypatch.setattr(lexical, "matrix", lambda rows: np.column_stack(
        [np.arange(len(rows)), np.zeros((len(rows), len(lexical.feature_names()) - 1))]))
    class IdentityScaler:
        def fit(self, x):
            return self
        def transform(self, x):
            return x
    class Model:
        def __init__(self, **kwargs):
            pass
        def fit(self, x, y):
            training.append(set(x[:, 0].astype(int)))
            return self
        def predict_proba(self, x):
            return np.tile([.4, .6], (len(x), 1))
    monkeypatch.setattr(lexical, "StandardScaler", IdentityScaler)
    monkeypatch.setattr(lexical, "LogisticRegression", Model)
    monkeypatch.setattr(lexical, "HistGradientBoostingClassifier", Model)
    scored, metadata = lexical.evaluate(pairs, folds=5)
    assert len(training) == 30
    assert all(not ({1, 74} & rows) for rows in training)
    for number, (_, test) in enumerate(ml.issuer_pair_folds(pairs, folds=5)):
        for rows in training[2 * number:2 * number + 2]:
            train_entities = set(pairs.iloc[list(rows)].cik_a) | set(pairs.iloc[list(rows)].cik_b)
            test_entities = set(pairs.iloc[test].cik_a) | set(pairs.iloc[test].cik_b)
            assert train_entities.isdisjoint(test_entities)
        assert scored.iloc[test].validation_split.eq(number + 1).all()
    assert metadata["all_pairs_scored_once"] and scored.pair_position.is_unique


def test_portable_model_prediction_matches_sklearn_and_rejects_diagnostics(tmp_path):
    pairs = pd.DataFrame({"a": ["Alpha Labs Inc", "Beta Tech LLC", "Alpha Labs Inc", "Beta Tech LLC"],
                          "b": ["Alpha Labs Incorporated", "Beta Tech LLC", "Gamma Products", "Delta Chemicals"],
                          "label": [1, 1, 0, 0], "kind": ["positive", "positive", "random", "random"]})
    target = tmp_path / "lexical.json"
    stored = lexical.fit_and_save(pairs, target, {"role": "experimental"})
    x = lexical.matrix(pairs)
    scaler = StandardScaler().fit(x)
    fitted = LogisticRegression(max_iter=2000).fit(scaler.transform(x), pairs.label)
    for row, expected in zip(pairs.itertuples(index=False), fitted.predict_proba(scaler.transform(x))[:, 1]):
        assert lexical.predict(json.loads(target.read_text()), row.a, row.b) == pytest.approx(expected, abs=1e-12)
    pairs.loc[0, "kind"] = "hard_same_ticker"
    with pytest.raises(ValueError, match="never enter"):
        lexical.fit_and_save(pairs, target, {})
    for field, value in [("schema_version", True), ("features", ml.feature_names("raw_v2")),
                         ("mean", [0.]), ("scale", [0.] * 38), ("coef", [float("nan")] * 38),
                         ("intercept", float("inf")), ("threshold", 1.2)]:
        malformed = dict(stored, **{field: value})
        with pytest.raises(ValueError):
            lexical.predict(malformed, "Alpha", "Beta")


def test_promotion_uses_both_primary_criteria_and_never_posthoc_outcomes():
    runner = load_runner()
    rows = []
    for feature_set in ("raw_v2", "lexical_v3"):
        for model in ("logistic", "boosting"):
            rows.append({"scope": "primary_nonhard", "feature_set": feature_set, "model": model,
                         "f1": .9 if feature_set == "raw_v2" else .91,
                         "errors": 100 if feature_set == "raw_v2" else (101 if model == "logistic" else 99)})
            rows.append({"scope": "posthoc_hard_same_ticker", "feature_set": feature_set, "model": model,
                         "f1": .99, "errors": 0})
    assert runner.decisions(pd.DataFrame(rows)) == {"logistic": False, "boosting": True}


def test_candidate_cache_cannot_switch_feature_schema_or_pair_labels():
    runner = load_runner()
    pairs = dense_pairs()
    pairs["pair_position"] = np.arange(len(pairs))
    pairs["validation_split"] = -1
    eligible = pairs.kind.ne("hard_same_ticker").to_numpy()
    details = []
    for number, (train, test) in enumerate(ml.issuer_pair_folds(pairs, folds=5), 1):
        pairs.loc[test, "validation_split"] = number
        details.append({"split": number, "train_pairs": int(eligible[train].sum()), "test_pairs": len(test),
                        "excluded_training_pairs": int((~eligible[train]).sum())})
    candidate = pairs.assign(p_rule=.5, p_logistic=.5, p_boosting=.5)
    metadata = {"scheme": "unordered_issuer_fold_pairs", "issuer_folds": 5, "random_state": 42,
                "feature_set": lexical.VERSION, "features": lexical.feature_names(), "splits": details,
                "validation_splits": len(details), "all_pairs_scored_once": True,
                "training_excluded_kinds": ["hard_same_ticker"], "input_pairs": len(pairs), "evaluated_pairs": len(pairs)}
    runner.verify_candidate(candidate, metadata, pairs)
    with pytest.raises(ValueError, match="schema"):
        runner.verify_candidate(candidate, dict(metadata, features=ml.feature_names("raw_v2")), pairs)
    candidate.loc[1, "label"] = 1
    with pytest.raises(ValueError, match="pair values"):
        runner.verify_candidate(candidate, metadata, pairs)


def test_main_report_orders_latest_experiment_before_previous_round_and_legacy(monkeypatch):
    path = Path(__file__).resolve().parents[1] / "scripts/evaluate.py"
    spec = importlib.util.spec_from_file_location("evaluate_round3_report", path)
    report = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(report)
    monkeypatch.setattr(report, "round4_diagnostics", lambda: [])
    monkeypatch.setattr(report, "round3_diagnostics", lambda pairs: ["LATEST_LEXICAL_EXPERIMENT"])
    monkeypatch.setattr(report, "round2_diagnostics", lambda pairs: ["PRIOR_RAW_EXPERIMENT"])
    monkeypatch.setattr(report, "selective_diagnostics", lambda table: ["ORIGINAL_SELECTIVE_DIAGNOSTICS"])
    table = pd.DataFrame({"f1": [.9]}, index=["logistic"])
    table.attrs["validation"] = {"validation_splits": 15, "evaluated_pairs": 2, "input_pairs": 2,
                                  "input_positive_share": .5, "evaluation_positive_share": .5}
    text = "\n".join(report.name_matching_report(pd.DataFrame({"kind": ["positive", "negative"]}),
                       table, pd.DataFrame({"n": [2]}), {"threshold": .5}))
    assert text.index("LATEST_LEXICAL_EXPERIMENT") < text.index("PRIOR_RAW_EXPERIMENT") < text.index("### Original baseline benchmark")
    assert text.count("LATEST_LEXICAL_EXPERIMENT") == text.count("ORIGINAL_SELECTIVE_DIAGNOSTICS") == 1
