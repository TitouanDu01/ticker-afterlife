"""Checks on the chosen variables, on the five periods before 2023.

- grid: depth of the trees against learning rate. The setting kept is the centre of the best region, not the best cell;
- curve: AUC on the training rows and on the next period when trees are added;
- history: does it help to learn from more years?
- seeds: spread between ten runs that differ only by their random numbers;
- placebo: the answers are shuffled inside each quarter, the AUC must fall back to 0.5;
- old_names: each company about to list gets the name of another one, seen two to three years before. What is left of the
  gain comes from tickers that are easy to make from any name, not from reading the right names;
- filed: is the gain on the tickers whose taker had already sent its first report? It should be there and nowhere else;
- groups: each group of variables is shuffled inside each quarter, how much does the AUC lose?
- overfitting: how often is the best idea of one half of the quarters below the median on the other half?
- list_size: how many guesses are needed to hold the right ticker eight times out of ten, when the name can give it?

    python research/ticker_reuse/checks.py                 -> results_checks.json, choice.json
    python research/ticker_reuse/checks.py names           only old_names and filed (they need the full tables)
"""
from __future__ import annotations

import json
import sys
from itertools import combinations

import numpy as np
import pandas as pd
import xgboost as xgb

import experiments as ex
import matchmaker as mm

OUT, CHOICE = ex.HERE / "results_checks.json", ex.HERE / "choice.json"
DEPTHS, ETAS, WORK = (2, 3, 4, 5, 7), (0.01, 0.02, 0.03, 0.05, 0.1), 9.0       # trees x learning rate stays equal to 9
CURVE = (25, 50, 100, 200, 300, 450, 700, 1000)
YEARS = (3, 5, 8, 12)
RUNS, BLOCKS, COVER, DRAWS = 20, 8, 0.8, 3


class Bench:
    """The five periods, with their matrices kept in memory between runs."""

    def __init__(self, d: pd.DataFrame, cols: list[str]):
        self.d, self.cols = d, cols
        self.x, self.y = d[cols].to_numpy(np.float32), d["y"].to_numpy()
        self.q = d["q"].to_numpy()
        self.folds = list(ex.fold_masks(d))

    def matrix(self, m, y=None) -> xgb.DMatrix:
        return xgb.DMatrix(self.x[m], label=(self.y if y is None else y)[m])

    def fit(self, train: xgb.DMatrix, hp: dict, seed: int = ex.SEED) -> xgb.Booster:
        params = {"objective": "binary:logistic", "seed": seed, "nthread": 8, "device": ex.DEVICE, **{k: v for k, v in hp.items() if k != "rounds"}}
        return xgb.train(params, train, hp["rounds"])

    def auc(self, m, p) -> float:
        return ex.by_quarter(self.q[m], self.y[m], p)["auc"]


def grid(b: Bench) -> dict:
    cells = {(depth, eta): [] for depth in DEPTHS for eta in ETAS}
    for _, train, val in b.folds:
        t, v = b.matrix(train), b.matrix(val)
        for depth, eta in cells:
            hp = {**ex.XGB, "max_depth": depth, "eta": eta, "rounds": round(WORK / eta)}
            cells[depth, eta].append(b.auc(val, b.fit(t, hp).predict(v)))
    table = np.array([[np.mean(cells[a, e]) for e in ETAS] for a in DEPTHS])
    around = np.array([[table[max(i - 1, 0):i + 2, max(j - 1, 0):j + 2].mean() for j in range(len(ETAS))] for i in range(len(DEPTHS))])
    i, j = np.unravel_index(around[1:-1, 1:-1].argmax(), around[1:-1, 1:-1].shape)           # never on the border
    return {"depths": DEPTHS, "etas": ETAS, "auc": table.round(4).tolist(), "chosen": [DEPTHS[i + 1], ETAS[j + 1]]}


def curve(b: Bench, hp: dict) -> list[dict]:
    out = {n: ([], []) for n in CURVE}
    for _, train, val in b.folds:
        t, v = b.matrix(train), b.matrix(val)
        booster = b.fit(t, {**hp, "rounds": max(CURVE)})
        for n in CURVE:
            out[n][0].append(b.auc(train, booster.predict(t, iteration_range=(0, n))))
            out[n][1].append(b.auc(val, booster.predict(v, iteration_range=(0, n))))
    return [{"trees": n, "train": round(float(np.mean(a)), 4), "next": round(float(np.mean(c)), 4)} for n, (a, c) in out.items()]


def history(b: Bench, hp: dict) -> list[dict]:
    out = []
    for years in (*YEARS, None):
        got = []
        for _, train, val in b.folds:
            start = b.d.loc[val, "landmark_day"].min()
            m = train & (b.d["landmark_day"] >= start - pd.DateOffset(years=years)).to_numpy() if years else train
            got.append(b.auc(val, b.fit(b.matrix(m), hp).predict(b.matrix(val))))
        out.append({"years": years or "all", "auc": round(float(np.mean(got)), 4)})
    return out


