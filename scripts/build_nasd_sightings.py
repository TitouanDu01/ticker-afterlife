"""NASD Notices to Members (1984-1996) -> dated NASDAQ sightings used by the build.

Input: data/release/historical_document_evidence.parquet (rows with source
'nasd_nms_notice', parsed from the FINRA-hosted notices by
scripts/collect_historical_documents.py). Output:
data/release/nasd_notice_sightings.parquet with one row per (ticker, company, day):

- NMS entries and NMS deletions: the printed entry/deletion day (else the notice day);
- symbol changes: the new symbol on the change day, the old symbol the day before;
- scheduled additions: the notice day (the security already traded on NASDAQ);
- pending rows and rows whose printed day was quarantined keep only the notice day.

Warrants, units, rights, preferred and other non-common symbols are dropped (NASDAQ
fifth-letter codes and words in the name). NMS designation is not exchange listing:
a row says only that the symbol and the company traded on NASDAQ on that day.

    python scripts/build_nasd_sightings.py
"""
from __future__ import annotations

import re
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife import config  # noqa: E402

SOURCE = config.OUT / "historical_document_evidence.parquet"
# the other 141 table-bearing notices (1983-1996), parsed with the same parser on 2026-11-15
EXTRA = config.RAW / "nasd_full" / "new_nasd_claims.parquet"
OUT = config.OUT / "nasd_notice_sightings.parquet"
COMMON_FIFTH = set("ABCFJKSY")          # class shares, exempt, foreign, voting/non-voting, SBI, ADR
NOT_COMMON = re.compile(r"\b(WTS?|WARRANTS?|UNITS?|UTS|RIGHTS?|RTS|PFD|PREFERRED|PREF|DEBENTURES?|NOTES?|BONDS?)\b", re.I)
SYMBOL = re.compile(r"^[A-Z]{4,5}$")
USABLE = {"reported_nms_designation_claim", "nms_designation_deletion_claim",
          "announced_symbol_or_name_change", "prospective_nms_designation_claim"}


def common_symbol(ticker: str, name: str) -> bool:
    if not SYMBOL.match(ticker or "") or NOT_COMMON.search(name or ""):
        return False
    return len(ticker) == 4 or ticker[-1] in COMMON_FIFTH


def sighting_day(row) -> str:
    printed = row.announced_effective_date or ""
    usable_date = (row.claim_type != "prospective_nms_designation_claim"
                   and row.effective_date_basis not in ("quarantined_numeric_date_order", "not_resolved")
                   and re.match(r"^\d{4}-\d{2}-\d{2}$", printed))
    day = printed if usable_date else row.published_date
    if row.claim_type == "announced_symbol_or_name_change" and row.transition_role == "outgoing" and usable_date:
        day = (date.fromisoformat(day) - timedelta(days=1)).isoformat()     # the old symbol, the day before
    return day


def build(frame: pd.DataFrame) -> pd.DataFrame:
    nasd = frame[frame["source"].eq("nasd_nms_notice") & frame["claim_type"].isin(USABLE)].fillna("")
    rows = []
    for r in nasd.itertuples(index=False):
        if not common_symbol(r.ticker, r.name):
            continue
        day = sighting_day(r)
        if not day:
            continue
        rows.append({"item": r.document_id, "company": r.name.strip(), "date": day,
                     "date_basis": "nasd_notice_row_day" if day != r.published_date else "nasd_notice_publication_day",
                     "ticker": r.ticker, "exchange": "NASDAQ", "cik": "", "claim_type": r.claim_type,
                     "source_url": r.source_url})
    out = pd.DataFrame(rows, columns=["item", "company", "date", "date_basis", "ticker", "exchange", "cik",
                                      "claim_type", "source_url"])
    return out.drop_duplicates(["ticker", "company", "date"]).sort_values(["ticker", "date"]).reset_index(drop=True)


def main() -> None:
    frames = [pd.read_parquet(SOURCE)] + ([pd.read_parquet(EXTRA)] if EXTRA.exists() else [])
    out = build(pd.concat(frames, ignore_index=True))
    config.write_parquet_atomic(out, OUT)
    print(f"nasd notice sightings: {len(out)} rows, {out['ticker'].nunique()} tickers, "
          f"{out['date'].min()} to {out['date'].max()}")


if __name__ == "__main__":
    main()
