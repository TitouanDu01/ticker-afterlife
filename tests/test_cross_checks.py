"""Rows checked against the sources that see the whole market (cross_checks.py)."""
import pandas as pd

from ticker_afterlife import cross_checks as cc
from ticker_afterlife import listing, security_types

ROW = {"ticker": "AAA", "issuer_id": "1", "cik": "1", "figi": "", "issuer_name": "ALPHA CORP", "names_seen": "ALPHA CORP", "exchange": "NYSE",
       "exchange_group": "NYSE", "sec_type": "CS", "security_class": "common_stock", "valid_from": "2010-01-04", "valid_from_min": "",
       "valid_to": "", "valid_to_max": "", "is_active": False, "end_reason": "", "next_ticker": "", "sources": "massive_hist", "n_obs": 5,
       "boundary_basis": "", "start_date_basis": "", "scope": "nyse_nasdaq_stock"}
FIX = {"ticker": "AAA", "issuer_id": "1", "first_day": "", "cik": "2", "name": "", "new_first": "", "new_last": ""}
DIRECTORY = pd.DataFrame([{"ticker": "ZZZ", "name": "Zeta - Common Stock", "sec_type": "CS", "first_seen": "2026-05-15", "last_seen": "2026-12-22"},
                          {"ticker": "AAA", "name": "Big Alphabet ETF", "sec_type": "ETF", "first_seen": "2026-06-30", "last_seen": "2026-12-22"}])


def table(*rows):
    return pd.DataFrame([{**ROW, **r} for r in rows])


def spells(**runs):
    return {t: [(pd.Timestamp(a), pd.Timestamp(b)) for a, b in r] for t, r in runs.items()}


def key(cik, figi, name):
    return cik or f"NAME:{name}"


def test_wrong_number_is_corrected_and_the_pieces_are_joined():
    d = table({"valid_to": "2014-12-31"}, {"issuer_id": "2", "cik": "2", "valid_from": "2015-01-02"})
    out = cc.join_periods(cc.correct_numbers(d, pd.DataFrame([FIX]), key), {"AAA"})
    assert out[["issuer_id", "valid_from", "valid_to", "n_obs"]].values.tolist() == [["2", "2010-01-04", "", 10]]
    assert d["issuer_id"].tolist() == ["1", "2"]


def test_row_that_would_end_before_it_starts_is_dropped():
    assert cc.correct_numbers(table({}), pd.DataFrame([{**FIX, "new_last": "2009-12-31"}]), key).empty


def test_missing_stock_of_the_quarterly_lists_is_added_but_not_a_fund():
    base = {"exchange": "XNYS", "sec_type": "CS", "source": "massive_hist", "n_obs": 4}
    lists = pd.DataFrame([{**base, "ticker": "TRI", "name": "THOMSON REUTERS CORP", "first_seen": "2008-07-02", "last_seen": "2010-10-04"},
                          {**base, "ticker": "TRI", "name": "Thomson Reuters", "first_seen": "2011-01-03", "last_seen": "2016-10-03"},
                          {**base, "ticker": "BHY", "name": "BLACKROCK HIGH YIELD TST SBI", "first_seen": "2003-10-02", "last_seen": "2013-10-02"}])
    out = cc.add_listed(table({}), lists, lambda *_: "", key)
    assert out[["ticker", "valid_from", "valid_to"]].values.tolist() == [["AAA", "2010-01-04", ""], ["TRI", "2008-07-02", "2016-10-03"]]


def test_symbol_only_in_the_sec_file_is_dropped_when_a_fund_has_it():
    out = cc.drop_stale_symbols(table({"sources": "sec_daily", "valid_from": "2026-07-08"}), DIRECTORY)
    assert out.empty


def test_company_gone_before_the_directory_opened_is_left_to_settle_open():
    out = cc.drop_stale_symbols(table({"is_active": True}), DIRECTORY)
    assert out["valid_to"].tolist() == [""] and out["is_active"].tolist() == [True]


