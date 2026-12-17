import importlib.util
import sys
from pathlib import Path

import pandas as pd

from ticker_afterlife import build, scope

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
CLAIM_COLS = ["source", "ticker", "cik", "figi", "key_name", "name", "exchange", "sec_type", "first_seen",
              "last_seen", "n_obs", "weight", "raw_claim_cik", "cik_check", "vendor_cik", "cik_lifetime_heuristic",
              "issuer", "start", "end"]


def load(name: str):
    sys.path.insert(0, str(SCRIPTS))
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sighting(item, company, date, ticker, exchange="NYSE"):
    return {"item": item, "layout": "symbol_list", "company": company, "form": "", "date": date,
            "date_basis": "list_day", "ticker": ticker, "exchange": exchange, "cik": "", "sentence": ""}


def test_lotus_sheet_gives_name_ticker_and_code_including_one_word_names():
    lists = load("backfill_symbol_lists")
    raw = b"".join(b"'" + cell + b"\x00" for cell in
                   (b"*", b"ALUMINUM CO OF AMERICA", b"AA", b"N", b"CITICORP", b"CCI", b"N", b"FORD MOTOR CO", b"F", b"N"))
    assert lists.parse_lotus(raw) == [("AA", "ALUMINUM CO OF AMERICA", "N"), ("CCI", "CITICORP", "N"),
                                      ("F", "FORD MOTOR CO", "N")]


def test_symdex_records_are_read_by_their_length_bytes():
    lists = load("backfill_symbol_lists")
    raw = b"\x00\x00" + b"\n\x03\x03AIRA A R CORPN" + b"\x0e\x04\x28MSFTMICROSOFT CORPO"
    assert lists.parse_symdex(raw) == [("AIR", "A A R CORP", "N"), ("MSFT", "MICROSOFT CORP", "O")]


def test_fixed_and_netmci_lists_keep_market_and_drop_preferred_and_funds():
    lists = load("backfill_symbol_lists")
    fixed = b"DEC      DIGITAL EQUIP CORP/COM                (N)\r\nAA       ALUMINUM CO OF AMERICA                   \r\n$LGFA    NO RECORD\r\n"
    assert lists.parse_fixed(fixed) == [("DEC", "DIGITAL EQUIP CORP/COM", "N"), ("AA", "ALUMINUM CO OF AMERICA", "")]
    netmci = b'[COMPANY TABLE]\r\nAA.N,"ALUMINUM CO OF AMERICA"\r\nAA_p.A,"ALUMINUM CO OF AMERICA"\r\nAABCX.O,"PUTNAM FUND"\r\nAACE.O,"Ace Cash Express Inc"\r\n'
    assert lists.parse_netmci(netmci) == [("AA", "ALUMINUM CO OF AMERICA", "N"), ("AACE", "Ace Cash Express Inc", "O")]


def test_list_rows_clean_names_and_skip_rows_without_a_known_market():
    lists = load("backfill_symbol_lists")
    fixed = b"DEC      DIGITAL EQUIP CORP/COM                (N)\r\nAA       ALUMINUM CO OF AMERICA                   \r\nWAN B    WANG LABORATORIES -CL B               (A)\r\n"
    rows = lists.list_rows("company_lst_1993", fixed)
    assert [(r["ticker"], r["company"], r["exchange"], r["date"]) for r in rows] == \
        [("DEC", "DIGITAL EQUIP CORP", "NYSE", "1993-06-12"), ("WAN.B", "WANG LABORATORIES", "NYSE American", "1993-06-12")]


def test_nyse_page_gives_listing_day_and_two_digit_years_are_read_as_19xx_except_00():
    lists = load("backfill_symbol_lists")
    html = ("<b>LISTING DATE:</b><b>INDUSTRY</b><b>ISSUE TYPE:</b></tr><tr><td><font>06/11/51</font></td>"
            "<td><font>Primary aluminum</font></td><td><font>Common Stock</font></td></tr>")
    assert lists.company_page(html) == ("1951-06-11", "Common Stock")
    assert lists.listing_day("03", "15", "00") == "2000-03-15" and lists.listing_day("13", "40", "99") == ""
    assert lists.company_page("<html>no table</html>") == ("", "")


def test_possibly_same_holds_back_renamed_companies_but_not_common_first_words():
    assert build._possibly_same("TYCO LABORATORIES INC", ["TYCO INTERNATIONAL LTD"])
    assert not build._possibly_same("FIRST CITY BANCORP", ["FIRST TRUST SENIOR FLOATING RATE INCOME FUND"])
    assert not build._possibly_same("PAN AM CORP", ["PINNACLE WEST CAPITAL CORP"])
    assert not build._possibly_same("EXXON CORP", ["INTREXON CORP"])          # close in characters, no word in common
    assert not build._possibly_same("PAN AM CORP", ["PN Smart Energy Ltd"])
    assert build._possibly_same("AMER TELEVISION & COMMUN", ["AMERICAN TELEVISION & COMMUNICATIONS CORP"])


