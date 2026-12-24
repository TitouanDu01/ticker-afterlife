import pandas as pd

from ticker_afterlife import scope


def test_security_class_reads_source_type_then_name_then_issuer_statement():
    assert scope.security_class("CS") == "common_stock"
    assert scope.security_class("Common Stock") == "common_stock"
    assert scope.security_class("ADRC") == "adr"
    assert scope.security_class("ETF") == "fund"
    assert scope.security_class("", "ACME CORP WARRANTS") == "warrant"
    assert scope.security_class("", "ACME CORP", "tenk_item5") == "common_stock"
    assert scope.security_class("", "ACME CORP", "regsho") == "unknown"


def test_american_depositary_shares_are_stocks_and_other_depositary_shares_are_preferred():
    assert scope.security_class("", "SHIRE PLC AMERICAN DEPOSITARY SHARES") == "adr"
    assert scope.security_class("", "IBERIABANK Corporation Depositary Shares") == "preferred"
    assert scope.security_class("", "Bank X American Depositary Shares, 6.5% Non-Cumulative Preferred") == "preferred"


def test_exchange_group_merges_spellings():
    assert scope.exchange_group("XNAS") == scope.exchange_group("Nasdaq") == "NASDAQ"
    assert scope.exchange_group("XNYS") == "NYSE"
    assert scope.exchange_group("XASE") == "NYSE American"
    assert scope.exchange_group("") == ""
    assert scope.exchange_group("F") == scope.exchange_group("TXSE") == "TXSE"


def test_exchange_from_text_takes_the_exchange_nearest_to_the_ticker():
    moved = "transferred its listing from the NASDAQ National Market to the American Stock Exchange under the symbol AB."
    assert scope.exchange_from_text(moved, "AB") == "NYSE American"
    assert scope.exchange_from_text('listed on the New York Stock Exchange ("NYSE") under the symbol "DJT."', "DJT") == "NYSE"
    otc = "traded over-the-counter on the NASDAQ National Market under the symbol ABCD"
    assert scope.exchange_from_text(otc, "ABCD") == "NASDAQ"
    assert scope.exchange_from_text("quoted on the OTC Bulletin Board under the symbol ABCD", "ABCD") == "OTC"
    assert scope.exchange_from_text("trades under the symbol ABCD", "ABCD") == ""


def test_scope_keeps_only_stocks_on_nyse_or_nasdaq():
    assert scope.scope_of("common_stock", "NYSE") == "nyse_nasdaq_stock"
    assert scope.scope_of("adr", "NASDAQ") == "nyse_nasdaq_stock"
    assert scope.scope_of("fund", "NYSE") == "other_security"
    assert scope.scope_of("common_stock", "OTC") == "other_venue"
    assert scope.scope_of("common_stock", "NYSE American") == "other_venue"
    assert scope.scope_of("common_stock", "") == "unknown"
    assert scope.scope_of("unknown", "NASDAQ") == "unknown"


def test_annotate_returns_a_new_frame_with_three_columns():
    frame = pd.DataFrame({"sec_type": ["CS"], "issuer_name": ["ACME"], "sources": ["sec_daily"], "exchange": ["XNYS"]})
    out = scope.annotate(frame)
    assert out.loc[0, "scope"] == "nyse_nasdaq_stock" and "scope" not in frame


def test_ipo_date_moves_first_start_back_only_for_a_matching_name():
    from ticker_afterlife import build
    day = build._d
    seg = {"issuer": "1", "lo": day("1996-01-01"), "lo_min": day("1996-01-01"), "hi": day("2001-01-01"),
           "sources": {"massive_hist"}, "inferred_days": 0}
    other = dict(seg)
    ipos = {"ACME": [(day("1986-05-01"), "Acme Widgets")]}
    build.start_from_ipo("ACME", [seg], ipos, {"1": ["ACME WIDGETS INC"]})
    build.start_from_ipo("ACME", [other], ipos, {"1": ["ZENITH MINING CORP"]})
    assert build._iso(seg["lo"]) == "1986-05-01" and seg["ipo_start"] and seg["inferred_days"] > 3000
    assert build._iso(other["lo"]) == "1996-01-01" and "ipo_start" not in other


