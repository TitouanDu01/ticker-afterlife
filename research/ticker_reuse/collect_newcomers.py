"""Companies that just filed their first public report with the SEC: name and day.

The history comes from the bulk file of the SEC (add_demand_features.py, 1.5 GB). This script only adds the last months, from
the quarterly index of EDGAR, a small file that is refreshed every night. A company is new when its number was in
no public report before. The index gives the name, the form and the day, never the ticker.

    python research/ticker_reuse/collect_newcomers.py       -> watch/newcomers.parquet
"""
from __future__ import annotations

import gzip
import re
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
from add_demand_features import PUBLIC_FORMS  # noqa: E402
from ticker_afterlife import config, http  # noqa: E402

BULK = ROOT / "data" / "raw" / "sec_registrants.parquet"
KNOWN, OUT = HERE / "watch" / "registrants.parquet", HERE / "watch" / "newcomers.parquet"
INDEX = "https://www.sec.gov/Archives/edgar/full-index/{year}/QTR{quarter}/form.gz"
KEEP_DAYS = 500                                          # one year of waiting, and some margin
FIRST_DAYS = 7                                           # a new quarter has no index before its first working day


def read_index(text: str) -> pd.DataFrame:
    """cik, first_day, name of each company with a public report in one quarterly index."""
    rows = []
    for line in text.splitlines():
        form = line.split("  ", 1)[0].strip()
        if form in PUBLIC_FORMS:
            m = re.match(r"^\S+(?: \S+)*\s{2,}(.+?)\s{2,}(\d+)\s+(\d{4}-\d\d-\d\d)\s", line)
            if m:
                rows.append((m[2].lstrip("0"), m[3], m[1].strip()))
    d = pd.DataFrame(rows, columns=["cik", "first_day", "name"])
    return d.sort_values("first_day").drop_duplicates("cik", ignore_index=True)


def add(old: pd.DataFrame, known: set[str], fresh: pd.DataFrame, today: pd.Timestamp) -> pd.DataFrame:
    fresh = fresh[~fresh["cik"].isin(known | set(old["cik"]))]
    d = pd.concat([old, fresh], ignore_index=True)
    return d[pd.to_datetime(d["first_day"]) >= today - pd.Timedelta(days=KEEP_DAYS)].sort_values(["first_day", "cik"], ignore_index=True)


def main() -> None:
    today = pd.Timestamp.today().normalize()
    known = set(pd.read_parquet(KNOWN, columns=["cik"])["cik"].astype(str).str.lstrip("0"))
    if OUT.exists():
        old = pd.read_parquet(OUT)
    else:
        old = pd.read_parquet(BULK, columns=["cik", "first_day", "name"]).astype(str)
        old["cik"] = old["cik"].str.lstrip("0")
    quarters = {(d.year, d.quarter) for d in (today, today - pd.Timedelta(days=60))}
    for year, quarter in sorted(quarters):
        try:
            r = http.get(INDEX.format(year=year, quarter=quarter), headers={"User-Agent": config.sec_user_agent()})
        except http.FetchError:
            started = pd.Timestamp(year=year, month=3 * quarter - 2, day=1)
            if (today - started).days >= FIRST_DAYS:
                raise
            print(f"{year} QTR{quarter}: no index yet")
            continue
        old = add(old, known, read_index(gzip.decompress(r.content).decode("latin-1")), today)
    old.to_parquet(OUT, index=False)
    print(f"{len(old)} companies since {old['first_day'].min()}, last on {old['first_day'].max()}")


if __name__ == "__main__":
    main()
