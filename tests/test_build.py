from datetime import date

import pandas as pd

import ticker_afterlife as ta
from ticker_afterlife import build
from ticker_afterlife.matching import name_score, normalize_name


def o(s):
    return date.fromisoformat(s).toordinal()


def claims(rows):
    return pd.DataFrame([{"issuer": i, "start": o(a), "end": o(b), "weight": w, "source": src}
                         for i, a, b, w, src in rows])


SEARS, SPRINT, S1 = "319256", "101830", "1583708"


def test_three_users_of_S_with_gaps():
    tc = claims([(SEARS, "2003-01-02", "2005-03-01", 1, "massive_hist"),
                 (SPRINT, "2005-10-03", "2020-03-02", 1, "massive_hist"),
                 (SPRINT, "2017-08-28", "2020-04-01", 1, "wb_sec_company_tickers"),
                 (S1, "2021-07-01", "2026-11-11", 1, "sec_daily")])
    segs = build._merge(build._vote(tc))
    assert [s["issuer"] for s in segs] == [SEARS, SPRINT, S1]
    assert segs[0]["hi_max"] == o("2005-10-02")     # Sears could have kept S until Sprint
    assert segs[1]["lo_min"] == o("2005-03-02")
    assert segs[1]["sources"] == {"massive_hist", "wb_sec_company_tickers"}


def test_rows_that_end_on_the_same_day_keep_the_order_of_the_lists():
    """Akeena Solar: three threshold lists over the counter, then six on the NASDAQ, all widened to the same dates."""
    rows = [{"ticker": f"T{i}", "issuer": str(i), "end": o("2008-12-03") + i * 37 % 101, "exchange": market, "name": f"{market} {i}",
             "cik": str(i), "figi": "", "sec_type": "", "vendor_cik": "", "cik_check": ""}
            for i in range(300) for market in ("OTC", "OTC", "OTC", "NASDAQ")]
    out = build._last_known(pd.DataFrame(rows))
    assert set(out["exchange"]) == {"NASDAQ"}
    names = build._issuer_names(pd.DataFrame(rows).assign(issuer=lambda d: "NAME:" + d["issuer"]))
    assert all(names[f"NAME:{i}"] == [f"NASDAQ {i}", f"OTC {i}"] for i in range(300))


def test_same_issuer_gap_is_bridged():
    tc = claims([(SPRINT, "2010-01-04", "2010-04-01", 1, "a"), (SPRINT, "2010-07-01", "2010-10-01", 1, "a")])
    segs = build._merge(build._vote(tc))
    assert len(segs) == 1 and segs[0]["inferred_days"] == o("2010-06-30") - o("2010-04-02") + 1


def test_overlap_counts_conflict_and_majority_wins():
    tc = claims([("1", "2020-01-01", "2020-12-31", 1, "a"), ("1", "2020-01-01", "2020-12-31", 1, "b"),
                 ("2", "2020-06-01", "2020-06-30", 1, "c")])
    segs = build._merge(build._vote(tc))
    assert len(segs) == 1 and segs[0]["issuer"] == "1" and segs[0]["conflict_days"] == 30


def test_symbol_change_event_pins_boundary():
    tc = claims([("10", "2020-01-01", "2020-03-01", 1, "a"), ("20", "2020-06-01", "2020-12-01", 1, "a")])
    segs = build._merge(build._vote(tc))
    ev = ({"OLD": [(o("2020-04-15"), "symbol_change_out", "NEW")]}, {}, {})
    build._pin_boundaries("OLD", segs, ev, last_snapshot=o("2020-12-01"))
    assert segs[0]["hi"] == o("2020-04-14") and segs[0]["end_reason"] == "ticker_change"
    assert segs[0]["next_ticker"] == "NEW" and segs[1]["lo_min"] == o("2020-04-15")
    assert segs[1]["is_active"]


def test_form25_pins_last_segment_end():
    tc = claims([("10", "2020-01-01", "2020-03-01", 1, "a")])
    segs = build._merge(build._vote(tc))
    ev = ({}, {"10": [(o("2020-03-11"), "delisting_exchange")]}, {})
    build._pin_boundaries("X", segs, ev, last_snapshot=o("2026-01-01"))
    assert segs[0]["end_reason"] == "delisting_exchange" and segs[0]["hi"] == o("2020-03-11")


