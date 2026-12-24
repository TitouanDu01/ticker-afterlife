"""Project scope: stocks listed on the NYSE or the NASDAQ.

Sources label security types and exchanges in different ways ("CS", "Common Stock",
"XNAS", "Nasdaq"). This module reduces them to one security class and one exchange
group per identity period, and marks the periods inside the project scope. Rows outside
the scope stay in the database: a ticker reused by an ETF or an OTC shell is still a
collision for whoever joins data on tickers.
"""
from __future__ import annotations

import re

import pandas as pd

CLASS_BY_TYPE = {
    "CS": "common_stock", "OS": "common_stock", "COMMON STOCK": "common_stock", "REIT": "common_stock",
    "PARTNERSHIP SHARES": "common_stock",
    "ADRC": "adr", "ADRP": "adr", "DEPOSITARY RECEIPT": "adr",
    "ETF": "fund", "ETN": "fund", "ETS": "fund", "ETV": "fund", "FUND": "fund", "INDEX": "fund",
    "SP": "fund",
    "WARRANT": "warrant", "RIGHT": "right", "UNIT": "unit", "PFD": "preferred",
    "NOTE": "debt", "BOND": "debt", "DEBT": "debt",
}
STOCK_CLASSES = {"common_stock", "adr"}
NAME_CLASSES = [                       # used only when no source gives a security type
    ("warrant", re.compile(r"\bWARRANTS?\b|\bWTS?\b", re.I)),
    ("unit", re.compile(r"\bUNITS?\s*$", re.I)),
    ("right", re.compile(r"\bRIGHTS?\s*$|\bRTS\b", re.I)),
    ("adr", re.compile(r"^(?!.*\b(?:PREF\w*|PFD)\b).*\bAMERICAN DEPOSITARY SHARES?\b", re.I)),      # Shire (SHPGY); other depositary shares are preferred
    ("preferred", re.compile(r"\bPREFERRED (?:STOCK|SHARES?)\b|\bPFD\b|\bDEPOSITARY SHARES?\b", re.I)),
    ("fund", re.compile(r"\bETF\b|\bETN\b|\bFUNDS?\s*$|\bISHARES\b|\bSPDR\b|\bPROSHARES\b", re.I)),
]
ISSUER_STATED_SOURCES = {"tenk_item5", "sec_fiche", "prospectus_424b"}   # the filer states the symbol of its own shares
LISTED_STOCK_SOURCES = {"symbol_list"}  # 1990-1996 symbol lists print stocks, with a few units and funds  # a 10-K Item 5 symbol is the registrant's common equity

GROUP_BY_EXCHANGE = {
    "XNAS": "NASDAQ", "NASDAQ": "NASDAQ",
    "XNYS": "NYSE", "NYSE": "NYSE",
    "XASE": "NYSE American", "AMEX": "NYSE American", "NYSE AMERICAN": "NYSE American",
    "NYSE MKT": "NYSE American",
    "ARCX": "NYSE Arca", "NYSE ARCA": "NYSE Arca",
    "BATS": "Cboe", "CBOE": "Cboe", "CBOE BZX": "Cboe",
    "OTC": "OTC", "OTCBB": "OTC",
    "REGIONAL": "regional",
    "TXSE": "TXSE", "F": "TXSE",       # Texas Stock Exchange (F in the NASDAQ directory)
}
SCOPE_EXCHANGES = {"NYSE", "NASDAQ"}
CORE_SCOPE = "nyse_nasdaq_stock"

# Exchange named in a sentence. NASDAQ is tested before OTC: old reports describe the
# NASDAQ National Market as "over-the-counter".
TEXT_EXCHANGES = [
    ("NYSE", re.compile(r"new york stock exchange|\bnyse\b(?!\s+(?:american|amex|mkt|arca))", re.I)),
    ("NYSE American", re.compile(r"american stock exchange|\bamex\b|\bnyse\s+(?:american|mkt|amex)\b", re.I)),
    ("NYSE Arca", re.compile(r"\bnyse\s+arca\b", re.I)),
    ("NASDAQ", re.compile(r"nasdaq|national market|small-?cap market", re.I)),
    ("OTC", re.compile(r"bulletin board|otcbb|pink sheets|over-the-counter", re.I)),
    ("regional", re.compile(r"(?:pacific|boston|chicago|philadelphia|midwest) stock exchange", re.I)),
]


