"""Daily watchlist for the site: which free tickers are likely to be taken again soon?

Reads the frozen model of research/ticker_reuse/predict_now.py (watch/) and scores every
symbol still free, as of today. The model does not read SEC filings that name the symbol.
Only the time-moving variables are recomputed each day: years since the symbol was freed, and
the big private companies whose name fits it on that day (unicorns from the Wikipedia list,
companies raising money on SEC Form D). Symbols that a new company has taken since the freeze leave the list and go to a
"taken since" table, with the score the model gave them the day before.

Output: site/watchlist.json (read by site/index.html).

    python scripts/build_watchlist.py            (after build_ml_export.py when the data is fresh)
"""
from __future__ import annotations

import json
import re
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb

ROOT = Path(__file__).resolve().parents[1]
WATCH = ROOT / "research" / "ticker_reuse" / "watch"
RESULTS = ROOT / "research" / "ticker_reuse" / "results_unicorn.json"
RESEARCH = ROOT / "research" / "ticker_reuse"
UNICORNS = RESEARCH / "unicorns.parquet"
N_UNICORNS = 120
PERIODS = ROOT / "data" / "public" / "ml" / "stock_periods.parquet"
SITE_DATA = ROOT / "site" / "data.json"
OUT = ROOT / "site" / "watchlist.json"
TOP = 400
FORM_D = WATCH / "form_d.parquet"          # copy of research/ticker_reuse/form_d.parquet (SEC Form D)
BIG = 100e6
N_PRIVATE = 80
# shown list only: insurers' separate accounts, bank and finance vehicles, LLCs rarely list as such
NOT_LISTABLE = {"Insurance", "Investing", "Pooled Investment Fund", "Other Banking and Financial Services",
                "Commercial Banking", "REITS and Finance", "Commercial", "Residential", "Other Real Estate"}
NOT_A_COMPANY = re.compile(r"\b(ACCOUNT|INSURANCE|L\.?L\.?C|LLP|FUNDING|HOLDCO|PARENT|TOPCO|BIDCO|MIDCO)\b", re.I)


def load_periods() -> pd.DataFrame:
    """Stock periods from the fresh export, or from the committed site data when the export is absent."""
    if PERIODS.exists():
        p = pd.read_parquet(PERIODS, columns=["ticker", "issuer_name", "valid_from"])
        return p.rename(columns={"issuer_name": "name"})
    d = json.loads(SITE_DATA.read_text(encoding="utf-8"))
    p = pd.DataFrame(d["rows"], columns=d["cols"])[["ticker", "name", "from"]]
    return p.rename(columns={"from": "valid_from"})


def research_modules():
    import sys
    sys.path.insert(0, str(RESEARCH))
    import private_fit as pf
    import unicorn_fit as uf
    return pf, uf


def features(free: pd.DataFrame, day: pd.Timestamp, prep: dict, u_table=None) -> pd.DataFrame:
    """Model inputs on `day`: static features, years free, fitting unicorns and Form D companies."""
    pf, uf = research_modules()
    x = free.copy().reset_index(drop=True)
    x["years_free"] = (day - pd.to_datetime(x["release_day"])).dt.days / 365.25
    x["day"] = day
    need = set(prep["features"])
    if need & set(uf.FEATURES):
        x = pd.concat([x, uf.compute(x, "day", u_table)], axis=1)
    if need & set(pf.FEATURES):
        f = pf.compute(x[["ticker", "day", "holder_cik"]], "day", "holder_cik")
        x = pd.concat([x, f.reset_index(drop=True)], axis=1)
    return x


def score(free: pd.DataFrame, day: pd.Timestamp, booster, prep: dict, u_table=None) -> np.ndarray:
    x = features(free, day, prep, u_table)[prep["features"]]
    for c in prep["cont"]:
        x[c] = x[c].clip(prep["lo"][c], prep["hi"][c])
    return booster.predict(xgb.DMatrix(x))