def test_collision_risk_orders_cases():
    clean = build.collision_risk(1, 0, 0, 0.0)
    reused = build.collision_risk(3, 200, 0, 0.0)
    assert clean == 0 and reused > 80


def test_name_normalization_and_score():
    assert normalize_name("Agilent Technologies, Inc. Common Stock") == "AGILENT TECHNOLOGIES"
    assert name_score("AGILENT TECHNOLOGIES INC", "Agilent Technologies, Inc. Common Stock") > 0.95
    assert name_score("SEARS ROEBUCK CO", "SentinelOne, Inc. Class A Common Stock") < 0.6


IDENT = pd.DataFrame([
    {"ticker": "S", "cik": SEARS, "issuer_id": SEARS, "issuer_name": "SEARS ROEBUCK", "valid_from": "2003-01-02",
     "valid_to": "2005-03-01", "valid_from_min": "2003-01-02", "valid_to_max": "2005-10-02", "confidence": 0.9},
    {"ticker": "S", "cik": SPRINT, "issuer_id": SPRINT, "issuer_name": "SPRINT", "valid_from": "2005-10-03",
     "valid_to": "2020-04-01", "valid_from_min": "2005-03-02", "valid_to_max": "2021-06-30", "confidence": 0.9},
    {"ticker": "S", "cik": S1, "issuer_id": S1, "issuer_name": "SENTINELONE", "valid_from": "2021-07-01",
     "valid_to": None, "valid_from_min": "2020-04-02", "valid_to_max": None, "confidence": 0.9},
])
IDENT["_to"] = IDENT["valid_to"].fillna("9999-12-31")
IDENT["_to_max"] = IDENT["valid_to_max"].fillna("9999-12-31")


def test_resolve_statuses():
    assert ta.resolve("s", "2004-06-01", IDENT)["issuer_name"] == "SEARS ROEBUCK"
    assert ta.resolve("S", "2025-01-02", IDENT)["cik"] == S1
    gap = ta.resolve("S", "2005-06-01", IDENT)
    assert gap["status"] == "uncertain" and {c["cik"] for c in gap["candidates"]} == {SEARS, SPRINT}
    assert ta.resolve("S", "1999-01-04", IDENT)["status"] == "unknown"


def test_history_and_issuer():
    assert list(ta.history("S", IDENT)["cik"]) == [SEARS, SPRINT, S1]
    assert len(ta.issuer(int(SPRINT), IDENT)) == 1


def test_audit_flags_mixed_series():
    prices = pd.DataFrame({"ticker": ["S", "S", "S"], "date": ["2004-06-01", "2010-06-01", "2024-06-03"],
                           "close": [30.0, 5.0, 20.0]})
    out = ta.audit(prices, identity=IDENT)
    assert list(out["ta_cik"]) == [SEARS, SPRINT, S1]
    assert set(out["ta_flag"]) == {"mixed_issuers"}
    rep = ta.audit_report(out)
    assert rep.loc[0, "issuers"] == 3


def test_audit_cik_mismatch():
    df = pd.DataFrame({"ticker": ["S"], "date": ["2024-06-03"], "cik": [SPRINT]})
    assert ta.audit(df, cik_col="cik", identity=IDENT)["ta_flag"].iloc[0] == "cik_mismatch"


def test_successor_cik_is_not_a_different_company():
    assert build._relation(["EXXON MOBIL CORP"], ["ExxonMobil Holdings Corp"]) == "successor"
    assert build._relation(["NAVIENT CORP"], ["Navient Holdings, Inc."]) == "successor"
    assert build._relation(["SPRINT CORP"], ["SentinelOne, Inc."]) == "different_company"
    assert build.collision_risk(2, 0, 0, 0.0, n_companies=1) < build.collision_risk(2, 0, 0, 0.0, n_companies=2)


def test_vendor_cik_with_foreign_name_is_dropped():
    claims = pd.DataFrame([
        {"source": "massive_hist", "ticker": "WWVY", "cik": "732712", "figi": "", "name": "WARWICK VLY TEL CO"},
        {"source": "massive_hist", "ticker": "VZ", "cik": "732712", "figi": "", "name": "VERIZON COMMUNICATIONS"},
        {"source": "sec_daily", "ticker": "VZ", "cik": "732712", "figi": "", "name": "VERIZON"},
    ])
    out, table = build.vet_vendor_ciks(claims, {"732712": ["VERIZON COMMUNICATIONS INC", "BELL ATLANTIC CORP"]})
    assert list(out["cik_check"]) == ["suspect", "ok", ""]
    assert out.loc[0, "cik"] == "" and out.loc[0, "vendor_cik"] == "732712"
    assert out.loc[2, "cik"] == "732712"


