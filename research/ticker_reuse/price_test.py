"""Does the last price of the old company help? The last test, made after the final model.

A first test with prices (10 December, on the survival model) gave nothing. Here the prices are added to the final model, on
the same five periods as the other ideas. The AUC goes from 0.770 to 0.778, but it is a leak. The prices were downloaded
with the release dates of 10 December. Many dates were corrected after that, mostly for the tickers that were taken later,
so for them the price is not found any more and the model reads "no price" as "will be taken".

Two checks show it:
- with only one more column, "a price was found or not", the gain is the same;
- when the holes are filled with the prices of other tickers freed the same year, drawn at random, the AUC is 0.772. The
  same model trained with another seed moves by up to 0.003, so there is almost nothing left.
So there is no price in the final model.

The prices come from Alpaca and cannot be published (add_price_features.py makes the table), so this file does not run
without them. Its scores are in results_price.json.

    python price_test.py [folder with the full tables] [folder for the result]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
TABLES = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
OUT = (Path(sys.argv[2]) if len(sys.argv) > 2 else HERE) / "results_price.json"
sys.path.insert(0, str(TABLES))

import experiments as ex
import unicorn_fit as uf

PRICE = ["log_close", "penny", "ret_250", "ret_60", "vol_60", "log_dollar_vol_60", "drawdown_250", "log_mktcap"]
FIRST_PRICE = pd.Timestamp("2016-03-04")                # Alpaca starts in January 2016 and the variables need 60 days
NEAR = pd.Timedelta(days=10)                            # a price is accepted if its release date is at most this far
SEED = 20261224


def read(name: str, columns: list[str]) -> pd.DataFrame:
    """Only the columns that are needed, in float32: my computer has little memory."""
    there = pq.read_schema(TABLES / name).names
    t = pd.read_parquet(TABLES / name, columns=[c for c in dict.fromkeys(columns) if c in there])
    return t.astype({c: "float32" for c in t.select_dtypes("float64").columns})


def rows(columns: list[str]) -> pd.DataFrame:
    """The quarterly rows of the final model, before 2023, without the tickers reserved by a SPAC."""
    d = read("dynamic_rows.parquet", ["ticker", "release_day", "landmark_day", "y"] + columns)
    more = [read(f, [c for c in columns if c not in d.columns] + ["units_trade"])
            for f in ("private_fit_rows.parquet", "adoption_rows.parquet", "match_rows.parquet")]
    d = pd.concat([d, *more, uf.compute(d, "landmark_day").astype("float32")], axis=1)
    d = d.loc[:, ~d.columns.duplicated()]
    d = d[(d["landmark_day"] < ex.LAST_DAY) & ~d["units_trade"].astype(bool)].reset_index(drop=True)
    return d.assign(q=d["landmark_day"].dt.to_period("Q").astype(str), freed=pd.to_datetime(d["release_day"]))


def last_prices(d: pd.DataFrame) -> pd.DataFrame:
    """One line per ticker freed, with the last prices of the company that had it."""
    p = pd.read_parquet(TABLES / "price_features.parquet")
    p = p[p["has_price"].eq(1)].assign(freed=lambda t: pd.to_datetime(t["release_day"])).sort_values("freed")
    tickers = d[["ticker", "freed"]].drop_duplicates().sort_values("freed")
    return pd.merge_asof(tickers, p[["ticker", "freed"] + PRICE], on="freed", by="ticker", direction="nearest", tolerance=NEAR)


def fill_holes(tickers: pd.DataFrame) -> pd.DataFrame:
    """A missing price is replaced by the prices of another ticker freed the same year, drawn at random."""
    rng, year = np.random.default_rng(SEED), tickers["freed"].dt.year
    values, hole = tickers[PRICE].to_numpy(copy=True), tickers["log_close"].isna()
    for y in year.unique():
        empty, full = np.flatnonzero((year == y) & hole), np.flatnonzero((year == y) & ~hole)
        if len(empty) and len(full):
            values[empty] = values[rng.choice(full, len(empty))]
    return pd.DataFrame(values, columns=[f"{c}_filled" for c in PRICE], index=tickers.index)


def main() -> None:
    final = ex.chosen_columns(json.loads((TABLES / "results_experiments.json").read_text(encoding="utf-8")))
    d = rows(final)
    prices = last_prices(d)
    recent = prices[prices["freed"] >= FIRST_PRICE]
    prices = prices.join(fill_holes(recent))
    d = d.merge(prices, on=["ticker", "freed"], how="left")
    d[prices.columns[2:]] = d[prices.columns[2:]].astype("float32")
    new = d["freed"] >= FIRST_PRICE
    d["price_found"] = d["log_close"].notna().astype("float32").where(new)

    seen = d[new & (d["landmark_day"] >= "2017-01-01")]
    found = seen.groupby(seen["y"].eq(1))["price_found"].mean()
    print(f"price found: {found[True]:.0%} of the tickers taken in the quarter, {found[False]:.0%} of the others")
    sets = {"final model": final, "+ price": final + PRICE, "+ only 'a price was found'": final + ["price_found"],
            "+ price, holes filled at random": final + [f"{c}_filled" for c in PRICE]}
    lines = [ex.judge(d, name, ex.boosted(d, columns), {}) for name, columns in sets.items()]
    OUT.write_text(json.dumps({"price_found": {"taken": round(float(found[True]), 3), "still_free": round(float(found[False]), 3),
                                               "tickers_taken": int(seen["y"].sum())}, "sets": lines}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
