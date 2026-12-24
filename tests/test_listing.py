"""Exchange by date, ticker changes and trading dates (listing.py), security types."""
import pandas as pd
import pytest

from ticker_afterlife import listing, security_types

COLUMNS = {"ticker": "AAA", "cik": "1", "issuer_name": "ALPHA CORP", "names_seen": "", "exchange": "NYSE", "exchange_group": "NYSE",
           "security_class": "common_stock", "scope": "core", "valid_from": "2010-01-04", "valid_from_min": "", "valid_to": "",
           "valid_to_max": "", "is_active": False, "end_reason": "", "next_ticker": "", "n_obs": 5,
           "start_date_basis": "", "start_source_url": "", "boundary_basis": "", "segment": 1, "sources": ""}


def table(*rows):
    return pd.DataFrame([{**COLUMNS, **r} for r in rows])


def span(a, b, group):
    return pd.Timestamp(a), pd.Timestamp(b), group


def test_nyse_years_are_kept_when_the_stock_moved_to_the_otc_market():
    row = {"valid_from": "2010-01-04", "valid_to": "2020-01-10", "exchange_group": "OTC"}
    path = listing.exchange_path(row, [span("2010-01-04", "2018-06-29", "NYSE"), span("2018-07-02", "2020-01-10", "OTC")])
    assert path == {"exchanges": "NYSE>OTC", "core_exchange": "NYSE", "core_to": "2018-06-29", "exchanges_since": "2010-01-04>2018-07-02"}


def test_stock_still_on_its_exchange_has_no_exit_day():
    row = {"valid_from": "2010-01-04", "valid_to": "", "exchange_group": "NASDAQ"}
    path = listing.exchange_path(row, [span("2010-01-04", "2018-06-29", "NYSE"), span("2018-07-02", "2026-12-22", "NASDAQ")])
    assert path == {"exchanges": "NYSE>NASDAQ", "core_exchange": "NASDAQ", "core_to": "", "exchanges_since": "2010-01-04>2018-07-02"}


def test_old_symbol_stops_on_the_day_before_the_new_one():
    d = listing.cut_renames(table({"ticker": "FB", "valid_to": "2022-06-30"}, {"ticker": "META", "valid_from": "2022-06-09"}))
    old = d[d["ticker"] == "FB"].iloc[0]
    assert (old["valid_to"], old["next_ticker"], old["end_reason"]) == ("2022-06-08", "META", "ticker_change")


def test_new_symbol_after_a_weekend_is_a_ticker_change():
    d = listing.cut_renames(table({"ticker": "FULC", "valid_to": "2026-12-11"}, {"ticker": "SLTE", "valid_from": "2026-12-14"}))
    old = d[d["ticker"] == "FULC"].iloc[0]
    assert (old["valid_to"], old["next_ticker"], old["end_reason"]) == ("2026-12-11", "SLTE", "ticker_change")


def test_dotted_nasdaq_ticker_joins_the_same_stock():
    d = listing.join_dotted(table(
        {"ticker": "LBRD.A", "issuer_id": "L", "exchange": "NASDAQ", "valid_from": "2015-01-02", "valid_to": "2016-10-03"},
        {"ticker": "LBRDA", "issuer_id": "L", "exchange": "NASDAQ", "valid_from": "2017-01-02", "is_active": True},
        {"ticker": "CWEN.A", "issuer_id": "C", "exchange": "NYSE", "valid_from": "2018-09-04", "is_active": True}))
    assert d[["ticker", "valid_from"]].to_numpy().tolist() == [["CWEN.A", "2018-09-04"], ["LBRDA", "2015-01-02"]]