def test_an_etf_never_has_the_number_of_the_company_that_had_its_ticker():
    """The lists give the LionShares ETF the number of Total, and "Total Return" looks like "TOTAL SE"."""
    rows = [("TOT", "879764", "TOTAL SE", "ADRC"), ("TOT", "879764", "LionShares U.S. Equity Total Return ETF", "ETF"),
            ("KBWB", "914208", "Invesco KBW Bank ETF", "ETF"),
            ("JFC", "888137", "JF CHINA REGION FUND INC", "CS"), ("JFC", "888137", "JPMorgan China Region Fund, Inc.", "FUND")]
    claims = pd.DataFrame(rows, columns=["ticker", "cik", "name", "sec_type"]).assign(source="massive_hist", figi="")
    out, table = build.vet_vendor_ciks(claims, {"879764": ["TOTAL SE", "TotalEnergies SE"], "914208": ["Invesco Ltd."],
                                                "888137": ["JF CHINA REGION FUND INC", "JPMorgan China Region Fund, Inc."]})
    assert list(out["cik_check"]) == ["ok", "suspect", "ok", "ok", "ok"]
    assert list(out["cik"]) == ["879764", "", "914208", "888137", "888137"]
    assert table.set_index("name")["cik_check"]["LionShares U.S. Equity Total Return ETF"] == "suspect"


def test_api_accepts_identity_without_helper_columns():
    raw = IDENT.drop(columns=["_to", "_to_max"]).assign(valid_to=lambda d: d["valid_to"].fillna(""))
    assert ta.resolve("S", "2025-01-02", raw)["cik"] == S1


def test_figi_only_issuer_is_not_a_cik_mismatch():
    ident = IDENT.copy()
    ident.loc[2, "cik"] = ""
    df = pd.DataFrame({"ticker": ["S"], "date": ["2024-06-03"], "cik": [SPRINT]})
    assert ta.audit(df, cik_col="cik", identity=ident)["ta_flag"].iloc[0] != "cik_mismatch"


def test_vote_tie_goes_to_sec():
    tc = claims([("999", "2020-01-01", "2020-12-31", 1, "sec_daily"),
                 ("1000", "2020-01-01", "2020-12-31", 1, "massive_hist")])
    assert build._merge(build._vote(tc))[0]["issuer"] == "999"


def test_lagged_symbol_change_still_pins():
    tc = claims([("10", "2020-01-01", "2020-04-17", 1, "a"), ("20", "2020-06-01", "2020-12-01", 1, "a")])
    segs = build._merge(build._vote(tc))
    ev = ({"OLD": [(o("2020-04-15"), "symbol_change_out", "NEW")]}, {}, {})
    build._pin_boundaries("OLD", segs, ev, last_snapshot=o("2020-12-01"))
    assert segs[0]["hi"] == o("2020-04-14")


def test_listing_event_pins_first_start_but_old_listing_does_not_widen():
    tc = claims([("10", "2004-01-02", "2010-01-04", 1, "massive_hist")])
    segs = build._merge(build._vote(tc))
    ev = ({"NEW": [(o("1998-05-04"), "listing", ""), (o("2003-11-20"), "listing", "")]}, {}, {})
    build._pin_boundaries("NEW", segs, ev, last_snapshot=o("2026-01-01"))
    assert segs[0]["lo"] == o("2003-11-20") and segs[0]["lo_min"] == o("2003-11-20")


def test_tiingo_ticker_end_pins_end():
    tc = claims([("10", "2004-01-02", "2010-01-04", 1, "massive_hist")])
    segs = build._merge(build._vote(tc))
    ev = ({"OLD": [(o("2010-02-15"), "ticker_end", "")]}, {}, {})
    build._pin_boundaries("OLD", segs, ev, last_snapshot=o("2026-01-01"))
    assert segs[0]["hi"] == o("2010-02-15") and segs[0]["end_reason"] == "ticker_end"


