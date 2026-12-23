"""Backfill dated events and SEC issuer tables.

    python scripts/backfill_events.py --part sec --zip submissions.zip   # SEC bulk file, downloaded first
    python scripts/backfill_events.py --part finra    # FINRA OTC daily list 2019 -> today
    python scripts/backfill_events.py --part nasdaq   # Nasdaq symbol changes (last ~year)
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife import config, events, runs  # noqa: E402
from ticker_afterlife.sources import finra, nasdaq, sec  # noqa: E402

SUBMISSIONS_ZIP = Path(os.environ.get("SUBMISSIONS", config.RAW / "submissions.zip"))


def part_sec(zip_path: Path) -> None:
    profiles, names, evts = sec.parse_submissions_zip(zip_path)
    profiles.to_parquet(config.OUT / "sec_issuers.parquet", index=False, compression="zstd")
    names.to_parquet(config.OUT / "sec_name_history.parquet", index=False, compression="zstd")
    n = events.upsert("sec_forms", evts)
    print(f"sec: {len(profiles)} issuers, {len(names)} former names, {n} Form 25/15 events", flush=True)


def part_finra(start: date, refresh: bool = False) -> None:
    # Event effective dates are not query completion markers. An empty day also
    # needs a checkpoint; a day with one old event may still be only partial.
    checkpoint = runs.load_state().get("finra_effective_date_backfill", {})
    done = set() if refresh else set(checkpoint.get("dates", []))
    day, n_new, batch, completed = start, 0, [], []

    def flush() -> None:
        nonlocal n_new, batch, completed
        if not completed:
            return
        n_new += events.upsert("finra_daily_list", pd.concat(batch, ignore_index=True))
        state = runs.load_state()
        prior = state.get("finra_effective_date_backfill", {}).get("dates", [])
        state["finra_effective_date_backfill"] = {"dates": sorted(set(prior) | set(completed))}
        runs.save_state(state)
        batch, completed = [], []

    while day < date.today():
        if day.weekday() < 5 and day.isoformat() not in done:
            batch.append(finra.fetch_day(day.isoformat()))
            completed.append(day.isoformat())
        if day.day == 1 and completed:           # write once a month, not once a day
            flush()
            print(f"finra {day}: {n_new} new rows so far", flush=True)
        day += timedelta(days=1)
    flush()
    print(f"finra: {n_new} new rows", flush=True)


def part_nasdaq() -> None:
    frame = nasdaq.fetch_symbol_changes().assign(event_type="symbol_change")
    frame = frame.rename(columns={"name": "new_name"})
    print(f"nasdaq: {events.upsert('nasdaq_symbol_changes', frame)} new symbol changes", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", choices=["sec", "finra", "nasdaq"], required=True)
    ap.add_argument("--zip", type=Path, default=SUBMISSIONS_ZIP)
    ap.add_argument("--finra-start", default="2018-10-01")
    ap.add_argument("--finra-refresh", action="store_true", help="re-fetch completed announcement days to pick up corrections")
    args = ap.parse_args()
    if args.part == "sec":
        part_sec(args.zip)
    elif args.part == "finra":
        part_finra(date.fromisoformat(args.finra_start), refresh=args.finra_refresh)
    else:
        part_nasdaq()
    print(f"exit backfill_events {args.part} done", flush=True)


if __name__ == "__main__":
    main()