def _claims(rows):
    return pd.DataFrame(rows, columns=CLAIM_COLS)


def test_list_claims_span_the_lists_that_agree_and_stop_before_the_first_other_claim(tmp_path):
    lists = pd.DataFrame([
        sighting("l90", "PAN AM CORP", "1990-07-29", "PN"), sighting("l90b", "PAN AM CORP", "1990-12-31", "PN"),
        sighting("l90", "TYCO LABORATORIES INC", "1990-07-29", "TYC"),          # maybe the later Tyco: held back
        sighting("l93", "OLDCO INDUSTRIES", "1993-06-12", "OLD"), sighting("l96", "OLDCO INDUSTRIES", "1996-05-01", "OLD"),
        sighting("l90", "QUIET HOLDINGS", "1990-07-29", "ZZZ"),                 # one list, ticker does not fit
        sighting("l90", "NOMARKET CORP", "1990-07-29", "NMK", exchange=""),
    ])
    path = tmp_path / "lists.parquet"
    lists.to_parquet(path)
    day = build._d
    known = _claims([
        ["sec_daily", "TYC", "833444", "", "", "TYCO INTERNATIONAL LTD", "NYSE", "", "1996-01-01", "2020-01-01", 5, 1.0,
         "833444", "", "", False, "833444", day("1996-01-01"), day("2020-01-01")],
        ["sec_daily", "OLD", "7", "", "", "SOMETHING ELSE CORP", "NYSE", "", "1995-01-01", "2020-01-01", 5, 1.0,
         "7", "", "", False, "7", day("1995-01-01"), day("2020-01-01")]])
    out = build.fiche_claims(known, {}, tmp_path / "none.parquet", path)
    assert out[["source", "ticker", "name", "first_seen", "last_seen", "n_obs"]].values.tolist() == [
        ["symbol_list", "OLD", "OLDCO INDUSTRIES", "1993-06-12", "1993-06-12", 1],     # 1996 is after the other claim
        ["symbol_list", "PN", "PAN AM CORP", "1990-07-29", "1990-12-31", 2]]


def test_start_does_not_go_back_past_a_list_showing_another_company():
    day = build._d
    seg = {"issuer": "1", "lo": day("2003-10-02"), "lo_min": day("2003-10-02"), "hi": day("2020-01-01"),
           "sources": {"sec_daily"}, "inferred_days": 0}
    sightings = {"ACM": [(day("1951-06-11"), "Acme Widgets Inc", build.NYSE_FLAG),
                         (day("1990-07-29"), "Another Company Mfg", build.LIST_FLAG),
                         (day("1994-01-01"), "ACME WIDGETS INC", build.LIST_FLAG)]}
    build.start_from_directory("ACM", [seg], sightings, {"1": ["ACME WIDGETS INC"]})
    assert build._iso(seg["lo"]) == "1994-01-01" and seg["directory_start"] == build.LIST_FLAG


def test_start_goes_back_to_the_nyse_listing_day_when_the_lists_agree():
    day = build._d
    seg = {"issuer": "1", "lo": day("2003-10-02"), "lo_min": day("2003-10-02"), "hi": day("2020-01-01"),
           "sources": {"sec_daily"}, "inferred_days": 0}
    sightings = {"AA": [(day("1951-06-11"), "Alcoa, Inc.", build.NYSE_FLAG),
                        (day("1990-07-29"), "ALUMINUM CO OF AMERICA", build.LIST_FLAG)]}
    build.start_from_directory("AA", [seg], sightings, {"1": ["ALCOA INC", "ALUMINUM CO OF AMERICA"]})
    assert build._iso(seg["lo"]) == "1951-06-11" and seg["directory_start"] == build.NYSE_FLAG


def test_symbol_list_periods_are_stocks_unless_the_name_says_otherwise():
    assert scope.security_class("", "PAN AM CORP", "symbol_list") == "common_stock"
    assert scope.security_class("", "ACME CORP WARRANTS", "symbol_list") == "warrant"


def test_list_row_with_a_symbol_of_the_wrong_length_for_its_market_is_dropped():
    lists = load("backfill_symbol_lists")
    raw = b"".join(b"'" + cell + b"\x00" for cell in
                   (b"*", b"OFF STORES INC        FOF", b"F", b"O", b"FORD MOTOR CO", b"F", b"N", b"FINNIGAN CORP", b"FNNG", b"O"))
    assert [(r["ticker"], r["company"]) for r in lists.list_rows("symb_all_1990", raw)] == \
        [("F", "FORD MOTOR CO"), ("FNNG", "FINNIGAN CORP")]


