"""Diagnostics must distinguish overlapping attribution from marginal truth."""
import json

import pandas as pd
import pytest

from ticker_afterlife.source_diagnostics import diagnose_sources, publisher_family, write_diagnostics


def frames():
    identity = pd.DataFrame([
        {"ticker": "ABC", "issuer_id": "1", "cik": "1", "sources": "sec_daily,wb_sec_ticker_txt,sec_daily"},
        {"ticker": "ABC", "issuer_id": "1", "cik": "1", "sources": "sec_daily"},
        {"ticker": "ABC", "issuer_id": "2", "cik": "2", "sources": "sec_daily,nasdaq_daily"},
        {"ticker": "XYZ", "issuer_id": "NAME:EXAMPLE", "cik": "", "sources": "mystery_feed",
         "identity_quality_flags": "undated_last_ticker"},
    ])
    evidence = pd.DataFrame([
        {"ticker": "ABC", "source": "ritter_ipo", "first_date": "2000-01-01", "last_date": "", "cusip": "012345678"},
        {"ticker": "NEW", "source": "ritter_ipo", "first_date": "2000-01-01", "last_date": "", "cusip": "012345678"},
        {"ticker": "NEW", "source": "ritter_ipo", "first_date": "2001-01-01", "last_date": "", "cusip": "012345678"},
        {"ticker": "NEW", "source": "csi_inventory", "first_date": "", "last_date": "", "cusip": ""},
        {"ticker": "BAD", "source": "csi_inventory", "first_date": "2000-02-30", "last_date": "", "cusip": "SHORT"},
        {"ticker": "MORE", "source": "quarantined_wb_sec_company_tickers", "first_date": "2000-01-01",
         "last_date": "", "cusip": ""},
    ])
    events = pd.DataFrame([
        {"source": "sec_forms", "date": "2020-01-01", "event_type": "delisting_exchange"},
        {"source": "finra_daily_list", "date": "2020-01-01", "event_type": "deletion_unconfirmed"},
        {"source": "tiingo", "date": "2020-01-01", "event_type": "price_coverage_end"},
    ])
    return identity, evidence, events


def test_periods_and_pairs_are_different_and_known_mirrors_do_not_inflate_family_counts():
    report = diagnose_sources(*frames())
    source = {r["name"]: r for r in report["sources"]}
    family = {r["name"]: r for r in report["families"]}
    assert source["sec_daily"]["identity_periods"] == 3
    assert source["sec_daily"]["identity_ticker_issuer_pairs"] == 2
    assert source["sec_daily"]["exclusive_identity_periods"] == 1
    assert source["sec_daily"]["exclusive_cik_identity_periods"] == 1
    assert family["sec"]["identity_periods"] == 3
    assert family["sec"]["exclusive_identity_periods"] == 2
    assert family["sec"]["exclusive_cik_identity_periods"] == 2
    assert family["sec"]["identity_tickers"] == 1
    assert source["mystery_feed"]["family_mapping_status"] == "unmapped"
    assert source["mystery_feed"]["exclusive_cik_identity_periods"] == 0
    assert source["mystery_feed"]["identity_undated_periods"] == 1


def test_evidence_only_is_recomputed_deduplicated_and_dates_remain_semantically_limited():
    report = diagnose_sources(*frames())
    source = {r["name"]: r for r in report["sources"]}
    ritter = source["ritter_ipo"]
    assert ritter["historical_evidence_rows"] == 3
    assert ritter["dated_cusip_evidence_rows"] == 3
    assert ritter["evidence_only_tickers"] == 1
    assert ritter["evidence_only_dated_cusip_tickers"] == 1
    assert source["csi_inventory"]["undated_evidence_rows"] == 2
    assert source["csi_inventory"]["invalid_date_evidence_rows"] == 1
    assert source["csi_inventory"]["cusip_format_evidence_rows"] == 0
    assert report["summary"]["evidence_only_tickers"] == 3
    assert report["acquisition_priorities"][0]["name"] == "ritter_ipo"
    assert "quarantined_claim_validation" in {r["review_action"] for r in report["acquisition_priorities"]}


def test_events_report_unconfirmed_and_price_coverage_without_claiming_effective_truth():
    report = diagnose_sources(*frames())
    source = {r["name"]: r for r in report["sources"]}
    assert source["finra_daily_list"]["unconfirmed_events"] == 1
    assert source["tiingo"]["coarse_or_price_coverage_events"] == 1
    assert source["sec_forms"]["calendar_dated_events"] == 1
    assert source["sec_forms"]["historical_evidence_rows"] == 0
    recovery = next(r for r in report["acquisition_priorities"] if r["name"] == "finra_daily_list")
    assert recovery["review_action"] == "effective_date_recovery"


def test_preserved_quarantined_dates_are_counted_after_canonical_endpoints_are_cleared():
    identity, evidence, events = frames()
    evidence = pd.concat([evidence, pd.DataFrame([
        {"ticker": "NEW", "source": "csi_inventory", "first_date": "", "last_date": "",
         "raw_first_date": "not-a-date", "raw_last_date": "", "date_quality": "invalid_date_quarantined"},
        {"ticker": "BAD", "source": "csi_inventory", "first_date": "", "last_date": "",
         "raw_first_date": "2020-01-02", "raw_last_date": "2020-01-01"},
    ])], ignore_index=True)
    row = next(r for r in diagnose_sources(identity, evidence, events)["sources"] if r["name"] == "csi_inventory")
    assert row["invalid_date_evidence_rows"] == 3
    assert row["invalid_canonical_date_evidence_rows"] == 1
    assert row["quarantined_date_evidence_rows"] == 2
    assert row["dated_evidence_rows"] == 0


def test_stale_universe_is_reported_and_does_not_override_current_identity_inputs():
    universe = pd.DataFrame({"ticker": ["OLD"], "has_resolved_identity": [True]})
    report = diagnose_sources(*frames(), universe=universe)
    assert report["summary"]["identity_tickers"] == 2
    assert report["warnings"] == [{"code": "universe_identity_inventory_stale", "identity_tickers": 2,
        "universe_identity_tickers": 1, "missing_identity_tickers_in_universe": 2,
        "extra_identity_tickers_in_universe": 1}]


def test_known_publisher_buckets_do_not_change_the_build_vote_policy():
    assert publisher_family("tenk_item5") == ("sec", True)
    assert publisher_family("sec_fiche") == ("sec", True)
    assert publisher_family("regsho") == ("nasdaq", True)
    assert publisher_family("rr_symbols") == ("nasdaq", True)
    assert publisher_family("never_seen") == ("unmapped:never_seen", False)


def test_reports_are_json_serializable_and_do_not_mutate_inputs(tmp_path):
    data = frames()
    original = [f.copy(deep=True) for f in data]
    report = diagnose_sources(*data)
    write_diagnostics(report, tmp_path)
    saved = json.loads((tmp_path / "source_diagnostics.json").read_text(encoding="utf-8"))
    assert saved == report
    csv = pd.read_csv(tmp_path / "source_diagnostics.csv")
    assert len(csv) == len(report["sources"]) + len(report["families"])
    for current, before in zip(data, original):
        pd.testing.assert_frame_equal(current, before)


def test_empty_valid_tables_are_supported_and_missing_schema_is_rejected():
    report = diagnose_sources(*(f.iloc[:0] for f in frames()))
    assert report["sources"] == report["families"] == report["acquisition_priorities"] == []
    with pytest.raises(ValueError, match="issuer_id"):
        identity, evidence, events = frames()
        diagnose_sources(identity.drop(columns="issuer_id"), evidence, events)
