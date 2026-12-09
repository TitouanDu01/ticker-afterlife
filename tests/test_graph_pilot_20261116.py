"""Synthetic checks for the frozen graph pilot; no actual cohort is scored."""
from __future__ import annotations

import importlib.util
import itertools
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def runner():
    path = Path(__file__).resolve().parents[1] / "scripts/evaluate_graph_pilot_20261116.py"
    spec = importlib.util.spec_from_file_location("graph_pilot_synthetic_test_runner", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def model(runner):
    size = len(runner.ml.feature_names("baseline"))
    return {
        "schema_version": 2, "feature_set": "baseline",
        "features": runner.ml.feature_names("baseline"),
        "mean": np.linspace(.05, .15, size).tolist(),
        "scale": np.linspace(.8, 1.8, size).tolist(),
        "coef": np.linspace(-2, 2, size).tolist(),
        "intercept": -.3, "threshold": .5,
    }


def graph_fixture():
    """Two seven-record true groups with one high-confidence false bridge."""
    ids = [f"left{i}" for i in range(7)] + [f"right{i}" for i in range(7)]
    labels = ["fake issuer A"] * 7 + ["fake issuer B"] * 7
    nodes = pd.DataFrame({
        "node_id": ids, "name": ["Synthetic name " + x for x in ids],
        "weak_cik_label": labels,
        "component_id": ["family A"] * 7 + ["family B"] * 7,
    })
    rows = []
    for i, j in itertools.combinations(range(len(nodes)), 2):
        score = .8 if labels[i] == labels[j] else .99 if (i, j) == (6, 7) else .01
        rows.append((i, j, score, score))
    pairs = pd.DataFrame(rows, columns=["left_index", "right_index", "rule_score", "logistic_score"])
    return nodes, pairs


def test_name_only_vector_score_matches_saved_model_predict(runner, model):
    names = ["SYNTHETIC ALPHA INDUSTRIES INC", "SYNTHETIC ALPHA INDUSTRIES CORP",
             "SYNTHETIC OMEGA ENERGY LLC", "SYNTHETIC ALPHA HOLDINGS 2"]
    pairs = runner.score_names(names, model)
    expected_order = list(itertools.combinations(range(len(names)), 2))
    assert list(zip(pairs.left_index, pairs.right_index)) == expected_order
    expected = [runner.ml.predict(model, names[i], names[j]) for i, j in expected_order]
    np.testing.assert_allclose(pairs.logistic_score, expected, rtol=1e-14, atol=1e-15)
    assert pairs.rule_score.tolist() == [runner.name_score(names[i], names[j]) for i, j in expected_order]
    pd.testing.assert_frame_equal(pairs, runner.score_names(names, model))


@pytest.mark.parametrize("intercept,expected", [(-1000, 0), (1000, 1)])
def test_vector_score_is_finite_at_extreme_logits(runner, model, intercept, expected):
    model["coef"] = [0] * len(model["features"])
    model["intercept"] = intercept
    pairs = runner.score_names(["FAKE ONE", "FAKE TWO"], model)
    assert np.isfinite(pairs.logistic_score).all()
    assert pairs.logistic_score.iloc[0] == expected


def test_empty_and_singleton_name_inputs_have_stable_score_schema(runner, model):
    for names in ([], ["SYNTHETIC ALONE"]):
        pairs = runner.score_names(names, model)
        assert pairs.empty
        assert list(pairs) == ["left_index", "right_index", "rule_score", "logistic_score"]


def test_fixed_budget_withdrawal_measures_false_merge_and_true_link_loss(runner):
    nodes, pairs = graph_fixture()
    result, queues = runner.evaluate_saved_pairs(nodes, pairs, {"rule": .8, "logistic": .5})
    assert result["common_review_budget"] == 20
    assert result["source_label_positive_pairs"] == 42
    assert len(queues) == 2 * 3 * 20
    for scorer in ("rule", "logistic"):
        info = result["scorers"][scorer]
        assert info["before"]["fp"] == 49
        assert info["before"]["tp"] == 42
        confidence = info["review"]["confidence"]
        graph = info["review"]["bridge_confidence"]
        assert confidence["source_disagreements_found"] == 0
        assert confidence["withdrawn_true_direct_edges"] == 20
        assert graph["source_disagreements_found"] == 1
        assert graph["withdrawn_true_direct_edges"] == 19
        assert confidence["after_blind_withdrawal"]["fp"] > 0
        assert graph["after_blind_withdrawal"]["fp"] == 0
        assert graph["true_implied_pairs_lost"] > 0
        assert graph["true_implied_pairs_lost"] <= confidence["true_implied_pairs_lost"]
        assert info["registered_graph_pilot_gate"] is True
    assert result["registered_joint_graph_pilot_gate"] is True


def test_truth_changes_metrics_but_not_rank_order_or_withdrawn_edges(runner):
    nodes, pairs = graph_fixture()
    result, original = runner.evaluate_saved_pairs(nodes, pairs, {"rule": .8, "logistic": .5})
    relabelled = nodes.copy()
    relabelled["weak_cik_label"] = [f"unique fake issuer {i}" for i in range(len(nodes))]
    changed, changed_queues = runner.evaluate_saved_pairs(relabelled, pairs, {"rule": .8, "logistic": .5})
    pd.testing.assert_frame_equal(original.drop(columns="source_disagreement"),
                                  changed_queues.drop(columns="source_disagreement"))
    assert result["source_label_positive_pairs"] != changed["source_label_positive_pairs"]
    assert changed_queues.source_disagreement.all()


def test_no_accepted_edges_preserves_replayable_queue_schema(runner):
    nodes, pairs = graph_fixture()
    pairs[["rule_score", "logistic_score"]] = .01
    result, queues = runner.evaluate_saved_pairs(nodes, pairs, {"rule": .8, "logistic": .5})
    assert result["common_review_budget"] == 0
    assert result["registered_joint_graph_pilot_gate"] is False
    assert queues.empty
    assert {"left", "right", "score", "scorer", "method", "source_disagreement"}.issubset(queues.columns)
    for info in result["scorers"].values():
        assert info["before"]["tp"] == info["before"]["fp"] == 0
        assert info["before"]["fn"] == 42
        assert info["review"]["confidence"]["review_precision"] is None


@pytest.mark.parametrize("corruption", ["missing", "duplicate", "self", "nonfinite", "out_of_range"])
def test_saved_pairs_reject_incomplete_or_invalid_population(runner, corruption):
    nodes, pairs = graph_fixture()
    if corruption == "missing":
        pairs = pairs.iloc[:-1].copy()
    elif corruption == "duplicate":
        pairs.iloc[-1] = pairs.iloc[0]
    elif corruption == "self":
        pairs.loc[0, "right_index"] = pairs.loc[0, "left_index"]
    elif corruption == "nonfinite":
        pairs.loc[0, "rule_score"] = np.nan
    else:
        pairs.loc[0, "rule_score"] = 1.2
    with pytest.raises((ValueError, RuntimeError)):
        runner.evaluate_saved_pairs(nodes, pairs, {"rule": .8, "logistic": .5})


def prepare_frozen_fixture(runner, model, tmp_path, monkeypatch):
    """A temporary fake repository; never read or alter real experiment files."""
    root = tmp_path / "synthetic_repository"
    experiment = root / "data/experiments/synthetic_graph_pilot"
    (experiment / "input").mkdir(parents=True)
    model_path = root / "data/release/name_model.json"
    model_path.parent.mkdir(parents=True)
    nodes, pairs = graph_fixture()
    nodes.to_csv(experiment / "input/nodes.csv", index=False)
    runner.save_json(model_path, model)
    runner.save_json(experiment / "protocol.json", {"eligibility_counts_before_scoring": {
        "ciks": 2, "unique_cik_literal_name_nodes": 14, "multi_name_ciks": 2,
        "source_label_positive_pairs": 42, "known_family_components": 2,
    }})
    code = root / "frozen_synthetic_code.py"
    code.write_text("# synthetic frozen code\n", encoding="utf-8")
    preparation = experiment / "input/exclusion_manifest.json"
    runner.save_json(preparation, {
        "prior_experiment_and_model_hashes": {model_path.relative_to(root).as_posix(): runner.digest(model_path)},
        "source_inputs": {"synthetic_code": {"path": code.relative_to(root).as_posix(), "sha256": runner.digest(code)}},
        "input_artifacts": {"nodes.csv": runner.digest(experiment / "input/nodes.csv")},
        "integrator_protocol_sha256_at_preparation": runner.digest(experiment / "protocol.json"),
    })
    guarded = [experiment / "protocol.json", experiment / "input/nodes.csv", model_path, code, preparation]
    monkeypatch.setattr(runner, "ROOT", root)
    monkeypatch.setattr(runner, "EXPERIMENT", experiment)
    monkeypatch.setattr(runner, "frozen_paths", lambda: guarded)
    runner.freeze()
    return experiment, nodes, pairs, code


def test_freeze_rejects_repeat_registration_and_guard_detects_change(runner, model, tmp_path, monkeypatch):
    experiment, _, _, code = prepare_frozen_fixture(runner, model, tmp_path, monkeypatch)
    manifest = runner.read_json(experiment / "registered_manifest.json")
    assert manifest["new_fits"] == 0
    assert manifest["permitted_score_executions"] == 1
    runner.check_hashes(manifest["hashes"])
    with pytest.raises(RuntimeError, match="already frozen"):
        runner.freeze()
    code.write_text("# changed synthetic code\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="Frozen artifacts changed"):
        runner.check_hashes(manifest["hashes"])


def test_replay_recomputes_metrics_from_saved_scores_without_predictions(runner, model, tmp_path, monkeypatch):
    experiment, nodes, pairs, _ = prepare_frozen_fixture(runner, model, tmp_path, monkeypatch)
    result, queues = runner.evaluate_saved_pairs(nodes, pairs, {"rule": .8, "logistic": .5})
    out = experiment / "output"
    out.mkdir()
    pairs.to_parquet(out / "pair_scores.parquet", index=False)
    queues.to_csv(out / "review_queues.csv", index=False)
    runner.save_json(out / "metrics.json", result)
    runner.save_json(experiment / "execution_completed.json", {
        "registered_manifest_sha256": runner.digest(experiment / "registered_manifest.json"),
        "output_hashes": {p.relative_to(runner.ROOT).as_posix(): runner.digest(p) for p in out.iterdir()},
    })
    def prohibited(*args, **kwargs):
        raise AssertionError("Replay attempted fitting or name scoring")
    monkeypatch.setattr(runner, "score_names", prohibited)
    monkeypatch.setattr(runner.ml, "fit_and_save", prohibited)
    monkeypatch.setattr(runner.ml, "predict", prohibited)
    runner.replay()
    with (out / "pair_scores.parquet").open("ab") as handle:
        handle.write(b"synthetic corruption")
    with pytest.raises(RuntimeError, match="Frozen artifacts changed"):
        runner.replay()