def test_share_class_written_without_the_dot_is_the_same_stock():
    d = listing.one_spelling(table(
        {"ticker": "HUB.A", "issuer_id": "H", "exchange": "NYSE", "valid_from": "1992-04-02", "valid_to": "2015-12-23"},
        {"ticker": "HUBA", "issuer_id": "H", "exchange": "NYSE", "valid_from": "1990-12-31", "valid_to": "2003-12-31"},
        {"ticker": "AGM.A", "issuer_id": "F", "exchange": "NYSE", "valid_from": "2002-02-02", "is_active": True},
        {"ticker": "AGMA", "issuer_id": "F", "exchange": "NYSE", "valid_from": "2002-01-01", "valid_to": "2003-12-31"},
        {"ticker": "MEC.A", "issuer_id": "M", "exchange": "NASDAQ", "valid_from": "2002-02-01", "valid_to": "2003-12-31"},
        {"ticker": "MECA", "issuer_id": "M", "exchange": "NASDAQ", "valid_from": "2002-02-01", "valid_to": "2009-03-16"},
        {"ticker": "AAII.E", "issuer_id": "A", "exchange": "", "valid_from": "2004-04-02", "valid_to": "2004-07-09"},
        {"ticker": "AAIIE", "issuer_id": "A", "exchange": "NASDAQ", "valid_from": "2004-04-02", "valid_to": "2005-04-18"},
        {"ticker": "CZN.A", "issuer_id": "NAME:C", "cik": "", "issuer_name": "Citizens Utilities", "exchange": "NYSE", "valid_from": "1992-04-02", "valid_to": "1996-09-06"},
        {"ticker": "CZNA", "issuer_id": "20520", "cik": "20520", "issuer_name": "Citizens Utilities Co", "exchange": "NYSE", "valid_from": "1993-01-01", "valid_to": "1998-12-31"},
        {"ticker": "VIA.B", "issuer_id": "V", "exchange": "NYSE", "valid_from": "2006-04-03", "valid_to": "2011-12-01"},
        {"ticker": "VIAB", "issuer_id": "V", "exchange": "NASDAQ", "valid_from": "2011-12-01", "valid_to": "2019-12-05"},
        {"ticker": "BIO.B", "issuer_id": "B", "issuer_name": "Bio-Rad Laboratories", "exchange": "NYSE", "valid_from": "1992-04-02", "is_active": True},
        {"ticker": "BIOB", "issuer_id": "N", "issuer_name": "New York Health Care", "exchange": "NASDAQ", "valid_from": "2003-04-04", "valid_to": "2003-04-06"}))
    assert d[["ticker", "valid_from"]].to_numpy().tolist() == [
        ["AAII.E", "2004-04-02"], ["AAIIE", "2004-04-02"], ["AGM.A", "2002-02-02"], ["BIO.B", "1992-04-02"], ["BIOB", "2003-04-04"], ["CZN.A", "1992-04-02"],
        ["HUB.A", "1990-12-31"], ["MECA", "2002-02-01"], ["VIA.B", "2006-04-03"], ["VIAB", "2011-12-01"]]
    assert d.loc[d["ticker"].eq("CZN.A"), ["issuer_id", "valid_to"]].to_numpy().tolist() == [["20520", "1998-12-31"]]
    assert d.loc[d["ticker"].eq("HUB.A"), "valid_to"].item() == "2015-12-23"


def test_announced_dates_become_trading_days():
    spells = {"SWY": [(pd.Timestamp("2009-08-03"), pd.Timestamp("2015-01-29"))], "PFSI": [(pd.Timestamp("2013-05-09"), pd.Timestamp("2026-12-22"))]}
    d = listing.snap_to_trades(table({"ticker": "SWY", "valid_from": "1990-04-26", "valid_to": "2015-02-02"},
                                     {"ticker": "PFSI", "valid_from": "2013-05-08", "is_active": True}), spells)
    assert d["valid_to"].iloc[0] == "2015-01-29"
    assert d["valid_from"].tolist() == ["1990-04-26", "2013-05-09"]


