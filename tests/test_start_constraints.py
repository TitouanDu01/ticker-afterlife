from datetime import date

import pandas as pd
import pytest

from ticker_afterlife import build, scope, start_constraints as sc


def ordinal(day):
    return date.fromisoformat(day).toordinal()


def segment(start="2012-05-17", end="2022-06-08", issuer="1326801"):
    return {"issuer": issuer, "lo": ordinal(start), "lo_min": ordinal(start),
            "hi": ordinal(end), "inferred_days": 100, "ipo_start": True}


def reference(kind="primary_first_trading_day", ticker="FB", cik="1326801", day="2012-05-18"):
    return {ticker: [{"ticker": ticker, "cik": cik, "date": day, "constraint_kind": kind,
                      "source_url": "https://www.sec.gov/Archives/edgar/test.htm",
                      "evidence": "Issuer explicitly states first trading date"}]}


def test_primary_trading_date_corrects_pricing_day_without_changing_other_owner():
    mine, other = segment(), segment(issuer="100")
    sc.apply("FB", [mine, other], pd.DataFrame(), reference())
    assert mine["lo"] == mine["lo_min"] == ordinal("2012-05-18")
    assert mine["inferred_days"] == 99 and "ipo_start" not in mine
    assert other["lo"] == ordinal("2012-05-17")
    assert mine["start_date_basis"] == "primary_first_trading_day"


def test_current_observation_does_not_inherit_the_company_ipo_date():
    row = segment(start="2000-01-01", end="2026-11-15")
    claims = pd.DataFrame([{"issuer": "1326801", "start": ordinal("2026-11-15")}])
    sc.apply("NEW", [row], claims, reference("current_observation_only", "NEW", day="2026-11-15"))
    assert row["lo"] == ordinal("2026-11-15")
    assert row["inferred_days"] == 0
    assert row["start_date_basis"] == "current_observation_only"


def test_actual_earlier_dated_claim_is_not_erased_by_current_coverage_floor():
    row = segment(start="2025-01-01", end="2026-11-15")
    claims = pd.DataFrame([{"issuer": "1326801", "start": ordinal("2025-01-01")}])
    sc.apply("NEW", [row], claims, reference("current_observation_only", "NEW", day="2026-11-15"))
    assert row["lo"] == ordinal("2025-01-01")
    assert "start_date_basis" not in row


@pytest.mark.parametrize("field,value", [("date", "2026-02-30"), ("source_url", "https://example.com/a"),
                                         ("cik", "001"), ("ticker", "BRK-B"), ("evidence", "")])
def test_invalid_start_evidence_fails_closed(field, value):
    frame = pd.DataFrame(reference()["FB"])
    frame.loc[0, field] = value
    with pytest.raises(ValueError):
        sc.validate(frame)


def test_primary_constraint_cannot_manufacture_a_far_earlier_lifetime():
    row = segment(start="2020-01-01")
    with pytest.raises(ValueError, match="bounded window"):
        sc.apply("FB", [row], pd.DataFrame(), reference())


def test_constraint_matches_the_builders_real_native_issuer_key():
    row = segment(issuer=build.issuer_id("1326801", "", "FACEBOOK INC"))
    sc.apply("FB", [row], pd.DataFrame(), reference())
    assert row["lo"] == ordinal("2012-05-18")


def test_named_note_cannot_be_counted_as_a_common_stock():
    kind = scope.security_class("NOTE", "BANK OF MONTREAL", "sec_verified_additions")
    assert kind == "debt"
    assert scope.scope_of(kind, "NYSE") == "other_security"


def test_an_undated_ticker_placement_cannot_bypass_a_dated_coverage_floor():
    row = segment(start="2000-01-01", end="2026-11-15")
    claims = pd.DataFrame([{"issuer": "1326801", "start": ordinal("2000-01-01"), "source": "openfigi_last"}])
    sc.apply("NEW", [row], claims, reference("current_observation_only", "NEW", day="2026-11-15"))
    assert row["lo"] == ordinal("2026-11-15")


def test_three_SEC_paths_cannot_outvote_a_stronger_independent_publisher():
    claims = pd.DataFrame([
        {"issuer": "100", "start": 1, "end": 2, "weight": 1.0, "source": source}
        for source in ["sec_daily", "sec_verified_additions", "sec_primary_additions"]
    ] + [{"issuer": "200", "start": 1, "end": 2, "weight": 1.1, "source": "massive_hist"}])
    assert build._vote(claims)[0]["issuer"] == "200"
