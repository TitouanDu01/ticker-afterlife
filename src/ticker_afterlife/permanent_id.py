"""Ticker Afterlife ID (TAID): one stable number per listed stock line, kept across ticker changes.

A ticker belongs to a company for a while, then may go to another company. A TAID follows
the *stock*, not the symbol: Facebook FB -> META keeps one TAID; the ETF that later took FB
gets a new one. Like CRSP's PERMNO, it never changes and is never given to another stock.

How lines are formed (NYSE + NASDAQ stock periods, one issuer at a time, by start date):
a period joins an open line of the same issuer when the line has ended before the period
starts (5 days of tolerance) and one of these holds: same ticker; the line's last period
names this ticker as next_ticker; the period says it follows the same issuer or is a
successor; or the gap is at most MAX_GAP_DAYS. Periods of the same issuer that overlap in
time (two share classes, e.g. GOOG and GOOGL) start separate lines. A class A never goes on from a
class B. When several lines fit, the period goes on from the line of its share class (LINTA then
QVCA, LINTB then QVCB), then from one that ended in the last MAX_GAP_DAYS: the UAL of 2010 comes
after UAUA, not after the UAL cancelled in the bankruptcy of 2003. A symbol without a letter goes on
from the one without a letter (NYLD then CWEN), or else from class A (JW.A then WLY). The few changes
that break these rules are written in data/reference/next_symbols.csv, with a source.

The same company sometimes comes with two SEC numbers on the same ticker (CMS Energy). Two
lines are joined when the cleaned names agree, the gap is at most SAME_NAME_GAP_DAYS and the two
companies never trade at the same time under other tickers: Alcoa Inc. went on as Arconic, so
today's AA is another stock, and Eldorado traded as ERI before it took the name and ticker of
Caesars (CZR). data/reference/same_stock.csv holds the cases decided by hand, with a source.

Stability: data/reference/taid_registry.csv keeps every TAID ever given, with the periods of its stock
(ticker, days, SEC number) in the last build that had them. On a given day a ticker names one stock, so each
rebuild looks at the days in common: a TAID goes to the stock that has its periods, even when a first day, a
SEC number or a symbol was corrected. When two TAIDs meet in one stock, the one given first stays (a new symbol
can be a stock of its own for some days, until its company is known); of two of the same age, the one with the
latest day in common. A period that is missing today is remembered, and known when it is back. When a symbol goes
to a new share class, the TAID stays with the old one. If this is found more than SYMBOL_LAG_DAYS later, each symbol
of today keeps the TAID it was shown with (Google: GOOG became GOOGL in April 2014, and GOOG went to the class C).
A new stock has no day in common with an old one, so it gets a TAID of its own, even with the same ticker. Numbers
are never reused. A TAID that no line uses any more keeps its row with status "retired" and points to the one that
replaced it.
"""
from __future__ import annotations

import re
import warnings
from collections.abc import Iterable
from datetime import date
from itertools import groupby
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz

TOLERANCE_DAYS = 5
MAX_GAP_DAYS = 400
OPEN_GAP = 10_000                                         # the first period is still open: never joined by name
SPELLING = 88                                             # token_sort_ratio, 0 to 100
SAME_NAME_GAP_DAYS = 100                                  # one missing quarterly list
SYMBOL_LAG_DAYS = 100                                     # a symbol given to another share class can reach the table a few months late
CORRECTED_DAYS = 366                                      # a first day known only by its year can move by a year
LAUNCH = "2026-12-25"                                     # numbers given until this day are of the same age: the table was still being corrected
PREFIX = "TA"
WIDTH = 7
REGISTRY_COLUMNS = ["taid", "issuer_id", "first_ticker", "first_valid_from", "tickers", "created_on", "status", "replaced_by", "periods"]
SHORT = {"INTERNATIONAL": "INTL", "PRODUCTS": "PRODS", "SERVICES": "SVCS", "RESOURCES": "RES", "TRUST": "TR", "COMPANIES": "COS",
         "INVESTORS": "INVSTS", "TECHNOLOGIES": "TECH", "TECHNOLOGY": "TECH", "AMERICAN": "AMERN", "FINANCIAL": "FINL",
         "MANAGEMENT": "MGMT", "SYSTEMS": "SYS", "GROUP": "GRP", "INDUSTRIES": "INDS", "BANCORPORATION": "BANCORP",
         "COMMUNICATIONS": "COMM", "ENTERTAINMENT": "ENTMT", "DEVELOPMENT": "DEV", "PHARMACEUTICALS": "PHARM",
         "PHARMACEUTICAL": "PHARM", "LABORATORIES": "LABS", "NATIONAL": "NATL", "MANUFACTURING": "MFG", "ASSOCIATES": "ASSOC"}