def test_stock_shown_over_the_counter_by_the_last_lists_left_the_exchange():
    printed = pd.DataFrame([("AXSI", "NASDAQ", "1998-04-02", "2002-09-23"), ("AXSI", "OTC", "2002-11-05", "2004-12-05")],
                           columns=["ticker", "group", "first", "last"])
    row = table({"ticker": "AXSI", "exchange": "NASDAQ", "valid_from": "1998-04-02", "valid_to": "2004-12-05"})
    assert listing.last_market(row, printed, {})["exchange"].item() == "OTC"
    assert listing.last_market(row, printed, {"AXSI": [span("2003-10-02", "2005-01-03", "NASDAQ")]})["exchange"].item() == "NASDAQ"


def test_period_goes_on_while_the_quarterly_lists_name_the_same_company():
    lists = pd.DataFrame([("TEM", "TELEFONICA MOVILES SA ADS", "XNYS", "2003-10-02", "2006-07-03"),
                          ("TEM", "Tempus AI, Inc.", "XNAS", "2024-07-02", "2026-10-02")],
                         columns=["ticker", "name", "exchange", "first_seen", "last_seen"])
    d = listing.extend_by_lists(table({"ticker": "TEM", "issuer_name": "Telefonica Moviles", "valid_to": "2004-12-07"}), lists)
    assert d["valid_to"].item() == "2006-07-03"


def test_type_read_in_the_name():
    d = table({"issuer_name": "SATYAM COMPUTER SERVICES LTD ADR"}, {"issuer_name": "Structured Products Corp"},
              {"issuer_name": "ADS-TEC ENERGY PLC"}, {"issuer_name": "HSBC ADS 6.2% PFD SER A", "ticker": "HSBC.PRA"})
    assert security_types.reclassify(d, {})["security_class"].tolist() == ["adr", "debt", "common_stock", "preferred"]


def test_preferred_shares_are_not_stocks():
    d = table({"ticker": "WTFCO", "issuer_name": "WINTRUST CAPITAL TRUST II"}, {"ticker": "MWR", "issuer_name": "MORGAN STANLEY CAPITAL TR", "exchange_group": "NYSE"},
              {"ticker": "GTELP", "issuer_name": "GTE CALIF INC", "exchange_group": "NASDAQ"}, {"ticker": "COSMO", "issuer_name": "COSMO COMMUNICATIONS CORP", "exchange_group": "NASDAQ"},
              {"ticker": "AMCT", "issuer_name": "AMRESCO CAPITAL TRUST"}, {"ticker": "PFBC", "issuer_name": "Preferred Bank"})
    assert security_types.reclassify(d, {})["security_class"].tolist() == ["preferred"] * 3 + ["common_stock"] * 3


def test_index_notes_and_registered_funds_are_not_stocks():
    d = table({"issuer_name": 'MERRILL LYN IDX"MITTS"9/30/04'}, {"issuer_name": "West Penn Power Company QUIDS"}, {"issuer_name": "NYSE Transportation Index"},
              {"issuer_name": "VAN KAMPEN MERR NY QUAL MUNI"}, {"issuer_name": "Oxford Lane Capital Corp.", "cik": "1495222"},
              {"issuer_name": "Index Technology Corporation"}, {"issuer_name": "PUTNAM TRUST COMPANY"}, {"issuer_name": "UNIVERSAL HEALTH REALTY INCOME TRUST"})
    assert security_types.reclassify(d, {}, funds=frozenset({"1495222"}))["security_class"].tolist() == ["debt"] * 3 + ["fund"] * 2 + ["common_stock"] * 3


def test_stock_that_left_for_the_otc_market_gets_a_type_while_it_still_trades():
    """Pressure BioSciences left the NASDAQ in 2012. The lists give no type to a stock that is not on an exchange any more."""
    row = {"ticker": "PBIO", "issuer_name": "PRESSURE BIOSCIENCES INC", "cik": "830656", "exchange_group": "OTC", "security_class": "unknown", "sources": "nasdaq_cross,regsho"}
    d = table({**row, "valid_to": "2026-12-10"}, {**row, "is_active": True}, {**row, "is_active": True, "sources": "regsho"},
              {**row, "is_active": True, "exchange_group": "NYSE American"}, {**row, "is_active": True, "ticker": "PBIOQ"})
    assert security_types.reclassify(d, {})["security_class"].tolist() == ["common_stock"] * 2 + ["unknown"] * 3


