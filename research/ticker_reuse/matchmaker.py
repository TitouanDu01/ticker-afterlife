"""Which free ticker would this newcomer choose? Guessed from its name alone.

A company files a first public report with the SEC a few weeks or months before its first trade. The filing often says
which ticker it wants; that sentence is not read here. This model learns, on past pairs of a name and the ticker
that the company then took, how a ticker is made from a name:

1. `align`: the best way to read the ticker inside the name. Each letter is the first letter of a word, or follows
   the letter before it, or follows it once the vowels are dropped, or is unexplained
   (Spring Valley Acquisition Corp. III gives SVAC, Builders FirstSource gives BLDR);
2. for each newcomer, the free tickers that its name can give, with these counts;
3. boosted trees give each pair a chance: this company takes this ticker within a year. A new model is
   trained for each year, on companies whose year of waiting was over before it began;
4. for a ticker and a day, the chances of all the newcomers of the last year that are not listed yet are added up.
   `match_next` weighs them by the time already waited: most companies list within three months of their first report.

Funds are matched the same way, with their own model. Their list comes from collect_fund_series.py. A fund rarely starts its
ticker with the first word, the name of the house, so any word can start it.

    python research/ticker_reuse/matchmaker.py       -> match_rows.parquet, in the order of dynamic_rows.parquet
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

import numba
import numpy as np
import pandas as pd
import xgboost as xgb
from wordfreq import zipf_frequency

import make_dataset as mk
from ticker_afterlife.permanent_id import clean_name

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REGISTRANTS = ROOT / "data" / "raw" / "sec_registrants.parquet"
SERIES = ROOT / "data" / "raw" / "fund_series.parquet"
OUT, PAIRS, CHECK = HERE / "match_rows.parquet", ROOT / "data" / "raw" / "match_pairs.parquet", HERE / "results_match.json"
FROM = pd.Timestamp("2004-01-01")                  # the first tickers set free
FIRST_MODEL = 2007
HORIZON = 91                                       # the question: taken within three months
WAIT = 365                                         # days a newcomer has to list
MAX_WORDS, MAX_LETTERS, LAST_WORD = 9, 60, {"company": 1, "fund": 8}
DROP = {"THE", "OF", "AND", "INC", "LTD", "LLC", "PLC", "LP", "DE", "NEW"}
SECURITISED = re.compile(r"\bTRUST \d|\bMORTGAGE\b.*\b(?:19|20)\d\d|\bRECEIVABLES\b|\bSERIES \d|\b(?:19|20)\d\d-|\bLEASING\b|\bFUNDING\b", re.I)
PAIR_FEATURES = ["n_start", "n_next", "n_bones", "n_lost", "length", "first_word", "n_words", "share_starts", "is_prefix", "is_initials",
                 "zipf", "spac", "fund", "bank", "rank", "n_rivals", "years_free", "house_funds"]
MATCH = ["next", "90d", "1y", "best", "n", "age"]
FEATURES = [f"match_{c}" for c in MATCH]
FUND_FEATURES = [f"fund_{c}" for c in MATCH]
HP = {"objective": "binary:logistic", "max_depth": 5, "eta": 0.05, "subsample": 0.8, "colsample_bytree": 0.7, "min_child_weight": 5}
ROUNDS = 200
VOWELS = "AEIOUY"


# ---------- reading a ticker inside a name ----------

def name_words(name: str) -> list[str]:
    split = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", str(name))
    clean = re.sub(r"[^A-Z0-9 ]", " ", split.upper().replace("&", " ").replace("'", "").replace(".", ""))
    return [w for w in clean.split() if w not in DROP and w[0].isalpha()][:MAX_WORDS]


def encode(name: str) -> tuple[np.ndarray, np.ndarray]:
    """Letters 0-25 and the number of the word of each letter."""
    letters, word = [], []
    for i, w in enumerate(name_words(name)):
        for c in w:
            if "A" <= c <= "Z" and len(letters) < MAX_LETTERS:
                letters.append(ord(c) - 65)
                word.append(i)
    return np.array(letters, dtype=np.int8), np.array(word, dtype=np.int8)


IS_VOWEL = np.array([chr(65 + i) in VOWELS for i in range(26)])


@numba.njit(cache=True)
def align(t, letters, word, is_vowel):
    """Best reading of one ticker in one name: (starts, next, bones, lost, word of the first letter), or lost = -1."""
    n, m = len(letters), len(t)
    k = 0
    for p in range(n):                                 # quick refusal: the letters are not there in this order
        if letters[p] == t[k]:
            k += 1
            if k == m:
                break
    if k < m:
        return 0, 0, 0, -1, 0
    best = np.full((m, n), -1, dtype=np.int32)         # explained * 1000 + starts * 100 + next * 10 + bones
    first = np.zeros((m, n), dtype=np.int8)
    for p in range(n):
        if letters[p] == t[0] and (p == 0 or word[p] != word[p - 1]):
            best[0, p], first[0, p] = 1100, word[p]
    for j in range(1, m):
        for p in range(j, n):
            if letters[p] != t[j]:
                continue
            start, only_vowels = p == 0 or word[p] != word[p - 1], True
            for q in range(p - 1, j - 2, -1):
                if best[j - 1, q] >= 0:
                    if start:
                        gain = 1100
                    elif q == p - 1:
                        gain = 1010
                    elif only_vowels and word[q] == word[p]:
                        gain = 1001
                    else:
                        gain = 0
                    s = best[j - 1, q] + gain
                    if s > best[j, p]:
                        best[j, p], first[j, p] = s, first[j - 1, q]
                if not is_vowel[letters[q]]:
                    only_vowels = False
    p = np.argmax(best[m - 1])
    s = best[m - 1, p]
    if s < 0:
        return 0, 0, 0, -1, 0
    return s // 100 % 10, s // 10 % 10, s % 10, m - s // 1000, first[m - 1, p]


@numba.njit(cache=True)
def align_all(codes, sizes, letters, word, is_vowel):
    out = np.empty((len(codes), 5), dtype=np.int16)
    for i in range(len(codes)):
        out[i] = align(codes[i, :sizes[i]], letters, word, is_vowel)
    return out


# ---------- pairs of a newcomer and a free ticker ----------

def newcomers(path: Path = REGISTRANTS) -> pd.DataFrame:
    s = pd.read_parquet(path)
    s = pd.DataFrame({"key": s["cik"].astype(str).str.lstrip("0"), "day": pd.to_datetime(s["first_day"], errors="coerce"), "name": s["name"].fillna("")})
    s = s[(s["day"] >= FROM) & ~s["name"].str.contains(SECURITISED)]
    return s.assign(house_funds=0.0).sort_values(["day", "key"], ignore_index=True)


def new_funds(path: Path = SERIES) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Funds that say ETF, or whose house already has funds on an exchange; and their listings (key, ticker, start)."""
    s = pd.read_parquet(path).rename(columns={"series": "key"}).sort_values(["day", "key"], ignore_index=True)
    trades = s.dropna(subset=["start"])
    by_house = {h: np.sort(g.to_numpy()) for h, g in trades.groupby("house")["start"]}
    s["house_funds"] = [float(np.searchsorted(by_house[h], d)) if h in by_house else 0.0 for h, d in zip(s["house"], s["day"].to_numpy())]
    s = s[s["name"].str.contains(r"\bET[FN]s?\b") | s["house_funds"].gt(0)]
    return s[["key", "day", "name", "house_funds"]].reset_index(drop=True), trades[["key", "ticker", "start"]]


