"""FINRA OTC Daily List (public API, no key): symbol changes, name changes,
deletions and exchange-to-OTC moves. History starts around 2019.
"""
from __future__ import annotations

import pandas as pd

from .. import config, http

URL = "https://api.finra.org/data/group/otcMarket/name/otcDailyList"
KEEP_REASONS = ("Symbol Change", "Name Change", "Name/Symbol Change", "Deletion",
                "Market Center Change", "Addition", "Acquisition", "Inactive", "Bankruptcy",
                "Reverse Split", "Name/CUSIP Change", "Symbol/CUSIP Change")
COLS = ["date", "event_type", "old_ticker", "new_ticker", "old_name", "new_name", "reason", "source"]
PAGE_SIZE = 5000


def _event_type(reason: str) -> str:
    r = reason.lower()
    if "symbol" in r:
        return "symbol_change"
    if "name" in r:
        return "name_change"
    if "delisted from" in r:
        return "delisting_exchange"
    if "deletion" in r or "inactive" in r:
        return "deletion"
    if "addition" in r or "listed on" in r:
        return "listing"
    if "acquisition" in r or "merger" in r:
        return "merger"
    return "other"


def _text(frame: pd.DataFrame, column: str) -> pd.Series:
    return frame.get(column, pd.Series("", index=frame.index)).fillna("").astype(str).str.strip()


def normalize_daily_list(frame: pd.DataFrame) -> pd.DataFrame:
    """Use exDate (effective date), never the announcement day to pin a boundary.

    FINRA documents both exDate and calendarDay. If the effective date is absent,
    keep the announcement as unconfirmed evidence without making it a pin event.
    """
    if frame.empty:
        return pd.DataFrame(columns=COLS)
    if "dailyListReasonDescription" not in frame:
        raise ValueError("FINRA daily list is missing dailyListReasonDescription")
    reason = frame["dailyListReasonDescription"].fillna("")
    frame = frame[reason.str.contains("|".join(KEEP_REASONS), case=False, regex=True)]
    announced = pd.to_datetime(_text(frame, "calendarDay"), errors="coerce", format="mixed").dt.strftime("%Y-%m-%d").fillna("")
    effective = pd.to_datetime(_text(frame, "exDate"), errors="coerce", format="mixed").dt.strftime("%Y-%m-%d").fillna("")
    kind = _text(frame, "dailyListReasonDescription").map(_event_type)
    kind = kind.where(effective.ne(""), kind + "_unconfirmed")
    out = pd.DataFrame({
        "date": effective.where(effective.ne(""), announced),
        "event_type": kind,
        "old_ticker": _text(frame, "oldSymbolCode").str.upper(),
        "new_ticker": _text(frame, "newSymbolCode").str.upper(),
        "old_name": _text(frame, "oldSecurityDescription"),
        "new_name": _text(frame, "newSecurityDescription"),
        "reason": (_text(frame, "dailyListReasonDescription") + "; effective_date=" + effective +
                   "; announced_date=" + announced),
        "source": "finra_daily_list",
    })
    adds = out["event_type"].isin(["listing", "listing_unconfirmed"]) & out["new_ticker"].eq("")
    out.loc[adds, "new_ticker"] = out.loc[adds, "old_ticker"]   # additions carry the symbol in old*
    out.loc[adds, "new_name"] = out.loc[adds, "old_name"]
    return out[COLS].drop_duplicates()


def fetch_day(day: str) -> pd.DataFrame:
    """All announcements for one day, with pagination and completeness checks."""
    rows, offset, expected = [], 0, None
    seen_pages: set[str] = set()
    while True:
        body = {"limit": PAGE_SIZE, "offset": offset, "compareFilters": [
            {"compareType": "EQUAL", "fieldName": "calendarDay", "fieldValue": day}]}
        resp = http.get(URL, method="POST", json_body=body, ok_status=(200, 204),
                        headers={"Accept": "application/json", "User-Agent": config.BROWSER_UA})
        if resp.status_code == 204 or not resp.content:
            if expected is not None and offset < expected:
                raise http.FetchError(f"FINRA incomplete response for {day}: {offset} of {expected} records")
            break
        page = resp.json()
        if not isinstance(page, list):
            raise http.FetchError(f"FINRA response for {day} is not a record list")
        total = resp.headers.get("Record-Total")
        if total is not None:
            expected = int(total)
        if not page:
            if expected is not None and offset < expected:
                raise http.FetchError(f"FINRA incomplete response for {day}: {offset} of {expected} records")
            break
        # A server that ignores offset must fail instead of looping or saving a partial day.
        fingerprint = str(page)
        if fingerprint in seen_pages:
            raise http.FetchError(f"FINRA repeated a page for {day}")
        seen_pages.add(fingerprint)
        rows.extend(page)
        offset += len(page)
        if (expected is not None and offset >= expected) or (expected is None and len(page) < PAGE_SIZE):
            break
        if offset > 500000:
            raise http.FetchError(f"FINRA paging limit exceeded for {day}")
    return normalize_daily_list(pd.DataFrame(rows))
