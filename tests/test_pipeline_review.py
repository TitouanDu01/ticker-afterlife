"""Regression tests for ingestion failures that can corrupt identity history."""
from datetime import date
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from ticker_afterlife import config, events, http, runs
from ticker_afterlife.sources import finra


@pytest.fixture
def isolated_data(tmp_path, monkeypatch):
    for name in ("RAW", "RUNS", "STATE", "EVENTS"):
        path = tmp_path / name.lower()
        path.mkdir()
        monkeypatch.setattr(config, name, path)
    return tmp_path


def _response(rows, total=None):
    return SimpleNamespace(status_code=200, content=b"json", json=lambda: rows,
                           headers={} if total is None else {"Record-Total": str(total)})


def _finra_row(**changes):
    row = {"calendarDay": "2026-11-02", "exDate": "2026-11-05 00:00:00.0",
           "dailyListReasonDescription": "Symbol Change", "oldSymbolCode": "OLD", "newSymbolCode": "NEW"}
    row.update(changes)
    return row


def test_finra_uses_effective_date_not_announcement_and_missing_optional_fields():
    out = finra.normalize_daily_list(pd.DataFrame([_finra_row()]))
    assert out.loc[0, "date"] == "2026-11-05"
    assert out.loc[0, "event_type"] == "symbol_change"
    assert out.loc[0, "old_name"] == ""
    assert "announced_date=2026-11-02" in out.loc[0, "reason"]


def test_finra_missing_effective_date_cannot_pin_an_announcement():
    out = finra.normalize_daily_list(pd.DataFrame([_finra_row(exDate=None)]))
    assert out.loc[0, "event_type"] == "symbol_change_unconfirmed"
    assert out.loc[0, "date"] == "2026-11-02"


def test_finra_addition_has_new_symbol_even_without_new_symbol_field():
    row = _finra_row(dailyListReasonDescription="Addition", newSymbolCode=None)
    out = finra.normalize_daily_list(pd.DataFrame([row]))
    assert out.loc[0, "new_ticker"] == "OLD"


def test_finra_paginates_even_when_payload_cap_is_smaller_than_limit(monkeypatch):
    pages = iter([_response([_finra_row()], 2), _response([_finra_row(oldSymbolCode="TWO")], 2)])
    offsets = []
    def get(*args, **kwargs):
        offsets.append(kwargs["json_body"]["offset"])
        return next(pages)
    monkeypatch.setattr(http, "get", get)
    assert len(finra.fetch_day("2026-11-02")) == 2
    assert offsets == [0, 1]


def test_finra_rejects_repeated_page_and_incomplete_day(monkeypatch):
    monkeypatch.setattr(http, "get", lambda *a, **k: _response([_finra_row()], 2))
    with pytest.raises(http.FetchError, match="repeated"):
        finra.fetch_day("2026-11-02")
    pages = iter([_response([_finra_row()], 2), _response([], 2)])
    monkeypatch.setattr(http, "get", lambda *a, **k: next(pages))
    with pytest.raises(http.FetchError, match="incomplete"):
        finra.fetch_day("2026-11-02")


def test_events_quarantine_invalid_dates_and_reject_impossible_calendar_day(isolated_data):
    new = pd.DataFrame({"date": ["2026-11-02", "", "http://www", "2026-02-30"],
                        "event_type": ["listing"] * 4, "new_ticker": ["GOOD", "BAD1", "BAD2", "BAD3"]})
    assert events.upsert("test", new) == 1
    assert events.load("test")["new_ticker"].tolist() == ["GOOD"]
    quarantine = config.RAW / "quarantine" / "events_test.parquet"
    assert len(pd.read_parquet(quarantine)) == 3
    assert len(events.load_all()) == 1


def test_events_canonicalize_before_deduplication(isolated_data):
    old = pd.DataFrame({"date": ["2020-01-01"], "event_type": ["listing"], "new_ticker": ["BRK-B"]})
    assert events.upsert("test", old) == 1
    assert events.upsert("test", old.assign(new_ticker="BRK.B")) == 0
    assert len(events.load("test")) == 1


