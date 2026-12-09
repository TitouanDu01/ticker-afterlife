"""Offline validation and failure-isolation checks for optional listing evidence."""
from types import SimpleNamespace

import pandas as pd
import pytest

from ticker_afterlife import http
from ticker_afterlife.sources import alphavantage as av


HEADER = "symbol,name,exchange,assetType,ipoDate,delistingDate,status\n"
ACTIVE = HEADER + 'BRK-B,"Berkshire Hathaway, Inc.",NYSE,Stock,1996-05-09,null,Active\n'
DELISTED = HEADER + "OLD,Old Company,NASDAQ,Stock,1999-03-01,2018-05-31,Delisted\n"
STAMP = "2026-11-12T12:00:00+00:00"


def parsed(state="active", day=None):
    return av.parse_listing_status(ACTIVE if state == "active" else DELISTED,
                                   state=state, day=day, retrieved_at=STAMP)


def test_vendor_fields_and_dates_remain_attributed_without_cik_guessing():
    frame = parsed()
    row = frame.iloc[0]
    assert row.ticker == "BRK.B"
    assert row.vendor_symbol == "BRK-B" and row.vendor_status == "Active"
    assert row.last_date == "" and row.vendor_delisting_date == "null"
    assert row.first_date == "1996-05-09" and row.cik == ""
    assert row.retrieved_at == STAMP
    assert "apikey" not in row.source_url
    assert row.snapshot_basis == "latest_trading_day_date_unspecified"


@pytest.mark.parametrize("body", ['{"Note":"rate limit secret-example"}',
                                    '{"Error Message":"invalid secret-example"}', "", "<html>unavailable</html>"])
def test_empty_json_and_html_errors_are_rejected_without_echoing_body(body):
    with pytest.raises(http.FetchError) as exc:
        av.parse_listing_status(body, state="active")
    assert "secret-example" not in str(exc.value)


@pytest.mark.parametrize("body", [HEADER, ACTIVE.replace("1996-05-09", "1996-13-09"),
                                    DELISTED.replace("2018-05-31", "1998-01-01"),
                                    HEADER + "bad ticker,Company,NYSE,Stock,null,null,Active\n"])
def test_invalid_or_empty_csv_does_not_enter_evidence(body):
    with pytest.raises(http.FetchError):
        av.parse_listing_status(body, state="delisted" if "Delisted" in body else "active")


def test_mismatched_status_is_rejected():
    with pytest.raises(http.FetchError, match="state"):
        av.parse_listing_status(ACTIVE, state="delisted")


@pytest.mark.parametrize("day", ["2009-12-31", "2020-02-30", "2020-1-01", "2999-01-01"])
def test_invalid_historical_requests_are_rejected(day):
    with pytest.raises(ValueError):
        av.validate_date(day)


def test_missing_or_demo_key_fails_before_network(monkeypatch):
    monkeypatch.delenv("ALPHAVANTAGE_API_KEY", raising=False)
    monkeypatch.setattr(av.config, "_local_config", lambda: {})
    monkeypatch.setattr(av.http, "get", lambda *a, **k: pytest.fail("network must not be called"))
    with pytest.raises(RuntimeError, match="ALPHAVANTAGE_API_KEY"):
        av.listing_status()
    monkeypatch.setenv("ALPHAVANTAGE_API_KEY", "demo")
    with pytest.raises(RuntimeError, match="personal key"):
        av.listing_status()


def test_request_parameters_and_metadata_do_not_persist_key(monkeypatch):
    monkeypatch.setenv("ALPHAVANTAGE_API_KEY", "private-test-key")
    calls = []

    def fake_get(url, **kwargs):
        calls.append((url, kwargs))
        return SimpleNamespace(text=DELISTED)

    monkeypatch.setattr(av.http, "get", fake_get)
    frame = av.listing_status("delisted", "2019-01-01")
    assert calls[0][1]["params"] == {"function": "LISTING_STATUS", "state": "delisted",
                                       "date": "2019-01-01", "apikey": "private-test-key"}
    assert "private-test-key" not in frame.to_json()
    assert frame.query_date[0] == "2019-01-01"


def test_second_state_failure_preserves_existing_release_byte_for_byte(monkeypatch, tmp_path):
    target = tmp_path / "evidence.parquet"
    parsed().to_parquet(target)
    before = target.read_bytes()

    def fake_listing(state, day):
        if state == "delisted":
            raise http.FetchError("rate-limited")
        return parsed()

    monkeypatch.setattr(av, "listing_status", fake_listing)
    with pytest.raises(http.FetchError):
        av.update_evidence(state="both", path=target)
    assert target.read_bytes() == before


def test_single_state_update_keeps_other_state_and_historical_snapshot(monkeypatch, tmp_path):
    target = tmp_path / "evidence.parquet"
    original = pd.concat([parsed("active"), parsed("delisted", "2020-01-01")], ignore_index=True)
    original.to_parquet(target)
    monkeypatch.setattr(av, "listing_status", lambda state, day: parsed(state, day))
    av.update_evidence(state="delisted", path=target)
    result = pd.read_parquet(target)
    assert len(result) == 3
    assert set(result.requested_state) == {"active", "delisted"}
    assert "2020-01-01" in set(result.query_date)
    av.update_evidence(state="delisted", path=target)
    pd.testing.assert_frame_equal(pd.read_parquet(target), result)
