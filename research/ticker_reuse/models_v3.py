"""Ticker reuse, version 3: the course protocol (Coqueret, sessions 3 and 7) applied strictly.

What changed from version 2, and why (course rule in brackets):
1. Landmark at release + 30 days: every variable is known on that day, time counts from it
   ["could I have downloaded the number on the decision date?"].
2. Purged labels: a training row only sees what happened before its sample ends. A 2014
   release reused in 2018 is censored at the end of training ["the label must be fully observed
   when the model is fitted"; purging].
3. Three samples in time order: train, validation (the last 3 training years), test. Hyper-
   parameters, the model family and the variable set are chosen on validation only; the test
   years are scored once, at the end ["repeatedly inspecting the test score turns it into
   validation data"]. Version 2 picked its "best" model on the test years: fixed.
4. Preprocessing fitted on the fitting sample only: winsorisation (1 % / 99 %), scaling, and
   missing values -> 0 plus a missing flag ["fit thresholds on the training sample"; m_it].
5. Simple benchmarks always: no-skill (C = 0.5), symbol length only, and a placebo with
   outcomes shuffled within each release year.
6. Every configuration tried is counted and reported (trial count); test results are shown by
   sub-period.
7. A data-quality table: completeness, duplicate keys, feature age, label balance.

    python research/ticker_reuse/models_v3.py
"""
from __future__ import annotations

import json
import time
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from sksurv.ensemble import RandomSurvivalForest
from sksurv.linear_model import CoxPHSurvivalAnalysis
from sksurv.metrics import concordance_index_censored, concordance_index_ipcw, cumulative_dynamic_auc
from sksurv.util import Surv

import models_v2 as v2

HERE = Path(__file__).resolve().parent
SEED = 7
LANDMARK = 30
CUTOFF = pd.Timestamp("2026-11-14")
VALID_YEARS = 3
DESIGNS = {"A_all_years": (2004, 2016), "B_size_era": (2011, 2019), "C_price_era": (2016, 2021)}
# Dropped after a leakage check (2026-12-10): days_since_listed and listed_days_365 depend on HOW the
# period end was dated, and the dating source depends on the future (a vendor "delisted" flag exists
# only for symbols nobody took again). Kept: what the old holder did with its symbol after the release.
TRADING = ["finra_missing", "otc_after_release", "log_otc_days_30"]
PRICE = ["has_price", "log_close", "penny_px", "ret_250", "ret_60", "vol_60", "log_dollar_vol_60",
         "drawdown_250", "log_mktcap", "mktcap_missing", "ret_missing"]
PRICE_FILE = HERE / "price_features.parquet"     # Alpaca, 2016+ (add_price_features.py); optional
DEMAND = ["log_name_word_fit", "log_name_init_fit", "name_fit_missing", "claim_by_other_30", "log_claims_before"]
DEMAND_FILE = HERE / "demand_features.parquet"   # add_demand_features.py; optional
GROUPS = {**v2.GROUPS, "trading": TRADING, "price": PRICE, "demand": DEMAND}
BINARY_HINT = 2                      # columns with <= 2 distinct values are flags: not winsorised


def design(r: pd.DataFrame) -> pd.DataFrame:
    x = v2.design(r)
    x["finra_missing"] = r["finra_missing"].astype(float)
    x["log_listed_days_365"] = np.log1p(r["listed_days_365"].fillna(0))
    x["days_since_listed_missing"] = r["days_since_listed"].isna().astype(float)
    x["log_days_since_listed"] = np.log1p(r["days_since_listed"].fillna(0).clip(lower=0))
    x["otc_after_release"] = r["otc_after_release"].fillna(0)
    x["log_otc_days_30"] = np.log1p(r["otc_days_30"].fillna(0))
    has = r["has_price"].fillna(0) if "has_price" in r else pd.Series(0.0, index=r.index)
    x["has_price"] = has
    for c in ("log_close", "vol_60", "log_dollar_vol_60", "drawdown_250"):
        x[c] = r[c].fillna(0) if c in r else 0.0
    x["penny_px"] = r["penny"].fillna(0) if "penny" in r else 0.0
    x["ret_missing"] = (r["ret_250"].isna() & has.eq(1)).astype(float) if "ret_250" in r else 0.0
    for c in ("ret_250", "ret_60"):
        x[c] = r[c].fillna(0).clip(-5, 5) if c in r else 0.0
    x["mktcap_missing"] = r["log_mktcap"].isna().astype(float) if "log_mktcap" in r else 1.0
    x["log_mktcap"] = r["log_mktcap"].fillna(0) if "log_mktcap" in r else 0.0
    if "name_word_fit_365" in r:
        x["name_fit_missing"] = r["name_word_fit_365"].isna().astype(float)
        x["log_name_word_fit"] = np.log1p(r["name_word_fit_365"].fillna(0))
        x["log_name_init_fit"] = np.log1p(r["name_init_fit_365"].fillna(0))
        x["claim_by_other_30"] = r["claim_by_other_30"].fillna(0)
        x["log_claims_before"] = np.log1p(r["claims_before_release"].fillna(0))
    else:
        for c in DEMAND:
            x[c] = 0.0
    return x


