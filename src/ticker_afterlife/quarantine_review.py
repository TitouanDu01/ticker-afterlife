"""Small, conservative helpers for a manually reviewed primary-source batch."""
from __future__ import annotations

import re


def compact(value: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", str(value).upper())


def registered_symbol_forms(ticker: str, sec_type: str) -> set[str]:
    """Aliases only for an already identified registered-security table row.

    Do not apply these rewrites to a general ticker universe: a bare final W,
    for example, can be part of an ordinary common-stock ticker.
    """
    forms = {compact(ticker)}
    if sec_type == "PFD" and ".PR" in ticker:
        root, series = ticker.split(".PR", 1)
        forms.add(compact(root + "P" + series))
    if sec_type == "WARRANT" and ticker.endswith(".WS"):
        root = ticker[:-3]
        forms.update({compact(root + "W"), compact(root + "WT")})
    return forms


def primary_venue(value: str) -> str:
    text = re.sub(r"\s+", " ", str(value)).strip().upper()
    if "NYSE AMERICAN" in text or "NEW YORK STOCK EXCHANGE AMERICAN" in text or "NYSE (AMERICAN)" in text:
        return "NYSE American"
    if "TEXAS STOCK EXCHANGE" in text or text == "TXSE":
        return "TXSE"
    if "NYSE ARCA" in text:
        return "NYSE Arca"
    if "NASDAQ" in text:
        return "NASDAQ"
    if "NEW YORK STOCK EXCHANGE" in text or text == "NYSE":
        return "NYSE"
    return ""


def registered_row_match(cells: list[str], ticker: str, sec_type: str,
                         explicit_class_alias: str = "") -> dict | None:
    """Require one symbol cell and a concrete venue, never a substring hit."""
    cleaned = [re.sub(r"[\s\u200b]+", " ", str(x)).strip() for x in cells]
    cleaned = [x for x in cleaned if x]
    if len(cleaned) != 3:
        return None
    title, symbol, exchange = cleaned
    forms = registered_symbol_forms(ticker, sec_type)
    if explicit_class_alias:
        forms.add(compact(explicit_class_alias))
    if compact(symbol) not in forms:
        return None
    venue = primary_venue(exchange)
    if not venue:
        return None
    if sec_type == "PFD" and not re.search(r"preferred|preference", title, re.I):
        return None
    if sec_type == "WARRANT" and not re.search(r"warrant", title, re.I):
        return None
    if sec_type == "UNIT" and not re.search(r"^units?\b", title, re.I):
        return None
    return {"title": title, "native_printed_symbol": symbol,
            "native_printed_exchange": exchange, "exchange": venue}


def current_2026_directory_venue(raw_code: str, *, observation_date: str) -> str:
    """The newly documented F/M meanings are explicitly scoped to this audit.

    The June 11, 2026 Nasdaq BBO version4.0 adds F for Texas Exchange. This is
    not a historical symbology normalizer for older files or other protocols.
    """
    if not observation_date.startswith("2026-11-"):
        raise ValueError("Round-two code mapping only applies to the November2026 source snapshot")
    return {"A": "NYSE American", "N": "NYSE", "P": "NYSE Arca", "F": "TXSE",
            "M": "NYSE Texas", "Z": "Cboe BZX", "V": "IEX"}.get(raw_code, raw_code)
