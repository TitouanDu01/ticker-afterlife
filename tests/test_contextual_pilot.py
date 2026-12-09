from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from ticker_afterlife import research_contextual as rc


def registry():
    aliases = pd.DataFrame([
        {"cik": "1", "name": "Alpha Industries Inc", "role": "current", "source_family": "SEC", "evidence": "sec/1"},
        {"cik": "1", "name": "Old Alpha Corp", "role": "former", "source_family": "SEC", "evidence": "sec/1"},
        {"cik": "2", "name": "Alpha Technology Inc", "role": "current", "source_family": "SEC", "evidence": "sec/2"},
        {"cik": "3", "name": "Very Different Energy", "role": "current", "source_family": "SEC", "evidence": "sec/3"},
    ])
    claims = pd.DataFrame([
        {"ticker": "ABC", "cik": "1", "start": "2020-01-01", "end": "2020-12-31", "venue": "XNYS", "clock": "snapshot_points", "dates": ["2020-01-01", "2020-12-31"], "source_family": "SEC", "evidence": "snap/1"},
        {"ticker": "ABC", "cik": "2", "start": "1999-01-01", "end": "1999-12-31", "venue": "XNAS", "clock": "report_year", "dates": [], "source_family": "SEC", "evidence": "tenk/2"},
    ])
    return rc.Registry(aliases, claims)


def query(**changes):
    return {"ticker": "ABC", "date": "2020-06-01", "name": "Alpha Industries Inc", "market": "NYSE", **changes}


def test_query_label_cannot_change_candidates_or_features():
    reg = registry()
    a, b = query(reference_cik="1"), query(reference_cik="999")
    assert reg.candidates(a) == reg.candidates(b)
    assert reg.evidence_features(a, "1") == reg.evidence_features(b, "1")


def test_candidate_miss_is_not_repaired_by_oracle():
    reg = registry()
    q = query(ticker="ZZZ", name="QZXQZXQZX", reference_cik="999")
    assert "999" not in reg.candidates(q)


def test_actual_snapshot_points_do_not_become_continuous_interval():
    row = registry().evidence_features(query(), "1")
    assert row["nearest_ticker_gap_days"] > 100
    assert row["nearest_ticker_gap_days"] != 0
    assert row["venue_match"]
    assert row["features"][rc.FEATURES.index("log_ticker_observations")] == pytest.approx(np.log1p(2))


def test_report_year_remains_soft_context():
    row = registry().evidence_features(query(date="1999-06-01"), "2")
    assert row["features"][rc.FEATURES.index("report_year_overlap")] == 1
    assert row["nearest_ticker_gap_days"] == 0
    assert row["venue_conflict"]


def test_names_from_other_sources_cannot_enter_catalogue():
    reg = registry()
    bad = reg.aliases.copy()
    bad.loc[0, "source_family"] = "Massive"
    with pytest.raises(ValueError, match="independent"):
        rc.Registry(bad, reg.claims)


def test_registry_only_candidate_is_a_review_hypothesis():
    row = registry().evidence_features(query(name="Very Different Energy"), "3")
    assert row["candidate_kind"] == "registry_name_hypothesis"
    assert row["nearest_ticker_gap_days"] is None
    assert row["evidence"] == ["sec/3"]


def test_snapshot_dates_survive_parquet_roundtrip(tmp_path):
    reg = registry()
    reg.claims.to_parquet(tmp_path / "claims.parquet")
    reloaded = rc.Registry(reg.aliases, pd.read_parquet(tmp_path / "claims.parquet"))
    assert reloaded.evidence_features(query(), "1")["features"] == reg.evidence_features(query(), "1")["features"]


def test_best_former_alias_can_support_name_match_without_claiming_validity():
    row = registry().evidence_features(query(name="Old Alpha Corp"), "1")
    assert row["candidate_name"] == "Old Alpha Corp"
    assert row["features"][rc.FEATURES.index("best_alias_is_former")] == 1
    assert row["name_similarity"] == 1


def test_bad_observation_clock_rejected():
    with pytest.raises(ValueError): rc.gap_days("2020-01-01", "2021-01-01", "2019-01-01")


def test_all_queries_preserved_with_misses_and_wrong_candidates():
    reg = registry()
    queries = pd.DataFrame([
        {**query(), "query_id": "q1", "group": "g1", "split": "test", "reference_cik": "1"},
        {**query(), "query_id": "q2", "group": "g2", "split": "test", "reference_cik": "999"},
        {**query(), "query_id": "q3", "group": "g3", "split": "test", "reference_cik": "999"},
    ])
    pairs = pd.DataFrame([
        {"query_id": "q1", **reg.evidence_features(query(), "1")},
        {"query_id": "q2", **reg.evidence_features(query(), "2")},
    ])
    result = rc.ranked_queries(queries, pairs, [.8, .9])
    metric = rc.metrics(result, {"accept_none": True})
    assert metric["all_queries"] == 3
    assert metric["correct"] == 1
    assert metric["wrong_assignments"] == 1
    assert metric["unassigned"] == 1
    assert metric["candidate_coverage"] == pytest.approx(1/3)
    assert metric["top1_source_agreement"] == pytest.approx(1/3)
    assert metric["source_mismatches_in_top20_assigned_reviews"] == 1
    assert result.proposed_cik.tolist() == ["1", "2", ""]
    json.dumps(result.evidence.tolist())


def test_no_policy_can_autoaccept_unsupported_name_only_matches():
    data = pd.DataFrame({"candidate_count": [3]*60, "score": [.99]*60, "margin": [.9]*60,
                         "candidate_kind": ["registry_name_hypothesis"]*60, "top1_agreement": [True]*60,
                         "group": [str(i) for i in range(60)]})
    assert rc.select_policy(data)["accept_none"]
    assert not rc.accepted_mask(data, {"accept_none": False, "min_score": .1, "min_margin": .1}).any()


def test_validation_policy_can_abstain_when_requirement_fails():
    data = pd.DataFrame({"candidate_count": [3]*60, "score": [.99]*60, "margin": [.9]*60,
                         "candidate_kind": ["ticker_and_registry"]*60, "top1_agreement": [False]*60,
                         "group": [str(i) for i in range(60)]})
    assert rc.select_policy(data)["accept_none"]
    data["top1_agreement"] = True
    assert not rc.select_policy(data)["accept_none"]


def test_portable_contextual_fit_synthetic_only():
    records = []
    reg = registry()
    for i in range(40):
        q = query(name="Alpha Industries Inc" if i % 2 == 0 else "Alpha Technology Inc")
        for owner in ["1", "2", "3"]:
            records.append({"query_id": str(i), "label": int(owner == ("1" if i % 2 == 0 else "2")), **reg.evidence_features(q, owner)})
    pairs = pd.DataFrame(records)
    model, parity = rc.fit(pairs)
    assert parity < 1e-12
    predicted = rc.predict(model, pairs)
    assert np.isfinite(predicted).all()
    assert ((predicted >= 0) & (predicted <= 1)).all()
    assert np.mean((predicted >= .5) == pairs.label.to_numpy(bool)) > .9