def test_legacy_finra_api_dates_are_evidence_until_refetched():
    raw = pd.DataFrame({"date": ["2020-01-01", "2015-01-01", "2020-02-01", "2018-11-01"],
                        "event_type": ["symbol_change"] * 4,
                        "reason": ["Symbol Change", "archive comment", "Symbol Change; effective_date=2020-02-01", "Symbol Change"]})
    out = events.conform(raw, "finra_daily_list")
    assert out["event_type"].tolist() == ["symbol_change_unconfirmed", "symbol_change", "symbol_change", "symbol_change_unconfirmed"]


def test_truncated_snapshot_is_rejected_without_changing_stored_state(isolated_data):
    obs = pd.DataFrame({"ticker": [f"T{i}" for i in range(1000)], "name": "Example"})
    assert runs.add_snapshot("daily", "2026-11-01", obs)
    with pytest.raises(ValueError, match="truncated"):
        runs.add_snapshot("daily", "2026-11-02", obs.head(600))
    assert runs.load_state()["daily"]["dates"] == ["2026-11-01"]
    assert runs.load_runs("daily")["last_seen"].unique().tolist() == ["2026-11-01"]


def test_interrupted_snapshot_does_not_increment_observation_counts_twice(isolated_data):
    obs = pd.DataFrame({"ticker": ["A"], "cik": ["1"]})
    assert runs.add_snapshot("daily", "2026-11-01", obs)
    frame = runs.extend_runs(runs.load_runs("daily"), "2026-11-01", "2026-11-02", obs, "daily")
    runs.save_runs("daily", frame)  # process died before snapshot state was saved
    with pytest.raises(RuntimeError, match="interrupted"):
        runs.add_snapshot("daily", "2026-11-02", obs)
    assert runs.load_runs("daily").loc[0, "n_obs"] == 2


def test_http_long_cooldown_does_not_block_pipeline_or_leak_key(monkeypatch):
    calls = []
    monkeypatch.setattr(http.time, "sleep", lambda n: calls.append(n))
    monkeypatch.setattr(http.requests, "request", lambda *a, **k: SimpleNamespace(
        status_code=429, headers={"Retry-After": "1800"}))
    http._last_call.clear()
    with pytest.raises(http.RateLimited) as err:
        http.get("https://example.com/data?apiKey=secret", tries=5)
    assert not calls
    assert "secret" not in str(err.value)


def test_http_no_retry_sleep_after_final_attempt(monkeypatch):
    calls = []
    monkeypatch.setattr(http.time, "sleep", lambda n: calls.append(n))
    monkeypatch.setattr(http.requests, "request", lambda *a, **k: SimpleNamespace(status_code=503, headers={}))
    http._last_call.clear()
    with pytest.raises(http.FetchError):
        http.get("https://example.com/data", tries=1)
    assert not calls


def test_http_honors_short_retry_after(monkeypatch):
    calls = []
    responses = iter([SimpleNamespace(status_code=429, headers={"Retry-After": "3"}),
                      SimpleNamespace(status_code=200, headers={})])
    monkeypatch.setattr(http.time, "sleep", lambda n: calls.append(n))
    monkeypatch.setattr(http.requests, "request", lambda *a, **k: next(responses))
    http._last_call.clear()
    assert http.get("https://example.com/data", tries=2).status_code == 200
    assert calls[0] == 3


def _daily_module():
    path = Path(__file__).resolve().parents[1] / "scripts" / "update_daily.py"
    spec = importlib.util.spec_from_file_location("review_daily", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_daily_event_overlap_recovers_late_corrections(isolated_data, monkeypatch):
    daily = _daily_module()
    monkeypatch.setattr(daily, "TODAY", date(2026, 11, 12))
    runs.save_state({"test": {"last": "2026-11-11"}})
    days = daily._days_to_do("test")
    assert days[0] == date(2026, 10, 29)
    assert days[-1] == date(2026, 11, 12)


def test_daily_exception_logs_redact_urls_and_contact_details():
    daily = _daily_module()
    text = daily._safe("failed https://example.com?apiKey=secret email=user@example.com token=abc")
    assert "secret" not in text
    assert "user@example.com" not in text
    assert "abc" not in text
