"""Data of the website and its single-file version.

site/data.json        {"built", "until", "cols", "rows"}: the NYSE and NASDAQ stock periods.
                      until = last day seen in the data
site/files/           the three tables as csv.gz, linked from the page
site/standalone.html  the page with css, js and every json inside, to open from disk

The page itself is written by hand: site/index.html, site/css/*.css, site/js/*.js.
watchlist.json and free.json come from scripts/build_watchlist.py, duel.json from research/ticker_reuse/eval_by_quarter.py.
experiments.json (what was tried on the model) is optional: the page hides that part without it.

    python scripts/build_site.py               after scripts/build_ml_export.py
    python scripts/build_site.py --page-only   only standalone.html, from the json files in site/
"""
from __future__ import annotations

import argparse
import base64
import json
import re
import shutil
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PERIODS = ROOT / "data" / "public" / "ml" / "stock_periods.parquet"
RUNS = ROOT / "data" / "release" / "finra_traded_runs.parquet"
SITE = ROOT / "site"
SITE_URL = "https://titouandu01.github.io/ticker-afterlife/"
FILES = ["stock_periods.csv.gz", "stocks.csv.gz", "ticker_timeline.csv.gz"]
JSON_FILES = ["data", "watchlist", "duel", "free", "experiments"]
INLINE_IDS = {"data": "inline-data", "watchlist": "inline-watch", "duel": "inline-duel", "free": "inline-free",
              "experiments": "inline-experiments"}  # read by js/data.js
COLS = ["taid", "ticker", "name", "cik", "exchange", "from", "to", "active", "ended", "holder_no",
        "free_days_before", "adr", "prev_ticker", "next_ticker", "taken_again_on", "moves"]


def moves(exchanges: str, since: str) -> str:
    """"NYSE 1972-08-25,NASDAQ 2025-12-09" for a stock that changed exchange, else ''."""
    path = str(exchanges or "").split(">")
    return ",".join(f"{e} {d}" for e, d in zip(path, str(since or "").split(">"))) if len(path) > 1 else ""


def rows(p: pd.DataFrame) -> list[list]:
    out = []
    for r in p.itertuples(index=False):
        free = r.ticker_free_days_before
        out.append([r.taid, r.ticker, " ".join(str(r.issuer_name).split()), str(r.cik or ""),
                    r.exchange_group, r.valid_from, r.valid_to or "", int(bool(r.is_active)), r.ended_because,
                    int(r.ticker_holder_no), None if pd.isna(free) else int(free),
                    int(r.security_class == "adr"), r.prev_ticker_same_stock or "", r.next_ticker_same_stock or "",
                    r.ticker_taken_again_on or "", moves(r.exchanges, r.exchanges_since)])
    return out


def last_day(p: pd.DataFrame) -> str:
    """Last day seen in the data, never the day of the build."""
    days = [p["valid_from"].max(), p["valid_to"].fillna("").max()]
    if RUNS.exists():                                   # same day as the ranking
        days.append(pd.read_parquet(RUNS, columns=["last_date"])["last_date"].max())
    return min(max(str(d)[:10] for d in days), date.today().isoformat())


def write_data() -> None:
    p = pd.read_parquet(PERIODS)
    payload = {"built": date.today().isoformat(), "until": last_day(p), "cols": COLS, "rows": rows(p)}
    text = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
    (SITE / "data.json").write_text(text, encoding="utf-8")
    (SITE / "files").mkdir(exist_ok=True)
    for name in FILES:
        shutil.copyfile(PERIODS.parent / name, SITE / "files" / name)
    print(f"site data: {len(payload['rows'])} periods up to {payload['until']}, {len(text) / 1e6:.1f} MB")


def standalone(site: Path) -> str:
    """index.html with the style, the scripts and the json files written inside."""
    def text(name: str) -> str:
        return (site / name).read_text(encoding="utf-8")

    page = text("index.html")
    page = re.sub(r'<link rel="stylesheet" href="(css/[^"]+)">',
                  lambda m: f"<style>\n{text(m[1])}</style>", page)
    page = re.sub(r'<script src="(js/[^"]+)"></script>',
                  lambda m: f"<script>\n{text(m[1])}</script>", page)
    icon = base64.b64encode((site / "favicon.svg").read_bytes()).decode()
    page = page.replace('href="favicon.svg"', f'href="data:image/svg+xml;base64,{icon}"')
    # the download links of a file opened from disk lead to the website
    page = re.sub(r'href="(files/[^"]+|watchlist\.json|free\.json)"', lambda m: f'href="{SITE_URL}{m[1]}" target="_blank" rel="noopener"', page)
    blocks = [f'<script id="{INLINE_IDS[name]}" type="application/json">'
              + text(f"{name}.json").replace("<", "\\u003c") + "</script>"
              for name in JSON_FILES if (site / f"{name}.json").exists()]
    return page.replace("<!--INLINE-DATA-->", "\n".join(blocks))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--page-only", action="store_true", help="rebuild standalone.html only")
    if not parser.parse_args().page_only:
        write_data()
    page = standalone(SITE)
    (SITE / "standalone.html").write_text(page, encoding="utf-8")
    print(f"standalone.html: {len(page) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