def test_ipo_inside_first_report_year_trims_the_year_start():
    from ticker_afterlife import build
    day = build._d
    seg = {"issuer": "1", "lo": day("1995-01-01"), "lo_min": day("1995-01-01"), "hi": day("1998-12-31"),
           "sources": {"tenk_item5"}, "inferred_days": 0}
    build.start_from_ipo("ACME", [seg], {"ACME": [(day("1995-06-10"), "Acme Widgets")]}, {"1": ["ACME WIDGETS INC"]})
    assert build._iso(seg["lo"]) == "1995-06-10" and seg["inferred_days"] == 0


def test_regsho_extend_runs_continues_or_opens_a_run():
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location(
        "backfill_regsho", Path(__file__).resolve().parents[1] / "scripts" / "backfill_regsho.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    runs_ = pd.DataFrame([{"ticker": "AAA", "name": "A CO", "market": "Q",
                           "first_date": "2026-11-09", "last_date": "2026-11-10", "n_days": 2}])
    new = pd.DataFrame({"ticker": ["AAA", "BBB"], "name": ["A CO", "B CO"], "market": ["Q", "G"], "date": ["2026-11-11"] * 2})
    out = module.extend_runs(runs_, new)
    again = module.extend_runs(out, new)
    assert out.loc[0, "last_date"] == "2026-11-11" and out.loc[0, "n_days"] == 3
    assert len(out) == 2 and runs_.loc[0, "n_days"] == 2 and again.equals(out)


def test_directory_sighting_moves_start_back_to_earliest_matching_year_end():
    from ticker_afterlife import build
    day = build._d
    seg = {"issuer": "1", "lo": day("1995-01-01"), "lo_min": day("1995-01-01"), "hi": day("1999-01-01"),
           "sources": {"tenk_item5"}, "inferred_days": 0}
    sightings = {"ACME": [(day("1987-12-31"), "Acme Widgets"), (day("1983-12-31"), "Henry Swift & Co"),
                          (day("1990-12-31"), "Acme Widgets Inc")]}
    build.start_from_directory("ACME", [seg], sightings, {"1": ["ACME WIDGETS INC"]})
    assert build._iso(seg["lo"]) == "1987-12-31" and seg["directory_start"]


def test_factbook_parser_keeps_symbol_and_name_and_dates_by_label():
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location(
        "factbook", Path(__file__).resolve().parents[1] / "scripts" / "backfill_nasdaq_factbook.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    text = "WSAU Wausau Paper Mills Co., Arnold M. Nemirow, Pres 81 78\n262 One Clark's Island\nACIG Academy Ins Group (M) 105731\nTOTAL 104. 036"
    out = module.parse(text, 1992)
    assert out[["ticker", "printed_name"]].values.tolist() == [["WSAU", "Wausau Paper Mills Co"], ["ACIG", "Academy Ins Group"]]
    assert out["date"].unique().tolist() == ["1991-12-31"] and module.data_year(1983) == 1983


def test_sec_daily_index_refused_on_a_holiday_is_an_empty_day(monkeypatch):
    from datetime import date
    from ticker_afterlife import http
    from ticker_afterlife.sources import sec

    def refuse(url, **kwargs):
        raise http.FetchError("HTTP 403")

    monkeypatch.setattr(sec, "_headers", lambda: {})
    monkeypatch.setattr(sec.http, "get", refuse)
    monkeypatch.setattr(sec, "_daily_index_files", lambda folder: {"form.20261110.idx", "form.20261112.idx"})
    assert sec.fetch_daily_form_index(date(2026, 11, 11)).empty
    try:
        sec.fetch_daily_form_index(date(2026, 11, 10))
    except http.FetchError:
        pass
    else:
        raise AssertionError("a listed file that is refused must raise")
