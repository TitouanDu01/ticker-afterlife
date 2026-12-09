"""Ticker reuse: survival models and a 12-month classifier, with a time split.

Train on releases of 2004-2015, test on releases of 2016 and later. Metrics: concordance
(Harrell's C) on the test releases, and AUC for "reused by another company within 365
days" on test releases with a full year of follow-up. Baselines: symbol length only; a
placebo with the outcome shuffled inside each release year. A second task asks, for reused
symbols, which kind of company takes them (fund, operating company, SPAC).

    python research/ticker_reuse/models.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from lifelines import CoxPHFitter, KaplanMeierFitter
from lifelines.utils import concordance_index
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sksurv.ensemble import RandomSurvivalForest
from sksurv.util import Surv

HERE = Path(__file__).resolve().parent
SPLIT_YEAR = 2016
HORIZON = 365
LAST_DAY = pd.Timestamp("2026-11-14")
SEED = 7


def design(r: pd.DataFrame) -> pd.DataFrame:
    x = pd.DataFrame(index=r.index)
    x["len1_2"] = (r["length"] <= 2).astype(float)          # 16 one-letter symbols: pooled with two
    for n in (3, 5):                                         # 4 letters = reference
        x[f"len{n}"] = (r["length"] == n).astype(float)
    x["is_word"] = r["is_word"].astype(float)
    x["zipf"] = r["zipf"]
    x["vowel_share"] = r["vowel_share"]
    x["no_vowel"] = (~r["has_vowel"]).astype(float)
    for k in ("fund", "spac", "other_security"):            # operating company = reference
        x[f"holder_{k}"] = (r["holder_kind"] == k).astype(float)
    x["holder_nyse"] = r["holder_exchange"].isin(["NYSE", "NYSE American", "NYSE Arca"]).astype(float)
    x["log_holder_years"] = np.log1p(r["holder_years"].clip(lower=0))
    x["prior_holders"] = r["n_prior_holders"].clip(upper=3)
    x["ticker_change"] = (r["end_reason"] == "ticker_change").astype(float)
    x["year"] = (r["release_year"] - 2004) / 10
    return x


def km_table(r: pd.DataFrame, by: str) -> dict:
    out = {}
    for value, g in r.groupby(by):
        km = KaplanMeierFitter().fit(g["days"], g["reused"])
        out[str(value)] = {"n": int(len(g)), **{f"p_reused_{d}d": round(float(1 - km.predict(d)), 3)
                                               for d in (365, 1825)}}
    return out


def survival_models(r: pd.DataFrame) -> dict:
    x = design(r)
    train, test = r["release_year"] < SPLIT_YEAR, r["release_year"] >= SPLIT_YEAR
    res = {"n_train": int(train.sum()), "n_test": int(test.sum()),
           "test_events": int(r.loc[test, "reused"].sum())}
    data = x.assign(days=r["days"], reused=r["reused"].astype(int))
    cox = CoxPHFitter(penalizer=0.01).fit(data[train], "days", "reused")
    risk = cox.predict_partial_hazard(data[test])
    res["cox_c_test"] = concordance_index(r.loc[test, "days"], -risk, r.loc[test, "reused"])
    res["cox_hazard_ratios"] = cox.hazard_ratios_.round(2).to_dict()
    res["cox_p"] = cox.summary["p"].round(4).to_dict()
    base = CoxPHFitter(penalizer=0.01).fit(data.loc[train, ["len1_2", "len3", "len5", "days", "reused"]],
                                           "days", "reused")
    res["length_only_c_test"] = concordance_index(
        r.loc[test, "days"], -base.predict_partial_hazard(data[test]), r.loc[test, "reused"])
    y = Surv.from_arrays(r["reused"].to_numpy(bool), r["days"].to_numpy(float))
    rsf = RandomSurvivalForest(n_estimators=300, min_samples_leaf=20, max_features="sqrt",
                               n_jobs=1, low_memory=True, random_state=SEED).fit(x[train], y[train.to_numpy()])
    res["rsf_c_test"] = concordance_index(r.loc[test, "days"], -rsf.predict(x[test]), r.loc[test, "reused"])
    rng = np.random.default_rng(SEED)
    shuffled = r.copy()
    for _, idx in r.groupby("release_year").groups.items():
        perm = rng.permutation(len(idx))
        shuffled.loc[idx, ["days", "reused"]] = r.loc[idx, ["days", "reused"]].to_numpy()[perm]
    pdata = x.assign(days=shuffled["days"], reused=shuffled["reused"].astype(int))
    placebo = CoxPHFitter(penalizer=0.01).fit(pdata[train], "days", "reused")
    res["placebo_c_test"] = concordance_index(shuffled.loc[test, "days"], -placebo.predict_partial_hazard(pdata[test]),
                                              shuffled.loc[test, "reused"])
    return res


def one_year_classifier(r: pd.DataFrame) -> dict:
    full = pd.to_datetime(r["release_day"]) <= LAST_DAY - pd.Timedelta(days=HORIZON)
    r = r[full]
    label = (r["reused"] & (r["days"] <= HORIZON)).astype(int)
    x = design(r)
    train, test = r["release_year"] < SPLIT_YEAR, r["release_year"] >= SPLIT_YEAR
    out = {"base_rate_train": float(label[train].mean()), "base_rate_test": float(label[test].mean()),
           "n_test": int(test.sum()), "positives_test": int(label[test].sum())}
    logit = LogisticRegression(max_iter=2000).fit(x[train], label[train])
    out["logit_auc"] = roc_auc_score(label[test], logit.predict_proba(x[test])[:, 1])
    gbm = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, min_samples_leaf=40,
                                         random_state=SEED).fit(x[train], label[train])
    out["gbm_auc"] = roc_auc_score(label[test], gbm.predict_proba(x[test])[:, 1])
    out["length_only_auc"] = roc_auc_score(label[test], -r.loc[test, "length"])
    return out


def next_holder_kind(r: pd.DataFrame) -> dict:
    x_all = design(r)
    r = r[r["reused"]]
    x = x_all.loc[r.index]
    y = r["next_kind"].replace({"other_security": "operating_company"})
    train, test = r["release_year"] < SPLIT_YEAR, r["release_year"] >= SPLIT_YEAR
    majority = y[train].mode()[0]
    model = LogisticRegression(max_iter=2000).fit(x[train], y[train])
    return {"classes_test": y[test].value_counts().to_dict(),
            "majority_accuracy": float((y[test] == majority).mean()),
            "logit_accuracy": float((model.predict(x[test]) == y[test]).mean()),
            "by_holder_kind": pd.crosstab(r["holder_kind"], y, normalize="index").round(2).to_dict()}


def main() -> None:
    r = pd.read_parquet(HERE / "releases.parquet")
    r["era"] = pd.cut(r["release_year"], [2003, 2009, 2015, 2020, 2026], labels=["2004-09", "2010-15", "2016-20", "2021-26"])
    results = {"n_releases": len(r), "share_reused": float(r["reused"].mean()),
               "km_by_length": km_table(r, "length"), "km_by_word": km_table(r, "is_word"),
               "km_by_holder": km_table(r, "holder_kind"), "km_by_era": km_table(r, "era"),
               "survival": survival_models(r), "one_year": one_year_classifier(r),
               "next_kind": next_holder_kind(r)}
    (HERE / "results.json").write_text(json.dumps(results, indent=2, default=float), encoding="utf-8")
    print(json.dumps(results, indent=2, default=float))


if __name__ == "__main__":
    main()
