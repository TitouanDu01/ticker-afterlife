"""Regression tests for the independent audit of 2026-11-15 (see docs/AUDIT_2026-11-15.md)."""
from pathlib import Path
import pandas as pd
import pytest

from ticker_afterlife import build, http

day = build._d


def seg(issuer="1", lo="2003-10-02", hi="2020-01-01", **extra):
    out = {"issuer": issuer, "lo": day(lo), "lo_min": day(lo), "hi": day(hi), "hi_max": day(hi),
           "sources": {"sec_daily"}, "inferred_days": 0}
    out.update(extra)
    return out


def test_sec_contact_is_never_sent_to_another_host(monkeypatch):
    called = []
    monkeypatch.setattr(http.requests, "request", lambda *a, **k: called.append(a))
    with pytest.raises(ValueError):
        http.get("https://www.nyse.com/api/x", headers={"User-Agent": "Jane Doe jane@example.com"})
    assert called == []


def test_company_level_form25_does_not_close_a_ticker_still_listed():
    tc = pd.DataFrame([{"issuer": "100", "cik": "100", "start": day("2020-01-02"), "end": day("2026-11-12"),
                        "weight": 1.0, "source": "sec_daily", "n_obs": 1}])
    segs = [seg("100", "2020-01-02", "2026-11-12")]
    ev = ({}, {"100": [(day("2026-11-10"), "delisting_exchange")]}, {})
    build._pin_boundaries("IBM", segs, ev, last_snapshot=day("2026-11-12"))
    assert segs[0]["end_reason"] == "" and segs[0]["is_active"]


@pytest.mark.parametrize("printed,known,expected", [
    ("BALLSTON SPA NATIONAL BANK NEW YORK", ["BALL CORP"], False),
    ("Aironet Wireless Communications", ["AIRO GROUP HOLDINGS INC"], False),
    ("MORGAN J P & CO INC", ["J P MORGAN CHASE & CO"], False),
    ("ELECTRONIC ASSOCIATES INC", ["ELECTRONIC ARTS INC"], False),
    ("FORD MTR CO DEL", ["FORD MOTOR CO"], True),
    ("ALUMINUM CO AMER", ["ALUMINUM CO OF AMERICA"], True),
    ("DEERE & CO", ["DEERE & CO"], True),
])
def test_start_name_test_is_strict(printed, known, expected):
    assert build._same_company(printed, known) is expected


def test_start_uses_the_issuer_names_of_that_time():
    s = seg("19617", "2001-01-02")
    sightings = {"JPM": [(day("1969-04-01"), "Morgan J P & Co Inc", build.NYSE_FLAG),
                         (day("1990-07-29"), "J P MORGAN CHASE", build.LIST_FLAG)]}
    dated = {"19617": [(day("1994-02-02"), day("1996-03-28"), "CHEMICAL BANKING CORP"),
                       (day("2001-02-08"), day("2026-11-13"), "J P MORGAN CHASE & CO")]}
    build.start_from_directory("JPM", [s], sightings, {"19617": ["J P MORGAN CHASE & CO"]}, dated_names=dated)
    assert build._iso(s["lo"]) == "2001-01-02"


def test_start_does_not_go_below_the_floor():
    s = seg()
    sightings = {"ACM": [(day("1990-07-29"), "ACME WIDGETS INC", build.LIST_FLAG),
                         (day("1997-03-01"), "ACME WIDGETS INC", build.LIST_FLAG)]}
    build.start_from_directory("ACM", [s], sightings, {"1": ["ACME WIDGETS INC"]}, floor=day("1996-05-02"))
    assert build._iso(s["lo"]) == "1997-03-01"


def test_start_floor_from_other_tickers_and_cik_lifetime():
    spans = {"712515": [("ERTS", day("1990-01-02"), day("2003-03-01")), ("EA", day("2003-03-02"), day("2026-01-01"))]}
    assert build.start_floor("EA", seg("712515", "2003-03-02"), spans, {}) == day("2003-03-02")
    siblings = {"1652044": [("GOOGL", day("2004-08-19"), day("2026-01-01"))]}
    assert build.start_floor("GOOG", seg("1652044", "2014-04-03"), siblings, {}) is None
    life = {"1021387": ("1996-03-01", "2026-01-01")}
    assert build.start_floor("TWX", seg("1021387"), {}, life) == day("1996-03-01") - 90
    assert build.start_floor("TWX", seg("NAME:X"), {}, life) is None


