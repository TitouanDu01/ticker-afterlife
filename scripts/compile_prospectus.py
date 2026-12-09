"""IPO / offering prospectuses (EDGAR 424B1, 424B4, 1996-2004) -> issuer claims (runs source "prospectus_424b").

The filer names its own symbol ("quoted on the Nasdaq National Market under the symbol
TWTR"), and EDGAR gives the filer's CIK and the filing day, so the claim is exact in issuer and
dated to one day. Dropped, as for 10-K mentions: CIKs unknown to the SEC issuer table, and a
symbol stated by two CIKs within a year (a subsidiary or a selling holder quoting the parent).
Input: the per-quarter caches written by backfill_prospectus_symbols.py (data/raw/prospectus/).

    python scripts/compile_prospectus.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife import build, config, runs, symbols  # noqa: E402

SOURCE = "prospectus_424b"
FOLDER = config.RAW / "prospectus"
TICKER = r"^[A-Z]{1,5}(?:\.[A-Z])?$"
CLASH_DAYS = 365


def read_quarters(folder: Path = FOLDER) -> pd.DataFrame:
    parts = [pd.read_csv(p, dtype=str, keep_default_na=False) for p in sorted(folder.glob("*Q*.csv"))]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(
        columns=["item", "company", "date", "date_basis", "ticker", "exchange", "cik"])


def claims(rows: pd.DataFrame, lifetimes: dict, names: dict) -> pd.DataFrame:
    d = rows.assign(cik=rows["cik"].str.lstrip("0"), ticker=rows["ticker"].map(symbols.canonical))
    d = d[d["ticker"].str.match(TICKER) & d["cik"].isin(lifetimes) & d["date"].ne("")]
    d = d.drop_duplicates(["cik", "ticker", "date"]).sort_values(["ticker", "date"])
    day = pd.to_datetime(d["date"])
    keep = []
    for _, g in d.assign(day=day).groupby("ticker"):
        for r in g.itertuples(index=False):
            near = g[(g["day"] - r.day).abs().dt.days <= CLASH_DAYS]
            keep.append(near["cik"].nunique() == 1)
    d = d[keep] if len(keep) == len(d) else d.iloc[0:0]
    out = [{"source": SOURCE, "ticker": t, "cik": c, "figi": "", "key_name": "",
            "name": (names.get(c) or [n])[0], "exchange": x, "sec_type": "",
            "first_seen": day_, "last_seen": day_, "n_obs": 1}
           for t, c, n, x, day_ in d[["ticker", "cik", "company", "exchange", "date"]].itertuples(index=False, name=None)]
    return pd.DataFrame(out, columns=runs.RUN_COLS)


def main() -> None:
    rows = read_quarters()
    out = claims(rows, build.sec_lifetimes(), build.sec_names_by_cik())
    runs.save_runs(SOURCE, out)
    print(f"{SOURCE}: {len(rows)} prospectus rows -> {len(out)} claims, {out['ticker'].nunique()} tickers, "
          f"{out['cik'].nunique()} CIKs", flush=True)


if __name__ == "__main__":
    main()
