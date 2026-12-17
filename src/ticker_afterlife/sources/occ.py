"""Bounded OCC memo parsing for explicit UNDERLYING-equity symbol transitions.

OCC memos mostly concern options. Option Symbol/New Symbol headings alone do not
establish a stock ticker change. This parser accepts only an explicit issuer
sentence saying its trading symbol changes, and cross-checks an Underlying
Security section when present. Memos are operational summaries, not guarantees
of completeness; corrections/superseding memos must be retained separately.
"""
from __future__ import annotations

import hashlib
import io
import re
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlparse

import pandas as pd

from .. import config, http, symbols

BASE = "https://infomemo.theocc.com/infomemos?number={number}"
SOURCE = "occ_symbol_changes"
MAX_PDF_BYTES = 10 * 1024 * 1024
MAX_PDF_PAGES = 20
TRANSITION_COLS = ["memo_number", "published_date", "effective_date", "old_ticker", "new_ticker",
                   "issuer_name", "cusip", "source_url", "retrieved_at", "transport", "text_sha256",
                   "evidence_basis", "memo_status"]
_EXPLICIT = re.compile(
    r"(?:^|\n)\s*(?:The\s+Options\s+Clearing\s+Corporation\s+\(OCC\)\s+has\s+been\s+informed\s+that\s+)?"
    r"(?P<name>[A-Z][^\n()]{1,150}?)\s*\((?P<old>[A-Z0-9.$/\-]{1,15})\)\s+"
    r"will\s+change\s+its\s+trading\s+symbol\s+to\s+(?P<new>[A-Z0-9.$/\-]{1,15}),?\s+"
    r"effective\s+(?P<day>[A-Za-z]+\s+\d{1,2},?\s+\d{4})", re.I)
_UNDERLYING = re.compile(
    r"Underlying\s+Security\s*:\s*([A-Z0-9.$/\-]{1,15})\s+changes\s+to\s+([A-Z0-9.$/\-]{1,15})", re.I)


def memo_url(number: int | str) -> str:
    value = str(number)
    if not re.fullmatch(r"[1-9]\d{0,7}", value):
        raise ValueError("OCC memo number must be a positive integer")
    return BASE.format(number=value)


def _source_number(url: str) -> str:
    parsed = urlparse(url)
    query = parse_qs(parsed.query)
    if (parsed.scheme != "https" or parsed.hostname != "infomemo.theocc.com"
            or parsed.path.rstrip("/") != "/infomemos" or parsed.username or parsed.password
            or set(query) != {"number"} or len(query["number"]) != 1):
        raise ValueError("Use the canonical HTTPS OCC memo URL")
    value = query["number"][0]
    memo_url(value)
    return value


