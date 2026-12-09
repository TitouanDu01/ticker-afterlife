"""Backfill historical snapshots from the Wayback Machine and US Markets TimeMachine.

Parsed snapshots are cached in data/raw/snap/<source>/<date>.parquet (resumable),
then compiled into data/runs/<source>.parquet.

    python scripts/backfill_archives.py --part wayback
    python scripts/backfill_archives.py --part timemachine
"""
from __future__ import annotations

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife import config, http, runs  # noqa: E402
from ticker_afterlife.sources import archives, nasdaq, sec  # noqa: E402

SNAP = config.RAW / "snap"
MIN_SPACING_DAYS = {"sec_company_tickers": 28, "sec_ticker_txt": 28}   # Nasdaq: keep every capture

PARSERS = {
    "sec_company_tickers": sec.parse_company_tickers,
    "sec_ticker_txt": sec.parse_ticker_txt,
    "nasdaq_traded": nasdaq.parse_symdir,
    "nasdaq_other": nasdaq.parse_symdir,
    "nasdaq_listed": nasdaq.parse_symdir,
}


def cached(source: str) -> dict[str, pd.DataFrame]:
    folder = SNAP / source
    return {p.stem: pd.read_parquet(p) for p in sorted(folder.glob("*.parquet"))}


def store(source: str, day: str, frame: pd.DataFrame) -> None:
    folder = SNAP / source
    folder.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(folder / f"{day}.parquet", index=False)


def wayback() -> None:
    for kind, urls in archives.WAYBACK_TARGETS.items():
        source = f"wb_{kind}"
        captures: dict[str, tuple[str, str]] = {}
        for url in urls:
            for ts, original in archives.wayback_index(url):
                captures.setdefault(f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}", (ts, original))
        spacing = MIN_SPACING_DAYS.get(kind, 0)
        have = {p.stem for p in (SNAP / source).glob("*.parquet")}
        last_kept = None
        todo = []
        for day in sorted(captures):
            d = date.fromisoformat(day)
            if last_kept and (d - last_kept).days < spacing:
                continue
            last_kept = d
            todo.append(day)
        print(f"{source}: {len(captures)} daily captures, {len(todo)} kept, {len(have)} cached", flush=True)
        for day in todo:
            if day in have:
                continue
            ts, original = captures[day]
            try:
                frame = PARSERS[kind](archives.wayback_fetch(ts, original))
            except (http.FetchError, ValueError, KeyError, StopIteration) as exc:
                print(f"  skip {source} {day}: {exc}", flush=True)
                continue
            if len(frame) < 500:          # truncated / error page captured as 200
                print(f"  skip {source} {day}: only {len(frame)} rows", flush=True)
                continue
            store(source, day, frame)
        runs.compile_source(source, cached(source))
        print(f"{source}: compiled", flush=True)


def timemachine(until: date) -> None:
    pairs = {"sec_daily": ("edgar", "company_tickers_exchange", sec.parse_company_tickers),
             "nasdaq_daily": ("nasdaq", "nasdaqtraded", nasdaq.parse_symdir)}
    for source, (src, name, parser) in pairs.items():
        have = {p.stem for p in (SNAP / source).glob("*.parquet")}
        for day in archives.timemachine_dates(until):
            if day.isoformat() in have:
                continue
            payload = archives.timemachine_fetch(src, name, day)
            if payload is None:
                continue
            frame = parser(payload)
            if len(frame) >= 500:
                store(source, day.isoformat(), frame)
        snaps = cached(source)
        runs.compile_source(source, snaps)
        print(f"{source}: {len(snaps)} TimeMachine days compiled", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", choices=["wayback", "timemachine"], required=True)
    args = ap.parse_args()
    if args.part == "wayback":
        wayback()
    else:
        timemachine(date.today() - timedelta(days=1))
    print(f"exit backfill_archives {args.part} done", flush=True)


if __name__ == "__main__":
    main()
