"""Point-in-time index membership: which security was in which index, from when to when.

One row per (index, source, ticker, span). Sources are kept side by side rather than
merged, because they disagree at the edges (announcement vs effective date, incomplete
early rosters) and the disagreement is information. `members()` picks one source per
index and date (PREFERRED) unless the caller names one.

Dates: start_date is the first day of membership, end_date the last day ("" = still a
member at the source's last update). A span that already existed at the source's first
date is left-censored: start_basis says so and start_date is then the source's first
date, not the true entry date.
"""
from __future__ import annotations

from datetime import date, timedelta

import pandas as pd

from . import symbols

COLS = ["index", "source", "ticker", "name", "cik", "permno", "start_date", "end_date",
        "start_basis", "end_basis"]
EXACT, CENSORED, APPROX = "source_date", "left_censored", "approximate"
SAME_CIK_BONUS = 10 ** 6        # a matching source CIK outranks any overlap length
MIN_SPLIT_DAYS = 90             # shorter overlaps are boundary noise, not a second issuer
NEAREST_MAX_DAYS = 366          # how far a non-overlapping identity period may be
# source used by members() for each index, as (source, first usable date), newest first
PREFERRED = {
    "sp500": [("fja05680", "1996-01-02"), ("wrds_classroom", "1925-12-31")],
    "djia": [("wikipedia", "1884-07-03")],
    "ndx": [("jmccarrell", "2007-01-01")],
    "sp400": [("wikipedia", "")],
    "sp600": [("wikipedia", "")],
}


def _day_before(day: str) -> str:
    return (date.fromisoformat(day) - timedelta(days=1)).isoformat()


def frame(rows: list[dict]) -> pd.DataFrame:
    out = pd.DataFrame(rows, columns=COLS).fillna("").astype(str)
    return out.sort_values(["index", "source", "ticker", "start_date"]).reset_index(drop=True)


def spans_from_snapshots(snapshots: dict[str, set[str]], index: str, source: str) -> pd.DataFrame:
    """Dated rosters -> spans. A ticker absent from one roster and back later gets two spans.
    The end date is the day before the first roster without the ticker."""
    days = sorted(snapshots)
    open_since: dict[str, str] = {}
    rows = []
    for day in days:
        now = snapshots[day]
        for ticker in [t for t in open_since if t not in now]:
            start = open_since.pop(ticker)
            rows.append({"index": index, "source": source, "ticker": ticker, "start_date": start,
                         "end_date": _day_before(day), "end_basis": EXACT,
                         "start_basis": CENSORED if start == days[0] else EXACT})
        for ticker in now:
            open_since.setdefault(ticker, day)
    for ticker, start in open_since.items():
        rows.append({"index": index, "source": source, "ticker": ticker, "start_date": start, "end_date": "",
                     "start_basis": CENSORED if start == days[0] else EXACT, "end_basis": ""})
    return frame(rows)


def snapshots_from_changes(first_day: str, roster: set[str],
                           changes: list[tuple[str, set[str], set[str]]]) -> dict[str, set[str]]:
    """Starting roster + dated (day, removed, added) changes -> a roster per change day."""
    out = {first_day: set(roster)}
    current = set(roster)
    for day, removed, added in sorted(changes, key=lambda c: c[0]):
        current = (current - removed) | added
        out[day] = set(current)
    return out


def spans_from_events(current: dict[str, str], events: list[tuple[str, str, str, str, str]],
                      index: str, source: str, as_of: str) -> pd.DataFrame:
    """Today's roster rolled backward through dated add/remove events.

    current: ticker -> name. events: (day, added_ticker, added_name, removed_ticker,
    removed_name), any order. Walking from the newest event to the oldest, an "added"
    closes the start of that ticker's open span and a "removed" opens an older span that
    ended the day before. Spans still open at the oldest event are left-censored: the
    table does not say when they began."""
    first_event = min((e[0] for e in events), default=as_of)
    open_end: dict[str, tuple[str, str]] = {t: ("", n) for t, n in current.items()}
    rows = []
    for day, add_t, add_n, rem_t, rem_n in sorted(events, key=lambda e: e[0], reverse=True):
        if add_t:
            end, name = open_end.pop(add_t, (None, add_n))
            if end is None:
                # added here but neither a member today nor removed later in the table:
                # the removal row is missing, so the end is unknown, not "still a member"
                rows.append({"index": index, "source": source, "ticker": add_t, "name": add_n,
                             "start_date": day, "end_date": day, "start_basis": EXACT,
                             "end_basis": "unknown_removal_missing"})
            else:
                rows.append({"index": index, "source": source, "ticker": add_t, "name": name or add_n,
                             "start_date": day, "end_date": end, "start_basis": EXACT,
                             "end_basis": EXACT if end else ""})
        if rem_t:
            open_end[rem_t] = (_day_before(day), rem_n)
    for ticker, (end, name) in open_end.items():
        rows.append({"index": index, "source": source, "ticker": ticker, "name": name,
                     "start_date": first_event, "end_date": end, "start_basis": CENSORED,
                     "end_basis": EXACT if end else ""})
    return frame(rows)


