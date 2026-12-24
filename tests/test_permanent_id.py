"""TAID: one stable ID per stock, kept across ticker changes, never given to another stock."""
from pathlib import Path

import pandas as pd
import pytest

from ticker_afterlife.permanent_id import _share_class, assign, build_lines, label_periods, load_registry, merge_same_name


def period(ticker, issuer, start, end="", nxt="", rel=""):
    return {"ticker": ticker, "issuer_id": issuer, "valid_from": start, "valid_to": end,
            "next_ticker": nxt, "relation_to_previous": rel}


def frame(*rows):
    return pd.DataFrame(list(rows))


def number(taid, *periods, status="active", replaced_by=""):
    """A row of the registry: a number and the periods of its stock."""
    return {"taid": taid, "issuer_id": periods[-1]["issuer_id"], "first_ticker": periods[0]["ticker"], "first_valid_from": periods[0]["valid_from"],
            "tickers": "|".join(sorted({p["ticker"] for p in periods})), "status": status, "replaced_by": replaced_by,
            "periods": "|".join(f"{p['ticker']} {p['valid_from']}..{p['valid_to']} {p['issuer_id']}" for p in periods)}


def run_days(registry, days):
    """The numbers on several days in a row, each with the registry of the day before. A new company is listed every day."""
    out = []
    for k, (today, rows) in enumerate(days):
        labelled, after = label_periods(frame(*rows, period(f"NEW{k}", str(100 + k), today)), registry, today)
        after.to_csv(registry, index=False)
        labelled = labelled[~labelled["ticker"].str.startswith("NEW")]
        out.append(dict(zip(labelled["valid_from"], labelled["taid"])))
    return out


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


def test_successor_found_to_be_another_stock_by_hand_stays_apart():
    d = frame(period("PKY", "729237", "1999-01-01", "2017-01-01"), period("PKY", "1677761", "2017-01-02", "2017-10-11", rel="successor"))
    assert len(build_lines(d)) == 1
    assert len(build_lines(d, {("PKY", "729237", "1677761"): False})) == 2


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


def test_stocks_joined_for_one_day_get_their_own_ids_back(tmp_path: Path):
    """Converted Organics (COIN) and Finjan (FNJN), one SEC number: one line on 24 December, two lines before and after."""
    reg = tmp_path / "taid_registry.csv"
    coin, fnjn = period("COIN", "1", "2007-02-13", "2011-07-06"), period("FNJN", "1", "2014-07-02", "2020-07-23")
    ids = []
    for day, rows in (("2026-12-22", [fnjn]), ("2026-12-23", [coin, fnjn]), ("2026-12-24", [{**coin, "next_ticker": "FNJN"}, fnjn]), ("2026-12-25", [coin, fnjn])):
        labelled, registry = label_periods(frame(*rows), reg, day)
        registry.to_csv(reg, index=False)
        ids.append(dict(zip(labelled["ticker"], labelled["taid"])))
    assert ids[2]["COIN"] == ids[2]["FNJN"]
    assert ids[3] == ids[1] and len(registry) == 2


def test_a_new_ticker_continues_the_line_of_its_share_class():
    d = frame(period("LINTA", "1", "2006-07-03", "2014-10-06"), period("LINTB", "1", "2006-07-03", "2014-10-06"),
              period("QVCA", "1", "2014-10-07", "2018-03-09"), {**period("QVCB", "1", "2014-10-13", "2018-03-08"), "issuer_name": "Liberty Interactive Series B"},
              )
    d.loc[d["ticker"].eq("QVCA"), "issuer_name"] = "Liberty Interactive Corporation QVC Group Common Stock, Series A"
    assert sorted([p["ticker"] for p in line] for line in build_lines(d)) == [["LINTA", "QVCA"], ["LINTB", "QVCB"]]


def test_line_that_names_the_new_ticker_comes_before_a_sister_line_that_ended_later():
    d = frame({**named("QVCB", "1355096", "QVC Group Series B", "2014-10-13", "2018-03-08"), "next_ticker": "QRTEB"},
              named("LVNTB", "1355096", "Liberty Ventures Series B", "2012-08-15", "2018-03-09"),
              named("QRTEB", "1355096", "Qurate Retail Series B", "2018-03-16"))
    assert sorted([p["ticker"] for p in line] for line in build_lines(d)) == [["LVNTB"], ["QVCB", "QRTEB"]]


