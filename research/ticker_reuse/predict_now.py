"""Freeze the reuse model for the live watchlist on the site.

models_unicorn.py chose, on validation only, one feature set among the versions that do NOT
read SEC filings naming the symbol (the site's first model did, see models_dynamic.py). Here
that set and setting are refitted on every labelled quarterly row (all windows that ended
before the data cutoff), and saved with what the daily job needs to score again each day:

  watch/model.json        the booster
  watch/prep.json         clip limits of the fitting sample (models_v3.Prep, no scaling for trees)
  watch/free.parquet      every symbol still free at the cutoff: release day, last holder, static features
  watch/km.json           Kaplan-Meier "still free" curves by symbol length, for the 1 / 5 / 10 year odds

The daily part (scripts/build_watchlist.py) only recomputes the variables that move with time
(years free, the unicorns and Form D companies whose name fits the symbol on that day) and
drops symbols that a new company has taken since. No test number comes from this file: the
scores on the site are those of models_unicorn.py.

    python research/ticker_reuse/predict_now.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb

import models_dynamic as md
import models_private as mp
import models_unicorn as mu
import unicorn_fit as uf
import models_v3 as v3

HERE = Path(__file__).resolve().parent
OUT = HERE / "watch"
LENGTH_GROUPS = {"1-2": (1, 2), "3": (3, 3), "4": (4, 4), "5+": (5, 9)}
KM_STEP, KM_MAX = 30, 25 * 365


def fit_model(d: pd.DataFrame, hp: dict, features: list[str]) -> tuple[xgb.Booster, v3.Prep]:
    x, y = d[features], d["y"].to_numpy()
    prep = v3.Prep(scale=False).fit(x)
    params = {"objective": "binary:logistic", "eval_metric": "logloss", "seed": md.SEED, "nthread": 12,
              **{k: v for k, v in hp.items() if k != "rounds"}}
    booster = xgb.train(params, xgb.DMatrix(prep.transform(x), label=y), hp["rounds"])
    return booster, prep


def km_curve(days: np.ndarray, event: np.ndarray) -> list[float]:
    """Share still free at 0, 30, 60, ... days (product-limit estimate)."""
    grid = np.arange(0, KM_MAX + 1, KM_STEP)
    s, out, i = 1.0, [], 0
    order = np.argsort(days)
    days, event = days[order], event[order]
    at_risk = len(days)
    for t in grid:
        while i < len(days) and days[i] <= t:
            j = i
            while j < len(days) and days[j] == days[i]:
                j += 1
            d = event[i:j].sum()
            if at_risk > 0 and d:
                s *= 1 - d / at_risk
            at_risk -= j - i
            i = j
        out.append(round(float(s), 5))
    return out


def main() -> None:
    OUT.mkdir(exist_ok=True)
    res = json.loads((HERE / "results_unicorn.json").read_text(encoding="utf-8"))
    chosen, hp = res["chosen_on_validation"], res["chosen_hp"]
    features = mu.SETS[chosen]
    d = mp.rows_with_private()
    d = pd.concat([d, uf.compute(d, "landmark_day")], axis=1)
    booster, prep = fit_model(d, hp, features)
    booster.save_model(OUT / "model.json")
    (OUT / "prep.json").write_text(json.dumps({
        "set": chosen, "features": features, "cont": prep.cont,
        "lo": prep.lo.to_dict(), "hi": prep.hi.to_dict(),
        "hp": hp, "fitted_rows": int(len(d)), "fitted_reuses": int(d["y"].sum()),
        "data_cutoff": str(v3.CUTOFF.date())}, indent=1), encoding="utf-8")

    raw = pd.read_parquet(HERE / "releases_plus.parquet").reset_index(drop=True)
    static = v3.design(raw)
    free = raw["reused"].eq(False) & raw["traded_through"].fillna(0).eq(0)
    keep = ["ticker", "release_day", "holder_name", "holder_cik", "holder_exchange", "end_reason", "length"]
    f = pd.concat([raw.loc[free, keep], static.loc[free, md.STATIC]], axis=1).reset_index(drop=True)
    f.to_parquet(OUT / "free.parquet", index=False)

    km = {}
    for name, (lo, hi) in LENGTH_GROUPS.items():
        g = raw[raw["length"].between(lo, hi)]
        km[name] = km_curve(g["days"].to_numpy(float), g["reused"].astype(bool).to_numpy())
    (OUT / "km.json").write_text(json.dumps({"step_days": KM_STEP, "groups": LENGTH_GROUPS, "still_free": km}),
                                 encoding="utf-8")
    print(f"model refitted on {len(d)} rows ({int(d['y'].sum())} reuses); {len(f)} free symbols saved")


if __name__ == "__main__":
    main()
