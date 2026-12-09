import importlib.util
import sys
from pathlib import Path

import pandas as pd

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def load(name: str):
    sys.path.insert(0, str(SCRIPTS))
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_year_label_accepts_two_digits_and_rejects_misreads():
    fiche = load("backfill_sec_fiche")
    assert fiche.full_year(78) == 1978 and fiche.full_year("1990") == 1990
    assert fiche.full_year(306) is None and fiche.full_year(None) is None


def test_whole_fiche_text_is_cut_by_document_sizes():
    fiche = load("backfill_sec_fiche")
    files = [{"name": "X 01. A_djvu.txt", "size": "3"}, {"name": "X 00. Prologue_djvu.txt", "size": "2"},
             {"name": "X 02.  Appendix_djvu.txt", "size": "4"}, {"name": "X_djvu.txt", "size": "9"}]
    slices = fiche.part_slices(files, "X")
    assert slices == [("Prologue", 2), ("A", 3), ("Appendix", 4)]
    assert fiche.cut(b"ppaaabbbb", slices) == [("Prologue", "pp"), ("A", "aaa"), ("Appendix", "bbbb")]
    assert fiche.cut(b"too long for the sizes", slices) == [("", "too long for the sizes")]
    assert fiche.part_slices([{"name": "X_djvu.txt", "size": "9"}], "X") is None


def test_extracts_keep_only_text_around_the_keyword():
    fiche = load("backfill_sec_fiche")
    text = "a" * 1000 + " under the symbol XYZ " + "b" * 1000
    out = fiche.extracts(text)
    assert len(out) == 1 and "symbol XYZ" in out[0] and len(out[0]) < 2 * fiche.WINDOW + 40
    assert fiche.extracts("nothing here") == []


def test_prologue_lists_company_form_and_period_in_order():
    compiled = load("compile_sec_fiche")
    prologue = ("90-6205 \n\nA COLLINS INDUSTRIES INC KA 10-31-90 \nB COM SYSTEMS iNC KA 12-31-90 \n"
                "Cc HUFFY CORP 10K 12-31- \n\nSEC File is published by Q-Data Corporation, 3336 36th Avenue")
    entries = compiled.prologue_entries(prologue)
    assert [e["company"] for e in entries] == ["COLLINS INDUSTRIES INC", "COM SYSTEMS iNC", "HUFFY CORP"]
    assert [e["form"] for e in entries] == ["KA", "KA", "10K"]
    assert [e["period"] for e in entries] == ["1990-10-31", "1990-12-31", ""]


def test_prologue_without_letters_keeps_the_first_word_of_the_name():
    compiled = load("compile_sec_fiche")
    entries = compiled.prologue_entries("92-1300\nCOMMONWEALTH EDISON CO 12-31-91\nTIMBERLAND CO 12-31-\n")
    assert [e["company"] for e in entries] == ["COMMONWEALTH EDISON CO", "TIMBERLAND CO"]


def test_disclosure_header_gives_company_exchange_and_ticker():
    compiled = load("compile_sec_fiche")
    cover = ("00015383 VOL 04 PAGE 1 \n\nDIEBOLD, INC. { OHIO } CO: D558000000 \n818 MULBERRY ROAD\n"
             "SEC PILE 80: 1-4879 EXCH: NYSE/DBD \nIRS WO: 34-0183970 CUSIP: 2536514")
    assert compiled.header_sighting(cover) == ("DIEBOLD, INC", "DBD", "NYSE")
    assert compiled.header_sighting("FORM 10-K ... Exch: ZZZZ/ABC") is None
    ocr = "COMPUTER INVESTORS GROUP, INC. (N.Y. ] CO: C606200000 \nSEC FILE NO: 1-5739 EXCH: AMNEX/CIG \n"
    assert compiled.header_sighting(ocr) == ("COMPUTER INVESTORS GROUP, INC", "CIG", "NYSE American")
    assert compiled.header_exchange("WYSE") == "NYSE" and compiled.header_exchange("OTHER") == ""


