"""Days a ticker was seen trading, from sources that carry no issuer identifier.

FINRA daily short-volume files (since 2009-08-03) and Nasdaq Reg SHO threshold lists
(since 2005-01-07) say that a symbol existed on given days. They date a ticker; they do
not say who owned it. The build uses them to replace placed dates by observed ones.
"""
from __future__ import annotations

from datetime import date

import pandas as pd

from . import config

FILES = ("finra_traded_runs.parquet", "regsho_evidence.parquet")
CLUSTER_GAP_DAYS = 180          # two sightings further apart may be two different issuers
FINRA_FIRST_DAY = "2009-08-03"  # a cluster starting here is left-censored, not a first trading day


def _gap(a: str, b: str) -> int:
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def clusters(spans, max_gap_days: int = CLUSTER_GAP_DAYS) -> list[tuple[str, str]]:
    """Merge (first, last) spans separated by at most max_gap_days."""
    out: list[tuple[str, str]] = []
    for first, last in sorted(spans):
        if out and _gap(out[-1][1], first) <= max_gap_days:
            out[-1] = (out[-1][0], max(out[-1][1], last))
        else:
            out.append((first, last))
    return out


def best_cluster(found: list[tuple[str, str]], first: str, last: str) -> tuple[str, str] | None:
    """The cluster sharing the most days with [first, last]; None when none overlaps."""
    best, best_days = None, 0
    for a, b in found:
        lo, hi = max(a, first), min(b, last)
        if lo <= hi and _gap(lo, hi) + 1 > best_days:
            best, best_days = (a, b), _gap(lo, hi) + 1
    return best


def load(folder=None) -> dict[str, list[tuple[str, str]]]:
    """ticker -> clusters of days it was seen. Missing files are skipped."""
    folder = folder or config.OUT
    spans: dict[str, list[tuple[str, str]]] = {}
    for name in FILES:
        path = folder / name
        if not path.exists():
            continue
        frame = pd.read_parquet(path, columns=["ticker", "first_date", "last_date"])
        for ticker, first, last in frame.itertuples(index=False, name=None):
            spans.setdefault(ticker, []).append((first, last))
    return {ticker: clusters(found) for ticker, found in spans.items()}