def test_letter_of_the_share_class():
    named = {"HUB.B": "HUBBELL INC", "LINTA": "", "LMCK": "Liberty Media Corporation Series C", "TRY": "TRIARC COMPANIES INC CL-A", "SVM": "XYZ SERV INC", "MSFT": "MICROSOFT CORP"}
    assert [_share_class({"ticker": t, "issuer_name": n}) for t, n in named.items()] == ["B", "A", "C", "A", "", ""]
    assert [_share_class({"ticker": t}, {"DZA", "DZB", "WLY", "WLYB", "FWWB"}) for t in ("DZA", "DZB", "WLY", "WLYB", "FWWB")] == ["A", "B", "", "B", ""]


def test_plain_symbol_goes_on_from_the_plain_one_or_from_class_a():
    d = frame(period("NYLD", "1", "2013-07-17", "2018-09-14"), period("NYLD.A", "1", "2015-05-15", "2018-09-14"),
              period("CWEN", "1", "2018-09-17"), period("CWEN.A", "1", "2018-09-17"),
              period("JW.A", "2", "1995-09-11", "2022-03-31", nxt="WLYB"), period("JW.B", "2", "1995-09-11", "2022-03-31", nxt="WLY"),
              period("WLY", "2", "2022-04-01"), period("WLYB", "2", "2022-04-01"))
    assert sorted([p["ticker"] for p in line] for line in build_lines(d)) == [["JW.A", "WLY"], ["JW.B", "WLYB"], ["NYLD", "CWEN"], ["NYLD.A", "CWEN.A"]]


def test_class_a_never_goes_on_from_class_b():
    d = frame({**named("LMCB", "1", "Liberty Media Corporation Series B", "2012-07-21", "2016-04-15"), "next_ticker": "BATRA"},
              period("BATRA", "1", "2016-04-18"), period("LSXMB", "1", "2016-04-19"))
    assert sorted([p["ticker"] for p in line] for line in build_lines(d)) == [["BATRA"], ["LMCB", "LSXMB"]]


def test_symbol_change_written_by_hand_comes_first():
    d = frame(period("GCS", "43196", "1995-06-30", "2001-12-31", "GTN.A"), period("GCS.B", "43196", "1996-01-01", "2001-12-31", "GTN"),
              period("GTN", "43196", "2002-07-01"), period("GTN.A", "43196", "2002-12-13"))
    by_hand = {("43196", "GCS.B"): "GTN", ("43196", "GCS"): "GTN.A"}
    assert sorted([p["ticker"] for p in line] for line in build_lines(d, None, by_hand)) == [["GCS", "GTN.A"], ["GCS.B", "GTN"]]


def test_symbol_change_written_by_hand_wins_over_a_line_that_ended_later():
    d = frame(period("OLD", "1", "2000-01-03", "2010-01-04", "NEW"), period("BAR", "1", "2000-01-03", "2010-01-05"), period("NEW", "1", "2010-01-08"))
    assert [[p["ticker"] for p in line] for line in build_lines(d, None, {("1", "OLD"): "NEW"})] == [["BAR"], ["OLD", "NEW"]]


def test_symbol_given_to_a_new_class_of_the_same_company_starts_a_new_line():
    """The class A goes from UA to UAA and the class C from UA.C to UA, then, for the test, to UAX. At Google the class C is new, and later the company number changes."""
    armour = frame(period("UA", "1", "2007-01-02", "2016-12-06", "UAA"), period("UA.C", "1", "2016-04-08", "2016-12-06", "UA"), period("UA", "1", "2016-12-07", "2027-01-04", "UAX"),
                   period("UAA", "1", "2016-12-07"), period("UAX", "1", "2027-01-05"))
    google = frame(period("GOOG", "1", "2004-08-19", "2014-04-02", "GOOGL"), period("GOOG", "1", "2014-04-03", "2015-10-01"), period("GOOGL", "1", "2014-04-03", "2015-10-01"),
                   period("GOOG", "2", "2015-10-02", rel="successor"), period("GOOGL", "2", "2015-10-02", rel="successor"))
    changes = {("1", "UA"): "UAA", ("1", "UA.C"): "UA", ("1", "GOOG"): "GOOGL"}
    assert [[p["ticker"] for p in line] for line in build_lines(armour, None, changes)] == [["UA", "UAA"], ["UA.C", "UA", "UAX"]]
    assert [[p["ticker"] for p in line] for line in build_lines(google, None, changes)] == [["GOOG", "GOOGL", "GOOGL"], ["GOOG", "GOOG"]]