def _date(text: str) -> str:
    value = re.sub(r"\s+", " ", text.strip())
    for fmt in ("%B %d, %Y", "%B %d %Y", "%m/%d/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    raise ValueError("OCC memo contains an invalid calendar date")


def parse_memo(text: str, *, source_url: str, retrieved_at: str | None = None,
               transport: str = "publisher PDF text extraction") -> pd.DataFrame:
    """Return one explicit stock-symbol transition or raise on missing/ambiguous text."""
    number = _source_number(source_url)
    if len(text) > 2_000_000:
        raise ValueError("OCC memo text unexpectedly large")
    normalized = text.replace("\r\n", "\n").replace("\r", "\n").replace("\xa0", " ")
    marker = re.search(r"#\s*(\d+)", normalized)
    if marker is None or marker.group(1) != number:
        raise ValueError("OCC memo number missing or disagrees with source URL")
    published = re.search(r"(?:^|\n)\s*Date\s*:\s*([A-Za-z]+\s+\d{1,2},?\s+\d{4}|\d{1,2}/\d{1,2}/\d{4}|\d{4}-\d{2}-\d{2})", normalized, re.I)
    if published is None:
        raise ValueError("OCC publication date is missing")
    if re.search(r"\b(?:rescinded|supersed(?:ed|es)|correction|revised)\b", normalized, re.I):
        raise ValueError("OCC correction/superseding memo requires manual review")
    matches = list(_EXPLICIT.finditer(normalized))
    facts = {(symbols.canonical(m['old']), symbols.canonical(m['new']), _date(m['day'])) for m in matches}
    if len(facts) != 1:
        raise ValueError("OCC memo lacks one unambiguous explicit underlying-equity transition")
    old, new, effective = facts.pop()
    if not old or not new or old == new:
        raise ValueError("OCC equity transition symbols must be valid and different")
    section = _UNDERLYING.search(normalized)
    if section and (symbols.canonical(section[1]), symbols.canonical(section[2])) != (old, new):
        raise ValueError("OCC Underlying Security section contradicts the explicit transition")
    cusips = set(re.findall(r"\bCUSIP\s*:\s*([A-Z0-9*@#]{9})(?![A-Z0-9])", normalized, re.I))
    if len(cusips) > 1:
        raise ValueError("OCC memo includes multiple CUSIPs; manual review required")
    stamp = retrieved_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
    datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    record = {"memo_number": number, "published_date": _date(published[1]), "effective_date": effective,
              "old_ticker": old, "new_ticker": new, "issuer_name": matches[0]['name'].strip(),
              "cusip": next(iter(cusips), "").upper(), "source_url": memo_url(number),
              "retrieved_at": stamp, "transport": transport,
              "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
              "evidence_basis": "explicit_underlying_equity_sentence", "memo_status": "parsed_not_independently_corroborated"}
    return pd.DataFrame([record], columns=TRANSITION_COLS)


def pdf_text(content: bytes) -> str:
    if not content.startswith(b"%PDF-") or len(content) > MAX_PDF_BYTES:
        raise ValueError("Expected a bounded OCC PDF response")
    try:
        from pypdf import PdfReader
    except ImportError:
        raise RuntimeError("Install the research extra (pypdf) to extract OCC PDFs") from None
    reader = PdfReader(io.BytesIO(content))
    if len(reader.pages) > MAX_PDF_PAGES:
        raise ValueError("OCC PDF unexpectedly long")
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def fetch_memo(number: int | str) -> tuple[bytes, str, pd.DataFrame]:
    """Fetch one specified memo, not a bulk ID scan; returns bytes/text/facts."""
    url = memo_url(number)
    content = http.get(url, headers={"User-Agent": config.BROWSER_UA}, tries=2, timeout=30).content
    text = pdf_text(content)
    return content, text, parse_memo(text, source_url=url)


def transition_events(facts: pd.DataFrame) -> pd.DataFrame:
    """Proposed symbol-change events: no issuer CIK is guessed."""
    return pd.DataFrame({"date": facts["effective_date"], "event_type": "symbol_change",
        "old_ticker": facts["old_ticker"], "new_ticker": facts["new_ticker"], "cik": "",
        "old_name": facts["issuer_name"], "new_name": facts["issuer_name"], "form": "", "source": SOURCE,
        "reason": ("OCC memo=" + facts["memo_number"] + "; effective_date=" + facts["effective_date"] +
                   "; published_date=" + facts["published_date"] + "; CUSIP=" + facts["cusip"] +
                   "; explicit underlying-equity transition; " + facts["source_url"])})


def transition_evidence(facts: pd.DataFrame) -> pd.DataFrame:
    """Two dated document facts; outgoing date does NOT assert old-symbol presence."""
    parts = []
    for role, field in (("outgoing_symbol", "old_ticker"), ("incoming_symbol", "new_ticker")):
        parts.append(pd.DataFrame({"ticker": facts[field], "source": SOURCE, "name": facts["issuer_name"],
            "first_date": facts["effective_date"], "last_date": facts["effective_date"], "permno": "", "cik": "",
            "cusip": facts["cusip"], "evidence_kind": "symbol_change_document", "date_basis": "effective transition date",
            "source_url": facts["source_url"], "retrieved_at": facts["retrieved_at"], "memo_number": facts["memo_number"],
            "published_date": facts["published_date"], "transition_role": role,
            "note": "Documented transition, not a lifetime/continuity claim; outgoing symbol ceases before effective date; no CIK inferred"}))
    return pd.concat(parts, ignore_index=True)