def test_period_without_any_later_trace_ends_at_its_last_dated_source():
    d = table({"valid_from": "1996-01-01", "valid_to": "2010-08-30", "end_reason": "delisted"}, {"ticker": "BBB", "valid_from": "1996-01-01", "valid_to": "2010-08-30"})
    out = cc.end_at_last_evidence(d, {"AAA": [("2001-03-12", "2001-03-12", "", "ALPHA CORP")]}, spells(BBB=[("2009-08-03", "2010-08-30")]))
    assert out["valid_to"].tolist() == ["2001-03-12", "2010-08-30"] and out["end_reason"].tolist() == ["", ""]


def test_period_follows_the_trades_of_the_same_company_only():
    d = table({"valid_to": "2012-12-14"}, {"ticker": "BBB", "valid_to": "2012-12-14"})
    runs = spells(AAA=[("2009-08-03", "2014-05-01")], BBB=[("2009-08-03", "2014-05-01")], ZZZ=[("2009-08-03", "2026-12-22")])
    out = cc.follow_trades(d, runs, {}, {"AAA": [("2014-04-02", "2014-04-02", "1", "ALPHA CORP")]})
    assert out["valid_to"].tolist() == ["2014-05-01", "2012-12-14"]


def test_weeks_of_trading_over_the_counter_are_an_exit_and_a_halt_is_not():
    row = {"ticker": "AAA", "valid_from": "2010-01-04", "valid_to": "2016-07-27"}
    runs, last = spells(AAA=[("2010-01-04", "2013-11-15")]), pd.Timestamp("2026-12-22")
    otc = {"AAA": [(pd.Timestamp("2013-11-18"), pd.Timestamp("2016-07-27"), 500)]}
    assert cc.last_listed_day(row, runs, otc, last) == "2013-11-15"
    assert cc.last_listed_day(row, runs, {}, last) == ""


def test_test_symbol_that_never_traded_is_dropped():
    d = table({"ticker": "NTEST", "valid_from": "2016-10-03", "valid_to": "2016-10-03", "security_class": "preferred"}, {})
    assert cc.drop_never_traded(d, spells(AAA=[("2009-08-03", "2026-12-22")]))["ticker"].tolist() == ["AAA"]


def test_exchange_of_a_closed_period_comes_from_its_own_last_list():
    spans = {"CHK": [(pd.Timestamp("2003-10-02"), pd.Timestamp("2020-04-02"), "NYSE"), (pd.Timestamp("2021-04-02"), pd.Timestamp("2024-07-02"), "NASDAQ")]}
    d = table({"ticker": "CHK", "exchange_group": "NASDAQ", "valid_from": "2003-10-02", "valid_to": "2020-06-29"},
              {"ticker": "COS", "exchange_group": "NASDAQ", "valid_from": "1997-01-01", "valid_to": "1998-12-31", "sources": "tenk_item5"})
    assert cc.exchange_of_period(d, spans)[["exchange_group", "scope"]].values.tolist() == [["NYSE", "nyse_nasdaq_stock"], ["", "unknown"]]


def test_directory_wording_after_the_company_name_decides_the_type():
    kind = security_types.directory_class
    assert kind("Preferred Bank - Common Stock", "") == "common_stock"
    assert kind("Our Bond, Inc. - Common Stock", "") == "common_stock"
    assert kind("RLX Technology Inc. American Depositary Shares, each representing the right to receive one (1) Class A ordinary share", "") == "adr"
    assert kind("Grupo Aval Acciones y Valores S.A. ADR (Each representing 20 preferred shares)", "") == "adr"
    assert kind("Jena Acquisition Corporation II Rights, each right to acquire one-twentieth of one Class A ordinary share", "") == "right"
    assert kind("Bank X American Depositary Shares, 6.5% Non-Cumulative Preferred", "") == "preferred"


def test_period_starts_with_the_exchange_run_it_belongs_to():
    d = table({"valid_from": "2017-01-02"}, {"ticker": "BBB", "valid_from": "2017-01-02"}, {"ticker": "BBB", "valid_to": "2016-12-30"})
    runs = [("2016-04-18", "2020-01-02")]
    assert cc.first_trades(d, spells(AAA=runs, BBB=runs))["valid_from"].tolist() == ["2016-04-18", "2017-01-02", "2016-04-18"]


