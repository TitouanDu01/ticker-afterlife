"""Nasdaq.com "InfoQuotes Symbol List" pages on the Wayback Machine, 2000-2003.

Each page lists company name, ticker, market cap and a short business description
for one exchange (Q = Nasdaq, N = NYSE, 1 = AMEX, O = probably OTC BB) and one
starting letter. The capture list (data/raw/nasdaq_com/captures.txt, from the
Wayback CDX index) is sampled to one capture per page and quarter.

    python scripts/backfill_nasdaq_com.py --part fetch     # slow: Wayback rate limits
    python scripts/backfill_nasdaq_com.py --part compile   # quarterly snapshots + CIK link

The pages carry no CIK. `compile` links each name to the SEC CIK whose current or
former name matches and whose EDGAR filing lifetime covers the quarter (unique
match only), and stores the linked rows as source "nasdaq_com".
"""
from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife import build, config, http, runs  # noqa: E402
from ticker_afterlife.sources import archives  # noqa: E402

FOLDER = config.RAW / "nasdaq_com"
PAGES = FOLDER / "pages"
EXCHANGES = {"Q": "NASDAQ", "N": "NYSE", "1": "AMEX", "O": "OTCBB"}
ROW = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S | re.I)
CELL = re.compile(r"<td[^>]*>(.*?)</td>", re.S | re.I)
TICKER = re.compile(r"^[A-Z][A-Z0-9.^$/-]{0,9}$")


def page_key(url: str) -> tuple[str, str, str] | None:
    q = {k.lower(): v[0] for k, v in parse_qs(urlsplit(html.unescape(url)).query).items()}
    ex = q.get("exchange", "")
    if ex not in EXCHANGES:
        return None
    return ex, q.get("start", "0").upper() or "0", q.get("page", "1")


def plan() -> pd.DataFrame:
    rows = []
    for line in (FOLDER / "captures.txt").read_text().splitlines():
        parts = line.split()
        if len(parts) != 2 or not parts[0][:4].isdigit():
            continue
        key = page_key(parts[1])
        if key:
            rows.append({"ts": parts[0], "url": parts[1], "exchange": key[0], "start": key[1], "page": key[2]})
    frame = pd.DataFrame(rows)
    frame["quarter"] = pd.to_datetime(frame["ts"].str[:8]).dt.to_period("Q").astype(str)
    frame = frame[frame["quarter"] <= "2004Q2"]
    return (frame.sort_values("ts").groupby(["exchange", "start", "page", "quarter"]).tail(1)
                 .sort_values(["quarter", "exchange", "start", "page"]).reset_index(drop=True))


def parse_page(raw: bytes) -> pd.DataFrame:
    text = re.sub(r"<script.*?</script>", "", raw.decode("latin-1"), flags=re.S | re.I)
    out = []
    for r in ROW.findall(text):
        cells = [html.unescape(re.sub(r"<[^>]+>", "", c)).replace("\xa0", " ").strip() for c in CELL.findall(r)]
        if len(cells) >= 3 and TICKER.match(cells[1]) and cells[0] and len(cells[0]) < 120:
            out.append({"name": cells[0], "ticker": cells[1], "market_cap": cells[2]})
    return pd.DataFrame(out, columns=["name", "ticker", "market_cap"])


def fetch() -> None:
    PAGES.mkdir(parents=True, exist_ok=True)
    todo = plan()
    print(f"nasdaq_com: {len(todo)} page captures planned "
          f"({todo['quarter'].min()} .. {todo['quarter'].max()})", flush=True)
    for i, r in enumerate(todo.itertuples(index=False), 1):
        path = PAGES / f"{r.ts}_{r.exchange}_{r.start}_{r.page}.parquet"
        if path.exists():
            continue
        try:
            frame = parse_page(archives.wayback_fetch(r.ts, r.url))
        except http.FetchError as exc:
            print(f"  skip {r.ts} {r.exchange}{r.start}: {exc}", flush=True)
            continue
        frame.assign(exchange=EXCHANGES[r.exchange]).to_parquet(path, index=False)
        if i % 25 == 0:
            print(f"  {i}/{len(todo)} {r.quarter} {r.exchange}{r.start}: {len(frame)} rows", flush=True)


def compile_() -> None:
    files = sorted(PAGES.glob("*.parquet"))
    if not files:
        print("nasdaq_com: no pages yet", flush=True)
        return
    frames = []
    for f in files:
        ts = f.stem.split("_")[0]
        frames.append(pd.read_parquet(f).assign(quarter=str(pd.Period(pd.Timestamp(ts[:8]), "Q"))))
    allrows = pd.concat(frames, ignore_index=True).drop_duplicates(["quarter", "ticker", "name"])
    allrows.to_parquet(FOLDER / "rows.parquet", index=False)
    index, lifetimes = build._NameIndex(build.sec_names_by_cik()), build.sec_lifetimes()
    cache: dict[tuple, str] = {}
    snaps = {}
    for q, g in allrows.groupby("quarter"):
        per = pd.Period(q, "Q")
        lo, hi = per.start_time.date().isoformat(), per.end_time.date().isoformat()
        ciks = []
        for name in g["name"]:
            key = (name, q)
            if key not in cache:
                cache[key] = index.find(name, lo, hi, lifetimes, exclude="")
            ciks.append(cache[key])
        snap = g.assign(cik=ciks)
        snap = snap[snap["cik"] != ""]
        snaps[(per.start_time + pd.Timedelta(days=45)).date().isoformat()] = pd.DataFrame(
            {"ticker": snap["ticker"], "cik": snap["cik"], "name": snap["name"], "exchange": snap["exchange"],
             "sec_type": "", "figi": ""})
        print(f"  {q}: {len(g)} listings, {len(snap)} linked to a CIK", flush=True)
    runs.compile_source("nasdaq_com", snaps)
    print(f"nasdaq_com: {len(snaps)} quarterly snapshots compiled", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", choices=["fetch", "compile"], required=True)
    part = ap.parse_args().part
    fetch() if part == "fetch" else compile_()
    print(f"exit backfill_nasdaq_com {part} done", flush=True)


if __name__ == "__main__":
    main()
