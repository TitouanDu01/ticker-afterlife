"""Published historical ticker claims, without turning publication into trading.

NASD NMS designation/deletion is not exchange listing/delisting. An old public
inventory can also be stale when posted. These adapters therefore emit dated
document claims for evidence review only: no CIK, identity run or boundary vote.
"""
from __future__ import annotations

import hashlib
import re
from datetime import date, datetime
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse, urljoin

import pandas as pd

from .. import symbols

MAIL_URL = "https://user.xmission.com/~mcjathan/cgi/lwgate.cgi/CANSLIM/archives/v01.n130/Date/article-22.html"
NOTICE_BASE = "https://www.finra.org/rules-guidance/notices/"
FACT_COLUMNS = ["document_id", "source", "ticker", "raw_ticker", "name", "exchange",
                "published_date", "announced_effective_date", "effective_date_basis",
                "claim_type", "transition_role", "related_ticker", "row_locator",
                "source_url", "retrieved_at", "raw_sha256", "source_authority", "context"]
_TICKER = re.compile(r"[A-Z]{1,5}(?:\.[A-Z])?\Z")
_MONTH = r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
_NMS = r"\bNMS\b|National Market System|Nasdaq\s+National Market\b"


def _html(raw: bytes):
    if not raw or len(raw) > 4 * 1024 * 1024:
        raise ValueError("Expected a bounded historical HTML document")
    try:
        from lxml import html
    except ImportError:
        raise RuntimeError("Install the research extra (lxml) to parse historical documents") from None
    return html.fromstring(raw)


def _text(element) -> str:
    return " ".join(" ".join(element.itertext()).split())


def _date(text: str) -> str:
    value = text.strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%B %d, %Y", "%B %d %Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    return ""


def _full_dates(text: str) -> set[str]:
    strings = re.findall(rf"\b{_MONTH}\s+\d{{1,2}},?\s+(?:19|20)\d{{2}}\b", text, re.I)
    return {day for raw in strings if (day := _date(raw))}


def _ambiguous_reported_date_column(entries, date_col, published, kind):
    """Quarantine, never flip, a reported-past column with ambiguous ordering.

    In96-21 a Jan22–Feb22 additions table mixes1/22/96 and7/2/96, then
    resumes2/13/96. A month-first interpretation puts several reported-past
    entries after publication, while day-first would place them before it.
    Neither convention can safely be imposed on the entire printed column.
    """
    if date_col is None or kind != "reported_nms_designation_claim":
        return False
    for values in entries[1:]:
        if len(values) != len(entries[0]):
            continue
        raw = values[date_col]
        month_first = _date(raw)
        if not month_first or month_first <= published:
            continue
        for fmt in ("%d/%m/%y", "%d/%m/%Y"):
            try:
                day_first = datetime.strptime(raw, fmt).date().isoformat()
            except ValueError:
                continue
            if day_first <= published and day_first != month_first:
                return True
    return False