def km_odds(free: pd.DataFrame, day: pd.Timestamp, km: dict) -> pd.DataFrame:
    """Chance of a new holder within 1, 5 and 10 years, given the symbol is still free today."""
    step = km["step_days"]
    out = {f"p{h}y": [] for h in (1, 5, 10)}
    held = (day - pd.to_datetime(free["release_day"])).dt.days.to_numpy()
    for length, t0 in zip(free["length"].to_numpy(), held):
        g = next(k for k, (lo, hi) in km["groups"].items() if lo <= length <= hi)
        s = km["still_free"][g]
        at = lambda t: s[min(int(t // step), len(s) - 1)]
        for h in (1, 5, 10):
            out[f"p{h}y"].append(round(1 - at(t0 + 365.25 * h) / max(at(t0), 1e-9), 4))
    return pd.DataFrame(out, index=free.index)


def unicorn_fits(still: pd.DataFrame, day: pd.Timestamp) -> tuple[list, dict, str | None]:
    """Unicorns of the latest Wikipedia snapshot (on or before `day`) and the free tickers their
    name fits. Returns the list for the site (most valuable first, each with its best free
    ticker by model score), ticker -> fitting unicorns for the ranking rows, and the snapshot."""
    if not UNICORNS.exists():
        return [], {}, None
    _, uf = research_modules()
    u = pd.read_parquet(UNICORNS)
    u = u[u["snapshot"] <= day]
    snap = u["snapshot"].max()
    u = u[u["snapshot"] == snap].sort_values("valuation_bn", ascending=False)
    score_of = dict(zip(still["ticker"], still["p3m"]))
    by_t, listed = {}, []
    for r in u.itertuples():
        pre, let = uf.name_keys(r.name)
        fits = [(k, "name starts with it") for k in pre if k in score_of and len(k) >= 2] + \
               [(k, "letters in order") for k in let if k in score_of]
        if not fits:
            continue
        info = {"name": r.name, "val": r.valuation_bn, "country": r.country}
        for k, how in fits:
            by_t.setdefault(k, []).append({**info, "how": how})
        # the plainest fit first: the start of the name, 3 letters or more, then the model's score
        k, how = max(fits, key=lambda f: (f[1] == "name starts with it" and len(f[0]) >= 3, len(f[0]) >= 3,
                                          score_of[f[0]]))
        listed.append({**info, "t": k, "how": how, "p3m": round(float(score_of[k]), 4)})
    for k in by_t:
        by_t[k] = sorted(by_t[k], key=lambda x: -(x["val"] or 0))[:3]
    return listed[:N_UNICORNS], by_t, str(snap.date())


def private_pairs(still: pd.DataFrame, day: pd.Timestamp) -> tuple[list, dict]:
    """Big private companies (Form D, >= USD 100M sold, no public filing yet) whose name fits a free
    ticker: first word or initials start with the ticker. Returns the list for the site (biggest
    first, one line per company) and ticker -> its top 3 companies for the ranking rows."""
    if not FORM_D.exists():
        return [], {}
    import sys
    sys.path.insert(0, str(ROOT / "research" / "ticker_reuse"))
    import private_fit as pf
    d = pd.read_parquet(FORM_D)
    pf_idx = pf.index(pf.prepare(d))
    free_t = set(still["ticker"])
    holder = dict(zip(still["ticker"], pd.to_numeric(still["holder_cik"], errors="coerce")))
    by_t, pairs = {}, []
    for t in free_t:
        if not (2 <= len(t) <= pf.MAX_LEN and t.isalpha()) or t not in pf_idx:
            continue
        h = holder.get(t)
        c = pf.candidates(t, day, pf_idx, n=3, holder=None if pd.isna(h) else int(h))
        if c:
            by_t[t] = c
            pairs += [{"t": t, **x} for x in c if x["sold"] >= BIG]
    pairs = [x for x in pairs if len(x["t"]) >= 3 and x["industry"] not in NOT_LISTABLE and not NOT_A_COMPANY.search(x["name"])]
    best = {}
    for x in sorted(pairs, key=lambda x: (-x["sold"], len(x["t"]))):      # a company keeps its best fit only
        best.setdefault(x["cik"], x)
    return sorted(best.values(), key=lambda x: -x["sold"])[:N_PRIVATE], by_t


def main() -> None:
    prep = json.loads((WATCH / "prep.json").read_text(encoding="utf-8"))
    km = json.loads((WATCH / "km.json").read_text(encoding="utf-8"))
    booster = xgb.Booster()
    booster.load_model(WATCH / "model.json")
    free = pd.read_parquet(WATCH / "free.parquet")
    today = pd.Timestamp(date.today())

    periods = load_periods()
    first_new = (periods.merge(free[["ticker", "release_day"]], on="ticker")
                 .query("valid_from > release_day").sort_values("valid_from").groupby("ticker").head(1))
    taken = free.merge(first_new[["ticker", "name", "valid_from"]], on="ticker")
    still = free[~free["ticker"].isin(set(taken["ticker"]))].reset_index(drop=True)

    _, uf = research_modules()
    u_table = uf.table() if UNICORNS.exists() else None
    p3 = score(still, today, booster, prep, u_table)
    still = pd.concat([still, km_odds(still, today, km)], axis=1)
    still["p3m"] = p3
    unicorns, uni_by_t, uni_snap = unicorn_fits(still, today)
    private, priv_by_t = private_pairs(still, today)
    top = still.sort_values("p3m", ascending=False).head(TOP)
    rows = [{"t": r.ticker, "p3m": round(float(r.p3m), 4), "p1y": r.p1y, "p5y": r.p5y, "p10y": r.p10y,
             "freed": str(r.release_day)[:10], "was": " ".join(str(r.holder_name).split()),
             "ex": r.holder_exchange or "", "why": r.end_reason, "unicorns": uni_by_t.get(r.ticker, []),
             "private": priv_by_t.get(r.ticker, [])}
            for r in top.itertuples()]

    taken_rows = []
    for r in taken.sort_values("valid_from", ascending=False).itertuples():
        day_before = pd.Timestamp(r.valid_from) - timedelta(days=1)
        one = free[free["ticker"] == r.ticker]
        p = float(score(one.reset_index(drop=True), day_before, booster, prep, u_table)[0])
        rank = int((p3 > p).sum()) + 1
        taken_rows.append({"t": r.ticker, "on": str(r.valid_from)[:10], "by": " ".join(str(r.name).split()),
                           "was": " ".join(str(r.holder_name).split()), "p3m": round(p, 4), "rank_today": rank})

    res = json.loads(RESULTS.read_text(encoding="utf-8"))
    test = res["sets"][prep["set"]]["test"]
    payload = {"built": today.date().isoformat(), "frozen": prep["data_cutoff"], "n_free": int(len(still)),
               "base_rate_3m": test["base_rate"],
               "test": {k: test[k] for k in ("auc", "avg_precision", "base_rate", "n", "events")},
               "model_set": prep["set"], "results": res["sets"], "protocol": res["protocol"],
               "by_quarter": res.get("by_quarter"),
               "rows": rows, "taken_since": taken_rows, "private": private, "unicorns": unicorns,
               "unicorns_snapshot": uni_snap,
               "form_d_until": str(pd.read_parquet(FORM_D, columns=["file_date"])["file_date"].max())[:10]
               if FORM_D.exists() else None}
    OUT.write_text(json.dumps(payload, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(f"watchlist: {len(still)} free, top {len(rows)} written, {len(taken_rows)} taken since the freeze")


if __name__ == "__main__":
    main()
