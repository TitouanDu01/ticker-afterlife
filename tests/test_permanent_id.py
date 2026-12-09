"""TAID: one stable ID per stock, kept across ticker changes, never given to another stock."""
from pathlib import Path

import pandas as pd

from ticker_afterlife.permanent_id import build_lines, label_periods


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