def test_two_share_lines_listed_together_are_not_a_ticker_change():
    d = table({"valid_to": "2017-01-01", "next_ticker": "BBB", "end_reason": "ticker_change"}, {"ticker": "BBB", "valid_from": "2016-04-18"})
    out = cc.side_by_side(d, spells(BBB=[("2016-04-18", "2020-01-02")]))
    assert out["next_ticker"].tolist() == ["", ""] and out["end_reason"].tolist() == ["", ""]


def test_trades_after_a_long_rest_belong_to_the_next_holder():
    d = table({"ticker": "LAZR", "issuer_name": "Luminar Technologies", "valid_from": "2020-12-03", "valid_to": "2026-07-01"},
              {"ticker": "LAZR", "issuer_id": "9", "issuer_name": "Tema Photonics ETF", "valid_from": "2026-07-02"})
    out = cc.new_run_new_holder(d, spells(LAZR=[("2020-12-03", "2025-12-23"), ("2026-06-30", "2026-12-22")]), {})
    assert out[["valid_from", "valid_to"]].values.tolist() == [["2020-12-03", "2025-12-23"], ["2026-06-30", ""]]


def test_halted_stock_keeps_its_ticker_until_the_lists_name_another_company():
    d = table({"issuer_name": "Alpha Mining", "names_seen": "Alpha Mining", "valid_to": "2020-06-30"},
              {"issuer_id": "9", "cik": "9", "issuer_name": "Borealis Wind", "names_seen": "Borealis Wind", "valid_from": "2020-07-01"})
    runs = spells(AAA=[("2010-01-04", "2020-03-02"), ("2020-04-01", "2026-12-22")])
    named = {"AAA": [("2020-05-11", "2020-05-11", "1", "Alpha Mining")]}
    assert cc.new_run_new_holder(d, runs, named)["valid_to"].tolist() == ["2020-06-30", ""]
    assert cc.new_run_new_holder(d, runs, {})["valid_to"].tolist() == ["2020-03-02", ""]


def test_day_checked_by_hand_is_not_moved():
    d = table({"valid_from": "2013-02-04", "start_date_basis": "checked_by_hand"})
    assert cc.first_trades(d, spells(AAA=[("2012-11-01", "2026-12-22")]))["valid_from"].tolist() == ["2013-02-04"]


def test_two_pieces_are_not_joined_over_another_holder():
    d = table({"valid_to": "2014-12-31"}, {"issuer_id": "2", "valid_from": "2015-01-02", "valid_to": "2015-02-02"}, {"valid_from": "2015-02-03"})
    assert len(cc.join_periods(d, {"AAA"})) == 3


def test_periods_of_a_ticker_are_numbered_in_order():
    d = table({"valid_from": "2015-01-02", "segment": 0}, {"valid_from": "2010-01-04", "segment": 0}, {"ticker": "BBB", "segment": 3})
    assert cc.number_periods(d)[["ticker", "valid_from", "segment"]].values.tolist() == [["AAA", "2010-01-04", 1], ["AAA", "2015-01-02", 2], ["BBB", "2010-01-04", 1]]


def test_a_period_does_not_start_before_the_first_exchange_trade():
    d = table({"valid_from": "2013-01-08", "valid_to": ""}, {"ticker": "BBB", "valid_from": "2013-01-08", "valid_to": "2016-01-04"},
              {"ticker": "CCC", "valid_from": "2005-01-03", "valid_to": ""})
    late = [("2021-08-10", "2026-12-22")]
    assert cc.first_trades(d, spells(AAA=late, BBB=late, CCC=late))["valid_from"].tolist() == ["2021-08-10", "2013-01-08", "2005-01-03"]


