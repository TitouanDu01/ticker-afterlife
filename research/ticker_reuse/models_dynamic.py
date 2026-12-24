"""Quarterly re-prediction: is a still-free symbol reused within the next 3 months?

This is an earlier model. The final one starts from the rows and the answers made here, but it does not read the
SEC filings described below, and it is trained and tested on other years (experiments.py, eval_by_quarter.py).

The static models (models_v3.py) predict once, 30 days after the release. Here a released
symbol gets a new row every 91 days from 30 days after its release (s = 30, 121, 212, ...),
as long as it is still free at s. A first yearly version (landmarks 30 d, 1-8 y, 12-month target)
gained little: the filing that names a symbol comes a median 16 days before the reuse, so
it nearly always fell between two yearly landmarks. Each row uses only what is known on the landmark date:
- everything the static model uses (known at the release),
- years since the release (how long the symbol has stayed free),
- SEC filings (S-1, F-1, 424B, S-4) by another company that named the symbol before s, all
  of them and those of the last 180 days, plus days since the latest one.
Target: reused in (s, s + 91]. A row counts only if those 91 days were observed.

Course protocol: rows are ordered by landmark date. Fit on dates < 2013, validate on
2013-2015; refit on dates < 2016 and test on 2016 to cutoff - 91 days. Training labels are
purged: a training row's 3-month window must end before the next sample starts. Groups
(static, + claims, + 8-K and fund filings) and settings are chosen on validation only.

    python research/ticker_reuse/models_dynamic.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score

import models_v3 as v3
from make_dataset import FINRA_FROM, exchange_lists, traded_runs

HERE = Path(__file__).resolve().parent
SEED = 7
FIRST, STEP = 30, 91
HORIZON = 91
REPORT_YEARS = (0, 1, 2, 3, 5, 10)        # test scores also shown by years since release
RECENT = 180
VALID_START, TEST_START = pd.Timestamp("2013-01-01"), pd.Timestamp("2016-01-01")
LAST_TEST = v3.CUTOFF - pd.Timedelta(days=HORIZON)
STATIC = [c for g in ("base", "history", "symbol", "fame", "profile", "size", "trading")
          for c in v3.GROUPS[g]]
CLAIMS = ["years_free", "log_claims_all", "log_claims_recent", "claim_recent", "log_days_since_claim",
          "no_claim_yet"]
CLAIM_BASE = ["log_claims_all", "log_claims_recent", "claim_recent", "log_days_since_claim", "no_claim_yet"]
EXTRA_KINDS = {"8k": "symbol_claims_8k.parquet", "fund": "symbol_claims_fund.parquet"}   # second pass
EXTRA = [f"{k}_{c}" for k in EXTRA_KINDS for c in CLAIM_BASE]
SETS = {"static": ["years_free"] + STATIC, "+claims": STATIC + CLAIMS, "+claims+8k+fund": STATIC + CLAIMS + EXTRA}


def trading_on(tickers: pd.Series, days: pd.Series) -> np.ndarray:
    """True where the ticker trades on an exchange on that day (FINRA files), or before August 2009 where an exchange list shows it."""
    spells = traded_runs(str(v3.CUTOFF.date()))
    lists = exchange_lists()
    old = lists[pd.to_datetime(lists["first_seen"]) < FINRA_FROM]
    for t, a, b in zip(old["ticker"], pd.to_datetime(old["first_seen"]), pd.to_datetime(old["last_seen"]).clip(upper=FINRA_FROM)):
        spells.setdefault(t, []).append((a, b))
    return np.array([any(a <= day <= b for a, b in spells.get(t, ())) for t, day in zip(tickers, days)])


def unknown_answer(out: pd.DataFrame) -> np.ndarray:
    """No new holder in the table, but the ticker starts to trade on an exchange within the three months (old rights, mostly)."""
    spells = traded_runs(str(v3.CUTOFF.date()))
    return np.array([not y and any(day < a <= end for a, _ in spells.get(t, ()))
                     for t, day, end, y in zip(out["ticker"], out["landmark_day"], out["window_end"], out["y"])], dtype=bool)


def landmark_rows(r: pd.DataFrame) -> pd.DataFrame:
    """One row per (release, quarterly landmark) with the symbol still free at the landmark."""
    r = r[r["traded_through"].fillna(0).eq(0)].copy()
    r["src"] = r.index
    release = pd.to_datetime(r["release_day"])
    last_s = np.minimum(r["days"] - 1, (LAST_TEST - release).dt.days)      # free at s and window observable
    n = np.maximum(((last_s - FIRST) // STEP + 1).astype(int), 0)
    out = r.loc[r.index.repeat(n)].copy()
    out["s"] = FIRST + STEP * out.groupby(level=0).cumcount().to_numpy()
    out["landmark_day"] = pd.to_datetime(out["release_day"]) + pd.to_timedelta(out["s"], unit="D")
    out["window_end"] = out["landmark_day"] + pd.Timedelta(days=HORIZON)
    out = out[~trading_on(out["ticker"], out["landmark_day"])]             # already in use again: not a free ticker
    out["y"] = (out["reused"].astype(bool) & (out["days"] <= out["s"] + HORIZON)).astype(int)
    return out[~unknown_answer(out)].reset_index(drop=True)


def claim_features(rows: pd.DataFrame, claims: pd.DataFrame) -> pd.DataFrame:
    """Filings by another company naming the symbol, dated on or before the landmark."""
    c = claims[["ticker", "cik", "file_date"]].drop_duplicates().copy()
    c["fd"] = pd.to_datetime(c["file_date"])
    k = rows[["ticker", "holder_cik", "landmark_day"]].copy()
    k["row"] = np.arange(len(k))
    k["holder"] = k["holder_cik"].fillna("").astype(str).str.lstrip("0")
    m = k.merge(c, on="ticker")
    m = m[(m["fd"] <= m["landmark_day"]) & (m["cik"] != m["holder"])]
    recent = m[m["fd"] > m["landmark_day"] - pd.Timedelta(days=RECENT)]
    n_all = m.groupby("row")["cik"].nunique().reindex(k["row"], fill_value=0).to_numpy()
    n_rec = recent.groupby("row")["cik"].nunique().reindex(k["row"], fill_value=0).to_numpy()
    last = m.groupby("row")["fd"].max().reindex(k["row"])
    since = (k["landmark_day"].to_numpy() - last.to_numpy()) / np.timedelta64(1, "D")
    return pd.DataFrame({
        "log_claims_all": np.log1p(n_all), "log_claims_recent": np.log1p(n_rec),
        "claim_recent": (n_rec > 0).astype(float),
        "log_days_since_claim": np.log1p(np.nan_to_num(since, nan=0.0)),
        "no_claim_yet": np.isnan(since).astype(float)}, index=rows.index)


def build() -> pd.DataFrame:
    raw = pd.read_parquet(HERE / "releases_plus.parquet").reset_index(drop=True)
    static = v3.design(raw)
    rows = landmark_rows(raw)
    x = static.loc[rows["src"]].reset_index(drop=True)[STATIC]
    x["years_free"] = rows["s"] / 365.25
    x = pd.concat([x, claim_features(rows, pd.read_parquet(HERE / "symbol_claims.parquet"))], axis=1)
    for kind, fname in EXTRA_KINDS.items():
        f = claim_features(rows, pd.read_parquet(HERE / fname))
        x = pd.concat([x, f.add_prefix(f"{kind}_")], axis=1)
    keep = ["ticker", "release_day", "release_year", "s", "landmark_day", "window_end", "y", "days", "end_reason"]
    return pd.concat([rows[keep], x], axis=1)


# ---------- models ----------

def xgb_grid(rng, n=12):
    space = {"max_depth": (2, 3, 4), "eta": (0.02, 0.05, 0.1), "subsample": (0.7, 1.0),
             "min_child_weight": (1, 5, 20), "colsample_bytree": (0.5, 0.8), "lambda": (1.0, 10.0)}
    return [{k: v[rng.integers(len(v))] for k, v in space.items()} for _ in range(n)]


def fit_predict(family, hp, x_fit, y_fit, x_new, x_val=None, y_val=None):
    prep = v3.Prep(scale=family == "logit").fit(x_fit)
    a, b = prep.transform(x_fit), prep.transform(x_new)
    if family == "logit":
        m = LogisticRegression(C=hp["C"], max_iter=2000).fit(a, y_fit)
        return hp, m.predict_proba(b)[:, 1]
    params = {"objective": "binary:logistic", "eval_metric": "logloss", "seed": SEED, "nthread": 12,
              **{k: v for k, v in hp.items() if k != "rounds"}}
    d = xgb.DMatrix(a, label=y_fit)
    if x_val is not None:
        booster = xgb.train(params, d, 1000, evals=[(xgb.DMatrix(prep.transform(x_val), label=y_val), "val")],
                            early_stopping_rounds=50, verbose_eval=False)
        hp = {**hp, "rounds": booster.best_iteration + 1}
    else:
        booster = xgb.train(params, d, hp["rounds"])
    return hp, booster.predict(xgb.DMatrix(b), iteration_range=(0, hp["rounds"]))


def scores(y, p) -> dict:
    top = p >= np.quantile(p, 0.9)
    return {"auc": round(roc_auc_score(y, p), 4), "avg_precision": round(average_precision_score(y, p), 4),
            "base_rate": round(float(y.mean()), 4), "top10_rate": round(float(y[top].mean()), 4),
            "n": int(len(y)), "events": int(y.sum())}


def main() -> None:
    d = build()
    d.to_parquet(HERE / "dynamic_rows.parquet", index=False)
    fit = (d["window_end"] < VALID_START).to_numpy()                       # purged: window ends before validation
    val = ((d["landmark_day"] >= VALID_START) & (d["window_end"] < TEST_START)).to_numpy()
    train = (d["window_end"] < TEST_START).to_numpy()                      # refit sample for the test
    test = (d["landmark_day"] >= TEST_START).to_numpy()
    y = d["y"].to_numpy()
    rng = np.random.default_rng(SEED)
    grids = {"logit": [{"C": c} for c in (0.01, 0.1, 1.0, 10.0)], "xgb": xgb_grid(rng)}
    lines, trials = [], []

    def log(s):
        print(s, flush=True)
        lines.append(s)

    log(f"rows {len(d)} | fit {fit.sum()} ({y[fit].sum()} reuses) | valid {val.sum()} ({y[val].sum()}) | "
        f"test {test.sum()} ({y[test].sum()})")
    for set_name, cols in SETS.items():
        for family, grid in grids.items():
            for hp in grid:
                hp2, p = fit_predict(family, hp, d.loc[fit, cols], y[fit], d.loc[val, cols], d.loc[val, cols], y[val])
                s = scores(y[val], p)
                trials.append({"set": set_name, "family": family, "hp": hp2, **s})
                log(f"  {set_name:14s} {family:5s} {json.dumps(hp2)} valid AUC={s['auc']:.3f} AP={s['avg_precision']:.3f}")
    best = max(trials, key=lambda t: t["avg_precision"])                    # rare event: rank on average precision
    log(f"chosen on validation: {best['set']} {best['family']} {best['hp']}")
    out = {"protocol": "quarterly landmarks; purged 3-month labels; fit <2013, valid 2013-15, test 2016+",
           "trials": trials, "n_trials": len(trials), "chosen": best, "test": {}}
    best_per_set = {}
    for t in trials:
        if t["set"] not in best_per_set or t["avg_precision"] > best_per_set[t["set"]]["avg_precision"]:
            best_per_set[t["set"]] = t
    for set_name, t in best_per_set.items():                               # reported for contrast; choice made above
        cols = SETS[set_name]
        _, p = fit_predict(t["family"], t["hp"], d.loc[train, cols], y[train], d.loc[test, cols])
        s = scores(y[test], p)
        yrs = (d.loc[test, "s"] / 365.25).to_numpy()
        edges = list(REPORT_YEARS) + [99]
        by_s = {f"{a}-{b}y": scores(y[test][m], p[m]) for a, b in zip(edges, edges[1:])
                if (m := (yrs >= a) & (yrs < b)).sum() and y[test][m].sum() >= 5}
        out["test"][set_name] = {"model": t, **s, "by_landmark": by_s}
        log(f"TEST {set_name:14s} AUC={s['auc']:.3f} AP={s['avg_precision']:.3f} base={s['base_rate']:.3f} "
            f"top10%={s['top10_rate']:.3f}")
    (HERE / "results_dynamic.json").write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    (HERE / "models_dynamic.log").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
