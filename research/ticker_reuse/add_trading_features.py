"""Trading activity around a release, from FINRA daily short-volume files (Aug 2009 onwards).

Point in time: the model predicts at the LANDMARK = release day + 30 days (no ticker is taken
again within 34 days in the data, so nothing is lost). Every variable below uses FINRA runs
up to the landmark only:

- listed_days_365      trading days on a listed venue in the year before the release
- days_since_listed    days between the last listed trading day (<= release) and the release
- otc_after_release    the same symbol trades OTC between the release and the landmark
                       (the old company kept its symbol on the OTC market)
- otc_days_30          number of such OTC trading days
- finra_missing        1 when the release is before FINRA coverage (2009-08-10)
- traded_through       LABEL CLEANING, not a variable: listed trading of the symbol never stopped
                       between the "release" and the next holder (same security relabelled:
                       merger name change, fund sponsor rename). Such rows are not releases.

Runs are contiguous trading spells (first day, last day, number of days); a partial overlap
with a window is counted pro rata.

    python research/ticker_reuse/add_trading_features.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RUNS = HERE.parents[1] / "data" / "release" / "finra_traded_runs.parquet"
FINRA_START = pd.Timestamp("2009-08-10")
LANDMARK_DAYS = 30


def overlap_days(first, last, n, lo, hi) -> float:
    """Trading days of one run that fall inside [lo, hi], pro rata to calendar overlap."""
    a, b = max(first, lo), min(last, hi)
    if b < a:
        return 0.0
    span = max((last - first).days, 0) + 1
    return n * ((b - a).days + 1) / span


def features_for(day: pd.Timestamp, runs: pd.DataFrame | None, days: float = 0, reused: bool = False) -> dict:
    if day < FINRA_START:
        return {"finra_missing": 1.0}
    out = {"finra_missing": 0.0, "listed_days_365": 0.0, "days_since_listed": np.nan,
           "otc_after_release": 0.0, "otc_days_30": 0.0, "traded_through": 0.0}
    if runs is None:
        return out
    landmark = day + pd.Timedelta(days=LANDMARK_DAYS)
    listed = runs[(runs["venue"] == "listed") & (runs["first_date"] <= day)]
    if len(listed):
        out["listed_days_365"] = sum(overlap_days(f, l, n, day - pd.Timedelta(days=365), day)
                                     for f, l, n in listed[["first_date", "last_date", "n_days"]].itertuples(index=False))
        out["days_since_listed"] = float((day - listed["last_date"].clip(upper=day).max()).days)
    otc = runs[(runs["venue"] == "otc") & (runs["first_date"] <= landmark) & (runs["last_date"] >= day)]
    nxt = day + pd.Timedelta(days=int(days))
    out["traded_through"] = float(bool(((listed["first_date"] <= day) & (listed["last_date"] >= nxt)).any())) if reused else 0.0
    if len(otc):
        out["otc_after_release"] = 1.0
        out["otc_days_30"] = sum(overlap_days(f, l, n, day, landmark)
                                 for f, l, n in otc[["first_date", "last_date", "n_days"]].itertuples(index=False))
    return out


def trading_features(r: pd.DataFrame, runs: pd.DataFrame) -> pd.DataFrame:
    runs = runs.assign(first_date=pd.to_datetime(runs["first_date"]), last_date=pd.to_datetime(runs["last_date"]))
    by_ticker = {t: g for t, g in runs[runs["ticker"].isin(set(r["ticker"]))].groupby("ticker")}
    rows = [features_for(pd.Timestamp(d), by_ticker.get(t), n, u)
            for t, d, n, u in zip(r["ticker"], r["release_day"], r["days"], r["reused"])]
    return pd.DataFrame(rows, index=r.index)


def main() -> None:
    r = pd.read_parquet(HERE / "releases_plus.parquet")
    r = r.drop(columns=[c for c in ("finra_missing", "listed_days_365", "days_since_listed",
                                    "otc_after_release", "otc_days_30", "traded_through") if c in r])
    out = pd.concat([r, trading_features(r, pd.read_parquet(RUNS))], axis=1)
    out.to_parquet(HERE / "releases_plus.parquet", index=False)
    out.to_csv(HERE / "releases_plus.csv", index=False)
    covered = out[out["finra_missing"] == 0]
    print(f"{len(out)} releases; FINRA-covered {len(covered)}; OTC after release {covered['otc_after_release'].mean():.1%};"
          f" reuse rate OTC kept {covered.loc[covered.otc_after_release == 1, 'reused'].mean():.1%}"
          f" vs not {covered.loc[covered.otc_after_release == 0, 'reused'].mean():.1%}")


if __name__ == "__main__":
    main()