# ---------- labels: landmark and purging ----------

def landmark(r: pd.DataFrame) -> pd.DataFrame:
    """Time counted from release + 30 days. Releases followed for less than that are dropped."""
    r = r[(r["days"] > LANDMARK) & r.get("traded_through", pd.Series(0.0, index=r.index)).fillna(0).eq(0)].copy()
    r["t"] = r["days"] - LANDMARK
    r["start"] = pd.to_datetime(r["release_day"]) + pd.Timedelta(days=LANDMARK)
    return r


def purged(r: pd.DataFrame, end: pd.Timestamp):
    """Outcome as it was known on `end`: later reuses become censoring at `end`."""
    horizon = (end - r["start"]).dt.days.to_numpy(float)
    keep = horizon > 0
    t = np.minimum(r["t"].to_numpy(float), horizon)
    event = r["reused"].to_numpy(bool) & (r["t"].to_numpy(float) <= horizon)
    return Surv.from_arrays(event[keep], t[keep]), keep


def observed(r: pd.DataFrame):
    return Surv.from_arrays(r["reused"].to_numpy(bool), r["t"].to_numpy(float))


# ---------- preprocessing fitted on the fitting sample ----------

class Prep:
    def __init__(self, scale: bool):
        self.scale = scale

    def fit(self, x: pd.DataFrame):
        cont = [c for c in x if x[c].nunique() > BINARY_HINT]
        self.lo, self.hi = x[cont].quantile(0.01), x[cont].quantile(0.99)
        self.cont = cont
        z = self._clip(x)
        self.mu, self.sd = z.mean(), z.std().replace(0, 1)
        return self

    def _clip(self, x):
        z = x.copy()
        z[self.cont] = z[self.cont].clip(self.lo, self.hi, axis=1)
        return z

    def transform(self, x):
        z = self._clip(x)
        return (z - self.mu) / self.sd if self.scale else z


# ---------- models and their hyperparameter grids ----------

def cox_grid():
    return [{"alpha": a} for a in (0.01, 0.1, 1.0, 10.0, 100.0)]


def rsf_grid():
    return [{"min_samples_leaf": m, "max_features": f} for m, f in product((10, 30, 60), ("sqrt", 0.3))]


def xgb_grid(rng, n=10):
    space = {"max_depth": (2, 3, 4), "eta": (0.02, 0.05, 0.1), "subsample": (0.7, 1.0),
             "min_child_weight": (1, 5, 20), "colsample_bytree": (0.5, 0.8), "lambda": (1.0, 10.0)}
    return [{k: v[rng.integers(len(v))] for k, v in space.items()} for _ in range(n)]


class XgbCox:
    """XGBoost with the Cox partial-likelihood loss; the number of rounds is tuned on validation."""

    def __init__(self, rounds=400, **hp):
        self.hp, self.rounds = hp, rounds

    @staticmethod
    def _label(y):
        return np.where(y["event"], y["time"], -y["time"])       # negative = censored (xgboost convention)

    def fit(self, x, y, x_val=None, y_val=None):
        params = {"objective": "survival:cox", "eval_metric": "cox-nloglik", "seed": SEED, "nthread": 12, **self.hp}
        dtr = xgb.DMatrix(x, label=self._label(y))
        evals = [(xgb.DMatrix(x_val, label=self._label(y_val)), "val")] if x_val is not None else []
        self.booster = xgb.train(params, dtr, num_boost_round=self.rounds, evals=evals,
                                 early_stopping_rounds=40 if evals else None, verbose_eval=False)
        self.best_rounds = (self.booster.best_iteration + 1) if evals else self.rounds
        return self

    def predict(self, x):
        return self.booster.predict(xgb.DMatrix(x), iteration_range=(0, self.best_rounds))


