"""Symbol-change pages that only show recent changes, rebuilt from their Wayback copies.

Each page lists the last weeks / months of symbol changes; its archived copies taken
over the years add up to a long history:
  - nasdaq.com/markets/stocks/symbol-change-history.aspx   (2011-2019, paged; old, new, date)
  - api.nasdaq.com/.../symbolchangehistory                 (2020-2026, JSON; + company name)
  - eoddata.com/symbolchanges.aspx                         (2009-2026; exchange, old, new, date;
                                                            US exchanges kept)
Capture lists: data/raw/change_pages/cdx_*.txt (Wayback CDX). Parsed captures are cached
in data/raw/change_pages/rows/. Stored as events source "change_pages".

    python scripts/backfill_change_pages.py
"""
from __future__ import annotations

import gzip
import html
import json
import re
import zlib
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife import config, events, http  # noqa: E402
from ticker_afterlife.sources import archives  # noqa: E402

FOLDER = config.RAW / "change_pages"
ROWS = FOLDER / "rows"
US = {"NYSE", "NASDAQ", "AMEX", "OTCBB", "OTC", "ARCA", "BATS"}
TR = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S | re.I)
TD = re.compile(r"<td[^>]*>(.*?)</td>", re.S | re.I)
COLS = ["date", "old_ticker", "new_ticker", "new_name", "exchange"]


def _date(text: str) -> str:
    for fmt in ("%m/%d/%Y", "%d %b %Y", "%Y-%m-%d", "%b %d %Y"):
        try:
            return datetime.strptime(text.strip(), fmt).date().isoformat()
        except ValueError:
            pass
    return ""


def _cells(page: str) -> list[list[str]]:
    out = []
    for r in TR.findall(page):
        c = [html.unescape(re.sub(r"<[^>]+>", "", x)).replace("\xa0", " ").strip() for x in TD.findall(r)]
        if c:
            out.append(c)
    return out


def parse_nasdaq_old(raw: bytes) -> pd.DataFrame:
    rows = [{"date": _date(c[2]), "old_ticker": c[0], "new_ticker": c[1], "new_name": "", "exchange": ""}
            for c in _cells(raw.decode("latin-1")) if len(c) == 3 and _date(c[2])]
    return pd.DataFrame(rows, columns=COLS)


def parse_nasdaq_api(raw: bytes) -> pd.DataFrame:
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    data = (json.loads(raw).get("data") or {}).get("symbolChangeHistoryTable") or {}
    rows = [{"date": _date(r.get("effective", "")), "old_ticker": r.get("oldSymbol", ""),
             "new_ticker": r.get("newSymbol", ""), "new_name": r.get("companyName", ""), "exchange": ""}
            for r in data.get("rows") or []]
    return pd.DataFrame(rows, columns=COLS)


def parse_eoddata(raw: bytes) -> pd.DataFrame:
    rows = [{"date": _date(c[0]), "old_ticker": c[2], "new_ticker": c[4], "new_name": "", "exchange": c[3]}
            for c in _cells(raw.decode("latin-1")) if len(c) >= 5 and _date(c[0]) and c[1] in US and c[3] in US]
    return pd.DataFrame(rows, columns=COLS)


SA_ROW = re.compile(r'"date":"([A-Z][a-z]{2} \d{1,2}, \d{4})","oldsymbol":"([^"]*)","newsymbol":"([^"]*)","name":"([^"]*)"')


def _sa_symbol(sym: str) -> str:
    """stockanalysis marks links: '$XOM' (listed page), '!otc/QBCRF' (OTC page)."""
    return sym.split("/")[-1].lstrip("$!").strip()


def parse_stockanalysis(raw: bytes) -> pd.DataFrame:
    text = raw.decode("utf-8", errors="ignore").replace('\\"', '"')
    rows = [{"date": _date(d.replace(",", "").replace("  ", " ")) or _date(d), "old_ticker": _sa_symbol(o),
             "new_ticker": _sa_symbol(n), "new_name": nm, "exchange": ""} for d, o, n, nm in SA_ROW.findall(text)]
    return pd.DataFrame(rows, columns=COLS)


KINDS = {"cdx_nasdaq_com_markets": parse_nasdaq_old, "cdx_api_nasdaq": parse_nasdaq_api,
         "cdx_eoddata": parse_eoddata, "cdx_stockanalysis": parse_stockanalysis}


def captures() -> list[tuple[str, str, str]]:
    out = []
    for f in sorted(FOLDER.glob("cdx_*.txt")):
        kind = next((k for k in KINDS if f.stem.startswith(k)), None)
        if not kind:
            continue
        for line in f.read_text().splitlines():
            parts = line.split()
            if len(parts) >= 2:
                out.append((kind, parts[0], parts[1]))
    return out


def main() -> None:
    ROWS.mkdir(parents=True, exist_ok=True)
    todo = captures()
    print(f"change_pages: {len(todo)} captures", flush=True)
    for i, (kind, ts, url) in enumerate(todo, 1):
        path = ROWS / f"{kind}_{ts}_{zlib.crc32(url.encode()):08x}.parquet"
        if path.exists():
            continue
        try:
            frame = KINDS[kind](archives.wayback_fetch(ts, url))
        except (http.FetchError, ValueError, OSError) as exc:
            print(f"  skip {kind} {ts}: {type(exc).__name__}", flush=True)
            continue
        frame.to_parquet(path, index=False)
        if i % 20 == 0:
            print(f"  {i}/{len(todo)} {kind} {ts}: {len(frame)} rows", flush=True)
    files = sorted(ROWS.glob("*.parquet"))
    allrows = pd.concat([pd.read_parquet(f).assign(page=f.stem.split("_2")[0]) for f in files], ignore_index=True)
    allrows = allrows[(allrows["date"] != "") & (allrows["old_ticker"] != "") & (allrows["new_ticker"] != "")]
    allrows = allrows.drop_duplicates(["date", "old_ticker", "new_ticker"])
    ev = pd.DataFrame({"date": allrows["date"], "event_type": "symbol_change",
                       "old_ticker": allrows["old_ticker"], "new_ticker": allrows["new_ticker"],
                       "new_name": allrows["new_name"], "reason": "archived page " + allrows["page"]})
    n = events.upsert("change_pages", ev)
    print(f"change_pages: {len(allrows)} distinct changes "
          f"({allrows['date'].min()} .. {allrows['date'].max()}), {n} new events", flush=True)


if __name__ == "__main__":
    main()
