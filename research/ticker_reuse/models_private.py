"""Does knowing the big private companies that fit a symbol help, beyond the SEC filing?

Same quarterly rows, same purged splits and same grid as models_dynamic.py. Added group:
private_fit.FEATURES (Form D, missing before July 2009). Compared on validation only:
  +claims            (the model on the site at that time, replaced since)
  +claims+private
  static+private     (no filing at all: can the private list predict on its own?)
The test is reported for every set, and also on the rows with no filing naming the symbol,
which is where the old model was close to useless.

    python research/ticker_reuse/models_private.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

import models_dynamic as md
import private_fit as pf

HERE = Path(__file__).resolve().parent
CACHE = HERE / "private_fit_rows.parquet"


def rows_with_private() -> pd.DataFrame:
    d = pd.read_parquet(HERE / "dynamic_rows.parquet")
    fresh = CACHE.exists() and CACHE.stat().st_mtime >= (HERE / "dynamic_rows.parquet").stat().st_mtime
    if fresh:
        f = pd.read_parquet(CACHE)
    else:
        rel = pd.read_parquet(HERE / "releases_plus.parquet")[["ticker", "release_day", "holder_cik"]]
        rel = rel.drop_duplicates(["ticker", "release_day"])
        key = d[["ticker", "release_day", "landmark_day"]].merge(rel, on=["ticker", "release_day"], how="left")
        f = pf.compute(key, "landmark_day", "holder_cik")
        f.to_parquet(CACHE, index=False)
    return pd.concat([d, f.reset_index(drop=True)], axis=1)


def topk(y, p, k):
    return int(y[np.argsort(-p, kind="stable")[:k]].sum())


def main() -> None:
    d = rows_with_private()
    sets = {"+claims": md.SETS["+claims"],
            "+claims+private": md.SETS["+claims"] + pf.FEATURES,
            "static+private": md.SETS["static"] + pf.FEATURES}
    fit = (d["window_end"] < md.VALID_START).to_numpy()
    val = ((d["landmark_day"] >= md.VALID_START) & (d["window_end"] < md.TEST_START)).to_numpy()
    train = (d["window_end"] < md.TEST_START).to_numpy()
    test = (d["landmark_day"] >= md.TEST_START).to_numpy()
    y = d["y"].to_numpy()
    no_claim = (d["claim_recent"] == 0).to_numpy()
    has = d["pf_n"].fillna(0).gt(0)
    print(f"rows {len(d)}; with a fitting private company {int(has.sum())}; "
          f"reuse rate with {y[has].mean():.4f} vs without {y[~has & d['pf_n'].notna()].mean():.4f}", flush=True)
    rng = np.random.default_rng(md.SEED)
    grid = md.xgb_grid(rng)
    out = {"protocol": "as models_dynamic.py; Form D features NaN before 2009-07", "sets": {}}
    for name, cols in sets.items():
        best = None
        for hp in grid:
            hp2, p = md.fit_predict("xgb", hp, d.loc[fit, cols], y[fit], d.loc[val, cols], d.loc[val, cols], y[val])
            s = md.scores(y[val], p)
            if best is None or s["avg_precision"] > best["avg_precision"]:
                best = {"hp": hp2, **s}
        _, p = md.fit_predict("xgb", best["hp"], d.loc[train, cols], y[train], d.loc[test, cols])
        yt, nc = y[test], no_claim[test]
        res = {"valid": best, "test": {**md.scores(yt, p), "top100": topk(yt, p, 100), "top400": topk(yt, p, 400)},
               "test_no_filing": {**md.scores(yt[nc], p[nc]), "top100": topk(yt[nc], p[nc], 100)}}
        out["sets"][name] = res
        print(f"{name:16s} valid AP={best['avg_precision']:.4f} | TEST AUC={res['test']['auc']:.3f} "
              f"AP={res['test']['avg_precision']:.4f} top100={res['test']['top100']} | no filing: "
              f"AUC={res['test_no_filing']['auc']:.3f} AP={res['test_no_filing']['avg_precision']:.4f} "
              f"top100={res['test_no_filing']['top100']}", flush=True)
    chosen = max(out["sets"], key=lambda k: out["sets"][k]["valid"]["avg_precision"])
    out["chosen_on_validation"] = chosen
    print("chosen on validation:", chosen)
    (HERE / "results_private.json").write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
