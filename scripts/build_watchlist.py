"""Watchlist of the site: the free tickers most likely to be taken again in the next three months.

The model does not change (research/ticker_reuse/predict_now.py, folder watch/). Each day this script
recomputes the variables that move with time (years since the ticker was freed, companies about to list
whose name gives it...), scores every ticker still free, and explains the score by group of variables.

A ticker leaves the list when any company or fund has it, on any market. Those that started
trading on an exchange after the last day of the training data go to "taken since", with the rank the
model gives them the day before. Only those taken after the day the model was finished ("fixed_on")
are a real forecast.

Output: site/watchlist.json (the first of the ranking, read by site/index.html) and site/free.json
(every free ticker, for the tool that looks for a ticker that fits a name).

    python scripts/build_watchlist.py            (after the identity table is rebuilt)
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "research" / "ticker_reuse"
sys.path[:0] = [str(RESEARCH), str(ROOT / "src")]

import live  # noqa: E402
import private_fit as pf  # noqa: E402
import reasons  # noqa: E402
import unicorn_fit as uf  # noqa: E402
from make_dataset import LISTED, MIN_TRADED_DAYS, holder_kind, load_runs, same_name, units_trade  # noqa: E402
from ticker_afterlife.permanent_id import clean_name  # noqa: E402

WATCH = RESEARCH / "watch"
RESULTS = RESEARCH / "results_test.json"
LABEL_CHECK = {"n": 100, "wrong": 2}          # 100 answers drawn at random and compared with outside sources, December 2026
UNICORNS = RESEARCH / "unicorns.parquet"
START_OF_NAME = "start of the name or initials"
IDENTITY = ROOT / "data" / "release" / "identity.parquet"
RUNS = ROOT / "data" / "release" / "finra_traded_runs.parquet"
STOCKS = ROOT / "data" / "public" / "ml" / "stock_periods.parquet"
OUT = ROOT / "site" / "watchlist.json"
OUT_FREE = ROOT / "site" / "free.json"
FORM_D = WATCH / "form_d.parquet"          # copy of research/ticker_reuse/form_d.parquet (SEC Form D)
TOP, N_UNICORNS, N_PRIVATE = 400, 120, 80
MIN_CHANCE = 0.01                          # below, a name fits by chance
RECENT_DAYS = 10                           # traded in the last days: in use, whatever the lists say
SEEN_DAYS = 60
BIG = 100e6
KINDS = {"operating_company": "company", "fund": "fund", "spac": "spac"}
# shown list only: insurers' separate accounts, bank and finance vehicles, LLCs rarely list as such
NOT_LISTABLE = {"Insurance", "Investing", "Pooled Investment Fund", "Other Banking and Financial Services",
                "Commercial Banking", "REITS and Finance", "Commercial", "Residential", "Other Real Estate"}
NOT_A_COMPANY = re.compile(r"\b(ACCOUNT|INSURANCE|L\.?L\.?C|LLP|FUNDING|HOLDCO|PARENT|TOPCO|BIDCO|MIDCO)\b", re.I)


def shown(name) -> str:
    return " ".join(str(name).replace("\ufffd", "").split())


# ---------- who holds a ticker now ----------

def recent_runs(runs: pd.DataFrame) -> pd.DataFrame:
    """Tickers traded on an exchange in the last days of the FINRA files, with their first day."""
    r = runs[(runs["venue"] == "listed") & (runs["n_days"] >= MIN_TRADED_DAYS)]
    last = pd.to_datetime(r["last_date"])
    end = pd.to_datetime(runs["last_date"]).max()
    return r[last >= end - pd.Timedelta(days=RECENT_DAYS)].sort_values("first_date").drop_duplicates("ticker", keep="last")


def seen_again(runs: pd.DataFrame, released: dict[str, str]) -> set[str]:
    """Tickers with an exchange trade after their release and in the last two months: rights and warrants that seldom trade."""
    r = runs[runs["venue"].eq("listed") & runs["ticker"].isin(released)]
    last = r["last_date"].astype(str).str[:10]
    since = str((pd.Timestamp(runs["last_date"].astype(str).max()) - pd.Timedelta(days=SEEN_DAYS)).date())
    return set(r.loc[(last > r["ticker"].map(released)) & (last >= since), "ticker"])


def split(free: pd.DataFrame, identity: pd.DataFrame, runs: pd.DataFrame, names: pd.DataFrame, frozen: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(still free, taken on an exchange since the freeze). Tickers in use in any other way are left out."""
    released = dict(zip(free["ticker"], free["release_day"].astype(str).str[:10]))
    d = identity[identity["ticker"].isin(released)].copy()
    d["valid_to"] = d["valid_to"].fillna("")
    later = d[d["valid_from"] > d["ticker"].map(released)].sort_values("valid_from")
    trading = recent_runs(runs[runs["ticker"].isin(released)]).set_index("ticker")["first_date"].astype(str).str[:10]
    in_use = set(d.loc[d["valid_to"].eq(""), "ticker"]) | set(later.loc[later["exchange_group"].isin(LISTED), "ticker"]) | set(trading.index) | seen_again(runs, released)

    started = trading[trading > frozen]
    names = names.sort_values("last_seen").drop_duplicates("ticker", keep="last").set_index("ticker")
    new = names.reindex(started.index).dropna(subset=["name"])           # the daily exchange list names funds too
    new = pd.DataFrame({"ticker": new.index, "on": started[new.index].to_numpy(),
                        "by": [re.sub(r"\s+-?\s*(?:Class [A-Z] )?(?:Common Stock|Ordinary Shares).*$", "", n) for n in new["name"]],
                        "by_kind": [KINDS.get(holder_kind(t, "warrant" if "Warrant" in n else "unit" if "Units" in n else "", n), "other")
                                    for t, n in zip(new["sec_type"].fillna(""), new["name"])]})
    taken = free.merge(new, on="ticker")
    # the same company coming back is not a reuse, as in the training data
    other = [clean_name(a) != clean_name(b) and not same_name(a, b) for a, b in zip(taken["holder_name"], taken["by"])]
    taken = taken[pd.Series(other, index=taken.index, dtype=bool)]
    return free[~free["ticker"].isin(in_use)].reset_index(drop=True), taken