def test_two_classes_of_one_company_are_not_a_ticker_change():
    d = listing.cut_renames(table({"ticker": "GOOG", "valid_to": "2014-04-30"},
                                  {"ticker": "GOOGL", "valid_from": "2014-04-03", "security_class": "class_a"}))
    assert d.loc[d["ticker"] == "GOOG", "valid_to"].item() == "2014-04-30"


CHECK = {"ticker": "DAL", "name": "delta", "first_day": "", "last_day": "", "first_source": "https://a", "last_source": "https://b"}


def test_checked_dates_split_a_line_that_covers_two_stocks():
    d = table({"ticker": "DAL", "issuer_name": "DELTA AIR LINES", "valid_from": "1957-04-17", "is_active": True})
    checks = pd.DataFrame([{**CHECK, "last_day": "2005-10-12"}, {**CHECK, "first_day": "2007-05-03"}])
    out = listing.checked_dates(d, checks)
    assert out[["valid_from", "valid_to"]].values.tolist() == [["1957-04-17", "2005-10-12"], ["2007-05-03", ""]]
    assert out["is_active"].tolist() == [False, True]
    assert out["segment"].tolist() == [1, 2]


def test_checked_date_never_runs_over_another_holder():
    d = table({"ticker": "DAL", "issuer_name": "DELTA AIR LINES", "valid_to": "2012-01-03"},
              {"ticker": "DAL", "issuer_name": "OTHER CO", "cik": "2", "valid_from": "2013-01-02"})
    with pytest.warns(UserWarning, match="refused"):
        out = listing.checked_dates(d, pd.DataFrame([{**CHECK, "last_day": "2014-01-02"}]))
    pd.testing.assert_frame_equal(out, d)


def test_directory_wording_gives_the_security_type():
    assert security_types.directory_class("Alpha Corp - Warrants", "") == "warrant"
    assert security_types.directory_class("Alpha Corp - Common Stock", "") == "common_stock"


RUNS = pd.DataFrame([("listed", "ANSS", "2009-08-03", "2025-07-16", 4013), ("listed", "ANSS", "2026-11-23", "2026-12-22", 21),
                     ("listed", "LYRA", "2020-05-01", "2026-03-16", 1400), ("otc", "LYRA", "2026-03-17", "2026-12-22", 190),
                     ("listed", "MKTX", "2009-08-03", "2026-12-17", 4300)],
                    columns=["venue", "ticker", "first_date", "last_date", "n_days"])


def test_holders_that_left_are_not_shown_as_listed():
    d = table({"ticker": "ANSS", "issuer_name": "ANSYS INC", "is_active": True}, {"ticker": "LYRA", "is_active": True},
              {"ticker": "MKTX", "is_active": True})
    out = listing.settle_open(d, RUNS, {"ANSS": "Leverage Shares 1X Short Daily ETF"}).set_index("ticker")
    assert (out.at["ANSS", "valid_to"], bool(out.at["ANSS", "is_active"])) == ("2025-07-16", False)
    assert (out.at["LYRA", "exchange_group"], bool(out.at["LYRA", "is_active"])) == ("OTC", True)
    assert out.at["MKTX", "valid_to"] == "2026-12-17"


def test_trading_pause_of_the_same_company_changes_nothing():
    d = table({"ticker": "ANSS", "issuer_name": "ANSYS INC", "is_active": True})
    pd.testing.assert_frame_equal(listing.settle_open(d, RUNS, {"ANSS": "ANSYS, Inc. - Common Stock"}), d)


