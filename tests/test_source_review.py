from datetime import date
from types import SimpleNamespace

import pandas as pd
import pytest

from ticker_afterlife import http
from ticker_afterlife.sources import extra, massive
from ticker_afterlife import runs, symbols


@pytest.mark.parametrize("raw", ["IMH-P--B", "IMH.P..C", "ABR-P-D", "BRK--B", "AAC--WT"])
def test_canonical_tickers_are_idempotent_after_duplicate_separators(raw):
    once = symbols.canonical(raw)
    assert once
    assert symbols.canonical(once) == once


def test_file_footer_is_removed_without_removing_real_file_symbol():
    f = pd.DataFrame([{"ticker": "FILE", "name": "CREATION TIME: 06/02/2004 03:15:53 PM"},
                      {"ticker": "FILE", "name": "File Corporation"}, {"ticker": "ABC", "name": "ABC Inc"}])
    clean = runs._clean(f)
    assert list(clean["name"]) == ["File Corporation", "ABC Inc"]


def test_tiingo_price_bounds_are_never_listing_events():
    f = pd.DataFrame([{"ticker": "OLD", "startDate": "1990-01-01", "endDate": "2000-01-01", "exchange": "NYSE"}])
    e = extra.tiingo_events(f, date(2026, 11, 12))
    assert set(e.event_type) == {"price_coverage_start", "price_coverage_end"}


def test_wikidata_rejects_uri_qualifier_as_date(monkeypatch):
    bindings = [{"c": {"value": "http://www.wikidata.org/entity/Q1"}, "ticker": {"value": "ABC"},
                 "start": {"type": "uri", "value": "http://www.wikidata.org/entity/Q10"},
                 "end": {"type": "literal", "value": "2020-05-01T00:00:00Z"}}]
    monkeypatch.setattr(extra.http, "get", lambda *a, **k: SimpleNamespace(json=lambda: {"results": {"bindings": bindings}}))
    f = extra.wikidata_listings()
    assert f.iloc[0].start == ""
    assert f.iloc[0].end == "2020-05-01"


def test_rr_does_not_compile_incomplete_exchange_snapshot(monkeypatch):
    def get(url, **kwargs):
        if "/nyse/" in url:
            raise http.FetchError("unreachable")
        return SimpleNamespace(json=lambda: [{"symbol": "ABC", "name": "Company"}])
    monkeypatch.setattr(extra.http, "get", get)
    with pytest.raises(http.FetchError, match="Incomplete RR"):
        extra.rr_snapshot("abc")


@pytest.mark.parametrize("payload", [{"status": "ERROR", "results": []}, {"status": "OK", "results": {}},
                                        {"status": "OK", "count": 5}])
def test_massive_rejects_failed_or_partial_payload(monkeypatch, payload):
    monkeypatch.setattr(massive.config, "massive_key", lambda: "test-only")
    monkeypatch.setattr(massive.http, "get", lambda *a, **k: SimpleNamespace(json=lambda: payload))
    with pytest.raises(http.FetchError):
        massive.snapshot("2020-01-01")


@pytest.mark.parametrize("next_url", ["https://untrusted.example/page", massive.BASE])
def test_massive_never_follows_external_or_repeated_cursor(monkeypatch, next_url):
    calls = []
    monkeypatch.setattr(massive.config, "massive_key", lambda: "test-only")
    def get(url, **kwargs):
        calls.append(url)
        return SimpleNamespace(json=lambda: {"status": "OK", "results": [], "next_url": next_url})
    monkeypatch.setattr(massive.http, "get", get)
    with pytest.raises(http.FetchError):
        massive.snapshot("2020-01-01")
    assert calls == [massive.BASE]
