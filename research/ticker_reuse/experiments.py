"""What was tried to do better than the first model, compared on five periods before the test.

Two years of validation hold about 400 reuses, too few to tell two close models apart: after a correction of
the tables, the choice of 2021-2022 changed. Here each idea is judged on five periods in a row (2013-14 to
2021-22). For each one the model learns on everything older, with the three months of the target purged.

Rule: an idea is kept when it raises, on average over the five periods,
- the AUC inside each quarter (a ticker taken against one not taken, on the same day),
- and the number of tickers taken among the first 400 of each quarter, the length of the list on the site;
and when the AUC is higher in at least four periods out of five.

This is the third version of the rule. The first one was the average precision divided by the share of tickers taken (the
"lift", still printed): with 131 reuses in 2015-16, one lucky ticker in first place moved it from 3.1 to 5.9. The second
one only asked for the two averages, and let ideas pass on a difference of 0.002. The part on the first 400 is still
noisy, since they hold only about five tickers taken per quarter: "taste", the neighbours and the unicorns were refused in
one training and let in by the next one, after a correction of the data. The rule itself was not changed a fourth time.
The unicorns were in the version before this one, chosen on 2021-2022. They are judged here like the others.
The years from 2023 on are dropped before anything is trained or scored here. They are not new either: older versions of the model were scored on them.

    python research/ticker_reuse/experiments.py variables      which groups of variables help
    python research/ticker_reuse/experiments.py techniques     other models, targets and samples, on the variables kept
    python research/ticker_reuse/experiments.py steps          the kept groups added one after the other
    python research/ticker_reuse/experiments.py blend          mean of the ranks of several models
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import average_precision_score, roc_auc_score

import adoption_features as af
import matchmaker as mm
import models_dynamic as md
import models_private as mp
import models_v3 as v3
import private_fit as pf
import unicorn_fit as uf

HERE = Path(__file__).resolve().parent
OUT, OOF = HERE / "results_experiments.json", HERE / "experiments_oof.parquet"
MEASURES = ("auc", "top400", "top100", "lift")
FOLDS = [(f"{a}-01-01", f"{a + 2}-01-01") for a in (2013, 2015, 2017, 2019, 2021)]
LAST_DAY = pd.Timestamp("2022-10-01")               # whole quarters only: three months later is still before 2023
BASE = md.SETS["static"]
GROUPS = {"unicorns": uf.FEATURES, "Form D": pf.FEATURES, **af.GROUPS, "names of new companies": mm.FEATURES, "names of new funds": mm.FUND_FEATURES}
FIRST = "First model: the ticker and its past"
SETS = {FIRST: BASE,
        **{f"+ {g}": BASE + cols for g, cols in GROUPS.items()}}
XGB = {"max_depth": 4, "eta": 0.03, "subsample": 0.8, "colsample_bytree": 0.5, "min_child_weight": 5, "lambda": 1.0, "rounds": 300}
SEED, TOP, SHOWN, SEEDS = md.SEED, 100, 400, 3                                  # each model is the mean of three seeds
DEVICE = os.environ.get("XGB_DEVICE", "cpu")                           # cuda: four times faster, scores almost equal


# ---------- data ----------

def same_rows(d: pd.DataFrame, name: str) -> pd.DataFrame:
    """The variables that another script computed for the rows of `d`. Stops if they were made for other rows."""
    x = pd.read_parquet(HERE / name)
    keys = ["ticker", "landmark_day"]
    if len(x) != len(d) or not all((x[k].to_numpy() == d[k].to_numpy()).all() for k in keys):
        raise SystemExit(f"{name} was not made from the present dynamic_rows.parquet: run steps 7 and 8 again")
    return x.drop(columns=keys)


def rows() -> pd.DataFrame:
    """The quarterly rows with every variable, the 12-month target and the kind of the new holder."""
    d = mp.rows_with_private()
    d = pd.concat([d, uf.compute(d, "landmark_day"), same_rows(d, "adoption_rows.parquet"), same_rows(d, "match_rows.parquet")], axis=1)
    raw = pd.read_parquet(HERE / "releases_plus.parquet")[["ticker", "release_day", "reused", "next_kind"]].drop_duplicates(["ticker", "release_day"])
    more = d[["ticker", "release_day"]].merge(raw, on=["ticker", "release_day"], how="left")
    if more["reused"].isna().any():
        raise SystemExit("dynamic_rows.parquet was not made from the present releases_plus.parquet: run step 4 and the next ones again")
    d["y12"] = (more["reused"].to_numpy(bool) & (d["days"] <= d["s"] + 365).to_numpy()).astype(int)
    d["y_fund"] = (d["y"].eq(1).to_numpy() & more["next_kind"].eq("fund").to_numpy()).astype(int)
    d["q"] = d["landmark_day"].dt.to_period("Q").astype(str)
    d = d[~d.pop("units_trade").to_numpy(bool)].reset_index(drop=True)           # a SPAC already holds these: see make_dataset.units_trade
    number = d.select_dtypes("float64").columns
    d[number] = d[number].astype("float32")
    return d


def fold_masks(d: pd.DataFrame, target_days: int = md.HORIZON):
    for a, b in FOLDS:
        a, b = pd.Timestamp(a), pd.Timestamp(b)
        train = (d["landmark_day"] + pd.Timedelta(days=target_days) < a).to_numpy()
        yield str(a.year), train, ((d["landmark_day"] >= a) & (d["landmark_day"] < b)).to_numpy()


# ---------- scores ----------

def by_quarter(q: np.ndarray, y: np.ndarray, p: np.ndarray) -> dict:
    """Inside each quarter, as the ranking is used: AUC (weighted by the reuses), reuses in the first 100 and 400."""
    auc, n, first, shown = 0.0, 0, [], []
    for k in np.unique(q):
        m = q == k
        ranked = y[m][np.argsort(-p[m], kind="stable")]
        first.append(ranked[:TOP].sum())
        shown.append(ranked[:SHOWN].sum())
        if 0 < y[m].sum() < m.sum():
            auc, n = auc + roc_auc_score(y[m], p[m]) * y[m].sum(), n + y[m].sum()
    return {"auc": round(auc / max(n, 1), 4), "top400": round(float(np.mean(shown)), 2), "top100": round(float(np.mean(first)), 2)}


def judge(d: pd.DataFrame, name: str, predict, oof: dict, note: str = "") -> dict:
    """`predict(train, val)` gives a score for the validation rows. One line per idea."""
    t0, folds = time.time(), {}
    store = np.full(len(d), np.nan, dtype=np.float32)
    for year, train, val in fold_masks(d):
        p = np.asarray(predict(train, val), dtype=float)
        y = d.loc[val, "y"].to_numpy()
        folds[year] = {**by_quarter(d.loc[val, "q"].to_numpy(), y, p), "lift": round(average_precision_score(y, p) / y.mean(), 2)}
        store[val] = pd.Series(p).rank(pct=True)
    oof[name] = store
    row = {"name": name, **{k: round(float(np.mean([f[k] for f in folds.values()])), 3) for k in MEASURES},
           "folds": folds, "seconds": round(time.time() - t0), "note": note}
    print(f"{name:52s} AUC {row['auc']:.4f}  top400 {row['top400']:.2f}  top100 {row['top100']:.2f}  lift {row['lift']:.2f}  | "
          + " ".join(f"{f['auc']:.3f}" for f in folds.values()) + f"  ({row['seconds']} s)", flush=True)
    return row


# ---------- models ----------

def boosted(d, cols, hp=XGB, target="y", target_days=md.HORIZON, weight=None, since=None):
    """Gradient-boosted trees. Options: another target, weights, or only the last years of the past."""
    x, y = d[cols].to_numpy(np.float32), d[target].to_numpy()

    def predict(train, val):
        first = d.loc[val, "landmark_day"].min()
        t = train & (d["landmark_day"] + pd.Timedelta(days=target_days) < first).to_numpy()
        if since:
            t &= (d["landmark_day"] >= first - pd.DateOffset(years=since)).to_numpy()
        w = weight(d.loc[t, "landmark_day"], first) if weight else None
        params = {"objective": "binary:logistic", "nthread": 8, "device": DEVICE, **{k: v for k, v in hp.items() if k != "rounds"}}
        past, new = xgb.DMatrix(x[t], label=y[t], weight=w), xgb.DMatrix(x[val])
        return np.mean([xgb.train({**params, "seed": SEED + s}, past, hp["rounds"]).predict(new) for s in range(SEEDS)], axis=0)
    return predict


def ranked(d, cols):
    """The trees learn to put the reuses of a quarter in its first 100 lines, not to give a chance."""
    x, y, q = d[cols].to_numpy(np.float32), d["y"].to_numpy(), d["q"].to_numpy()

    def predict(train, val):
        ix = np.flatnonzero(train)
        ix = ix[np.argsort(q[ix], kind="stable")]
        m = xgb.DMatrix(x[ix], label=y[ix], qid=pd.factorize(q[ix])[0])
        params = {"objective": "rank:ndcg", "lambdarank_pair_method": "topk", "lambdarank_num_pair_per_sample": TOP, "nthread": 8, "device": DEVICE,
                  **{k: v for k, v in XGB.items() if k != "rounds"}}
        new = xgb.DMatrix(x[val])
        return np.mean([xgb.train({**params, "seed": SEED + s}, m, XGB["rounds"]).predict(new) for s in range(SEEDS)], axis=0)
    return predict


def two_heads(d, cols):
    """One model for the tickers taken by funds, one for those taken by companies. The two chances are added."""
    d["y_company"] = d["y"] - d["y_fund"]
    fund, company = boosted(d, cols, target="y_fund"), boosted(d, cols, target="y_company")
    return lambda train, val: fund(train, val) + company(train, val)


def sk(d, cols, make, keep_free=0.15):
    """scikit-learn models: all the reuses and a part of the free tickers, for the memory."""
    y = d["y"].to_numpy()

    def predict(train, val):
        rng = np.random.default_rng(SEED)
        t = train & ((y == 1) | (rng.random(len(d)) < keep_free))
        return make().fit(d.loc[t, cols].fillna(-1).to_numpy(np.float32), y[t]).predict_proba(d.loc[val, cols].fillna(-1).to_numpy(np.float32))[:, 1]
    return predict


def logistic(d, cols):
    y = d["y"].to_numpy()

    def predict(train, val):
        return md.fit_predict("logit", {"C": 0.01}, d.loc[train, cols].fillna(0), y[train], d.loc[val, cols].fillna(0))[1]
    return predict


def light(d, cols):
    import lightgbm as lgb
    x, y = d[cols].to_numpy(np.float32), d["y"].to_numpy()

    def predict(train, val):
        m = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=100, subsample=0.8, subsample_freq=1,
                               colsample_bytree=0.5, random_state=SEED, n_jobs=10, verbose=-1)
        return m.fit(x[train], y[train]).booster_.predict(x[val])
    return predict


def network(d, cols, epochs=6, seeds=3):
    """Small neural network: reads the letters one by one (embeddings and a convolution) next to the other variables."""
    import torch
    from torch import nn
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    letters = torch.tensor(af.codes(d["ticker"].tolist()).astype(np.int64) + 1)
    x, y = d[cols].fillna(0).to_numpy(np.float32), d["y"].to_numpy(np.float32)

    class Net(nn.Module):
        def __init__(self, n):
            super().__init__()
            self.emb = nn.Embedding(27, 12, padding_idx=0)
            self.conv = nn.Conv1d(12, 32, 2)
            self.head = nn.Sequential(nn.Linear(32 * 4 + n, 64), nn.ReLU(), nn.Dropout(0.3), nn.Linear(64, 1))

        def forward(self, c, z):
            h = torch.relu(self.conv(self.emb(c).transpose(1, 2))).flatten(1)
            return self.head(torch.cat([h, z], 1)).squeeze(1)

    def predict(train, val):
        lo, hi = np.quantile(x[train], [0.01, 0.99], axis=0)
        z = np.clip(x, lo, np.maximum(hi, lo + 1e-6))
        z = torch.tensor(((z - z[train].mean(0)) / (z[train].std(0) + 1e-6)).astype(np.float32))
        t, v, total = np.flatnonzero(train), np.flatnonzero(val), 0
        for s in range(seeds):
            torch.manual_seed(SEED + s)
            net = Net(x.shape[1]).to(dev)
            opt = torch.optim.AdamW(net.parameters(), lr=2e-3, weight_decay=1e-2)
            rng = np.random.default_rng(SEED + s)
            for _ in range(epochs):
                net.train()
                for b in np.array_split(rng.permutation(t), max(len(t) // 4096, 1)):
                    loss = nn.functional.binary_cross_entropy_with_logits(net(letters[b].to(dev), z[b].to(dev)), torch.tensor(y[b]).to(dev))
                    opt.zero_grad()
                    loss.backward()
                    opt.step()
            net.eval()
            with torch.no_grad():
                total = total + np.concatenate([torch.sigmoid(net(letters[b].to(dev), z[b].to(dev))).cpu().numpy() for b in np.array_split(v, 20)])
        return total / seeds
    return predict


# ---------- runs ----------

def load() -> dict:
    rule = {"rule": __doc__.split("Rule: ")[1].split("\n\n")[0].replace("\n", " "), "folds": [a[:4] for a, _ in FOLDS]}
    return {**(json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"variables": [], "techniques": [], "steps": [], "blend": []}), **rule}


def save(part: str, lines: list[dict], oof: dict, d: pd.DataFrame) -> None:
    res = load()
    res[part] = lines
    OUT.write_text(json.dumps(res, indent=1), encoding="utf-8")
    old = pd.read_parquet(OOF) if OOF.exists() else pd.DataFrame(index=range(len(d)))
    old = old if len(old) == len(d) else pd.DataFrame(index=range(len(d)))
    pd.concat([old.drop(columns=[c for c in oof if c in old]), pd.DataFrame(oof)], axis=1).to_parquet(OOF)


def passes(line: dict, against: dict) -> bool:
    wins = sum(line["folds"][k]["auc"] > against["folds"][k]["auc"] for k in line["folds"])
    return line["auc"] > against["auc"] and line["top400"] > against["top400"] and wins >= 4


def kept(lines: list[dict]) -> list[str]:
    by = {x["name"]: x for x in lines}
    return [g for g in GROUPS if passes(by[f"+ {g}"], lines[0])]


def variables(d: pd.DataFrame) -> None:
    lines, oof = [], {}
    for name, cols in SETS.items():
        lines.append(judge(d, name, boosted(d, cols), oof))
    groups = kept(lines)
    lines.append(judge(d, "All the groups that passed alone", boosted(d, BASE + [c for g in groups for c in GROUPS[g]]), oof, note=", ".join(groups)))
    lines.append(judge(d, "All the groups", boosted(d, BASE + [c for cols in GROUPS.values() for c in cols]), oof))
    save("variables", lines, oof, d)


def chosen_columns(res: dict) -> list[str]:
    groups = next(x["note"] for x in res["variables"] if x["name"] == "All the groups that passed alone")
    return BASE + [c for g in groups.split(", ") if g for c in GROUPS[g]]


def techniques(d: pd.DataFrame) -> None:
    from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
    cols = chosen_columns(load())
    forest = dict(n_estimators=300, min_samples_leaf=20, max_features="sqrt", n_jobs=10, random_state=SEED)
    recent = lambda day, now: np.exp(-(now - day).dt.days.to_numpy() / (365.25 * 5))
    runs = {
        "Boosted trees (XGBoost)": lambda: boosted(d, cols),
        "Logistic regression": lambda: logistic(d, cols),
        "Random forest": lambda: sk(d, cols, lambda: RandomForestClassifier(**forest)),
        "Extra trees": lambda: sk(d, cols, lambda: ExtraTreesClassifier(**forest)),
        "Boosted trees (LightGBM)": lambda: light(d, cols),
        "Neural network that reads the letters": lambda: network(d, cols),
        "Trained to rank the first 100": lambda: ranked(d, cols),
        "Trained on 12 months instead of 3": lambda: boosted(d, cols, target="y12", target_days=365),
        "Recent years count more": lambda: boosted(d, cols, weight=recent),
        "Only the last 8 years": lambda: boosted(d, cols, since=8),
        "One model for funds, one for companies": lambda: two_heads(d, cols),
        "Deeper trees": lambda: boosted(d, cols, {**XGB, "max_depth": 7, "min_child_weight": 20, "colsample_bytree": 0.3, "lambda": 10.0}),
        "Smaller trees": lambda: boosted(d, cols, {**XGB, "max_depth": 2, "rounds": 600}),
    }
    lines, oof = [], {}
    for name, make in runs.items():
        lines.append(judge(d, name, make(), oof))
        save("techniques", lines, oof, d)


def steps(d: pd.DataFrame) -> None:
    """The score after each group, the most useful one first."""
    res = load()
    by, cols = {x["name"]: x for x in res["variables"]}, list(BASE)
    first = next(iter(by.values()))
    lines, oof = [{**first, "note": ""}], {}
    for g in sorted(kept(res["variables"]), key=lambda g: -by[f"+ {g}"]["auc"]):
        cols += GROUPS[g]
        lines.append(judge(d, f"then {g}", boosted(d, cols), oof))
    save("steps", lines, {}, d)


def blend(d: pd.DataFrame) -> None:
    """Mean of ranks: every technique together, then the ones that beat plain boosted trees or come next to them."""
    lines, oof, past = [], {}, pd.read_parquet(OOF)
    ranking = sorted(load()["techniques"], key=lambda x: -x["auc"])
    for name, members in {"Mean of the ranks, best 3": ranking[:3], "Mean of the ranks, best 5": ranking[:5], "Mean of the ranks, all": ranking}.items():
        p = past[[m["name"] for m in members]].mean(axis=1).to_numpy()
        lines.append(judge(d, name, lambda train, val, p=p: p[val], oof, note=", ".join(m["name"] for m in members)))
    save("blend", lines, oof, d)


def main() -> None:
    d = rows()
    d = d[d["landmark_day"] < LAST_DAY].reset_index(drop=True)      # the test years are dropped here
    for part in sys.argv[1:] or ["variables", "techniques", "steps", "blend"]:
        {"variables": variables, "techniques": techniques, "steps": steps, "blend": blend}[part](d)


if __name__ == "__main__":
    main()