def test_sec_film_header_gives_company_and_period():
    compiled = load("compile_sec_fiche")
    cover = "NAME: STERLING BANCORP PUBLIC \nSEC FILE NO: 1-5273 DATE: 10/26/79 \nFORM: 10-K PER. OF RPT.: 06/30/79"
    assert compiled.sec_film_header(cover) == ("STERLING BANCORP", "1979-06-30")


def test_stated_symbols_take_the_first_candidate_and_skip_former_or_unrelated_uses():
    compiled = load("compile_sec_fiche")
    one = "Shares are listed on the New York Stock Exchange under the trading symbol LND TOTAL FUND INVESTMENTS"
    assert [t for t, _ in compiled.stated_symbols(one)] == ["LND"]
    two = "are traded on NASDAQ NMS and are quoted under the symbols FAMRA and FAMRS, respectively."
    assert [t for t, _ in compiled.stated_symbols(two)] == ["FAMRA", "FAMRS"]
    assert compiled.stated_symbols("formerly traded on the American Stock Exchange under the symbol BRX") == []
    assert compiled.stated_symbols("Insert symbols: SC-Steam, PS-Pumped Storage") == []


def test_fiche_rows_need_as_many_listed_documents_as_texts():
    compiled = load("compile_sec_fiche")
    part = {"letter": "A", "chars": 10, "cover": "",
            "mentions": ["The stock is traded on the New York Stock Exchange (symbol: JII). Price Range"]}
    record = {"item": "m1", "year": 1990, "date": "1990", "parts": [part],
              "prologue": "A JOHNSTON INDUSTRIES INC 10K 06-30-90\n"}
    rows = compiled.rows_of(record)
    assert [(r["company"], r["date"], r["date_basis"], r["ticker"], r["exchange"]) for r in rows] == \
        [("JOHNSTON INDUSTRIES INC", "1990-06-30", "period", "JII", "NYSE")]
    assert compiled.rows_of({**record, "prologue": "A ONE CO 10K 06-30-90\nB TWO CO 10K 06-30-90\n"}) == []


def test_misaligned_fiche_gives_a_symbol_only_to_the_one_company_it_fits():
    compiled = load("compile_sec_fiche")
    part = {"letter": "B", "chars": 10, "cover": "",
            "mentions": ["The stock is traded on the New York Stock Exchange (symbol: JII). Price Range"]}
    record = {"item": "m1", "year": 1990, "date": "1990", "parts": [part, {**part, "mentions": []}],
              "prologue": "A ACME CO 10K 12-31-89\nB JOHNSTON INDUSTRIES INC 10K 06-30-90\nC THIRD CO 10K 06-30-90\n"}
    rows = compiled.rows_of(record)
    assert [(r["layout"], r["company"], r["date"], r["ticker"]) for r in rows] == \
        [("qdata_by_name", "JOHNSTON INDUSTRIES INC", "1990-06-30", "JII")]
    two = {**record, "prologue": "A JII HOLDINGS 10K 12-31-89\nB JOHNSTON INDUSTRIES INC 10K 06-30-90\nC X CO 10K 06-30-90\n"}
    assert compiled.rows_of(two) == []


def test_ticker_fits_name_reads_letters_in_order_from_a_word_start():
    from ticker_afterlife import build
    assert build.ticker_fits_name("LIZC", "LIZ CLAIBORNE INC")
    assert build.ticker_fits_name("FUR", "FIRST UNION REAL ESTATE EQUITY & MORTGAGE INVESTMENTS")
    assert build.ticker_fits_name("DBD", "Diebold, Inc")
    assert not build.ticker_fits_name("ENGY", "GULFMARK INTERNATIONAL INC")
    assert not build.ticker_fits_name("ATK", "RESPONSE TECHNOLOGIES INC")


def _claims(rows):
    cols = ["source", "ticker", "cik", "figi", "key_name", "name", "exchange", "sec_type", "first_seen",
            "last_seen", "n_obs", "weight", "raw_claim_cik", "cik_check", "vendor_cik", "cik_lifetime_heuristic",
            "issuer", "start", "end"]
    return pd.DataFrame(rows, columns=cols)


