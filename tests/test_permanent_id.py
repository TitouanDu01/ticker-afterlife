"""TAID: one stable ID per stock, kept across ticker changes, never given to another stock."""
from pathlib import Path

import pandas as pd

from ticker_afterlife.permanent_id import build_lines, label_periods, merge_same_name


def period(ticker, issuer, start, end="", nxt="", rel=""):
    return {"ticker": ticker, "issuer_id": issuer, "valid_from": start, "valid_to": end,
            "next_ticker": nxt, "relation_to_previous": rel}


def frame(*rows):
    return pd.DataFrame(list(rows))


def test_ticker_change_keeps_one_id():
    d = frame(period("FB", "1326801", "2012-05-18", "2022-06-08", nxt="META"),
              period("META", "1326801", "2022-06-09"))
    assert len(build_lines(d)) == 1


def test_reused_ticker_gets_a_new_id():
    d = frame(period("S", "319256", "1980-01-31", "2005-03-24"),
              period("S", "101830", "2005-08-15", "2020-01-02"),
              period("S", "1583708", "2021-06-30"))
    assert len(build_lines(d)) == 3


def test_two_share_classes_are_two_stocks():
    d = frame(period("GOOGL", "1652044", "2015-10-02"), period("GOOG", "1652044", "2015-10-02"))
    assert len(build_lines(d)) == 2


def test_holding_company_successor_joins_old_line():
    d = frame(period("GOOG", "1288776", "2004-08-19", "2015-10-01"),
              period("GOOG", "1652044", "2015-10-02", rel="successor"))
    lines = build_lines(d)
    assert len(lines) == 1 and [p["issuer_id"] for p in lines[0]] == ["1288776", "1652044"]


def test_registry_keeps_ids_and_never_reuses_them(tmp_path: Path):
    reg = tmp_path / "taid_registry.csv"
    d1 = frame(period("AAA", "1", "2000-01-01", "2005-01-01"), period("BBB", "2", "2001-01-01"))
    first, registry = label_periods(d1, reg, "2026-12-08")
    registry.to_csv(reg, index=False)
    # a new stock appears and the old ones get earlier history: their IDs must not move
    d2 = frame(period("ZZZ", "3", "1999-01-01"), period("AAA", "1", "1995-01-01", "2005-01-01"),
               period("BBB", "2", "2001-01-01"))
    second, registry2 = label_periods(d2, reg, "2026-12-09")
    ids1 = dict(zip(first["ticker"], first["taid"]))
    ids2 = dict(zip(second["ticker"], second["taid"]))
    assert ids2["AAA"] == ids1["AAA"] and ids2["BBB"] == ids1["BBB"]
    assert ids2["ZZZ"] not in ids1.values()
    assert registry2["taid"].is_unique


def test_successor_without_type_inherits_stock_class():
    from ticker_afterlife.scope import inherit_successor_class
    d = pd.DataFrame({"ticker": ["NAVI", "NAVI"], "valid_from": ["2014-05-01", "2026-11-02"],
                      "relation_to_previous": ["", "successor"]})
    assert inherit_successor_class(d, ["common_stock", "unknown"]) == ["common_stock", "common_stock"]


def named(ticker, issuer, name, start, end=""):
    return {**period(ticker, issuer, start, end), "issuer_name": name}


def test_same_company_under_a_new_sec_number_keeps_one_id():
    d = frame(named("KRFT", "1545158", "KRAFT FOODS GROUP INC", "2012-10-02", "2013-03-01"),
              named("KRFT", "9999999", "Kraft Foods Group, Inc.", "2013-03-04", "2015-07-02"))
    assert len(merge_same_name(build_lines(d))) == 1


def test_another_company_with_a_close_name_or_a_long_gap_stays_apart():
    numbered = frame(named("CCIV", "1", "CHURCHILL CAPITAL CORP IV", "2020-09-18", "2021-07-23"),
                     named("CCIV", "2", "CHURCHILL CAPITAL CORP VII", "2021-07-26"))
    late = frame(named("ABCD", "1", "ALPHA MINING CORP", "2001-01-02", "2005-01-03"),
                 named("ABCD", "2", "ALPHA MINING CORP", "2012-01-03"))
    assert len(merge_same_name(build_lines(numbered))) == 2
    assert len(merge_same_name(build_lines(late))) == 2


def test_id_that_disappears_is_retired_not_deleted(tmp_path: Path):
    reg = tmp_path / "taid_registry.csv"
    _, first = label_periods(frame(period("AAA", "1", "2000-01-03", "2005-01-03"), period("BBB", "2", "2001-01-02")), reg, "2026-12-08")
    first.to_csv(reg, index=False)
    _, second = label_periods(frame(period("BBB", "2", "2001-01-02")), reg, "2026-12-09")
    status = dict(zip(second["taid"], second["status"]))
    assert len(second) == 2 and sorted(status.values()) == ["active", "retired"]


def test_two_share_classes_that_start_together_are_two_stocks():
    assert len(build_lines(frame(period("LILAV", "1", "2018-01-02", "2018-01-02"), period("LILKV", "1", "2018-01-02", "2018-01-02")))) == 2


def test_hand_decision_joins_only_the_parts_that_follow_each_other():
    old = period("MRK", "64978", "1980-01-31", "2010-01-03")
    buyer = [period("SGP", "310158", "1971-01-18", "2009-11-03"), period("MRK", "310158", "2010-01-04")]
    lines = merge_same_name([[old], buyer], {("MRK", "64978", "310158"): True})
    assert sorted([p["ticker"] for p in line] for line in lines) == [["MRK", "MRK"], ["SGP"]]


def test_no_period_is_lost_when_several_stocks_are_split():
    lines, decisions = [], {}
    for n in range(4):
        t, u = f"AA{n}", f"BB{n}"
        lines += [[period(t, f"1{n}", "1990-01-02", "2000-01-03")],
                  [period(u, f"2{n}", "1995-01-03", "1999-12-31"), period(t, f"2{n}", "2000-01-04", "2010-01-04")],
                  [period(t, f"3{n}", "2010-01-05", "2012-01-04")]]
        decisions |= {(t, f"1{n}", f"2{n}"): True, (t, f"3{n}", f"2{n}"): True}
    merged = merge_same_name(lines, decisions)
    assert sum(len(line) for line in merged) == 16
    assert sorted(len(line) for line in merged) == [1, 1, 1, 1, 3, 3, 3, 3]
