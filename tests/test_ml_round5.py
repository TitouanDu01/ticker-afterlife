"""Synthetic only: fixed model portability, constrained selection and replay."""
from __future__ import annotations

import copy
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ticker_afterlife import research_lexical, research_precision as precision


@pytest.fixture
def runner():
    path = Path(__file__).resolve().parents[1] / "scripts/evaluate_ml_round5.py"
    spec = importlib.util.spec_from_file_location("round5_test_runner", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def training():
    records = []
    for index in range(120):
        positive = index % 2 == 0
        records.append({"a": f"Amber Regional {index} Inc", "b": f"Amber Region {index} Corp" if positive else f"Pine Market {index + 1} Trust",
                        "label": int(positive), "kind": "same_cik_former_name" if positive else "hash_random_distinct_filer",
                        "split": "training", "cohort_scope": "round5_weak_metadata", "evaluation_group": f"unit{index}",
                        "cik_a": str(index * 2), "cik_b": str(index * 2 if positive else index * 2 + 1),
                        "component_id_a": f"a{index}", "component_id_b": f"a{index}" if positive else f"b{index}"})
    return pd.DataFrame(records)


@pytest.fixture(scope="module")
def models(training):
    return precision.fit_candidates(training, "a" * 64)


def test_exact_three_models_and_fitted_portable_parity(models, training):
    fitted, diagnostics = models
    assert tuple(fitted) == precision.LEARNERS
    for learner in precision.LEARNERS:
        precision.validate_model(fitted[learner])
        assert diagnostics[learner]["portable_prediction_parity"]
        assert diagnostics[learner]["portable_max_abs_difference"] < 1e-12
        assert np.isfinite(precision.predict_matrix(fitted[learner], research_lexical.matrix(training))).all()
    assert np.array_equal(np.asarray(fitted["lr"]["mean"]), research_lexical.matrix(training).mean(axis=0))
    assert len(fitted["gb"]["trees"]) == 150 and len(fitted["et"]["trees"]) == 300


@pytest.mark.parametrize("split", ["validation", "locked_test", "development"])
def test_fit_rejects_all_other_partitions(training, split):
    bad = training.copy()
    bad.loc[0, "split"] = split
    with pytest.raises(ValueError):
        precision.fit_candidates(bad, "a" * 64)


def test_primary_and_old_final_scope_cannot_train(training):
    bad = training.copy()
    bad.loc[0, "cohort_scope"] = "strict_primary"
    with pytest.raises(ValueError):
        precision.fit_candidates(bad, "a" * 64)


def test_identifiers_are_not_features(training, models):
    changed = training.copy()
    changed.cik_a = "new_a"
    changed.cik_b = np.where(changed.label.eq(1), "new_a", "new_b")
    changed.component_id_a = "different"
    changed.component_id_b = "metadata"
    changed.evaluation_group = "group"
    again, _ = precision.fit_candidates(changed, "a" * 64)
    assert again == models[0]


@pytest.mark.parametrize("mutation", ["cycle", "shape", "nan", "unreachable", "feature", "probability", "treecount"])
def test_strict_tree_contract(models, mutation):
    model = copy.deepcopy(models[0]["et"])
    tree = model["trees"][0]
    if mutation == "cycle":
        tree["left"][0] = 0
    elif mutation == "shape":
        tree["threshold"] = tree["threshold"][:-1]
    elif mutation == "nan":
        tree["value"][0] = float("nan")
    elif mutation == "unreachable":
        for key in tree:
            tree[key].append(tree[key][-1])
    elif mutation == "feature":
        tree["feature"][0] = 38
    elif mutation == "probability":
        tree["value"][0] = 1.5
    else:
        model["trees"] = model["trees"][:-1]
    with pytest.raises(ValueError):
        precision.validate_model(model)


def test_tree_predict_casts_float32_like_sklearn(models):
    model = copy.deepcopy(models[0]["et"])
    tree = {"left": [1, -1, -1], "right": [2, -1, -1], "feature": [0, -2, -2],
            "threshold": [.50000001, -2., -2.], "value": [.5, 0., 1.]}
    model["trees"] = [copy.deepcopy(tree) for _ in range(300)]
    x = np.zeros((1, 38))
    x[0, 0] = .50000002
    assert x[0, 0] > tree["threshold"][0]
    assert np.float32(x[0, 0]) <= tree["threshold"][0]
    assert precision.predict_matrix(model, x)[0] == 0


def validation_rows(training):
    rows = training.iloc[:20].copy().reset_index(drop=True)
    rows["split"] = "validation"
    rows["label"] = [1] * 10 + [0] * 10
    rows["cik_b"] = np.where(rows.label.eq(1), rows.cik_a, rows.cik_a + "x")
    rows["p_adapted_baseline"] = [.8] * 6 + [.1] * 4 + [.8] * 4 + [.1] * 6
    for learner in precision.LEARNERS:
        rows["p_" + learner] = [.8] * 8 + [.1] * 2 + [.8] + [.1] * 9
    return rows


def test_finite_validation_selection_and_fixed_ties(training):
    rows = validation_rows(training)
    grid, decision = precision.select_candidate(rows)
    assert len(grid) == 3 * 91 and len(precision.THRESHOLDS) == 91
    assert decision["learner"] == "lr" and decision["threshold"] == .8
    assert decision["validation_recall_floor"] == .65
    assert decision["development_eligible"]
    assert grid.loc[grid.eligible, "recall"].ge(.65).all()
    assert grid.loc[grid.eligible, "fp"].lt(4).all()


def test_infeasible_validation_has_predeclared_descriptive_fallback(training):
    rows = validation_rows(training)
    rows["p_adapted_baseline"] = [.8] * 6 + [.1] * 14
    grid, decision = precision.select_candidate(rows)
    assert not grid.eligible.any()
    assert decision["learner"] == "lr" and decision["threshold"] == .5
    assert not decision["development_eligible"]


def test_recall_floor_handles_exact_integer_boundary(training):
    rows = pd.concat([validation_rows(training)] * 10, ignore_index=True)
    positive = np.flatnonzero(rows.label.to_numpy() == 1)
    negative = np.flatnonzero(rows.label.to_numpy() == 0)
    rows["p_adapted_baseline"] = .1
    rows.loc[positive[:67], "p_adapted_baseline"] = .8
    rows.loc[negative[:20], "p_adapted_baseline"] = .8
    for learner in precision.LEARNERS:
        rows["p_" + learner] = .1
        rows.loc[positive[:69], "p_" + learner] = .8
        rows.loc[negative[:19], "p_" + learner] = .8
    _, decision = precision.select_candidate(rows)
    assert decision["validation_minimum_true_positives"] == 69
    assert decision["development_eligible"]
    assert decision["threshold"] == .8


def test_final_rows_cannot_select_threshold(training):
    rows = validation_rows(training).assign(split="locked_test")
    with pytest.raises(ValueError):
        precision.select_candidate(rows)


def test_strict_final_criterion_preserves_each_requirement():
    rows = [{"method": "adapted_baseline", "fp": 20, "recall": .60, "coverage": 1.},
            {"method": "selected_candidate", "fp": 19, "recall": .60, "coverage": 1.}]
    assert precision.final_criterion(rows)["passed"]
    rows[1]["recall"] = .59
    result = precision.final_criterion(rows)
    assert result["lower_fp"] and result["absolute_recall_at_least_059"] and not result["paired_recall_noloss"] and not result["passed"]
    rows[1]["recall"], rows[1]["fp"] = .60, 20
    assert not precision.final_criterion(rows)["passed"]
    rows[1]["recall"], rows[0]["recall"], rows[1]["fp"] = .58, .57, 19
    assert not precision.final_criterion(rows)["absolute_recall_at_least_059"]
    rows[1]["recall"], rows[1]["coverage"] = .60, .9
    assert not precision.final_criterion(rows)["passed"]


def test_saved_only_replay_never_fits_selects_predicts(runner, tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "STAGE", tmp_path)
    monkeypatch.setattr(runner, "registration", lambda: {})
    monkeypatch.setattr(runner, "verify_freeze", lambda: {})
    def forbidden(*args, **kwargs):
        pytest.fail("Replay cannot train, predict or select")
    monkeypatch.setattr(precision, "fit_candidates", forbidden)
    monkeypatch.setattr(precision, "predict_matrix", forbidden)
    monkeypatch.setattr(precision, "select_candidate", forbidden)
    scores = pd.DataFrame({"label": [1, 0], "evaluation_group": ["a", "b"], "p_adapted_baseline": [.8, .7], "p_selected_candidate": [.8, .1]})
    scores.to_parquet(tmp_path / "final_scores.parquet", index=False)
    results = runner.result_rows(scores, .6)
    binding = {key: key for key in ("protocol_sha256", "candidate_freeze_sha256", "model_sha256", "cohort_manifest_sha256")}
    runner.write(tmp_path / "summary.json", {"final_test_present": True, **binding, "selected_threshold": .6, "results": results,
                 "criterion": precision.final_criterion(results)})
    runner.write(tmp_path / "artifact_manifest.json", {"artifacts": {name: runner.sha(tmp_path / name) for name in ("final_scores.parquet", "summary.json")}, "figure": {}})
    runner.write(tmp_path / "final_unseal_completed.json", {**binding, "artifact_manifest_sha256": runner.sha(tmp_path / "artifact_manifest.json")})
    runner.replay()
    (tmp_path / "summary.json").write_text("{}")
    with pytest.raises(ValueError, match="artifact changed"):
        runner.replay()


def test_once_only_marker_prevents_second_unseal(runner, tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "STAGE", tmp_path)
    monkeypatch.setattr(runner, "registration", lambda: {})
    monkeypatch.setattr(runner, "verify_freeze", lambda: {})
    for name in ("candidate_freeze.json", "evaluation_protocol.json", "chosen_model.json", "cohort_manifest.json"):
        runner.write(tmp_path / name, {})
    binding = {key: runner.sha(tmp_path / name) for key, name in [("candidate_freeze_sha256", "candidate_freeze.json"),
               ("protocol_sha256", "evaluation_protocol.json"), ("model_sha256", "chosen_model.json"), ("cohort_manifest_sha256", "cohort_manifest.json")]}
    runner.write(tmp_path / "authorization.json", {"authorized_once_only_final": True, **binding})
    runner.write(tmp_path / "final_unseal_started.json", {})
    with pytest.raises(FileExistsError):
        runner.final(tmp_path / "missing_key", tmp_path / "authorization.json")


def test_exclusion_validator_checks_all_cached_aliases(runner, tmp_path, monkeypatch):
    pool, stage = tmp_path / "pool", tmp_path / "stage"
    pool.mkdir()
    stage.mkdir()
    monkeypatch.setattr(runner, "POOL", pool)
    monkeypatch.setattr(runner, "STAGE", stage)
    pd.DataFrame([{"cik": "1", "name": "Fresh Equity Inc", "aliases_json": '["Prior Alias Corp"]', "component_id": "fresh", "split": "development"}]).to_csv(pool / "candidate_pool.csv", index=False)
    pd.DataFrame({"component_id": ["prior"]}).to_csv(stage / "excluded_components.csv", index=False)
    runner.write(stage / "excluded_alias_keys.json", sorted(runner.alias_keys("Prior Alias Corp")))
    frame = pd.DataFrame([{"a": "Fresh Equity Inc", "b": "Fresh Equity Inc", "label": 1, "cik_a": "1", "cik_b": "1", "component_id_a": "fresh", "component_id_b": "fresh",
                           "evaluation_group": "unit", "kind": "same_cik_former_name", "split": "training", "cohort_scope": "round5_weak_metadata"}])
    with pytest.raises(ValueError, match="cached alias"):
        runner.validate_new(frame, "training", {})
