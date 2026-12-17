"""Nasdaq Trader symbol directory (all US-listed securities traded in the Nasdaq
system, NYSE / Amex / Arca / Cboe included) and the Nasdaq symbol-change list.

The directory has no CIK: it carries ticker, security name and listing exchange.
"""
from __future__ import annotations

import io

import pandas as pd

from .. import config, http

TRADED = "https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqtraded.txt"
SYMBOL_CHANGES = "https://api.nasdaq.com/api/quote/list-type-extended/symbolchangehistory"
EXCHANGE_CODES = {"Q": "NASDAQ", "N": "NYSE", "A": "NYSE American", "P": "NYSE Arca",
                  "Z": "Cboe BZX", "V": "IEX"}


def parse_symdir(payload: bytes | str) -> pd.DataFrame:
    """Parses nasdaqtraded.txt / otherlisted.txt / nasdaqlisted.txt, any vintage."""
    text = payload.decode("latin-1") if isinstance(payload, bytes) else payload
    lines = [ln for ln in text.splitlines() if ln and not ln.startswith("File Creation Time")]
    if not lines or "|" not in lines[0]:
        return pd.DataFrame(columns=["ticker", "cik", "name", "exchange", "sec_type", "figi"])
    frame = pd.read_csv(io.StringIO("\n".join(lines)), sep="|", dtype=str, keep_default_na=False)
    sym_col = next((c for c in ("Symbol", "ACT Symbol", "NASDAQ Symbol") if c in frame), None)
    if sym_col is None:
        raise ValueError(f"symbol directory format changed: columns {list(frame.columns)[:6]}")
    if "Test Issue" in frame:
        frame = frame[frame["Test Issue"] != "Y"]
    if "Listing Exchange" in frame:
        exch = frame["Listing Exchange"].map(EXCHANGE_CODES).fillna(frame["Listing Exchange"])
    elif "Exchange" in frame:                                   # otherlisted.txt
        exch = frame["Exchange"].map(EXCHANGE_CODES).fillna(frame["Exchange"])
    else:                                                       # nasdaqlisted.txt
        exch = pd.Series("NASDAQ", index=frame.index)
    etf = frame["ETF"].eq("Y") if "ETF" in frame else pd.Series(False, index=frame.index)
    return pd.DataFrame({
        "ticker": frame[sym_col].str.upper().str.strip(),
        "cik": "",
        "name": frame["Security Name"].str.strip(),
        "exchange": exch,
        "sec_type": etf.map({True: "ETF", False: ""}),
        "figi": "",
    }).query("ticker != ''").drop_duplicates(["ticker", "name"])


def fetch_traded() -> pd.DataFrame:
    return parse_symdir(http.get(TRADED, headers={"User-Agent": config.BROWSER_UA}).content)


def fetch_symbol_changes() -> pd.DataFrame:
    """Recent Nasdaq symbol changes (about the last year; accumulate daily)."""
    resp = http.get(SYMBOL_CHANGES, params={"queryString": "", "limit": 2000},
                    headers={"User-Agent": config.BROWSER_UA, "Accept": "application/json"})
    rows = ((resp.json().get("data") or {}).get("symbolChangeHistoryTable") or {}).get("rows") or []
    frame = pd.DataFrame(rows)
    if frame.empty:
        return pd.DataFrame(columns=["date", "old_ticker", "new_ticker", "name"])
    return pd.DataFrame({
        "date": pd.to_datetime(frame["effective"], format="%m/%d/%Y").dt.date.astype(str),
        "old_ticker": frame["oldSymbol"].str.upper().str.strip(),
        "new_ticker": frame["newSymbol"].str.upper().str.strip(),
        "name": frame["companyName"].str.strip(),
    })