# ---------- scores ----------

def score(free: pd.DataFrame, day: pd.Timestamp, model: list, prep: dict, u_table=None) -> np.ndarray:
    x = live.compute(free, day, set(prep["features"]), u_table)
    return live.predict(model, x[prep["features"]])


def scoreboard(taken: pd.DataFrame, free: pd.DataFrame, model: list, prep: dict, u_table, known: list[dict] = ()) -> list[dict]:
    """Rank of each ticker taken since the freeze, among all those free the day before.
    `known`: the rows of the last run with the same model. A rank already given is not computed again."""
    done = {(r["t"], r["on"], r["by"]): r for r in known}
    rows, gone = [], dict(zip(taken["ticker"], taken["on"]))
    old = [done.get((r.ticker, r.on, shown(r.by))) for r in taken.itertuples()]
    rows += [r for r in old if r]
    taken = taken[pd.Series([r is None for r in old], index=taken.index, dtype=bool)]   # keeps the columns when nothing was taken
    pool = free[free["ticker"].map(lambda t: t in gone)]
    still = free[~free["ticker"].isin(gone)]
    for on, group in taken.groupby("on"):
        day = pd.Timestamp(on) - pd.Timedelta(days=1)
        waiting = pd.concat([still, pool[pool["ticker"].map(gone) >= on]], ignore_index=True)
        p = pd.Series(score(waiting, day, model, prep, u_table), index=waiting["ticker"])
        for r in group.itertuples():
            rows.append({"t": r.ticker, "on": on, "by": shown(r.by), "kind": r.by_kind,
                         "was": shown(r.holder_name), "rank": int((p > p[r.ticker]).sum()) + 1,
                         "n_free": len(p), "p3m": round(float(p[r.ticker]), 4)})
    return sorted(rows, key=lambda r: (r["on"], r["t"]), reverse=True)