def test_symbol_of_today_keeps_its_number_when_two_classes_were_crossed(tmp_path: Path):
    registry = tmp_path / "registry.csv"
    a, b, wly, wlyb = period("JW.A", "2", "1995-09-11", "2022-03-31"), period("JW.B", "2", "1995-09-11", "2022-03-31"), period("WLY", "2", "2022-04-01"), period("WLYB", "2", "2022-04-01")
    pd.DataFrame([number("TA0000001", a, wlyb), number("TA0000002", b, wly)]).to_csv(registry, index=False)
    out, _ = label_periods(frame(a, b, wly, wlyb), registry, "2026-12-24")
    assert dict(zip(out["ticker"], out["taid"])) == {"JW.A": "TA0000002", "WLY": "TA0000002", "JW.B": "TA0000001", "WLYB": "TA0000001"}


def test_listed_stock_keeps_the_number_shown_for_its_symbol(tmp_path: Path):
    """WEN was shown under the number of TRY.B, and the UAL of 2010 under the one of the UAL cancelled in 2003: whoever noted
    these numbers meant the stock of today. The number of TRY is retired and points to the one of WEN."""
    registry = tmp_path / "registry.csv"
    a, b, wen = period("TRY", "1", "1993-07-01", "2008-09-29", nxt="WEN"), period("TRY.B", "1", "2003-09-11", "2008-09-29"), period("WEN", "1", "2008-10-02")
    dead, uaua, ual = period("UAL", "2", "1994-01-03", "2003-12-31"), period("UAUA", "2", "2006-04-03", "2010-09-30"), period("UAL", "2", "2010-10-01")
    pd.DataFrame([number("TA0000001", a), number("TA0000002", b, wen), number("TA0000003", dead, ual), number("TA0000004", uaua)]).to_csv(registry, index=False)
    out, after = label_periods(frame(a, b, wen, dead, uaua, ual), registry, "2026-12-24")
    assert list(zip(out["ticker"], out["taid"])) == [("TRY", "TA0000002"), ("WEN", "TA0000002"), ("TRY.B", "TA0000006"),
                                                     ("UAL", "TA0000005"), ("UAUA", "TA0000003"), ("UAL", "TA0000003")]
    assert after.set_index("taid").loc["TA0000001", ["status", "replaced_by"]].tolist() == ["retired", "TA0000002"]


def test_listed_stock_that_takes_an_old_symbol_of_its_company_keeps_its_number(tmp_path: Path):
    """On the day of the change the registry knows the stock under UAUA only, and UAL is the symbol of the stock cancelled in 2003."""
    dead, open_, ended = period("UAL", "2", "1994-01-03", "2003-12-31"), period("UAUA", "2", "2006-04-03"), period("UAUA", "2", "2006-04-03", "2010-09-30")
    days = [("2010-09-30", [dead, open_]), *[(day, [dead, ended, period("UAL", "2", "2010-10-01")]) for day in ("2010-10-01", "2010-10-04", "2010-12-01", "2010-12-02")]]
    first, *later = run_days(tmp_path / "registry.csv", days)
    assert all(ids == {"1994-01-03": first["1994-01-03"], "2006-04-03": first["2006-04-03"], "2010-10-01": first["2006-04-03"]} for ids in later)


