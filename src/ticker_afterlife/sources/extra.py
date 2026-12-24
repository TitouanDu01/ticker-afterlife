"""Smaller free sources, one block each.

- Tiingo supported_tickers.zip (public, no key): one row per ticker lifetime with
  startDate / endDate back to the 1960s, delisted tickers included. No name, no CIK.
- Alpaca corporate actions (free keys): symbol changes with CUSIP, from 2018.
- rreichel3/US-Stock-Symbols (GitHub): daily NASDAQ / NYSE / AMEX lists with names.
"""
from __future__ import annotations

import io
import os
import zipfile
from datetime import date

import pandas as pd

from .. import config, http, symbols

UA = {"User-Agent": config.BROWSER_UA}
EV_COLS = ["date", "event_type", "old_ticker", "new_ticker", "cik", "old_name", "new_name", "reason"]

# ---------------- Tiingo ----------------
TIINGO = "https://apimedia.tiingo.com/docs/tiingo/daily/supported_tickers.zip"
TIINGO_US = {"NYSE", "NASDAQ", "AMEX", "NYSE ARCA", "NYSE MKT", "BATS", "NYSE NAT", "OTCBB", "PINK",
             "OTCMKTS", "OTCGREY", "OTCQB", "OTCQX", "IEX"}


def tiingo_tickers() -> pd.DataFrame:
    z = zipfile.ZipFile(io.BytesIO(http.get(TIINGO, headers=UA, timeout=120).content))
    frame = pd.read_csv(z.open(z.namelist()[0]), dtype=str, keep_default_na=False)
    frame = frame[frame["exchange"].isin(TIINGO_US) & frame["assetType"].isin(["Stock", "ETF"])]
    frame = frame.copy()
    frame["ticker"] = frame["ticker"].map(symbols.canonical)
    return frame[frame["startDate"] != ""]


def tiingo_events(frame: pd.DataFrame, today: date) -> pd.DataFrame:
    """Vendor price coverage facts, never exchange listing/delisting events."""
    starts = pd.DataFrame({"date": frame["startDate"], "event_type": "price_coverage_start", "new_ticker": frame["ticker"],
                           "reason": frame["exchange"] + "; first available price, not listing date"})
    ended = frame[(frame["endDate"] != "") &
                  (pd.to_datetime(frame["endDate"], errors="coerce") < pd.Timestamp(today) - pd.Timedelta(days=7))]
    ends = pd.DataFrame({"date": ended["endDate"], "event_type": "price_coverage_end", "old_ticker": ended["ticker"],
                         "reason": ended["exchange"] + "; last available price, not confirmed delisting"})
    return pd.concat([starts, ends], ignore_index=True)


# ---------------- Alpaca ----------------
ALPACA = "https://data.alpaca.markets/v1/corporate-actions"


def alpaca_keys() -> dict | None:
    k, s = os.environ.get("APCA_API_KEY_ID"), os.environ.get("APCA_API_SECRET_KEY")
    return {"APCA-API-KEY-ID": k, "APCA-API-SECRET-KEY": s} if k and s else None


def alpaca_symbol_changes(start: str, end: str) -> pd.DataFrame:
    headers = alpaca_keys()
    if headers is None:
        raise RuntimeError("Alpaca keys not set")
    rows, token = [], None
    while True:
        params = {"types": "name_change", "start": start, "end": end, "limit": 1000}
        if token:
            params["page_token"] = token
        data = http.get(ALPACA, params=params, headers=headers).json()
        rows += data.get("corporate_actions", {}).get("name_changes", [])
        token = data.get("next_page_token")
        if not token:
            break
    frame = pd.DataFrame(rows)
    if frame.empty:
        return pd.DataFrame(columns=EV_COLS)
    return pd.DataFrame({"date": frame["process_date"], "event_type": "symbol_change",
                         "old_ticker": frame["old_symbol"].str.upper(), "new_ticker": frame["new_symbol"].str.upper(),
                         "reason": "cusip " + frame["old_cusip"].fillna("") + "->" + frame["new_cusip"].fillna("")})


RR_RAW = "https://raw.githubusercontent.com/rreichel3/US-Stock-Symbols/{sha}/{ex}/{ex}_full_tickers.json"
RR_EXCHANGES = {"nasdaq": "NASDAQ", "nyse": "NYSE", "amex": "NYSE American"}


def rr_snapshot(sha: str) -> pd.DataFrame:
    parts = []
    for ex, label in RR_EXCHANGES.items():
        try:
            data = http.get(RR_RAW.format(sha=sha, ex=ex), headers=UA, tries=3).json()
        except (http.FetchError, ValueError) as exc:
            raise http.FetchError(f"Incomplete RR snapshot: failed {ex}") from exc
        frame = pd.DataFrame(data)
        if frame.empty or not {"symbol", "name"} <= set(frame.columns):
            raise ValueError(f"Incomplete RR snapshot: invalid {ex} schema")
        parts.append(pd.DataFrame({"ticker": frame["symbol"].str.upper().str.strip().str.replace("^", ".P", regex=False)
                                   .str.replace("/", ".", regex=False),
                                   "cik": "", "name": frame["name"].fillna("").str.strip(), "exchange": label,
                                   "sec_type": "", "figi": ""}))
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
