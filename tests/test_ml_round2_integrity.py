"""Corrupt model/cache data must fail before it becomes a published result."""
import copy
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ticker_afterlife import ml


def script(name):
    path = Path(__file__).resolve().parents[1] / "scripts" / (name + ".py")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def portable_model():
    size = len(ml.FEATURES)
    return {"features": ml.feature_names(), "mean": [0.] * size, "scale": [1.] * size,
            "coef": [0.] * size, "intercept": 0., "threshold": .5}


@pytest.mark.parametrize("field,value", [
    ("mean", [0.]),  # NumPy would otherwise silently broadcast this.
    ("scale", [0.] * len(ml.FEATURES)),
    ("coef", [float("nan")] * len(ml.FEATURES)),
    ("intercept", float("inf")), ("threshold", 1.1),
    ("schema_version", 999), ("feature_set", ["baseline"]),
])
def test_prediction_rejects_malformed_portable_model(field, value):
    model = portable_model()
    model[field] = value
    with pytest.raises(ValueError):
        ml.predict(model, "Alpha Inc", "Alpha Incorporated")


def registered_cache():
    released = pd.DataFrame([
        {"a": f"Name {a}", "b": f"Name {b}", "cik_a": str(a + 1), "cik_b": str(b + 1),
         "label": int(a == b), "kind": "positive" if a == b else "negative"}
        for a in range(9) for b in range(9)
    ])
    released.loc[[1, 74], "kind"] = "hard_same_ticker"
    released["pair_position"] = np.arange(len(released))
    released["validation_split"] = 0
    eligible = released.kind.ne("hard_same_ticker").to_numpy()
    details = []
    for number, (train, test) in enumerate(ml.issuer_pair_folds(released, folds=5), 1):
        released.loc[test, "validation_split"] = number
        details.append({"split": number, "train_pairs": int(eligible[train].sum()),
                        "excluded_training_pairs": int((~eligible[train]).sum()), "test_pairs": len(test)})
    metadata = {"validation": {"scheme": "unordered_issuer_fold_pairs", "issuer_folds": 5,
        "random_state": 42, "feature_set": "raw_v2", "features": ml.feature_names("raw_v2"),
        "training_excluded_kinds": ["hard_same_ticker"], "input_pairs": len(released),
        "evaluated_pairs": len(released), "all_pairs_scored_once": True,
        "validation_splits": len(details), "splits": details}}
    scored = released.assign(p_rule=.5, p_logistic=.5, p_boosting=.5)
    return scored, metadata, released


def test_cache_checks_population_scores_schema_and_actual_exclusion_counts():
    experiment = script("evaluate_ml_round2")
    scored, metadata, released = registered_cache()
    experiment.verify_prediction_cache(scored, metadata, released, "raw_v2")
    for column, value in [("a", "Wrong entity"), ("label", 1), ("validation_split", 99),
                          ("p_logistic", float("nan")), ("p_boosting", 1.2)]:
        corrupted = scored.copy()
        corrupted.loc[1, column] = value
        with pytest.raises(ValueError):
            experiment.verify_prediction_cache(corrupted, metadata, released, "raw_v2")
    bad_metadata = copy.deepcopy(metadata)
    bad_metadata["validation"]["features"] = ml.feature_names("baseline")
    with pytest.raises(ValueError, match="feature/exclusion protocol"):
        experiment.verify_prediction_cache(scored, bad_metadata, released, "raw_v2")
    bad_metadata = copy.deepcopy(metadata)
    bad_metadata["validation"]["splits"][0]["excluded_training_pairs"] += 1
    with pytest.raises(ValueError, match="diagnostic training exclusion"):
        experiment.verify_prediction_cache(scored, bad_metadata, released, "raw_v2")


def test_cached_validation_amendment_cannot_hide_training_or_feature_changes(tmp_path):
    experiment = script("evaluate_ml_round2")
    registered = tmp_path / "registered.py"
    observed = tmp_path / "observed.py"
    common = "FEATURES = ['x']\ndef fit(x):\n    return x * 2\n"
    registered.write_text(common + "def predict(x):\n    return x\n")
    observed.write_text(common + "def validate_saved_model(x):\n    return x\ndef predict(x):\n    return validate_saved_model(x)\n")
    assert experiment.same_training_implementation(registered, observed)
    observed.write_text(common.replace("x * 2", "x * 3"))
    assert not experiment.same_training_implementation(registered, observed)
    observed.write_text(common.replace("['x']", "['x', 'future']"))
    assert not experiment.same_training_implementation(registered, observed)


def test_report_leads_with_paired_comparison_and_includes_legacy_once(monkeypatch):
    report = script("evaluate")
    monkeypatch.setattr(report, "round4_diagnostics", lambda: [])
    monkeypatch.setattr(report, "round3_diagnostics", lambda pairs: [])
    monkeypatch.setattr(report, "round2_diagnostics", lambda pairs: ["### Current research model", "Paired 20,591"])
    monkeypatch.setattr(report, "selective_diagnostics", lambda table: ["### Original baseline: abstention"])
    table = pd.DataFrame({"f1": [.9]}, index=["logistic"])
    table.attrs["validation"] = {"validation_splits": 15, "evaluated_pairs": 2, "input_pairs": 2,
                                  "input_positive_share": .5, "evaluation_positive_share": .5}
    text = "\n".join(report.name_matching_report(pd.DataFrame({"kind": ["positive", "negative"]}),
                       table, pd.DataFrame({"n": [2]}), {"threshold": .5}))
    assert text.index("Paired 20,591") < text.index("### Original baseline benchmark")
    assert text.count("### Current research model") == 1
    assert text.count("### Original baseline benchmark") == 1
    assert text.count("### Original baseline: abstention") == 1
    assert "may enter training" in text and "globally excludes" in text
