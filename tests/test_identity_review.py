"""Regression cases from the identity/evidence quality review."""
from datetime import date

import pandas as pd

from ticker_afterlife import build, historical, matching, symbols


def ordinal(day):
    return date.fromisoformat(day).toordinal()


def claim(issuer, source, start="2020-01-01", end="2020-12-31"):
    return {"issuer": issuer, "source": source, "weight": 1.0,
            "start": ordinal(start), "end": ordinal(end)}


def test_duplicate_claims_from_one_publisher_do_not_outvote_sec():
    claims = pd.DataFrame([claim("vendor", "massive_hist"), claim("vendor", "massive_hist"),
                           claim("sec", "sec_daily")])
    pieces = build._vote(claims)
    assert pieces[0]["issuer"] == "sec"
    assert pieces[0]["conflict"]


def test_archived_mirrors_do_not_supply_independent_votes():
    claims = pd.DataFrame([claim("sec", "wb_sec_company_tickers"), claim("sec", "wb_sec_ticker_txt"),
                           claim("other", "massive_hist"), claim("other", "nasdaq_com")])
    assert build._vote(claims)[0]["issuer"] == "other"


def test_confidence_counts_primary_publishers_instead_of_mirrors():
    base = {"lo": ordinal("2020-01-01"), "hi": ordinal("2020-12-31"), "conflict_days": 0}
    alone = build._confidence({**base, "sources": {"sec_daily"}}, 5)
    mirrors = build._confidence({**base, "sources": {"sec_daily", "wb_sec_company_tickers", "wb_sec_ticker_txt"}}, 5)
    assert alone == mirrors
    assert build.source_families({"rr_symbols", "nasdaq_daily", "wb_nasdaq_traded"}) == {"nasdaq"}


def test_recent_observations_do_not_hide_effective_delisting():
    segs = build._merge(build._vote(pd.DataFrame([claim("123", "sec_daily", end="2020-12-30")])))
    event = ({"ABC": [(ordinal("2020-12-31"), "deletion", "")]}, {}, {})
    build._pin_boundaries("ABC", segs, event, ordinal("2020-12-31"))
    assert not segs[0]["is_active"]
    assert segs[0]["hi"] == ordinal("2020-12-31")
    assert segs[0]["end_reason"] == "deletion"


def test_future_delisting_retains_current_active_status():
    segs = build._merge(build._vote(pd.DataFrame([claim("123", "sec_daily")])))
    event = ({}, {"123": [(ordinal("2021-01-07"), "delisting_exchange")]}, {})
    build._pin_boundaries("ABC", segs, event, ordinal("2020-12-31"))
    assert segs[0]["is_active"]
    assert segs[0]["end_reason"] == ""


def test_legacy_tiingo_coverage_dates_cannot_pin_boundaries():
    events = pd.DataFrame([
        {"date": "2020-01-01", "event_type": "listing", "source": "tiingo", "new_ticker": "ABC"},
        {"date": "2020-12-31", "event_type": "ticker_end", "source": "tiingo", "old_ticker": "ABC"},
    ]).fillna("")
    assert build._event_index(events) == ({}, {}, {})


def test_coarse_listing_is_an_uncertainty_bound_only():
    segs = build._merge(build._vote(pd.DataFrame([claim("123", "sec_daily", start="2020-06-01")])))
    event = ({"ABC": [(ordinal("2020-01-01"), "listing_coarse", "")]}, {}, {})
    build._pin_boundaries("ABC", segs, event, ordinal("2020-12-31"))
    assert segs[0]["lo"] == ordinal("2020-06-01")
    assert segs[0]["lo_min"] == ordinal("2020-01-01")


def test_coarse_end_claim_cannot_pin_an_exact_delisting_date():
    segs = build._merge(build._vote(pd.DataFrame([claim("123", "sec_daily", end="2020-11-01")])))
    event = ({"ABC": [(ordinal("2020-12-31"), "ticker_end_coarse", "")]}, {}, {})
    build._pin_boundaries("ABC", segs, event, ordinal("2022-01-01"))
    assert segs[0]["hi"] == ordinal("2020-11-01")
    assert segs[0]["end_reason"] == ""


def test_subset_name_does_not_prove_successor_company():
    assert matching.name_score("FIRST NATIONAL", "FIRST NATIONAL BANK") == 1
    assert build._relation(["FIRST NATIONAL"], ["FIRST NATIONAL BANK"]) == "different_company"


