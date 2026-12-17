from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from ticker_afterlife import research_reassignment as rr


def row(cik="42", kind="CS", venue="XNYS"):
    return {"cik": cik, "type": kind, "venue": venue}


def snapshots(return_at=None, cik="99", count=12):
    days = pd.date_range("2004-01-02", periods=count, freq="QS").strftime("%Y-%m-%d")
    result = []
    for i, day in enumerate(days):
        roster = {"ABC": row()} if i == 0 else {}
        if return_at is not None and i >= return_at:
            roster = {"ABC": row(cik)}
        result.append((day, roster))
    return result


def episode(snaps):
    return rr.build_episodes(snaps).iloc[0].to_dict()


@pytest.mark.parametrize("cik,status,label", [("99", "different_cik", 1), ("42", "same_cik", 0), ("", "unknown_return", None)])
def test_first_return_is_endpoint(cik, status, label):
    ep = episode(snapshots(return_at=3, cik=cik))
    assert ep["status"] == status
    assert ep["followup_steps"] == 2
    assert rr.known_label(ep, 8) == label
    assert rr.known_label(ep, 1) == 0


def test_unknown_first_return_cannot_skip_to_clean_return():
    snaps = snapshots(return_at=3, cik="99")
    snaps[3][1]["ABC"]["cik"] = ""
    ep = episode(snaps)
    assert ep["status"] == "unknown_return"
    data = pd.DataFrame([{**ep, "component": "c"}])
    risk = rr.risk_rows(data, snaps, "2010-01-01")
    assert risk.step.tolist() == [1]
    assert risk.outcome.tolist() == [0]


def test_competing_return_stays_terminal():
    snaps = snapshots(return_at=3, cik="42")
    snaps[5][1]["ABC"] = row("99")
    ep = episode(snaps)
    assert rr.known_label(ep, 8) == 0
    data = pd.DataFrame([{**ep, "component": "c"}])
    assert rr.risk_rows(data, snaps, "2010-01-01").outcome.tolist() == [0, 2]


def test_horizon_and_censoring_boundaries():
    assert rr.known_label(episode(snapshots(return_at=9)), 8) == 1
    assert rr.known_label(episode(snapshots(return_at=10)), 8) == 0
    assert rr.known_label(episode(snapshots(count=9)), 8) is None
    assert rr.known_label(episode(snapshots(count=10)), 8) == 0
    assert episode(snapshots(return_at=9))["event_left_date"] == snapshots()[8][0]


def test_all_instruments_count_as_presence_and_direct_switch_excluded():
    snaps = snapshots(return_at=1, cik="99")
    assert rr.build_episodes(snaps).empty
    snaps[1][1]["ABC"] = row("42", "ETF")
    assert rr.build_episodes(snaps).empty


def test_future_mutations_do_not_change_landmark_features():
    a = episode(snapshots(return_at=3, cik="99"))
    other = snapshots(return_at=7, cik="424242")
    other[7][1]["ABC"] = row("424242", "ETF", "XASE")
    b = episode(other)
    assert {f: a[f] for f in rr.FEATURES} == {f: b[f] for f in rr.FEATURES}
    assert a["log_owner_spell"] == math.log1p(1)


def test_unknown_cik_breaks_continuous_observed_owner_spell():
    snaps = snapshots()
    snaps[1][1]["ABC"] = row("")
    snaps[2][1]["ABC"] = row("42")
    ep = episode(snaps)
    assert ep["origin"] == snaps[3][0]
    assert ep["log_owner_spell"] == math.log1p(1)
    assert ep["log_prior_presence"] == math.log1p(3)


def test_one_landmark_per_vacancy_spell_not_per_absent_quarter():
    snaps = snapshots(return_at=3, cik="42")
    for i in range(6, len(snaps)):
        snaps[i][1].pop("ABC", None)
    data = rr.build_episodes(snaps)
    assert data.origin_index.tolist() == [1, 6]