def _base(raw: bytes, url: str, retrieved_at: str) -> dict:
    stamp = datetime.fromisoformat(retrieved_at.replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("retrieved_at requires an explicit timezone")
    return {"source_url": url, "retrieved_at": retrieved_at,
            "raw_sha256": hashlib.sha256(raw).hexdigest()}


def parse_canslim(raw: bytes, *, source_url: str = MAIL_URL, retrieved_at: str) -> pd.DataFrame:
    """Parse the 7-Apr-1997 forwarded inventory as printed claims, not lifetimes.

    Rows with ambiguous spaced symbols (for example ZLC X) remain unparsed and
    are counted. Funds/warrants are not silently called common stock. Original
    descriptors remain intact and exchange/CIK are deliberately unknown.
    """
    if source_url != MAIL_URL:
        raise ValueError("This adapter is scoped to the verified CANSLIM inventory URL")
    root = _html(raw)
    pre = root.xpath("//pre")
    if len(pre) != 1:
        raise ValueError("Expected one archived mailing-list body")
    body = pre[0].text_content()
    if "List of Stock Symbols/Company Names" not in body or "cut here" not in body:
        raise ValueError("Missing historical inventory markers")
    dates = root.xpath("//p[strong[contains(.,'Date:')]]")
    header = next((_text(p) for p in dates if "1997" in _text(p)), "")
    match = re.search(r"Date:\s*(.+)", header)
    if not match:
        raise ValueError("Missing archive publication date")
    try:
        published = parsedate_to_datetime(match[1]).date().isoformat()
    except (TypeError, ValueError):
        raise ValueError("Invalid archive publication date") from None
    if published != "1997-04-07":
        raise ValueError("Archive date differs from the scoped inventory")
    payload = body.split("cut here", 1)[1].split("End of forwarded mail", 1)[0]
    base = _base(raw, source_url, retrieved_at)
    rows, ambiguous = [], []
    for number, line in enumerate(payload.splitlines(), 1):
        if not re.match(r"^[A-Z][A-Z0-9.\-]*\s", line):
            continue
        # The verified document uses an eight-character symbol field. Classes
        # and warrant codes can sit inside it ("BRK  A  ", "ZLC X   "). A
        # whitespace-delimited parser would invent a bare BRK ticker and put
        # its class in the company name. Preserve these rows for review.
        raw_ticker, name = line[:8].strip(), line[8:].strip()
        ticker = symbols.canonical(raw_ticker)
        if " " in raw_ticker or not _TICKER.fullmatch(ticker) or len(name) < 3:
            ambiguous.append({"line": number, "raw_text": line})
            continue
        rows.append({**base, "document_id": "canslim_19970407", "source": "canslim_inventory",
                     "ticker": ticker, "raw_ticker": raw_ticker, "name": name, "exchange": "",
                     "published_date": published, "announced_effective_date": "",
                     "effective_date_basis": "unknown_underlying_inventory_date",
                     "claim_type": "published_inventory_claim", "transition_role": "", "related_ticker": "",
                     "row_locator": f"forwarded inventory line {number}",
                     "source_authority": "public_mailing_list_inventory_unverified",
                     "context": "Forwarded symbol/name inventory; publication day does not establish contemporaneous ticker use or continuous listing."})
    frame = pd.DataFrame(rows, columns=FACT_COLUMNS).drop_duplicates(["ticker", "name"])
    if frame.empty:
        raise ValueError("Historical inventory contains no accepted rows")
    frame.attrs["ambiguous_rows"] = ambiguous
    return frame


def discover_nms_notices(raw: bytes, *, index_url: str) -> list[dict]:
    """Discover bounded candidates from actual FINRA index rows, not guessed IDs."""
    root = _html(raw)
    rows = []
    for tr in root.xpath("//table//tr"):
        description = _text(tr)
        if not (re.search(_NMS, description, re.I)
                and re.search(r"securit|issue|stocks|addition|phase|join|grows|expansion", description, re.I)):
            continue
        links = tr.xpath(".//a[contains(@href,'/rules-guidance/notices/')]/@href")
        if not links:
            continue
        url = urljoin(NOTICE_BASE, links[0])
        parsed = urlparse(url)
        if (parsed.scheme != "https" or parsed.hostname != "www.finra.org" or parsed.username
                or parsed.password or parsed.query or parsed.fragment
                or not re.fullmatch(r"/rules-guidance/notices/\d{2}-\d+", parsed.path)):
            continue
        rows.append({"source_url": url, "index_url": index_url, "index_description": description})
    return list({row["source_url"]: row for row in rows}.values())


def parse_nasd_notice(raw: bytes, *, source_url: str, retrieved_at: str) -> pd.DataFrame:
    """Parse explicit NMS tables into publication-day document observations.

    Announced designations/deletions stay NMS events, never generic listings.
    Row change dates are retained separately; prospective schedules remain
    announced facts rather than evidence that the action actually occurred.
    """
    parsed = urlparse(source_url)
    match = re.fullmatch(r"/rules-guidance/notices/(\d{2}-\d+)", parsed.path)
    if (parsed.scheme != "https" or parsed.hostname != "www.finra.org" or not match
            or parsed.query or parsed.fragment or parsed.username or parsed.password):
        raise ValueError("Use an attributed canonical FINRA notice URL")
    number = match[1]
    root = _html(raw)
    main = root.xpath("//main")
    if len(main) != 1:
        raise ValueError("Missing FINRA main article")
    main = main[0]
    article = _text(main)
    # Official1996 pages use lowercase "to". Accept typography differences,
    # while requiring the complete number (84-59 must not match84-590).
    if not re.search(rf"\bNotice\s+To\s+Members\s+{re.escape(number)}\b", article, re.I):
        raise ValueError("Notice number differs from source URL")
    if not re.search(_NMS, article, re.I):
        raise ValueError("Not a scoped NASD National Market System notice")
    times = main.xpath(".//time/@datetime")
    published = _date(times[0][:10]) if times else ""
    if not published or not published.startswith("19" + number[:2]):
        raise ValueError("Notice publication date missing or inconsistent")
    base = _base(raw, source_url, retrieved_at)
    rows, skipped, context, blank_headers = [], [], [], []
    table_number = 0
    for node in main.iter():
        if not isinstance(node.tag, str) or node.tag.lower() not in {"p", "h2", "h3", "h4", "table"}:
            continue
        if any(parent.tag == "table" for parent in node.iterancestors()):
            continue
        if node.tag != "table":
            text = _text(node)
            if text:
                context.append(text)
            continue
        table_number += 1
        preceding = " ".join(context[-3:])
        nearest = next((c for c in reversed(context) if re.search(r"deletion|addition|changes|scheduled|join|phase|inclusion|\bissues listed\b|\bcommenced trading\b|\bwill enter\b", c, re.I)), "")
        context = []
        entries = [[_text(cell) for cell in tr.xpath("./th|./td")] for tr in node.xpath(".//tr")]
        entries = [r for r in entries if any(r)]
        if not entries:
            continue
        header = [re.sub(r"\s+", " ", c.lower()).strip() for c in entries[0]]
        # Some archived NASD change tables omit the middle header entirely.
        # Only the exact three-column structure plus an explicit nearby
        # symbol/name-change heading establishes that column's meaning.
        blank_name_header = (header == ["new/old symbol", "", "date of change"]
                             and bool(re.search(r"\bsymbol\b.*\bname\b.*\bchanges\b", preceding, re.I)))
        if not any("symbol" in c for c in header) or not (blank_name_header or any("company" in c or "name" in c or "security" in c for c in header)):
            skipped.append({"table": table_number, "reason": "unsupported_header", "header": header})
            continue
        if re.search(r"FIPS|Fixed Income|Coupon|Maturity", " ".join(header), re.I):
            skipped.append({"table": table_number, "reason": "fixed_income_not_equity"})
            continue
        symbol_col = next(j for j, h in enumerate(header) if "symbol" in h)
        name_col = 1 if blank_name_header else next(j for j, h in enumerate(header) if "company" in h or "name" in h or "security" in h)
        if blank_name_header:
            blank_headers.append({"table": table_number, "printed_header": entries[0],
                                  "basis": "exact_new_old_symbol_blank_date_shape_with_explicit_symbol_name_change_heading"})
        date_col = next((j for j, h in enumerate(header) if "date" in h), None)
        combined_change = "new/old" in header[symbol_col]
        old_col = next((j for j, h in enumerate(header) if "old" in h and "symbol" in h and "new" not in h), None)
        new_col = next((j for j, h in enumerate(header) if "new" in h and "symbol" in h and "old" not in h), None)
        # Notice 86-78 prints "Date of Entity" in its Interim Additions table.
        # Its original header/date remain untouched; only the surrounding
        # completed-entry claim is classified, never legal entity creation.
        kind = ("announced_symbol_or_name_change" if combined_change or (old_col is not None and new_col is not None)
                else "nms_designation_deletion_claim" if re.search("deletion", nearest, re.I)
                else "pending_nms_designation_claim" if re.search(r"pending|filed for inclusion|may commence", nearest, re.I)
                else "reported_nms_designation_claim" if (re.search(r"\bjoined\b|were added|\bcommenced trading\b", nearest, re.I)
                     or (any("entry date" in h for h in header) and re.search(r"\bas of\b.*\bissues listed\b", nearest, re.I))
                     or (date_col is not None and ("entry" in header[date_col] or header[date_col] == "date of entity")
                         and re.search(r"\binterim additions\b", nearest, re.I)
                         and not re.search(r"scheduled|\bwill\b|\bmay\b|pending", nearest, re.I)))
                else "prospective_nms_designation_claim" if re.search(r"scheduled|\bwill\b|\bjoin(?:ing)?\b|addition|phase", nearest, re.I)
                else "nms_table_document_claim")
        schedule = _full_dates(nearest)
        if not schedule and kind == "prospective_nms_designation_claim":
            # A short table lead-in may omit the year after the preceding
            # paragraph spelled the same scheduled day out in full. Retain
            # only a unique explicitly printed date whose month/day repeats.
            candidates = _full_dates(preceding)
            if len(candidates) == 1:
                candidate = next(iter(candidates))
                day = date.fromisoformat(candidate)
                if re.search(rf"\b{day.strftime('%B')}\s+0?{day.day}(?:\b|,)", nearest, re.I):
                    schedule = candidates
        scheduled = next(iter(schedule)) if len(schedule) == 1 and kind == "prospective_nms_designation_claim" else ""
        quarantine_date_column = _ambiguous_reported_date_column(entries, date_col, published, kind)
        for at, values in enumerate(entries[1:], 2):
            if len(values) != len(header):
                skipped.append({"table": table_number, "row": at, "reason": "column_count"})
                continue
            name = values[name_col]
            if not name:
                continue
            if date_col is not None and values[date_col] and not _date(values[date_col]):
                # Broken archived cells can contain a missing date separator
                # ("2/1496") or a wrapped security descriptor ("ADR)/").
                # Retain the source row for review; never repair a printed
                # date or accept a displaced field as an action observation.
                skipped.append({"table": table_number, "row": at, "reason": "unparsed_action_date",
                                "raw_date": values[date_col], "raw_ticker": values[symbol_col],
                                "raw_name": name})
                continue
            # Do not treat a wrapped name and its next-row date as a complete
            # first-row claim. Keep both original fragments for review; never
            # borrow a date or silently reconstruct the issuer's full name.
            if combined_change and date_col is not None and not values[date_col] and at < len(entries):
                following = entries[at]
                if (len(following) == len(header) and not following[symbol_col]
                        and following[name_col] and _date(following[date_col])):
                    skipped.append({"table": table_number, "row": at, "reason": "wrapped_change_row_requires_review",
                                    "raw_ticker": values[symbol_col], "raw_name": name})
                    continue
            effective = _date(values[date_col]) if date_col is not None else scheduled
            if date_col is not None and effective:
                basis = ("explicit_row_entry_date" if "entry" in header[date_col]
                         else "explicit_row_change_date" if "change" in header[date_col]
                         else "explicit_row_status_date")
            else:
                basis = "explicit_announced_schedule" if scheduled else "not_resolved"
            if quarantine_date_column and effective:
                skipped.append({"table": table_number, "row": at, "reason": "ambiguous_numeric_action_date_order",
                                "raw_date": values[date_col], "raw_ticker": values[symbol_col],
                                "raw_name": name, "retained_publication_claim": True})
                effective, basis = "", "quarantined_numeric_date_order"
            pairs = [(values[symbol_col], "", "")]
            if combined_change:
                parts = values[symbol_col].split("/")
                if len(parts) != 2:
                    skipped.append({"table": table_number, "row": at, "reason": "ambiguous_new_old_symbols"})
                    continue
                pairs = [(parts[0], "incoming", parts[1]), (parts[1], "outgoing", parts[0])]
            elif old_col is not None and new_col is not None:
                pairs = [(values[new_col], "incoming", values[old_col]), (values[old_col], "outgoing", values[new_col])]
            for raw_ticker, role, related in pairs:
                ticker = symbols.canonical(raw_ticker)
                if not _TICKER.fullmatch(ticker):
                    skipped.append({"table": table_number, "row": at, "reason": "ambiguous_ticker", "raw_ticker": raw_ticker})
                    continue
                rows.append({**base, "document_id": "nasd_" + number, "source": "nasd_nms_notice",
                             "ticker": ticker, "raw_ticker": raw_ticker, "name": name, "exchange": "NASDAQ",
                             "published_date": published, "announced_effective_date": effective,
                             "effective_date_basis": basis, "claim_type": kind,
                             "transition_role": role, "related_ticker": symbols.canonical(related),
                             "row_locator": f"table {table_number}, row {at}",
                             "source_authority": "primary_nasd_notice_on_finra",
                             "context": preceding or nearest})
    frame = pd.DataFrame(rows, columns=FACT_COLUMNS).drop_duplicates()
    if frame.empty:
        raise ValueError("No supported equity tables in the historical notice")
    frame.attrs["skipped_rows_or_tables"] = skipped
    if blank_headers:
        frame.attrs["context_qualified_blank_headers"] = blank_headers
    return frame


def evidence(facts: pd.DataFrame) -> pd.DataFrame:
    """Dated published claims only; never emit inferred CIKs or identity votes."""
    required = set(FACT_COLUMNS)
    if missing := required - set(facts):
        raise ValueError(f"Historical facts missing columns: {sorted(missing)}")
    for value in facts.published_date:
        if not _date(value):
            raise ValueError("Historical published claims require real dates")
    out = facts.copy()
    out["first_date"] = out["published_date"]
    out["last_date"] = out["published_date"]
    out["permno"], out["cik"], out["cusip"] = "", "", ""
    out["evidence_kind"] = "historical_published_document_claim"
    out["date_basis"] = "publisher_asserted_publication_day_not_ticker_validity_or_trading_date"
    out["note"] = ("Printed historical claim, not a verified listing lifetime. "
                   "NMS designation/deletion is not exchange listing/delisting; schedules may be prospective. "
                   "Inventory source freshness is unverified; CIK is not inferred.")
    out["n_observations"] = 1
    return out.drop_duplicates().reset_index(drop=True)
