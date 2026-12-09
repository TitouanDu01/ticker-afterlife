"""Curated primary-source claims -> runs/curated_primary.parquet (source 'curated_primary').

data/reference/curated_primary_claims.csv holds a few periods read by hand from primary
documents (exchange notices, SEC filings) where the vendor files are wrong or missing, such
as Google's 2014 share-class split (GOOG became Class C, Class A moved to GOOGL). Each row
gives the ticker, CIK, legal name, exchange, type, first and last day, and its source URL.

    python scripts/build_curated_primary.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from ticker_afterlife import config, runs  # noqa: E402

REFERENCE = config.ROOT / "data" / "reference" / "curated_primary_claims.csv"
SOURCE = "curated_primary"


def claims_to_runs(frame: pd.DataFrame) -> pd.DataFrame:
    for column in ("first_seen", "last_seen"):
        bad = pd.to_datetime(frame[column], format="%Y-%m-%d", errors="coerce").isna()
        if bad.any():
            raise ValueError(f"{column} is not an ISO date in rows {list(frame.index[bad])}")
    if (frame["first_seen"] > frame["last_seen"]).any():
        raise ValueError("a curated claim ends before it starts")
    out = pd.DataFrame({
        "source": SOURCE, "ticker": frame["ticker"].str.upper(), "cik": frame["cik"].astype(str),
        "figi": "", "key_name": "", "name": frame["name"], "exchange": frame["exchange"],
        "sec_type": frame["sec_type"], "first_seen": frame["first_seen"], "last_seen": frame["last_seen"],
        "n_obs": [int(np.busday_count(a, b)) + 1 for a, b in zip(frame["first_seen"], frame["last_seen"])]})
    return out[runs.RUN_COLS]


def main() -> None:
    frame = pd.read_csv(REFERENCE, dtype=str, keep_default_na=False)
    out = claims_to_runs(frame)
    runs.save_runs(SOURCE, out)
    print(f"curated primary claims: {len(out)} periods, {out['ticker'].nunique()} tickers")


if __name__ == "__main__":
    main()