def test_open_holders_are_settled_before_the_exchange_groups_exist():
    """In a full build the column `exchange_group` is only added later, by scope.annotate."""
    d = table({"ticker": "ANSS", "issuer_name": "ANSYS INC", "is_active": True}, {"ticker": "LYRA", "is_active": True})
    out = listing.settle_open(d.drop(columns=["exchange_group"]), RUNS, {"ANSS": "Leverage Shares 1X Short Daily ETF"}).set_index("ticker")
    assert (out.at["ANSS", "valid_to"], bool(out.at["ANSS", "is_active"])) == ("2025-07-16", False)
    assert (out.at["LYRA", "exchange"], bool(out.at["LYRA", "is_active"])) == ("OTC", True)
    assert "exchange_group" not in out


FUND = {"ANSS": "Leverage Shares 1X Short Daily ETF"}
def test_second_spelling_that_ended_later_brings_its_end_and_its_sources():
    d = listing.one_spelling(table(
        {"ticker": "HUB.A", "issuer_id": "H", "exchange": "NYSE", "valid_from": "1992-04-02", "valid_to": "2015-12-23", "end_reason": "delisted", "next_ticker": "HUBB",
         "sources": "symbol_list", "names_seen": "HUBBELL A", "n_obs": 2},
        {"ticker": "HUBA", "issuer_id": "H", "exchange": "NYSE", "valid_from": "1993-01-01", "is_active": True, "end_reason": "", "sources": "massive_hist,symbol_list", "names_seen": "HUBBELL INC", "n_obs": 3}))
    assert d.loc[0, ["ticker", "valid_from", "valid_to", "is_active", "end_reason", "next_ticker"]].tolist() == ["HUB.A", "1992-04-02", "", True, "", ""]
    assert d.loc[0, ["sources", "names_seen", "n_obs"]].tolist() == ["massive_hist,symbol_list", "HUBBELL A | HUBBELL INC", 5]


def test_one_spelling_never_covers_another_period_of_the_same_symbol():
    rows = [("HUB.A", "1992-04-02", "2000-01-03"), ("HUB.A", "2001-01-02", "2015-12-23"), ("HUBA", "1990-12-31", "2012-12-31")]
    d = listing.one_spelling(table(*({"ticker": t, "issuer_id": "H", "exchange": "NYSE", "valid_from": a, "valid_to": b} for t, a, b in rows)))
    assert d[["ticker", "valid_from", "valid_to"]].to_numpy().tolist() == [["HUB.A", "1990-12-31", "2000-01-03"], ["HUB.A", "2001-01-02", "2015-12-23"]]


CAME = {"ANSS": [("2026-11-23", FUND["ANSS"])]}


def test_period_ended_by_an_outdated_list_stops_with_its_own_trades():
    """The SEC file still showed Ansys on 27 November 2026, four days after a fund had taken ANSS."""
    d = table({"ticker": "ANSS", "issuer_name": "ANSYS INC", "valid_from": "1996-06-20", "valid_to": "2026-11-27"})
    out = listing.settle_open(d, RUNS, FUND, CAME)
    assert (out.at[0, "valid_to"], bool(out.at[0, "is_active"])) == ("2025-07-16", False)
    same = "ANSYS, Inc. - Common Stock"
    assert listing.settle_open(d, RUNS, {"ANSS": same}, {"ANSS": [("2026-11-23", same)]}).at[0, "valid_to"] == "2026-11-27"


def test_new_name_of_the_fund_does_not_bring_the_old_company_back():
    """A new spelling, or one missing daily file, starts a new line in the directory: the first one after Ansys counts."""
    d = table({"ticker": "ANSS", "issuer_name": "ANSYS INC", "valid_from": "1996-06-20", "valid_to": "2026-11-27"})
    runs = pd.DataFrame([("ANSS", "Themes Short ETF", "2026-12-10", "2026-12-22"), ("ANSS", FUND["ANSS"], "2026-11-23", "2026-12-09"),
                         ("ANSS", "ANSYS, Inc. - Common Stock", "2025-05-15", "2025-07-16"), ("LYRA", "Lyra Therapeutics", "2025-05-15", "2026-03-16")],
                        columns=["ticker", "name", "first_seen", "last_seen"])
    names = listing.directory_names(runs, {"ANSS"})
    assert [first for first, _ in names["ANSS"]] == ["2025-05-15", "2026-11-23", "2026-12-10"] and "LYRA" not in names
    assert listing.settle_open(d, RUNS, {"ANSS": "Themes Short ETF"}, names).at[0, "valid_to"] == "2025-07-16"


