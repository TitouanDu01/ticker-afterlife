"""Issuer-name matching for sources without a CIK (Nasdaq directory, FINRA).

`name_score` is the rule-based similarity used by the build. `ml.py` trains a
classifier on pairs whose answer is known (same ticker + date in two CIK
sources) and can replace it; see docs/METHOD.md.
"""
from __future__ import annotations

import re
from datetime import date

import pandas as pd
from rapidfuzz import fuzz

# Words describing the security or the legal form, not the company.
_NOISE = r"""\b(COMMON|STOCK|STK|SHARES?|SHS|ORDINARY|ORD|CLASS|CL|SERIES|SER|[A-C]|NEW|
DEPOSITARY|DEPOSITORY|AMERICAN|ADS|ADR|EACH|REPRESENTING|SPONSORED|SPON|UNITS?|WARRANTS?|
RIGHTS?|PREFERRED|PFD|NON|CUMULATIVE|PAR|VALUE|USD|\$?\d+(\.\d+)?|INC|INCORPORATED|CORP|
CORPORATION|CO|COMPANY|LTD|LIMITED|PLC|LLC|LP|L\.P|NV|N\.V|SA|S\.A|AG|SE|HOLDINGS?|HLDGS|
GROUP|GRP|THE|TRUST|BENEFICIAL|INTEREST|COM|DE|NV|DEL|MD|BERMUDA|CAYMAN)\b"""
_NOISE_RE = re.compile(_NOISE, re.X)


def normalize_name(name: str) -> str:
    text = re.sub(r"[^A-Z0-9 ]", " ", str(name).upper().replace("&", " AND "))
    text = _NOISE_RE.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def name_score(a: str, b: str) -> float:
    """0..1 similarity of two issuer names after removing security / legal words."""
    na, nb = normalize_name(a), normalize_name(b)
    if not na or not nb:
        return 0.0
    return max(fuzz.token_set_ratio(na, nb), fuzz.partial_ratio(na, nb) * 0.95) / 100


MATCH_THRESHOLD = 0.80


def attach_name_sources(identity: pd.DataFrame, run_tables: list[pd.DataFrame]) -> pd.DataFrame:
    """Add Nasdaq-directory evidence to identity rows of the same ticker and period.

    Adds columns: name_source_hits (runs that agree), name_source_conflicts (overlapping
    runs whose name disagrees), exchange filled from Nasdaq when missing.
    """
    runs = pd.concat([r for r in run_tables if not r.empty], ignore_index=True) if any(
        not r.empty for r in run_tables) else pd.DataFrame()
    identity = identity.copy()
    identity["name_source_hits"] = 0
    identity["name_source_conflicts"] = 0
    if runs.empty or identity.empty:
        return identity
    today = date.today().isoformat()
    ident = identity.reset_index().rename(columns={"index": "row"})
    ident["vt"] = ident["valid_to"].fillna(today)
    pairs = runs[["ticker", "name", "exchange", "first_seen", "last_seen", "source"]].merge(
        ident[["row", "ticker", "issuer_name", "names_seen", "valid_from", "vt"]], on="ticker")
    pairs = pairs[(pairs["first_seen"] <= pairs["vt"]) & (pairs["last_seen"] >= pairs["valid_from"])]
    if pairs.empty:
        return identity
    # A trust CIK may cover hundreds of funds; names_seen is a short issuer-wide
    # sample and can omit this particular ticker's own name entirely.
    pairs["score"] = [max((name_score(n, c) for c in [own, *str(cands).split(" | ")] if c), default=0.0)
                      for n, own, cands in zip(pairs["name"], pairs["issuer_name"], pairs["names_seen"])]
    pairs["agree"] = pairs["score"] >= MATCH_THRESHOLD
    hits = pairs.groupby("row")["agree"].agg(["sum", "size"])
    identity.loc[hits.index, "name_source_hits"] = hits["sum"].astype(int)
    identity.loc[hits.index, "name_source_conflicts"] = (hits["size"] - hits["sum"]).astype(int)
    exch = pairs[pairs["agree"]].sort_values("last_seen").groupby("row")["exchange"].last()
    missing = identity.loc[exch.index, "exchange"].eq("")
    identity.loc[exch.index[missing.to_numpy()], "exchange"] = exch[missing.to_numpy()]
    agreed_src = pairs[pairs["agree"]].groupby("row")["source"].agg(lambda s: set(s))
    for row, srcs in agreed_src.items():
        merged = set(filter(None, identity.at[row, "sources"].split(","))) | srcs
        identity.at[row, "sources"] = ",".join(sorted(merged))
        identity.at[row, "n_sources"] = len(merged)
    return identity