def test_fiche_claims_add_only_companies_unknown_under_the_ticker(tmp_path):
    from ticker_afterlife import build
    known = _claims([["sec_daily", "DBD", "28823", "", "", "DIEBOLD INC", "NYSE", "", "1996-01-01", "2020-01-01",
                      5, 1.0, "28823", "", "", False, "28823", 0, 1]])
    fiche = pd.DataFrame([
        {"item": "a", "layout": "disclosure_header", "company": "DIEBOLD, INC", "form": "", "date": "1978-01-01",
         "ticker": "DBD", "exchange": "NYSE", "cik": "", "sentence": ""},          # known owner: start rule only
        {"item": "b", "layout": "qdata", "company": "LIZ CLAIBORNE INC", "form": "AR", "date": "1983-12-31",
         "ticker": "LIZC", "exchange": "NASDAQ", "cik": "", "sentence": "x"},      # unknown, ticker fits the name
        {"item": "c", "layout": "qdata", "company": "GULFMARK INTERNATIONAL INC", "form": "10Q", "date": "1992-06-30",
         "ticker": "ENGY", "exchange": "NASDAQ", "cik": "", "sentence": "x"},      # read once, does not fit
        {"item": "d", "layout": "qdata", "company": "XIOX CORP", "form": "10Q", "date": "1992-06-30",
         "ticker": "XIOX", "exchange": "", "cik": "", "sentence": "x"},            # no exchange named
    ])
    path = tmp_path / "fiche.parquet"
    fiche.to_parquet(path)
    out = build.fiche_claims(known, {"28823": ["DIEBOLD INC"]}, path, tmp_path / "none.parquet")
    assert out[["ticker", "name", "first_seen", "last_seen", "issuer"]].values.tolist() == \
        [["LIZC", "LIZ CLAIBORNE INC", "1983-01-01", "1983-12-31", "NAME:" + build.matching.normalize_name("LIZ CLAIBORNE INC")]]
    assert out["source"].unique().tolist() == ["sec_fiche"] and list(out.columns) == list(known.columns)


def test_fiche_claims_merge_spellings_of_one_company_and_accept_two_reports(tmp_path):
    from ticker_afterlife import build
    rows = [{"item": i, "layout": "qdata", "company": c, "form": "AR", "date": d, "ticker": "FAXM",
             "exchange": "NASDAQ", "cik": "", "sentence": "x"}
            for i, c, d in (("a", "HOTELECOPY INC", "1990-12-31"), ("b", "HOTELECOPY INC.", "1991-12-31"))]
    path = tmp_path / "fiche.parquet"
    pd.DataFrame(rows).to_parquet(path)
    out = build.fiche_claims(_claims([]), {}, path, tmp_path / "none.parquet")
    assert out["issuer"].nunique() == 1 and out["last_seen"].tolist() == ["1990-12-31", "1991-12-31"]


def test_start_rule_records_which_kind_of_sighting_moved_the_start():
    from ticker_afterlife import build
    day = build._d
    seg = {"issuer": "1", "lo": day("1996-01-01"), "lo_min": day("1996-01-01"), "hi": day("1999-01-01"),
           "sources": {"sec_daily"}, "inferred_days": 0}
    sightings = {"DBD": [(day("1978-01-01"), "DIEBOLD, INC", build.FICHE_FLAG),
                         (day("1988-12-31"), "Diebold Inc", build.DIRECTORY_FLAG)]}
    build.start_from_directory("DBD", [seg], sightings, {"1": ["DIEBOLD INC"]})
    assert build._iso(seg["lo"]) == "1978-01-01" and seg["directory_start"] == build.FICHE_FLAG


def test_prologue_date_survives_a_stray_mark_and_symbol_length_must_fit_the_exchange():
    compiled = load("compile_sec_fiche")
    entries = compiled.prologue_entries("A CULLEN/FROST BANKERS INC 10Q *03-31-92\nB ACME CO 10Q 03-31-92\n")
    assert entries[0] == {"company": "CULLEN/FROST BANKERS INC", "form": "10Q", "period": "1992-03-31"}
    assert compiled.symbol_fits_exchange("DBD", "NYSE") and compiled.symbol_fits_exchange("LIZC", "NASDAQ")
    assert not compiled.symbol_fits_exchange("DUS", "NASDAQ") and not compiled.symbol_fits_exchange("ABCD", "NYSE")
    assert compiled.symbol_fits_exchange("ABCD", "") and compiled.symbol_fits_exchange("AB", "OTC")