def _overlaps(row, candidates, today: str) -> list[dict]:
    """Identity periods of the row's ticker that overlap its span, merged per issuer, oldest first."""
    lo, hi = row.start_date, row.end_date or today
    per_issuer: dict[str, dict] = {}
    for cand in candidates.itertuples(index=False):
        c_lo = cand.valid_from if isinstance(cand.valid_from, str) and cand.valid_from else "0000-01-01"
        c_hi = cand.valid_to if isinstance(cand.valid_to, str) and cand.valid_to else today
        a, b = max(lo, c_lo), min(hi, c_hi)
        if a > b:
            continue
        days = (date.fromisoformat(b) - date.fromisoformat(a)).days + 1
        same_cik = bool(row.cik) and str(cand.cik).lstrip("0") == row.cik.lstrip("0")
        hit = per_issuer.setdefault(cand.issuer_id, {"issuer_id": cand.issuer_id, "issuer_name": cand.issuer_name,
                                                     "first": a, "days": 0, "same_cik": False})
        hit["first"], hit["days"] = min(hit["first"], a), hit["days"] + days
        hit["same_cik"] = hit["same_cik"] or same_cik
    return sorted(per_issuer.values(), key=lambda h: h["first"])


def _best_identity(row, candidates, today: str):
    hits = _overlaps(row, candidates, today)
    if not hits:
        return None, ""
    best = max(hits, key=lambda h: h["days"] + (SAME_CIK_BONUS if h["same_cik"] else 0))
    return best, "ticker_date_and_cik" if best["same_cik"] else "ticker_date"


def _nearest_period(row, candidates, today: str):
    """No overlap: some sources label a dead company with its last ticker (LEHMQ for all of
    Lehman's years). Take the identity period of that ticker closest to the span, within a year."""
    lo, hi = date.fromisoformat(row.start_date), date.fromisoformat(row.end_date or today)
    best, best_gap = None, NEAREST_MAX_DAYS + 1
    for cand in candidates.itertuples(index=False):
        if not (isinstance(cand.valid_from, str) and cand.valid_from):
            continue
        c_lo = date.fromisoformat(cand.valid_from)
        c_hi = date.fromisoformat(cand.valid_to) if isinstance(cand.valid_to, str) and cand.valid_to else c_lo
        gap = (c_lo - hi).days if c_lo > hi else (lo - c_hi).days
        if 0 <= gap < best_gap:
            best, best_gap = cand, gap
    return best


def attach_issuers(membership: pd.DataFrame, identity: pd.DataFrame) -> pd.DataFrame:
    """Add issuer_id / issuer_name / issuer_basis from the identity table.

    Same ticker, identity period overlapping the span. A source CIK that matches wins.
    When the span covers two issuers of a reused ticker for MIN_SPLIT_DAYS each (S was
    Sears, then Sprint, with no gap in the index), the span is split at the later issuer's
    first day. Unresolved rows keep "" and stay in the table."""
    by_ticker = dict(tuple(identity.groupby("ticker")))
    today = date.today().isoformat()
    rows = []
    for row in membership.itertuples(index=False):
        base = row._asdict()
        cands = by_ticker.get(row.ticker) if row.ticker else None
        hits = _overlaps(row, cands, today) if cands is not None else []
        long_hits = [h for h in hits if h["days"] >= MIN_SPLIT_DAYS]
        if any(h["same_cik"] for h in hits) or len(long_hits) < 2:
            best, basis = _best_identity(row, cands, today) if hits else (None, "")
            if best is None and cands is not None:
                near = _nearest_period(row, cands, today)
                if near is not None:
                    best = {"issuer_id": near.issuer_id, "issuer_name": near.issuer_name}
                    basis = "ticker_nearest_period"
            rows.append({**base, "issuer_id": best["issuer_id"] if best else "",
                         "issuer_name": best["issuer_name"] if best else "", "issuer_basis": basis})
            continue
        for i, hit in enumerate(long_hits):
            last = i == len(long_hits) - 1
            rows.append({**base, "issuer_id": hit["issuer_id"], "issuer_name": hit["issuer_name"],
                         "issuer_basis": "ticker_date_split",
                         "start_date": row.start_date if i == 0 else hit["first"],
                         "start_basis": row.start_basis if i == 0 else "issuer_change_same_ticker",
                         "end_date": row.end_date if last else _day_before(long_hits[i + 1]["first"]),
                         "end_basis": row.end_basis if last else "issuer_change_same_ticker"})
    return pd.DataFrame(rows, columns=list(membership.columns) + ["issuer_id", "issuer_name", "issuer_basis"])


def members(membership: pd.DataFrame, index: str, day, source: str | None = None) -> pd.DataFrame:
    """Rows of the index on that day. Without `source`, the preferred one for that date."""
    day = pd.Timestamp(day).date().isoformat()
    if source is None:
        usable = [s for s, first in PREFERRED.get(index, []) if day >= first]
        if not usable:
            return membership.iloc[0:0]
        source = usable[0]
    m = membership[(membership["index"] == index) & (membership["source"] == source)]
    # a span whose source stops (end_basis source_ends) says nothing after its end date
    return m[(m["start_date"] <= day) & ((m["end_date"] == "") | (m["end_date"] >= day))].reset_index(drop=True)


def clean_ticker(raw) -> str:
    """Wikipedia cells carry footnote marks (ABC[3]); NaN cells are not tickers."""
    return symbols.canonical(raw.split("[")[0].strip()) if isinstance(raw, str) else ""
