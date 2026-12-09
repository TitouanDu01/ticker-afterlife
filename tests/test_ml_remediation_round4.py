"""Fixed adaptation, exclusion, portable-inference and saved-only replay checks."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ticker_afterlife import research_lexical, research_remediation as remediation


@pytest.fixture
def runner():
    path = Path(__file__).resolve().parents[1] / "scripts/evaluate_ml_remediation_round4.py"
    spec = importlib.util.spec_from_file_location("remediation_round4_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def training():
    pairs = [("Amber Holdings Corp", "Amber Co", 1), ("Pine Tech Corp", "Pine Technology Inc", 1),
             ("Zebra Energy Inc", "Zebra Resources Corp", 1), ("Polar Medical Corp", "Northstar Health Inc", 1),
             ("Amber Holdings Corp", "Delta Retail Inc", 0), ("Pine Tech Corp", "Pine Restaurant Corp", 0),
             ("Zebra Energy Inc", "Polar Medical Corp", 0), ("Alpha Capital Inc", "Alpha Capital Trust II", 0)]
    return pd.DataFrame([{"a": a, "b": b, "label": label, "split": "development",
                          "kind": "same_cik_former_name" if label else "hash_random_distinct_filer",
                          "evaluation_group": f"unit{i}", "component_id_a": f"a{i}", "component_id_b": f"b{i}"}
                         for i, (a, b, label) in enumerate(pairs)])


def test_fixed_fit_train_only_scaler_and_portable_parity(training):
    model, diagnostics = remediation.fit(training, "a" * 64)
    assert diagnostics["portable_prediction_parity"]
    assert diagnostics["portable_max_abs_difference"] < 1e-12
    assert model["training_parameters"] == remediation.PARAMETERS
    assert model["threshold"] == .5
    assert np.array_equal(np.asarray(model["mean"]), research_lexical.matrix(training).mean(axis=0))
    # Identifier/group changes cannot become model features or alter weights.
    changed = training.assign(component_id_a="unrelated", component_id_b="other", evaluation_group="group")
    second, _ = remediation.fit(changed, "a" * 64)
    assert model == second
    assert remediation.predict(model, "Alpha Capital Inc", "Alpha Capital Trust II") == research_lexical.predict(model, "Alpha Capital Inc", "Alpha Capital Trust II")


@pytest.mark.parametrize("column,value", [("split", "locked_test"), ("kind", "hard_same_ticker"),
                                          ("cohort_scope", "strict_primary"), ("cohort_scope", "secondary_parent_linked")])
def test_final_primary_secondary_and_diagnostics_cannot_train(training, column, value):
    frame = training.copy()
    frame.loc[0, column] = value
    with pytest.raises(ValueError):
        remediation.fit(frame, "a" * 64)


@pytest.mark.parametrize("change", ["shape", "nan", "scale", "version", "threshold", "training_hash", "parameters"])
def test_strict_portable_contract(training, change):
    model, _ = remediation.fit(training, "a" * 64)
    if change == "shape":
        model["coef"] = model["coef"][:-1]
    elif change == "nan":
        model["coef"][0] = float("nan")
    elif change == "scale":
        model["scale"][0] = 0
    elif change == "version":
        model["model_version"] = "lexical_v3"
    elif change == "threshold":
        model["threshold"] = .4
    elif change == "training_hash":
        model["training_sha256"] = "unbound"
    else:
        model["training_parameters"]["C"] = 2
    with pytest.raises(ValueError):
        remediation.predict(model, "Acme Inc", "Acme Corp")


def test_criterion_requires_strict_error_improvement_and_recall_floor(runner):
    rows = [{"method": "raw_v2", "errors": 5, "recall": .6}, {"method": "lexical_v3", "errors": 6, "recall": .7},
            {"method": remediation.VERSION, "errors": 4, "recall": .7}]
    assert runner.criterion(rows)["passed"]
    rows[-1]["errors"] = 5
    assert not runner.criterion(rows)["passed"]
    rows[-1]["errors"], rows[-1]["recall"] = 4, .69
    assert not runner.criterion(rows)["passed"]


def test_single_class_metrics_do_not_claim_recall_or_auc(runner):
    rows = pd.DataFrame({"label": [0, 0], "evaluation_group": ["a", "b"], "p_raw_v2": [.01, .03]})
    metrics = runner.measures(rows, "raw_v2")
    assert metrics["errors"] == 0 and metrics["recall"] is None and metrics["auc"] is None


@pytest.fixture
def fresh_paths(runner, tmp_path, monkeypatch):
    old, pool, stage = (tmp_path / name for name in ("old", "pool", "stage"))
    for path in (old, pool, stage):
        path.mkdir()
    monkeypatch.setattr(runner, "OLD", old)
    monkeypatch.setattr(runner, "POOL", pool)
    monkeypatch.setattr(runner, "STAGE", stage)
    pd.DataFrame([{"cik": "1", "name": "Prior Works Corp", "aliases_json": '["Prior Old Inc"]', "component_id": "prior", "split": "development"},
                  {"cik": "2", "name": "Fresh Equity Corp", "aliases_json": '["Fresh Old Inc"]', "component_id": "fresh", "split": "locked_test"}]).to_csv(pool / "candidate_pool.csv", index=False)
    prior = pd.DataFrame([{"cik_a": "1", "cik_b": "1", "component_id_a": "prior", "component_id_b": "prior"}])
    prior.to_parquet(old / "weak_development.parquet", index=False)
    prior.to_parquet(old / "final_weak_scores.parquet", index=False)
    pd.DataFrame({"component_id": ["reserved"]}).to_csv(old / "primary_reserved_components.csv", index=False)
    pd.DataFrame({"cik": ["900"]}).to_csv(pool / "original_benchmark_ciks.csv", index=False)
    (pool / "original_benchmark_alias_keys.json").write_text("[]")
    pd.DataFrame({"component_id": ["reserved"]}).to_csv(stage / "excluded_prior_components.csv", index=False)
    (stage / "excluded_prior_alias_keys.json").write_text("[]")
    return old, pool, stage


def fresh_row(**overrides):
    return {"a": "Fresh Equity Corp", "b": "Fresh Old Inc", "cik_a": "2", "cik_b": "2", "label": 1,
            "component_id_a": "fresh", "component_id_b": "fresh", "evaluation_group": "unit",
            "kind": "same_cik_former_name", "split": "locked_test", "cohort_scope": "fresh_weak_metadata", **overrides}


def test_fresh_rejects_prior_company_before_scoring(runner, fresh_paths):
    with pytest.raises(ValueError, match="leaked into fresh"):
        runner.validate_fresh(pd.DataFrame([fresh_row(cik_a="1", cik_b="1", component_id_a="prior", component_id_b="prior")]))


def test_fresh_checks_all_cached_aliases_not_only_pair_names(runner, fresh_paths):
    _, pool, _ = fresh_paths
    rows = pd.read_csv(pool / "candidate_pool.csv", dtype=str)
    rows.loc[1, "aliases_json"] = '["Fresh Old Inc", "Prior Old Inc"]'
    rows.to_csv(pool / "candidate_pool.csv", index=False)
    with pytest.raises(ValueError, match="cached name alias"):
        runner.validate_fresh(pd.DataFrame([fresh_row()]))


def test_fresh_component_not_reused_in_another_unit(runner, fresh_paths):
    with pytest.raises(ValueError, match="reused across"):
        runner.validate_fresh(pd.DataFrame([fresh_row(), fresh_row(evaluation_group="another")]))


def test_replay_only_reads_saved_scores_and_detects_tampering(runner, tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "STAGE", tmp_path)
    monkeypatch.setattr(runner, "verify_registration", lambda: {})
    def forbidden(*args, **kwargs):
        pytest.fail("replay must not train, infer, or decrypt")
    monkeypatch.setattr(remediation, "fit", forbidden)
    monkeypatch.setattr(remediation, "predict", forbidden)
    monkeypatch.setattr(runner.research_unseen, "score_pairs", forbidden)
    scores = pd.DataFrame({"label": [1, 0], "evaluation_group": ["a", "b"],
                           **{"p_" + name: [.7, .1] for name in runner.METHODS}})
    scores.to_parquet(tmp_path / "fresh_scores.parquet", index=False)
    results = [runner.measures(scores, method) for method in runner.METHODS]
    summary = {"final_test_present": True, "protocol_sha256": "p", "candidate_freeze_sha256": "c", "results": results,
               "criterion": runner.criterion(results)}
    runner.write(tmp_path / "summary.json", summary)
    runner.write(tmp_path / "artifact_manifest.json", {"artifacts": {name: runner.sha(tmp_path / name) for name in ("fresh_scores.parquet", "summary.json")}, "figure": {}})
    runner.write(tmp_path / "final_unseal_completed.json", {"artifact_manifest_sha256": runner.sha(tmp_path / "artifact_manifest.json"),
                 "protocol_sha256": "p", "candidate_freeze_sha256": "c"})
    runner.replay()
    (tmp_path / "summary.json").write_text(json.dumps({**summary, "final_test_present": False}))
    with pytest.raises(ValueError, match="output changed"):
        runner.replay()


def test_manifest_path_cannot_escape_stage(runner, tmp_path):
    with pytest.raises(ValueError, match="escapes"):
        runner.safe_child(tmp_path, "../private.key")


def test_once_only_marker_blocks_decryption_or_second_score(runner, tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "STAGE", tmp_path)
    monkeypatch.setattr(runner, "verify_registration", lambda: {})
    for name in (runner.MODEL, "evaluation_protocol.json", "training_diagnostics.json", "fresh_cohort_manifest.json"):
        runner.write(tmp_path / name, {})
    freeze = {"protocol_sha256": runner.sha(tmp_path / "evaluation_protocol.json"),
              "model_sha256": runner.sha(tmp_path / runner.MODEL),
              "training_diagnostics_sha256": runner.sha(tmp_path / "training_diagnostics.json")}
    runner.write(tmp_path / "candidate_freeze.json", freeze)
    authorization = {"authorized_once_only_final": True, **{key: freeze[key] for key in ("protocol_sha256", "model_sha256")},
                     "candidate_freeze_sha256": runner.sha(tmp_path / "candidate_freeze.json"),
                     "fresh_cohort_manifest_sha256": runner.sha(tmp_path / "fresh_cohort_manifest.json")}
    runner.write(tmp_path / "authorization.json", authorization)
    runner.write(tmp_path / "final_unseal_started.json", {"started": True})
    def forbidden(*args, **kwargs):
        pytest.fail("once-only marker must block all additional inference")
    monkeypatch.setattr(runner.research_unseen, "score_pairs", forbidden)
    with pytest.raises(FileExistsError):
        runner.final(tmp_path / "missing_key", tmp_path / "authorization.json")
