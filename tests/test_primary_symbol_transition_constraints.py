"""A documented symbol transition overrides only its named filer's early proxy."""
from datetime import date

import pandas as pd
import pytest

from ticker_afterlife import start_constraints as sc


def day(value):
    return date.fromisoformat(value).toordinal()


def segment(cik="796505", start="1996-05-01", end="2026-11-15"):
    return {"issuer": cik, "lo": day(start), "lo_min": day("1990-01-01"), "hi": day(end),
            "inferred_days": 300, "ipo_start": True, "directory_start": True}


def record(kind="primary_symbol_transition", url="https://ir.seeclearfield.com/sec-filings/annual.pdf"):
    return dict(ticker="CLFD", cik="796505", date="2008-01-02", constraint_kind=kind,
                source_url=url, evidence="Issuer filing explicitly dates APAT-to-CLFD transition")


def test_transition_strictly_floors_early_retrospective_metadata_only_for_named_filer():
    mine, other = segment(), segment(cik="999")
    claims = pd.DataFrame([dict(issuer="796505", start=day("1996-05-01"), source="massive_hist")])
    sc.apply("CLFD", [mine, other], claims, {"CLFD": [record()]})
    assert mine["lo"] == mine["lo_min"] == day("2008-01-02")
    assert mine["inferred_days"] == 0
    assert "ipo_start" not in mine and "directory_start" not in mine
    assert mine["start_date_basis"] == "primary_symbol_transition"
    assert other["lo"] == day("1996-05-01")


def test_transition_does_not_backfill_a_far_later_first_observation():
    mine = segment(start="2020-01-01")
    sc.apply("CLFD", [mine], pd.DataFrame(), {"CLFD": [record()]})
    assert mine["lo"] == mine["lo_min"] == day("2020-01-01")


def test_transition_cannot_apply_to_another_ticker_or_filer():
    mine = segment()
    sc.apply("OTHER", [mine], pd.DataFrame(), {"CLFD": [record()]})
    assert mine["lo"] == day("1996-05-01")
    other = segment(cik="999")
    sc.apply("CLFD", [other], pd.DataFrame(), {"CLFD": [record()]})
    assert other["lo"] == day("1996-05-01")


def test_transition_after_observed_end_fails_closed():
    mine = segment(end="2007-12-31")
    with pytest.raises(ValueError, match="beyond the observed segment end"):
        sc.apply("CLFD", [mine], pd.DataFrame(), {"CLFD": [record()]})


@pytest.mark.parametrize("host", ["investor.trueblue.com", "ir.seeclearfield.com", "www.sec.gov", "data.sec.gov"])
def test_only_explicit_native_hosts_are_accepted_for_transition(host):
    assert len(sc.validate(pd.DataFrame([record(url="https://" + host + "/filing")]))) == 1


@pytest.mark.parametrize("url", ["https://example.com/filing", "https://investor.trueblue.com.evil.test/filing",
                              "https://other.ir.seeclearfield.com/filing", "http://ir.seeclearfield.com/filing"])
def test_arbitrary_or_lookalike_hosts_fail_closed(url):
    with pytest.raises(ValueError):
        sc.validate(pd.DataFrame([record(url=url)]))


@pytest.mark.parametrize("kind", ["primary_first_trading_day", "primary_filing_observation_start", "current_observation_only"])
def test_transition_issuer_host_does_not_widen_other_kind_trust(kind):
    with pytest.raises(ValueError):
        sc.validate(pd.DataFrame([record(kind=kind)]))
