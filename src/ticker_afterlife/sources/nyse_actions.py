"""Evidence-only NYSE CorpAx claims, with strict local date/symbol filtering.

The live service returns null-date records outside its nominal date query.
Server counts/terminal pages therefore do not prove historical completeness.
Native action/status/update fields are preserved; updates are NOT publication
timestamps and asserted action dates are NOT independently verified execution.
"""
from __future__ import annotations

from datetime import date, datetime
import hashlib
import json
import re
from urllib.parse import parse_qs, urlencode, urlsplit
from uuid import UUID

import pandas as pd

from .. import symbols

ENDPOINT = "https://www.nyse.com/api/nyseservice/v1/corpax/"
RANGES = (("2009-06-01", "2009-06-30"), ("2020-10-01", "2020-11-30"), ("2026-07-01", "2026-07-31"))
MAX_PAGES = 5  # explicit bounded continuation; the collector still defaults to three
FIELDS = {"action_date", "action_status", "action_type", "issue_symbol", "issuer_name", "updated_at", "market_event"}
FACT_COLUMNS = ["ticker", "raw_ticker", "name", "action_date", "action_status", "action_type", "updated_at",
                "market_event", "query_start", "query_end", "page", "row_locator", "source_url", "retrieved_at", "raw_sha256"]
QUARANTINE_COLUMNS = ["reason", "row_locator", "source_url", "raw_sha256", "raw_record"]


def iso_day(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("Expected an exact ISO calendar day")
    return date.fromisoformat(value).isoformat()


def page_url(start: str, end: str, page: int) -> str:
    start, end = iso_day(start), iso_day(end)
    if start > end or type(page) is not int or not 1 <= page <= MAX_PAGES:
        raise ValueError("Invalid bounded date range or page number")
    return ENDPOINT + "?" + urlencode({"action_date__gte": start, "action_date__lte": end, "page": page, "page_size": 100})


def validate_next(link, start: str, end: str, page: int) -> None:
    if link is None:
        return
    if not isinstance(link, str):
        raise ValueError("NYSE pagination links must be null or strings")
    parsed = urlsplit(link)
    # The www.nyse.com service actually emits this exact API-host alias in its
    # pagination links. We validate it but never follow it: the collector still
    # constructs every request against the originally authorized www endpoint.
    allowed = {("https", "www.nyse.com", "/api/nyseservice/v1/corpax/"),
               ("https", "api.nyse.com", "/corpax/")}
    parameters = {"action_date__gte": [start], "action_date__lte": [end], "page": [str(page + 1)], "page_size": ["100"]}
    if ((parsed.scheme, parsed.netloc, parsed.path) not in allowed
            or parsed.fragment or parse_qs(parsed.query) != parameters):
        raise ValueError("Pagination changes the official endpoint, date range, page size or sequence")


def parse_page(raw: bytes, *, start: str, end: str, page: int, retrieved_at: str) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    url = page_url(start, end, page)
    stamp = datetime.fromisoformat(retrieved_at.replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("Retrieval timestamp requires an explicit timezone")
    if not raw or len(raw) > 4 * 1024 * 1024:
        raise ValueError("NYSE response must be nonempty and at most 4 MiB")
    try:
        payload = json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        raise ValueError("Expected a NYSE JSON response, not HTML or a challenge") from None
    if (not isinstance(payload, dict) or not {"count", "next", "previous", "results"} <= set(payload)
            or type(payload["count"]) is not int or payload["count"] < 0
            or not isinstance(payload["results"], list) or len(payload["results"]) > 100
            or not (payload["previous"] is None or isinstance(payload["previous"], str))):
        raise ValueError("NYSE response has an incompatible count/pagination/results schema")
    validate_next(payload["next"], start, end, page)
    if payload["count"] < len(payload["results"]):
        raise ValueError("NYSE count is smaller than its returned result count")
    digest = hashlib.sha256(raw).hexdigest()
    accepted, quarantine = [], []
    for number, record in enumerate(payload["results"]):
        locator = f"page {page} results[{number}]"
        reason = ""
        if not isinstance(record, dict) or not FIELDS <= set(record):
            reason = "malformed_record_schema"
        elif (not all(isinstance(record[key], str) and record[key].strip() for key in
                     ("action_type", "issue_symbol", "issuer_name", "updated_at", "market_event"))
              or not (record["action_status"] is None or isinstance(record["action_status"], str))):
            reason = "malformed_record_types"
        else:
            try:
                UUID(record["market_event"])
                updated = datetime.fromisoformat(record["updated_at"].replace("Z", "+00:00"))
                if updated.tzinfo is None:
                    raise ValueError
            except ValueError:
                reason = "invalid_native_uuid_or_update_timestamp"
            if not reason:
                if record["action_date"] is None or record["action_date"] == "":
                    reason = "missing_action_date"
                else:
                    try:
                        day = iso_day(record["action_date"])
                    except ValueError:
                        reason = "invalid_action_date"
                    else:
                        if not start <= day <= end:
                            reason = "out_of_query_action_date"
            if not reason:
                ticker = record["issue_symbol"].strip()
                if (not re.fullmatch(r"[A-Z]{1,5}(?:\.[A-Z]{1,3})?", ticker)
                        or symbols.canonical(ticker) != ticker):
                    reason = "ambiguous_or_noncanonical_symbol"
        if reason:
            quarantine.append({"reason": reason, "row_locator": locator, "source_url": url,
                               "raw_sha256": digest, "raw_record": json.dumps(record, ensure_ascii=False, sort_keys=True)})
            continue
        accepted.append({"ticker": ticker, "raw_ticker": record["issue_symbol"], "name": record["issuer_name"],
                         "action_date": day, "action_status": record["action_status"] or "",
                         "action_type": record["action_type"], "updated_at": record["updated_at"],
                         "market_event": record["market_event"], "query_start": start, "query_end": end,
                         "page": page, "row_locator": locator, "source_url": url,
                         "retrieved_at": retrieved_at, "raw_sha256": digest})
    return (pd.DataFrame(accepted, columns=FACT_COLUMNS), pd.DataFrame(quarantine, columns=QUARANTINE_COLUMNS),
            {"server_count": payload["count"], "returned_rows": len(payload["results"]),
             "next": payload["next"], "previous": payload["previous"], "accepted_rows": len(accepted),
             "quarantined_rows": len(quarantine), "query_completeness": "not_established"})


def evidence(facts: pd.DataFrame) -> pd.DataFrame:
    """Point claims about asserted market actions; never CIKs, runs or votes."""
    out = facts.copy()
    out["source"] = "nyse_corpax"
    out["first_date"] = out["action_date"]
    out["last_date"] = out["action_date"]
    for column in ("cik", "cusip", "permno", "published_date"):
        out[column] = ""
    out["evidence_kind"] = "exchange_market_action_claim"
    out["date_basis"] = "exchange_asserted_market_action_date_not_actual_execution"
    out["date_quality"] = "valid"
    out["source_authority"] = "primary_exchange_service"
    out["source_record_status"] = "evidence_only_not_independently_executed"
    out["note"] = ("NYSE CorpAx native action/status preserved; action date is an asserted market-action day, "
                   "not independently verified execution, legal succession or a ticker lifetime. updated_at is not publication. "
                   "No CIK, identity vote, automatic boundary or ML label is inferred; instrument type is not independently classified.")
    return out
