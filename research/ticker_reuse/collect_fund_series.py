"""Funds in preparation, dated without their ticker.

The SEC gives each new fund a number (S000094926) when it files its first prospectus, and publishes the list of
numbers and names once a year. The list has no date. But the numbers are given in order: when a fund was already
trading on some day, every fund with a smaller number had been filed by then. So each fund gets the first
day on which a fund with the same or a larger number was trading: never too early, sometimes a few weeks late.

Funds that were renumbered when they moved to another house carry a new number and an old first trade. They would break
the order, and are left out: they were trading before a yearly list in which their number does not appear.

    python research/ticker_reuse/collect_fund_series.py       -> data/raw/fund_series.parquet
"""
from __future__ import annotations

import csv
import io
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from rapidfuzz import fuzz

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife import config, http  # noqa: E402

PAGE = "https://www.sec.gov/data-research/sec-markets-data/investment-company-series-class-information"
RAW, OUT = ROOT / "data" / "raw" / "fund_series", ROOT / "data" / "raw" / "fund_series.parquet"
SAME_NAME = 70


def download() -> None:
    head = {"User-Agent": config.sec_user_agent()}
    RAW.mkdir(parents=True, exist_ok=True)
    for link in sorted(set(re.findall(r'href="(/files/[^"]+20\d\d\.csv)"', http.get(PAGE, headers=head).text))):
        path = RAW / link.split("/")[-1]
        if not path.exists():
            path.write_bytes(http.get("https://www.sec.gov" + link, headers=head).content)


def read_lists() -> pd.DataFrame:
    """year, series number, house (cik), name, ticker: one line per share class. The columns move from year to year."""
    rows = []
    for path in sorted(RAW.glob("*20??.csv")):
        year = int(re.search(r"20\d\d", path.name)[0])
        for r in csv.reader(io.StringIO(path.read_bytes().decode("utf-8-sig", "replace"))):
            i = next((k for k, c in enumerate(r) if re.fullmatch(r"S\d{9}", c.strip())), None)
            if i is not None and len(r) > i + 4:
                rows.append((year, int(r[i].strip()[1:]), r[1].strip().lstrip("0"), r[i + 1].strip(), r[i + 4].strip().upper()))
    return pd.DataFrame(rows, columns=["year", "series", "house", "name", "ticker"])


def first_trades(lists: pd.DataFrame, listed: pd.DataFrame) -> pd.DataFrame:
    """series, ticker, start: the listing of the archive with the same ticker and nearly the same name."""
    t = lists[lists["ticker"].str.fullmatch(r"[A-Z]{1,5}")].drop_duplicates(["series", "ticker"])
    m = t.merge(listed, on="ticker", suffixes=("", "_listed"))
    m = m[m["start"].dt.year <= m["year"]]
    m = m[[fuzz.token_set_ratio(a.upper(), b.upper()) >= SAME_NAME for a, b in zip(m["name"], m["name_listed"])]]
    return m.sort_values("start").drop_duplicates("series")[["series", "ticker", "start"]]


def date_series(lists: pd.DataFrame, trades: pd.DataFrame) -> pd.DataFrame:
    """One line per fund: name in its first list, house, day by which it was filed, ticker and first trade if it listed."""
    years = sorted(lists["year"].unique())
    before = dict(zip(years[1:], years))
    s = lists.sort_values("year").drop_duplicates("series")[["series", "year", "house", "name"]].sort_values("series")
    s = s.merge(trades, on="series", how="left")
    s = s[s["year"] > years[0]]                                    # in the first list: filed at any time before
    s = s[~(s["start"].dt.year < s["year"].map(before))]           # renumbered
    s["day"] = s["start"][::-1].cummin()[::-1].bfill()
    return s.dropna(subset=["day"]).reset_index(drop=True)


def main() -> None:
    import adoption_features as af
    download()
    listed = af.newcomers().rename(columns={"day": "start"})
    lists = read_lists()
    s = date_series(lists, first_trades(lists, listed[listed["kind"].eq("fund")]))
    s.to_parquet(OUT, index=False)
    wait = (s["start"] - s["day"]).dt.days.dropna()
    print(f"{len(s)} funds, {len(wait)} listed on an exchange, {np.median(wait):.0f} days later (median)")


if __name__ == "__main__":
    main()