def test_symbol_change_that_arrives_three_weeks_late_keeps_the_number(tmp_path: Path):
    old = period("UAL", "1", "1990-01-02", "2003-12-31")
    before = [old, period("UAUA", "1", "2006-02-02")]
    after = [old, period("UAUA", "1", "2006-02-02", "2010-09-30", "UAL"), period("UAL", "1", "2010-10-01")]
    first, second = run_days(tmp_path / "taid.csv", [("2010-10-20", before), ("2010-10-21", after)])
    assert (second["2006-02-02"], second["2010-10-01"], second["1990-01-02"]) == (first["2006-02-02"], first["2006-02-02"], first["1990-01-02"])


def test_two_classes_that_exchange_their_symbols_keep_their_numbers(tmp_path: Path):
    a, b = {"issuer_name": "Alpha Class A"}, {"issuer_name": "Alpha Class B"}
    before = [{**period("AAA", "1", "2000-01-03"), **a}, {**period("BBB", "1", "2000-01-04"), **b}]
    after = [{**period("AAA", "1", "2000-01-03", "2016-12-06"), **a}, {**period("BBB", "1", "2000-01-04", "2016-12-06"), **b},
             {**period("BBB", "1", "2016-12-07"), **a}, {**period("AAA", "1", "2016-12-08"), **b}]
    first, *later = run_days(tmp_path / "registry.csv", [("2016-12-06", before), ("2016-12-08", after), ("2016-12-30", after), ("2017-01-03", after)])
    assert first["2000-01-03"] != first["2000-01-04"]
    assert all(ids == {**first, "2016-12-07": first["2000-01-03"], "2016-12-08": first["2000-01-04"]} for ids in later)


def test_new_share_class_that_takes_the_symbol_of_the_first_one_gets_a_new_number():
    """Google, April 2014: the class A goes from GOOG to GOOGL and the new class C is GOOG."""
    class_a, class_c = [period("GOOG", "1", "2004-08-19", "2014-04-02"), period("GOOGL", "1", "2014-04-03")], [period("GOOG", "1", "2014-04-03")]
    (first,), registry = assign([[period("GOOG", "1", "2004-08-19")]], load_registry(Path("none.csv")), "2014-04-02")
    for lines in ([class_a, class_c], [class_c, class_a]):
        ids, after = assign(lines, registry, "2014-04-03")
        assert ids[lines.index(class_a)] == first != ids[lines.index(class_c)]
        assert assign(lines, after, "2014-05-02")[0] == ids


def test_number_of_a_listed_stock_does_not_go_back_to_the_first_company_number(tmp_path: Path):
    """Crane: CR under two SEC numbers, then CXT, which was shown as a stock of its own."""
    registry = tmp_path / "registry.csv"
    pd.DataFrame([number("TA0000001", period("CR", "1", "1977-12-31", "2023-04-03")), number("TA0000002", period("CXT", "2", "2023-04-04"))]).to_csv(registry, index=False)
    old = [period("CR", "1", "1977-12-31", "2022-04-03"), period("CR", "2", "2022-04-04", "2023-04-03", rel="successor")]
    out, after = label_periods(frame(*old, period("CXT", "2", "2023-04-04")), registry, "2026-12-24")
    assert set(out["taid"]) == {"TA0000002"} and after["replaced_by"].tolist() == ["TA0000002", ""]
    after.to_csv(registry, index=False)
    left, _ = label_periods(frame(*old, period("CXT", "2", "2023-04-04", "2026-12-28")), registry, "2026-12-29")
    assert set(left["taid"]) == {"TA0000002"}


def test_period_that_is_missing_in_one_run_does_not_change_the_number(tmp_path: Path):
    """ANSYS was missing in the run of 24 December and back in the next one. Disney has three SEC numbers, and SRL (once KHD, then MIL) one."""
    disney = [period("DIS", "29082", "1957-11-12", "1999-11-17"), period("DIS", "1001039", "1999-11-18", "2019-03-19", rel="successor"), period("DIS", "1744489", "2019-03-20", rel="successor")]
    scully = [period("KHD", "16859", "2007-07-02", "2010-03-30", "MIL"), period("MIL", "16859", "2010-03-31", "2016-02-12", "SRL"), period("SRL", "16859", "2016-02-16")]
    for name, stock in (("disney", disney), ("scully", scully)):
        for missing in stock:
            rest = [p for p in stock if p is not missing]
            days = [("2026-12-23", stock), ("2026-12-24", rest), ("2026-12-25", stock), ("2026-12-28", stock)]
            before, during, *after = run_days(tmp_path / f"{name}{missing['valid_from']}.csv", days)
            assert len(set(before.values())) == 1 and after == [before, before]
            assert during[rest[-1]["valid_from"]] == before[rest[-1]["valid_from"]]


