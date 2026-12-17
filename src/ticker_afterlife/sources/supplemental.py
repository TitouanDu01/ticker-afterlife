"""Supplemental vendor inventories, kept separate from dated issuer identities.

Kibot's public instrument lists include retired symbols, derivatives and reused
tickers. StartDate describes its data archive, NOT an IPO or listing date. A
vendor-delisted flag is evidence to investigate, never an exchange fact.
"""
from __future__ import annotations

import io
import re
from datetime import datetime

import pandas as pd

from .. import config, http, symbols

KIBOT_URLS = {
    "all": "https://www.kibot.com/files/2/all.txt",
    "delisted": "https://www.kibot.com/files/2/alldelisted.txt",
}
INVENTORY_COLS = [
    "ticker", "raw_ticker", "name", "instrument_type", "vendor_data_start",
    "source", "source_url", "retrieved_at", "vendor_status", "date_basis",
]
_ROW = re.compile(r'^\s*(\S+)\s+"(.*)"\s+(Stocks|ETFs|Futures|Forex|Indexes|Indices)\s+([\d.]+)\s+(\d{1,2}/\d{1,2}/\d{4})\s*$')


def parse_kibot(text: str, *, universe: str, retrieved_at: str) -> pd.DataFrame:
    """Parse native TSV or quoted, whitespace-normalized web extraction.

    Fail closed on malformed rows instead of silently publishing a partial file.
    Equities and ETFs are retained; futures, indexes and FX are explicitly removed.
    Preferred suffixes like ABR.D cannot be unambiguously canonicalized without
    exchange metadata, so raw_ticker is retained and no issuer/date claim is made.
    """
    if universe not in KIBOT_URLS:
        raise ValueError("universe must be all or delisted")
    datetime.fromisoformat(retrieved_at.replace("Z", "+00:00"))
    lines = [line for line in text.lstrip("\ufeff").splitlines() if line.strip()]
    if not lines or not re.match(r"^Symbol\s+Description\s+InstrumentType", lines[0]):
        raise ValueError("Kibot header missing or changed")
    rows = []
    if "\t" in lines[0]:
        f = pd.read_csv(io.StringIO("\n".join(lines)), sep="\t", dtype=str, keep_default_na=False)
        required = {"Symbol", "Description", "InstrumentType", "Size(MB)", "StartDate"}
        if not required <= set(f.columns):
            raise ValueError("Kibot columns changed")
        for r in f.to_dict("records"):
            rows.append((r["Symbol"], r["Description"], r["InstrumentType"], r["StartDate"]))
    else:
        for n, line in enumerate(lines[1:], 2):
            m = _ROW.fullmatch(line)
            if m is None:
                raise ValueError(f"Unrecognized Kibot row {n}")
            raw, name, kind, _, start = m.groups()
            rows.append((raw, name, kind, start))
    out = []
    for raw, name, kind, start in rows:
        if kind not in {"Stocks", "ETFs"}:
            continue
        ticker = symbols.canonical(raw)
        if not ticker:
            raise ValueError("Invalid equity symbol in Kibot roster")
        coverage_start = datetime.strptime(start, "%m/%d/%Y").date().isoformat()
        out.append({"ticker": ticker, "raw_ticker": raw, "name": name.strip(),
                    "instrument_type": kind, "vendor_data_start": coverage_start,
                    "source": "kibot", "source_url": KIBOT_URLS[universe],
                    "retrieved_at": retrieved_at,
                    "vendor_status": "vendor_delisted_unconfirmed" if universe == "delisted" else "inventory",
                    "date_basis": "vendor archive start; not listing date"})
    return pd.DataFrame(out, columns=INVENTORY_COLS).drop_duplicates().reset_index(drop=True)


def kibot_inventory(universe: str, retrieved_at: str) -> pd.DataFrame:
    response = http.get(KIBOT_URLS[universe], headers={"User-Agent": config.BROWSER_UA}, timeout=120)
    return parse_kibot(response.text, universe=universe, retrieved_at=retrieved_at)


def inventory_evidence(frame: pd.DataFrame) -> pd.DataFrame:
    """Undated ticker/name facts. Archive starts remain in a separate field."""
    out = frame.copy()
    out["source"] = "kibot_inventory"
    for col in ("first_date", "last_date", "permno", "cik", "cusip"):
        out[col] = ""
    out["evidence_kind"] = "undated_vendor_inventory"
    out["note"] = (out["vendor_status"] + "; " + out["instrument_type"]
                   + "; may combine renamed/reused symbols; not a dated identity")
    return out