def _vendor_run(cik, name, first, last):
    return {"source": "massive_hist", "ticker": "DIS", "cik": cik, "figi": "F1", "key_name": "", "name": name,
            "exchange": "XNYS", "sec_type": "CS", "first_seen": first, "last_seen": last, "n_obs": 10,
            "weight": 1.0, "vendor_cik": cik, "cik_check": "ok"}


def test_vendor_cik_before_its_first_filing_goes_to_predecessor():
    claims = pd.DataFrame([_vendor_run("1744489", "Walt Disney Co", "2003-10-02", "2026-10-02")])
    lifetimes = {"1744489": ("2018-06-25", "2026-10-30"), "1001039": ("1996-01-01", "2020-01-01")}
    names = {"1744489": ["Walt Disney Co"], "1001039": ["TWDC Enterprises 18 Corp.", "WALT DISNEY CO/"]}
    out = build.vet_cik_lifetimes(claims, lifetimes, names).sort_values("first_seen")
    assert list(out["cik"]) == ["1001039", "1744489"]
    assert list(out["cik_check"]) == ["relinked", "ok"]
    assert out.iloc[0]["last_seen"] == "2018-03-26" and out.iloc[1]["first_seen"] == "2018-03-27"


def test_vendor_cik_outside_lifetime_without_match_loses_cik_and_fund_is_not_a_match():
    claims = pd.DataFrame([_vendor_run("1364742", "Blackrock, Inc.", "2003-10-02", "2006-03-10")])
    lifetimes = {"1364742": ("2006-06-01", "2026-10-30"), "1062806": ("1998-06-04", "2026-10-26")}
    names = {"1364742": ["BlackRock Inc."], "1062806": ["BLACKROCK SERIES, INC."]}
    out = build.vet_cik_lifetimes(claims, lifetimes, names).sort_values("first_seen")
    assert list(out["cik"]) == ["", "1364742"]          # last week is inside the 90-day registration slack
    assert list(out["cik_check"]) == ["outside_lifetime", "ok"]


def test_old_edgar_cik_is_not_cut_before_1997():
    claims = pd.DataFrame([_vendor_run("1001039", "Walt Disney Co", "2003-10-02", "2019-03-01")])
    out = build.vet_cik_lifetimes(claims, {"1001039": ("1996-01-01", "2020-01-01")}, {})
    assert len(out) == 1 and out.iloc[0]["cik"] == "1001039"


def test_fill_missing_cik_by_name_skips_etfs(monkeypatch, tmp_path):
    monkeypatch.setattr(build.config, "STATE", tmp_path)
    monkeypatch.setattr(build, "sec_names_by_cik", lambda: {"877273": ["VANS INC"], "9": ["OTHER CO"]})
    monkeypatch.setattr(build, "sec_name_adoptions", lambda: {})
    monkeypatch.setattr(build, "sec_lifetimes", lambda: {"877273": ("1996-01-01", "2004-08-01"),
                                                         "9": ("1996-01-01", "2020-01-01")})
    ident = pd.DataFrame({"ticker": ["VANS", "XYZ"], "issuer_name": ["VANS INC", "VANS INC"],
                          "valid_from": ["2003-10-02", "2003-10-02"], "valid_to": ["2004-04-02", None],
                          "cik": ["", ""], "sec_type": ["CS", "ETF"]})
    out = build.fill_missing_ciks(ident, "2026-11-12")
    assert list(out["cik"]) == ["877273", ""]
    assert list(out["cik_source"]) == ["name_match", ""]
    assert (tmp_path / "name_cik_cache.parquet").exists()


def test_trust_form25_does_not_close_sibling_funds():
    tc = claims([("100", "2020-01-02", "2026-10-02", 1, "massive_hist")])
    segs = build._merge(build._vote(tc))
    ev = ({}, {"100": [(o("2026-10-30"), "delisting_exchange")]}, {})
    spans = {"100": [("AGG", o("2020-01-02"), o("2026-10-02")), ("XYZ", o("2020-01-02"), o("2026-10-02"))]}
    build._pin_boundaries("AGG", segs, ev, last_snapshot=o("2026-11-12"), cik_spans=spans)
    assert segs[0]["end_reason"] == ""
    alone = {"100": [("AGG", o("2020-01-02"), o("2026-10-02"))]}
    segs = build._merge(build._vote(tc))
    build._pin_boundaries("AGG", segs, ev, last_snapshot=o("2026-11-12"), cik_spans=alone)
    assert segs[0]["end_reason"] == "delisting_exchange"


