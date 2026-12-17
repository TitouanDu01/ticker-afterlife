"""Compile cached Massive snapshots into runs, and delisted tickers into events.

    python scripts/compile_massive.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife import config, events, runs, symbols  # noqa: E402
from ticker_afterlife.sources import massive  # noqa: E402


def main() -> None:
    folder = config.RAW / "massive_hist"
    snaps = {p.stem: massive.normalize(pd.read_parquet(p)) for p in sorted(folder.glob("*.parquet"))}
    runs.compile_source("massive_hist", snaps)
    print(f"massive_hist: {len(snaps)} snapshots compiled", flush=True)

    inactive = config.RAW / "massive_ref" / "inactive.parquet"
    if inactive.exists():
        n = events.upsert("massive_delisted", delisted_events(pd.read_parquet(inactive)))
        print(f"massive_delisted: {n} new events", flush=True)


def delisted_events(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame[frame["delisted_utc"].notna()]
    return pd.DataFrame({
        "date": pd.to_datetime(frame["delisted_utc"], utc=True).dt.date.astype(str),
        "event_type": "delisting_exchange",
        "old_ticker": frame["ticker"].map(symbols.canonical),
        "cik": frame["cik"].fillna("").astype(str).str.lstrip("0"),
        "old_name": frame["name"].fillna(""),
    })


if __name__ == "__main__":
    main()