def test_a_listed_share_that_seldom_trades_starts_with_the_list_that_names_it():
    d = table({"valid_from": "2013-01-02", "issuer_name": "COLLABRIUM JAPAN ACQUISITION CORP"},
              {"ticker": "BBB", "valid_from": "2013-01-02", "issuer_name": "COLLABRIUM JAPAN ACQUISITION CORP"})
    named = [("2013-01-02", "2013-10-02", "", "Collabrium Japan Acquisition Corp Ord Shs")]
    runs = spells(AAA=[("2013-11-07", "2013-11-20"), ("2014-03-03", "2015-01-05")], BBB=[("2013-11-07", "2015-01-05")])
    assert cc.first_trades(d, runs, {"AAA": named, "BBB": named})["valid_from"].tolist() == ["2013-01-02", "2013-11-07"]


def test_old_lists_without_a_type_or_an_exchange_go_with_the_later_ones():
    base = {"source": "massive_hist", "n_obs": 4, "ticker": "CADC"}
    lists = pd.DataFrame([{**base, "name": "CHINA ADVANCED CONSTR", "exchange": "", "sec_type": "", "first_seen": "2010-01-04", "last_seen": "2013-07-02"},
                          {**base, "name": "China Advanced Construction Materials Group, Inc", "exchange": "XNAS", "sec_type": "CS", "first_seen": "2013-10-02", "last_seen": "2018-10-02"},
                          {**base, "ticker": "FUND", "name": "SOME BOND FUND", "exchange": "XNYS", "sec_type": "", "first_seen": "2010-01-04", "last_seen": "2013-07-02"},
                          {**base, "ticker": "RUE", "name": "RUE21 INC COM STK", "exchange": "", "sec_type": "", "first_seen": "2010-01-04", "last_seen": "2013-10-02"}])
    out = cc.add_listed(table({}), lists, lambda name, *_: "1392363" if "Materials" in name else "", key)
    assert out.loc[1:, ["ticker", "cik", "exchange", "valid_from", "valid_to"]].values.tolist() == [
        ["CADC", "1392363", "NASDAQ", "2010-01-04", "2018-10-02"], ["RUE", "", "", "2010-01-04", "2013-10-02"]]
    assert cc.drop_unplaced(out)["ticker"].tolist() == ["AAA", "CADC"]


def test_run_under_another_spelling_extends_the_period_of_the_company():
    base = {"source": "massive_hist", "n_obs": 1, "exchange": "XNAS", "sec_type": "", "first_seen": "2003-10-02", "last_seen": "2004-01-02"}
    before = {"cik": "7", "issuer_id": "7", "valid_from": "1998-01-02", "valid_to": "2003-07-01"}
    lists = pd.DataFrame([{**base, "ticker": "SEEC", "name": "S E E C INC"}, {**base, "ticker": "WNNB", "name": "WAYNE BANCORP INC OHIO"}])
    out = cc.add_listed(table({**before, "ticker": "SEEC", "issuer_name": "SEEC INC"}, {**before, "ticker": "WNNB", "issuer_name": "SOMERSET TRUST CO"}),
                        lists, lambda *_: "", key)
    assert out[out["ticker"] == "SEEC"][["issuer_name", "cik", "valid_from", "valid_to"]].values.tolist() == [["SEEC INC", "7", "1998-01-02", "2004-01-02"]]
    assert len(out[out["ticker"] == "WNNB"]) == 2


def test_over_the_counter_tickers_in_the_exchange_file_of_one_day_are_not_a_run():
    runs = pd.DataFrame([["listed", "VUZI", "2013-12-09", "2013-12-09"], ["listed", "VUZI", "2015-01-28", "2026-12-22"], ["listed", "WYIG", "2015-12-29", "2015-12-29"]],
                        columns=["venue", "ticker", "first_date", "last_date"])
    assert listing.merge_runs(runs) == spells(VUZI=[("2015-01-28", "2026-12-22")], WYIG=[("2015-12-29", "2015-12-29")])


