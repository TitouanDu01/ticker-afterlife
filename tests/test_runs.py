import pandas as pd
import pytest

from ticker_afterlife.runs import extend_runs, runs_from_snapshots


def obs(*rows):
    return pd.DataFrame([{"ticker": t, "cik": c, "name": n} for t, c, n in rows])


def test_consecutive_snapshots_make_one_run():
    snaps = {"2020-01-01": obs(("S", "101830", "Sprint")),
             "2020-02-01": obs(("S", "101830", "Sprint"))}
    runs = runs_from_snapshots("t", snaps)
    assert len(runs) == 1
    assert runs.loc[0, "first_seen"] == "2020-01-01"
    assert runs.loc[0, "last_seen"] == "2020-02-01"
    assert runs.loc[0, "n_obs"] == 2


def test_gap_starts_new_run_and_new_issuer_is_separate():
    snaps = {"2020-01-01": obs(("S", "101830", "Sprint")),
             "2020-02-01": obs(("X", "1", "Other")),
             "2020-03-01": obs(("S", "101830", "Sprint"), ("S", "1583708", "SentinelOne"))}
    runs = runs_from_snapshots("t", snaps)
    s = runs[runs.ticker == "S"].sort_values(["cik", "first_seen"])
    assert len(s) == 3                     # Sprint twice (gap), SentinelOne once


def test_leading_zeros_in_cik_are_ignored():
    snaps = {"2020-01-01": obs(("A", "0001090872", "Agilent")),
             "2020-01-02": obs(("A", "1090872", "Agilent"))}
    assert len(runs_from_snapshots("t", snaps)) == 1


def test_extend_matches_incremental_build():
    s1, s2, s3 = obs(("A", "1", "a")), obs(("A", "1", "a"), ("B", "2", "b")), obs(("B", "2", "b2"))
    full = runs_from_snapshots("t", {"d1": s1, "d2": s2, "d3": s3})
    inc = runs_from_snapshots("t", {"d1": s1})
    inc = extend_runs(inc, "d1", "d2", s2, "t")
    inc = extend_runs(inc, "d2", "d3", s3, "t")
    cols = ["ticker", "cik", "first_seen", "last_seen", "n_obs", "name"]
    key = ["ticker", "first_seen"]
    pd.testing.assert_frame_equal(
        full[cols].sort_values(key).reset_index(drop=True).astype(str),
        inc[cols].sort_values(key).reset_index(drop=True).astype(str))


def test_extend_refuses_old_dates():
    runs = runs_from_snapshots("t", {"2020-01-02": obs(("A", "1", "a"))})
    with pytest.raises(ValueError):
        extend_runs(runs, "2020-01-02", "2020-01-01", obs(("A", "1", "a")), "t")


def test_name_only_sources_split_on_name():
    snaps = {"d1": obs(("ABC", "", "Alpha Corp")), "d2": obs(("ABC", "", "Beta Inc"))}
    assert len(runs_from_snapshots("t", snaps)) == 2