def listings(new: pd.DataFrame, late: bool = False) -> pd.DataFrame:
    """key (cik), ticker and first day of every security on an exchange; `late`: also those that started after the freeze.
    The ticker is empty where only the day counts: the units of a SPAC (AAC.U), which trade some weeks before its shares, and
    the newcomers listed under the number of another company of the same name."""
    raw = pd.read_parquet(ROOT / "data" / "release" / "identity.parquet")
    d = pd.concat([mk.periods(raw), raw[raw["ticker"].str.match(mk.PLAIN) & raw["valid_from"].gt(mk.LAST_DAY)]]) if late else mk.periods(raw)
    units = raw[raw["ticker"].str.contains(".", regex=False) & (late | raw["valid_from"].le(mk.LAST_DAY))].assign(ticker="")
    d = pd.concat([d, units], ignore_index=True)
    d = d[d["exchange_group"].isin(mk.LISTED)]
    d = pd.DataFrame({"key": d["cik"].fillna("").astype(str).str.lstrip("0"), "ticker": d["ticker"], "start": pd.to_datetime(d["valid_from"]),
                      "clean": d["issuer_name"].fillna("").map(clean_name)})
    n = new.assign(clean=new["name"].map(clean_name))
    m = n[n["clean"].ne("")][["key", "day", "clean"]].merge(d, on="clean", suffixes=("", "_listed"))
    m = m[m["key"].ne(m["key_listed"]) & (m["start"] > m["day"]) & (m["start"] <= m["day"] + pd.Timedelta(days=WAIT))]
    m["ticker"] = m["ticker"].where(~m["key_listed"].isin(new["key"]), "")         # the other company is in the list itself: it took the ticker
    return pd.concat([d[d["key"].ne("")], m])[["key", "ticker", "start"]].drop_duplicates(ignore_index=True)


