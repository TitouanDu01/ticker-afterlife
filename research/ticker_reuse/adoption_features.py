"""Variables on what newcomers choose, measured on the day of the question.

The letters of a ticker do not change, but the taste of the newcomers does. Each group answers one question:

- taste: does the ticker look like those chosen in the last two years? Letters in each position and pairs of
  letters, learned apart on funds and on companies (`Taste`);
- neighbours: how many tickers taken in the last year differ by one letter, or share the first letters?
  A family of funds often takes a whole series (TSLL, TSLQ, TSLZ);
- words: how common are the English words that start with the ticker, or that give it once their vowels are
  dropped (BLDR, builder)? Can it be pronounced?
- themes: how many securities listed in the last two years have a word in their name that fits the ticker?
- counter: does the ticker trade over the counter on that day? Then nobody can take it (FINRA files, 2009 on);
- registrants: how many companies that filed their first public report with the SEC in the last year have a
  name that fits? Only the name is read, never the symbol that a filing asks for.

Everything is computed on the first day of the month of the question, with listings strictly older than that day.
The names of the newcomers are those known today: a company that later changed its name counts with the new one.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

import make_dataset as mk
import unicorn_fit as uf
from private_fit import words

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REGISTRANTS = ROOT / "data" / "raw" / "sec_registrants.parquet"
RUNS = ROOT / "data" / "release" / "finra_traded_runs.parquet"
LETTERS = 26
YEAR, TWO_YEARS = 365, 730
OTC_PAUSE = 10                                      # days without a trade before a ticker counts as asleep
FINRA_FROM = pd.Timestamp("2009-11-01")             # three months of files are needed to say "no trade"
VOWELS = set("AEIOUY")
GROUPS = {
    "taste": ["taste_fund", "taste_company", "taste_change"],
    "neighbours": ["near_fund_1y", "near_company_1y", "start2_share_1y", "start3_1y", "longer_1y", "shorter_1y"],
    "words": ["starts_words", "starts_best", "bones_words", "sound"],
    "themes": ["theme_starts", "theme_bones", "theme_change"],
    "counter": ["otc_now", "log_days_since_otc", "otc_unknown"],
    "registrants": ["reg_starts_1y", "reg_letters_1y", "reg_starts_90d"],
}
FEATURES = [c for cols in GROUPS.values() for c in cols]
DULL = set("""FUND FUNDS ETF ETFS ETN TRUST SHARES SHARE COMMON STOCK CLASS SERIES ORDINARY AMERICAN DEPOSITARY EACH NEW INDEX
PORTFOLIO DAILY ACQUISITION UNITS UNIT WARRANT WARRANTS RIGHTS NOTES DUE PREFERRED CUMULATIVE REPRESENTING ONE PAR VALUE COM ADS ADR
BENEFICIAL INTEREST LIMITED PARTNERSHIP CORPORATION INTERNATIONAL HOLDING HOLDINGS GROUP SPONSORED""".split())


def codes(tickers) -> np.ndarray:
    """Letters as numbers 0-25, -1 after the end. Five columns."""
    out = np.full((len(tickers), 5), -1, dtype=np.int8)
    for i, t in enumerate(tickers):
        for j, c in enumerate(t[:5]):
            out[i, j] = ord(c) - 65 if "A" <= c <= "Z" else -1
    return out


class Taste:
    """Mean log-probability per letter under the tickers chosen in a period, minus the same for equal letters."""

    def __init__(self, chosen: np.ndarray, smooth: float = 2.0):
        self.first = np.full((5, LETTERS), smooth)             # letter in each position
        self.pair = np.full((LETTERS, LETTERS), smooth / 4)     # letter after a letter
        for j in range(5):
            ok = chosen[:, j] >= 0
            np.add.at(self.first[j], chosen[ok, j], 1)
            if j:
                np.add.at(self.pair, (chosen[ok, j - 1], chosen[ok, j]), 1)
        self.first = np.log(self.first / self.first.sum(1, keepdims=True) * LETTERS)
        self.pair = np.log(self.pair / self.pair.sum(1, keepdims=True) * LETTERS)

    def score(self, c: np.ndarray) -> np.ndarray:
        total, n = np.zeros(len(c)), np.maximum((c >= 0).sum(1), 1)
        for j in range(5):
            ok = c[:, j] >= 0
            total[ok] += self.first[j][c[ok, j]]
            if j:
                total[ok] += self.pair[c[ok, j - 1], c[ok, j]]
        return total / n


def bones(word: str) -> str:
    """First letter, then the consonants: BUILDER -> BLDR."""
    return word[:1] + "".join(c for c in word[1:] if c not in VOWELS)


@lru_cache(maxsize=1)
def english() -> tuple[dict, dict, dict, np.ndarray]:
    """Frequency of the words that start with a key (sum, best) and whose bones start with it; pairs of letters."""
    from wordfreq import top_n_list, word_frequency
    total, best, by_bones = Counter(), {}, Counter()
    pair = np.full((LETTERS, LETTERS), 1e-6)
    for w in top_n_list("en", 60_000):
        if not (w.isascii() and w.isalpha() and len(w) >= 3):
            continue
        f, w = word_frequency(w, "en"), w.upper()
        for n in range(1, min(len(w) - 1, 5) + 1):              # the word itself is already in the frequency of the ticker
            total[w[:n]] += f
            best[w[:n]] = max(best.get(w[:n], 0), f)
        b = bones(w)
        for n in range(2, min(len(b), 5) + 1):
            by_bones[b[:n]] += f
        for a, c in zip(w, w[1:]):
            pair[ord(a) - 65, ord(c) - 65] += f
    return total, best, by_bones, np.log10(pair / pair.sum(1, keepdims=True))


def zipf(f: float) -> float:
    return math.log10(f) + 9 if f > 0 else 0.0


def newcomers() -> pd.DataFrame:
    """Every security that started on an exchange, with its first day: funds and companies. Two kinds of false starts are left
    out: a line that goes on under a new name or number, and the products of the first NYSE Arca list, which were older."""
    d = mk.periods(pd.read_parquet(mk.ROOT / "data" / "release" / "identity.parquet"))
    d = d[d["exchange_group"].isin(mk.LISTED)]
    d = d[~mk.goes_on_from(d, d) & ~np.array([mk.start_unknown(x) for x in d.to_dict("records")])]
    kind = [mk.holder_kind(t, c, n) for t, c, n in zip(d["sec_type"].fillna(""), d["security_class"].fillna(""), d["issuer_name"].fillna(""))]
    d = pd.DataFrame({"ticker": d["ticker"], "day": pd.to_datetime(d["valid_from"]), "name": d["issuer_name"].fillna(""), "kind": kind})
    return d[d["kind"].ne("other_security")].sort_values("day", ignore_index=True)


def patterns(t: str) -> list[str]:
    return [t[:i] + "_" + t[i + 1:] for i in range(len(t))]


def neighbours(new: pd.DataFrame, unique: list[str]) -> pd.DataFrame:
    kinds = {k: Counter(p for t in g["ticker"] for p in patterns(t)) for k, g in new.groupby(new["kind"].eq("fund"))}
    own = {k: Counter(g["ticker"]) for k, g in new.groupby(new["kind"].eq("fund"))}
    start2, start3 = Counter(new["ticker"].str[:2]), Counter(new["ticker"].str[:3])
    longer, exact, n = Counter(new["ticker"].str[:-1]), Counter(new["ticker"]), max(len(new), 1)
    rows = []
    for t in unique:
        near = {k: sum(kinds.get(k, Counter())[p] for p in patterns(t)) - len(t) * own.get(k, Counter())[t] for k in (True, False)}
        rows.append((np.log1p(near[True]), np.log1p(near[False]), 1000 * start2[t[:2]] / n, np.log1p(start3[t[:3]]) if len(t) > 3 else 0.0,
                     np.log1p(longer[t]), float(exact[t[:-1]] > 0)))
    return pd.DataFrame(rows, index=unique, columns=GROUPS["neighbours"])


def theme_counts(names: pd.Series) -> tuple[Counter, Counter]:
    starts, by_bones = Counter(), Counter()
    for name in names:
        for w in {w for w in words(name) if len(w) >= 3 and w.isalpha() and w not in DULL}:
            for n in range(2, min(len(w), 5) + 1):
                starts[w[:n]] += 1
            b = bones(w)
            for n in range(3, min(len(b), 5) + 1):
                if b[:n] != w[:n]:
                    by_bones[b[:n]] += 1
    return starts, by_bones


@lru_cache(maxsize=2)
def registrant_keys(path: Path = REGISTRANTS) -> pd.DataFrame:
    """One row per company and ticker that its name fits, with the day of its first public report."""
    s = pd.read_parquet(path)
    s = s[~s["name"].str.contains(r"\bTRUST \d|\bMORTGAGE\b.*\b(?:19|20)\d\d|\bRECEIVABLES\b|\bSERIES \d", flags=re.I, na=False)]
    rows = []
    for name, day in zip(s["name"], pd.to_datetime(s["first_day"], errors="coerce")):
        start, letters = uf.name_keys(name)
        rows += [(k, day, True) for k in start if len(k) >= 2] + [(k, day, False) for k in letters]
    return pd.DataFrame(rows, columns=["key", "day", "start"]).dropna(subset=["day"]).sort_values("day", ignore_index=True)


def otc_state(tickers: np.ndarray, days: np.ndarray) -> pd.DataFrame:
    """Trades over the counter on or before each day. Runs that began later are ignored, runs still open are cut at the day."""
    runs = pd.read_parquet(RUNS)
    runs = runs[runs["venue"].eq("otc") & runs["ticker"].isin(set(tickers))]
    runs = pd.DataFrame({"ticker": runs["ticker"], "a": pd.to_datetime(runs["first_date"]), "b": pd.to_datetime(runs["last_date"])}).sort_values("a")
    q = pd.DataFrame({"ticker": tickers, "day": pd.to_datetime(days), "ix": np.arange(len(tickers))}).sort_values("day")
    m = pd.merge_asof(q, runs, left_on="day", right_on="a", by="ticker").sort_values("ix")
    since = (m["day"] - m["b"].clip(upper=m["day"])).dt.days
    unknown = m["day"] < FINRA_FROM
    return pd.DataFrame({"otc_now": (since <= OTC_PAUSE).astype(float).where(~unknown, 0.0).to_numpy(),
                         "log_days_since_otc": np.log1p(since.fillna(9999)).where(~unknown, 0.0).to_numpy(),
                         "otc_unknown": unknown.astype(float).to_numpy()})


def compute(rows: pd.DataFrame, day_col: str = "landmark_day", new: pd.DataFrame | None = None, registrants: Path = REGISTRANTS) -> pd.DataFrame:
    """FEATURES for rows with a ticker and a day, in the same order."""
    new = newcomers() if new is None else new
    day = pd.to_datetime(rows[day_col])
    month = day.dt.to_period("M").dt.start_time
    total, best, by_bones, pair = english()
    names = pd.Index(rows["ticker"].unique())
    c_all = codes(names)
    fixed = pd.DataFrame({
        "starts_words": [zipf(total.get(t, 0)) for t in names], "starts_best": [zipf(best.get(t, 0)) for t in names],
        "bones_words": [zipf(by_bones.get(t, 0)) for t in names],
        "sound": [np.mean([pair[a, b] for a, b in zip(c, c[1:]) if b >= 0]) if c[1] >= 0 else -1.0 for c in c_all]}, index=names)
    keys = registrant_keys(registrants)
    key_day = keys["day"].to_numpy()
    where = pd.Series(np.arange(len(names)), index=names)
    out = np.zeros((len(rows), len(FEATURES)), dtype=np.float32)
    col = {c: i for i, c in enumerate(FEATURES)}
    tick = rows["ticker"].to_numpy()
    new_day = new["day"].to_numpy()

    def between(a, b):
        return new.iloc[np.searchsorted(new_day, np.datetime64(a)):np.searchsorted(new_day, np.datetime64(b))]

    for m, pos in pd.Series(np.arange(len(rows)), index=month.to_numpy()).groupby(level=0):
        pos = pos.to_numpy()
        unique, back = np.unique(tick[pos], return_inverse=True)
        c = c_all[where[unique].to_numpy()]
        m = pd.Timestamp(m)
        two, before = between(m - pd.Timedelta(days=TWO_YEARS), m), between(m - pd.Timedelta(days=3 * TWO_YEARS), m - pd.Timedelta(days=TWO_YEARS))
        fund = two["kind"].eq("fund")
        x = {"taste_fund": Taste(codes(two.loc[fund, "ticker"].tolist())).score(c),
             "taste_company": Taste(codes(two.loc[~fund, "ticker"].tolist())).score(c)}
        x["taste_change"] = Taste(codes(two["ticker"].tolist())).score(c) - Taste(codes(before["ticker"].tolist())).score(c)
        x |= {k: v.to_numpy() for k, v in neighbours(between(m - pd.Timedelta(days=YEAR), m), list(unique)).items()}
        starts, b = theme_counts(two["name"])
        old, _ = theme_counts(before["name"])
        n, n_old = max(len(two), 1), max(len(before), 1)
        x["theme_starts"] = np.log1p([starts[t] for t in unique])
        x["theme_bones"] = np.log1p([b[t] for t in unique])
        x["theme_change"] = np.array([1000 * (starts[t] / n - old[t] / n_old) for t in unique])
        lo, mid, hi = (np.searchsorted(key_day, np.datetime64(m - pd.Timedelta(days=k))) for k in (YEAR, 90, 0))
        last = keys.iloc[lo:hi]
        by_start, by_letters = Counter(last.loc[last["start"], "key"]), Counter(last.loc[~last["start"], "key"])
        fresh = keys.iloc[mid:hi]
        fresh = Counter(fresh.loc[fresh["start"], "key"])
        x["reg_starts_1y"] = np.log1p([by_start[t] for t in unique])
        x["reg_letters_1y"] = np.log1p([by_letters[t] for t in unique])
        x["reg_starts_90d"] = np.log1p([fresh[t] for t in unique])
        for name, values in x.items():
            out[pos, col[name]] = np.asarray(values)[back]
    f = pd.DataFrame(out, columns=FEATURES, index=rows.index)
    for name in fixed:
        f[name] = fixed[name].reindex(tick).to_numpy(dtype=np.float32)
    f[GROUPS["counter"]] = otc_state(tick, day.to_numpy()).to_numpy(dtype=np.float32)
    return f


if __name__ == "__main__":
    d = pd.read_parquet(HERE / "dynamic_rows.parquet", columns=["ticker", "landmark_day"])
    pd.concat([d[["ticker", "landmark_day"]], compute(d)], axis=1).to_parquet(HERE / "adoption_rows.parquet", index=False)
    print(len(d), "rows")