@pytest.mark.parametrize("fixed, missing_before", [
    ({"valid_from": "2012-01-04"}, False), ({"valid_from": "2012-07-02"}, False), ({"valid_from": "2011-05-02"}, False), ({"ticker": "LTE"}, False),
    ({"valid_from": "2012-01-04"}, True), ({"valid_from": "2012-07-02"}, True), ({"valid_from": "2011-05-02"}, True)])
def test_corrected_period_does_not_bring_a_retired_number_back(tmp_path: Path, fixed, missing_before):
    """Two parts are found to be one stock, and the number of the older part is retired. Later a better source corrects the
    listed part, sometimes after a run in which it was missing."""
    old, late = period("OLD", "1", "2000-01-03", "2010-05-28"), period("LATE", "1", "2012-01-03")
    corrected = {**late, **fixed}
    runs = [[old, late], [{**old, "next_ticker": "LATE"}, late], *([[old]] if missing_before else []), [{**old, "next_ticker": corrected["ticker"]}, corrected]]
    before, *_, after = run_days(tmp_path / "registry.csv", [(f"2026-12-{22 + n}", rows) for n, rows in enumerate(runs)])
    assert before["2000-01-03"] != before["2012-01-03"] and set(after.values()) == {before["2012-01-03"]}


def test_two_periods_missing_one_after_the_other_do_not_change_the_number(tmp_path: Path):
    old, now = period("ASF", "1", "1997-01-30", "2002-05-16", "NSP"), period("NSP", "1", "2002-05-17")
    for k, (one, two) in enumerate(((old, now), (now, old))):
        before, *_, after = run_days(tmp_path / f"{k}.csv", [("2026-12-21", [old, now]), ("2026-12-22", [one]), ("2026-12-23", [two]), ("2026-12-24", [old, now])])
        assert len(set(before.values())) == 1 and after == before


def test_two_classes_missing_one_after_the_other_keep_their_numbers():
    """Eagle Materials, 2004: CXP became EXP, and the class B is EXP.B since the same day. Without EXP, CXP joins EXP.B for a run."""
    cxp, exp, exp_b = period("CXP", "1", "1994-04-12", "2004-01-02", "EXP"), period("EXP", "1", "2004-02-07"), period("EXP.B", "1", "2004-02-07", "2006-04-12")
    whole, registry = [[cxp, exp], [exp_b]], load_registry(Path("none.csv"))
    first, registry = assign(whole, registry, "2026-12-21")
    for lines in ([[cxp, exp_b]], [[cxp, exp]]):
        _, registry = assign(lines, registry, "2026-12-22")
    assert assign(whole, registry, "2026-12-24")[0] == first


def test_two_stocks_that_parted_and_are_missing_in_the_same_run_keep_their_numbers():
    """Match Group and IAC have parted: MTCH and the new IAC, now PPLI, both start on 2 July 2020. Without MTCH and PPLI, what is left is one line for a run."""
    old, match = period("IAC", "891103", "2016-01-21", "2020-07-01", "MTCH"), period("MTCH", "891103", "2020-07-02")
    iac, people = period("IAC", "1800227", "2020-07-02", "2026-06-03", "PPLI"), period("PPLI", "1800227", "2026-06-04")
    whole = [[old, match], [iac, people]]
    first, registry = assign(whole, load_registry(Path("none.csv")), "2026-12-23")
    _, registry = assign([[old, iac]], registry, "2026-12-24")
    assert assign(whole, registry, "2026-12-25")[0] == first


