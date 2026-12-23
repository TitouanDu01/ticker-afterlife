"""Freeze the final model for the daily list on the site.

The variables and the settings come from choice.json (checks.py, years before 2023). They are fitted again here on every quarterly
row whose three months are over at the data cut-off, and saved with what the daily job needs:

  watch/model_1.json to model_3.json     the boosters
  watch/prep.json                        its variables, settings and dates
  watch/free.parquet                     every ticker still free at the cut-off: release day, last holder, fixed variables
  watch/name_model.json, name_clock.json the model that reads names (matchmaker.py), and how long companies wait before listing
  watch/spells.parquet                   every time a ticker was free, for the choice each company had

The daily part (scripts/build_watchlist.py, live.py) computes the variables that move with time and drops the tickers
taken since. No test score comes from here: those on the site are the ones of eval_by_quarter.py.

    python research/ticker_reuse/predict_now.py
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd

import experiments as ex
import live
import matchmaker as mm
import models_dynamic as md
import models_v3 as v3

HERE = Path(__file__).resolve().parent
OUT = HERE / "watch"
LAST_TRADES = pd.Timedelta(days=5)          # the FINRA files stop a few days before the cut-off


def save_name_model() -> None:
    """The model that reads names, on every company whose year of waiting is over at the cut-off."""
    new, spells = mm.newcomers(), mm.free_spells()
    spells.to_parquet(live.SPELLS, index=False)
    x = mm.add_outcome(mm.pairs(new, spells, mm.LAST_WORD["company"]), mm.listings(new))
    past = x[x["day"] < v3.CUTOFF - pd.Timedelta(days=mm.WAIT)]
    mm.fit(past).save_model(live.NAME_MODEL)
    live.CLOCK.write_text(json.dumps(mm.share_listed(past.loc[past["taken"], "waited"]).round(5).tolist()), encoding="utf-8")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    choice = json.loads((HERE / "choice.json").read_text(encoding="utf-8"))
    features, hp = choice["features"], choice["hp"]
    d = ex.rows()
    for i, booster in enumerate(live.fit(d[features], d["y"], hp)):
        booster.save_model(OUT / live.MODEL.format(i + 1))
    save_name_model()
    (OUT / "prep.json").write_text(json.dumps({
        "features": features, "hp": hp, "fitted_rows": int(len(d)), "fitted_reuses": int(d["y"].sum()),
        "data_cutoff": str(v3.CUTOFF.date()), "fixed_on": date.today().isoformat()}, indent=1), encoding="utf-8")

    raw = pd.read_parquet(HERE / "releases_plus.parquet").reset_index(drop=True)
    static = v3.design(raw)
    used = md.trading_on(raw["ticker"], pd.Series(v3.CUTOFF - LAST_TRADES, index=raw.index))
    free = raw["reused"].eq(False) & raw["traded_through"].fillna(0).eq(0) & ~used
    keep = ["ticker", "release_day", "holder_name", "holder_cik", "holder_exchange", "holder_kind", "end_reason", "length"]
    f = pd.concat([raw.loc[free, keep], static.loc[free, md.STATIC]], axis=1).reset_index(drop=True)
    f.to_parquet(OUT / "free.parquet", index=False)

    print(f"model refitted on {len(d)} rows ({int(d['y'].sum())} reuses); {len(f)} free symbols saved")


if __name__ == "__main__":
    main()