def test_future_effective_date_does_not_close_issuer_early():
    tc = claims([("100", "2020-01-02", "2026-11-01", 1, "sec_daily")])
    segs = build._merge(build._vote(tc))
    ev = ({}, {"100": [(o("2026-11-19"), "delisting_exchange")]}, {})
    build._pin_boundaries("AAA", segs, ev, last_snapshot=o("2026-11-12"))
    assert segs[0]["hi"] == o("2026-11-01")
    assert segs[0]["end_reason"] == ""


def test_long_gap_of_same_issuer_is_not_bridged():
    tc = claims([("10", "2005-01-03", "2006-01-03", 1, "massive_hist"),
                 ("10", "2020-01-02", "2021-01-04", 1, "massive_hist")])
    segs = build._merge(build._vote(tc))
    assert len(segs) == 2 and segs[0]["inferred_days"] == 0


def test_backfill_end_stays_open_when_directory_still_lists_name():
    tc = claims([("10", "2004-01-02", "2026-10-02", 1, "massive_hist")])
    segs = build._merge(build._vote(tc))
    build._extend_censored("AAA", segs, {"massive_hist": o("2026-10-02")}, {"AAA": ["Acme Corp"]},
                           {"10": ["ACME CORP"]}, o("2026-11-12"))
    assert segs[0]["hi"] == o("2026-11-12")
    segs = build._merge(build._vote(tc))
    build._extend_censored("AAA", segs, {"massive_hist": o("2026-10-02")}, {"AAA": ["Other Thing Inc"]},
                           {"10": ["ACME CORP"]}, o("2026-11-12"))
    assert segs[0]["hi"] == o("2026-10-02")


def test_ticker_spellings_are_unified():
    from ticker_afterlife.symbols import canonical
    assert {canonical(x) for x in ["BRK-B", "BRK.B", "BRK/B"]} == {"BRK.B"}
    assert {canonical(x) for x in ["ABRpD", "ABR-PD", "ABR$D", "ABR.PRD", "ABR-P-D"]} == {"ABR.PRD"}
    assert canonical("AAC-UN") == canonical("AAC.U") and canonical("AAC-WT") == canonical("AAC.WS")
    assert canonical("BBAIW") == "BBAIW" and canonical("ACEL/ALFACELL CORP") == ""


def test_audit_accepts_float_and_missing_cik():
    ident = pd.DataFrame({"ticker": ["AAPL"], "segment": [1], "issuer_id": ["320193"], "cik": ["320193"],
                          "issuer_name": ["Apple"], "valid_from": ["2000-01-01"], "valid_to": [None],
                          "valid_from_min": ["2000-01-01"], "valid_to_max": [None]})
    df = pd.DataFrame({"ticker": ["AAPL", "AAPL", "AAPL"], "date": ["2020-01-02"] * 3,
                       "cik": [320193.0, float("nan"), 789.0]})
    out = ta.audit(df, cik_col="cik", identity=ident)
    assert list(out["ta_flag"]) == ["ok", "ok", "cik_mismatch"]


def _claim_rows(rows):
    return pd.DataFrame([{"source": src, "ticker": t, "cik": c, "first_seen": a, "last_seen": b}
                         for src, t, c, a, b in rows])


def test_undated_openfigi_claim_starts_after_cik_last_dated_claim():
    # Inacom-like: listed as INAC until 2000-06, OpenFIGI last ticker ICPXQ, filings to 2001-03
    c = _claim_rows([("massive_hist", "INAC", "100", "1998-01-02", "2000-06-30"),
                     ("openfigi_last", "ICPXQ", "100", "2000-03-01", "2001-03-01")])
    out = build.trim_undated_claims(c)
    row = out[out["source"] == "openfigi_last"].iloc[0]
    assert row["first_seen"] == "2000-07-01" and row["last_seen"] == "2001-03-01"


