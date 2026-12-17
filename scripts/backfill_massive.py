"""Backfill Massive point-in-time ticker snapshots (slow: 5 calls/min, resumable).

Order is coarse to fine so a partial run is already useful:
yearly (first trading days of January) -> July -> April/October -> remaining months.
Each finished date is cached in data/raw/massive_hist/<date>.parquet.

    python scripts/backfill_massive.py --start-year 2003 --level quarterly
"""
from __future__ import annotations

import argparse
import sys
import time
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ticker_afterlife import config  # noqa: E402
from ticker_afterlife.sources import massive  # noqa: E402

OUT = config.RAW / "massive_hist"
OUT.mkdir(parents=True, exist_ok=True)


def first_weekday(year: int, month: int) -> str:
    day = date(year, month, 2)            # skip Jan 1 / holidays at month start
    while day.weekday() >= 5:
        day += timedelta(days=1)
    return day.isoformat()


def schedule(start_year: int, level: str) -> list[str]:
    today = date.today()
    years = range(start_year, today.year + 1)
    waves = [[1], [7], [4, 10]]
    if level == "monthly":
        waves.append([2, 3, 5, 6, 8, 9, 11, 12])
    dates = []
    for months in waves:
        for y in years:
            for m in months:
                d = first_weekday(y, m)
                if d < today.isoformat():
                    dates.append(d)
    return dates


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start-year", type=int, default=2003)
    ap.add_argument("--level", choices=["quarterly", "monthly"], default="quarterly")
    args = ap.parse_args()

    for active in (True, False):
        path = config.RAW / "massive_ref" / f"{'active' if active else 'inactive'}.parquet"
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            t0 = time.time()
            frame = massive.reference(active)
            frame.to_parquet(path, index=False)
            print(f"reference active={active}: {len(frame)} rows in {time.time()-t0:.0f}s", flush=True)

    for d in schedule(args.start_year, args.level):
        path = OUT / f"{d}.parquet"
        if path.exists():
            continue
        t0 = time.time()
        frame = massive.snapshot(d)
        frame.to_parquet(path, index=False)
        print(f"{d}: {len(frame)} tickers in {time.time()-t0:.0f}s", flush=True)
    print("exit backfill_massive done", flush=True)


if __name__ == "__main__":
    main()