def test_old_nyse_listing_date_needs_a_list_or_microfiche():
    s = seg()
    build.start_from_directory("ACM", [s], {"ACM": [(day("1964-04-29"), "Acme Widgets Inc", build.NYSE_FLAG)]},
                               {"1": ["ACME WIDGETS INC"]})
    assert build._iso(s["lo"]) == "2003-10-02"
    recent = seg()
    build.start_from_directory("ACM", [recent], {"ACM": [(day("1999-12-01"), "Acme Widgets Inc", build.NYSE_FLAG)]},
                               {"1": ["ACME WIDGETS INC"]})
    assert build._iso(recent["lo"]) == "1999-12-01"


def test_ipo_search_stops_at_the_nearest_earlier_ipo():
    s = seg(lo="2015-01-02")
    ipos = {"ACM": [(day("2010-05-01"), "Other Holdings"), (day("1990-03-01"), "Acme Widgets Inc")]}
    build.start_from_ipo("ACM", [s], ipos, {"1": ["ACME WIDGETS INC"]})
    assert build._iso(s["lo"]) == "2015-01-02" and not s.get("ipo_start")
    same_day = seg(lo="2025-06-13")
    ipos = {"AIRO": [(day("2025-06-13"), "AIRO Group Holdings"), (day("1999-01-05"), "AIRO GROUP HOLDINGS")]}
    build.start_from_ipo("AIRO", [same_day], ipos, {"1": ["AIRO GROUP HOLDINGS INC"]})
    assert build._iso(same_day["lo"]) == "2025-06-13"


def test_transition_stamp_on_the_old_issuer_does_not_block_its_start():
    old = seg("34088", verified_transition_date="2026-07-01")
    build.start_from_directory("XOM", [old], {"XOM": [(day("1999-12-01"), "Exxon Mobil Corp", build.NYSE_FLAG)]},
                               {"34088": ["EXXON MOBIL CORP"]})
    assert build._iso(old["lo"]) == "1999-12-01"
    new = seg("2115436", lo="2026-07-01", verified_transition_date="2026-07-01")
    build.start_from_directory("XOM", [new], {"XOM": [(day("1999-12-01"), "Exxon Mobil Corp", build.NYSE_FLAG)]},
                               {"2115436": ["EXXON MOBIL CORP"]})
    assert build._iso(new["lo"]) == "2026-07-01"


def test_temporary_suffix_is_not_a_ticker_change():
    assert build.temporary_suffix_change("FNCB", "FNCBE") and build.temporary_suffix_change("MRVCD", "MRVC")
    assert not build.temporary_suffix_change("ABCW", "ABCWQ") and not build.temporary_suffix_change("GSIG", "NOVT")
    ev = pd.DataFrame([{"date": "2020-03-02", "event_type": "symbol_change", "old_ticker": "FNCB", "new_ticker": "FNCBE",
                        "cik": "", "form": "", "source": "change_pages"}])
    by_ticker, _, _ = build._event_index(ev)
    assert by_ticker == {}


def test_later_holder_start_is_not_pinned_to_a_change_years_earlier():
    first = seg("1", "2005-01-03", "2013-03-14")
    later = seg("2", "2024-07-31", "2026-11-12")
    later["lo_min"] = day("2013-03-15")
    ev = ({"BTC": [(day("2021-04-16"), "symbol_change_in", "PIFI")]}, {}, {})
    build._pin_boundaries("BTC", [first, later], ev, last_snapshot=day("2026-11-12"))
    assert build._iso(later["lo"]) == "2024-07-31"


def test_ci_installs_the_research_extra():
    from pathlib import Path
    wf = (Path(__file__).resolve().parents[1] / ".github" / "workflows" / "daily-update.yml").read_text()
    assert '.[dev,research]' in wf


