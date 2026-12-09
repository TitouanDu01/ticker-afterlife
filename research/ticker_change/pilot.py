"""Pilot: predict that a listed company changes its ticker within the next 12 months.

Unit: an NYSE/NASDAQ stock period (identity table) observed at each year-end 2004-2024.
Label: the period ends within 365 days and the same issuer goes on under another symbol
within 60 days (a pure fifth-letter or class-suffix change does not count).
Features use only what was known at the year-end: the SEC name history up to that day,
the ticker and the issuer's past tickers.
Split: train year-ends 2004-2015, test 2017-2024 (one-year gap). SPACs are reported apart:
their ticker changes at the merger by design.

    python research/ticker_change/pilot.py
"""
from __future__ import annotations

import json
import re
import sys
from bisect import bisect_right
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from wordfreq import zipf_frequency

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife.build import ticker_fits_name  # noqa: E402

CONTINUE_DAYS = 60
SPAC = re.compile(r"\b(ACQUISITION|ACQUISITIONS|SPAC|MERGER CORP|BLANK CHECK)\b", re.I)
TRAIN_LAST, TEST_FIRST, LAST = 2015, 2017, 2024
SEED = 7


def suffix_only(a: str, b: str) -> bool:
    base = lambda t: re.split(r"[.\-/]", t)[0]
    a, b = base(a), base(b)
    return a == b or (abs(len(a) - len(b)) == 1 and (a.startswith(b) or b.startswith(a)))


def name_history() -> dict[str, tuple[list[str], list[str]]]:
    h = pd.read_parquet(ROOT / "data" / "release" / "sec_name_history.parquet").dropna(subset=["from"])
    out = {}
    for cik, g in h.sort_values("from").groupby(h["cik"].astype(str)):
        out[cik] = (g["from"].tolist(), g["name"].tolist())
    return out


def build_panel() -> pd.DataFrame:
    idt = pd.read_parquet(ROOT / "data" / "release" / "identity.parquet")
    idt = idt[idt["scope"].eq("nyse_nasdaq_stock")].copy()
    idt["vt"] = idt["valid_to"].fillna("2100-01-01")
    by_issuer = defaultdict(list)
    for r in idt.itertuples(index=False):
        by_issuer[r.issuer_id].append((r.valid_from, r.vt, r.ticker))
    names = name_history()
    rows = []
    for r in idt.itertuples(index=False):
        own = sorted(by_issuer[r.issuer_id])
        nxt = [t for f, _, t in own if r.vt < f <= str((pd.Timestamp(r.vt) + pd.Timedelta(days=CONTINUE_DAYS)).date())
               and t != r.ticker and not suffix_only(t, r.ticker)] if r.vt < "2100" else []
        change_day = r.vt if nxt else None
        hist = names.get(str(r.cik), ([], []))
        for year in range(max(2004, int(r.valid_from[:4])), LAST + 1):
            t = f"{year}-12-31"
            if not (r.valid_from <= t < r.vt):
                continue
            k = bisect_right(hist[0], t)
            name_now = hist[1][k - 1] if k else r.issuer_name
            renamed = [f for f in hist[0][:k] if f > f"{year - 1}-12-31"]
            prior = [x for x in own if x[1] <= t and x[2] != r.ticker]
            letters = re.sub(r"[^A-Z]", "", r.ticker)
            rows.append({
                "ticker": r.ticker, "issuer": r.issuer_id, "year": year, "name": name_now,
                "label": int(change_day is not None and t < change_day <= f"{year + 1}-12-31"),
                "spac": int(bool(SPAC.search(name_now or ""))),
                "years_on_ticker": (pd.Timestamp(t) - pd.Timestamp(r.valid_from)).days / 365.25,
                "renamed_12m": int(bool(renamed)), "n_names": k,
                "fits_name": int(ticker_fits_name(letters, (name_now or "").upper())) if letters else 0,
                "length": len(letters), "zipf": zipf_frequency(letters.lower(), "en"),
                "nyse": int(r.exchange_group == "NYSE"), "prior_tickers": len(prior),
                "has_suffix": int(len(letters) == 5 or "." in r.ticker),
            })
    return pd.DataFrame(rows)


FEATURES = ["years_on_ticker", "renamed_12m", "n_names", "fits_name", "length", "zipf", "nyse",
            "prior_tickers", "has_suffix", "spac"]


def evaluate(p: pd.DataFrame) -> dict:
    out = {"rows": len(p), "events": int(p["label"].sum()), "base_rate": float(p["label"].mean()),
           "rate_spac": float(p.loc[p.spac == 1, "label"].mean()), "rate_renamed": float(p.loc[p.renamed_12m == 1, "label"].mean()),
           "rate_not_fitting": float(p.loc[p.fits_name == 0, "label"].mean()),
           "rate_renamed_and_not_fitting": float(p.loc[(p.renamed_12m == 1) & (p.fits_name == 0), "label"].mean())}
    for name, sub in (("all", p), ("no_spac", p[p.spac == 0])):
        tr, te = sub[sub.year <= TRAIN_LAST], sub[sub.year >= TEST_FIRST]
        gbm = LGBMClassifier(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=100,
                             n_jobs=1, random_state=SEED, verbose=-1).fit(tr[FEATURES], tr["label"])
        pr = gbm.predict_proba(te[FEATURES])[:, 1]
        lg = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(tr[FEATURES], tr["label"])
        top = pr >= np.quantile(pr, 0.99)
        out[name] = {"n_test": len(te), "events_test": int(te["label"].sum()), "base_rate_test": float(te["label"].mean()),
                     "gbm_auc": roc_auc_score(te["label"], pr), "gbm_pr_auc": average_precision_score(te["label"], pr),
                     "logit_auc": roc_auc_score(te["label"], lg.predict_proba(te[FEATURES])[:, 1]),
                     "renamed_only_auc": roc_auc_score(te["label"], te["renamed_12m"] + 0.5 * (1 - te["fits_name"])),
                     "top1pct_hit": float(te["label"][top].mean()),
                     "placebo_auc": roc_auc_score(te["label"], np.random.default_rng(SEED).permutation(pr)),
                     "importance": dict(sorted(zip(FEATURES, gbm.feature_importances_.tolist()), key=lambda x: -x[1]))}
    return out


def main() -> None:
    p = build_panel()
    p.to_parquet(HERE / "panel.parquet", index=False)
    res = evaluate(p)
    (HERE / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