def test_periods_closed_before_the_new_name_keep_their_end():
    """A long halt of an earlier holder is not the arrival of today's fund."""
    d = table({"ticker": "ANSS", "issuer_name": "ALPHA CORP", "valid_from": "1996-06-20", "valid_to": "2005-03-01", "end_reason": "deletion"},
              {"ticker": "ANSS", "issuer_name": "ANSYS INC", "valid_from": "2006-01-03", "valid_to": "2025-07-16", "end_reason": "acquisition"})
    halted = pd.concat([RUNS, pd.DataFrame([("listed", "ANSS", "2006-01-03", "2008-01-30", 520)], columns=RUNS.columns)], ignore_index=True)
    pd.testing.assert_frame_equal(listing.settle_open(d, halted, FUND, CAME), d)


def test_old_halt_of_a_renamed_company_does_not_end_its_period():
    """The directory shows a new name since June, the stock never stopped then: its halt of 2011 says nothing."""
    d = table({"ticker": "ABCD", "issuer_name": "ALPHA BETA CORP", "valid_from": "2005-01-03", "valid_to": "2026-07-01"})
    runs = pd.DataFrame([("listed", "ABCD", "2009-08-03", "2011-03-01", 398), ("listed", "ABCD", "2011-09-01", "2026-12-23", 3850)], columns=RUNS.columns)
    pd.testing.assert_frame_equal(listing.settle_open(d, runs, {"ABCD": "Zenith Holdings"}, {"ABCD": [("2026-06-15", "Zenith Holdings")]}), d)


def test_nyse_american_stock_is_not_a_nyse_stock():
    spans = {"BTG": [span("2013-07-02", "2026-10-02", "NYSE American")], "IBM": [span("2003-10-02", "2026-12-23", "NYSE")]}
    d = listing.coarse_nyse(table({"ticker": "BTG", "valid_from": "2013-06-06", "is_active": True},
                                  {"ticker": "IBM", "valid_from": "1962-01-02", "is_active": True}), spans)
    assert d["exchange_group"].tolist() == ["NYSE American", "NYSE"]
    assert d["scope"].tolist() == ["other_venue", "core"]


def test_companies_whose_names_are_all_initials_stay_apart():
    assert listing.name_key("NAME:D T", "A D T LTD") != listing.name_key("NAME:D T", "D A T A")
    assert listing.name_key("NAME:M I", "C.M.I. CORP") == "NAME:CMI CORP"
    assert listing.name_key("NAME:DATA RACE", "DATA RACE INC") == "NAME:DATA RACE"
    assert listing.name_key("1326801", "Meta Platforms") == "1326801"


def test_printed_lists_do_not_join_two_companies(tmp_path):
    path = tmp_path / "lists.parquet"
    pd.DataFrame([["A", "NYSE", "1991-12-31", "Attwoods plc"], ["A", "NYSE", "1993-07-30", "ATTWOODS PLC ADS"],
                  ["A", "NYSE", "1999-12-30", "Agilent Technologies"], ["A", "NYSE", "2002-02-02", "AGILENT TECH INC"]],
                 columns=["ticker", "exchange", "date", "company"]).to_parquet(path)
    d = listing.compile_printed_lists(path)
    assert d[["first", "last"]].to_numpy().tolist() == [["1991-12-31", "1993-07-30"], ["1999-12-30", "2002-02-02"]]