def make(family: str, hp: dict):
    if family == "cox":
        return CoxPHSurvivalAnalysis(ties="efron", n_iter=200, **hp)
    if family == "rsf":
        return RandomSurvivalForest(n_estimators=300, n_jobs=12, low_memory=True, random_state=SEED, **hp)
    return XgbCox(**hp)


def cindex(y, risk) -> float:
    return float(concordance_index_censored(y["event"], y["time"], risk)[0])


def truncate(y, tau):
    """Follow-up stopped at tau: IPCW weights need the censoring curve to be positive there."""
    event = y["event"] & (y["time"] <= tau)
    return Surv.from_arrays(event, np.minimum(y["time"], tau))


def full_scores(y_fit, y_te, risk) -> dict:
    out = {"harrell_c": cindex(y_te, risk)}
    cens = y_fit["time"][~y_fit["event"]]
    tau = float(min(cens.max(), y_te["time"].max()) - 1)
    y_te_tau = truncate(y_te, tau)
    out["uno_c"] = float(concordance_index_ipcw(y_fit, y_te_tau, risk, tau=tau)[0])
    times = np.array([365.0, 1095.0])
    times = times[times < tau]
    if len(times):
        auc, _ = cumulative_dynamic_auc(y_fit, y_te_tau, risk, times)
        out.update({f"auc_{int(t)}d": float(a) for t, a in zip(times, auc)})
    out["uno_tau_days"] = tau
    return {k: round(v, 4) for k, v in out.items()}


# ---------- one design: tune on validation, test once ----------

def fit_predict(family, hp, x_fit, y_fit, x_new, x_val=None, y_val=None):
    prep = Prep(scale=family == "cox").fit(x_fit)
    model = make(family, hp)
    if family == "xgb":
        model.fit(prep.transform(x_fit), y_fit, prep.transform(x_val) if x_val is not None else None, y_val)
    else:
        model.fit(prep.transform(x_fit), y_fit)
    return model, model.predict(prep.transform(x_new))


def tune(r, x, cols, first, split, rng, log) -> dict:
    """Fit on [first, split - 3), validate on [split - 3, split); labels purged at each sample end."""
    vstart = pd.Timestamp(f"{split - VALID_YEARS}-01-01")
    end = pd.Timestamp(f"{split}-01-01")
    fit_rows = (r["release_year"] < split - VALID_YEARS).to_numpy()
    val_rows = ((r["release_year"] >= split - VALID_YEARS) & (r["release_year"] < split)).to_numpy()
    y_fit, k_fit = purged(r[fit_rows], vstart)
    y_val, k_val = purged(r[val_rows], end)
    x_fit, x_val = x.loc[fit_rows, cols][k_fit], x.loc[val_rows, cols][k_val]
    trials = []
    grids = {"cox": cox_grid(), "rsf": rsf_grid(), "xgb": xgb_grid(rng)}
    for family, grid in grids.items():
        for hp in grid:
            t0 = time.time()
            model, risk = fit_predict(family, hp, x_fit, y_fit, x_val, x_val, y_val)
            c = cindex(y_val, risk)
            if family == "xgb":
                hp = {**hp, "rounds": model.best_rounds}
            trials.append({"family": family, "hp": hp, "valid_c": round(c, 4)})
            log(f"    {family:4s} {json.dumps(hp)} valid C={c:.3f} ({time.time() - t0:.0f}s)")
    return {"trials": trials, "n_fit": int(len(y_fit)), "n_valid": int(len(y_val)),
            "valid_events": int(y_val["event"].sum())}


def ablation_on_validation(r, x, first, split, family, hp, log) -> dict:
    """Variable groups added one at a time, scored on VALIDATION (not test)."""
    vstart, end = pd.Timestamp(f"{split - VALID_YEARS}-01-01"), pd.Timestamp(f"{split}-01-01")
    fit_rows = (r["release_year"] < split - VALID_YEARS).to_numpy()
    val_rows = ((r["release_year"] >= split - VALID_YEARS) & (r["release_year"] < split)).to_numpy()
    y_fit, k_fit = purged(r[fit_rows], vstart)
    y_val, k_val = purged(r[val_rows], end)
    out, cols = {}, []
    for g, members in GROUPS.items():
        cols = cols + members
        _, risk = fit_predict(family, hp, x.loc[fit_rows, cols][k_fit], y_fit, x.loc[val_rows, cols][k_val],
                              x.loc[val_rows, cols][k_val], y_val)
        out[f"+{g}"] = round(cindex(y_val, risk), 4)
        log(f"    ablation +{g:8s} valid C={out[f'+{g}']:.3f}")
    return out