SERIES_NO = re.compile(r"\b(?:I{2,3}|IV|VI{0,3}|IX|X|\d+)\b")
SHARE_CLASS = re.compile(r"\b(?:(?:CLASS|CLS?|SERIES|SER)[\s.'-]+([A-Z])|CL([AB]))\b")
LEGAL = re.compile(r"\b(?:THE|INC|INCORPORATED|CORP|CORPORATION|CO|COMPANY|LTD|LIMITED|PLC|LLC|LP|NV|SA|AG|COM|COMMON|STOCK|STK|"
                   r"CLASS [A-Z]|CL [A-Z]|ORDINARY|SHARES?|SHS|NEW|DEL|HLDGS?|HOLDINGS?)\b")


def _end(period: dict) -> pd.Timestamp:
    return pd.Timestamp(period["valid_to"]) if period["valid_to"] else pd.Timestamp.max


def _by_hand(period: dict, changes: dict[tuple[str, str], str]) -> str:
    """The next symbol read in a filing, if it was written on this very period: two classes used UA, one after the other."""
    chosen = changes.get((str(period["issuer_id"]), period["ticker"]), "")
    return chosen if chosen == period.get("next_ticker") else ""


def _joins(line: list[dict], period: dict, classes: dict[int, str], by_hand: dict[tuple[str, str], str]) -> bool:
    last = line[-1]
    if not last["valid_to"]:
        return False                                    # the line is still open: overlap
    gap = (pd.Timestamp(period["valid_from"]) - _end(last)).days
    if gap < -TOLERANCE_DAYS or period["valid_from"] <= last["valid_from"]:
        return False                                    # two securities that start together: share classes, a split
    chosen = _by_hand(last, by_hand)
    if chosen:
        return chosen == period["ticker"]               # before the symbol: in 2014 the new class C of Google took GOOG
    if period["ticker"] in {p["ticker"] for p in line}:
        return True
    a, b = classes[id(last)], classes[id(period)]
    if a and b and a != b:
        return False
    if last.get("next_ticker") == period["ticker"]:
        return True
    if period.get("relation_to_previous") in ("same_issuer", "successor"):
        return True
    return gap <= MAX_GAP_DAYS


def _share_class(period: dict, symbols: frozenset | set = frozenset()) -> str:
    """Letter of the share class, from the name or the end of the symbol: HUB.B, LINTA, DZB when the company also
    had DZA (`symbols`: all the symbols of the company). K is a C (LMCK, FWONK)."""
    named = SHARE_CLASS.search(str(period.get("issuer_name") or "").upper())
    ticker = period["ticker"]
    root, letter = ticker[:-1], ticker[-1]
    if named:
        letter = named.group(1) or named.group(2)
    elif "." in ticker:
        letter = ticker.partition(".")[2][:1]
    elif len(ticker) == 5:
        letter = letter if letter in "ABK" else ""
    elif letter not in "AB" or len(root) < 2 or not symbols & ({root, root + "A", root + "B"} - {ticker}):
        letter = ""
    return "C" if letter == "K" else letter


def _continued(lines: list[list[dict]], period: dict, classes: dict[int, str], by_hand: dict[tuple[str, str], str]) -> list[dict]:
    """The line that a period continues, when several could: see the top of the file."""
    def rank(line: list[dict]) -> tuple:
        last = line[-1]
        chosen = _by_hand(last, by_hand) == period["ticker"]
        a, b = classes[id(last)], classes[id(period)]
        same_letter = bool(a) and a == b
        recent = (pd.Timestamp(period["valid_from"]) - _end(last)).days <= MAX_GAP_DAYS
        plain = 2 if a == b else 1 if {a, b} == {"", "A"} else 0
        named = same_letter and last.get("next_ticker") == period["ticker"]
        return chosen, same_letter, recent, period["ticker"] in {p["ticker"] for p in line}, plain, named, _end(last)
    return max(reversed(lines), key=rank)


