import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from cryptography.fernet import Fernet

from ticker_afterlife import research_unseen as unseen


def load_script(name):
    path = Path(__file__).resolve().parents[1] / "scripts" / (name + ".py")
    spec = importlib.util.spec_from_file_location(name + "_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def development_scores():
    return pd.DataFrame({"a": ["Name A"] * 12, "b": ["Name B"] * 12, "label": [1] * 6 + [0] * 6,
                         "evaluation_group": [f"unit{i}" for i in range(12)], "split": "development",
                         "p_lexical_v3": [.9, .9, .9, .8, .8, .8, .8, .7, .2, .1, .1, .1],
                         "p_raw_v2": [.9, .9, .9, .8, .8, .8, .2, .7, .2, .1, .1, .1]})


def test_finite_policy_selection_uses_development_floors_and_preserves_forced_errors():
    frame = development_scores()
    grid, policy = unseen.policy_grid(frame, frame)
    assert grid.margin.tolist() == list(unseen.MARGINS)
    assert policy["margin"] == .3 and policy["development_criterion_passed"]
    baseline, selected = unseen.measures(frame), unseen.measures(frame, policy)
    assert baseline["forced_decision_errors"] == selected["forced_decision_errors"] == 2
    assert selected["accepted_errors"] == 0 and selected["rejected_pairs"] == 2
    assert selected["positive_coverage"] == 1 and selected["negative_coverage"] == pytest.approx(4 / 6)
    assert selected["errors_or_unresolved"] == 2


def test_rejecting_all_positives_is_infeasible_even_with_zero_accepted_error():
    frame = development_scores()
    frame.loc[:5, "p_lexical_v3"] = .1
    frame.loc[:5, "p_raw_v2"] = .9
    frame.loc[6:, ["p_lexical_v3", "p_raw_v2"]] = .1
    grid, policy = unseen.policy_grid(frame, frame)
    assert not grid.feasible.any()
    assert policy["mode"] == "retain_lexical_v3" and not policy["development_criterion_passed"]
    assert unseen.measures(frame, policy)["coverage"] == 1


def test_locked_test_is_rejected_by_selection_and_unregistered_policy_fails():
    frame = development_scores()
    with pytest.raises(ValueError, match="Locked test"):
        unseen.policy_grid(frame.assign(split="locked_test"), frame)
    for policy in ({"mode": "agreement_margin", "margin": .25}, {"mode": "agreement_margin", "margin": False},
                   {"mode": "retain_lexical_v3", "margin": .1}):
        with pytest.raises(ValueError):
            unseen.accepted(frame, policy)


def test_acceptance_never_uses_ground_truth_or_endpoint_ids():
    frame = development_scores()
    policy = {"mode": "agreement_margin", "margin": .3}
    assert np.array_equal(unseen.accepted(frame, policy), unseen.accepted(frame.assign(label=1 - frame.label,
                                cik_a="999999", cik_b="888888"), policy))


def test_small_or_empty_strict_development_is_infeasible_without_rescue(monkeypatch):
    frame = development_scores()
    assert not unseen.development_feasibility(frame.iloc[:9])["eligible_for_policy_selection"]
    assert unseen.development_feasibility(frame.iloc[:10])["eligible_for_policy_selection"]
    empty = frame.iloc[:0]
    monkeypatch.setattr(unseen.ml, "predict", lambda *args: pytest.fail("Empty cohorts must not call a predictor"))
    monkeypatch.setattr(unseen.research_lexical, "predict", lambda *args: pytest.fail("Empty cohorts must not call a predictor"))
    scored = unseen.score_pairs(empty, {})
    result = unseen.measures(scored)
    assert result["pairs"] == result["accepted_errors"] == result["forced_decision_errors"] == 0
    assert np.isnan(result["accepted_error"]) and np.isnan(result["forced_f1"]) and np.isnan(result["coverage"])
    grid, policy = unseen.policy_grid(scored, frame)
    assert grid.empty and policy["selection_status"] == "infeasible_strict_primary_development"
    with pytest.raises(ValueError, match="Secondary"):
        unseen.policy_grid(frame.assign(cohort_scope="secondary_parent_linked"), frame)


def test_single_class_strata_report_errors_without_misleading_zero_f1():
    frame = development_scores().iloc[6:]
    result = unseen.measures(frame)
    assert result["positive_pairs"] == 0 and result["negative_pairs"] == 6
    assert result["forced_decision_errors"] == 2
    for key in ("forced_precision", "forced_recall", "forced_f1", "forced_auc", "forced_average_precision"):
        assert np.isnan(result[key])


def test_main_report_never_publishes_development_only_or_partial_final_summary(tmp_path, monkeypatch):
    report = load_script("evaluate")
    monkeypatch.setattr(report.config, "DATA", tmp_path)
    folder = tmp_path / "experiments/round4_unseen"
    folder.mkdir(parents=True)
    path = folder / "summary.json"
    path.write_text(json.dumps({"final_test_present": False}))
    assert report.round4_diagnostics() == []
    path.write_text(json.dumps({"final_test_present": True}))
    with pytest.raises(ValueError, match="completed unseal"):
        report.round4_diagnostics()


def test_group_resampling_keeps_connected_units_and_reports_boundary_limits():
    frame = development_scores()
    result = unseen.grouped_intervals(frame, None, repetitions=100)
    assert result["units"] == 12 and result["seed"] == 20261114
    assert result["intervals"]["coverage"]["lower"] == result["intervals"]["coverage"]["upper"] == 1
    assert "not population accuracy" in result["limitation"]
    assert unseen.grouped_intervals(frame.iloc[:3], None)["status"] == "not_estimated_fewer_than_ten_units"


def test_exclusions_are_transitive_across_aliases_and_known_legal_edges():
    prep = load_script("prepare_unseen_ml_round4")
    graph = prep.Components()
    graph.union("100", "200")
    graph.union("200", "300")
    assert graph.find("100") == graph.find("300")
    assert prep.alias_keys("Alpha Labs Inc Class A") & prep.alias_keys("Alpha Labs LLC")
    assert prep.canonical_cik("000100.0") == "100"


def cohort_fixture():
    pool = pd.DataFrame({"cik": ["100", "101", "200", "201"], "component_id": ["p100", "p101", "w200", "w201"],
                         "split": ["development"] * 4})
    frame = pd.DataFrame([{"a": "New Alpha Labs", "b": "New Beta Tech", "cik_a": "100", "cik_b": "101",
                           "component_id_a": "p100", "component_id_b": "p101", "label": 0,
                           "evaluation_group": "unit", "split": "development", "cohort_scope": "strict_primary"}])
    checks = {"pool": pool, "original_ciks": {"999"}, "original_aliases": {"core:TRAINED"}, "reserved": {"p100", "p101"}}
    return frame, checks


def test_cohort_rejects_old_alias_wrong_split_and_reserved_family_leakage():
    runner = load_script("evaluate_ml_round4")
    frame, checks = cohort_fixture()
    runner.validate_cohort(frame, "development", primary=True, **checks)
    for column, value in [("a", "Trained Inc"), ("cik_a", "999"), ("component_id_a", "wrong"),
                           ("split", "locked_test"), ("label", 1), ("b", ""), ("evaluation_group", "")]:
        corrupted = frame.copy()
        corrupted.loc[0, column] = value
        with pytest.raises(ValueError):
            runner.validate_cohort(corrupted, "development", primary=True, **checks)
    with pytest.raises(ValueError, match="reserved"):
        runner.validate_cohort(frame, "development", primary=False, **checks)
    repeated = pd.concat([frame, frame.assign(b="New Gamma Research", evaluation_group="another")])
    with pytest.raises(ValueError, match="reused"):
        runner.validate_cohort(repeated, "development", primary=True, **checks)


def test_replay_only_consumes_hash_verified_outputs_and_never_selects_or_opens_keys(tmp_path, monkeypatch):
    runner = load_script("evaluate_ml_round4")
    monkeypatch.setattr(runner, "STAGE", tmp_path)
    frame, checks = cohort_fixture()
    scores = frame.assign(p_raw_v2=.1, p_lexical_v3=.1)
    score_path = tmp_path / "development_primary_scores.parquet"
    scores.to_parquet(score_path, index=False)
    protocol_path = tmp_path / "evaluation_protocol.json"
    protocol_path.write_text(json.dumps({"protocol": {"frozen_models": {}, "limits": "test"}}))
    decision = {"protocol_sha256": runner.sha(protocol_path), "chosen_policy": {"mode": "retain_lexical_v3", "margin": None}}
    decision_path = tmp_path / "chosen_policy_decision.json"
    decision_path.write_text(json.dumps(decision))
    files = {score_path.name: runner.sha(score_path), decision_path.name: runner.sha(decision_path)}
    (tmp_path / "score_artifact_manifest.json").write_text(json.dumps({"files": files}))
    monkeypatch.setattr(runner, "frozen_inputs", lambda: ({}, {}, {}, checks))
    monkeypatch.setattr(runner, "register", lambda *args: {"frozen_models": {}})
    monkeypatch.setattr(runner.unseen, "load_models", lambda *args: {})
    monkeypatch.setattr(runner.unseen, "score_pairs", lambda *args: pytest.fail("Replay must not score inputs"))
    monkeypatch.setattr(runner.unseen, "policy_grid", lambda *args: pytest.fail("Replay must not select a policy"))
    monkeypatch.setattr(runner, "render", lambda frames, decision: None)
    runner.main(["--phase", "replay"])
    (tmp_path / "final_unseal_started.json").write_text('{}')
    with pytest.raises(ValueError, match="incomplete"):
        runner.main(["--phase", "replay"])
    (tmp_path / "final_unseal_started.json").unlink()
    score_path.write_bytes(b"corrupted")
    with pytest.raises(ValueError, match="Saved evaluation artifact changed"):
        runner.main(["--phase", "replay"])


def test_final_requires_hash_bound_root_authorization_before_unseal(tmp_path, monkeypatch):
    runner = load_script("evaluate_ml_round4")
    monkeypatch.setattr(runner, "STAGE", tmp_path)
    protocol_path = tmp_path / "evaluation_protocol.json"
    protocol_path.write_text('{}')
    (tmp_path / "chosen_policy_decision.json").write_text(json.dumps({"protocol_sha256": runner.sha(protocol_path)}))
    monkeypatch.setattr(runner, "frozen_inputs", lambda: ({}, {}, {}, {}))
    monkeypatch.setattr(runner, "register", lambda *args: {"frozen_models": {}})
    monkeypatch.setattr(runner.unseen, "load_models", lambda *args: {})
    authorization = tmp_path / "bad_authorization.json"
    authorization.write_text(json.dumps({"test_unseal_authorized": True, "decision_sha256": "wrong", "protocol_sha256": runner.sha(protocol_path)}))
    with pytest.raises(ValueError, match="authorization"):
        runner.main(["--phase", "final", "--primary-key", str(tmp_path / "unused.key"), "--authorization", str(authorization)])
    assert not (tmp_path / "final_unseal_started.json").exists()


@pytest.mark.parametrize("empty_strict", [False, True])
def test_once_only_final_scoring_then_replay_never_retunes_or_rescores(tmp_path, monkeypatch, empty_strict):
    runner = load_script("evaluate_ml_round4")
    monkeypatch.setattr(runner, "STAGE", tmp_path)
    primary_folder = tmp_path / "primary"
    primary_folder.mkdir()
    monkeypatch.setattr(runner, "PRIMARY", primary_folder)
    private = tmp_path / "private"
    private.mkdir()
    pool_rows, reserved = [], set()
    def rows(start, split, cohort):
        result = []
        for index, label in enumerate([1, 0, 0]):
            ca = str(start + index * 2)
            cb = ca if label else str(start + index * 2 + 1)
            component_a, component_b = "component" + ca, "component" + cb
            for cik, component in [(ca, component_a), (cb, component_b)]:
                pool_rows.append({"cik": cik, "component_id": component, "split": split})
                if cohort in {"primary", "secondary"}:
                    reserved.add(component)
            result.append({"a": "Same name" if label else "Confusing issuer" if index == 1 else "Different issuer", "b": "Other source name", "label": label,
                           "cik_a": ca, "cik_b": cb, "component_id_a": component_a, "component_id_b": component_b,
                           "evaluation_group": f"{cohort}_{split}_{start}_{index}", "split": split,
                           "cohort_scope": "strict_primary" if cohort == "primary" else "secondary_parent_linked" if cohort == "secondary" else "weak_probe"})
        return pd.DataFrame(result)
    primary_dev = rows(100, "development", "primary")
    weak_dev = rows(200, "development", "weak")
    primary_test = rows(300, "locked_test", "primary")
    weak_test = rows(400, "locked_test", "weak")
    secondary_dev = pd.concat([rows(500 + 20 * i, "development", "secondary") for i in range(4)], ignore_index=True)
    secondary_test = pd.concat([rows(600 + 20 * i, "locked_test", "secondary") for i in range(4)], ignore_index=True)
    if empty_strict:
        primary_dev, primary_test = primary_dev.iloc[:0], primary_test.iloc[:0]
    primary_dev.to_csv(primary_folder / "development_pairs.csv", index=False)
    secondary_dev.to_csv(primary_folder / "secondary_development_pairs.csv", index=False)
    weak_dev.to_parquet(tmp_path / "weak_development.parquet", index=False)
    p_key, w_key = Fernet.generate_key(), Fernet.generate_key()
    p_plain = json.dumps({"rows": primary_test.to_dict("records"), "secondary_rows": secondary_test.to_dict("records")}).encode()
    w_plain = weak_test.to_json(orient="records").encode()
    (primary_folder / "locked_test.fernet").write_bytes(Fernet(p_key).encrypt(p_plain))
    (tmp_path / "weak_locked_test.fernet").write_bytes(Fernet(w_key).encrypt(w_plain))
    p_key_path = tmp_path / "primary.key"
    p_key_path.write_bytes(p_key)
    (private / "weak_locked_test.key").write_bytes(w_key)
    (primary_folder / "cohort_manifest.json").write_text('{}')
    (tmp_path / "weak_probe_manifest.json").write_text('{}')
    protocol_path = tmp_path / "evaluation_protocol.json"
    protocol_path.write_text(json.dumps({"protocol": {"limits": "toy test"}}))
    import hashlib
    weak_manifest = {"locked_plaintext_sha256": hashlib.sha256(w_plain).hexdigest()}
    primary_manifest = {"locked_plaintext_sha256": hashlib.sha256(p_plain).hexdigest()}
    checks = {"pool": pd.DataFrame(pool_rows).drop_duplicates("cik"), "original_ciks": {"999"},
              "original_aliases": set(), "reserved": reserved}
    monkeypatch.setattr(runner, "frozen_inputs", lambda: ({}, weak_manifest, primary_manifest, checks))
    monkeypatch.setattr(runner, "register", lambda *args: {"frozen_models": {}})
    monkeypatch.setattr(runner.unseen, "load_models", lambda *args: {})
    score_calls, select_calls = [], []
    original_score = unseen.score_pairs
    def score(frame, models):
        if frame.empty:
            return original_score(frame, models)
        score_calls.append(frame.split.iloc[0])
        values = np.where(frame.a.isin(["Same name", "Confusing issuer"]), .9, .1)
        return frame.assign(p_raw_v2=values, p_lexical_v3=values)
    original_select = unseen.policy_grid
    def select(*args):
        select_calls.append("development")
        return original_select(*args)
    monkeypatch.setattr(runner.unseen, "score_pairs", score)
    monkeypatch.setattr(runner.unseen, "policy_grid", select)
    runner.main(["--phase", "develop"])
    decision_path = tmp_path / "chosen_policy_decision.json"
    decision_hash = runner.sha(decision_path)
    authorization = tmp_path / "authorization.json"
    authorization.write_text(json.dumps({"test_unseal_authorized": True, "decision_sha256": decision_hash,
                                         "protocol_sha256": runner.sha(protocol_path)}))
    runner.main(["--phase", "final", "--primary-key", str(p_key_path), "--authorization", str(authorization)])
    assert (tmp_path / "final_primary_adjudication.json").read_bytes() == p_plain
    expected = ["development", "locked_test", "development", "locked_test"] if empty_strict else ["development", "development", "locked_test", "locked_test", "development", "locked_test"]
    assert score_calls == expected
    assert select_calls == []  # Three strict units are insufficient; no grid selection.
    assert runner.sha(decision_path) == decision_hash
    runner.main(["--phase", "replay"])
    assert len(score_calls) == len(expected) and len(select_calls) == 0
    summary = json.loads((tmp_path / "summary.json").read_text())
    assert summary["final_test_present"]
    assert summary["final_assessment"]["status"] == "policy_experiment_infeasible_strict_development"
    assert len(summary["results"]) == 12 and len(summary["secondary_results"]) == 6
    # Root integration compares these independently written formats at1e-12.
    # Default pandas JSON precision would lose the1/3 error rate here.
    pd.testing.assert_frame_equal(pd.read_csv(tmp_path / "unseen_metrics.csv"), pd.DataFrame(summary["results"]),
                                  check_dtype=False, check_exact=False, atol=1e-12, rtol=1e-12)
    with pytest.raises(FileExistsError):
        runner.main(["--phase", "final", "--primary-key", str(p_key_path), "--authorization", str(authorization)])
    assert len(score_calls) == len(expected)