def test_list_claim_uses_days_without_a_market_and_stops_at_another_company(tmp_path):
    lists = pd.DataFrame([
        sighting("l90", "PAN AM CORP", "1990-07-29", "PN"), sighting("l90b", "PAN AM CORP", "1990-12-31", "PN", exchange=""),
        sighting("l90", "TRANSCO ENERGY CO", "1990-07-29", "E"), sighting("l94", "TRANSCO ENERGY CO", "1994-01-01", "E"),
        sighting("l96", "ENTE NAZIONALE IDROCARBURI SPA", "1996-05-01", "E"),
        sighting("l90", "SPLIT HOLDINGS", "1990-07-29", "SPH"), sighting("l93", "OTHER SPH CORP", "1993-06-12", "SPH"),
        sighting("l96", "SPLIT HOLDINGS", "1996-05-01", "SPH"),
    ])
    path = tmp_path / "lists.parquet"
    lists.to_parquet(path)
    out = build.fiche_claims(_claims([]), {}, tmp_path / "none.parquet", path)
    assert out[["ticker", "name", "first_seen", "last_seen"]].values.tolist() == [
        ["E", "TRANSCO ENERGY CO", "1990-07-29", "1994-01-01"],
        ["E", "ENTE NAZIONALE IDROCARBURI SPA", "1996-05-01", "1996-05-01"],
        ["PN", "PAN AM CORP", "1990-07-29", "1990-12-31"],
        ["SPH", "SPLIT HOLDINGS", "1990-07-29", "1990-07-29"],
        ["SPH", "SPLIT HOLDINGS", "1996-05-01", "1996-05-01"],
        ["SPH", "OTHER SPH CORP", "1993-06-12", "1993-06-12"]]


def test_snapshot_periods_of_one_issuer_merge_across_a_long_gap_but_dated_ones_do_not():
    day = build._d

    def piece(issuer, lo, hi, sources):
        return {"issuer": issuer, "lo": day(lo), "hi": day(hi), "sources": set(sources), "conflict": False}

    sparse = build._merge([piece("NAME:A", "1986-01-01", "1986-12-31", ["sec_fiche"]),
                           piece(None, "1987-01-01", "1990-07-28", []),
                           piece("NAME:A", "1990-07-29", "1996-05-01", ["symbol_list"])])
    dated = build._merge([piece("1", "2005-01-01", "2005-12-31", ["sec_daily"]),
                          piece(None, "2006-01-01", "2009-07-28", []),
                          piece("1", "2009-07-29", "2012-05-01", ["sec_daily"])])
    assert len(sparse) == 1 and build._iso(sparse[0]["hi"]) == "1996-05-01" and len(dated) == 2


def test_text_derived_owner_between_a_printed_list_and_the_same_later_holder_is_dropped():
    day = build._d

    def claim(source, name, issuer, first, last):
        return [source, "DE", issuer, "", "", name, "NYSE", "", first, last, 5, 1.0, issuer, "", "", False,
                issuer, day(first), day(last)]

    claims = _claims([claim("tenk_item5", "GEN DIGITAL INC", "9", "1996-06-01", "2003-12-31"),     # its last report year overlaps
                      claim("tenk_item5", "EARLY OWNER INC", "8", "1989-01-01", "1989-12-31"),
                      claim("massive_hist", "DEERE & CO", "315189", "2003-10-02", "2020-01-01")])
    listed = {"DE": [(day("1990-07-29"), "DEERE & CO", build.LIST_FLAG, "NYSE")]}
    kept = build.drop_sandwiched_weak_claims(claims, listed, {})
    assert kept["name"].tolist() == ["EARLY OWNER INC", "DEERE & CO"]
    nyse_only = {"DE": [(day("1933-01-01"), "DEERE & CO", build.NYSE_FLAG, "NYSE")]}
    assert len(build.drop_sandwiched_weak_claims(claims, nyse_only, {})) == 3


def test_start_move_also_gives_the_exchange_when_the_period_has_none():
    day = build._d
    seg = {"issuer": "1", "lo": day("1998-01-01"), "lo_min": day("1998-01-01"), "hi": day("1998-07-09"),
           "sources": {"openfigi_last"}, "inferred_days": 0}
    sightings = {"DEC": [(day("1990-12-31"), "DIGITAL EQUIPMENT", build.LIST_FLAG, ""),
                         (day("1994-01-01"), "DIGITAL EQUIP CORP", build.LIST_FLAG, "NYSE")]}
    build.start_from_directory("DEC", [seg], sightings, {"1": ["DIGITAL EQUIPMENT CORP", "DIGITAL EQUIP CORP"]})
    assert build._iso(seg["lo"]) == "1990-12-31" and seg["directory_exchange"] == "NYSE"


def test_issuer_names_keep_every_former_name_when_no_limit_is_asked():
    claims = pd.DataFrame({"issuer": ["NAME:X"] * 10, "name": [f"NAME {k}" for k in range(10)], "end": range(10)})
    assert len(build._issuer_names(claims)["NAME:X"]) == 8
    assert len(build._issuer_names(claims, None)["NAME:X"]) >= 10
