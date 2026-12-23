"""The final model and its variables on any day, for the daily list and for its record since the freeze.

The model is the mean of three boosters that differ only by their random seed, as in experiments.py.

Same functions as for the training rows. Only the inputs differ: the newcomers come from the small daily index of the SEC
(collect_newcomers.py), and the listings since the last training day are added to the table of that day.
The model that reads names is not trained again: predict_now.py saves it with its clock.
"""
from __future__ import annotations

import json
from functools import lru_cache

import numpy as np
import pandas as pd
import xgboost as xgb

import adoption_features as af
import make_dataset as mk
import matchmaker as mm
import private_fit as pf
import unicorn_fit as uf

WATCH = mk.HERE / "watch"
MODEL, SEEDS, SEED = "model_{}.json", 3, 7
NEWCOMERS, NAME_MODEL, CLOCK = WATCH / "newcomers.parquet", WATCH / "name_model.json", WATCH / "name_clock.json"
SPELLS = WATCH / "spells.parquet"          # every time a ticker was free, up to the freeze
NEEDS_IDENTITY = set(af.FEATURES) | set(mm.FEATURES)


def fit(x: pd.DataFrame, y: pd.Series, hp: dict) -> list[xgb.Booster]:
    params = {"objective": "binary:logistic", "nthread": 12, **{k: v for k, v in hp.items() if k != "rounds"}}
    past = xgb.DMatrix(x, label=y)
    return [xgb.train({**params, "seed": SEED + s}, past, hp["rounds"]) for s in range(SEEDS)]


def predict(model: list[xgb.Booster], x: pd.DataFrame) -> np.ndarray:
    m = xgb.DMatrix(x)
    return np.mean([b.predict(m) for b in model], axis=0)


def load_model() -> list[xgb.Booster]:
    model = [xgb.Booster() for _ in range(SEEDS)]
    for i, b in enumerate(model):
        b.load_model(WATCH / MODEL.format(i + 1))
    return model


@lru_cache(maxsize=1)
def tables() -> tuple[pd.DataFrame, pd.DataFrame]:
    """(new securities with day, name and kind; listings of each company), up to today."""
    d = pd.read_parquet(mk.ROOT / "data" / "release" / "identity.parquet")
    late = d[(d["valid_from"] > mk.LAST_DAY) & d["exchange_group"].isin(mk.LISTED) & d["ticker"].str.match(mk.PLAIN)]
    late = late[~mk.goes_on_from(late, d)]
    kind = [mk.holder_kind(t, c, n) for t, c, n in zip(late["sec_type"].fillna(""), late["security_class"].fillna(""), late["issuer_name"].fillna(""))]
    late = late.assign(kind=kind, day=pd.to_datetime(late["valid_from"]))
    new = pd.concat([af.newcomers(), late[late["kind"].ne("other_security")].rename(columns={"issuer_name": "name"})[["ticker", "day", "name", "kind"]]])
    return new.sort_values("day", ignore_index=True), mm.listings(mm.newcomers(NEWCOMERS), late=True)


@lru_cache(maxsize=1)
def name_model() -> tuple[xgb.Booster, np.ndarray]:
    booster = xgb.Booster()
    booster.load_model(NAME_MODEL)
    return booster, np.array(json.loads(CLOCK.read_text(encoding="utf-8")))


def matches(x: pd.DataFrame, day: pd.Timestamp) -> pd.DataFrame:
    """Every newcomer of the last year with the free tickers of the list that its name can give, and the chance of each."""
    new = mm.newcomers(NEWCOMERS)
    new = new[(new["day"] <= day) & (new["day"] > day - pd.Timedelta(days=mm.WAIT))].reset_index(drop=True)
    booster, _ = name_model()
    m = mm.add_outcome(mm.pairs(new, pd.read_parquet(SPELLS)), tables()[1])       # with the tickers taken since: they were a choice too
    m = m[~(m["listed"] <= day) & m["ticker"].isin(x["ticker"]) & m["b"].dt.year.eq(2099)].reset_index(drop=True)
    names = new["name"].to_numpy()[m["new"]]
    return m[["ticker", "key", "day", "a", "listed"]].assign(name=names, year=day.year, p=booster.predict(xgb.DMatrix(m[mm.PAIR_FEATURES])))


def compute(x: pd.DataFrame, day: pd.Timestamp, need: set[str], u_table=None) -> pd.DataFrame:
    """`x` has ticker, release_day, holder_cik and the variables fixed at the release. Adds those that move with time."""
    x = x.copy().reset_index(drop=True)
    x["years_free"] = (day - pd.to_datetime(x["release_day"])).dt.days / 365.25
    x["day"] = np.full(len(x), day.to_datetime64(), dtype="datetime64[ns]")
    parts = [x]
    if need & set(uf.FEATURES):
        parts.append(uf.compute(x, "day", u_table))
    if need & set(pf.FEATURES):
        parts.append(pf.compute(x[["ticker", "day", "holder_cik"]], "day", "holder_cik", daily=True).reset_index(drop=True))
    if need & set(af.FEATURES):
        parts.append(af.compute(x, "day", tables()[0], NEWCOMERS))
    if need & set(mm.FEATURES):
        parts.append(mm.on_day(x, matches(x, day), {day.year: name_model()[1]}, day_col="day"))
    return pd.concat(parts, axis=1)