def unicorn_fits(still: pd.DataFrame, day: pd.Timestamp) -> tuple[list, dict, str | None]:
    """Unicorns of the latest Wikipedia snapshot (on or before `day`) and the free tickers their
    name fits. Returns the list for the site (most valuable first, each with its best free
    ticker by model score), ticker -> fitting unicorns for the ranking rows, and the snapshot."""
    if not UNICORNS.exists():
        return [], {}, None
    u = pd.read_parquet(UNICORNS)
    u = u[u["snapshot"] <= day]
    snap = u["snapshot"].max()
    u = u[u["snapshot"] == snap].sort_values("valuation_bn", ascending=False)
    score_of = dict(zip(still["ticker"], still["p3m"]))
    by_t, listed = {}, []
    for r in u.itertuples():
        pre, let = uf.name_keys(r.name)
        fits = [(k, START_OF_NAME) for k in pre if k in score_of and len(k) >= 2] + \
               [(k, "letters in order") for k in let if k in score_of]
        if not fits:
            continue
        info = {"name": r.name, "val": r.valuation_bn}
        for k, how in fits:
            by_t.setdefault(k, []).append({**info, "how": how})
        # the plainest fit first: the start of the name, 3 letters or more, then the model's score
        k, how = max(fits, key=lambda f: (f[1] == START_OF_NAME and len(f[0]) >= 3, len(f[0]) >= 3,
                                          score_of[f[0]]))
        listed.append({**info, "t": k, "how": how, "p3m": round(float(score_of[k]), 4)})
    for k in by_t:
        by_t[k] = sorted(by_t[k], key=lambda x: -(x["val"] or 0))[:3]
    return listed[:N_UNICORNS], by_t, str(snap.date())


def private_pairs(still: pd.DataFrame, day: pd.Timestamp, listed: set[str]) -> tuple[list, dict]:
    """Big private companies (Form D, >= USD 100M sold, no public filing yet) whose name fits a free
    ticker: first word or initials start with the ticker. Returns the list for the site (biggest
    first, one line per company) and ticker -> its top 3 companies for the ranking rows.
    A company whose name is in `listed` is on an exchange already, under another ticker."""
    if not FORM_D.exists():
        return [], {}
    d = pd.read_parquet(FORM_D)
    pf_idx = pf.index(pf.prepare(d))
    free_t = set(still["ticker"])
    holder = dict(zip(still["ticker"], pd.to_numeric(still["holder_cik"], errors="coerce")))
    by_t, pairs = {}, []
    for t in free_t:
        if not (2 <= len(t) <= pf.MAX_LEN and t.isalpha()) or t not in pf_idx:
            continue
        h = holder.get(t)
        c = [x for x in pf.candidates(t, day, pf_idx, n=6, holder=None if pd.isna(h) else int(h)) if clean_name(x["name"]) not in listed][:3]
        if c:
            by_t[t] = c
            pairs += [{"t": t, **x} for x in c if x["sold"] >= BIG]
    pairs = [x for x in pairs if len(x["t"]) >= 3 and x["industry"] not in NOT_LISTABLE and not NOT_A_COMPANY.search(x["name"])]
    best = {}
    for x in sorted(pairs, key=lambda x: (-x["sold"], len(x["t"]))):      # a company keeps its best fit only
        best.setdefault(x["cik"], x)
    return sorted(best.values(), key=lambda x: -x["sold"])[:N_PRIVATE], by_t


def coming(still: pd.DataFrame, day: pd.Timestamp) -> dict[str, list]:
    """ticker -> the companies about to list that are most likely to choose it, from their name alone."""
    m = live.matches(still, day)
    m = m[m["p"] >= MIN_CHANCE].sort_values("p", ascending=False)
    return {t: [{"name": shown(r.name_), "day": str(r.day.date()), "p": round(float(r.p), 3)} for r in g.head(3).itertuples()]
            for t, g in m.rename(columns={"name": "name_"}).groupby("ticker")}


def listed_names(identity: pd.DataFrame, names: pd.DataFrame) -> set[str]:
    """Names of the companies on an exchange today, written the same way as in the archive."""
    live = identity.loc[identity["valid_to"].fillna("").eq("") & identity["exchange_group"].fillna("").ne(""), "issuer_name"]
    last = names[names["last_seen"] == names["last_seen"].max()]["name"].str.split(" - ").str[0]
    return {clean_name(n) for n in [*live, *last.dropna()]} - {""}