def test_censored_old_snapshot_cannot_infer_decades_of_continuity():
    segs = build._merge(build._vote(pd.DataFrame([claim("123", "edgar_fts", start="2001-01-01", end="2003-01-01")])))
    build._extend_censored("ABC", segs, {"edgar_fts": ordinal("2003-01-01")},
                           {"ABC": ["ACME CORP"]}, {"123": ["ACME CORP"]}, ordinal("2026-11-12"))
    assert segs[0]["hi"] == ordinal("2003-01-01")


def test_missing_scalar_does_not_become_nan_ticker():
    for value in (None, float("nan"), pd.NA, pd.NaT):
        assert symbols.canonical(value) == ""
    assert symbols.canonical("NAN") == "NAN"


def test_name_directory_also_checks_this_tickers_own_name():
    ident = pd.DataFrame([{"ticker": "ABC", "issuer_name": "SPECIFIC ALPHA FUND", "names_seen": "OTHER BETA FUND",
                           "valid_from": "2020-01-01", "valid_to": None, "exchange": "", "sources": "massive_hist",
                           "n_sources": 1}])
    runs = pd.DataFrame([{"ticker": "ABC", "name": "SPECIFIC ALPHA FUND", "exchange": "NASDAQ",
                          "first_seen": "2020-01-01", "last_seen": "2020-12-31", "source": "nasdaq_daily"}])
    out = matching.attach_name_sources(ident, [runs])
    assert out.loc[0, "name_source_hits"] == 1
    assert out.loc[0, "n_sources"] == 2


def test_final_summary_uses_enriched_identity_and_source_counts():
    rows = []
    for segment, issuer, name, start, end in [
        (1, "123", "ACME INC", "2019-01-01", "2019-12-31"),
        (2, "123", "ACME INC", "2020-01-01", "2020-12-31"),
    ]:
        rows.append({"ticker": "ABC", "segment": segment, "issuer_id": issuer, "names_seen": name,
                     "valid_from": start, "valid_to": end, "valid_to_max": end, "is_active": False,
                     "sources": "massive_hist,nasdaq_daily", "n_sources": 1, "n_obs": 4,
                     "confidence": 0.1, "conflict_days": 0})
    identity, summary = build._finalize_identity(pd.DataFrame(rows), ordinal("2020-12-31"), {"ABC": "2020-12-31"})
    assert summary.loc[0, "n_issuers"] == 1
    assert summary.loc[0, "n_segments"] == 2
    assert summary.loc[0, "single_source_share"] == 0
    assert not summary.loc[0, "reused"]
    assert identity.loc[1, "relation_to_previous"] == "same_issuer"
    assert list(identity["n_sources"]) == [2, 2]
    assert identity["confidence"].min() > 0.1


def test_open_period_name_match_cache_rechecks_lifetime_as_time_passes(monkeypatch, tmp_path):
    monkeypatch.setattr(build.config, "STATE", tmp_path)
    monkeypatch.setattr(build, "sec_names_by_cik", lambda: {"123": ["ACME INC"]})
    monkeypatch.setattr(build, "sec_lifetimes", lambda: {"123": ("1996-01-01", "2010-01-01")})
    monkeypatch.setattr(build, "sec_name_adoptions", lambda: {})
    identity = pd.DataFrame([{"ticker": "ABC", "issuer_name": "ACME INC", "issuer_id": "NAME:ACME",
                              "valid_from": "2005-01-01", "valid_to": None, "cik": "", "sec_type": "CS"}])
    first = build.fill_missing_ciks(identity, "2011-01-01")
    assert first.loc[0, "cik"] == first.loc[0, "issuer_id"] == "123"
    assert first.loc[0, "identity_quality_flags"] == "name_based_cik"
    second = build.fill_missing_ciks(identity, "2020-01-01")
    assert second.loc[0, "cik"] == ""


def test_lifetime_heuristic_metadata_only_marks_overlapping_periods():
    spans = [(ordinal("2020-01-01"), ordinal("2020-12-31"))]
    metadata = build._claim_quality_metadata(spans, {"lo": ordinal("2020-02-01"), "hi": ordinal("2020-03-01")})
    assert metadata["identity_quality_flags"] == "cik_lifetime_heuristic"
    assert metadata["boundary_basis"] == "filing_coverage_heuristic"
    clean = build._claim_quality_metadata(spans, {"lo": ordinal("2022-02-01"), "hi": ordinal("2022-03-01")})
    assert clean["identity_quality_flags"] == ""


