"""Test scores one quarter at a time, the way the ranking is used.

"Top 100 out of the whole test" pools ten years of quarters and picks the most extreme rows
of the decade. On the site the ranking is read one day at a time, so here each test quarter
is scored on its own: in that quarter's ranking, how many of the 100 best-scored free
tickers were really taken within three months, out of how many reuses in total.
Settings come from results_unicorn.json (chosen on validation); nothing is tuned here.
Ties in the plain rule are broken at random (mean over 20 draws).

    python research/ticker_reuse/eval_by_quarter.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

import models_dynamic as md
import models_private as mp
import models_unicorn as mu
import unicorn_fit as uf

HERE = Path(__file__).resolve().parent
K = 100


def per_quarter(q: np.ndarray, y: np.ndarray, p: np.ndarray, rng=None, draws=1) -> dict:
    hits, events = [], []
    for g in np.unique(q):
        m = q == g
        yy, pp = y[m], p[m]
        h = []
        for _ in range(draws):
            jitter = rng.random(len(pp)) * 1e-9 if rng is not None else 0
            h.append(yy[np.argsort(-(pp + jitter), kind="stable")[:K]].sum())
        hits.append(float(np.mean(h)))
        events.append(int(yy.sum()))
    hits, events = np.array(hits), np.array(events)
    return {"quarters": int(len(hits)), "top100_mean": round(float(hits.mean()), 1),
            "top100_median": float(np.median(hits)), "top100_min": float(hits.min()),
            "top100_max": float(hits.max()), "reuses_per_quarter": round(float(events.mean()), 1),
            "share_of_reuses_in_top100": round(float(hits.sum() / max(events.sum(), 1)), 3)}


def main() -> None:
    res = json.loads((HERE / "results_unicorn.json").read_text(encoding="utf-8"))
    d = mp.rows_with_private()
    d = pd.concat([d, uf.compute(d, "landmark_day")], axis=1)
    train = (d["window_end"] < mu.TEST_START).to_numpy()
    test = (d["landmark_day"] >= mu.TEST_START).to_numpy()
    y = d["y"].to_numpy()
    q = d.loc[test, "landmark_day"].dt.to_period("Q").astype(str).to_numpy()
    yt = y[test]
    out = {"k": K, "test_start": str(mu.TEST_START.date())}
    rng = np.random.default_rng(md.SEED)
    out["random"] = {"top100_mean": round(float(K * yt.mean()), 2),
                     "note": "expected hits = 100 x base rate"}
    rule = -d.loc[test, "log_days_since_claim"].to_numpy() + 100 * d.loc[test, "claim_recent"].to_numpy()
    out["rule: newest SEC filing naming the symbol"] = per_quarter(q, yt, rule, rng, draws=20)
    for name, cols in {**mu.SETS, **mu.REFERENCE}.items():
        hp = res["sets"][name]["valid"]["hp"]
        _, p = md.fit_predict("xgb", hp, d.loc[train, cols], y[train], d.loc[test, cols])
        out[name] = per_quarter(q, yt, p)
        print(name, out[name], flush=True)
    res["by_quarter"] = out
    (HERE / "results_unicorn.json").write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