def write_free(still: pd.DataFrame, until: str) -> None:
    rows = [[r.ticker, shown(r.holder_name), str(r.release_day)[:10], round(float(r.p3m), 4)]
            for r in still.sort_values("p3m", ascending=False, kind="stable").itertuples()]
    text = json.dumps({"until": until, "rows": rows}, separators=(",", ":"), ensure_ascii=False)
    OUT_FREE.write_text(text, encoding="utf-8")


def fingerprint() -> str:
    """Changes when the model, its variables or its list of tickers do."""
    files = ("model_1.json", "model_2.json", "model_3.json", "name_model.json", "name_clock.json", "free.parquet")
    prep = json.loads((WATCH / "prep.json").read_text(encoding="utf-8"))
    settings = json.dumps({k: prep[k] for k in ("features", "data_cutoff")}).encode()
    return hashlib.sha256(settings + b"".join((WATCH / f).read_bytes() for f in files)).hexdigest()[:12]


def main() -> None:
    if not IDENTITY.exists():
        sys.exit("data/release/identity.parquet is missing: run scripts/build_release.py first")
    prep = json.loads((WATCH / "prep.json").read_text(encoding="utf-8"))
    model = live.load_model()
    today, frozen = pd.Timestamp(date.today()), prep["data_cutoff"]
    identity, runs = pd.read_parquet(IDENTITY), pd.read_parquet(RUNS)
    listed_at_freeze = pd.read_parquet(WATCH / "free.parquet")
    exchange_list = load_runs("nasdaq_daily")
    still, taken = split(listed_at_freeze, identity, runs, exchange_list, frozen)

    still = still[~units_trade(still["ticker"], pd.Series(today, index=still.index), identity)].reset_index(drop=True)
    taken = taken[~units_trade(taken["ticker"], pd.to_datetime(taken["on"]) - pd.Timedelta(days=1), identity)]

    u_table = uf.table() if UNICORNS.exists() else None
    x = live.compute(still, today, set(prep["features"]), u_table)
    inputs = x[prep["features"]]
    still = still.assign(p3m=live.predict(model, inputs))
    unicorns, uni_by_t, uni_snap = unicorn_fits(still, today)
    private, priv_by_t = private_pairs(still, today, listed_names(identity, exchange_list))
    coming_by_t = coming(still, today)
    top = still["p3m"].sort_values(ascending=False, kind="stable").head(TOP).index
    why = reasons.explain(reasons.contributions(model, inputs.loc[top].reset_index(drop=True)), x.loc[top])
    archive = set(pd.read_parquet(STOCKS, columns=["ticker"])["ticker"]) if STOCKS.exists() else set()
    rows = [{"t": r.ticker, "p3m": round(float(r.p3m), 4), "freed": str(r.release_day)[:10],
             "was": shown(r.holder_name), "ex": r.holder_exchange or "", "why": r.end_reason,
             "kind": KINDS.get(r.holder_kind, "other"), "in_archive": r.ticker in archive, "reasons": given,
             "unicorns": uni_by_t.get(r.ticker, []), "private": priv_by_t.get(r.ticker, []),
             "coming": coming_by_t.get(r.ticker, [])}
            for r, given in zip(still.loc[top].itertuples(), why)]

    before = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    known = before.get("taken_since", []) if before.get("model_id") == fingerprint() else []
    scores = {**json.loads(RESULTS.read_text(encoding="utf-8")), "label_check": LABEL_CHECK}
    payload = {"built": today.date().isoformat(), "data_until": str(pd.to_datetime(runs["last_date"]).max().date()),
               "frozen": frozen, "fixed_on": prep.get("fixed_on"), "n_free": len(still), "base_rate_3m": scores["base_rate"], "rows": rows,
               "taken_since": scoreboard(taken, pd.concat([still[listed_at_freeze.columns], taken[listed_at_freeze.columns]]),
                                         model, prep, u_table, known), "model_id": fingerprint(),
               "unicorns": unicorns, "unicorns_snapshot": uni_snap, "private": private,
               "form_d_until": str(pd.read_parquet(FORM_D, columns=["file_date"])["file_date"].max())[:10]
               if FORM_D.exists() else None, "model": scores}
    write_free(still, payload["data_until"])
    OUT.write_text(json.dumps(payload, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(f"watchlist: {len(listed_at_freeze)} free at the freeze, {len(still)} still free, "
          f"{len(taken)} taken on an exchange since")


if __name__ == "__main__":
    main()
