"""Dated identity events (symbol changes, name changes, delistings...) per source."""
from __future__ import annotations

import re
from datetime import date

import pandas as pd

from . import config, symbols

EVENT_COLS = ["date", "event_type", "old_ticker", "new_ticker", "cik", "old_name", "new_name",
              "form", "reason", "source"]


def valid_date_mask(values: pd.Series) -> pd.Series:
    """True only for an actual ISO calendar date, not URLs, blanks or timestamps."""
    def valid(value: str) -> bool:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            return False
        try:
            date.fromisoformat(value)
            return True
        except ValueError:
            return False
    return values.fillna("").astype(str).map(valid)


def _normalize(frame: pd.DataFrame, source: str) -> pd.DataFrame:
    out = frame.reindex(columns=EVENT_COLS).fillna("").astype(str)
    out["source"] = source
    out["cik"] = out["cik"].str.replace(r"\.0$", "", regex=True).str.lstrip("0")
    for col in ("old_ticker", "new_ticker"):
        out[col] = out[col].map(symbols.canonical)
    if source == "change_pages":
        # These retrospective rows can pair an old symbol with a much later
        # descendant and can use a name/announcement day as a trading-change day.
        # Preserve the literal provider claim, but do not pin an exact boundary
        # until an independently attributed primary action is stored separately.
        retrospective = out["reason"].str.fullmatch(r"archived page cdx_stockanalysis", case=False)
        mask = retrospective & out["event_type"].eq("symbol_change")
        out.loc[mask, "event_type"] = "symbol_change_unconfirmed"
        # A bounded audit can retain individual unsupported secondary claims
        # without changing the native store or trusting them as exact actions.
        reference = config.DATA / "reference/secondary_event_quarantine.csv"
        if reference.exists():
            keys = ["date", "old_ticker", "new_ticker", "reason"]
            quarantined = pd.read_csv(reference, dtype=str, keep_default_na=False)
            quarantined = quarantined[quarantined["source"].eq(source)]
            blocked = set(quarantined[keys].itertuples(index=False, name=None))
            matched = pd.Series([tuple(row) in blocked for row in out[keys].itertuples(index=False, name=None)], index=out.index)
            out.loc[matched & out["event_type"].eq("symbol_change"), "event_type"] = "symbol_change_unconfirmed"
    # The former API parser saved announcement dates under `date`. Historical
    # text archives (through 2018) already use effective dates. Retain the API
    # observations as unconfirmed evidence until the day is fetched again.
    if source == "finra_daily_list":
        # API history begins in October 2018 and overlaps the final text
        # archives. Standard API reason labels identify those overlap rows;
        # archive comments remain untouched unless equally ambiguous.
        api_label = out["reason"].str.match(
            r"^(?:Addition|Deletion|Inactive Security|Symbol Change|Name Change|"
            r"Name/CUSIP Change|Symbol/CUSIP Change|Name/Symbol/CUSIP Change|"
            r"Name/Symbol Change|Market Center Change.*|Acquisition/Merger/Amalgamation|"
            r"Bankruptcy Filed|Reverse Split.*Change)$", case=False)
        api_era = out["date"].ge("2019-01-01") | (out["date"].ge("2018-10-01") & api_label)
        legacy = (api_era &
                  ~out["reason"].str.contains(r"effective_date=\d{4}-\d{2}-\d{2}", regex=True) &
                  ~out["event_type"].str.endswith("_unconfirmed"))
        out.loc[legacy, "event_type"] += "_unconfirmed"
    return out


def conform(frame: pd.DataFrame, source: str) -> pd.DataFrame:
    out = _normalize(frame, source)
    return out[valid_date_mask(out["date"])].drop_duplicates(EVENT_COLS).reset_index(drop=True)


def load(source: str) -> pd.DataFrame:
    path = config.EVENTS / f"{source}.parquet"
    return conform(pd.read_parquet(path), source) if path.exists() else pd.DataFrame(columns=EVENT_COLS)


def upsert(source: str, new: pd.DataFrame) -> int:
    """Add rows not already stored; returns the number of new rows."""
    path = config.EVENTS / f"{source}.parquet"
    raw_old = pd.read_parquet(path) if path.exists() else pd.DataFrame(columns=EVENT_COLS)
    raw = _normalize(pd.concat([raw_old, new], ignore_index=True), source)
    invalid = raw[~valid_date_mask(raw["date"])].drop_duplicates(EVENT_COLS)
    if not invalid.empty:
        quarantine = config.RAW / "quarantine" / f"events_{source}.parquet"
        quarantine.parent.mkdir(parents=True, exist_ok=True)
        prior = pd.read_parquet(quarantine) if quarantine.exists() else pd.DataFrame(columns=EVENT_COLS)
        config.write_parquet_atomic(pd.concat([prior, invalid], ignore_index=True).drop_duplicates(EVENT_COLS), quarantine)
    old = conform(raw_old, source)
    new = conform(new, source)
    both = pd.concat([old, new], ignore_index=True).drop_duplicates(EVENT_COLS)
    both = both.sort_values(["date", "old_ticker", "new_ticker", "cik"]).reset_index(drop=True)
    config.write_parquet_atomic(both, config.EVENTS / f"{source}.parquet")
    return len(both) - len(old)


def load_all() -> pd.DataFrame:
    parts = [load(p.stem) for p in sorted(config.EVENTS.glob("*.parquet"))]  # .tmp excluded
    if not parts:
        return pd.DataFrame(columns=EVENT_COLS)
    out = pd.concat(parts, ignore_index=True)
    for col in ("old_ticker", "new_ticker"):                 # older stores: other spellings
        out[col] = out[col].fillna("").astype(str).map(symbols.canonical)
    return out
