"""FINRA daily short-sale volume files -> "this symbol traded on these days" runs.

FINRA publishes one file per trading day and reporting facility since 2009-08-03:
FNSQ (Nasdaq TRF) and FNYX (NYSE TRF) for exchange-listed symbols, FORF (ORF) for OTC
equities. A symbol appears when it had off-exchange volume that day, so the first and
last day of a run are close to the first and last trading day of the symbol, to the
day. No names and no identifiers: this dates tickers, it does not identify issuers.

The raw files (about 2.5 GB in total) are not kept. Each day is reduced on the fly to
runs per (symbol, venue): consecutive days with gaps of at most MAX_GAP_DAYS. Progress
is checkpointed in data/state/finra_shvol_state.json so the job can resume.

    python scripts/backfill_finra_shvol.py
"""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife import config, symbols  # noqa: E402

URL = "https://cdn.finra.org/equity/regsho/daily/{facility}shvol{day}.txt"
FACILITIES = {"FNSQ": "listed", "FNYX": "listed", "FORF": "otc"}
FIRST_DAY = date(2009, 8, 3)
MAX_GAP_DAYS = 10               # thin OTC names do not print every day
PAUSE = 0.25
CHECKPOINT_EVERY = 50           # days
STATE = config.STATE / "finra_shvol_state.json"
OUT = config.OUT / "finra_traded_runs.parquet"


def _fetch(facility: str, day: date) -> set[str]:
    req = urllib.request.Request(URL.format(facility=facility, day=day.strftime("%Y%m%d")),
                                 headers={"User-Agent": "Mozilla/5.0"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                text = resp.read().decode("latin-1")
            out = set()
            for line in text.splitlines()[1:]:
                parts = line.split("|")
                if len(parts) >= 5 and parts[0].isdigit():
                    ticker = symbols.canonical(parts[1].strip())
                    if ticker:
                        out.add(ticker)
            return out
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 404):
                return set()                       # holiday or facility not yet reporting
            time.sleep(20 * (attempt + 1))
        except (urllib.error.URLError, TimeoutError):
            time.sleep(20 * (attempt + 1))
    raise RuntimeError(f"finra shvol: repeated failures on {facility} {day}")


def _load() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"next_day": FIRST_DAY.isoformat(), "open": {}, "closed": []}


def _save(state: dict) -> None:
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state), encoding="utf-8")
    tmp.replace(STATE)


def _write(state: dict) -> None:
    rows = state["closed"] + [[*key.split("|"), *span] for key, span in state["open"].items()]
    frame = pd.DataFrame(rows, columns=["venue", "ticker", "first_date", "last_date", "n_days"])
    config.write_parquet_atomic(frame.sort_values(["ticker", "venue", "first_date"]).reset_index(drop=True), OUT)


def main() -> None:
    state = _load()
    day, done = date.fromisoformat(state["next_day"]), 0
    while day < date.today():
        if day.weekday() < 5:
            seen: dict[str, set[str]] = {"listed": set(), "otc": set()}
            for facility, venue in FACILITIES.items():
                seen[venue] |= _fetch(facility, day)
                time.sleep(PAUSE)
            iso = day.isoformat()
            for venue, tickers in seen.items():
                for ticker in tickers:
                    key = f"{venue}|{ticker}"
                    span = state["open"].get(key)
                    if span and (day - date.fromisoformat(span[1])).days <= MAX_GAP_DAYS:
                        span[1], span[2] = iso, span[2] + 1
                    else:
                        if span:
                            state["closed"].append([venue, ticker, *span])
                        state["open"][key] = [iso, iso, 1]
            done += 1
            if done % CHECKPOINT_EVERY == 0:
                state["next_day"] = (day + timedelta(days=1)).isoformat()
                _save(state)
                print(f"  finra shvol: at {iso}, {len(state['open'])} open runs, {len(state['closed'])} closed",
                      flush=True)
        day += timedelta(days=1)
    state["next_day"] = day.isoformat()
    _save(state)
    _write(state)
    print(f"finra shvol: done to {day}, {len(state['open']) + len(state['closed'])} runs", flush=True)


if __name__ == "__main__":
    main()