def free_spells() -> pd.DataFrame:
    """ticker, day it was set free, day it was taken again (or far away)."""
    r = pd.read_parquet(HERE / "releases_plus.parquet", columns=["ticker", "release_day", "days", "reused"])
    a = pd.to_datetime(r["release_day"])
    b = (a + pd.to_timedelta(r["days"], unit="D")).where(r["reused"].astype(bool), pd.Timestamp("2099-01-01"))
    return pd.DataFrame({"ticker": r["ticker"], "a": a, "b": b})


def place_among_free(new: pd.Series, quality: pd.Series, free: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Place of each ticker among those already free on the day of the newcomer, and their number.
    Some tickers of the list are set free later, during the year of waiting: they must not count for the others."""
    d = pd.DataFrame({"new": new.to_numpy(), "quality": quality.to_numpy(), "free": free, "at": np.arange(len(new))})
    d = d.sort_values(["new", "quality"], kind="stable")
    count = d.groupby("new")["free"]
    before = count.cumsum() - d["free"]
    same = [d["new"], d["quality"]]
    d["rank"] = before.groupby(same).transform("min") + 1
    d["n"] = count.transform("sum")
    d = d.sort_values("at")
    return d["rank"].to_numpy(), d["n"].to_numpy()


def pairs(new: pd.DataFrame, spells: pd.DataFrame, last_word: int = 1) -> pd.DataFrame:
    """Every newcomer with every ticker that its name can give and that was free during its year of waiting."""
    s = spells[spells["ticker"].str.fullmatch(r"[A-Z]{2,5}")].reset_index(drop=True)
    size = s["ticker"].str.len().to_numpy()
    codes = np.zeros((len(s), 5), dtype=np.int8)
    for i, t in enumerate(s["ticker"]):
        codes[i, :len(t)] = [ord(c) - 65 for c in t]
    by_letter = [np.flatnonzero(codes[:, 0] == k) for k in range(26)]
    a, b = s["a"].to_numpy(), s["b"].to_numpy()
    whose, which, read = [], [], []
    for i, (day, name) in enumerate(zip(new["day"].to_numpy(), new["name"])):
        letters, word = encode(name)
        if len(letters) < 2:
            continue
        starts = {int(letters[0])} | {int(letters[p]) for p in range(1, len(letters)) if word[p] <= last_word and word[p - 1] != word[p]}
        ix = np.concatenate([by_letter[k] for k in sorted(starts)])
        ix = ix[(a[ix] < day + np.timedelta64(WAIT, "D")) & (b[ix] > day)]
        f = align_all(codes[ix], size[ix], letters, word, IS_VOWEL)
        ok = (f[:, 3] >= 0) & (f[:, 3] <= 1) & (f[:, 4] <= last_word) & (size[ix] - f[:, 3] >= 2)
        whose.append(np.full(ok.sum(), i))
        which.append(ix[ok])
        read.append(f[ok])
    i, ix, f = np.concatenate(whose), np.concatenate(which), np.concatenate(read)
    x = pd.DataFrame({"new": i, "spell": ix, "ticker": s["ticker"].to_numpy()[ix], "n_start": f[:, 0], "n_next": f[:, 1], "n_bones": f[:, 2],
                      "n_lost": f[:, 3], "first_word": f[:, 4], "length": size[ix]})
    words = [name_words(n) for n in new["name"]]
    initials = ["".join(w[0] for w in k) for k in words]
    upper = new["name"].str.upper()
    x["n_words"] = np.array([len(k) for k in words])[i]
    x["share_starts"] = x["n_start"] / x["n_words"]
    x["is_prefix"] = [words[k][0].startswith(t) for k, t in zip(i, x["ticker"])]
    x["is_initials"] = [initials[k].startswith(t) for k, t in zip(i, x["ticker"])]
    x["zipf"] = np.array([zipf_frequency(t.lower(), "en") for t in s["ticker"]])[ix]
    x["spac"] = upper.str.contains("ACQUI").to_numpy()[i]
    x["fund"] = upper.str.contains(r"\bFUND|\bETF|\bTRUST\b").to_numpy()[i]
    x["bank"] = upper.str.contains(r"\bBANC|\bBANK|\bFINANCIAL").to_numpy()[i]
    x["quality"] = 10 * x["n_lost"] - x["n_start"] - 0.5 * x["n_next"]
    x["rank"], x["n_rivals"] = place_among_free(x["new"], x["quality"], a[ix] <= new["day"].to_numpy()[i])
    x["years_free"] = np.maximum((new["day"].to_numpy()[i] - a[ix]) / np.timedelta64(1, "D"), 0) / 365.25
    x["house_funds"] = np.log1p(new["house_funds"].to_numpy()[i])
    x[PAIR_FEATURES] = x[PAIR_FEATURES].astype("float32")
    x["day"], x["key"] = new["day"].to_numpy()[x["new"]], new["key"].to_numpy()[x["new"]]
    x["a"], x["b"] = a[x["spell"]], b[x["spell"]]
    return x


def add_outcome(x: pd.DataFrame, listed: pd.DataFrame) -> pd.DataFrame:
    """taken: this newcomer took this ticker within a year. listed: first day of any security of the newcomer.
    choice: nobody else had taken the ticker before that day. Pairs whose ticker was set free only after it are left out. Often
    it is the newcomer's own ticker, given up a few months later: Marquee Raine took MRAC in 2020 and left it in 2021."""
    m = x[["key", "ticker", "day"]].reset_index().merge(listed, on=["key", "ticker"])
    m = m[(m["start"] > m["day"]) & (m["start"] <= m["day"] + pd.Timedelta(days=WAIT))]
    x["taken"] = x.index.isin(m["index"])
    x["waited"] = (m.groupby("index")["start"].min() - x["day"].loc[m["index"].unique()]).dt.days.reindex(x.index)
    x["listed"] = x["key"].map(listed.groupby("key")["start"].min())
    on = x["listed"].where(x["listed"] > x["day"]).where(~x["taken"], x["day"] + pd.to_timedelta(x["waited"], unit="D"))
    x["choice"] = x["taken"] | ~(x["b"] < on)
    return x[~(x["a"] > on)].reset_index(drop=True)


# ---------- the model, one per year ----------

def fit(x: pd.DataFrame) -> xgb.Booster:
    device = os.environ.get("XGB_DEVICE", "cpu")
    return xgb.train({**HP, "seed": 7, "nthread": 8, "device": device}, xgb.DMatrix(x[PAIR_FEATURES], label=x["taken"]), ROUNDS)


def share_listed(waited: pd.Series) -> np.ndarray:
    """Share[a]: of the newcomers that took a ticker, those that had done so a days after their first report."""
    return np.array([(waited <= a).mean() for a in range(WAIT + 1)])


def models_by_year(x: pd.DataFrame) -> tuple[dict[int, xgb.Booster], dict[int, np.ndarray]]:
    """For each year, a model and a clock that end one year of waiting before it."""
    models, clock = {}, {}
    for year in range(FIRST_MODEL, x["day"].max().year + 2):
        past = x[x["day"] < pd.Timestamp(f"{year}-01-01") - pd.Timedelta(days=WAIT)]
        if past["taken"].sum() >= 30:
            models[year], clock[year] = fit(past), share_listed(past.loc[past["taken"], "waited"])
    return models, clock


def score(x: pd.DataFrame, models: dict[int, xgb.Booster]) -> pd.DataFrame:
    """Chance of each pair for each year in which it can count."""
    parts = []
    for year, model in models.items():
        start = pd.Timestamp(f"{year}-01-01")
        now = x[(x["day"] >= start - pd.Timedelta(days=WAIT)) & (x["day"] < start + pd.Timedelta(days=366))]
        if len(now):
            parts.append(now[["ticker", "key", "day", "a", "listed", "taken", "choice"]].assign(year=year, p=model.predict(xgb.DMatrix(now[PAIR_FEATURES]))))
    return pd.concat(parts, ignore_index=True)


def on_day(rows: pd.DataFrame, scored: pd.DataFrame, clock: dict[int, np.ndarray], prefix: str = "match_", day_col: str = "landmark_day") -> pd.DataFrame:
    """Six variables for each ticker on its day: newcomers of the last year that are not on an exchange yet."""
    names = [prefix + c for c in MATCH]
    k = pd.DataFrame({"row": np.arange(len(rows)), "ticker": rows["ticker"].to_numpy(), "on": pd.to_datetime(rows[day_col]).to_numpy()})
    k["year"] = k["on"].dt.year
    m = k.merge(scored[["ticker", "key", "year", "day", "a", "listed", "p"]], on=["ticker", "year"])
    m = m[m["a"] <= m["on"]].sort_values("a", kind="stable").drop_duplicates(["row", "key"], keep="last")       # not a later time the ticker was free
    m = m[(m["day"] <= m["on"]) & (m["day"] > m["on"] - pd.Timedelta(days=WAIT)) & ~(m["listed"] <= m["on"])]
    m["age"] = (m["on"] - m["day"]).dt.days
    share = np.array([clock[y] for y in sorted(clock)])
    line, age = m["year"].to_numpy() - min(clock), m["age"].to_numpy()
    m["next"] = m["p"] * (share[line, np.minimum(age + HORIZON, WAIT)] - share[line, age])
    g, near = m.groupby("row"), m[m["age"] <= 90].groupby("row")
    best = m.sort_values("p").drop_duplicates("row", keep="last").set_index("row")
    out = pd.DataFrame(0.0, index=k["row"], columns=names)
    out[prefix + "next"] = g["next"].sum().reindex(out.index, fill_value=0)
    out[prefix + "90d"] = near["p"].sum().reindex(out.index, fill_value=0)
    out[prefix + "1y"] = g["p"].sum().reindex(out.index, fill_value=0)
    out[prefix + "best"] = best["p"].reindex(out.index, fill_value=0)
    out[prefix + "n"] = np.log1p(g.size().reindex(out.index, fill_value=0))
    out[prefix + "age"] = best["age"].reindex(out.index, fill_value=WAIT)
    out[k["year"].to_numpy() < min(clock)] = np.nan
    return out.astype("float32").set_index(rows.index)


def check(scored: pd.DataFrame) -> dict:
    """How good is the guess itself? For the newcomers that took a free ticker that their name can give: its place among those."""
    s = scored[scored["day"].dt.year.eq(scored["year"] - 1) & scored["choice"]].copy()             # one line per pair, from the first model that never saw it
    s["place"] = s.groupby("key")["p"].rank(ascending=False, method="first")
    s["n"] = s.groupby("key")["p"].transform("size")
    t = s[s["taken"]]
    by = t.groupby(t["day"].dt.year // 5 * 5)["place"]
    return {"newcomers_that_took_a_free_ticker": int(len(t)), "median_choices": float(t["n"].median()), "first": round(float((t["place"] == 1).mean()), 3),
            "first_5": round(float((t["place"] <= 5).mean()), 3), "first_by_period": {str(k): round(float((v == 1).mean()), 3) for k, v in by}}


def share_readable(new: pd.DataFrame, spells: pd.DataFrame, listed: pd.DataFrame, x: pd.DataFrame) -> float:
    """Of the newcomers that took a free ticker within a year, those whose name can give it (BEAM yes, CART for Maplebear no)."""
    m = new[["key", "day"]].merge(listed, on="key")
    m = m[(m["start"] > m["day"]) & (m["start"] <= m["day"] + pd.Timedelta(days=WAIT))].merge(spells, on="ticker")
    m = m[(m["a"] <= m["start"]) & (m["b"] >= m["start"])].drop_duplicates(["key", "ticker"])
    found = m.merge(x.loc[x["taken"], ["key", "ticker"]].drop_duplicates(), on=["key", "ticker"])
    return round(len(found) / len(m), 3)


def main() -> None:
    d = pd.read_parquet(HERE / "dynamic_rows.parquet", columns=["ticker", "landmark_day"])
    spells, parts, result, kept = free_spells(), [], {}, []
    companies, (funds, fund_listings) = newcomers(), new_funds()
    for kind, prefix, new, listed in (("company", "match_", companies, listings(companies)), ("fund", "fund_", funds, fund_listings)):
        x = add_outcome(pairs(new, spells, LAST_WORD[kind]), listed)
        models, clock = models_by_year(x)
        scored = score(x, models)
        result[kind] = {"newcomers": len(new), "pairs": len(x), **check(scored), "readable": share_readable(new, spells, listed, x)}
        print(kind, json.dumps(result[kind]), flush=True)
        parts.append(on_day(d, scored, clock, prefix))
        kept.append(scored.merge(new[["key", "name"]], on="key").assign(kind=kind, key=lambda t: t["key"].astype(str)))
    pd.concat(kept, ignore_index=True).to_parquet(PAIRS, index=False)
    out = pd.concat([d, *parts], axis=1)
    out["units_trade"] = mk.units_trade(d["ticker"], d["landmark_day"], pd.read_parquet(ROOT / "data" / "release" / "identity.parquet"))
    out.to_parquet(OUT, index=False)
    CHECK.write_text(json.dumps(result, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
