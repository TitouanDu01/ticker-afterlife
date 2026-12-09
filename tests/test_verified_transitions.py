import json

import pandas as pd
import pytest

from ticker_afterlife import build


def claim(ticker="DIS", cik="1744489", start="2003-10-02", end="2026-11-12", **kwargs):
    return {"ticker": ticker, "cik": cik, "raw_claim_cik": cik, "vendor_cik": cik, "figi": "",
            "name": "WALT DISNEY CO", "source": "massive_hist", "first_seen": start,
            "last_seen": end, "n_obs": 80, "cik_check": "ok", "weight": 1., **kwargs}


def test_both_sides_of_filing_coverage_cut_remain_heuristic():
    frame = pd.DataFrame([claim()])
    result = build.vet_cik_lifetimes(frame, {"1744489": ("2018-06-25", "2026-11-01")}, {})
    assert len(result) == 2
    assert result.cik_lifetime_heuristic.all()
    assert set(result.cik_check) == {"outside_lifetime", "ok"}


@pytest.mark.parametrize("ticker,old,new,day", [
    ("DIS", "1001039", "1744489", "2019-03-20"),
    ("GOOG", "1288776", "1652044", "2015-10-02"),
    ("GOOGL", "1288776", "1652044", "2015-10-02"),
    ("HTZ", "1364479", "1657853", "2016-06-30"),
])
def test_primary_transition_corrects_vendor_cik_and_preserves_raw_claim(ticker, old, new, day):
    ref = build.verified_issuer_transitions()
    f = pd.DataFrame([claim(ticker, new, cik_lifetime_heuristic=True)])
    result = build.apply_verified_issuer_transitions(f, ref)
    assert list(result.cik) == [old, new]
    assert result.iloc[0].last_seen == build._shift(day, -1)
    assert result.iloc[1].first_seen == day
    assert result.raw_claim_cik.eq(new).all()
    assert not result.cik_lifetime_heuristic.any()
    assert result.verified_transition_date.eq(day).all()
    assert result.verified_transition_url.str.startswith("https://www.sec.gov/Archives/").all()


def test_verified_transition_never_reassigns_unrelated_reused_ticker_issuer():
    f = pd.DataFrame([claim(cik="9999999")])
    result = build.apply_verified_issuer_transitions(f, build.verified_issuer_transitions())
    assert len(result) == 1 and result.iloc[0].cik == "9999999"
    assert result.iloc[0].verified_transition_date == ""


def test_verified_transition_does_not_override_suspect_wrong_name_claim():
    f = pd.DataFrame([claim(cik="", vendor_cik="1744489", raw_claim_cik="1744489", cik_check="suspect")])
    result = build.apply_verified_issuer_transitions(f, build.verified_issuer_transitions())
    assert result.iloc[0].cik == "" and result.iloc[0].verified_transition_date == ""


def test_primary_pin_restores_documented_boundary_after_generic_event_logic():
    d = build._d("2019-03-20")
    segs = [{"issuer": "1001039", "lo": d-1000, "lo_min": d-1000, "hi": d+10, "hi_max": d+20, "is_active": False},
            {"issuer": "1744489", "lo": d+50, "lo_min": d-300, "hi": d+500, "hi_max": d+500, "is_active": True}]
    build.pin_verified_issuer_transition("DIS", segs, build.verified_issuer_transitions(), d+500)
    assert segs[0]["hi"] == segs[0]["hi_max"] == d-1
    assert segs[1]["lo"] == segs[1]["lo_min"] == d
    assert segs[1]["verified_transition_date"] == "2019-03-20"
    metadata = build._claim_quality_metadata([], segs[1])
    assert metadata["boundary_basis"] == "primary_verified_corporate_effective_date"
    assert "not_trading_start" in metadata["verified_transition_basis"]


def test_primary_corporate_date_does_not_fill_long_unobserved_googl_gap():
    d = build._d("2015-10-02")
    segment = {"issuer": "1652044", "lo": build._d("2017-01-02"), "lo_min": build._d("2016-01-01"),
               "hi": build._d("2026-11-12"), "hi_max": build._d("2026-11-12"), "is_active": True}
    build.pin_verified_issuer_transition("GOOGL", [segment], build.verified_issuer_transitions(), build._d("2026-11-12"))
    assert segment["lo"] == build._d("2017-01-02")
    assert segment["verified_transition_date"] == "2015-10-02"


def test_quarantined_source_is_excluded_but_original_runs_can_be_reported(monkeypatch, tmp_path):
    monkeypatch.setattr(build.config, "STATE", tmp_path)
    (tmp_path/"source_assessments.json").write_text(json.dumps({"schema_version": 1, "sources": {
        "wb_sec_company_tickers": {"status": "quarantined", "reason": "documented stale issuer metadata",
                                  "source_urls": ["https://www.sec.gov/Archives/example"]}}}))
    stale = pd.DataFrame([claim("GOOG", "1288776", source="wb_sec_company_tickers")])
    monkeypatch.setattr(build, "load_runs", lambda s: stale if s == "wb_sec_company_tickers" else pd.DataFrame())
    preserved = build.quarantined_source_claims()
    assert len(preserved) == 1 and preserved.iloc[0].cik == "1288776"
    assert preserved.iloc[0].assessment_status == "quarantined"
    assert preserved.iloc[0].assessment_reason == "documented stale issuer metadata"


def test_reference_rejects_unverified_or_conflicting_manual_override(tmp_path):
    ref = build.verified_issuer_transitions()
    ref.loc[0, "verification_status"] = "guessed"
    path = tmp_path/"facts.csv"
    ref.to_csv(path,index=False)
    with pytest.raises(ValueError, match="primary verification"):
        build.verified_issuer_transitions(path)


def test_reference_cik_must_match_the_primary_filing_url(tmp_path):
    ref = build.verified_issuer_transitions()
    ref.loc[0, "new_cik"] = "12345"
    path = tmp_path/"facts.csv"
    ref.to_csv(path,index=False)
    with pytest.raises(ValueError, match="source CIK"):
        build.verified_issuer_transitions(path)


def test_quarantined_directory_cannot_vote_in_load_claims(monkeypatch):
    stale = pd.DataFrame([claim("ABC", "111", source="wb_sec_company_tickers")])
    fresh = pd.DataFrame([claim("ABC", "222", source="massive_hist")])
    monkeypatch.setattr(build, "CIK_SOURCES", {"wb_sec_company_tickers": 1., "massive_hist": 1.})
    monkeypatch.setattr(build, "source_assessments", lambda: {"wb_sec_company_tickers": {"status": "quarantined"}})
    monkeypatch.setattr(build, "load_runs", lambda s: stale if s == "wb_sec_company_tickers" else fresh)
    monkeypatch.setattr(build, "sec_lifetimes", lambda: {})
    claims = build.load_claims(sec_names={})
    assert claims.cik.tolist() == ["222"]
    assert claims.source.tolist() == ["massive_hist"]