def test_new_stock_never_gets_the_number_of_an_older_one():
    """The older ABC is still in the table: with another first day, or as the first part of a stock that has another number now."""
    abc, xyz, new = period("ABC", "1", "2000-01-03", "2005-01-03"), period("XYZ", "1", "2010-01-04"), period("ABC", "1", "2026-01-02")
    (a, x), registry = assign([[abc], [xyz]], load_registry(Path("none.csv")), "2025-12-31")
    assert assign([[{**abc, "valid_from": "2000-01-04"}], [xyz], [new]], registry, "2026-01-02")[0][:2] == [a, x]
    ids, _ = assign([[abc, xyz], [new]], registry, "2026-01-02")
    assert ids[0] == x and ids[1] not in (a, x)


def test_new_stock_never_gets_a_retired_number_with_its_symbol(tmp_path: Path):
    """AXNT was shown under a number of its own before it was linked to TASR, and AXNTW is not in the table any more. Then the company uses both symbols again."""
    registry = tmp_path / "registry.csv"
    axon = [period("TASR", "1", "2001-05-08", "2017-04-05", "AXNT"), period("AXNT", "1", "2017-04-06", "2021-01-25", "AXON"), period("AXON", "1", "2021-01-26")]
    pd.DataFrame([number("TA0000001", *axon), {**number("TA0000002", axon[1], status="retired", replaced_by="TA0000001"), "periods": ""},
                  {**number("TA0000003", period("AXNTW", "1", "2017-04-06"), status="retired"), "periods": ""}]).to_csv(registry, index=False)
    out, after = label_periods(frame(*axon, period("AXNT", "1", "2027-01-04"), period("AXNTW", "1", "2027-01-05")), registry, "2027-01-05")
    assert out.drop_duplicates("taid")[["ticker", "taid"]].to_numpy().tolist() == [["TASR", "TA0000001"], ["AXNT", "TA0000004"], ["AXNTW", "TA0000005"]]
    assert after["replaced_by"].tolist() == ["", "TA0000001", "", "", ""]


def test_retired_number_points_to_the_stock_that_has_its_last_period():
    """The first GOOG (now GOOGL) and the new class C both had the symbol. The number of the class C is retired when it joins ZZZ."""
    class_a = [period("GOOG", "1", "2004-08-19", "2014-04-02"), period("GOOGL", "1", "2014-04-03")]
    class_c, later = period("GOOG", "1", "2014-04-03", "2020-01-01"), period("ZZZ", "1", "2020-01-02")
    ids, registry = assign([class_a, [class_c], [later]], load_registry(Path("none.csv")), "2020-01-02")
    joined, after = assign([class_a, [class_c, later]], registry, "2020-01-03")
    assert joined == [ids[0], ids[2]] and after.set_index("taid").loc[ids[1], ["status", "replaced_by"]].tolist() == ["retired", ids[2]]


def runs(*states, year=2026):
    """The numbers of each run, in the order of its lines. The first run is on 10 December."""
    out, registry = [], load_registry(Path("none.csv"))
    for n, lines in enumerate(states):
        ids, registry = assign(lines, registry, f"{year}-12-{10 + n}")
        out.append(ids)
    return out


def test_symbol_change_that_is_not_seen_in_some_runs_makes_no_new_number():
    """GOOG went from the class A to the class C. In some runs the two GOOG are one period: each symbol of today keeps its number."""
    goog, googl, class_c = period("GOOG", "1", "2004-08-19", "2014-04-02"), period("GOOGL", "1", "2014-04-03"), period("GOOG", "1", "2014-04-03")
    seen, unseen = [[goog, googl], [class_c]], [[{**goog, "valid_to": ""}], [googl]]
    first, *later = runs(seen, unseen, seen, unseen, unseen, seen)
    assert len(set(first)) == 2 and later == [first[::-1], first, first[::-1], first[::-1], first]


def test_listed_stock_comes_before_the_older_part_of_its_number():
    """Under Armour: UA went from the class A (now UAA) to the class C (UA.C before). In some runs the two UA are one period since 2007, and UA.C is a stock of its own."""
    ua, uaa = period("UA", "1", "2007-01-02", "2016-12-06"), period("UAA", "1", "2016-12-07")
    c, ua_now = period("UA.C", "1", "2016-04-08", "2016-12-06"), period("UA", "1", "2016-12-07")
    seen, unseen = [[ua, uaa], [c, ua_now]], [[{**ua, "valid_to": ""}], [c], [uaa]]
    first, apart, back, again = runs(seen, unseen, seen, unseen)
    assert back == first and again == apart and (apart[0], apart[2]) == (first[1], first[0])


