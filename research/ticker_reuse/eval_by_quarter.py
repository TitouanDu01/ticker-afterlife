"""Test of the chosen model, one quarter at a time, the way the ranking is used.

On the site the ranking is read on one day, so each test quarter gets its own ranking: how many
of its 100 best-scored free tickers were taken within three months? The variables and the settings
come from choice.json, written by checks.py from the years before 2023; nothing is tuned here.
Two earlier models are scored next to it, with the settings of results_unicorn.json.

Also computed on the same test: simple rules to beat, 95 % intervals (tickers drawn again for the
AUC, quarters drawn again for the top 100), the difference with the best rule and with the earlier
model on the same draws, right and wrong answers in the lists, predicted against observed chances,
the weight of each group of variables, and pairs of tickers for the small game of the site.

    python research/ticker_reuse/eval_by_quarter.py      -> results_test.json, site/duel.json
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

import experiments as ex
import live
import models_dynamic as md
import models_unicorn as mu
import reasons

HERE = Path(__file__).resolve().parent
DUEL = HERE.parents[1] / "site" / "duel.json"
CHOICE = HERE / "choice.json"
K, SHOWN, DRAWS, BOOT, N_PAIRS = 100, 400, 20, 500, 60
BINS = (0, 0.0025, 0.005, 0.01, 0.02, 1)
FINAL, FIRST, UNICORNS = "Final model", "The ticker and its past", "With unicorns"
FILINGS = "With SEC filings that name the ticker"
KINDS = {"operating_company": "company", "fund": "fund", "spac": "spac"}
REMOVED = [
    {"name": "Reason the last period ended", "why": "one source writes \"delisted\" only for the last owner of a ticker, so the reason depends on what happened to the ticker later"},
    {"name": "Number of tickers taken and freed in the 90 days before, number of IPOs in the year before",
     "why": "some sources are quarterly lists, which put many dates on the same day, and all the tickers of one day have the same counts, so the model could recognise these days"},
    {"name": "Days since the last accounts filed with the SEC", "why": "it also showed which source the date came from"},
]


def hits(q: np.ndarray, y: np.ndarray, p: np.ndarray, rng=None, k: int = K) -> np.ndarray:
    """Tickers taken among the k best scores of each quarter; ties in random order when rng is given."""
    out = []
    for g in np.unique(q):
        yy, pp = y[q == g], p[q == g]
        orders = [np.lexsort((rng.random(len(pp)), -pp)) for _ in range(DRAWS)] if rng is not None else [np.argsort(-pp, kind="stable")]
        out.append(np.mean([yy[o[:k]].sum() for o in orders]))
    return np.array(out)


def line(name: str, q, y, p, rng=None) -> dict:
    return {"name": name, "auc": round(float(roc_auc_score(y, p)), 3), "ap": round(float(average_precision_score(y, p)), 4),
            "top100": round(float(hits(q, y, p, rng).mean()), 2), "top400": round(float(hits(q, y, p, rng, SHOWN).mean()), 2)}


def logistic(d: pd.DataFrame, cols: list[str], fit, val, train, test) -> np.ndarray:
    y = d["y"].to_numpy()
    tried = []
    for c in (0.001, 0.01, 0.1, 1.0):
        _, p = md.fit_predict("logit", {"C": c}, d.loc[fit, cols].fillna(0), y[fit], d.loc[val, cols].fillna(0))
        tried.append((average_precision_score(y[val], p), c))
    return md.fit_predict("logit", {"C": max(tried)[1]}, d.loc[train, cols].fillna(0), y[train], d.loc[test, cols].fillna(0))[1]


def interval(values) -> list[float]:
    return [round(float(v), 4) for v in np.percentile(values, [2.5, 97.5])]


def bootstrap(t: pd.DataFrame, p: np.ndarray, by_quarter: np.ndarray, rng) -> dict:
    """Tickers are drawn with all their quarters, since the rows of one ticker are not independent."""
    y = t["y"].to_numpy()
    codes, names = pd.factorize(t["ticker"])
    auc, ap = [], []
    for _ in range(BOOT):
        w = np.bincount(rng.integers(len(names), size=len(names)), minlength=len(names))[codes]
        keep = w > 0
        auc.append(roc_auc_score(y[keep], p[keep], sample_weight=w[keep]))
        ap.append(average_precision_score(y[keep], p[keep], sample_weight=w[keep]))
    top = [rng.choice(by_quarter, len(by_quarter)).mean() for _ in range(5000)]
    return {"auc_ci": interval(auc), "ap_ci": interval(ap), "top100_ci": interval(top)}


def difference(t: pd.DataFrame, p: np.ndarray, other: np.ndarray, q: np.ndarray, rng) -> dict:
    """Final model minus another score, on the same draws of tickers (AUC) and of quarters (first 100 and 400)."""
    y = t["y"].to_numpy()
    codes, names = pd.factorize(t["ticker"])
    auc = []
    for _ in range(BOOT):
        w = np.bincount(rng.integers(len(names), size=len(names)), minlength=len(names))[codes]
        keep = w > 0
        auc.append(roc_auc_score(y[keep], p[keep], sample_weight=w[keep]) - roc_auc_score(y[keep], other[keep], sample_weight=w[keep]))
    out = {"auc": round(float(roc_auc_score(y, p) - roc_auc_score(y, other)), 3), "auc_ci": interval(auc)}
    for k in (K, SHOWN):
        gap = hits(q, y, p, rng, k) - hits(q, y, other, rng, k)
        out[f"top{k}"] = round(float(gap.mean()), 2)
        out[f"top{k}_ci"] = interval([rng.choice(gap, len(gap)).mean() for _ in range(5000)])
    return out


def by_taker(t: pd.DataFrame, p: np.ndarray) -> dict:
    """AUC for the tickers taken by a company, a fund or a SPAC, each against the tickers that stayed free."""
    kind, stayed = t["next_kind"].map(KINDS).fillna("other").where(t["y"] == 1), (t["y"] == 0).to_numpy()
    return {k: round(float(roc_auc_score((kind == k)[stayed | (kind == k)], p[stayed | (kind == k)])), 3) for k in KINDS.values()}


def calibration(y: np.ndarray, p: np.ndarray) -> list[dict]:
    out = []
    for a, b in zip(BINS, BINS[1:]):
        m = (p >= a) & (p < b)
        if m.sum():
            out.append({"from": a, "to": b, "n": int(m.sum()), "pred": round(float(p[m].mean()), 4), "obs": round(float(y[m].mean()), 4)})
    return out


def pairs(t: pd.DataFrame, p: np.ndarray, rng) -> list[dict]:
    """One ticker taken and one not, same quarter, both drawn at random (not chosen on the score)."""
    t = t.assign(p=p, q=t["landmark_day"].dt.to_period("Q").astype(str))
    t = t[t["ticker"].str.len() <= 4]                       # five letters: often a suffix (new shares, bankruptcy)
    good = t[(t["y"] == 1) & (t["holder_name"].str.len() > 2) & (t["next_name"].str.len() > 2)]
    t = t.assign(freed=pd.to_datetime(t["release_day"]), next_day=pd.to_datetime(t["release_day"]) + pd.to_timedelta(t["days"], unit="D"))
    out = []
    for one in good.sample(min(N_PAIRS, len(good)), random_state=md.SEED).itertuples():
        other = t[(t["q"] == one.q) & (t["y"] == 0) & (t["holder_name"].str.len() > 2) & (t["ticker"] != one.ticker)
                  & (t["freed"] < one.landmark_day) & ~t["next_day"].between(one.landmark_day, one.landmark_day + pd.Timedelta(days=91))]
        other = other.iloc[int(rng.integers(len(other)))]
        won = {"t": one.ticker, "was": one.holder_name, "freed": one.release_day, "p": round(float(one.p), 4)}
        lost = {"t": other["ticker"], "was": other["holder_name"], "freed": other["release_day"], "p": round(float(other["p"]), 4)}
        first = rng.random() < 0.5
        on = pd.Timestamp(one.release_day) + pd.Timedelta(days=int(one.days))
        out.append({"q": f"{one.q[:4]} {one.q[4:]}", "day": str(one.landmark_day.date()), "a": won if first else lost,
                    "b": lost if first else won, "taken": "a" if first else "b", "by": one.next_name, "on": str(on.date())})
    return out


def main() -> None:
    old = json.loads((HERE / "results_unicorn.json").read_text(encoding="utf-8"))["sets"]
    choice = json.loads(CHOICE.read_text(encoding="utf-8"))
    cols = choice["features"]
    d = ex.rows()
    fit, val, train, test = mu.samples(d)
    raw = pd.read_parquet(HERE / "releases_plus.parquet")[["ticker", "release_day", "holder_name", "next_name", "next_kind"]]
    t = d.loc[test, ["ticker", "release_day", "days", "landmark_day", "y", "zipf", "s"]].merge(raw, on=["ticker", "release_day"], how="left")
    yt = t["y"].to_numpy()
    q = t["landmark_day"].dt.to_period("Q").astype(str).to_numpy()
    rng = np.random.default_rng(md.SEED)

    p_of, sets = {}, []
    for name, columns, hp in ((FIRST, mu.BASE, old["static"]["valid"]["hp"]), (UNICORNS, mu.SETS["+unicorns"], old["+unicorns"]["valid"]["hp"]),
                              (FINAL, cols, choice["hp"]), (FILINGS, mu.REFERENCE[FILINGS], old[FILINGS]["valid"]["hp"])):
        model = live.fit(d.loc[train, columns], d.loc[train, "y"], hp)
        p_of[name] = live.predict(model, d.loc[test, columns])
        sets.append({**line(name, q, yt, p_of[name]), "chosen": name == FINAL, "reads_filings": name == FILINGS})
        print(sets[-1], flush=True)
        if name == FINAL:
            why = reasons.families(reasons.contributions(model, d.loc[test, cols]))
    scores = p_of[FINAL]
    linear = logistic(d, cols, fit, val, train, test)
    rule = t["zipf"].to_numpy(float)
    marks = [{"name": "Picked at random", "auc": 0.5, "ap": round(float(yt.mean()), 4), "top100": round(float(K * yt.mean()), 2),
              "top400": round(float(SHOWN * yt.mean()), 2)},
             line("Shortest tickers first", q, yt, -t["ticker"].str.len().to_numpy(float), rng),
             line("Most common in English texts first", q, yt, rule, rng),
             line("Freed most recently first", q, yt, -t["s"].to_numpy(float), rng),
             line("Logistic regression, same variables", q, yt, linear)]
    for m in marks:
        print(m, flush=True)

    per, per400 = hits(q, yt, scores), hits(q, yt, scores, k=SHOWN)
    names, n_q = np.unique(q), len(per)
    quarters = [{"q": f"{g[:4]} {g[4:]}", "hits": int(h), "hits400": int(h4), "reuses": int(yt[q == g].sum())} for g, h, h4 in zip(names, per, per400)]
    taken = t[t["y"] == 1]["next_kind"].map(KINDS).fillna("other").value_counts()
    out = {"set": FINAL, "fit_until": str((mu.TEST_START - pd.Timedelta(days=1)).date()), "test_from": str(mu.TEST_START.date()),
           "test_until": str((mu.TEST_END - pd.Timedelta(days=1)).date()), "n": int(len(yt)), "events": int(yt.sum()),
           "base_rate": round(float(yt.mean()), 4), **{k: v for k, v in line("", q, yt, scores).items() if k != "name"},
           **bootstrap(t, scores, per, rng), "top400_ci": interval([rng.choice(per400, n_q).mean() for _ in range(5000)]),
           "share_found": round(float(per.sum() / yt.sum()), 3), "share_found_400": round(float(per400.sum() / yt.sum()), 3),
           "random_top100": round(float(K * yt.mean()), 2), "random_top400": round(float(SHOWN * yt.mean()), 2),
           "minus_rule": difference(t, scores, rule, q, rng), "minus_before": difference(t, scores, p_of[UNICORNS], q, rng),
           "minus_logistic": difference(t, scores, linear, q, rng), "auc_by_taker": by_taker(t, scores), "auc_by_taker_before": by_taker(t, p_of[UNICORNS]),
           "by_quarter": quarters, "benchmarks": marks, "sets": sets, "calibration": calibration(yt, scores),
           "takers": {k: int(taken.get(k, 0)) for k in ("company", "fund", "spac", "other")}, "families": why, "removed": REMOVED}
    (HERE / "results_test.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    DUEL.write_text(json.dumps({"pairs": pairs(t, scores, rng), "auc": out["auc"]}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k not in ("by_quarter", "sets", "benchmarks", "removed")}, indent=1))


if __name__ == "__main__":
    main()