def security_class(sec_type: str, name: str = "", sources: str = "") -> str:
    """common_stock, adr, fund, warrant, right, unit, preferred or unknown."""
    known = CLASS_BY_TYPE.get(str(sec_type or "").strip().upper())
    if known:
        return known
    if ISSUER_STATED_SOURCES & set(str(sources or "").split(",")):
        return "common_stock"                      # stronger than a word in the name
    for label, pattern in NAME_CLASSES:
        if pattern.search(str(name or "")):
            return label
    if LISTED_STOCK_SOURCES & set(str(sources or "").split(",")):
        return "common_stock"                      # lists of stocks: weaker than a word in the name
    return "unknown"


def exchange_group(exchange: str) -> str:
    """NYSE, NASDAQ, NYSE American, NYSE Arca, Cboe, OTC, regional, other or '' (unknown)."""
    text = str(exchange or "").strip().upper()
    if not text:
        return ""
    return GROUP_BY_EXCHANGE.get(text, "other")


def exchange_from_text(sentence: str, ticker: str = "") -> str:
    """Exchange named closest to the ticker in a sentence; '' when none is named."""
    text = str(sentence or "")
    anchor = len(text)
    if ticker:                                     # whole-word ticker, preferably after the word "symbol"
        word = re.compile(r"(?<![A-Za-z])" + re.escape(ticker) + r"(?![A-Za-z])")
        marker = re.search(r"symbol", text, re.I)
        found = (word.search(text, marker.end()) if marker else None) or word.search(text)
        anchor = found.start() if found else len(text)
    # an exchange named before the ticker wins over one named after it ("...; formerly Nasdaq")
    hits = [((m.start() > anchor, abs(m.start() - anchor)), label)
            for label, pattern in TEXT_EXCHANGES for m in pattern.finditer(text)]
    if not hits:
        return ""
    labels = {label for _, label in hits}
    if "NASDAQ" in labels:
        hits = [h for h in hits if h[1] != "OTC"]
    return min(hits)[1]


def scope_of(sec_class: str, group: str) -> str:
    """nyse_nasdaq_stock, other_security, other_venue or unknown."""
    if sec_class not in STOCK_CLASSES and sec_class != "unknown":
        return "other_security"
    if group and group not in SCOPE_EXCHANGES:
        return "other_venue"
    if sec_class == "unknown" or not group:
        return "unknown"
    return CORE_SCOPE


def inherit_successor_class(identity: pd.DataFrame, classes: list[str]) -> list[str]:
    """A holding-company successor (Navient Holdings 2026) often has no security type yet:
    it trades the same stock as the period just before it on the same ticker."""
    if "relation_to_previous" not in identity.columns:
        return classes
    out = list(classes)
    frame = identity.assign(_cls=classes, _pos=range(len(identity))).sort_values(["ticker", "valid_from"])
    prev_cls: dict[str, str] = {}
    for ticker, rel, cls, pos in zip(frame["ticker"], frame["relation_to_previous"], frame["_cls"], frame["_pos"]):
        if cls == "unknown" and rel == "successor" and prev_cls.get(ticker, "unknown") != "unknown":
            out[pos] = prev_cls[ticker]
        prev_cls[ticker] = out[pos]
    return out


def annotate(identity: pd.DataFrame, directory: dict[str, tuple[str, str]] | None = None,
             sic: dict[str, str] | None = None, funds: frozenset[str] = frozenset(),
             by_hand: dict[tuple[str, str], str] | None = None) -> pd.DataFrame:
    """Add security_class, class_basis, exchange_group and scope to the identity table (new frame)."""
    from . import security_types

    classes = [security_class(t, n, s) for t, n, s in
               zip(identity["sec_type"], identity["issuer_name"], identity["sources"])]
    classes = inherit_successor_class(identity, classes)
    groups = [exchange_group(x) for x in identity["exchange"]]
    out = identity.assign(security_class=classes, exchange_group=groups)
    if {"ticker", "cik", "valid_from", "valid_to", "is_active"} <= set(out.columns):
        out = security_types.reclassify(out, directory or {}, sic, funds, by_hand)
    return out.assign(scope=[scope_of(c, g) for c, g in zip(out["security_class"], groups)])
