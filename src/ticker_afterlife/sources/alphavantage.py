"""Optional Alpha Vantage LISTING_STATUS inventories, retained as vendor evidence.

Official specification: https://www.alphavantage.co/documentation/#listing-status
No CIK is supplied by this endpoint. Its listing dates never pin core identities.
"""
from __future__ import annotations

import csv
import io
import os
import re
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd

from .. import config, http, symbols

URL = "https://www.alphavantage.co/query"
SOURCE = "alphavantage_listing_status"
REQUIRED = {"symbol", "name", "exchange", "assetType", "ipoDate", "delistingDate", "status"}


def api_key() -> str:
    value = os.environ.get("ALPHAVANTAGE_API_KEY") or config._local_config().get("alphavantage_api_key")
    if not isinstance(value, str) or not value.strip() or value.strip().lower() == "demo":
        raise RuntimeError("Set ALPHAVANTAGE_API_KEY or alphavantage_api_key in config.local.json to a personal key")
    return value.strip()


def validate_date(day: str | None) -> str | None:
    if day is None:
        return None
    if not isinstance(day, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
        raise ValueError("Alpha Vantage date must be YYYY-MM-DD")
    try:
        parsed = date.fromisoformat(day)
    except ValueError:
        raise ValueError("Alpha Vantage date must be a valid calendar date") from None
    if parsed < date(2010, 1, 1) or parsed > date.today():
        raise ValueError("Alpha Vantage date must be between 2010-01-01 and today")
    return day


def parse_listing_status(text: str, *, state: str, day: str | None = None,
                         retrieved_at: str | None = None) -> pd.DataFrame:
    """Validate the complete CSV before returning any attributed evidence rows."""
    if state not in {"active", "delisted"}:
        raise ValueError("state must be active or delisted")
    day = validate_date(day)
    body = text.lstrip("\ufeff \r\n\t")
    if not body or body.startswith(("{", "[")):
        # Alpha Vantage reports invalid keys and rate limits as HTTP 200 JSON.
        # Do not echo the body: it can contain request or account information.
        raise http.FetchError("Alpha Vantage returned an empty or JSON error/rate-limit response instead of CSV")
    try:
        records = list(csv.reader(io.StringIO(body), strict=True))
        width = len(records[0])
        if len(set(records[0])) != width or any(len(row) != width for row in records[1:] if row):
            raise http.FetchError("Alpha Vantage listing CSV has duplicate columns or incomplete records")
        raw = pd.read_csv(io.StringIO(body), dtype=str, keep_default_na=False)
    except (csv.Error, IndexError, pd.errors.ParserError, pd.errors.EmptyDataError):
        raise http.FetchError("Alpha Vantage returned malformed listing CSV") from None
    if not REQUIRED <= set(raw.columns):
        raise http.FetchError("Alpha Vantage listing CSV is missing required columns")
    if raw.empty:
        raise http.FetchError("Alpha Vantage listing CSV contains no records; existing data was preserved")
    for col in REQUIRED:
        raw[col] = raw[col].fillna("").str.strip()
    status = raw["status"].str.lower()
    if not status.eq(state).all():
        raise http.FetchError("Alpha Vantage listing CSV status disagrees with the requested state")
    ticker = raw["symbol"].map(symbols.canonical)
    if ticker.eq("").any():
        raise http.FetchError("Alpha Vantage listing CSV contains invalid ticker symbols")
    dates = {}
    for col in ("ipoDate", "delistingDate"):
        cleaned = raw[col].mask(raw[col].str.lower().isin({"", "null", "none", "nan", "nat"}), "")
        valid = cleaned.eq("") | (cleaned.str.fullmatch(r"\d{4}-\d{2}-\d{2}") &
                                   pd.to_datetime(cleaned, format="%Y-%m-%d", errors="coerce").notna())
        if not valid.all():
            raise http.FetchError("Alpha Vantage listing CSV contains invalid dates")
        dates[col] = cleaned
    inverted = dates["ipoDate"].ne("") & dates["delistingDate"].ne("") & dates["ipoDate"].gt(dates["delistingDate"])
    if inverted.any():
        raise http.FetchError("Alpha Vantage listing CSV contains inverted listing dates")
    stamp = retrieved_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
    safe_url = f"{URL}?function=LISTING_STATUS&state={state}" + (f"&date={day}" if day else "")
    out = pd.DataFrame({
        "ticker": ticker, "source": SOURCE, "name": raw["name"],
        "first_date": dates["ipoDate"], "last_date": dates["delistingDate"],
        "permno": "", "cik": "", "cusip": "", "note": "Vendor listing dates; no issuer identifier supplied",
        "evidence_kind": "vendor_listing_status", "date_basis": "vendor_ipo_and_delisting_dates",
        "source_url": safe_url, "retrieved_at": stamp,
        "vendor_symbol": raw["symbol"], "vendor_exchange": raw["exchange"],
        "vendor_asset_type": raw["assetType"], "vendor_status": raw["status"],
        "vendor_ipo_date": raw["ipoDate"], "vendor_delisting_date": raw["delistingDate"],
        "requested_state": state, "query_date": day or "", "retrieved_date": stamp[:10],
        "snapshot_basis": "requested_historical_date" if day else "latest_trading_day_date_unspecified",
    })
    return out.drop_duplicates().reset_index(drop=True)


def listing_status(state: str = "active", day: str | None = None) -> pd.DataFrame:
    if state not in {"active", "delisted"}:
        raise ValueError("state must be active or delisted")
    day = validate_date(day)
    params = {"function": "LISTING_STATUS", "state": state, "apikey": api_key()}
    if day:
        params["date"] = day
    response = http.get(URL, params=params, timeout=120)
    return parse_listing_status(response.text, state=state, day=day)


def update_evidence(*, state: str = "both", day: str | None = None,
                    path: Path | None = None) -> pd.DataFrame:
    """Fetch all requested states before atomically replacing a snapshot slice.

    Other states and historical requests remain intact. If either HTTP request
    or validation fails, no existing release file is changed.
    """
    if state not in {"active", "delisted", "both"}:
        raise ValueError("state must be active, delisted, or both")
    day = validate_date(day)
    frames = [listing_status(s, day) for s in (("active", "delisted") if state == "both" else (state,))]
    fresh = pd.concat(frames, ignore_index=True)
    target = path or config.OUT / "alphavantage_evidence.parquet"
    previous = pd.read_parquet(target) if target.exists() else pd.DataFrame()
    if not previous.empty:
        snapshot_keys = ["query_date", "requested_state", "retrieved_date"]
        if not set(snapshot_keys) <= set(previous):
            raise ValueError("existing Alpha Vantage evidence has an incompatible snapshot schema")
        replace = pd.MultiIndex.from_frame(fresh[snapshot_keys].drop_duplicates())
        old_keys = pd.MultiIndex.from_frame(previous[snapshot_keys])
        previous = previous.loc[~old_keys.isin(replace)]
    result = pd.concat([previous, fresh], ignore_index=True).drop_duplicates()
    target.parent.mkdir(parents=True, exist_ok=True)
    config.write_parquet_atomic(result, target)
    return fresh