def placebo(r, rng):
    s = r.copy()
    for _, idx in r.groupby("release_year").groups.items():
        perm = rng.permutation(len(idx))
        s.loc[idx, ["t", "reused"]] = r.loc[idx, ["t", "reused"]].to_numpy()[perm]
    return s


def run_design(r, x, first, split, rng, log) -> dict:
    keep = (r["release_year"] >= first).to_numpy()
    r, x = r[keep].reset_index(drop=True), x[keep].reset_index(drop=True)
    all_cols = [c for g in GROUPS.values() for c in g]
    tuning = tune(r, x, all_cols, first, split, rng, log)
    best = max(tuning["trials"], key=lambda t: t["valid_c"])
    family, hp = best["family"], dict(best["hp"])
    rounds = hp.pop("rounds", None)
    ablation = ablation_on_validation(r, x, first, split, family, {**hp, **({"rounds": rounds} if rounds else {})}, log)
    chosen_groups = list(GROUPS)[: list(ablation.values()).index(max(ablation.values())) + 1]
    cols = [c for g in chosen_groups for c in GROUPS[g]]
    # final fit: all training years, labels purged at the split; test scored once
    end = pd.Timestamp(f"{split}-01-01")
    tr, te = (r["release_year"] < split).to_numpy(), (r["release_year"] >= split).to_numpy()
    y_tr, k_tr = purged(r[tr], end)
    y_te = observed(r[te])
    x_tr, x_te = x.loc[tr, cols][k_tr], x.loc[te, cols]
    final_hp = {**hp, **({"rounds": rounds} if rounds else {})}
    model, risk = fit_predict(family, final_hp, x_tr, y_tr, x_te)
    res = {"chosen": {"family": family, "hp": final_hp, "groups": chosen_groups, "valid_c": best["valid_c"]},
           "n_train": int(len(y_tr)), "train_events_purged": int(y_tr["event"].sum()),
           "n_test": int(te.sum()), "test_events": int(y_te["event"].sum()),
           "tuning": tuning, "ablation_valid": ablation, "test": full_scores(y_tr, y_te, risk)}
    # benchmarks, fixed in advance
    lc = ["len1_2", "len3", "len5"]
    _, risk_len = fit_predict("cox", {"alpha": 1.0}, x.loc[tr, lc][k_tr], y_tr, x.loc[te, lc])
    res["benchmarks"] = {"no_skill_c": 0.5, "length_only_cox": full_scores(y_tr, y_te, risk_len)}
    rp = placebo(r, rng)
    y_trp, k_trp = purged(rp[tr], end)
    _, risk_p = fit_predict(family, final_hp, x.loc[tr, cols][k_trp], y_trp, x_te)
    res["benchmarks"]["placebo_same_model"] = full_scores(y_trp, observed(rp[te]), risk_p)
    # sub-periods of the test sample
    years = r.loc[te, "release_year"].to_numpy()
    res["test_by_period"] = {}
    for lo in range(split, 2027, 3):
        m = (years >= lo) & (years < lo + 3)
        if m.sum() > 50 and y_te["event"][m].sum() >= 10:
            res["test_by_period"][f"{lo}-{min(lo + 2, 2026)}"] = {
                "c": round(cindex(y_te[m], risk[m]), 4), "n": int(m.sum()), "events": int(y_te["event"][m].sum())}
    res["test_reuse_by_risk_decile"] = risk_deciles(risk, r[te])
    res["group_importance_test"] = group_importance(family, final_hp, x_tr, y_tr, x_te, y_te, cols, rng)
    res["n_trials"] = len(tuning["trials"]) + len(ablation)
    log(f"  chosen {family} {final_hp} groups={chosen_groups} | TEST C={res['test']['harrell_c']:.3f} "
        f"Uno={res['test']['uno_c']:.3f} AUC1y={res['test'].get('auc_365d', float('nan')):.3f} | "
        f"length-only C={res['benchmarks']['length_only_cox']['harrell_c']:.3f} "
        f"placebo C={res['benchmarks']['placebo_same_model']['harrell_c']:.3f}")
    return res