def test_raw_symbols_and_identifier_validation():
    raw = pd.DataFrame([{"ticker": "ABp", "cik": "00042", "type": "PS", "primary_exchange": "XNYS"},
                        {"ticker": "ABP", "cik": "00043", "type": "CS", "primary_exchange": "XNYS"}])
    roster = rr.normalize(raw)
    assert set(roster) == {"ABp", "ABP"}
    assert roster["ABp"]["cik"] == "42"
    with pytest.raises(ValueError, match="duplicate"):
        rr.normalize(pd.concat([raw, raw.iloc[[0]]]))
    with pytest.raises(ValueError, match="Malformed"):
        rr.clean_cik("42bad")


def test_cik_ticker_closure_prevents_later_reuse_group_leakage():
    graph = rr.component_map([("2004-01-01", {"ABC": row("42"), "XYZ": row("99")}),
                              ("2004-04-01", {"ABC": row("99"), "ZZZ": row("100")})])
    assert graph["ABC"] == graph["XYZ"] == graph["C:42"] == graph["C:99"]
    data = pd.DataFrame([{"ticker": "ABC", "origin": "2010-01-01"},
                         {"ticker": "XYZ", "origin": "2015-01-01"},
                         {"ticker": "ZZZ", "origin": "2021-01-01"}])
    result = rr.assign_splits(data, graph, [])
    assert result.split.tolist() == ["train", "earlier_component", "test"]
    assert rr.assign_splits(data, graph, ["C:99"]).split.tolist()[:2] == ["reviewed_component"] * 2


def test_cutoff_cannot_use_future_outcomes():
    snaps = snapshots(return_at=4)
    ep = {**episode(snaps), "component": "c"}
    risk = rr.risk_rows(pd.DataFrame([ep]), snaps, snaps[3][0])
    assert risk.outcome.tolist() == [0, 0]
    assert risk.step.tolist() == [1, 2]


def test_competing_risk_mass_is_preserved():
    hazards = np.tile([.7, .1, .2], (8, 1))
    diff = rr.cumulative_incidence(hazards)
    same = rr.cumulative_incidence(hazards[:, [0, 2, 1]])
    np.testing.assert_allclose(diff + same + .7 ** np.arange(1, 9), np.ones(8))
    assert diff[-1] < 1 - .9 ** 8  # censoring same-return would inflate incidence
    assert np.all(np.diff(diff) >= 0)
    with pytest.raises(ValueError):
        rr.cumulative_incidence(np.ones((8, 3)))


def write_roster(path, count):
    pd.DataFrame({"ticker": [f"T{i}" for i in range(count)], "cik": [str(i + 1) for i in range(count)],
                  "type": ["CS"] * count, "primary_exchange": ["XNYS"] * count}).to_parquet(path)


@pytest.mark.parametrize("failure", ["empty", "gap", "short", "truncated"])
def test_source_gaps_cannot_create_false_departures(tmp_path, failure):
    write_roster(tmp_path / "2004-01-02.parquet", 1000)
    if failure == "gap":
        write_roster(tmp_path / "2004-07-02.parquet", 1000)
    else:
        write_roster(tmp_path / "2004-04-02.parquet", {"empty": 0, "short": 100, "truncated": 700}[failure])
    with pytest.raises(ValueError):
        rr.read_snapshots(tmp_path)


def test_portable_multinomial_hazard_on_synthetic_data():
    # Synthetic classes exercise numerical portability without any real final query.
    records = []
    for n in range(90):
        records.append({**{f: (n % 7) / 7 for f in rr.FEATURES}, "step": n % 8 + 1, "outcome": n % 3})
    data = pd.DataFrame(records)
    model, difference = rr.fit_hazard(data)
    assert model["classes"] == [0, 1, 2]
    assert difference < 1e-12
    p = rr.predict_hazard(model, data)
    np.testing.assert_allclose(p.sum(axis=1), 1)