def test_nasd_notice_rows_become_dated_sightings(tmp_path):
    import importlib.util, sys
    from pathlib import Path
    scripts = Path(__file__).resolve().parents[1] / "scripts"
    spec = importlib.util.spec_from_file_location("build_nasd_sightings", scripts / "build_nasd_sightings.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    base = {"source": "nasd_nms_notice", "document_id": "d", "source_url": "u", "related_ticker": "",
            "published_date": "1989-10-01", "effective_date_basis": "explicit_row_change_date"}
    frame = pd.DataFrame([
        {**base, "ticker": "SAXO", "name": "Saxon Oil", "announced_effective_date": "1989-08-21",
         "claim_type": "announced_symbol_or_name_change", "transition_role": "outgoing"},
        {**base, "ticker": "HWEC", "name": "Howell Energy", "announced_effective_date": "1989-08-21",
         "claim_type": "announced_symbol_or_name_change", "transition_role": "incoming"},
        {**base, "ticker": "ACMEW", "name": "Acme Corp Wts", "announced_effective_date": "1989-08-01",
         "claim_type": "reported_nms_designation_claim", "transition_role": ""},
        {**base, "ticker": "PEND", "name": "Pending Inc", "announced_effective_date": "",
         "claim_type": "pending_nms_designation_claim", "transition_role": ""}])
    out = mod.build(frame)
    assert out[["ticker", "date"]].values.tolist() == [["HWEC", "1989-08-21"], ["SAXO", "1989-08-20"]]
    out.to_parquet(tmp_path / build.NASD_FILE)
    (tmp_path / build.DIRECTORY_FILE).write_bytes(b"")
    sightings = build.directory_sightings(tmp_path / "missing.parquet", tmp_path / "missing2.parquet")
    assert sightings["SAXO"] == [(day("1989-08-20"), "Saxon Oil", build.NASD_FLAG, "NASDAQ")]


@pytest.mark.parametrize("printed,known", [
    ("IBM CORP", ["INTERNATIONAL BUSINESS MACHINES CORP"]),
    ("ROHR INDS INC", ["ROHR INDUSTRIES"]),
    ("T S R INC", ["TSR INC COM STK"]),
    ("PURECYCLE CORP", ["PURE CYCLE CORP"]),
    ("RIGHT MGMT CONSULTANTS", ["RIGHT MANAGEMENT CNSLTNTS"]),
    ("LASER MASTER INTL INC", ["LASER MASTER INTERNATIONAL INC"]),
    ("US Wireless Corp", ["U.S. WIRELESS CORP"]),
])
def test_abbreviated_list_names_match(printed, known):
    assert build._same_company(printed, known)


def test_spellings_of_one_company_are_one_owner():
    frame = pd.DataFrame([
        {"ticker": "RHR", "company": "ROHR INDS INC", "date": "1993-05-22", "exchange": "NYSE", "cik": "", "item": "a"},
        {"ticker": "RHR", "company": "ROHR INDUSTRIES", "date": "1994-02-18", "exchange": "NYSE", "cik": "", "item": "b"},
        {"ticker": "RHR", "company": "ROHR INC", "date": "1995-01-12", "exchange": "", "cik": "", "item": "c"}])
    owners = list(build._unknown_owners(frame, {"RHR": []}, {"RHR": set()}, {}))
    assert len(owners) == 1 and len(owners[0][1]["days"]) == 3


def test_a_later_holder_can_start_earlier_but_not_before_the_previous_one():
    early = seg("NAME:STEELSET", "1976-12-01", "1977-11-30")
    sears = seg("319256", "2003-10-02", "2005-03-24")
    sightings = {"S": [(day("1990-07-29"), "SEARS ROEBUCK & CO", build.LIST_FLAG),
                       (day("1977-06-01"), "SEARS ROEBUCK & CO", build.LIST_FLAG)]}
    build.start_from_directory("S", [sears], sightings, {"319256": ["SEARS ROEBUCK & CO"]},
                               floor=early["hi"] + 1)
    assert build._iso(sears["lo"]) == "1990-07-29"


def test_factbook_reocr_rows_keep_edition_dates_and_reject_bad_symbols(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "fb", Path(__file__).resolve().parents[1] / "scripts" / "backfill_nasdaq_factbook.py")
    fb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fb)
    path = tmp_path / "reocr.csv"
    pd.DataFrame({"item": ["micro_IA40706920_0415", "micro_IA40706920_0415", "unknown_item"],
                  "date": ["1985-12-31", "1985-12-31", "1985-12-31"],
                  "ticker": ["MSFT", "MS1", "AAPL"],
                  "company": ["Microsoft Corp", "Morgan", "Apple Computer"]}).to_csv(path, index=False)
    rows = fb.reocr_rows(path)
    assert rows.to_dict("records") == [{"edition": 1986, "date": "1985-12-31", "ticker": "MSFT",
                                        "printed_name": "Microsoft Corp"}]


def test_current_name_counts_after_the_last_former_name():
    dated = {"34088": [(day("1980-01-01"), day("1999-11-30"), "EXXON CORP")]}
    assert "EXXON MOBIL CORP" in build._names_at("34088", day("2000-06-01"), ["EXXON MOBIL CORP"], dated)
    assert "EXXON MOBIL CORP" not in build._names_at("34088", day("1990-06-01"), ["EXXON MOBIL CORP"], dated)


