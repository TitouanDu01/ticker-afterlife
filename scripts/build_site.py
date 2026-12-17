"""Data for the interactive site (site/index.html): one compact JSON of NYSE + NASDAQ stock periods.

site/data.json      {"built": day, "cols": [...], "rows": [[...], ...]} read by index.html with fetch()
site/standalone.html  index.html with the data (and the watchlist) inside, to open from disk
site/files/           the three ML tables as csv.gz, linked from the page for download

    python scripts/build_site.py        (after scripts/build_ml_export.py)
"""
from __future__ import annotations

import json
import shutil
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PERIODS = ROOT / "data" / "public" / "ml" / "stock_periods.parquet"
SITE = ROOT / "site"
FILES = ["stock_periods.csv.gz", "stocks.csv.gz", "ticker_timeline.csv.gz"]
COLS = ["taid", "ticker", "name", "cik", "exchange", "from", "to", "active", "ended", "holder_no",
        "free_days_before", "adr", "prev_ticker", "next_ticker", "taken_again_on"]


def rows(p: pd.DataFrame) -> list[list]:
    out = []
    for r in p.itertuples(index=False):
        free = r.ticker_free_days_before
        out.append([r.taid, r.ticker, " ".join(str(r.issuer_name).split()), str(r.cik or ""),
                    r.exchange_group, r.valid_from, r.valid_to or "", int(bool(r.is_active)), r.ended_because,
                    int(r.ticker_holder_no), None if pd.isna(free) else int(free),
                    int(r.security_class == "adr"), r.prev_ticker_same_stock or "", r.next_ticker_same_stock or "",
                    r.ticker_taken_again_on or ""])
    return out


def main() -> None:
    p = pd.read_parquet(PERIODS)
    payload = {"built": date.today().isoformat(), "cols": COLS, "rows": rows(p)}
    text = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
    SITE.mkdir(exist_ok=True)
    (SITE / "data.json").write_text(text, encoding="utf-8")
    page = (SITE / "index.html").read_text(encoding="utf-8")
    inline = '<script id="inline-data" type="application/json">' + text.replace("<", "\\u003c") + "</script>"
    watch = SITE / "watchlist.json"
    if watch.exists():
        inline += ('<script id="inline-watch" type="application/json">'
                   + watch.read_text(encoding="utf-8").replace("<", "\\u003c") + "</script>")
    (SITE / "files").mkdir(exist_ok=True)
    for name in FILES:
        shutil.copyfile(PERIODS.parent / name, SITE / "files" / name)
    (SITE / "standalone.html").write_text(page.replace("<!--INLINE-DATA-->", inline), encoding="utf-8")
    print(f"site data: {len(payload['rows'])} periods, {len(text) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
