import pandas as pd

from ticker_afterlife import indexes


def test_snapshots_give_spans_and_reentry_gives_two_spans():
    snaps = {"2000-01-03": {"AAA", "BBB"}, "2000-02-01": {"AAA"}, "2000-03-01": {"AAA", "BBB", "CCC"}}

    out = indexes.spans_from_snapshots(snaps, "sp500", "x")

    bbb = out[out["ticker"] == "BBB"]
    assert list(bbb["start_date"]) == ["2000-01-03", "2000-03-01"]
    assert list(bbb["end_date"]) == ["2000-01-31", ""]
    assert list(bbb["start_basis"]) == [indexes.CENSORED, indexes.EXACT]
    assert out[out["ticker"] == "CCC"]["start_date"].item() == "2000-03-01"


def test_changes_are_replayed_into_rosters():
    snaps = indexes.snapshots_from_changes("2007-01-01", {"A", "B"}, [("2007-06-01", {"B"}, {"C"})])

    assert snaps == {"2007-01-01": {"A", "B"}, "2007-06-01": {"A", "C"}}


def test_events_roll_back_from_current_roster():
    current = {"NEW": "New Co", "OLD": "Old Co"}
    events = [("2020-05-04", "NEW", "New Co", "GONE", "Gone Co"),
              ("2018-03-01", "GONE", "Gone Co", "ANCIENT", "Ancient Co")]

    out = indexes.spans_from_events(current, events, "sp400", "wikipedia", "2026-11-13").set_index("ticker")

    assert (out.loc["NEW", "start_date"], out.loc["NEW", "end_date"]) == ("2020-05-04", "")
    assert (out.loc["GONE", "start_date"], out.loc["GONE", "end_date"]) == ("2018-03-01", "2020-05-03")
    assert out.loc["OLD", "start_basis"] == indexes.CENSORED
    assert (out.loc["ANCIENT", "end_date"], out.loc["ANCIENT", "start_basis"]) == ("2018-02-28", indexes.CENSORED)


def test_added_ticker_with_missing_removal_is_not_reported_as_current():
    out = indexes.spans_from_events({}, [("2019-01-02", "LOST", "Lost Co", "", "")], "sp600", "wikipedia",
                                    "2026-11-13")

    assert out["end_basis"].item() == "unknown_removal_missing"
    assert out["end_date"].item() == "2019-01-02"


def test_attach_issuers_picks_period_overlapping_the_span_and_prefers_source_cik():
    identity = pd.DataFrame({"ticker": ["S", "S", "S"], "issuer_id": ["sears", "sprint", "other"],
                             "issuer_name": ["Sears", "Sprint", "Other"], "cik": ["1", "2", "3"],
                             "valid_from": ["1990-01-01", "2005-08-15", "2005-08-15"],
                             "valid_to": ["2005-03-24", "2020-04-01", "2020-04-01"]})
    rows = indexes.frame([
        {"index": "sp500", "source": "x", "ticker": "S", "start_date": "1996-01-02", "end_date": "2005-03-24"},
        {"index": "sp500", "source": "x", "ticker": "S", "start_date": "2005-08-15", "end_date": "2020-03-31",
         "cik": "0000000003"},
        {"index": "sp500", "source": "x", "ticker": "ZZZ", "start_date": "2001-01-01", "end_date": ""}])

    out = indexes.attach_issuers(rows, identity)

    assert list(out["issuer_id"]) == ["sears", "other", ""]
    assert list(out["issuer_basis"]) == ["ticker_date", "ticker_date_and_cik", ""]


def test_members_uses_preferred_source_for_the_date():
    table = indexes.frame([
        {"index": "sp500", "source": "fja05680", "ticker": "NEWCO", "start_date": "1996-01-02", "end_date": ""},
        {"index": "sp500", "source": "wrds_classroom", "ticker": "OLDCO", "start_date": "1957-03-04",
         "end_date": "1999-12-31"}])

    assert list(indexes.members(table, "sp500", "1998-06-01")["ticker"]) == ["NEWCO"]
    assert list(indexes.members(table, "sp500", "1960-06-01")["ticker"]) == ["OLDCO"]
    assert indexes.members(table, "sp500", "1900-01-01").empty


def test_clean_ticker_strips_footnotes_and_ignores_missing_cells():
    assert indexes.clean_ticker("BRK-B[4]") == "BRK.B"
    assert indexes.clean_ticker(float("nan")) == ""


def test_span_over_reused_ticker_is_split_at_the_later_issuer():
    identity = pd.DataFrame({"ticker": ["S", "S"], "issuer_id": ["sears", "sprint"],
                             "issuer_name": ["Sears", "Sprint"], "cik": ["1", "2"],
                             "valid_from": ["1990-01-01", "2005-08-15"], "valid_to": ["2005-03-24", "2020-04-01"]})
    rows = indexes.frame([{"index": "sp500", "source": "x", "ticker": "S", "start_date": "1996-01-02",
                           "end_date": "2013-07-08", "start_basis": indexes.CENSORED, "end_basis": indexes.EXACT}])

    out = indexes.attach_issuers(rows, identity)

    assert list(out["issuer_id"]) == ["sears", "sprint"]
    assert list(out["start_date"]) == ["1996-01-02", "2005-08-15"]
    assert list(out["end_date"]) == ["2005-08-14", "2013-07-08"]
    assert list(out["issuer_basis"]) == ["ticker_date_split"] * 2


def test_last_ticker_label_resolves_to_the_nearest_period_within_a_year():
    identity = pd.DataFrame({"ticker": ["LEHMQ", "FARQ"], "issuer_id": ["lehman", "far"],
                             "issuer_name": ["Lehman", "Far"], "cik": ["1", "2"],
                             "valid_from": ["2008-09-18", "2015-01-01"], "valid_to": ["2012-03-06", "2016-01-01"]})
    rows = indexes.frame([
        {"index": "sp500", "source": "x", "ticker": "LEHMQ", "start_date": "1996-01-02", "end_date": "2008-09-16"},
        {"index": "sp500", "source": "x", "ticker": "FARQ", "start_date": "1996-01-02", "end_date": "2001-01-01"}])

    out = indexes.attach_issuers(rows, identity).set_index("ticker")

    assert (out.loc["LEHMQ", "issuer_id"], out.loc["LEHMQ", "issuer_basis"]) == ("lehman", "ticker_nearest_period")
    assert out.loc["FARQ", "issuer_id"] == ""


def test_resolve_reports_an_undated_period_as_uncertain():
    from ticker_afterlife import api
    identity = pd.DataFrame({"ticker": ["ABCQ"], "issuer_id": ["1"], "cik": ["1"], "issuer_name": ["Abc"],
                             "valid_from": ["2010-01-01"], "valid_to": ["2010-12-31"],
                             "valid_from_min": ["2010-01-01"], "valid_to_max": ["2010-12-31"],
                             "confidence": [0.3], "identity_quality_flags": ["undated_last_ticker"]})

    out = api.resolve("ABCQ", "2010-06-01", identity)

    assert (out["status"], out["reason"]) == ("uncertain", "undated_last_ticker")