def test_rejoin_same_issuer_after_start_extension():
    a = seg("789019", "1986-03-13", "1995-12-31")
    b = seg("789019", "1996-03-20", "2026-11-14")
    c = seg("111", "2026-11-15", "2026-11-16")
    out = build.rejoin_same_issuer([a, b, c])
    assert [(build._iso(s["lo"]), build._iso(s["hi"])) for s in out] == [
        ("1986-03-13", "2026-11-14"), ("2026-11-15", "2026-11-16")]
    assert out[0]["inferred_days"] == a["inferred_days"] + b["inferred_days"] + 79
    assert build._iso(a["hi"]) == "1995-12-31"          # inputs untouched


def _script(name):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parents[1] / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_nyse_factbook_ticker_by_name_needs_one_ticker_on_the_right_side():
    nfb = _script("build_nyse_factbook_events")
    index = {"BEAR": [(day("1986-06-30"), "BSC", "BEAR STEARNS COS INC")],
             "ALLIED": [(day("1984-06-30"), "ALS", "ALLIED STORES CORP"),
                        (day("1985-06-30"), "ALD", "ALLIED STORES CORP")]}
    assert nfb.ticker_by_name("Bear Stearns Companies Inc", day("1985-10-29"), "listing", index) == "BSC"
    assert nfb.ticker_by_name("Bear Stearns Companies Inc", day("1987-10-29"), "listing", index) == ""   # seen before a listing
    assert nfb.ticker_by_name("Allied Stores Corp", day("1986-01-02"), "removal", index) == ""          # two tickers


def test_name_based_cik_needs_the_name_held_at_the_period_start():
    index = build._NameIndex({"19617": ["CHASE MANHATTAN CORP /DE/", "CHEMICAL BANKING CORP"]},
                             {("CHASE MANHATTAN", "19617"): "1996-10-17"})
    lifetimes = {"19617": ("1970-01-01", "2026-11-13")}
    assert index.find("CHASE MANHATTAN", "1988-10-19", "2001-03-12", lifetimes) == ""
    assert index.find("CHASE MANHATTAN", "1996-01-02", "2001-03-12", lifetimes) == "19617"


def test_curated_primary_claims_become_runs():
    cur = _script("build_curated_primary")
    frame = pd.read_csv(cur.REFERENCE, dtype=str, keep_default_na=False)
    out = cur.claims_to_runs(frame)
    googl = out[(out.ticker == "GOOGL") & (out.cik == "1288776")].iloc[0]
    assert (googl.first_seen, googl.last_seen, googl["name"]) == ("2014-04-03", "2015-10-01", "Google Inc.")
    bad = frame.head(1).assign(first_seen="2015-01-01", last_seen="2014-01-01")
    with pytest.raises(ValueError):
        cur.claims_to_runs(bad)


def test_public_export_drops_cusip_keys_at_any_depth():
    pub = _script("export_public")
    value = {"lines": [{"cusip": "38259P508", "ticker": "GOOG", "meta": {"class_cusip": "x", "a": 1}}]}
    assert pub.without_cusip(value) == {"lines": [{"ticker": "GOOG", "meta": {"a": 1}}]}


def test_magazine_rows_confirm_but_never_stop_a_walk_back():
    mobil = seg("67716", "1993-01-04", "1999-11-30")
    sightings = {"MOB": [(day("1990-07-29"), "MOBIL CORP", build.LIST_FLAG),
                         (day("1982-05-10"), "Monsanto", build.MAGAZINE_FLAG, "NYSE"),
                         (day("1980-01-31"), "MOBIL CORP", build.MAGAZINE_FLAG, "")]}
    build.start_from_directory("MOB", [mobil], sightings, {"67716": ["MOBIL CORP"]})
    assert build._iso(mobil["lo"]) == "1980-01-31"


def test_a_dead_company_is_not_hidden_by_a_much_later_lookalike():
    frame = pd.DataFrame([
        {"ticker": "MOB", "company": "MOBIL CORP", "date": "1989-07-01", "exchange": "NYSE", "cik": "", "item": "a"},
        {"ticker": "MOB", "company": "Mobil Corp", "date": "1999-01-26", "exchange": "NYSE", "cik": "", "item": "b"}])
    known, ciks = {"MOB": ["Mobilicom Ltd"]}, {"MOB": {"1898643"}}
    late = list(build._unknown_owners(frame, known, ciks, {"MOB": day("2022-10-03")}))
    assert len(late) == 1                       # Mobil 1989-1999 is a company of its own
    soon = list(build._unknown_owners(frame, known, ciks, {"MOB": day("1999-06-01")}))
    assert soon == []                           # right after the lists: maybe the same company renamed