def risk_deciles(risk, r_te) -> dict:
    full = r_te["start"] <= CUTOFF - pd.Timedelta(days=365)
    lab = (r_te["reused"] & (r_te["t"] <= 365))[full.to_numpy()]
    s = pd.Series(risk[full.to_numpy()], index=lab.index)
    dec = pd.qcut(s.rank(method="first"), 10, labels=False) + 1
    return {int(k): round(float(v), 3) for k, v in lab.groupby(dec).mean().items()}


def group_importance(family, hp, x_tr, y_tr, x_te, y_te, cols, rng, repeats=3) -> dict:
    """Drop in test C when one group is shuffled (the model is not refitted: description only)."""
    prep = Prep(scale=family == "cox").fit(x_tr)
    model = make(family, hp)
    model.fit(prep.transform(x_tr), y_tr)
    base = cindex(y_te, model.predict(prep.transform(x_te)))
    out = {}
    for g, members in GROUPS.items():
        members = [c for c in members if c in cols]
        if not members:
            continue
        drops = []
        for _ in range(repeats):
            xp = x_te.copy()
            xp[members] = xp[members].to_numpy()[rng.permutation(len(xp))]
            drops.append(base - cindex(y_te, model.predict(prep.transform(xp))))
        out[g] = round(float(np.mean(drops)), 4)
    return out


# ---------- data quality (course, session 3: "measure the quality of the prepared dataset") ----------

def data_quality(raw: pd.DataFrame, r: pd.DataFrame, x: pd.DataFrame) -> dict:
    groups = {g: [c for c in GROUPS[g] if c in x] for g in GROUPS}
    raw_cols = {"size": "public_float", "profile": "sic_division", "trading": "listed_days_365",
                "history": "mean_prior_gap_years"}
    completeness = {g: round(float(raw[c].notna().mean()), 3) for g, c in raw_cols.items() if c in raw}
    by_year = raw.groupby("release_year").agg(
        n=("ticker", "size"), reused=("reused", "mean"),
        public_float_known=("public_float", lambda s: s.notna().mean()),
        finra_covered=("finra_missing", lambda s: 1 - s.mean())).round(3)
    age = raw["days_since_last_xbrl"].dropna()
    return {
        "rows": int(len(raw)), "rows_after_landmark": int(len(r)),
        "duplicate_ticker_release_day": int(raw.duplicated(["ticker", "release_day"]).sum()),
        "completeness_raw": completeness,
        "missing_flags_used": [c for c in x if c.endswith("_missing") or c in ("has_xbrl", "finra_missing")],
        "feature_age_xbrl_days": {"median": float(age.median()), "p90": float(age.quantile(0.9))},
        "label_balance": {"reused": int(raw["reused"].sum()), "censored": int((~raw["reused"]).sum())},
        "by_release_year": by_year.reset_index().to_dict(orient="records"),
        "n_variables": {g: len(c) for g, c in groups.items()},
    }


def main() -> None:
    raw = pd.read_parquet(HERE / "releases_plus.parquet").reset_index(drop=True)
    if PRICE_FILE.exists():
        raw = raw.merge(pd.read_parquet(PRICE_FILE).drop_duplicates(["ticker", "release_day"]),
                        on=["ticker", "release_day"], how="left", validate="many_to_one")
    if DEMAND_FILE.exists():
        raw = raw.merge(pd.read_parquet(DEMAND_FILE).drop_duplicates(["ticker", "release_day"]),
                        on=["ticker", "release_day"], how="left", validate="many_to_one")
    r = landmark(raw).reset_index(drop=True)
    x = design(r)
    lines = []

    def log(s):
        print(s, flush=True)
        lines.append(s)

    rng = np.random.default_rng(SEED)
    out = {"protocol": "landmark +30 d; purged labels; train/validation/test in time; tuning on validation only",
           "data_quality": data_quality(raw, r, x), "designs": {}}
    for name, (first, split) in DESIGNS.items():
        log(name)
        out["designs"][name] = run_design(r, x, first, split, rng, log)
    out["total_trials"] = sum(d["n_trials"] for d in out["designs"].values())
    (HERE / "results_v3.json").write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    (HERE / "models_v3.log").write_text("\n".join(lines), encoding="utf-8")
    log(f"total configurations tried on validation: {out['total_trials']}")


if __name__ == "__main__":
    main()
