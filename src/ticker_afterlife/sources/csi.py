"""CSI public stock metadata: undated inventory, never ticker ownership dates.

The current symbol can label a series that predates a rename. CSI dates also
contain observed factual anomalies. Preserve vendor coverage text separately
from blank identity dates and keep the vendor-local number distinct from CIK.
"""
from __future__ import annotations

import csv
import io
from datetime import date

import pandas as pd

from .. import config, http, symbols

URLS = {ex: f"https://apps.csidata.com/factsheets.php?type=stock&format=csv&exchangeid={ex}"
        for ex in ("NYSE", "NASDAQ", "AMEX")}
REQUIRED = {"CsiNumber", "Symbol", "Name", "LegacyExchange", "IsActive", "StartDate", "EndDate",
            "ConversionFactor", "SwitchCfDate", "PreSwitchCf", "Exchange", "ExchangeSymbol"}
US_EXCHANGES = {"NYSE", "NYSE Mkt", "NYSE ARCA", "Nasdaq Capital Market", "Nasdaq Global Market",
                "Nasdaq Global Select", "Cboe US", "OTC Markets Pink Sheets", "OTC Markets QX",
                "OTC Markets QB", "Grey Market"}


def parse_inventory(text: str, *, exchange: str, retrieved_at: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (evidence, quarantined rows), retaining raw vendor identifiers.

    Schema, IDs and status fail closed. Unusable symbols and non-US current
    scopes are quarantined individually. Raw dates are attributed claims only;
    malformed/inverted/extreme dates are flagged rather than used as boundaries.
    """
    if exchange not in URLS:
        raise ValueError("CSI exchange must be NYSE, NASDAQ or AMEX")
    date.fromisoformat(retrieved_at[:10])
    try:
        rows = list(csv.reader(io.StringIO(text.lstrip("\ufeff")), strict=True))
        header = rows[0]
        if len(set(header)) != len(header) or any(len(row) != len(header) for row in rows[1:] if row):
            raise ValueError("CSI CSV is incomplete or has duplicate columns")
        raw = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)
    except (csv.Error, IndexError, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        raise ValueError("CSI did not return a complete CSV") from exc
    if not REQUIRED <= set(raw.columns) or raw.empty:
        raise ValueError("CSI schema changed or roster is empty")
    if not raw["CsiNumber"].str.fullmatch(r"[1-9]\d*").all() or raw["CsiNumber"].duplicated().any():
        raise ValueError("CSI numbers must be nonempty unique vendor-local positive integers")
    if not raw["IsActive"].isin(["0", "1"]).all():
        raise ValueError("CSI IsActive flag must be 0 or 1")
    if not raw["LegacyExchange"].eq(exchange).all():
        raise ValueError("CSI legacy exchange disagrees with the requested roster")
    ticker = raw["Symbol"].map(symbols.canonical)
    reason = pd.Series("", index=raw.index)
    reason.loc[raw["Exchange"].ne("") & ~raw["Exchange"].isin(US_EXCHANGES)] = "non_us_or_non_equity_current_scope"
    reason.loc[ticker.eq("")] = "unusable_raw_symbol"
    quarantine = raw.loc[reason.ne("")].assign(exclusion_reason=reason[reason.ne("")], source_url=URLS[exchange])
    kept = raw.loc[reason.eq("")].copy()
    flags = pd.Series("", index=kept.index)
    for col in ("StartDate", "EndDate"):
        text_date = kept[col]
        parsed = pd.to_datetime(text_date, format="%Y-%m-%d", errors="coerce")
        malformed = text_date.ne("") & (~text_date.str.fullmatch(r"\d{4}-\d{2}-\d{2}") | parsed.isna())
        flags.loc[malformed] += "invalid_vendor_date;"
    flags.loc[kept["StartDate"].ne("") & kept["EndDate"].ne("") & kept["StartDate"].gt(kept["EndDate"])] += "inverted_vendor_dates;"
    flags.loc[kept["StartDate"].ne("") & kept["StartDate"].lt("1960-01-01")] += "extreme_vendor_start_requires_review;"
    out = pd.DataFrame({
        "ticker": ticker.loc[kept.index], "source": "csi_inventory", "name": kept["Name"].str.strip(),
        "first_date": "", "last_date": "", "permno": "", "cik": "", "cusip": "",
        "evidence_kind": "undated_vendor_inventory", "date_basis": "vendor series coverage retained separately; not ticker-use dates",
        "source_url": URLS[exchange], "retrieved_at": retrieved_at,
        "vendor_id": "CSI:" + kept["CsiNumber"], "vendor_csi_number": kept["CsiNumber"],
        "raw_ticker": kept["Symbol"], "vendor_exchange_symbol": kept["ExchangeSymbol"],
        "vendor_legacy_exchange": kept["LegacyExchange"], "vendor_exchange": kept["Exchange"],
        "vendor_status": kept["IsActive"].map({"0": "vendor_inactive_unconfirmed", "1": "vendor_active_unconfirmed"}),
        "vendor_is_active": kept["IsActive"], "vendor_data_start_raw": kept["StartDate"],
        "vendor_data_end_raw": kept["EndDate"],
        "vendor_date_quality_flags": flags.map(lambda value: ";".join(sorted(set(filter(None, value.split(";")))))),
        "note": "Vendor-local instrument inventory. Current names/symbols can label older series; no CIK, listing dates or delisting dates inferred.",
    })
    return out.reset_index(drop=True), quarantine.reset_index(drop=True)


def fetch_inventory(exchange: str, *, retrieved_at: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    return parse_inventory(http.get(URLS[exchange], headers={"User-Agent": config.BROWSER_UA}, timeout=60, tries=2).text,
                           exchange=exchange, retrieved_at=retrieved_at)
