"""Nasdaq Reg SHO threshold lists: dated (symbol, security name, market) observations.

One pipe-separated file per trading day since 2005-01-03, published by Nasdaq Trader.
Until 2014-11-17 the file also lists OTC securities (market category U/u), which no
other free source here names before 2010. Only securities with persistent delivery
fails appear, so this is sparse evidence (like SEC fails-to-deliver), not a roster.

Raw files are cached in data/raw/regsho/ (resumable); the compiled observations go
to data/release/regsho_evidence.parquet as runs of consecutive listed days.

    python scripts/backfill_regsho.py            # download missing days, then compile
    python scripts/backfill_regsho.py --offline  # compile only
"""
from __future__ import annotations

import argparse
import sys
import time
import urllib.error
import urllib.request
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife import config, symbols  # noqa: E402

URL = "https://www.nasdaqtrader.com/dynamic/symdir/regsho/nasdaqth{day}.txt"
FIRST_DAY = date(2005, 1, 3)
FOLDER = config.RAW / "regsho"
PAUSE = 0.4                     # seconds between requests
HEADER = "Symbol|"
MAX_GAP_DAYS = 5                # a run survives weekends and one holiday
MISSING = "MISSING"             # marker file content for days with no list (holidays)


def _fetch(day: date) -> str | None:
    req = urllib.request.Request(URL.format(day=day.strftime("%Y%m%d")), headers={"User-Agent": "Mozilla/5.0"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                text = resp.read().decode("latin-1")
            return text if text.startswith(HEADER) else None
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 404):
                return None
            time.sleep(20 * (attempt + 1))
        except (urllib.error.URLError, TimeoutError):
            time.sleep(20 * (attempt + 1))
    raise RuntimeError(f"regsho: repeated failures on {day}")


def download() -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    day, got = FIRST_DAY, 0
    while day < date.today():
        path = FOLDER / f"{day.isoformat()}.txt"
        if day.weekday() < 5 and not path.exists():
            text = _fetch(day)
            path.write_text(text if text else MISSING, encoding="utf-8")
            got += 1
            if got % 250 == 0:
                print(f"  regsho: {got} days fetched, at {day}", flush=True)
            time.sleep(PAUSE)
        day += timedelta(days=1)
    print(f"regsho: download done, {got} new days", flush=True)


def _parse(text: str, day: str) -> pd.DataFrame:
    rows = []
    for line in text.splitlines()[1:]:
        parts = line.split("|")
        if len(parts) < 3 or not parts[0].strip() or parts[0].startswith("File Creation"):
            continue
        rows.append((symbols.canonical(parts[0].strip()), parts[1].strip(), parts[2].strip()))
    out = pd.DataFrame(rows, columns=["ticker", "name", "market"])
    out["date"] = day
    return out[out["ticker"].ne("")]


def _read_day(path: Path) -> pd.DataFrame:
    return _parse(path.read_text(encoding="utf-8"), path.stem)


def extend_runs(runs_: pd.DataFrame, day_obs: pd.DataFrame) -> pd.DataFrame:
    """Add one day of list rows to the compiled runs: a row continues the latest run of the
    same (ticker, name, market) when it is at most MAX_GAP_DAYS later, else it opens a run."""
    records = runs_.to_dict("records")
    latest = {}
    for i, r in enumerate(records):
        key = (r["ticker"], r["name"], r["market"])
        if key not in latest or r["last_date"] > records[latest[key]]["last_date"]:
            latest[key] = i
    for ticker, name, market, day in day_obs[["ticker", "name", "market", "date"]].itertuples(index=False, name=None):
        i = latest.get((ticker, name, market))
        if i is not None and records[i]["last_date"] >= day:
            continue                                   # day already compiled
        if i is not None and (date.fromisoformat(day) - date.fromisoformat(records[i]["last_date"])).days <= MAX_GAP_DAYS:
            records[i] = {**records[i], "last_date": day, "n_days": records[i]["n_days"] + 1}
        else:
            records.append({"ticker": ticker, "name": name, "market": market,
                            "first_date": day, "last_date": day, "n_days": 1})
            latest[(ticker, name, market)] = len(records) - 1
    return pd.DataFrame(records, columns=runs_.columns)


def update_recent(max_days: int = 30) -> int:
    """Daily job: fetch the lists published since the last compiled day (no raw cache)."""
    path = config.OUT / "regsho_evidence.parquet"
    runs_ = pd.read_parquet(path)
    if runs_.empty:
        raise RuntimeError("regsho: no compiled history; run the backfill first")
    day = max(date.fromisoformat(runs_["last_date"].max()) + timedelta(days=1),
              date.today() - timedelta(days=max_days))
    added = 0
    while day < date.today():
        if day.weekday() < 5:
            text = _fetch(day)
            if text:
                runs_ = extend_runs(runs_, _parse(text, day.isoformat()))
                added += 1
            time.sleep(PAUSE)
        day += timedelta(days=1)
    if added:
        config.write_parquet_atomic(runs_, path)
    return added


def compile_() -> None:
    days = [_read_day(p) for p in sorted(FOLDER.glob("*.txt")) if p.stat().st_size > len(MISSING)]
    if not days:
        return
    obs = pd.concat(days, ignore_index=True).sort_values(["ticker", "name", "market", "date"])
    when = pd.to_datetime(obs["date"])
    key = obs[["ticker", "name", "market"]].astype(str).agg("|".join, axis=1)
    new_run = key.ne(key.shift()) | (when.diff().dt.days > MAX_GAP_DAYS)
    obs["run"] = new_run.cumsum()
    runs_ = obs.groupby("run").agg(ticker=("ticker", "first"), name=("name", "first"), market=("market", "first"),
                                   first_date=("date", "min"), last_date=("date", "max"), n_days=("date", "size"))
    config.write_parquet_atomic(runs_.reset_index(drop=True), config.OUT / "regsho_evidence.parquet")
    print(f"regsho: {len(days)} days, {len(runs_)} runs, {runs_['ticker'].nunique()} tickers, "
          f"{obs['date'].min()}..{obs['date'].max()}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    if not parser.parse_args().offline:
        download()
    compile_()
