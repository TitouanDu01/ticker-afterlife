"""Unicorns (private companies worth USD 1bn+) whose name fits a free symbol, as known on a day.

Source: unicorns.parquet (collect_unicorns.py), the Wikipedia list as it stood at each quarter end.
On day L we use the latest snapshot dated on or before L, never a later one.

Two ways a name can fit symbol T:
- prefix: the first meaningful word, or the initials of the words, start with T
  (Snowflake -> SNOW, Coinbase -> COIN);
- letters: the letters of T appear in order in the first word, starting with its first
  letter (Rivian -> RIVN, Airbnb -> ABNB, Reddit -> RDDT). Only for symbols of 3+ letters,
  shorter ones fit almost every name.
Before the first snapshot (end of 2016) the features are missing (NaN), not zero.
"""
from __future__ import annotations

import re
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

from private_fit import words

HERE = Path(__file__).resolve().parent
UNICORNS = HERE / "unicorns.parquet"
MAX_LEN = 5
FEATURES = ["u_prefix_n", "u_letters_n", "u_log_max_val", "u_new_1y", "u_any"]


def name_keys(name: str) -> tuple[set[str], set[str]]:
    """Symbols a company name fits: (prefix fits, in-order-letters fits).
    A name written in one word with capitals inside (PagerDuty, GitLab) is read both ways."""
    p, l = _keys(name)
    split = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", str(name))
    if split != name:
        p2, l2 = _keys(split)
        p, l = p | p2, l | l2
    return p, l - p


def _keys(name: str) -> tuple[set[str], set[str]]:
    w = words(name)
    if not w:
        return set(), set()
    first, init = w[0], "".join(x[0] for x in w)
    prefix = {first[:n] for n in range(1, MAX_LEN + 1) if len(first) >= n}
    prefix |= {init[:n] for n in range(1, MAX_LEN + 1) if len(init) >= n}
    letters = set()
    head, rest = first[0], first[1:12]
    for n in range(2, MAX_LEN):                       # symbol length n + 1 = 3..5
        for pos in combinations(range(len(rest)), n):
            letters.add(head + "".join(rest[i] for i in pos))
    return prefix, letters - prefix


def table(u: pd.DataFrame | None = None) -> pd.DataFrame:
    """(snapshot, key) -> features, for every symbol that some unicorn of that snapshot fits."""
    u = pd.read_parquet(UNICORNS) if u is None else u
    u = u.copy()
    u["first_seen"] = u.groupby("name")["snapshot"].transform("min")
    keys = []
    for name in u["name"].unique():
        p, l = name_keys(name)
        keys += [(name, k, 1) for k in p] + [(name, k, 0) for k in l]
    k = pd.DataFrame(keys, columns=["name", "key", "is_prefix"])
    m = u.merge(k, on="name")
    m["new"] = (m["snapshot"] - m["first_seen"]).dt.days < 365
    g = m.groupby(["snapshot", "key"])
    out = pd.DataFrame({
        "u_prefix_n": g["is_prefix"].sum(),
        "u_letters_n": g["is_prefix"].size() - g["is_prefix"].sum(),
        "u_log_max_val": np.log1p(g["valuation_bn"].max().fillna(1.0)),
        "u_new_1y": g["new"].sum(),
    }).reset_index()
    out["u_any"] = 1.0
    out["u_new_1y"] = out["u_new_1y"].where(out["snapshot"] >= u["snapshot"].min() + pd.Timedelta(days=365))      # nobody knows before
    return out


def compute(rows: pd.DataFrame, day_col: str, t: pd.DataFrame | None = None) -> pd.DataFrame:
    """Features for rows with columns ticker and day_col (same order as rows)."""
    t = table() if t is None else t
    snaps = np.sort(t["snapshot"].unique())
    day = pd.to_datetime(rows[day_col]).to_numpy()
    i = np.searchsorted(snaps, day, side="right") - 1
    snap = np.where(i >= 0, snaps[np.clip(i, 0, None)], np.datetime64("NaT"))
    k = pd.DataFrame({"key": rows["ticker"].astype(str).str.upper().to_numpy(), "snapshot": snap,
                      "row": np.arange(len(rows))})
    f = k.merge(t, on=["snapshot", "key"], how="left").sort_values("row")
    f = f[FEATURES].fillna(0.0).reset_index(drop=True)
    f.loc[np.isin(snap, t.loc[t["u_new_1y"].isna(), "snapshot"].unique()), "u_new_1y"] = np.nan
    f.loc[i < 0, FEATURES] = np.nan                    # before the first snapshot: unknown
    return f.set_index(rows.index)