def test_period_far_from_the_fiche_year_falls_back_to_the_fiche_date():
    compiled = load("compile_sec_fiche")
    part = {"letter": "A", "chars": 10, "cover": "",
            "mentions": ["The stock is traded on the New York Stock Exchange (symbol: JII). Price Range"]}
    record = {"item": "m1", "year": 1990, "date": "1990", "parts": [part],
              "prologue": "A JOHNSTON INDUSTRIES INC 10K 06-30-30"}
    assert [r["date"] for r in compiled.rows_of(record)] == ["1990-12-31"]


def test_fiche_without_a_readable_day_is_dated_at_its_year_end_and_never_after_1992():
    compiled = load("compile_sec_fiche")
    assert compiled.fiche_date({"year": 1978, "date": "1978"}) == ("1978-12-31", "fiche_year")
    assert compiled.fiche_date({"year": 1977, "date": "09/ 20/ 77"}) == ("1977-09-20", "fiche_day")
    part = {"letter": "A", "chars": 10, "cover": "",
            "mentions": ["The stock is traded on the New York Stock Exchange (symbol: JII). Price Range"]}
    record = {"item": "m1", "year": 1992, "date": "1992", "parts": [part],
              "prologue": "A JOHNSTON INDUSTRIES INC 10K 06-30-93\n"}
    assert [(r["date"], r["date_basis"]) for r in compiled.rows_of(record)] == [("1992-12-31", "fiche_year")]


def test_by_name_attribution_ignores_one_and_two_letter_symbols():
    compiled = load("compile_sec_fiche")
    part = {"letter": "B", "chars": 10, "cover": "",
            "mentions": ["The stock is traded on the New York Stock Exchange (symbol: JI). Price Range"]}
    record = {"item": "m1", "year": 1990, "date": "1990", "parts": [part, {**part, "mentions": []}],
              "prologue": "A ACME CO 10K 12-31-89\nB JOHNSTON INDUSTRIES INC 10K 06-30-90\nC THIRD CO 10K 06-30-90\n"}
    assert compiled.rows_of(record) == []


def test_prologue_name_loses_a_misread_form_and_date_tail():
    compiled = load("compile_sec_fiche")
    lines = "A ACTION AUTO STORES INC AR 06 3 3 me 88\nB ISOMEDIX INC . AR 1 2-31 -88\nC STATESMAN GROUP INC AM\nD ARK RESTAURANTS CORP 10K 09-30-88\n"
    assert [e["company"] for e in compiled.prologue_entries(lines)] == \
        ["ACTION AUTO STORES INC", "ISOMEDIX INC", "STATESMAN GROUP INC", "ARK RESTAURANTS CORP"]


def test_same_company_ignores_edgar_state_tags_on_one_word_names():
    from ticker_afterlife import build
    assert build._same_company("REFLECTONE INC", ["REFLECTONE INC /FL/"])
    assert build._same_company("BLOUNT INC", ["BLOUNT INTERNATIONAL (NEW)"]) is False


def test_event_years_after_a_fiche_period_does_not_move_its_end():
    from ticker_afterlife import build
    day = build._d
    fiche = {"issuer": "NAME:OLD CO", "lo": day("1988-01-02"), "hi": day("1988-12-31"), "lo_min": day("1988-01-02"),
             "hi_max": day("2012-07-22"), "sources": {"sec_fiche"}, "conflict_days": 0, "inferred_days": 0}
    later = {"issuer": "9", "lo": day("2012-07-23"), "hi": day("2020-01-01"), "lo_min": day("2012-07-23"),
             "hi_max": day("2020-01-01"), "sources": {"sec_daily"}, "conflict_days": 0, "inferred_days": 0}
    events = ({"AAST": [(day("2012-07-20"), "deletion", "")]}, {}, {})
    build._pin_boundaries("AAST", [fiche, later], events, day("2026-11-13"), {})
    assert build._iso(fiche["hi"]) == "1988-12-31"
