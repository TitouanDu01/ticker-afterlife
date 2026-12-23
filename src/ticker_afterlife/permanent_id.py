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

The same company sometimes comes with two SEC numbers on the same ticker (CMS Energy). Two
lines are joined when the cleaned names agree, the gap is at most SAME_NAME_GAP_DAYS and the two
companies never trade at the same time under other tickers: Alcoa Inc. went on as Arconic, so
today's AA is another stock, and Eldorado traded as ERI before it took the name and ticker of
Caesars (CZR). data/reference/same_stock.csv holds the cases decided by hand, with a source.

Stability: data/reference/taid_registry.csv keeps every TAID ever given with its issuer and
tickers. On each rebuild a line takes the registry TAID of the same issuer that shares the
most tickers with it; only new lines get new numbers. Numbers are never reused. A TAID that no
line uses any more keeps its row with status "retired" and points to the one that replaced it.
"""
from __future__ import annotations

import re
import warnings
from itertools import groupby
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz

TOLERANCE_DAYS = 5
MAX_GAP_DAYS = 400
OPEN_GAP = 10_000                                         # the first period is still open: never joined by name
SPELLING = 88                                             # token_sort_ratio, 0 to 100
SAME_NAME_GAP_DAYS = 100                                  # one missing quarterly list
PREFIX = "TA"
WIDTH = 7
REGISTRY_COLUMNS = ["taid", "issuer_id", "first_ticker", "first_valid_from", "tickers", "created_on", "status", "replaced_by"]
SHORT = {"INTERNATIONAL": "INTL", "PRODUCTS": "PRODS", "SERVICES": "SVCS", "RESOURCES": "RES", "TRUST": "TR", "COMPANIES": "COS",
         "INVESTORS": "INVSTS", "TECHNOLOGIES": "TECH", "TECHNOLOGY": "TECH", "AMERICAN": "AMERN", "FINANCIAL": "FINL",
         "MANAGEMENT": "MGMT", "SYSTEMS": "SYS", "GROUP": "GRP", "INDUSTRIES": "INDS", "BANCORPORATION": "BANCORP",
         "COMMUNICATIONS": "COMM", "ENTERTAINMENT": "ENTMT", "DEVELOPMENT": "DEV", "PHARMACEUTICALS": "PHARM",
         "PHARMACEUTICAL": "PHARM", "LABORATORIES": "LABS", "NATIONAL": "NATL", "MANUFACTURING": "MFG", "ASSOCIATES": "ASSOC"}
SERIES_NO = re.compile(r"\b(?:I{2,3}|IV|VI{0,3}|IX|X|\d+)\b")
LEGAL = re.compile(r"\b(?:THE|INC|INCORPORATED|CORP|CORPORATION|CO|COMPANY|LTD|LIMITED|PLC|LLC|LP|NV|SA|AG|COM|COMMON|STOCK|STK|"
                   r"CLASS [A-Z]|CL [A-Z]|ORDINARY|SHARES?|SHS|NEW|DEL|HLDGS?|HOLDINGS?)\b")


def _end(period: dict) -> pd.Timestamp:
    return pd.Timestamp(period["valid_to"]) if period["valid_to"] else pd.Timestamp.max


def _joins(line: list[dict], period: dict) -> bool:
    last = line[-1]
    if not last["valid_to"]:
        return False                                    # the line is still open: overlap
    gap = (pd.Timestamp(period["valid_from"]) - _end(last)).days
    if gap < -TOLERANCE_DAYS or period["valid_from"] <= last["valid_from"]:
        return False                                    # two securities that start together: share classes, a split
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
    for _, group in groupby(ordered.to_dict("records"), key=lambda p: p["issuer_id"]):
        open_lines: list[list[dict]] = []
        for period in group:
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


def clean_name(name: str) -> str:
    """Company name without punctuation, legal form, share wording and state suffix, long words shortened."""
    text = re.sub(r"\([A-Z]{2}\)|[/\\][A-Z]{2,3}[/\\]?\s*$", " ", str(name or "").upper())
    text = re.sub(r"[^A-Z0-9 ]", " ", re.sub(r"['.]", "", text))
    return " ".join(SHORT.get(word, word) for word in LEGAL.sub(" ", text).split())


def same_name(a: str, b: str) -> bool:
    """Identical cleaned names, or a small spelling difference (scanned lists have typing errors)."""
    a, b = clean_name(a), clean_name(b)
    if SERIES_NO.findall(a) != SERIES_NO.findall(b):
        return False                                    # Panacea Acquisition Corp. II is not Panacea Acquisition Corp.
    return min(len(a), len(b)) >= 3 and (a == b or fuzz.token_sort_ratio(a, b) >= SPELLING)


def load_decisions(path: Path) -> dict[tuple[str, str, str], bool]:
    """(ticker, first issuer, second issuer) -> same stock or not, decided by hand."""
    if not path.exists():
        return {}
    table = pd.read_csv(path, dtype=str, keep_default_na=False)
    return {(r.ticker, r.issuer_a, r.issuer_b): r.same_stock == "yes" for r in table.itertuples()}


class _Groups:
    """Periods sorted into stocks. A period is always looked up, never remembered by its old place."""

    def __init__(self, lines: list[list[dict]]):
        self.members: dict[int, list[dict]] = {}
        self.place: dict[int, int] = {}
        for line in lines:
            self.add(line)

    def add(self, periods: list[dict]) -> None:
        if periods:
            key = max(self.members, default=-1) + 1
            self.members[key] = list(periods)
            self.place.update({id(p): key for p in periods})

    def together(self, p: dict, q: dict) -> bool:
        return self.place[id(p)] == self.place[id(q)]

    def join(self, p: dict, q: dict) -> bool:
        """The two stocks become one, unless they were listed on the same days."""
        i, j = self.place[id(p)], self.place[id(q)]
        if i == j:
            return True
        if _overlap(self.members[i], self.members[j]):
            return False
        self.add(self.members.pop(i) + self.members.pop(j))
        return True

    def join_at(self, old: dict, new: dict) -> bool:
        """`new` follows `old`, but one of the two companies also had another stock on the same days:
        only what comes before `old` and what comes after `new` are joined."""
        i, j = self.place[id(old)], self.place[id(new)]
        if i == j:
            return True
        x, y = (sorted(self.members[k], key=lambda p: p["valid_from"]) for k in (i, j))
        cut, start = [id(p) for p in x].index(id(old)) + 1, [id(p) for p in y].index(id(new))
        if _overlap(x[:cut], y[start:]):
            return False
        del self.members[i], self.members[j]
        for part in (x[:cut] + y[start:], x[cut:], y[:start]):
            self.add(part)
        return True


def merge_same_name(lines: list[list[dict]], decisions: dict | None = None) -> list[list[dict]]:
    """Join lines of one ticker that are the same company under two SEC numbers: first the pairs
    decided by hand, then holders in a row with the same name."""
    decisions = decisions or {}
    groups = _Groups(lines)
    by_ticker: dict[str, list[dict]] = {}
    for p in sorted((p for line in lines for p in line), key=lambda p: p["valid_from"]):
        by_ticker.setdefault(p["ticker"], []).append(p)

    refused = set()
    for (ticker, a, b), same in decisions.items():
        mine = [[p for p in by_ticker.get(ticker, []) if str(p["issuer_id"]) == x] for x in (a, b)]
        if not same or not all(mine):
            continue
        old, new = sorted(mine, key=lambda held: held[0]["valid_from"])
        if not all([groups.join(old[-1], p) for p in [*old, *new]]) and not groups.join_at(old[-1], new[0]):
            refused.add(ticker)
    if refused:
        warnings.warn(f"same stock by hand, but traded side by side: {sorted(refused)}", stacklevel=2)

    for ticker, held in by_ticker.items():
        for a, b in zip(held, held[1:]):
            if groups.together(a, b) or a["issuer_id"] == b["issuer_id"] or (ticker, a["issuer_id"], b["issuer_id"]) in decisions:
                continue
            gap = (pd.Timestamp(b["valid_from"]) - _end(a)).days if a["valid_to"] else -OPEN_GAP
            if -TOLERANCE_DAYS <= gap <= SAME_NAME_GAP_DAYS and same_name(a.get("issuer_name", ""), b.get("issuer_name", "")):
                groups.join(a, b)
    return [sorted(line, key=lambda p: (p["valid_from"], p["ticker"])) for line in groups.members.values()]


def _overlap(a: list[dict], b: list[dict]) -> bool:
    """True when joining the two groups would put two periods on the same days."""
    slack = pd.Timedelta(days=TOLERANCE_DAYS)
    return any(pd.Timestamp(x["valid_from"]) + slack < _end(y) and pd.Timestamp(y["valid_from"]) + slack < _end(x)
               for x in a for y in b)


def load_registry(path: Path) -> pd.DataFrame:
    if path.exists():
        return pd.read_csv(path, dtype=str, keep_default_na=False).reindex(columns=REGISTRY_COLUMNS, fill_value="")
    return pd.DataFrame(columns=REGISTRY_COLUMNS)


def _number(taid: str) -> int:
    return int(taid[len(PREFIX):])


def assign(lines: list[list[dict]], registry: pd.DataFrame, today: str) -> tuple[list[str], pd.DataFrame]:
    """TAID for each line, reusing registry entries; returns (taids, updated registry)."""
    by_issuer: dict[str, list[dict]] = {}
    for row in registry.reindex(columns=REGISTRY_COLUMNS, fill_value="").to_dict("records"):
        by_issuer.setdefault(row["issuer_id"], []).append(row)
    taken: set[str] = set()
    next_number = max((_number(t) for t in registry["taid"]), default=0) + 1
    taids: list[str] = []
    for line in lines:
        issuers = list(dict.fromkeys(str(p["issuer_id"]) for p in line))
        tickers = {p["ticker"] for p in line}
        best, best_overlap = None, 0
        for issuer in issuers:                          # the oldest company number first
            for row in by_issuer.get(issuer, []):
                if row["taid"] in taken:
                    continue
                overlap = len(tickers & set(row["tickers"].split("|")))
                if overlap > best_overlap:
                    best, best_overlap = row, overlap
            if best is not None:
                break
        if best is not None:
            taid = best["taid"]
            best["tickers"] = "|".join(sorted(tickers | set(best["tickers"].split("|"))))
        else:
            taid = f"{PREFIX}{next_number:0{WIDTH}d}"
            next_number += 1
            by_issuer.setdefault(issuers[0], []).append({
                "taid": taid, "issuer_id": issuers[0], "first_ticker": line[0]["ticker"],
                "first_valid_from": line[0]["valid_from"], "tickers": "|".join(sorted(tickers)), "created_on": today})
        taken.add(taid)
        taids.append(taid)
    holder: dict[tuple[str, str], str] = {}
    for taid, line in zip(taids, lines):
        for p in line:
            holder.setdefault((str(p["issuer_id"]), p["ticker"]), taid)
    rows = []
    for row in (r for rows_ in by_issuer.values() for r in rows_):
        live = row["taid"] in taken
        heirs = [] if live else [holder[(row["issuer_id"], t)] for t in row["tickers"].split("|") if (row["issuer_id"], t) in holder]
        rows.append({**row, "status": "active" if live else "retired", "replaced_by": heirs[0] if heirs else ""})
    updated = pd.DataFrame(rows, columns=REGISTRY_COLUMNS).sort_values("taid").reset_index(drop=True)
    return taids, updated


def label_periods(periods: pd.DataFrame, registry_path: Path, today: str,
                  decisions_path: Path | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """periods + columns taid, line_seq (1 = first ticker of the stock), prev_ticker."""
    lines = merge_same_name(build_lines(periods), load_decisions(decisions_path) if decisions_path else None)
    taids, registry = assign(lines, load_registry(registry_path), today)
    rows = []
    for taid, line in zip(taids, lines):
        prev = ""
        for seq, p in enumerate(line, start=1):
            rows.append({**p, "taid": taid, "line_seq": seq, "prev_ticker_same_stock": prev})
            prev = p["ticker"]
    return pd.DataFrame(rows), registry
