"""Filings in which a company names a symbol as its own (SEC full-text search, 2001+).

For every released symbol, EDGAR full-text search finds registration and offering documents
(S-1, F-1, their amendments, 424B1/424B4 prospectuses, S-4/F-4 merger documents) that contain
"symbol XXXX" or "symbols XXXX" ("we have applied to list our common stock on Nasdaq under the
symbol XXXX"). Each hit is a dated claim: company (CIK), filing day, form.

Output: symbol_claims.parquet (ticker, cik, name, file_date, form). Public SEC data.
Replies are cached per ticker in data/raw/efts_symbol/ so a stopped run resumes.
Limits: one-letter symbols are skipped ("symbol A" is everywhere); ETF prospectuses list
tickers in tables and are not covered; at most 300 hits per symbol are read.

    python research/ticker_reuse/collect_symbol_claims.py
"""
from __future__ import annotations

import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ticker_afterlife import http  # noqa: E402
from ticker_afterlife.sources.sec import _headers  # noqa: E402

EFTS = "https://efts.sec.gov/LATEST/search-index"
FORMS = "S-1,S-1/A,F-1,F-1/A,424B1,424B4,S-4,S-4/A,F-4,F-4/A"
CACHE = ROOT / "data" / "raw" / "efts_symbol"
OUT = HERE / "symbol_claims.parquet"
FIRST_DAY, LAST_DAY = "2001-01-01", "2026-12-10"
PAGE, MAX_HITS = 100, 300
WORKERS, GAP = 6, 0.14          # about 7 requests a second, under the SEC's 10/s
_lock, _next = threading.Lock(), [0.0]


def pace() -> None:
    with _lock:
        now = time.monotonic()
        _next[0] = max(_next[0], now) + GAP
        delay = _next[0] - GAP - now
    if delay > 0:
        time.sleep(delay)


def query(ticker: str) -> list[dict]:
    path = CACHE / f"{ticker}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    rows, start = [], 0
    while start < MAX_HITS:
        params = {"q": f'"symbol {ticker}" OR "symbols {ticker}"', "forms": FORMS, "dateRange": "custom",
                  "startdt": FIRST_DAY, "enddt": LAST_DAY, "from": start}
        pace()
        payload = http.get(EFTS, params=params, headers=_headers()).json()
        if "hits" not in payload:
            raise http.FetchError(f"EFTS reply without hits for {ticker}")
        hits = payload["hits"]["hits"]
        for h in hits:
            s = h["_source"]
            rows.append({"cik": (s.get("ciks") or [""])[0].lstrip("0"), "name": (s.get("display_names") or [""])[0],
                         "file_date": s.get("file_date", ""), "form": s.get("form", "")})
        total = payload["hits"]["total"]["value"]
        start += PAGE
        if not hits or start >= total:
            break
    path.write_text(json.dumps(rows), encoding="utf-8")
    return rows


def main() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    r = pd.read_parquet(HERE / "releases_plus.parquet")
    tickers = sorted({t for t in r["ticker"] if len(t) >= 2})
    print(f"{len(tickers)} symbols to search", flush=True)
    out, done = [], [0]

    failed = []

    def one(t):
        try:
            rows = query(t)
        except http.FetchError as exc:          # an HTTP 500 on one symbol must not stop the rest
            failed.append(t)
            print(f"  failed {t}: {exc}", flush=True)
            rows = []
        done[0] += 1
        if done[0] % 1000 == 0:
            print(f"  {done[0]}/{len(tickers)} symbols", flush=True)
        return t, rows

    with ThreadPoolExecutor(WORKERS) as pool:
        for t, rows in pool.map(one, tickers):
            out.extend({"ticker": t, **row} for row in rows)
    print(f"failed symbols ({len(failed)}): {' '.join(failed[:50])}", flush=True)
    claims = pd.DataFrame(out).drop_duplicates()
    claims.to_parquet(OUT, index=False)
    print(f"{len(claims)} claims, {claims['ticker'].nunique()} symbols, {claims['cik'].nunique()} companies", flush=True)


if __name__ == "__main__":
    main()