def test_ticker_given_weeks_before_the_first_trade():
    spells = {"ANT": [(pd.Timestamp("2026-11-19"), pd.Timestamp("2026-12-22"))]}
    d = listing.snap_to_trades(table({"ticker": "ANT", "valid_from": "2026-11-02", "is_active": True}), spells)
    assert d["valid_from"].tolist() == ["2026-11-19"]


def test_stock_renamed_on_the_texas_exchange_stays_in_the_archive():
    d = table({"ticker": "TCBI", "cik": "9", "valid_to": "2026-11-06", "next_ticker": "TXCP", "exchange_group": "TXSE", "core_exchange": "TXSE"},
              {"ticker": "TXCP", "cik": "9", "valid_from": "2026-11-09", "exchange_group": "TXSE", "scope": "other_venue", "core_exchange": ""})
    d = listing._renamed_in_texas(d)
    assert (d["core_exchange"].iloc[1], d["scope"].iloc[1]) == ("TXSE", "nyse_nasdaq_stock")


def test_corporate_units_are_not_the_common_stock():
    assert security_types.directory_class("Southern Company (The) 2026 Series A Corporate Units", "") == "preferred"


def test_short_double_listing_in_the_lists_is_not_a_move():
    spans = [span("2003-10-02", "2020-01-02", "NYSE"), span("2004-01-02", "2006-10-02", "NASDAQ")]
    path = listing.exchange_path({"valid_from": "2003-10-02", "valid_to": "2020-01-02", "exchange_group": "NYSE"}, spans)
    assert path["exchanges"] == "NYSE"


def test_threshold_lists_only_count_when_nothing_else_shows_the_exchange():
    """Atrinsic: over the counter in its last list, but on the NASDAQ threshold list in August 2011. Same ticker, other CIK: no."""
    otc = {"exchange": "OTC", "exchange_group": "OTC", "scope": "other_venue", "valid_from": "2009-07-02", "valid_to": "2012-06-18"}
    d = table({"ticker": "ATRN", "cik": "7", **otc}, {"ticker": "ATRN", "cik": "8", **otc}, {"ticker": "EMIS", "cik": "9", **otc})
    runs = pd.DataFrame([("ATRN", "7", "NASDAQ", "2011-08-15", "2011-08-31"), ("ATRN", "7", "OTC", "2011-12-20", "2011-12-30"),
                         ("EMIS", "9", "NASDAQ", "2010-01-04", "2010-01-12")], columns=["ticker", "cik", "exchange", "first_seen", "last_seen"])
    spells = {"ATRN": [(pd.Timestamp("2009-08-03"), pd.Timestamp("2011-11-02"))]}
    lists = {"EMIS": [span("2009-07-02", "2011-04-04", "NASDAQ")]}
    out = listing.add_exchanges(d, lists, spells, threshold=listing.nasdaq_threshold_days(runs))
    assert out["core_exchange"].tolist() == ["NASDAQ", "", "NASDAQ"]
    assert out["core_to"].tolist() == ["2011-11-02", "", "2011-04-04"]        # EMIS keeps the day of its own lists
    assert out["scope"].tolist() == ["nyse_nasdaq_stock", "other_venue", "nyse_nasdaq_stock"]


def test_path_stops_with_the_period():
    assert listing.path_until("NYSE>OTC", "2010-01-04>2018-07-02", "2018-06-29") == ("NYSE", "2010-01-04")


def test_when_issued_line_of_a_few_days_is_not_a_stock():
    """UTXW traded for eight days before UTX became RTX. SCHW (Schwab, SCH before 2006) is a real symbol, WXYW belongs to nobody else."""
    from ticker_afterlife import security_types as st

    rows = [("UTX", "1", "1980-01-31", "2020-04-02"), ("UTXW", "1", "2020-03-26", "2020-04-02"), ("RTX", "1", "2020-04-03", "2026-12-18"),
            ("SCH", "2", "1987-09-22", "2006-01-01"), ("SCHW", "2", "2006-01-02", "2026-12-18"), ("WXYW", "3", "2020-03-26", "2020-04-02")]
    d = pd.DataFrame(rows, columns=["ticker", "cik", "valid_from", "valid_to"]).assign(
        issuer_id=lambda x: x["cik"], issuer_name="SOME COMPANY", is_active=False, security_class="common_stock", exchange_group="NYSE", sources="massive_hist")
    kinds = dict(zip(d["ticker"], st.reclassify(d, {})["security_class"]))
    assert kinds.pop("UTXW") == "when_issued" and set(kinds.values()) == {"common_stock"}