@pytest.mark.parametrize("back", [{"ticker": "NEWW"}, {"valid_from": "2013-02-07"}, {"issuer_id": "2"}, {}])
def test_number_of_the_older_part_never_takes_the_joined_stock(back):
    """OLD and NEW are found to be one stock. Then NEW, or the whole stock, is missing for a run and comes back with a correction."""
    old, late = period("OLD", "1", "2000-01-03", "2010-05-28"), period("NEW", "1", "2012-01-03")
    stock = [old, {**late, **back}]
    for gap in ([[old]], []):
        first, *_, last = runs([[old], [late]], [[old, late]], [[old, late]], gap, [stock], [stock])
        assert last == [first[1]] != [first[0]]


def test_other_stock_with_the_same_first_day_gets_a_new_number():
    gone, stays, other = period("ABC", "1", "2000-01-03"), period("ZZ", "1", "2000-01-03"), period("QRS", "1", "2000-01-03")
    first, _, last = runs([[gone], [stays]], [[stays]], [[stays], [other]])
    assert last[0] == first[1] and last[1] not in first


def test_new_stock_does_not_get_the_number_of_a_period_that_went_missing():
    """OMCC is not in the table any more, NICK is. Later the company lists another stock as OMCC."""
    nick, omcc = period("NICK", "1", "1999-05-04", "2024-09-27", "OMCC"), period("OMCC", "1", "2024-09-30")
    first, second, last = runs([[nick, omcc]], [[nick]], [[nick], [period("OMCC", "1", "2026-12-12")]])
    assert second == first and last[0] == first[0] and last[1] not in first


def test_retired_number_points_to_its_stock_when_the_company_number_was_corrected():
    row = number("TA0000001", period("CWCOF", "9", "1996-05-07"), status="retired")
    registry = pd.DataFrame([{**row, "periods": ""}, number("TA0000002", period("CWCO", "1", "1998-01-02"))])
    line = [period("CWCOF", "1", "1996-05-07", "1998-01-01"), period("CWCO", "1", "1998-01-02")]
    ids, after = assign([line], registry, "2026-12-24")
    assert ids == ["TA0000002"] and after["replaced_by"].tolist() == ["TA0000002", ""]


@pytest.mark.parametrize("company", ["1", "NAME:META PLATFORMS"])
def test_symbol_change_that_is_linked_some_days_later_keeps_the_first_number(company):
    """The new symbol is a stock of its own until its company is known. The link can also be lost for a run."""
    fb, late, meta = period("FB", "1", "2012-05-18"), period("META", company, "2027-12-11"), period("META", "1", "2027-12-11")
    ended = {**fb, "valid_to": "2027-12-10"}
    first, apart, linked, lost, back = runs([[fb]], [[ended], [late]], [[ended, meta]], [[ended], [meta]], [[ended, meta]], year=2027)
    assert apart[0] == first[0] != apart[1] and linked == back == first and lost[1] == first[0]


@pytest.mark.parametrize("seen, numbers", [("2027-03-01", ["TA0000001", "TA0000003"]), ("2027-07-01", ["TA0000002", "TA0000001"])])
def test_symbol_given_to_a_new_class_and_found_late(seen, numbers):
    """Within a hundred days the number stays with the old stock, now Y. Later, X and Y keep the numbers they were shown with."""
    x, y = period("X", "1", "2004-08-19"), period("Y", "1", "2027-02-01")
    registry = assign([[x]], load_registry(Path("none.csv")), "2026-12-24")[1]
    shown, registry = assign([[x], [y]], registry, "2027-02-01")
    assert shown == ["TA0000001", "TA0000002"]
    assert assign([[{**x, "valid_to": "2027-01-31"}, y], [{**x, "valid_from": "2027-02-01"}]], registry, seen)[0] == numbers


