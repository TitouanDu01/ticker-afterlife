"""Ticker Afterlife ID (TAID): one stable number per listed stock line, kept across ticker changes.

A ticker belongs to a company for a while, then may go to another company. A TAID follows
the *stock*, not the symbol: Facebook FB -> META keeps one TAID; the ETF that later took FB
gets a new one. Like CRSP's PERMNO, it never changes and is never given to another stock.

How lines are formed (NYSE + NASDAQ stock periods, one issuer at a time, by start date):
a period joins an open line of the same issuer when the line has ended before the period
starts (5 days of tolerance) and one of these holds: same ticker; the line's last period
names this ticker as next_ticker; the period says it follows the same issuer or is a
successor; or the gap is at most MAX_GAP_DAYS. Periods of the same issuer that overlap in
time (two share classes, e.g. GOOG and GOOGL) start separate lines.

Stability: data/reference/taid_registry.csv keeps every TAID ever given with its issuer and
tickers. On each rebuild a line takes the registry TAID of the same issuer that shares the
most tickers with it; only new lines get new numbers. Numbers are never reused.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

TOLERANCE_DAYS = 5
MAX_GAP_DAYS = 400
PREFIX = "TA"
WIDTH = 7
REGISTRY_COLUMNS = ["taid", "issuer_id", "first_ticker", "first_valid_from", "tickers", "created_on"]


def _end(period: dict) -> pd.Timestamp:
    return pd.Timestamp(period["valid_to"]) if period["valid_to"] else pd.Timestamp.max


def _joins(line: list[dict], period: dict) -> bool:
    last = line[-1]
    if not last["valid_to"]:
        return False                                    # the line is still open: overlap
    gap = (pd.Timestamp(period["valid_from"]) - _end(last)).days
    if gap < -TOLERANCE_DAYS:
        return False
    if period["ticker"] in {p["ticker"] for p in line}:
        return True
    if last.get("next_ticker") == period["ticker"]:
        return True
    if period.get("relation_to_previous") in ("same_issuer", "successor"):
        return True
    return gap <= MAX_GAP_DAYS


def build_lines(periods: pd.DataFrame) -> list[list[dict]]:
    """Group the periods into stock lines (lists of period records, oldest first)."""
    lines: list[list[dict]] = []
    ordered = periods.assign(valid_to=periods["valid_to"].fillna("")).sort_values(["issuer_id", "valid_from", "ticker"])
    for _, group in ordered.groupby("issuer_id", sort=False):
        open_lines: list[list[dict]] = []
        for period in group.to_dict("records"):
            fits = [ln for ln in open_lines if _joins(ln, period)]
            if fits:
                same = [ln for ln in fits if period["ticker"] in {p["ticker"] for p in ln}]
                chosen = (same or sorted(fits, key=lambda ln: _end(ln[-1]))[-1:])[0]
                chosen.append(period)
            else:
                open_lines.append([period])
        lines.extend(open_lines)
    return merge_successors(lines)


def merge_successors(lines: list[list[dict]]) -> list[list[dict]]:
    """A holding-company reorganization (Google -> Alphabet, Exxon 2026) gives the stock a new
    CIK but the same ticker the next day: append the successor line to the old one."""
    by_ticker_end: dict[str, list[tuple[pd.Timestamp, int]]] = {}
    for k, line in enumerate(lines):
        last = line[-1]
        if last["valid_to"]:
            by_ticker_end.setdefault(last["ticker"], []).append((_end(last), k))
    parent = list(range(len(lines)))

    def root(k: int) -> int:
        while parent[k] != k:
            k = parent[k]
        return k

    for k, line in enumerate(lines):
        first = line[0]
        if first.get("relation_to_previous") != "successor":
            continue
        start = pd.Timestamp(first["valid_from"])
        options = [(start - end).days for end, _ in by_ticker_end.get(first["ticker"], [])]
        near = [(abs(gap), j) for gap, (_, j) in zip(options, by_ticker_end.get(first["ticker"], []))
                if -TOLERANCE_DAYS <= gap <= 31 and j != k]
        if near:
            j = root(min(near)[1])
            if j != root(k):
                parent[root(k)] = j
    merged: dict[int, list[dict]] = {}
    for k in range(len(lines)):
        merged.setdefault(root(k), []).extend(lines[k])
    return [sorted(line, key=lambda p: (p["valid_from"], p["ticker"])) for line in merged.values()]


def load_registry(path: Path) -> pd.DataFrame:
    if path.exists():
        return pd.read_csv(path, dtype=str, keep_default_na=False)
    return pd.DataFrame(columns=REGISTRY_COLUMNS)


def _number(taid: str) -> int:
    return int(taid[len(PREFIX):])


def assign(lines: list[list[dict]], registry: pd.DataFrame, today: str) -> tuple[list[str], pd.DataFrame]:
    """TAID for each line, reusing registry entries; returns (taids, updated registry)."""
    by_issuer: dict[str, list[dict]] = {}
    for row in registry.to_dict("records"):
        by_issuer.setdefault(row["issuer_id"], []).append(row)
    taken: set[str] = set()
    next_number = max((_number(t) for t in registry["taid"]), default=0) + 1
    taids, new_rows = [], []
    for line in lines:
        issuer = str(line[0]["issuer_id"])
        tickers = {p["ticker"] for p in line}
        best, best_overlap = None, 0
        for row in by_issuer.get(issuer, []):
            if row["taid"] in taken:
                continue
            overlap = len(tickers & set(row["tickers"].split("|")))
            if overlap > best_overlap:
                best, best_overlap = row, overlap
        if best is not None:
            taid = best["taid"]
            best["tickers"] = "|".join(sorted(tickers | set(best["tickers"].split("|"))))
        else:
            taid = f"{PREFIX}{next_number:0{WIDTH}d}"
            next_number += 1
            row = {"taid": taid, "issuer_id": issuer, "first_ticker": line[0]["ticker"],
                   "first_valid_from": line[0]["valid_from"], "tickers": "|".join(sorted(tickers)),
                   "created_on": today}
            new_rows.append(row)
            by_issuer.setdefault(issuer, []).append(row)
        taken.add(taid)
        taids.append(taid)
    updated = pd.DataFrame([r for rows in by_issuer.values() for r in rows], columns=REGISTRY_COLUMNS)
    updated = updated.sort_values("taid").reset_index(drop=True)
    return taids, updated


def label_periods(periods: pd.DataFrame, registry_path: Path, today: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """periods + columns taid, line_seq (1 = first ticker of the stock), prev_ticker."""
    lines = build_lines(periods)
    taids, registry = assign(lines, load_registry(registry_path), today)
    rows = []
    for taid, line in zip(taids, lines):
        prev = ""
        for seq, p in enumerate(line, start=1):
            rows.append({**p, "taid": taid, "line_seq": seq, "prev_ticker_same_stock": prev})
            prev = p["ticker"]
    return pd.DataFrame(rows), registry