def build_lines(periods: pd.DataFrame, decisions: dict | None = None, by_hand: dict | None = None) -> list[list[dict]]:
    """Group the periods into stock lines (lists of period records, oldest first)."""
    lines: list[list[dict]] = []
    ordered = periods.assign(valid_to=periods["valid_to"].fillna("")).sort_values(["issuer_id", "valid_from", "ticker"])
    for _, company in groupby(ordered.to_dict("records"), key=lambda p: p["issuer_id"]):
        group = list(company)
        symbols = {p["ticker"] for p in group}
        classes = {id(p): _share_class(p, symbols) for p in group}
        open_lines: list[list[dict]] = []
        for period in group:
            fits = [ln for ln in open_lines if _joins(ln, period, classes, by_hand or {})]
            if fits:
                _continued(fits, period, classes, by_hand or {}).append(period)
            else:
                open_lines.append([period])
        lines.extend(open_lines)
    return merge_successors(lines, decisions)


def merge_successors(lines: list[list[dict]], decisions: dict | None = None) -> list[list[dict]]:
    """A holding-company reorganization (Google -> Alphabet, Exxon 2026) gives the stock a new
    CIK but the same ticker the next day: append the successor line to the old one, unless the two
    were found to be different stocks by hand (Parkway Inc., the spin-off that took PKY)."""
    other_stock = {pair for pair, same in (decisions or {}).items() if not same}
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
                if -TOLERANCE_DAYS <= gap <= 31 and j != k
                and (first["ticker"], str(lines[j][-1]["issuer_id"]), str(first["issuer_id"])) not in other_stock]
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


def load_changes(path: Path) -> dict[tuple[str, str], str]:
    """(issuer, symbol) -> next symbol of the same share, read in a filing."""
    if not path.exists():
        return {}
    table = pd.read_csv(path, dtype=str, keep_default_na=False)
    return {(r.cik, r.ticker): r.next_ticker for r in table.itertuples()}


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
    if not path.exists():
        return pd.DataFrame(columns=REGISTRY_COLUMNS)
    registry = pd.read_csv(path, dtype=str, keep_default_na=False).reindex(columns=REGISTRY_COLUMNS, fill_value="")
    if (registry["status"].ne("retired") & registry["periods"].eq("")).any():
        raise ValueError(f"{path}: numbers in use without their periods, listed stocks would get other numbers")
    return registry


def _number(taid: str) -> int:
    return int(taid[len(PREFIX):])


def _span(period: dict, today: str) -> tuple[int, int]:
    """First and last day of a period, as numbers. A period that is still open lasts until today."""
    first = date.fromisoformat(period["valid_from"]).toordinal()
    return first, max(first, date.fromisoformat(period["valid_to"] or today).toordinal())


def _write(periods: Iterable[dict]) -> str:
    return "|".join(f"{p['ticker']} {p['valid_from']}..{p['valid_to']} {p['issuer_id']}" for p in sorted(periods, key=lambda p: (p["valid_from"], p["ticker"])))


def _read(row: dict) -> list[dict]:
    """The periods of a number, as written in the registry. A number retired before they were kept has only its first day."""
    if not row["periods"]:
        return [{"ticker": row["first_ticker"], "valid_from": row["first_valid_from"], "valid_to": row["first_valid_from"],
                 "issuer_id": row["issuer_id"].split("|")[0]}]
    parts = [text.split(" ", 2) for text in row["periods"].split("|")]
    return [{"ticker": ticker, "valid_from": days[:10], "valid_to": days[12:], "issuer_id": company} for ticker, days, company in parts]


def _claims(lines: list[list[dict]], rows: list[dict], known: list[list[dict]], today: str) -> list[tuple]:
    """(rank, number, known period, line) for each known period that goes on in the table of today, the first one to serve first.

    Same ticker and most of the days in common: the same period, whatever was corrected. Within a company SYMBOL_LAG_DAYS are
    enough; fewer are a symbol that has just gone to a new share class. The number given first comes first, then the latest
    day in common, then the period that starts last, then the number in use."""
    held: dict[str, list[tuple]] = {}
    for k, line in enumerate(lines):
        for p in line:
            held.setdefault(p["ticker"], []).append((*_span(p, today), str(p["issuer_id"]), k))
    claims = []
    for n, (row, periods) in enumerate(zip(rows, known)):
        age = max(row["created_on"], LAUNCH)
        for m, period in enumerate(periods):
            start, end = _span(period, today)
            for first, last, company, k in held.get(period["ticker"], []):
                days = min(end, last) - max(start, first) + 1
                if 2 * days > end - start + 1 or (days >= SYMBOL_LAG_DAYS and company == period["issuer_id"]):
                    claims.append(((age, -min(end, last), -first, row["status"] == "retired"), n, m, k))
    return sorted(claims)