def test_next_holder_trades_do_not_keep_the_old_company_alive():
    d = table({"valid_from": "1996-01-01", "valid_to": "2010-03-22", "issuer_name": "CRAIG CONSUMER ELECTRONICS INC", "names_seen": "CRAIG CONSUMER ELECTRONICS INC", "cik": "7"})
    seen = {"AAA": [("1996-01-01", "1996-12-31", "7", "CRAIG CONSUMER ELECTRONICS INC"), ("1999-12-30", "1999-12-30", "", "CRAIG CONSUMER ELECTRONICS INC")]}
    assert cc.end_at_last_evidence(d, seen, spells(AAA=[("2010-03-22", "2012-02-13")]))["valid_to"].tolist() == ["1999-12-30"]
    assert cc.end_at_last_evidence(d, seen, spells(AAA=[("2009-08-03", "2010-03-22")]))["valid_to"].tolist() == ["2010-03-22"]


def test_stock_first_traded_over_the_counter_starts_on_the_exchange():
    d = table({"ticker": "ZYXI", "valid_from": "2008-08-05"}, {"ticker": "VTSS", "valid_from": "1991-12-11"}, {"ticker": "OTCX", "exchange_group": "OTC"})
    otc = {t: [(pd.Timestamp("2009-08-03"), pd.Timestamp("2019-02-11"), 1500)] for t in ("ZYXI", "VTSS", "OTCX")}
    runs = spells(**{t: [("2019-02-12", "2025-12-23")] for t in otc})
    spans = {"ZYXI": [(pd.Timestamp("2019-04-02"), pd.Timestamp("2025-10-02"), "NASDAQ")], "VTSS": [(pd.Timestamp("1992-03-01"), pd.Timestamp("2025-10-02"), "NASDAQ")]}
    assert cc.after_the_counter(d, runs, otc, spans)["valid_from"].tolist() == ["2019-02-12", "1991-12-11", "2010-01-04"]


def test_stock_missing_from_the_quarterly_lists_was_not_listed_yet_or_left_and_came_back():
    d = table({"ticker": "SMBI", "issuer_name": "SYMBION INC", "exchange_group": "NASDAQ", "valid_from": "2003-01-01", "valid_to": "2007-08-24"},
              {"ticker": "TUNE", "issuer_name": "MICROTUNE INC", "exchange_group": "NASDAQ", "valid_from": "2000-08-04", "valid_to": "2010-11-30"},
              {"ticker": "GOSHA", "issuer_name": "OSHKOSH B GOSH INC", "exchange_group": "NASDAQ", "valid_from": "1985-05-02", "valid_to": "2005-07-15"})
    named = {"SMBI": [("2004-04-02", "2007-07-02", "", "SYMBION INC DEL")], "TUNE": [("2004-07-02", "2010-10-04", "", "MICROTUNE INC")],
             "GOSHA": [("2005-01-03", "2005-07-04", "", "OSHKOSH B GOSH INC")]}
    spans = {"TUNE": [(pd.Timestamp("2001-03-12"), pd.Timestamp("2003-04-09"), "NASDAQ")]}
    out = cc.absent_from_lists(d.assign(start_date_basis=""), {}, spans, named)
    assert out[["ticker", "valid_from", "valid_to"]].values.tolist() == [
        ["SMBI", "2004-04-02", "2007-08-24"], ["TUNE", "2004-07-02", "2010-11-30"], ["GOSHA", "1985-05-02", "2005-07-15"], ["TUNE", "2000-08-04", "2003-04-09"]]


def test_stock_that_no_quarterly_list_names_had_left_the_exchange():
    d = table({"ticker": "CZFS", "issuer_name": "CITIZENS FINANCIAL SERVICES", "exchange_group": "NASDAQ", "valid_from": "1994-03-31", "valid_to": "2008-01-15"},
              {"ticker": "AEMD", "issuer_name": "AETHLON MEDICAL INC", "exchange_group": "NASDAQ", "valid_from": "2001-04-13", "valid_to": "2005-02-14"})
    spans = {"CZFS": [(pd.Timestamp("1994-08-28"), pd.Timestamp("1996-09-06"), "NASDAQ")]}
    out = cc.absent_from_lists(d, {}, spans, {})
    assert out[["valid_to", "exchange_group"]].values.tolist() == [["1996-09-06", "NASDAQ"], ["2005-02-14", "OTC"]]