@pytest.mark.parametrize("given", [("2026-12-08", "2026-12-23"), ("2026-12-23", "2026-12-08")])
def test_two_stocks_joined_by_mistake_for_a_run_get_their_numbers_back(given):
    """All the numbers of December 2026 are of the same age: the one of the listed part stays, and the other one comes back."""
    old, late = period("TT", "1", "1991-12-17", "2001-06-01"), period("TTEK", "1", "2001-06-03")
    registry = pd.DataFrame([{**number(taid, p), "created_on": day} for taid, p, day in zip(("TA0000001", "TA0000002"), (old, late), given)])
    joined, registry = assign([[old, late]], registry, "2026-12-24")
    assert joined == ["TA0000002"] and assign([[old], [late]], registry, "2026-12-25")[0] == ["TA0000001", "TA0000002"]


def test_number_of_a_listed_stock_comes_before_a_retired_one_known_by_its_first_day():
    """NEWTZ is a note that was once taken for a stock. NEWT would keep its number even if its symbol of today were corrected to NEWTZ."""
    nkbs, newt = period("NKBS", "1", "2000-09-22", "2002-11-25"), period("NEWT", "1", "2002-11-26")
    note = {**number("TA0000002", period("NEWTZ", "1", "2021-04-02"), status="retired"), "periods": ""}
    for before in ([nkbs], []):
        registry = pd.DataFrame([number("TA0000001", *before, newt), note])
        assert assign([[*before, {**newt, "ticker": "NEWTZ"}]], registry, "2026-12-24")[0] == ["TA0000001"]


def test_two_classes_whose_symbols_are_corrected_on_the_same_day_keep_their_numbers():
    a, b = period("JW.A", "1", "1995-09-11"), period("JW.B", "1", "1995-09-11")
    first, last = runs([[a], [b]], [[{**b, "ticker": "JW-B"}], [{**a, "ticker": "JW-A"}]])
    assert last == first[::-1]


def test_numbers_file_without_the_periods_is_refused(tmp_path: Path):
    """The file of before 24 December 2026 has only the first day of each number: hundreds of listed stocks would change."""
    row = number("TA0000001", period("ABC", "1", "2000-01-03"))
    for name, active, ok in (("old.csv", {}, False), ("new.csv", row, True)):
        pd.DataFrame([{**{k: v for k, v in row.items() if k != "periods"}, **active}]).to_csv(tmp_path / name, index=False)
        if ok:
            assert len(load_registry(tmp_path / name)) == 1
        else:
            with pytest.raises(ValueError, match="periods"):
                load_registry(tmp_path / name)


def test_registry_row_describes_the_stock_of_the_last_run(tmp_path: Path):
    rows = [period("CR", "1", "1977-12-31", "2022-04-03"), period("CR", "2", "2022-04-04", "2023-04-03", "CXT", "successor"), period("CXT", "2", "2023-04-04")]
    _, registry = label_periods(frame(*rows), tmp_path / "none.csv", "2026-12-24")
    assert registry.drop(columns="created_on").values.tolist() == [["TA0000001", "1|2", "CR", "1977-12-31", "CR|CXT", "active", "",
                                                                         "CR 1977-12-31..2022-04-03 1|CR 2022-04-04..2023-04-03 2|CXT 2023-04-04.. 2"]]


def test_two_stocks_with_the_same_symbols_do_not_exchange_their_numbers_when_one_leaves(tmp_path: Path):
    old, new = period("XYZ", "1", "1990-01-02", "2003-01-06"), period("XYZ", "1", "2002-06-03")
    first, later = run_days(tmp_path / "registry.csv", [("2023-12-29", [old, new]), ("2024-01-02", [old, {**new, "valid_to": "2024-01-02"}])])
    assert first == later and len(set(first.values())) == 2


def test_ticker_taken_again_years_later_continues_the_line_that_just_ended():
    d = frame(period("UAL", "1", "1994-01-03", "2003-12-31"), period("UAUA", "1", "2006-04-03", "2010-09-30"), period("UAL", "1", "2010-10-01"))
    assert [[p["ticker"] for p in line] for line in build_lines(d)] == [["UAL"], ["UAUA", "UAL"]]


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
