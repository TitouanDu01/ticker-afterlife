"""OpenFIGI /v3/filter: every US equity Bloomberg has a FIGI for, delisted included.

Gives per FIGI: last ticker (dead securities keep their last symbol, some get a
placeholder like 7777666D), name, security type, share-class FIGI. No dates.
Free without an API key (about 5 filter requests per minute, 100 rows each).
Resumable: pages are appended to data/raw/openfigi/<type>.jsonl and the paging
token is kept in <type>.next.

The filter pages through at most 15,000 results per query (150 pages of 100).
Types larger than that are split by stateCode (one query per value listed by
/v3/mapping/values/stateCode); rows without a stateCode cannot be reached that way,
so coverage is reported against the type total.

    python scripts/backfill_openfigi.py
"""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife import config  # noqa: E402

URL = "https://api.openfigi.com/v3/filter"
FOLDER = config.RAW / "openfigi"
TYPES = ["Common Stock", "Depositary Receipt", "Preference", "ETP", "REIT", "Closed-End Fund",
         "Mutual Fund", "Unit", "Warrant", "Right", "Partnership Shares", "Tracking Stk", "Ltd Part"]
MAX_RESULTS = 15_000           # documented cap per filter query
SPLIT_TYPES = ["Common Stock", "Warrant"]   # larger than the cap; Mutual Fund skipped (not exchange tickers)
STATE_URL = "https://api.openfigi.com/v3/mapping/values/stateCode"
PAUSE = 13.0                    # seconds between requests (keyless limit ~5/min)
PLACEHOLDER = re.compile(r"^\d+[A-Z]?$")


class StaleToken(RuntimeError):
    """The saved paging token is no longer accepted by OpenFIGI."""


def _post(body: dict) -> dict:
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                reply = json.load(resp)
            if reply.get("error") == "Invalid start value." and "start" in body:
                raise StaleToken(reply["error"])
            if reply.get("error"):
                # An error body has no "next" token; treating it as the last page
                # silently truncated the first download (Common Stock stopped at 9,100).
                raise RuntimeError(f"OpenFIGI error: {reply['error']}")
            return reply
        except urllib.error.HTTPError as exc:
            if exc.code == 429:
                time.sleep(60 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError):
            time.sleep(30 * (attempt + 1))
    raise RuntimeError("OpenFIGI: too many failures")


def fetch_type(sec_type: str, extra: dict | None = None, tag: str = "") -> int:
    slug = re.sub(r"\W+", "_", sec_type).lower() + (f"__{tag}" if tag else "")
    data_path, next_path = FOLDER / f"{slug}.jsonl", FOLDER / f"{slug}.next"
    if next_path.exists() and next_path.read_text().strip() == "DONE":
        return 0
    token = next_path.read_text().strip() if next_path.exists() else None
    total, n = None, 0
    while True:
        body = {"exchCode": "US", "marketSecDes": "Equity", "securityType2": sec_type,
                "includeUnlistedEquities": True, **(extra or {})}
        if token:
            body["start"] = token
        try:
            reply = _post(body)
        except StaleToken:
            # Paging tokens expire; a slice interrupted earlier restarts from page 1
            # (its partial rows are dropped so the file holds one clean pass).
            print(f"  {slug}: paging token expired, restarting this slice", flush=True)
            data_path.unlink(missing_ok=True)
            token, n = None, 0
            continue
        total = reply.get("total", total)
        with data_path.open("a", encoding="utf-8") as f:
            for row in reply.get("data") or []:
                f.write(json.dumps(row) + "\n")
        n += len(reply.get("data") or [])
        token = reply.get("next")
        next_path.write_text(token or "DONE")
        if n % 5000 < 100:
            print(f"  {sec_type}: {n} this run (total {total})", flush=True)
        if not token:
            break
        time.sleep(PAUSE)
    print(f"{sec_type}: done, {n} rows this run, total reported {total}", flush=True)
    return n


def state_codes() -> list[str]:
    with urllib.request.urlopen(STATE_URL, timeout=60) as resp:
        return list(json.load(resp)["values"])


def fetch_split(sec_type: str) -> None:
    for code in state_codes():
        fetch_type(sec_type, {"stateCode": code}, f"state_{code}")
        time.sleep(PAUSE)


def compile_() -> None:
    frames = []
    for f in sorted(FOLDER.glob("*.jsonl")):
        frames.append(pd.read_json(f, lines=True, dtype=False))
    if not frames:
        return
    out = pd.concat(frames, ignore_index=True).drop_duplicates("figi")
    out = out.reindex(columns=["figi", "compositeFIGI", "shareClassFIGI", "ticker", "name", "securityType",
                               "securityType2", "exchCode", "securityDescription"]).fillna("").astype(str)
    out["placeholder_ticker"] = out["ticker"].str.match(PLACEHOLDER)
    out.to_parquet(config.OUT / "ref_openfigi_us_equity.parquet", index=False)
    print(f"openfigi: {len(out)} FIGIs, {int(out['placeholder_ticker'].sum())} with placeholder tickers, "
          f"{out['ticker'].nunique()} distinct tickers", flush=True)


def main() -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    for t in TYPES:
        fetch_type(t)
        time.sleep(PAUSE)
    for t in SPLIT_TYPES:
        fetch_split(t)
    compile_()
    print("exit backfill_openfigi done", flush=True)


if __name__ == "__main__":
    main()