def seeds_and_placebo(b: Bench, hp: dict) -> dict:
    rng = np.random.default_rng(ex.SEED)
    real, fake = np.zeros((10, len(b.folds))), np.zeros((RUNS, len(b.folds)))
    for k, (_, train, val) in enumerate(b.folds):
        t, v = b.matrix(train), b.matrix(val)
        for s in range(len(real)):
            real[s, k] = b.auc(val, b.fit(t, hp, seed=s).predict(v))
        group = pd.Series(b.y[train]).groupby(b.q[train])
        for r in range(RUNS):
            t.set_label(group.transform(rng.permutation).to_numpy())
            fake[r, k] = b.auc(val, b.fit(t, hp, seed=r).predict(v))
    return {"seeds": real.mean(1).round(4).tolist(), "placebo": fake.mean(1).round(4).tolist()}


def group_weights(b: Bench, hp: dict, groups: dict[str, list[str]], repeats: int = 10) -> list[dict]:
    rng = np.random.default_rng(ex.SEED)
    loss = {g: np.zeros((repeats, len(b.folds))) for g in groups}
    for k, (_, train, val) in enumerate(b.folds):
        booster, x, ix = b.fit(b.matrix(train), hp), b.x[val], pd.Series(np.arange(val.sum())).groupby(b.q[val])
        base = b.auc(val, booster.predict(xgb.DMatrix(x)))
        for r in range(repeats):
            order = ix.transform(rng.permutation).to_numpy()                 # one order for the whole group: its variables stay together
            for g, cols in groups.items():
                at = [b.cols.index(c) for c in cols if c in b.cols]
                z = x.copy()
                z[:, at] = x[order][:, at]
                loss[g][r, k] = base - b.auc(val, booster.predict(xgb.DMatrix(z)))
    return sorted(({"group": g, "loss": round(float(v.mean()), 4), "sd": round(float(v.mean(1).std()), 4)} for g, v in loss.items()), key=lambda r: -r["loss"])


