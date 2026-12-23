"""Pilot: predict that a listed company disappears within 12 months, with labels from the
identity table, against the naive label 'the symbol leaves the price files'.

Panel: daily price bars 2016-2025, one file <year>.parquet per year (symbol, date, raw close, dollar
volume), in the folder named by the DAILY_BARS environment variable. The bars are not in the repository.
Prediction dates: month-ends 2016-12 .. 2024-12. Each (symbol, month-end) is mapped to the
identity period that holds the symbol that day (NYSE/NASDAQ stocks only).

Labels (12 months after the month-end):
- exit: the period ends and its issuer does not go on under another symbol within 60 days;
- distress: an exit whose last close is under $1 (failures, not takeovers);
- naive: the symbol has no bar after the window (what a ticker-keyed dataset sees).

Split: train on month-ends 2016-12..2021-12, test on 2022-12..2024-12 (a 12-month gap
between the last training label window and the first test month-end).

    python research/delisting/pilot.py
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PANEL = Path(os.environ.get("DAILY_BARS", ROOT / "data" / "raw" / "daily_bars"))
HORIZON = pd.Timedelta(days=365)
CONTINUE_DAYS = 60
TRAIN_END, TEST_START, LAST_DATE = "2021-12-31", "2022-12-01", "2024-12-31"
SEED = 7


def daily() -> pd.DataFrame:
    parts = [pd.read_parquet(p, columns=["symbol", "date", "close", "dollar_volume"]) for p in sorted(PANEL.glob("20*.parquet"))]
    d = pd.concat(parts, ignore_index=True)
    stocks = pd.read_parquet(ROOT / "data" / "release" / "identity.parquet", columns=["ticker", "scope"])
    d = d[d["symbol"].isin(set(stocks.loc[stocks["scope"].eq("nyse_nasdaq_stock"), "ticker"]))]
    d["date"] = pd.to_datetime(d["date"])
    d = d[d["close"] > 0].drop_duplicates(["symbol", "date"]).sort_values(["symbol", "date"])
    return d.reset_index(drop=True)


def _one_symbol(s: pd.DataFrame) -> pd.DataFrame:
    """Rolling features of one symbol, kept only on its last trading day of each month."""
    s = s.set_index("date")
    lr = np.log(s["close"]).diff().clip(-1, 1)                  # raw closes: clip split jumps
    roll = lambda x, n: x.rolling(n, min_periods=max(5, n // 3))
    out = pd.DataFrame({
        "close": s["close"], "vol63": roll(lr, 63).std(), "sub1_63": roll((s["close"] < 1).astype(float), 63).mean(),
        "ldv63": np.log1p(roll(s["dollar_volume"], 63).mean()), "ldv252": np.log1p(roll(s["dollar_volume"], 252).mean()),
        "ret21": roll(lr, 21).sum(), "ret126": roll(lr, 126).sum(), "ret252": roll(lr, 252).sum(),
        "dd252": np.log(s["close"] / s["close"].rolling(252, min_periods=20).max()),
        "days63": pd.Series(s.index, index=s.index).diff().dt.days.rolling(63, min_periods=5).mean()})
    month_end = out.index.to_series().groupby(out.index.to_period("M")).transform("max") == out.index
    out = out[month_end.to_numpy()]
    out["first_seen"], out["last_seen"] = s.index.min(), s.index.max()
    return out.reset_index()


def features(d: pd.DataFrame) -> pd.DataFrame:
    parts = []
    for symbol, s in d.groupby("symbol", sort=False):
        part = _one_symbol(s[["date", "close", "dollar_volume"]])
        part["symbol"] = symbol
        parts.append(part[(part["date"] >= "2016-12-01") & (part["date"] <= LAST_DATE)])
    m = pd.concat(parts, ignore_index=True)
    m["lclose"] = np.log(m["close"])
    m["panel_age"] = (m["date"] - m["first_seen"]).dt.days / 365.25
    m["dv_trend"] = m["ldv63"] - m["ldv252"]
    return m[(m["date"] >= "2016-12-01") & (m["date"] <= LAST_DATE)]


def attach_identity(m: pd.DataFrame) -> pd.DataFrame:
    idt = pd.read_parquet(ROOT / "data" / "release" / "identity.parquet")
    idt = idt[idt["scope"].eq("nyse_nasdaq_stock")].copy()
    idt["vf"] = pd.to_datetime(idt["valid_from"])
    idt["vt"] = pd.to_datetime(idt["valid_to"].fillna("2100-01-01"))
    nxt = idt.sort_values("vf").groupby("issuer_id")[["vf", "ticker"]].apply(lambda g: list(zip(g["vf"], g["ticker"])))
    idt["continues"] = [any(t != tk and vt < v <= vt + pd.Timedelta(days=CONTINUE_DAYS) for v, t in nxt.get(i, []))
                        for i, vt, tk in zip(idt["issuer_id"], idt["vt"], idt["ticker"])]
    j = m.merge(idt[["ticker", "vf", "vt", "issuer_id", "exchange_group", "continues", "end_reason"]],
                left_on="symbol", right_on="ticker", how="inner")
    j = j[(j["vf"] <= j["date"]) & (j["date"] <= j["vt"])].drop_duplicates(["symbol", "date"])
    j["id_age"] = (j["date"] - j["vf"]).dt.days / 365.25
    j["nyse"] = j["exchange_group"].eq("NYSE").astype(float)
    return j


def labels(j: pd.DataFrame, d: pd.DataFrame) -> pd.DataFrame:
    within = (j["vt"] > j["date"]) & (j["vt"] <= j["date"] + HORIZON)
    j["exit"] = (within & ~j["continues"] & j["end_reason"].ne("ticker_change")).astype(int)
    ends = j.loc[j["exit"] == 1, ["symbol", "vt"]].drop_duplicates().sort_values("vt")
    closes = d[d["symbol"].isin(set(ends["symbol"]))][["symbol", "date", "close"]].sort_values("date")
    last = pd.merge_asof(ends, closes, left_on="vt", right_on="date", by="symbol", direction="backward")
    final = j[["symbol", "vt"]].merge(last[["symbol", "vt", "close"]].rename(columns={"close": "final_close"}),
                                      on=["symbol", "vt"], how="left")["final_close"].to_numpy()
    j["distress"] = ((j["exit"] == 1) & (final < 1)).astype(int)
    j["naive"] = ((j["last_seen"] > j["date"]) & (j["last_seen"] <= j["date"] + HORIZON)
                  & (j["last_seen"] < pd.Timestamp("2025-12-01"))).astype(int)
    return j


FEATURES = ["lclose", "sub1_63", "vol63", "ldv63", "dv_trend", "ret21", "ret126", "ret252", "dd252",
            "days63", "panel_age", "id_age", "nyse"]


def evaluate(j: pd.DataFrame) -> dict:
    j = j.dropna(subset=FEATURES)
    train = j["date"] <= TRAIN_END
    test = j["date"] >= TEST_START
    out = {"rows_train": int(train.sum()), "rows_test": int(test.sum()), "symbols": int(j["symbol"].nunique())}
    for target in ("exit", "distress", "naive"):
        out[f"base_rate_{target}_test"] = float(j.loc[test, target].mean())
    naive_pos = j[j["naive"] == 1]
    out["naive_positives_that_are_not_exits"] = float(1 - naive_pos["exit"].mean())
    exits = j[j["exit"] == 1]
    out["exits_missed_by_naive"] = float(1 - exits["naive"].mean())
    x_tr, x_te = j.loc[train, FEATURES], j.loc[test, FEATURES]
    for target in ("exit", "distress"):
        y_tr, y_te = j.loc[train, target], j.loc[test, target]
        gbm = LGBMClassifier(n_estimators=400, learning_rate=0.03, num_leaves=31, min_child_samples=200,
                             subsample=0.8, subsample_freq=1, colsample_bytree=0.8, n_jobs=1, random_state=SEED,
                             verbose=-1).fit(x_tr, y_tr)
        p = gbm.predict_proba(x_te)[:, 1]
        logit = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(x_tr, y_tr)
        q = logit.predict_proba(x_te)[:, 1]
        top = p >= np.quantile(p, 0.9)
        out[target] = {"gbm_auc": roc_auc_score(y_te, p), "gbm_pr_auc": average_precision_score(y_te, p),
                       "logit_auc": roc_auc_score(y_te, q), "price_only_auc": roc_auc_score(y_te, -x_te["lclose"]),
                       "top_decile_hit": float(y_te[top].mean()), "base_rate": float(y_te.mean()),
                       "placebo_auc": roc_auc_score(y_te, np.random.default_rng(SEED).permutation(p))}
        naive_model = LGBMClassifier(n_estimators=400, learning_rate=0.03, num_leaves=31, min_child_samples=200,
                                     subsample=0.8, subsample_freq=1, colsample_bytree=0.8, n_jobs=1,
                                     random_state=SEED, verbose=-1).fit(x_tr, j.loc[train, "naive"])
        out[target]["trained_on_naive_auc"] = roc_auc_score(y_te, naive_model.predict_proba(x_te)[:, 1])
        out[target]["importance"] = dict(sorted(zip(FEATURES, gbm.feature_importances_.tolist()), key=lambda t: -t[1]))
    return out


def main() -> None:
    d = daily()
    m = features(d)
    j = labels(attach_identity(m), d)
    j.to_parquet(HERE / "panel_monthly.parquet", index=False)
    res = evaluate(j)
    (HERE / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