def test_securities_that_are_not_stocks_are_recognised():
    from ticker_afterlife import security_types as st

    def kind(ticker, name, by_hand=None, exchange="NYSE"):
        d = pd.DataFrame([{"ticker": ticker, "issuer_id": "1", "issuer_name": name, "cik": "1", "valid_from": "2001-01-01", "valid_to": "2004-01-01",
                           "is_active": False, "security_class": "common_stock", "exchange_group": exchange, "sources": "symbol_list"}])
        return st.reclassify(d, {}, by_hand=by_hand)["security_class"].iloc[0]

    assert kind("GOL", "GOL LINHAS AEREAS S.A. ADS (EA REPTG 1 PFD SH)") == kind("TDK", "TDK CORP AMER DEP SH") == "adr"
    assert kind("DET", "DECS Trust II") == kind("TZE", "BEAR STEARNS DEPOSITOR IN") == kind("DUT", "DUKE ENERGY 6.60% - C 12/31/38") == "debt"
    assert kind("HEK.U", "HECKMAN CORPORATION") == "unit" and kind("PG.WD", "PROCTER & GAMBLE") == "when_issued"
    assert kind("GSCO", "Goldman Sachs & Co", {("GSCO", "1"): "broker_code"}) == "broker_code"
    assert kind("CNS", "COHEN & STEERS, INC.") == kind("IBM", "INTL BUSINESS MACHINES") == "common_stock"


def test_next_symbol_read_in_a_filing_goes_into_the_table():
    """Under Armour, 7 December 2016: UA.C became UA, and not UAA, the only symbol that starts on that day in the lists."""
    changes = pd.DataFrame({"cik": ["1", "1", "9"], "ticker": ["UA", "UA.C", "UA"], "next_ticker": ["UAA", "UA", "ZZZ"]})
    d = listing.next_symbols(table({"ticker": "UA", "valid_from": "2007-01-02", "valid_to": "2016-12-06", "end_reason": "delisted"},
                                   {"ticker": "UA", "valid_from": "2016-12-07", "valid_to": None, "is_active": True},
                                   {"ticker": "UA.C", "valid_from": "2016-04-08", "valid_to": "2016-12-06", "end_reason": "ticker_change", "next_ticker": "UAA"},
                                   {"ticker": "UAA", "valid_from": "2016-12-07", "valid_to": None, "is_active": True}), changes)
    assert d[["end_reason", "next_ticker"]].fillna("").values.tolist() == [["ticker_change", "UAA"], ["", ""], ["ticker_change", "UA"], ["", ""]]


def test_symbol_change_written_by_hand_happens_once():
    """If UAA comes back years later, the class C, which had the symbol UA in the meantime, has nothing to do with it."""
    d = listing.next_symbols(table({"ticker": "UAA", "valid_from": "2028-01-03", "valid_to": None, "is_active": True},
                                   {"ticker": "UA", "valid_from": "2007-01-02", "valid_to": "2016-12-06", "end_reason": "delisted"},
                                   {"ticker": "UAA", "valid_from": "2016-12-07", "valid_to": "2027-01-04", "end_reason": "delisted"},
                                   {"ticker": "UA", "valid_from": "2016-12-07", "valid_to": "2027-01-04", "end_reason": "delisted"}),
                             pd.DataFrame({"cik": ["1"], "ticker": ["UA"], "next_ticker": ["UAA"]}))
    assert d["next_ticker"].fillna("").tolist() == ["", "UAA", "", ""]
