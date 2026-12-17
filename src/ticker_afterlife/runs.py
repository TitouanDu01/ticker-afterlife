"""Observation runs: a compact, append-friendly store of daily snapshots.

A run is one (ticker, cik, figi, name-if-no-cik) key seen in consecutive
snapshots of one source. Instead of storing 10,000 rows per source per day we
store one row per run: first_seen, last_seen, n_obs. A key absent from one
snapshot and back later starts a new run, so gaps stay visible.
"""
from __future__ import annotations

import json
import os
from datetime import date

import pandas as pd

from . import config, symbols

OBS_COLS = ["ticker", "cik", "name", "exchange", "sec_type", "figi"]
RUN_COLS = ["source", "ticker", "cik", "figi", "key_name", "name", "exchange", "sec_type",
            "first_seen", "last_seen", "n_obs"]


def _clean(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.reindex(columns=OBS_COLS).fillna("").astype(str)
    glued = [symbols.split_glued(t) for t in out["ticker"]]          # 'ACEL/ALFACELL CORP' rows
    out["ticker"] = [g[0] for g in glued]
    out["name"] = [n or g[1] for n, g in zip(out["name"], glued)]
    out["ticker"] = out["ticker"].map(symbols.canonical)
    footer = out["ticker"].eq("FILE") & out["name"].str.match(r"(?i)^\s*CREATION\s+TIME\s*:")
    out = out[~footer].copy()
    out = out.astype(str)                                       # empty snapshots: keep str dtype
    out["cik"] = out["cik"].str.lstrip("0")
    # name enters the key only for sources without a CIK (Nasdaq directory)
    out["key_name"] = out["name"].where(out["cik"].eq(""), "").str.upper().str.strip()
    return out[out["ticker"].ne("")].drop_duplicates(["ticker", "cik", "figi", "key_name"])


KEY = ["ticker", "cik", "figi", "key_name"]


def runs_from_snapshots(source: str, snapshots: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Build runs from {iso_date: observations} (any order)."""
    dates = sorted(snapshots)
    if not dates:
        return pd.DataFrame(columns=RUN_COLS)
    idx = {d: i for i, d in enumerate(dates)}
    parts = []
    for d in dates:
        obs = _clean(snapshots[d])
        obs["date"], obs["i"] = d, idx[d]
        parts.append(obs)
    allobs = pd.concat(parts, ignore_index=True).sort_values(KEY + ["i"])
    new_run = allobs.groupby(KEY, sort=False)["i"].diff().ne(1)
    allobs["run"] = new_run.cumsum()
    agg = allobs.groupby("run").agg(
        ticker=("ticker", "first"), cik=("cik", "first"), figi=("figi", "first"),
        key_name=("key_name", "first"), name=("name", "last"), exchange=("exchange", "last"),
        sec_type=("sec_type", "last"), first_seen=("date", "first"), last_seen=("date", "last"),
        n_obs=("i", "size"))
    agg.insert(0, "source", source)
    return agg.reset_index(drop=True)[RUN_COLS]


def extend_runs(runs: pd.DataFrame, prev_date: str | None, new_date: str,
                obs: pd.DataFrame, source: str) -> pd.DataFrame:
    """Return a new runs table with one more snapshot (new_date > prev_date)."""
    if prev_date is not None and new_date <= prev_date:
        raise ValueError(f"{source}: snapshot {new_date} is not after {prev_date}")
    obs = _clean(obs)
    runs = runs.reindex(columns=RUN_COLS).copy()
    is_open = runs["last_seen"].eq(prev_date) if prev_date else pd.Series(False, index=runs.index)
    open_runs = runs[is_open].reset_index()
    merged = obs.merge(open_runs[KEY + ["index"]], on=KEY, how="left")
    hit = merged[merged["index"].notna()]
    ix = hit["index"].astype(int).to_numpy()
    runs.loc[ix, "last_seen"] = new_date
    runs.loc[ix, "n_obs"] = runs.loc[ix, "n_obs"].astype(int) + 1
    runs.loc[ix, "name"] = hit["name"].to_numpy()
    runs.loc[ix, "exchange"] = hit["exchange"].to_numpy()
    runs.loc[ix, "sec_type"] = hit["sec_type"].to_numpy()
    fresh = merged[merged["index"].isna()].drop(columns="index")
    fresh = fresh.assign(source=source, first_seen=new_date, last_seen=new_date, n_obs=1)
    return pd.concat([runs, fresh[RUN_COLS]], ignore_index=True)


# ---------- persistence ----------

def _state_path():
    return config.STATE / "snapshots.json"


def load_state() -> dict:
    path = _state_path()
    return json.loads(path.read_text()) if path.exists() else {}


def save_state(state: dict) -> None:
    path = _state_path()
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, indent=1, sort_keys=True))
    os.replace(tmp, path)                                      # never a half-written state file


def load_runs(source: str) -> pd.DataFrame:
    path = config.RUNS / f"{source}.parquet"
    if not path.exists():
        return pd.DataFrame(columns=RUN_COLS)
    runs = pd.read_parquet(path)
    runs["ticker"] = runs["ticker"].map(symbols.canonical)       # older stores: other spellings
    footer = runs["ticker"].eq("FILE") & runs["name"].fillna("").str.match(r"(?i)^\s*CREATION\s+TIME\s*:")
    return runs[runs["ticker"].ne("") & ~footer]


def save_runs(source: str, runs: pd.DataFrame) -> None:
    runs = runs.sort_values(["ticker", "first_seen", "cik"]).reset_index(drop=True)
    runs["n_obs"] = runs["n_obs"].astype(int)
    config.write_parquet_atomic(runs, config.RUNS / f"{source}.parquet")


def add_snapshot(source: str, day: str, obs: pd.DataFrame) -> bool:
    """Append today's snapshot to a daily source. Returns False if already stored."""
    state = load_state()
    if date.fromisoformat(day).isoformat() != day:
        raise ValueError("snapshot day must be an ISO calendar date")
    dates = state.get(source, {}).get("dates", [])
    if dates and day <= dates[-1]:
        return False
    stored = load_runs(source)
    previous = dates[-1] if dates else None
    if not stored.empty and (previous is None or stored["last_seen"].max() > previous):
        raise RuntimeError(f"{source}: runs are ahead of snapshot state; repair the interrupted update before appending")
    obs = _clean(obs)
    if previous and not stored.empty:
        prior_count = stored.loc[stored["last_seen"].eq(previous), "ticker"].nunique()
        new_count = obs["ticker"].nunique()
        if prior_count >= 500 and new_count < prior_count * 0.8:
            raise ValueError(f"{source}: snapshot rejected: {new_count} tickers versus {prior_count} previously (possible truncated file)")
    runs = extend_runs(stored, previous, day, obs, source)
    save_runs(source, runs)
    state.setdefault(source, {})["dates"] = dates + [day]
    save_state(state)
    return True


def compile_source(source: str, snapshots: dict[str, pd.DataFrame]) -> None:
    """Rebuild a backfill source from its full set of snapshots."""
    save_runs(source, runs_from_snapshots(source, snapshots))
    state = load_state()
    state.setdefault(source, {})["dates"] = sorted(snapshots)
    save_state(state)
