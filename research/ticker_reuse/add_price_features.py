"""Price, liquidity and market value of the old holder before its symbol was released (Alpaca, 2016+).

Point in time, two traps checked on 2026-12-10:
- Alpaca maps a symbol to its CURRENT company unless `asof` is given (ADPT returned Adaptive
  Biotechnologies' 2019 bars for Adeptus Health's 2017 release). Every request passes
  asof = release day, and only bars up to the release day are kept (the symbol's later bars
  belong to the next company).
- Split-adjusted prices use splits that happened later. Raw prices only (adjustment=raw);
  returns over a window that contains a split are dropped (|daily log return| > 1.5 days).

Variables (window ends on the release day; none says how or when the record was dated):
  has_price, log_close, penny (close < 1 USD), ret_250, ret_60, vol_60 (annualised),
  log_dollar_vol_60 (median close x volume), drawdown_250 (last close / 1-year high - 1),
  log_mktcap (last close x shares outstanding from filings known by then; XBRL, 2009+).

Raw bars are cached in data/raw/alpaca_release_bars/ (git-ignored: Alpaca data is not ours to
publish); the derived table price_features.parquet is git-ignored as well.
Needs APCA_API_KEY_ID / APCA_API_SECRET_KEY in the environment.

    python research/ticker_reuse/add_price_features.py
"""
from __future__ import annotations

import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
CACHE = HERE.parents[1] / "data" / "raw" / "alpaca_release_bars"
OUT = HERE / "price_features.parquet"
URL = "https://data.alpaca.markets/v2/stocks/bars"
ALPACA_START = pd.Timestamp("2016-01-04")
LOOKBACK_DAYS = 400
PER_MINUTE = 180
WORKERS = 10
SPLIT_JUMP = 1.5                     # a daily |log return| above this is a split, not a move


class Limiter:
    def __init__(self, per_minute: int):
        self.gap, self.lock, self.next = 60.0 / per_minute, threading.Lock(), time.monotonic()

    def wait(self):
        with self.lock:
            now = time.monotonic()
            self.next = max(self.next, now) + self.gap
            delay = self.next - self.gap - now
        if delay > 0:
            time.sleep(delay)


LIMIT = Limiter(PER_MINUTE)
HEADERS = {"APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID", ""),
           "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY", "")}


def fetch(ticker: str, day: str) -> pd.DataFrame:
    path = CACHE / f"{ticker}_{day}.parquet"
    if path.exists():
        return pd.read_parquet(path)
    start = (pd.Timestamp(day) - pd.Timedelta(days=LOOKBACK_DAYS)).date().isoformat()
    params = {"symbols": ticker, "timeframe": "1Day", "start": start, "end": day, "asof": day,
              "adjustment": "raw", "feed": "sip", "limit": 10000}
    for attempt in range(5):
        LIMIT.wait()
        try:
            r = requests.get(URL, headers=HEADERS, params=params, timeout=30)
        except requests.RequestException:
            time.sleep(5 * (attempt + 1))
            continue
        if r.status_code == 429:
            time.sleep(10 * (attempt + 1))
            continue
        r.raise_for_status()
        bars = pd.DataFrame(r.json().get("bars", {}).get(ticker, []))
        if len(bars):
            bars["t"] = pd.to_datetime(bars["t"]).dt.tz_convert(None).dt.normalize()
            bars = bars[bars["t"] <= pd.Timestamp(day)][["t", "c", "h", "v"]]
        else:
            bars = pd.DataFrame(columns=["t", "c", "h", "v"])
        bars.to_parquet(path, index=False)
        return bars
    raise RuntimeError(f"alpaca: repeated failures for {ticker} {day}")


def window_return(lr: pd.Series, n: int) -> float:
    tail = lr.tail(n)
    if len(tail) < n * 0.6 or (tail.abs() > SPLIT_JUMP).any():
        return np.nan
    return float(tail.sum())


def features(bars: pd.DataFrame, shares: float) -> dict:
    if len(bars) < 5:
        return {"has_price": 0.0}
    c = bars["c"].astype(float).to_numpy()
    lr = pd.Series(np.diff(np.log(c)))
    clean = lr[lr.abs() <= SPLIT_JUMP]
    last = c[-1]
    out = {"has_price": 1.0, "log_close": float(np.log(last)), "penny": float(last < 1),
           "ret_250": window_return(lr, 250), "ret_60": window_return(lr, 60),
           "vol_60": float(clean.tail(60).std() * np.sqrt(252)) if len(clean) >= 20 else np.nan,
           "log_dollar_vol_60": float(np.log1p(np.median((bars["c"] * bars["v"]).tail(60)))),
           "drawdown_250": float(last / bars["h"].astype(float).tail(250).max() - 1)}
    out["log_mktcap"] = float(np.log(last * shares)) if shares and shares > 0 else np.nan
    return out


def main() -> None:
    if not HEADERS["APCA-API-KEY-ID"]:
        raise SystemExit("APCA_API_KEY_ID is not set")
    CACHE.mkdir(parents=True, exist_ok=True)
    r = pd.read_parquet(HERE / "releases_plus.parquet")
    todo = r[pd.to_datetime(r["release_day"]) >= ALPACA_START + pd.Timedelta(days=60)]
    keys = list(dict.fromkeys(zip(todo["ticker"], todo["release_day"])))
    print(f"{len(keys)} releases to price", flush=True)
    done = {"n": 0}

    def one(key):
        bars = fetch(*key)
        done["n"] += 1
        if done["n"] % 500 == 0:
            print(f"  {done['n']}/{len(keys)}", flush=True)
        return key, bars

    with ThreadPoolExecutor(WORKERS) as pool:
        got = dict(pool.map(one, keys))
    rows = []
    for t, d, shares in zip(r["ticker"], r["release_day"], r["shares_out"]):
        f = features(got[(t, d)], shares) if (t, d) in got else {"has_price": np.nan}
        rows.append({"ticker": t, "release_day": d, **f})
    out = pd.DataFrame(rows)
    out.to_parquet(OUT, index=False)
    priced = out[out["has_price"] == 1]
    print(f"priced {len(priced)} of {out['has_price'].notna().sum()} releases since 2016; "
          f"market value known {priced['log_mktcap'].notna().mean():.0%}", flush=True)


if __name__ == "__main__":
    main()