def test_undated_claim_dropped_when_ticker_has_dated_owner_or_no_room():
    c = _claim_rows([("sec_daily", "ABC", "1", "2010-01-01", "2012-12-31"),
                     ("openfigi_last", "ABC", "2", "2012-01-01", "2012-06-30"),     # ticker already owned
                     ("massive_hist", "XYZ", "3", "2010-01-01", "2013-01-01"),
                     ("openfigi_last", "XYZQ", "3", "2012-01-01", "2012-12-31")])   # CIK dated past its window
    out = build.trim_undated_claims(c)
    assert not out["source"].eq("openfigi_last").any()


def test_undated_only_period_is_flagged_and_capped():
    ident = pd.DataFrame([{"ticker": "ICPXQ", "segment": 1, "issuer_id": "100", "names_seen": "INACOM CORP",
                           "valid_from": "2000-07-01", "valid_to": "2001-03-01", "valid_to_max": "2001-03-01",
                           "is_active": False, "sources": "openfigi_last", "conflict_days": 0, "n_obs": 1,
                           "identity_quality_flags": "undated_last_ticker",
                           "boundary_basis": "sec_filing_window_of_undated_ticker"}])
    out, _ = build._finalize_identity(ident, o("2026-11-13"), {"ICPXQ": "2001-03-01"})
    assert out["confidence"].iloc[0] <= build.UNDATED_CONFIDENCE_CAP


def test_undated_claim_never_extends_a_dated_period_of_the_same_ticker_and_cik():
    # ATVI: dated until 2023-10-13, CIK still filing in 2024 -> the undated claim must go
    claims = _claim_rows([
        ("massive_hist", "ATVI", "718877", "2008-07-10", "2023-10-13"),
        ("openfigi_last", "ATVI", "718877", "2023-10-14", "2024-06-11"),
    ])

    out = build.trim_undated_claims(claims)

    assert list(out["source"]) == ["massive_hist"]


def test_undated_claim_is_placed_in_the_year_after_the_dated_listing():
    # Q ticker of a company delisted in 2009 that kept filing until 2021
    claims = _claim_rows([
        ("massive_hist", "GM", "40730", "2003-10-02", "2009-06-01"),
        ("openfigi_last", "MTLQQ", "40730", "2020-03-01", "2021-03-01"),
    ])

    out = build.trim_undated_claims(claims)
    row = out[out["source"] == "openfigi_last"].iloc[0]

    assert (row["first_seen"], row["last_seen"]) == ("2009-06-02", "2010-06-02")


def _named_rows(rows):
    return pd.DataFrame([{"source": src, "ticker": t, "cik": c, "name": n, "first_seen": a, "last_seen": b,
                          "weight": 1.0, "cik_check": "", "vendor_cik": c}
                         for src, t, c, n, a, b in rows])


def test_vendor_cik_contradicted_by_a_dated_list_is_corrected():
    claims = _named_rows([
        ("massive_hist", "ALXN", "1347178", "Alexion Pharmaceuticals", "2003-10-02", "2021-07-20"),
        ("regsho", "ALXN", "899866", "ALEXION PHARMACEUTICALS INC", "2007-03-01", "2007-03-20"),
        ("massive_hist", "OKAY", "5", "Okay Corp", "2003-10-02", "2021-07-20"),
        ("sec_daily", "OKAY", "5", "OKAY CORP", "2015-01-01", "2021-07-20"),
        ("regsho", "OKAY", "6", "OKAY CORP", "2007-03-01", "2007-03-20"),
        ("massive_hist", "REUS", "7", "Later Owner Inc", "2003-10-02", "2021-07-20"),
        ("regsho", "REUS", "8", "EARLIER DIFFERENT CO", "2007-03-01", "2007-03-20")])

    out = build.correct_vendor_ciks(claims).set_index(["source", "ticker"])

    assert out.loc[("massive_hist", "ALXN"), "cik"] == "899866"
    assert out.loc[("massive_hist", "ALXN"), "cik_check"] == "corrected_by_dated_name"
    assert out.loc[("massive_hist", "OKAY"), "cik"] == "5"        # an SEC source backs the vendor
    assert out.loc[("massive_hist", "REUS"), "cik"] == "7"        # names differ: a reuse, not an error


