"""Big private companies whose name fits a free symbol, as known on a given day.

Uses form_d.parquet (collect_form_d.py). A private company "fits" symbol T when the first
meaningful word of its name starts with T, or the initials of its words start with T
(same rule as the name-demand test in add_demand_features.py). On a day L we only look at:
- Form D filings dated on or before L, and in the 3 years before L (still raising money),
- companies that had not filed a public-company form (S-1, 10-K, 20-F...) by L,
- the amount sold as reported up to L (Form D amounts are running totals per offering).
Before July 2009 there is no Form D data: the features are left missing (NaN), not zero.
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
FORM_D, FORM_D_DAILY = HERE / "form_d.parquet", HERE / "watch" / "form_d.parquet"      # the second one is in git
REGISTRANTS = HERE.parents[1] / "data" / "raw" / "sec_registrants.parquet"
if not REGISTRANTS.exists():                  # in the daily job: the small copy kept in git
    REGISTRANTS = HERE / "watch" / "registrants.parquet"
NEWCOMERS = HERE / "watch" / "newcomers.parquet"                    # kept up to date by the daily job
DATA_START = pd.Timestamp("2009-07-01")
LOOKBACK = np.timedelta64(3 * 365, "D")
YEAR = np.timedelta64(365, "D")
BIG = 100e6                                   # USD sold privately
MAX_LEN = 5
SKIP = {"THE", "INC", "CORP", "CORPORATION", "CO", "COMPANY", "LTD", "LIMITED", "LLC", "LP", "PLC", "OF",
        "AND", "&", "A"}
FEATURES = ["pf_n", "pf_big", "pf_log_max_sold", "pf_new_1y"]
NEVER = np.datetime64("2262-01-01")
# investment vehicles that file Form D but are not companies that could list
VEHICLE = re.compile(r"\b(?:FUND|FEEDER|SPV|SERIES|CO-?INVEST\w*|INVESTORS?|PORTFOLIO|OFFSHORE|MASTER|L\.?\s?P\.?|TRUST|REIT)\b"
                     r"|\b(?:VENTURES?|CAPITAL|PARTNERS|HOLDINGS)\s+[IVX]+\b", re.I)


def words(name: str) -> list[str]:
    clean = re.sub(r"[^A-Z0-9 ]", " ", str(name).upper().replace("&", " "))
    return [w for w in clean.split() if w not in SKIP]


def load(daily: bool = False) -> pd.DataFrame:
    return prepare(pd.read_parquet(FORM_D_DAILY if daily or not FORM_D.exists() else FORM_D))


def prepare(d: pd.DataFrame) -> pd.DataFrame:
    """One row per Form D filing: cik, name, date, running max of amount sold by that company,
    first Form D date, first public-company filing date (if any)."""
    d = d.dropna(subset=["cik", "file_date"]).copy()
    d = d[~d["name"].fillna("").str.contains(VEHICLE)]
    d["cik"] = d["cik"].astype("int64")
    d["sold"] = d["amount_sold"].clip(lower=0).fillna(0)
    d = d.sort_values(["cik", "file_date"])
    d["sold_to_date"] = d.groupby("cik")["sold"].cummax()
    d["first_d"] = d.groupby("cik")["file_date"].transform("min")
    if REGISTRANTS.exists():
        files = [REGISTRANTS, *([NEWCOMERS] if NEWCOMERS.exists() else [])]
        pub = pd.concat([pd.read_parquet(f)[["cik", "first_day"]] for f in files], ignore_index=True)
        pub = pub.assign(cik=pd.to_numeric(pub["cik"], errors="coerce")).dropna()
        pub["cik"] = pub["cik"].astype("int64")
        pub = pub.sort_values("first_day").drop_duplicates("cik")
        d = d.merge(pub.rename(columns={"first_day": "public_day"}), on="cik", how="left")
        d["public_day"] = pd.to_datetime(d["public_day"], errors="coerce")
    else:
        d["public_day"] = pd.NaT
    return d


class Index:
    """All filings of fitting companies, stored by symbol prefix as slices of flat arrays."""

    def __init__(self, d: pd.DataFrame):
        # a name counts from the filing that shows it: Avive was still called Revive in 2021
        names = d[["cik", "name"]].drop_duplicates()
        keys, ciks, used = [], [], []
        for cik, name in names.itertuples(index=False):
            w = words(name)
            if not w:
                continue
            init = "".join(x[0] for x in w)
            ks = {w[0][:n] for n in range(2, MAX_LEN + 1) if len(w[0]) >= n}
            ks |= {init[:n] for n in range(2, MAX_LEN + 1) if len(init) >= n}
            keys += ks
            ciks += [cik] * len(ks)
            used += [name] * len(ks)
        km = pd.DataFrame({"key": keys, "cik": ciks, "name": used})
        m = km.merge(d, on=["cik", "name"]).sort_values(["key", "cik", "file_date"], kind="stable")
        self.key = m["key"].to_numpy()
        self.cik = m["cik"].to_numpy()
        self.fd = m["file_date"].to_numpy("datetime64[ns]")
        self.pub = m["public_day"].fillna(pd.Timestamp(NEVER)).to_numpy("datetime64[ns]")
        self.sold = m["sold_to_date"].to_numpy(float)
        self.first = m["first_d"].to_numpy("datetime64[ns]")
        self.name = m["name"].to_numpy()
        self.industry = m["industry"].fillna("").to_numpy()
        self.last = self.fd.max()                # the SEC publishes Form D some months late: the windows end with the file
        u, start = np.unique(self.key, return_index=True)
        end = np.append(start[1:], len(self.key))
        self.span = {k: (a, b) for k, a, b in zip(u, start, end)}

    def __contains__(self, t):
        return t in self.span

    def window(self, t: str, day, holder: int | None):
        """Positions of filings by fitting companies, in the 3 years to `day`, not public yet."""
        if t not in self.span:
            return np.array([], dtype=int)
        a, b = self.span[t]
        day = np.datetime64(day, "ns")
        fd = self.fd[a:b]
        m = (fd <= day) & (fd > min(day, self.last) - LOOKBACK) & (self.pub[a:b] > day)
        if holder is not None:
            m &= self.cik[a:b] != holder
        return a + np.flatnonzero(m)


def index(d: pd.DataFrame) -> Index:
    return Index(d)


@lru_cache(maxsize=1)
def ready(daily: bool) -> Index:
    return index(load(daily))


def _per_company(ix: Index, pos: np.ndarray):
    """Rows sorted by cik inside a key: max sold and first Form D per company."""
    c = ix.cik[pos]
    starts = np.flatnonzero(np.r_[True, c[1:] != c[:-1]])
    return starts, np.maximum.reduceat(ix.sold[pos], starts), ix.first[pos][starts]


def features_at(ix: Index, t: str, days: np.ndarray, holder: int | None) -> np.ndarray:
    res = np.full((len(days), len(FEATURES)), np.nan)
    for i, day in enumerate(days):
        if day < np.datetime64(DATA_START):
            continue
        pos = ix.window(t, day, holder)
        if not len(pos):
            res[i] = 0.0
            continue
        starts, sold, first = _per_company(ix, pos)
        res[i] = [len(starts), (sold >= BIG).sum(), np.log1p(sold.max()), (first > min(day, ix.last) - YEAR).sum()]
    return res


def compute(rows: pd.DataFrame, day_col: str, holder_col: str | None = None, daily: bool = False) -> pd.DataFrame:
    """rows: ticker + a day column (+ optional old holder CIK). Returns FEATURES aligned on rows."""
    ix = ready(daily)
    out = np.full((len(rows), len(FEATURES)), np.nan)
    days = pd.to_datetime(rows[day_col]).to_numpy("datetime64[ns]")
    tick = rows["ticker"].astype(str).to_numpy()
    hold = pd.to_numeric(rows[holder_col], errors="coerce").to_numpy() if holder_col else np.full(len(rows), np.nan)
    both, _ = pd.factorize(pd.Series(tick) + "|" + pd.Series(hold).astype(str))       # a ticker freed twice had two holders
    order = np.argsort(both, kind="stable")
    st = np.flatnonzero(np.r_[True, both[order][1:] != both[order][:-1]])
    for a, b in zip(st, np.append(st[1:], len(order))):
        pos = order[a:b]
        t = tick[pos[0]]
        if not (2 <= len(t) <= MAX_LEN and t.isalpha()):
            continue
        h = hold[pos[0]]
        if t not in ix:                                   # no company fits: 0 where data exists
            out[pos] = np.where((days[pos] >= np.datetime64(DATA_START))[:, None], 0.0, np.nan)
            continue
        out[pos] = features_at(ix, t, days[pos], None if np.isnan(h) else int(h))
    return pd.DataFrame(out, columns=FEATURES, index=rows.index)


def candidates(ticker: str, day, ix: Index, n: int = 3, holder: int | None = None) -> list[dict]:
    """The biggest fitting private companies on a day, for display."""
    pos = ix.window(ticker, pd.Timestamp(day), holder)
    if not len(pos):
        return []
    starts, sold, _ = _per_company(ix, pos)
    ends = np.append(starts[1:], len(pos)) - 1                  # last filing of each company
    best = np.argsort(-sold)[:n]
    out = []
    for j in best:
        last = pos[ends[j]]
        out.append({"cik": int(ix.cik[last]), "name": " ".join(str(ix.name[last]).split()), "sold": float(sold[j]),
                    "last": str(ix.fd[last])[:10], "industry": ix.industry[last]})
    return out
