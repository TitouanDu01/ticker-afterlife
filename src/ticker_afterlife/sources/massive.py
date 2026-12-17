"""Massive (ex-Polygon) reference tickers: ticker -> CIK / FIGI / name as of a date.

Free key, 5 calls/min, but historical depth depends on the current plan. As of
2026-11, Stocks Basic has two years of reference history; older backfills require
an eligible plan. Licensed vendor data: keep the repository private, or drop
the `massive_*` sources from the public release (see README, "Data terms").
"""
from __future__ import annotations

import pandas as pd
from urllib.parse import urlparse

from .. import config, http

BASE = "https://api.massive.com/v3/reference/tickers"
KEEP = ["ticker", "name", "cik", "composite_figi", "share_class_figi", "type",
        "primary_exchange", "market", "active", "delisted_utc"]


def _paged(params: dict) -> pd.DataFrame:
    key = config.massive_key()
    if not key:
        raise RuntimeError("MASSIVE_API_KEY not set")
    rows: list[dict] = []
    seen_pages: set[str] = set()
    url, query = BASE, {**params, "limit": 1000, "apiKey": key}
    while url:
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname != "api.massive.com":
            raise http.FetchError("Massive returned an untrusted pagination URL")
        if url in seen_pages:
            raise http.FetchError("Massive returned a repeated pagination cursor")
        seen_pages.add(url)
        data = http.get(url, params=query).json()
        if not isinstance(data, dict) or data.get("status") not in {"OK", "DELAYED"}:
            raise http.FetchError("Massive reference response was not successful; check plan access and rate limits")
        if not isinstance(data.get("results", []), list):
            raise http.FetchError("Massive reference results schema changed")
        if data.get("count", 0) and "results" not in data:
            raise http.FetchError("Massive reference response omitted results")
        rows.extend(data.get("results", []))
        url = data.get("next_url")
        query = {"apiKey": key}          # next_url already carries the cursor
    frame = pd.DataFrame(rows)
    for col in KEEP:
        if col not in frame:
            frame[col] = None
    return frame[KEEP]


def snapshot(date: str, market: str = "stocks") -> pd.DataFrame:
    """Every ticker active on `date`, with the ticker and name of that time."""
    return _paged({"date": date, "market": market, "locale": "us", "active": "true"})


def reference(active: bool, market: str = "stocks") -> pd.DataFrame:
    """Today's reference list; active=False gives delisted tickers with delisted_utc."""
    return _paged({"market": market, "locale": "us", "active": "true" if active else "false"})


def normalize(frame: pd.DataFrame) -> pd.DataFrame:
    """Common observation columns: ticker, cik, name, exchange, sec_type, figi."""
    out = pd.DataFrame({
        "ticker": frame["ticker"].astype(str),          # case kept: lowercase p = preferred
        "cik": frame["cik"].fillna("").astype(str).str.replace(r"\.0$", "", regex=True).str.lstrip("0"),
        "name": frame["name"].fillna("").astype(str),
        "exchange": frame["primary_exchange"].fillna("").astype(str),
        "sec_type": frame["type"].fillna("").astype(str),
        "figi": frame["composite_figi"].fillna("").astype(str),
    })
    return out.drop_duplicates(["ticker", "cik", "figi"])