def test_finalization_cannot_overwrite_lifetime_heuristic_confidence_cap():
    identity = pd.DataFrame([{
        "ticker": "ABC", "segment": 1, "issuer_id": "123", "names_seen": "ACME", "valid_from": "2020-01-01",
        "valid_to": "2020-12-31", "valid_to_max": "2020-12-31", "is_active": False,
        "sources": "sec_daily,massive_hist,nasdaq_daily", "n_obs": 10000, "conflict_days": 0,
        "identity_quality_flags": "cik_lifetime_heuristic,name_based_cik", "boundary_basis": "observation_bounds",
    }])
    finalized, _ = build._finalize_identity(identity, ordinal("2020-12-31"), {"ABC": "2020-12-31"})
    assert finalized.loc[0, "confidence"] == build.LIFETIME_HEURISTIC_CONFIDENCE_CAP
    assert finalized.loc[0, "boundary_basis"] == "filing_coverage_heuristic"
    assert "cik_lifetime_heuristic" in finalized.loc[0, "identity_quality_flags"]


def test_batched_finalization_preserves_arrow_input_and_duplicate_indexes():
    base = {"ticker": "ABC", "issuer_id": "123", "names_seen": "ACME", "is_active": False,
            "sources": "sec_daily,massive_hist,nasdaq_daily", "n_obs": 10000, "conflict_days": 0,
            "boundary_basis": "observation_bounds", "confidence": 0.99}
    identity = pd.DataFrame([
        {**base, "segment": 1, "valid_from": "2019-01-01", "valid_to": "2019-12-31", "valid_to_max": "2019-12-31",
         "identity_quality_flags": "cik_lifetime_heuristic"},
        {**base, "segment": 2, "valid_from": "2020-01-01", "valid_to": "2020-12-31", "valid_to_max": "2020-12-31",
         "identity_quality_flags": ""},
    ], index=[7, 7])
    for column in ("ticker", "issuer_id", "names_seen", "sources", "boundary_basis", "identity_quality_flags"):
        identity[column] = identity[column].astype("string[pyarrow]")
    finalized, summary = build._finalize_identity(identity, ordinal("2020-12-31"), {"ABC": "2020-12-31"})
    assert list(finalized.index) == [7, 7]
    assert list(finalized["relation_to_previous"]) == ["", "same_issuer"]
    assert list(finalized["confidence"]) == [0.6, 1.0]
    assert list(identity["confidence"]) == [0.99, 0.99]
    assert list(identity["boundary_basis"]) == ["observation_bounds", "observation_bounds"]
    assert summary.loc[0, "n_issuers"] == 1


def test_historical_evidence_preserves_provenance_and_quarantines_bad_dates(monkeypatch, tmp_path):
    monkeypatch.setattr(historical.config, "OUT", tmp_path)
    monkeypatch.setattr(historical.config, "RAW", tmp_path)
    monkeypatch.setattr(historical.config, "RUNS", tmp_path)
    monkeypatch.setattr(historical.config, "STATE", tmp_path)
    pd.DataFrame([
        {"ticker": "ABC", "source": "inventory", "first_date": "http://www", "last_date": "2020-12-31",
         "evidence_kind": "delisted_inventory", "source_url": "https://example.org/list"},
        {"ticker": "DEF", "source": "inventory", "first_date": "2021-01-01", "last_date": "2020-01-01"},
    ]).to_parquet(tmp_path / "additional_listings.parquet", index=False)
    evidence = historical.build_evidence().set_index("ticker")
    assert evidence.loc["ABC", "first_date"] == ""
    assert evidence.loc["ABC", "raw_first_date"] == "http://www"
    assert evidence.loc["ABC", "source_url"] == "https://example.org/list"
    assert evidence.loc["ABC", "evidence_kind"] == "delisted_inventory"
    assert evidence.loc["DEF", "first_date"] == evidence.loc["DEF", "last_date"] == ""
    assert evidence.loc["DEF", "date_quality"] == "inverted_dates_quarantined"
