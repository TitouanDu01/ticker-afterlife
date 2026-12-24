"""Ticker reuse, version 2: many more variables, more models, time-split tests.

Two test designs
- A (all years): train on releases 2004-2015, test on 2016+ (as in survival/models.py).
- B (size era): train on releases 2011-2018, test on 2019+; size variables (XBRL) exist here.

Models: Cox (penalized), random survival forest, gradient-boosted survival trees (sksurv),
and a placebo (outcomes shuffled within each release year). Metrics on the test years:
Harrell's C, Uno's C (censoring-weighted), time-dependent AUC at 1 and 3 years, integrated
Brier score from 0.5 to 4 years. Variable groups are added one at a time (ablation) and the
best model's permutation importance is computed by group on the test years.

    python research/ticker_reuse/models_v2.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sksurv.ensemble import GradientBoostingSurvivalAnalysis, RandomSurvivalForest
from sksurv.linear_model import CoxPHSurvivalAnalysis
from sksurv.metrics import (concordance_index_censored, concordance_index_ipcw,
                            cumulative_dynamic_auc, integrated_brier_score)
from sksurv.util import Surv

HERE = Path(__file__).resolve().parent
SEED = 7
DESIGNS = {"A_all_years": (2004, 2016), "B_size_era": (2011, 2019)}

# Left out on purpose. These five say how a period end was dated or explained, and that depends on
# what came after it. One source writes "delisted" only for the last owner of a ticker: when another
# company took it later the word is missing, so "ticker_change" was filled much more often. And the ends
# found in a quarterly list all fall on the same day: the three counts are the same for all the tickers
# of that day, so they recognise it, and so do the days since the last SEC filing. With them the test
# AUC was 0.82 for a wrong reason (0.72 without them).
LEAKING = ("ticker_change", "log_new_listings_90d", "log_releases_90d", "log_ipos_365d", "log_days_since_xbrl")
GROUPS = {
    "base": ["len1_2", "len3", "len5", "is_word", "zipf", "vowel_share", "no_vowel", "holder_fund",
             "holder_spac", "holder_other", "holder_nyse", "log_holder_years", "prior_holders",
             "year"],
    "history": ["mean_prior_gap", "mean_prior_gap_missing", "log_free_same_length",
                "log_ticker_years_held", "log_ticker_age"],
    "symbol": ["ticker_matches_name", "repeated_letter", "letter_rarity", "log_same_prefix_active"],
    "fame": ["famous", "was_sp500", "was_ndx", "was_djia", "index_years"],
    "profile": ["state_de", "foreign_incorp", "foreign_missing", "log_edgar_age", "edgar_age_missing"]
               + [f"sic_{s}" for s in ("finance", "manufacturing", "services", "mining", "retail",
                                         "transport_utilities", "wholesale", "unknown")],
    "size": ["has_xbrl", "log_public_float", "log_shares_out", "log_float_per_share", "log_assets",
             "log_revenue", "log_cash", "profitable", "negative_equity", "penny_proxy"],
}


def design(r: pd.DataFrame) -> pd.DataFrame:
    x = pd.DataFrame(index=r.index)
    x["len1_2"] = (r["length"] <= 2).astype(float)
    for n in (3, 5):
        x[f"len{n}"] = (r["length"] == n).astype(float)
    x["is_word"] = r["is_word"].astype(float)
    x["zipf"] = r["zipf"]
    x["vowel_share"] = r["vowel_share"]
    x["no_vowel"] = (~r["has_vowel"]).astype(float)
    for k, col in (("fund", "holder_fund"), ("spac", "holder_spac"), ("other_security", "holder_other")):
        x[col] = (r["holder_kind"] == k).astype(float)
    x["holder_nyse"] = r["holder_exchange"].isin(["NYSE", "NYSE American", "NYSE Arca"]).astype(float)
    x["log_holder_years"] = np.log1p(r["holder_years"].clip(lower=0))
    x["prior_holders"] = r["n_prior_holders"].clip(upper=3)
    x["year"] = (r["release_year"] - 2004) / 10
    # history
    x["mean_prior_gap_missing"] = r["mean_prior_gap_years"].isna().astype(float)
    x["mean_prior_gap"] = r["mean_prior_gap_years"].fillna(0).clip(upper=30)
    x["log_free_same_length"] = np.log1p(r["free_same_length"])
    x["log_ticker_years_held"] = np.log1p(r["ticker_years_held"].clip(lower=0))
    x["log_ticker_age"] = np.log1p(r["ticker_age_years"].fillna(0).clip(lower=0))
    # symbol
    for c in ("ticker_matches_name", "repeated_letter", "letter_rarity"):
        x[c] = r[c].astype(float)
    x["log_same_prefix_active"] = np.log1p(r["same_prefix_active"])
    # fame
    for c in ("famous", "was_sp500", "was_ndx", "was_djia", "index_years"):
        x[c] = r[c].astype(float)
    # profile
    x["state_de"] = r["state_de"]
    x["foreign_missing"] = r["foreign_incorp"].isna().astype(float)
    x["foreign_incorp"] = r["foreign_incorp"].fillna(0)
    x["edgar_age_missing"] = r["edgar_age_years"].isna().astype(float)
    x["log_edgar_age"] = np.log1p(r["edgar_age_years"].fillna(0).clip(lower=0))
    for s in ("finance", "manufacturing", "services", "mining", "retail", "transport_utilities", "wholesale", "unknown"):
        x[f"sic_{s}"] = (r["sic_division"] == s).astype(float)
    # size: missing -> 0 with has_xbrl = 0 telling the model it is missing
    x["has_xbrl"] = r["has_xbrl"].astype(float)
    for c in ("log_public_float", "log_shares_out", "log_float_per_share", "log_assets", "log_revenue", "log_cash"):
        x[c] = r[c].fillna(0)
    for c in ("profitable", "negative_equity", "penny_proxy"):
        x[c] = r[c].fillna(0)
    return x


def surv(r: pd.DataFrame):
    return Surv.from_arrays(r["reused"].to_numpy(bool), r["days"].to_numpy(float))


def models() -> dict:
    return {
        "cox": lambda: CoxPHSurvivalAnalysis(alpha=1.0, ties="efron", n_iter=200),
        "rsf": lambda: RandomSurvivalForest(n_estimators=300, min_samples_leaf=15, max_features="sqrt",
                                            n_jobs=12, low_memory=True, random_state=SEED),
        "gbsa": lambda: GradientBoostingSurvivalAnalysis(n_estimators=400, learning_rate=0.05, max_depth=3,
                                                         subsample=0.7, min_samples_leaf=20, random_state=SEED),
    }


def standardize(x_train: pd.DataFrame, x_test: pd.DataFrame):
    mu, sd = x_train.mean(), x_train.std().replace(0, 1)
    return (x_train - mu) / sd, (x_test - mu) / sd


def score(y_train, y_test, risk, surv_fn=None) -> dict:
    out = {"harrell_c": float(concordance_index_censored(y_test["event"], y_test["time"], risk)[0])}
    tau = float(min(y_train["time"].max(), y_test["time"].max()) - 1)
    out["uno_c"] = float(concordance_index_ipcw(y_train, y_test, risk, tau=tau)[0])
    times = np.array([365.0, 1095.0])
    times = times[times < y_test["time"].max()]
    auc, _ = cumulative_dynamic_auc(y_train, y_test, risk, times)
    out.update({f"auc_{int(t)}d": float(a) for t, a in zip(times, auc)})
    if surv_fn is not None:
        grid = np.linspace(183, min(1460, y_test["time"].max() - 1), 12)
        probs = np.vstack([fn(grid) for fn in surv_fn])
        out["ibs"] = float(integrated_brier_score(y_train, y_test, probs, grid))
    return out


def fit_score(name: str, x_tr, y_tr, x_te, y_te) -> tuple[dict, object]:
    if name == "cox":
        x_tr, x_te = standardize(x_tr, x_te)
    model = models()[name]().fit(x_tr, y_tr)
    risk = model.predict(x_te)
    try:
        surv_fn = model.predict_survival_function(x_te)
    except NotImplementedError:          # low-memory forest: no curves, so no Brier score
        surv_fn = None
    return score(y_tr, y_te, risk, surv_fn), (model, x_te)


def placebo(r: pd.DataFrame, rng) -> pd.DataFrame:
    s = r.copy()
    for _, idx in r.groupby("release_year").groups.items():
        perm = rng.permutation(len(idx))
        s.loc[idx, ["days", "reused"]] = r.loc[idx, ["days", "reused"]].to_numpy()[perm]
    return s


def group_importance(model, x_te: pd.DataFrame, y_te, cols: list[str], rng, repeats: int = 3) -> dict:
    base = concordance_index_censored(y_te["event"], y_te["time"], model.predict(x_te[cols]))[0]
    out = {}
    for g, members in GROUPS.items():
        members = [c for c in members if c in cols]
        if not members:
            continue
        drops = []
        for _ in range(repeats):
            xp = x_te[cols].copy()
            perm = rng.permutation(len(xp))
            xp[members] = xp[members].to_numpy()[perm]
            drops.append(base - concordance_index_censored(y_te["event"], y_te["time"], model.predict(xp))[0])
        out[g] = round(float(np.mean(drops)), 4)
    return out


def run_design(r: pd.DataFrame, x: pd.DataFrame, first: int, split: int, rng) -> dict:
    keep = r["release_year"] >= first
    r, x = r[keep], x[keep]
    tr, te = (r["release_year"] < split).to_numpy(), (r["release_year"] >= split).to_numpy()
    y = surv(r)
    res = {"n_train": int(tr.sum()), "n_test": int(te.sum()), "events_test": int(y["event"][te].sum()),
           "ablation": {}, "models": {}}
    cols: list[str] = []
    for g in GROUPS:                                    # ablation with the forest, groups added in order
        cols = cols + GROUPS[g]
        s, _ = fit_score("rsf", x.loc[tr, cols], y[tr], x.loc[te, cols], y[te])
        res["ablation"][f"+{g}"] = {k: round(v, 4) for k, v in s.items()}
        print(f"  rsf +{g:8s} C={s['harrell_c']:.3f} AUC1y={s.get('auc_365d', float('nan')):.3f}", flush=True)
    length_cols = ["len1_2", "len3", "len5"]
    s, _ = fit_score("cox", x.loc[tr, length_cols], y[tr], x.loc[te, length_cols], y[te])
    res["models"]["length_only_cox"] = {k: round(v, 4) for k, v in s.items()}
    fitted = {}
    for name in ("cox", "rsf", "gbsa"):
        t0 = time.time()
        s, fitted[name] = fit_score(name, x.loc[tr, cols], y[tr], x.loc[te, cols], y[te])
        res["models"][name] = {k: round(v, 4) for k, v in s.items()}
        print(f"  {name:5s} all  C={s['harrell_c']:.3f} Uno={s['uno_c']:.3f} AUC1y={s.get('auc_365d', float('nan')):.3f}"
              f" IBS={s.get('ibs', float('nan')):.3f} ({time.time() - t0:.0f}s)", flush=True)
    rp = placebo(r, rng)
    yp = surv(rp)
    s, _ = fit_score("rsf", x.loc[tr, cols], yp[tr], x.loc[te, cols], yp[te])
    res["models"]["placebo_rsf"] = {k: round(v, 4) for k, v in s.items()}
    best = max(("rsf", "gbsa"), key=lambda m: res["models"][m]["harrell_c"])
    model, x_te = fitted[best]
    res["best"] = best
    res["group_importance_" + best] = group_importance(model, x.loc[te], y[te], cols, rng)
    if best == "gbsa":
        imp = pd.Series(model.feature_importances_, index=cols).sort_values(ascending=False)
        res["gbsa_top_variables"] = imp.head(15).round(4).to_dict()
    res["test_reuse_by_risk_decile"] = risk_deciles(model, x.loc[te, cols], r[te])
    return res


def risk_deciles(model, x_te: pd.DataFrame, r_te: pd.DataFrame) -> dict:
    """Share of test tickers reused within 1 year, by predicted-risk decile (followed >= 1 year)."""
    risk = pd.Series(model.predict(x_te), index=r_te.index)
    full = pd.to_datetime(r_te["release_day"]) <= pd.Timestamp("2026-11-14") - pd.Timedelta(days=365)
    lab = (r_te["reused"] & (r_te["days"] <= 365))[full]
    dec = pd.qcut(risk[full].rank(method="first"), 10, labels=False) + 1
    return {int(k): round(float(v), 3) for k, v in lab.groupby(dec).mean().items()}


def main() -> None:
    r = pd.read_parquet(HERE / "releases_plus.parquet").reset_index(drop=True)
    x = design(r)
    rng = np.random.default_rng(SEED)
    out = {"n_releases": len(r), "share_reused": round(float(r["reused"].mean()), 4), "designs": {}}
    wanted = sys.argv[1:] or list(DESIGNS)
    for name in wanted:
        first, split = DESIGNS[name]
        print(name, flush=True)
        out["designs"][name] = run_design(r, x, first, split, rng)
    (HERE / "results_v2.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
