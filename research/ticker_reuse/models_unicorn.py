"""Ticker reuse without the SEC filings that name the symbol.

This is the version before the final one. The final model is chosen in experiments.py and checks.py, and tested in
eval_by_quarter.py.

The first version leaned on one strong clue: an S-1 or 424B saying "we applied for the
symbol XXXX", filed a median 16 days before the reuse. That is reading the answer, not
predicting it. This version drops those filings and only uses what one can work out alone:
- the past of the symbol and of its last holder (static features, years free),
- big private companies not yet listed whose name fits the symbol:
    unicorns (Wikipedia list as it stood each quarter, unicorn_fit.py), from end 2016,
    companies raising money privately (SEC Form D, private_fit.py), from mid 2009.

Because the unicorn list starts at the end of 2016, the split is later than in
models_dynamic.py: fit on 3-month windows ending before 2021 (unicorn features missing
before 2017), validate on landmarks 2021-2022, refit before 2023 and test from 2023.
Labels are purged the same way. Sets and settings are chosen on validation average
precision only; the filing model is scored on the same test for reference, not chosen.

    python research/ticker_reuse/models_unicorn.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

import models_dynamic as md
import models_private as mp
import private_fit as pf
import unicorn_fit as uf

HERE = Path(__file__).resolve().parent
VALID_START, TEST_START = pd.Timestamp("2021-01-01"), pd.Timestamp("2023-01-01")
TEST_END = pd.Timestamp("2026-07-01")                      # last full quarter whose three months are observed
BASE = md.SETS["static"]                                   # years_free + static, no filing
SETS = {"static": BASE,
        "+Form D": BASE + pf.FEATURES,
        "+unicorns": BASE + uf.FEATURES,
        "+unicorns+Form D": BASE + uf.FEATURES + pf.FEATURES}
REFERENCE = {"With SEC filings that name the ticker": md.SETS["+claims"]}


def samples(d: pd.DataFrame) -> tuple[np.ndarray, ...]:
    """fit, validation, refit and test rows. The three months of a row end before the next sample starts."""
    fit = (d["window_end"] < VALID_START).to_numpy()
    val = ((d["landmark_day"] >= VALID_START) & (d["window_end"] < TEST_START)).to_numpy()
    train = (d["window_end"] < TEST_START).to_numpy()
    test = ((d["landmark_day"] >= TEST_START) & (d["landmark_day"] < TEST_END)).to_numpy()
    return fit, val, train, test


def main() -> None:
    d = mp.rows_with_private()
    d = pd.concat([d, uf.compute(d, "landmark_day")], axis=1)
    fit, val, train, test = samples(d)
    y = d["y"].to_numpy()
    has_u = d["u_any"].fillna(0).gt(0).to_numpy()
    era = d["u_any"].notna().to_numpy()
    print(f"rows {len(d)} | fit {fit.sum()} ({y[fit].sum()}) | valid {val.sum()} ({y[val].sum()}) | "
          f"test {test.sum()} ({y[test].sum()})")
    print(f"unicorn era rows {era.sum()}: a fitting unicorn on {has_u.sum()}; reuse rate "
          f"{y[has_u].mean():.4f} with vs {y[era & ~has_u].mean():.4f} without")
    grid = md.xgb_grid(np.random.default_rng(md.SEED))
    out = {"protocol": "quarterly landmarks, purged 3-month labels; fit windows ending <2021, "
                       "valid 2021-22, refit <2023, test 2023+", "sets": {}}
    for name, cols in {**SETS, **REFERENCE}.items():
        best = None
        for hp in grid:
            hp2, p = md.fit_predict("xgb", hp, d.loc[fit, cols], y[fit], d.loc[val, cols], d.loc[val, cols], y[val])
            s = md.scores(y[val], p)
            if best is None or s["avg_precision"] > best["avg_precision"]:
                best = {"hp": hp2, **s}
        _, p = md.fit_predict("xgb", best["hp"], d.loc[train, cols], y[train], d.loc[test, cols])
        yt = y[test]
        res = {"valid": best, "test": {**md.scores(yt, p), "top100": mp.topk(yt, p, 100),
                                       "top400": mp.topk(yt, p, 400)}}
        out["sets"][name] = res
        print(f"{name:42s} valid AP={best['avg_precision']:.4f} AUC={best['auc']:.3f} | TEST AUC={res['test']['auc']:.3f} "
              f"AP={res['test']['avg_precision']:.4f} top100={res['test']['top100']} top400={res['test']['top400']}",
              flush=True)
    chosen = max(SETS, key=lambda k: out["sets"][k]["valid"]["avg_precision"])
    out["chosen_on_validation"] = chosen
    out["chosen_hp"] = out["sets"][chosen]["valid"]["hp"]
    print("chosen on validation:", chosen)
    (HERE / "results_unicorn.json").write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