def test_undated_claim_takes_the_observed_trading_days():
    claims = _claim_rows([
        ("massive_hist", "SHLD", "1310067", "2005-03-28", "2018-10-23"),
        ("openfigi_last", "SHLDQ", "1310067", "2018-10-24", "2019-10-24"),
        ("openfigi_last", "NOSEEQ", "9", "2012-01-01", "2012-12-31")])
    claims["weight"] = 0.25
    seen = {"SHLDQ": [("2018-10-24", "2022-10-18")], "NOSEEQ": [("2001-01-01", "2001-02-01")]}

    out = build.date_from_observed(claims, seen, {}).set_index("ticker")

    assert tuple(out.loc["SHLDQ", ["source", "first_seen", "last_seen"]]) == (
        "openfigi_last_observed", "2018-10-24", "2022-10-18")
    assert tuple(out.loc["NOSEEQ", ["source", "first_seen"]]) == ("openfigi_last", "2012-01-01")


def test_observed_days_stop_at_another_issuer_and_at_the_filing_lifetime():
    claims = _claim_rows([
        ("regsho", "ABC", "1", "2008-03-01", "2008-03-10"),
        ("sec_daily", "ABC", "2", "2010-01-01", "2015-01-01"),
        ("regsho", "XYZ", "3", "2008-03-01", "2008-03-10")])
    claims["weight"] = 0.5
    seen = {"ABC": [("2007-01-01", "2012-01-01")], "XYZ": [("2007-01-01", "2020-01-01")]}

    out = build.date_from_observed(claims, seen, {"3": ("2005-01-01", "2009-01-01")})
    abc = out[(out["ticker"] == "ABC") & (out["source"] == "regsho")].iloc[0]
    xyz = out[out["ticker"] == "XYZ"].iloc[0]

    assert (abc["first_seen"], abc["last_seen"]) == ("2007-01-01", "2009-12-31")
    assert (xyz["first_seen"], xyz["last_seen"]) == ("2007-01-01", "2011-01-01")


def test_undated_claim_does_not_take_trading_days_of_a_dated_issuer():
    # WARR: an old company placed in 2020-21, the trading days are those of a 2021 SPAC
    claims = _claim_rows([
        ("openfigi_last", "WARR", "839871", "2020-02-04", "2021-02-22"),
        ("massive_hist", "WARR", "1820209", "2021-07-02", "2022-09-06")])
    claims["weight"] = 0.25

    out = build.date_from_observed(claims, {"WARR": [("2021-02-26", "2022-09-06")]}, {})

    assert list(out["source"]) == ["openfigi_last", "massive_hist"]
    assert out.iloc[0]["last_seen"] == "2021-02-22"


def test_tenk_mentions_drop_former_symbols_and_symbols_shared_by_two_filers():
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location(
        "compile_tenk", Path(__file__).resolve().parents[1] / "scripts" / "compile_tenk.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    mentions = pd.DataFrame([
        {"cik": "1", "year": 1996, "ticker": "ABC", "sentence": "traded under the symbol ABC."},
        {"cik": "1", "year": 1996, "ticker": "OLD", "sentence": "prior to June 1996 under the symbol OLD"},
        {"cik": "2", "year": 1996, "ticker": "PAR", "sentence": "the parent trades under the symbol PAR"},
        {"cik": "3", "year": 1996, "ticker": "PAR", "sentence": "listed under the symbol PAR"},
        {"cik": "9", "year": 1996, "ticker": "UNK", "sentence": "under the symbol UNK"}])

    out = module.claims(mentions, {"1": (), "2": (), "3": ()}, {"1": ["ABC CORP"]})

    assert out[["ticker", "cik", "first_seen", "last_seen", "name"]].values.tolist() == [
        ["ABC", "1", "1996-01-01", "1996-12-31", "ABC CORP"]]


def test_search_owner_contradicted_by_a_10k_statement_is_dropped():
    claims = _claim_rows([
        ("tenk_item5", "NKE", "320187", "2003-01-01", "2003-12-31"),
        ("edgar_fts", "NKE", "886137", "2003-07-01", "2003-07-01"),
        ("edgar_fts", "NKE", "320187", "2001-07-01", "2001-07-01"),
        ("edgar_fts", "ZZZ", "5", "2003-07-01", "2003-07-01")])

    out = build.drop_contradicted_search_claims(claims)

    assert list(zip(out["ticker"], out["cik"])) == [("NKE", "320187"), ("NKE", "320187"), ("ZZZ", "5")]