def _corrected(lines: list[list[dict]], known: list[list[dict]], lost: set[int], free: set[int]) -> list[tuple[int, int]]:
    """(number, line) for the numbers in use that have no period left in the table: a line of the company without a number, with
    a period that starts on the same day (its symbol was corrected), or with the same ticker and close days. The closest first."""
    starts: dict[str, list[tuple]] = {}
    for k in free:
        for p in lines[k]:
            starts.setdefault(str(p["issuer_id"]), []).append((p["ticker"], date.fromisoformat(p["valid_from"]), k))
    fits = []
    for n in lost:
        for period in known[n]:
            for ticker, start, k in starts.get(period["issuer_id"], []):
                days = abs((start - date.fromisoformat(period["valid_from"])).days)
                if days == 0 or (days <= CORRECTED_DAYS and ticker == period["ticker"]):
                    fits.append((days, -fuzz.ratio(ticker, period["ticker"]), n, k))
    return [(n, k) for _, _, n, k in sorted(fits)]


def _give(found: dict[int, int], pairs: Iterable[tuple[int, int]]) -> dict[int, int]:
    """Line -> number, completed with the pairs (number, line) in their order: one number for a line, one line for a number."""
    found, given = dict(found), set(found.values())
    for n, k in pairs:
        if k not in found and n not in given:
            found[k] = n
            given.add(n)
    return found


def assign(lines: list[list[dict]], registry: pd.DataFrame, today: str) -> tuple[list[str], pd.DataFrame]:
    """TAID for each line, reusing the registry; new numbers go to the listed stocks first, then by first day.
    Returns (taids, updated registry)."""
    rows = registry.reindex(columns=REGISTRY_COLUMNS, fill_value="").to_dict("records")
    known = [_read(row) for row in rows]
    claims = _claims(lines, rows, known, today)
    found = _give({}, ((n, k) for _, n, _, k in claims if rows[n]["periods"]))
    lost = {n for n, row in enumerate(rows) if row["status"] != "retired"} - {n for _, n, _, _ in claims}
    found = _give(found, _corrected(lines, known, lost, set(range(len(lines))) - set(found)))
    found = _give(found, ((n, k) for _, n, _, k in claims))                     # last, the numbers known by their first day only

    row_of = {k: rows[n] for k, n in found.items()}
    order = sorted(set(range(len(lines))) - set(found), key=lambda k: (bool(lines[k][-1]["valid_to"]), lines[k][0]["valid_from"], k))
    for number, k in enumerate(order, start=max((_number(row["taid"]) for row in rows), default=0) + 1):
        row_of[k] = {"taid": f"{PREFIX}{number:0{WIDTH}d}", "first_ticker": lines[k][0]["ticker"],
                     "first_valid_from": lines[k][0]["valid_from"], "created_on": today}
    taids = [row_of[k]["taid"] for k in range(len(lines))]

    present = {(n, m) for _, n, m, _ in claims}
    closed = [[{**p, "valid_to": p["valid_to"] or today} for p in periods] for periods in known]
    in_use = []
    for k, line in enumerate(lines):
        n = found.get(k)
        missing = [p for m, p in enumerate(closed[n]) if (n, m) not in present] if n is not None else []
        in_use.append({**row_of[k], "issuer_id": "|".join(dict.fromkeys(str(p["issuer_id"]) for p in line)),
                       "tickers": "|".join(sorted({p["ticker"] for p in line})), "status": "active", "replaced_by": "", "periods": _write([*line, *missing])})
    used, heir = set(found.values()), {n: taids[k] for _, n, _, k in reversed(claims)}      # heir: the line that has its latest day
    retired = [{**row, "status": "retired", "replaced_by": heir.get(n, row["replaced_by"]), "periods": _write(closed[n]) if row["periods"] else ""}
               for n, row in enumerate(rows) if n not in used]
    return taids, pd.DataFrame([*in_use, *retired], columns=REGISTRY_COLUMNS).sort_values("taid").reset_index(drop=True)


def label_periods(periods: pd.DataFrame, registry_path: Path, today: str,
                  decisions_path: Path | None = None, changes_path: Path | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """periods + columns taid, line_seq (1 = first ticker of the stock), prev_ticker."""
    decisions = load_decisions(decisions_path) if decisions_path else None
    lines = merge_same_name(build_lines(periods, decisions, load_changes(changes_path) if changes_path else None), decisions)
    taids, registry = assign(lines, load_registry(registry_path), today)
    rows = []
    for taid, line in zip(taids, lines):
        prev = ""
        for seq, p in enumerate(line, start=1):
            rows.append({**p, "taid": taid, "line_seq": seq, "prev_ticker_same_stock": prev})
            prev = p["ticker"]
    return pd.DataFrame(rows), registry