def overfitting(d: pd.DataFrame) -> dict:
    """Probability of backtest overfitting (Bailey, Borwein, Lopez de Prado and Zhu): 8 blocks of quarters, 70 ways to cut them in two."""
    res = ex.load()
    twin = "All the groups that passed alone"                              # the same model as the first technique
    oof = pd.read_parquet(ex.OOF)[[x["name"] for part in ("variables", "techniques", "blend") for x in res[part] if x["name"] != twin]]
    seen = oof.notna().all(axis=1).to_numpy()
    q, y = d["q"].to_numpy()[seen], d["y"].to_numpy()[seen]
    names, quarters = list(oof), np.unique(q)
    auc = np.array([[ex.by_quarter(q[q == k], y[q == k], oof[n].to_numpy()[seen][q == k])["auc"] for n in names] for k in quarters])
    blocks = np.array_split(np.arange(len(quarters)), BLOCKS)
    below, places = 0, []
    for half in combinations(range(BLOCKS), BLOCKS // 2):
        a = np.concatenate([blocks[i] for i in half])
        c = np.setdiff1d(np.arange(len(quarters)), a)
        other = auc[c].mean(0)
        place = (other < other[auc[a].mean(0).argmax()]).mean()
        places.append(place)
        below += place < 0.5
    cor = oof[seen].corr(method="spearman")
    return {"ideas": len(names), "cuts": len(places), "below_median": round(below / len(places), 3), "median_place": round(float(np.median(places)), 3),
            "names": names, "correlation": cor.round(2).to_numpy().tolist()}


def list_size() -> dict:
    """Conformal reading of the name model: k is set on the newcomers whose year is over, its coverage is measured on the next ones."""
    s = pd.read_parquet(mm.PAIRS)
    s = s[s["kind"].eq("company") & s["day"].dt.year.eq(s["year"] - 1) & (s["day"] < "2022-01-01")].copy()
    s["place"] = s.groupby("key")["p"].rank(ascending=False, method="first")
    t = s[s["taken"]].assign(on=lambda x: x["day"].dt.year)
    out = []
    for year in range(2013, int(t["on"].max()) + 1):
        past, now = t.loc[t["on"] < year - 1, "place"].sort_values().to_numpy(), t.loc[t["on"] == year, "place"]
        if len(now) >= 10:
            k = past[min(int(np.ceil((len(past) + 1) * COVER)) - 1, len(past) - 1)]
            out.append({"year": year, "k": int(k), "covered": round(float((now <= k).mean()), 3), "n": int(len(now))})
    n = sum(r["n"] for r in out)
    return {"target": COVER, "years": out, "covered": round(sum(r["covered"] * r["n"] for r in out) / n, 3)}


def old_names(b: Bench, hp: dict) -> dict:
    """The gain of the name model with the right names, and with names of newcomers of two or three years before."""
    rng = np.random.default_rng(ex.SEED)
    new, spells = mm.newcomers(), mm.free_spells()
    listed = mm.listings(new)
    day, rows = new["day"].to_numpy(), b.d[["ticker", "landmark_day"]]
    lo, hi = np.searchsorted(day, day - np.timedelta64(3 * 365, "D")), np.searchsorted(day, day - np.timedelta64(2 * 365, "D"))
    real = mm.add_outcome(mm.pairs(new, spells), listed)
    models, clock = mm.models_by_year(real)

    def gain(x: pd.DataFrame) -> float:
        full = Bench(pd.concat([b.d[ex.BASE + ["y", "q", "landmark_day"]], x.set_index(b.d.index)], axis=1), ex.BASE + mm.FEATURES)
        return float(np.mean([full.auc(v, full.fit(full.matrix(t), hp).predict(full.matrix(v))) for _, t, v in full.folds]))

    base = Bench(b.d, ex.BASE)
    out = {"without": float(np.mean([base.auc(v, base.fit(base.matrix(t), hp).predict(base.matrix(v))) for _, t, v in base.folds])),
           "right_names": gain(mm.on_day(rows, mm.score(real, models), clock)), "old_names": []}
    for _ in range(DRAWS):
        other = np.where(hi > lo, lo + rng.integers(0, np.maximum(hi - lo, 1)), np.arange(len(new)))
        fake = mm.add_outcome(mm.pairs(new.assign(name=new["name"].to_numpy()[other]), spells), listed)
        out["old_names"].append(gain(mm.on_day(rows, mm.score(fake, models), clock)))
    return {k: np.round(v, 4).tolist() for k, v in out.items()}


def filed(b: Bench) -> list[dict]:
    """AUC of the first model and of the final variables, for the tickers whose taker had, or had not, sent a first report."""
    oof = pd.read_parquet(ex.OOF)
    new = mm.newcomers()
    new, listed = new[["key", "day"]], mm.listings(new)
    k = b.d.loc[b.d["y"].eq(1), ["ticker", "landmark_day", "window_end"]].reset_index()
    m = k.merge(listed, on="ticker")
    m = m[(m["start"] > m["landmark_day"]) & (m["start"] <= m["window_end"])].merge(new, on="key")
    before = set(m.loc[(m["day"] <= m["landmark_day"]) & (m["day"] > m["landmark_day"] - pd.Timedelta(days=mm.WAIT)), "index"])
    later = set(m.loc[m["day"] > m["landmark_day"], "index"])
    y, seen, out = b.y == 1, oof.notna().all(axis=1).to_numpy(), []
    taken = np.flatnonzero(y & seen)
    for name, chosen in (("first report already sent", [i for i in taken if i in before]), ("first report sent later", [i for i in taken if i in later and i not in before]),
                         ("funds, and companies already known", [i for i in taken if i not in before and i not in later])):
        keep = seen & ~y
        keep[chosen] = True
        out.append({"taker": name, "n": len(chosen), **{label: ex.by_quarter(b.q[keep], b.y[keep], oof[column].to_numpy()[keep])["auc"]
                                                        for label, column in (("first", ex.FIRST), ("final", "Boosted trees (XGBoost)"))}})
    return out


def main() -> None:
    """Without the full tables (git does not keep them) `list_size` is skipped and its last result stays in the file."""
    d = ex.rows()
    d = d[d["landmark_day"] < ex.LAST_DAY].reset_index(drop=True)
    res = ex.load()
    cols = ex.chosen_columns(res)
    only_names = sys.argv[1:] == ["names"]
    b, out = Bench(d, cols), json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}

    def done(name, value):
        out[name] = value
        OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
        print(name, json.dumps(value)[:400], flush=True)

    if only_names:
        done("filed", filed(b))
        done("old_names", old_names(b, json.loads(CHOICE.read_text(encoding="utf-8"))["hp"]))
        return
    done("grid", grid(b))
    depth, eta = out["grid"]["chosen"]
    hp = {**ex.XGB, "max_depth": depth, "eta": eta, "rounds": round(WORK / eta)}
    CHOICE.write_text(json.dumps({"hp": hp, "features": cols}, indent=1), encoding="utf-8")
    done("curve", curve(b, hp))
    done("history", history(b, hp))
    done("seeds", seeds_and_placebo(b, hp))
    import reasons
    families = {}
    for g, members in reasons.GROUPS.items():
        families.setdefault(reasons.FAMILY[g], []).extend(members)
    done("groups", group_weights(b, hp, {g: c for g, c in families.items() if set(c) & set(cols)}))
    done("overfitting", overfitting(d))
    if mm.PAIRS.exists():
        done("list_size", list_size())


if __name__ == "__main__":
    sys.exit(main())
