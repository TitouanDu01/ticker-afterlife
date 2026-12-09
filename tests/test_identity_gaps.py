import copy
import json

import pandas as pd
import pytest

from ticker_afterlife import api, identity_gaps, security


def identities(**updates):
    row = dict(ticker="HTZ", segment=1, cik="1657853", issuer_id="1657853", issuer_name="Hertz",
               valid_from="2016-06-30", valid_to=None, valid_from_min="2016-06-29", valid_to_max=None,
               is_active=True, confidence=.8, sources="test", identity_quality_flags="",
               boundary_basis="observed_with_inferred_continuity")
    return pd.DataFrame([row | updates])


def test_documented_gap_splits_period_and_excludes_scalar_and_bulk_candidates():
    original = identities()
    snapshot = original.copy(deep=True)
    ref = security.load_reference()
    result = identity_gaps.apply_symbol_gaps(original, ref, as_of="2026-11-14")
    assert result.segment.tolist() == [1, 2]
    assert result.valid_to.iloc[0] == result.valid_to_max.iloc[0] == "2020-10-29"
    assert result.valid_from.iloc[1] == result.valid_from_min.iloc[1] == "2021-11-09"
    assert result.is_active.tolist() == [False, True]
    for day in ["2020-10-30", "2021-04-01", "2021-11-08"]:
        assert api.resolve("HTZ", day, identity=result)["status"] == "unknown"
    frame = pd.DataFrame({"ticker": ["HTZ"] * 3, "date": ["2020-10-29", "2021-04-01", "2021-11-09"]})
    assert api.audit(frame, identity=result).ta_status.tolist() == ["ok", "unknown", "ok"]
    fact = json.loads(result.verified_symbol_gaps.iloc[0])[0]
    assert len(fact["source_urls"]) == 2 and fact["scope"] == "reviewed_issuer_only_not_global_ticker_absence"
    assert "primary_verified_symbol_gap" in result.identity_quality_flags.iloc[0]
    pd.testing.assert_frame_equal(original, snapshot)
    pd.testing.assert_frame_equal(result, identity_gaps.apply_symbol_gaps(result, ref, as_of="2026-11-14"))


def test_gap_has_exact_issuer_and_ticker_scope_not_global_absence():
    ref = security.load_reference()
    for updates in [dict(cik="9999999", issuer_id="9999999"), dict(ticker="HTZGQ")]:
        frame = identities(**updates)
        result = identity_gaps.apply_symbol_gaps(frame, ref, as_of="2026-11-14")
        assert len(result) == 1 and result.valid_to.isna().all()
        assert result.verified_symbol_gaps.eq("").all()


def test_possible_window_is_trimmed_without_manufacturing_successor():
    result = identity_gaps.apply_symbol_gaps(
        identities(valid_to="2020-10-01", valid_to_max="2022-01-01", is_active=False),
        security.load_reference(), as_of="2026-11-14")
    assert len(result) == 1 and result.valid_to.iloc[0] == "2020-10-01"
    assert result.valid_to_max.iloc[0] == "2020-10-29"
    assert api.resolve("HTZ", "2021-04-01", identity=result)["status"] == "unknown"
    assert api.resolve("HTZ", "2022-01-01", identity=result)["status"] == "unknown"


def test_possible_start_window_trimmed_and_inside_gap_claim_removed():
    ref = security.load_reference()
    result = identity_gaps.apply_symbol_gaps(
        identities(valid_from="2022-01-01", valid_from_min="2020-01-01"), ref, as_of="2026-11-14")
    assert result.valid_from_min.iloc[0] == "2021-11-09"
    inside = identities(valid_from="2021-01-01", valid_to="2021-02-01", is_active=False)
    assert identity_gaps.apply_symbol_gaps(inside, ref, as_of="2026-11-14").empty


def test_future_gap_not_used_to_rewrite_earlier_reconstruction():
    ref = security.load_reference()
    result = identity_gaps.apply_symbol_gaps(identities(), ref, as_of="2020-11-01")
    assert len(result) == 1 and result.valid_to.isna().all()
    assert identity_gaps.gap_table(ref, as_of="2020-11-01").empty
    table = identity_gaps.gap_table(ref, as_of="2026-11-14")
    assert table.ticker.tolist() == ["HTZ"]
    assert json.loads(table.source_urls.iloc[0])[0].startswith("https://")


def test_reconstruction_on_last_gap_day_does_not_invent_future_successor():
    result = identity_gaps.apply_symbol_gaps(identities(), security.load_reference(), as_of="2021-11-08")
    assert result.valid_from.tolist() == ["2016-06-30"]
    assert result.valid_to.tolist() == ["2020-10-29"]
    assert not result.is_active.any()
    assert result.valid_from.le("2021-11-08").all()


@pytest.mark.parametrize("field,value", [("ticker", "htz"), ("cik", "9999999"), ("valid_through", "2099-01-01")])
def test_gap_reference_rejects_noncanonical_unreviewed_or_future_claims(field, value):
    ref = copy.deepcopy(security.load_reference())
    ref["symbol_gaps"][0][field] = value
    with pytest.raises(ValueError):
        security.validate_reference(ref)
