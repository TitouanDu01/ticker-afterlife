"""Original observation clocks select venue; ownership envelopes cannot."""
import importlib.util
from pathlib import Path

import pandas as pd

PATH = Path(__file__).resolve().parents[1] / "scripts/resolve_latest_venue_ambiguity_20261115.py"
spec = importlib.util.spec_from_file_location("venue_observation", PATH)
venue = importlib.util.module_from_spec(spec)
spec.loader.exec_module(venue)


def test_synthetic_equal_coverage_ends_do_not_replace_original_clock():
    candidates = [dict(native_last_seen="2005-04-11", exchange_group="NASDAQ", effective_coverage_end_not_venue_clock="2005-05-10"),
                  dict(native_last_seen="2005-05-10", exchange_group="OTC", effective_coverage_end_not_venue_clock="2005-05-10")]
    selected = venue.select_latest(candidates)
    assert selected["selected_exchange"] == "OTC"
    assert selected["native_last_seen"] == "2005-05-10"


def test_equal_original_dates_with_conflicting_venues_abstain():
    candidates = [dict(native_last_seen="2020-01-01", exchange_group=g) for g in ["NASDAQ", "OTC"]]
    selected = venue.select_latest(candidates)
    assert selected["selected_exchange"] == ""
    assert selected["selection_status"] == "equal_original_date_conflicting_venues"


def test_multiple_same_group_observations_are_not_conflict():
    assert venue.select_latest([dict(native_last_seen="2020-01-01", exchange_group="NASDAQ") for _ in range(2)])["selected_exchange"] == "NASDAQ"


def identities():
    return pd.DataFrame([dict(ticker="AAII", cik=c, issuer_name="Example", sources="massive_hist", sec_type="CS", exchange="NASDAQ", exchange_group="NASDAQ", scope="nyse_nasdaq_stock", security_class="common_stock", valid_from="2000-01-01", confidence=.8) for c in ["1013243", "999"]])


def decision():
    return dict(ticker="AAII", cik="1013243", prior_exchange="NASDAQ", current_before_exchange="NASDAQ", selected_exchange="OTC")


def test_fingerprint_change_skips_instead_of_pinning_new_input():
    before = identities()
    after, changed, skipped = venue.restate_frame(before, [decision()], {"AAII": False})
    pd.testing.assert_frame_equal(before, after)
    assert not changed and skipped[0]["status"] == "fresh_input_or_owner_context_requires_review"


def test_only_named_ticker_CIK_venue_fields_change():
    before = identities()
    after, changed, skipped = venue.restate_frame(before, [decision()], {"AAII": True})
    assert after.iloc[0].exchange == "OTC" and after.iloc[0].scope == "other_venue"
    assert after.iloc[1].exchange == "NASDAQ"
    pd.testing.assert_frame_equal(before.drop(columns=list(venue.ALLOWED)), after.drop(columns=list(venue.ALLOWED)))
    assert len(changed) == 1 and not skipped


def test_new_unreviewed_existing_venue_is_never_overwritten():
    before = identities()
    before.loc[0, ["exchange", "exchange_group", "scope"]] = ["NYSE", "NYSE", "nyse_nasdaq_stock"]
    after, changed, skipped = venue.restate_frame(before, [decision()], {"AAII": True})
    pd.testing.assert_frame_equal(before, after)
    assert not changed and skipped[0]["status"] == "unreviewed_existing_venue_requires_review"
