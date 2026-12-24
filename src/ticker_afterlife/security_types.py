"""Second look at the security type of each period.

`scope.security_class` reads the type given by a source, or a few words in the name. It
leaves two kinds of mistakes: notes, preferred shares and funds taken for common stocks, and
about four thousand old periods without any type. This module corrects them:

1. notes and trust certificates, recognised by their name, and ADRs that a list calls a plain stock;
2. when-issued lines that lasted two months or less, by their name or because the symbol is another symbol of the company
   and a W (UTXW, eight days before UTX became RTX);
3. closed-end funds, by their name or because they send the SEC the reports of a fund and never the annual report
   of a company (`data/reference/registered_funds.csv`); the listed lending companies with "Fund" in their name stay;
4. for a ticker in use, or that left a few weeks ago, the wording of the latest NASDAQ directory;
5. fifth letter of a NASDAQ ticker, when the four-letter stock of the same company is listed
   at the same time (GAIN and GAING), and the letters P, O, N and M, kept for preferred shares,
   unless they belong to the name (COSMO, NOXSO). W, U and V always mean a warrant, a unit and a when-issued share;
6. what is left without a type on NYSE or NASDAQ is a common stock when the company has an
   SEC number or is in a quarterly list, and nothing in its ticker or name says otherwise
   (`class_basis = inferred`). The lists give no type before 2017, or after a stock has left for the OTC market.
"""
from __future__ import annotations

import re

import pandas as pd

from .scope import NAME_CLASSES, STOCK_CLASSES

DEBT = re.compile(r"\d\s*%.*\b(?:NOTES?|DEBENTURES?|DEB|BONDS?|DUE)\b|\b(?:SENIOR|SUBORDINATED|JUNIOR|MEDIUM[- ]TERM)\s+(?:\w+\s+)?"
                  r"(?:NOTES?|DEBENTURES?)\b|\bCORTS\b|\bSTRATS\b|\bSATURNS\b|\bTRUST CERTIFICATES?\b|\bNOTES? DUE\b", re.I)
CERTIFICATES = re.compile(r"\bSTRUCTURED PRODUCTS CO?R?P|\bLEHMAN ABS CORP|\bCABCO TR|\bPREFERREDPLUS\b|\bPPLUS\b|\bCORTS\b|\b1ST MTG\b|"
                          r"\bSTRUCTURED ASSET CO|\b(?:BEARS? STEARNS|MERRILL LYNCH) DEPOSITO|\bSYNTHETIC FIXED|\bCORPORATE BACKED TR|\bTRUST CTFS\b|"
                          r"\b\d{1,2}(?:\.\d+)?\s*%.*(?:\b20[1-9]\d\b|\"\d\d\"|\bSER\b|\d/\d\d/\d\d)|\bSER\S* .*\d\.\d+\s*%", re.I)
# preferred securities sold by a bank through a trust or a subsidiary (Wintrust Capital Trust I, Webster Preferred Capital)
TRUST_PREFERRED = re.compile(r"\bCAP(?:ITAL)? TR(?:UST)? (?:[IVX]+|\d)\b|\bPREFERRED CAPITAL\b|\bMORGAN STANLEY CAPITAL TR\b|-PFD [A-Z]$", re.I)
NASDAQ_FIFTH = {"W": "warrant", "U": "unit", "V": "when_issued"}
NASDAQ_PREFERRED = re.compile(r"[A-Z]{4}[PONM]")      # first to fourth preferred of the company
# bank notes that follow an index or another stock, small bonds listed like shares, and the NYSE indexes that some lists carry
STRUCTURED = re.compile(r"\bMITTS\b|\bDECS\b|\b(?:PUBLIC|\d) STEERS\b|\bSTEERS TR|\bPRIDES\b|\bPEPS\b|\bYEELDS?\b|\bEXCH NT|\bSTRYPES\b|\bQUI(?:BS?|DS|CS?)\b|\bSAILS\b|\bPERQS\b|\bIDXCL\b|\bNTS \d{4}|\bJR DEB\b|\d \d/\d SR\b|^NYSE .*\bINDEX$|^S&P GLOBAL \d+ INDEX", re.I)
ADR = re.compile(r"\bAMERICAN DEPOSIT[AO]RY\b|\bAM(?:ER(?:ICAN)?)? DEP\.? S(?:HS?|HARES?)\b|(?<![/\w])ADRS?\b|(?<=\s)ADSS?\b(?!-)", re.I)
REPRESENTS = re.compile(r"\b(?:REP\w*|RPT\w*|\d+|ONE|EACH|EA)\b(?: \w+)* PFD\b(?: SHS?\b)?", re.I)        # the listed ADR of a Brazilian stock stands for its preferred shares
WHEN_ISSUED = re.compile(r"\bWHEN[- ]ISSUED\b|\sW\.I\.?\s*$|\sWI\s*$", re.I)
WHEN_ISSUED_DAYS = 60
FUND = re.compile(r"\bFUND\b|\bFDS?\b|\bTERM TR(?:UST)?\b|\bMNI (?:INCM|SECS)\b|\bINC(?:OME|M) (?:TR|TST|SECS)\b|\bMUNI\w*\b.*\b(?:TR|TST|TRUST|INCOME|PORTFOLIO)\b|"
                  r"\bNUVEEN\b|\bBLACKROCK\b.*\bTR(?:UST)?\b|\bVAN KAMP\w*\b.*\b(?:TST|TR|TRUST)\b|\bVAN KAM\w*\b.*\b(?:MUN\w*|CONVERTIBLE)\b|\bTAURUS MUNI|"
                  r"\bPTFL\b|\bPORTF II|\bGOVT INC|\bSTRATEGIC GOVT|\bGLOBAL GOVTS|\bINC(?:OME|M) ADV\w*\b|\bINTER GOVT|\bMULTI-GOVERNMENT|\bAMERICAS INCOME TR|\bINCM SEC\b|"
                  r"\bPUTNAM (?:MASTER|HIGH|MANAGED|DIVERS)|\bMFS (?:INCOME|MULTIMARKET|INTERMEDIATE)|\bTRSBI\b", re.I)
LENDERS = re.compile(r"\b(?:SECURED|DIRECT|SPECIALTY) LENDING\b|\bINCOME FUND, INC|\bMSC INCOME\b|\bLENDING FUND\b|\bCREDIT FUND\b|"
                     r"\bPRIVATE CREDIT\b|\bLOAN FUND\b|\bCAPITAL SOUTHWEST\b|\bNUVEEN (?:INVESTMENTS|COMPANY|CHURCHILL|\(?JOHN)|\bJOHN NUVEEN\b|"
                     r"\bREAL(?:TY| ESTATE)\b|\bRLTY\b|\bMORTGAGE\b|\bPROP\w*\b|\bAMERICA FIRST\b|\bPARTNERS\b|\bVESTIN\b|\bROYALTY\b", re.I)   # companies, not funds
SUFFIX = {**{c: "preferred" for c in "GHILMNOPZ"}, "W": "warrant", "U": "unit", "R": "right"}
SHARE_CLASS_NOT_SUFFIX = {"GOOGL"}
EXPLICIT_STOCK = re.compile(r"\b(?:COM|COMMON|ORD|ORDINARY|ADR|ADS|SHS|CL(?:ASS)?[- ][A-K]|SER(?:IE)?S? [A-K])\b", re.I)
PARTNERSHIP_SHARES = re.compile(r"\b(?:COM(?:MON)?|BENEFICIAL|DEPOSITARY) UNITS?(?: CERTIFICATES?)?\b", re.I)      # what a listed partnership calls its shares
NOT_INFERRED = re.compile(r"\bNOTES?\b|\bBONDS?\b|\bINDEX\b|\bETNS?\b|\bPORTFOLIO\b|\bCERTIFICATES?\b|\bPFD\b|\bPREF\b|"
                          r"\bPREFERRED\b|\bWARRANTS?\b|\b(?:SUB)?UNITS?\b|\bRIGHTS?\b|\bESCROW\b|\bLIQUIDAT|\bPOWERSHARES\b|\bWISDOMTREE T|\bACUSH|\bCTFS?\b|\bNASDAQ-100\b|\bF[DU]N?D?S?\s?I+\b|\b(?:MICRO-CAP|VALUE) TRUST\b", re.I)
LISTS = {"massive_hist", "nasdaq_cross"}               # quarterly and daily lists of what is on the exchanges
BAD_FIFTH = set("DEWRUPQVLMNOZ")
NOT_COMMON = re.compile(r"\d\s*%|\bPREFERRED\b|\bPFD\b|\bNOTES?\b|\bDUE \d|\bCORPORATE UNITS?\b|\bHLDRS\b|\bFUND\b|\bFD\b|\bMUNI(?:CIPAL)?\b.*\b(?:TR|TRUST|TST|FUND)\b|"
                        r"\bINCOME (?:TR|TRUST|TST)\b|\b(?:YIELD|DVD|DIVIDEND) (?:TR|TRUST|TST)\b|\bWHEN[- ]ISSUED\b|\bTEST\b|\bBLACKROCK .*\bTR(?:UST)?\b|\bMERRILL LYNCH\b", re.I)
REAL_COMPANY_SIC = {"1311", "6199", "6798"}          # oil royalty trusts, mortgage partnerships, REITs: some sources say "fund" or "unit"
DIRECTORY = [
    ("warrant", re.compile(r"\bWARRANTS?\b", re.I)),
    ("unit", re.compile(r"(?<!COMMON )(?<!DEPOSITARY )\bUNITS?\b(?!.*\bCOMMON UNITS?\b)(?! OF BENEFICIAL)(?! CERTIFICATES)", re.I)),
    ("right", re.compile(r"\bRIGHTS?\b(?!\s+TO\s+RECEIVE)", re.I)),
    ("adr", re.compile(r"^(?!.*(?:\d\s*%|\bPERPETUAL\b|\bCUMULATIVE\b)).*(?:\bAMERICAN DEPOSITARY\b|\bADSS?\b|\bADRS?\b)", re.I)),
    ("debt", re.compile(r"\bNOTES?\b|\bDEBENTURES?\b|\bBONDS?\b", re.I)),
    ("fund", re.compile(r"\bETNS?\b|\bETF\b|\bEXCHANGE[- ]TRADED NOTES?\b", re.I)),
    ("preferred", re.compile(r"\bPREFERRED\b|\bPREFERENCE\b", re.I)),
    ("adr", re.compile(r"\bAMERICAN DEPOSITARY\b|\bADSS?\b|\bADRS?\b", re.I)),
    ("common_stock", re.compile(r"\bCOMMON (?:STOCK|SHARES?|UNITS?)\b|\bUNITS? OF BENEFICIAL\b|\bUNIT CERTIFICATES\b|\bORDINARY SHARES?\b|\bCLASS [A-Z]\b|\bSHARES? OF BENEFICIAL\b", re.I)),
]


SAME_HOLDER_DAYS = 45


def directory_class(name: str, sec_type: str) -> str:
    """Type stated by the NASDAQ directory, '' when the wording does not say."""
    if str(sec_type).upper() == "ETF":
        return "fund"
    text = str(name or "")
    if re.search(r"\bETNS?\b", text, re.I):
        return "fund"
    if re.search(r"\b(?:CORPORATE|EQUITY) UNITS?\b", text, re.I):      # sold beside the stock, exchanged for shares later
        return "preferred"
    own = text.split(" - ", 1)[-1] or text                              # "Preferred Bank - Common Stock": the name says nothing
    return next((label for label, pattern in DIRECTORY if pattern.search(own)), "")


def by_name(name: str, days: float) -> str:
    """debt, preferred, when_issued or fund when the name says so, else ''."""
    text = str(name or "")
    if DEBT.search(text) or CERTIFICATES.search(text) or STRUCTURED.search(text):
        return "debt"
    if TRUST_PREFERRED.search(text):
        return "preferred"
    if days <= WHEN_ISSUED_DAYS and WHEN_ISSUED.search(text):
        return "when_issued"
    if FUND.search(text) and not LENDERS.search(text):
        return "fund"
    return ""


def _first_word(name: str) -> str:
    word = re.sub(r"[^A-Z ]", "", str(name).upper()).split(" ")[0]
    return word if len(word) >= 5 else ""


def _can_infer(ticker: str, name: str) -> bool:
    name = PARTNERSHIP_SHARES.sub("", name)
    if NOT_INFERRED.search(name) or any(p.search(name) for _, p in NAME_CLASSES):
        return False
    if re.fullmatch(r"[A-Z]{1,4}(?:\.[AB])?", ticker):
        return True
    return bool(re.fullmatch(r"[A-Z]{5}", ticker)) and ticker[4] not in BAD_FIFTH and (ticker[4] == "F" or bool(EXPLICIT_STOCK.search(name)))


def reclassify(identity: pd.DataFrame, directory: dict[str, tuple[str, str]], sic: dict[str, str] | None = None,
               funds: frozenset[str] = frozenset(), by_hand: dict[tuple[str, str], str] | None = None) -> pd.DataFrame:
    """security_class corrected and class_basis added ('source', 'name', 'directory', 'ticker', 'inferred').

    `directory`: ticker -> (type, last day in the NASDAQ directory). It describes the holder of that day only.
    `funds`: SEC numbers of registered funds. `by_hand`: (ticker, issuer_id) -> type of the securities whose name gives no clue
    (a bond listed under the name of its company, the code of a broker): `data/reference/not_stocks.csv`.
    """
    today = pd.Timestamp.now().normalize()
    start = pd.to_datetime(identity["valid_from"])
    end = pd.to_datetime(identity["valid_to"].replace("", None)).fillna(today)
    days = (end - start).dt.days
    active = identity["is_active"].astype(bool)
    roots: dict[tuple[str, str], list] = {}             # four-letter stocks, by SEC number and by first word of the name
    for ticker, cik, name, a, b in zip(identity["ticker"], identity["cik"].fillna(""), identity["issuer_name"].fillna(""), start, end):
        for key in {cik, _first_word(name)} - {""} if len(ticker) == 4 else ():
            roots.setdefault((ticker, key), []).append((a, b))
    symbols = identity[identity["cik"].fillna("").ne("")].groupby("cik")["ticker"].agg(set).to_dict()
    classes, basis = [], []
    in_lists = identity["sources"].fillna("").map(lambda s: bool(LISTS & set(s.split(",")))) if "sources" in identity else [False] * len(identity)
    issuers = identity["issuer_id"].astype(str) if "issuer_id" in identity else [""] * len(identity)
    for t, issuer, name, cik, listed, cls, group, live, a, b, n in zip(
            identity["ticker"], issuers, identity["issuer_name"].fillna(""), identity["cik"].fillna(""), in_lists, identity["security_class"],
            identity["exchange_group"], active, start, end, days):
        new, why = cls, "source"
        if cls in ("fund", "unit") and live and cik not in funds and (sic or {}).get(cik) in REAL_COMPANY_SIC and "." not in t and \
                directory.get(t, ("", ""))[0] == "common_stock":
            new, why = "common_stock", "directory"
        if cls in STOCK_CLASSES or cls == "unknown":
            named = "fund" if cik in funds else by_name(name, n)
            stated, seen = directory.get(t, ("", ""))
            if stated and not live and abs((b - pd.Timestamp(seen)).days) > SAME_HOLDER_DAYS:
                stated = ""
            if stated == "unit" and not t.endswith("U") and "." not in t:       # units of a partnership or a royalty trust are its shares
                stated = "common_stock"
            fifth = SUFFIX.get(t[4], "") if len(t) == 5 and t.isalpha() and t not in SHARE_CLASS_NOT_SUFFIX else ""
            keys = [cik] + ([_first_word(name)] if fifth in ("warrant", "unit", "right") and _first_word(name) else [])
            sibling = fifth and any(x <= b and y >= a for key in keys for x, y in roots.get((t[:4], key), []))
            if named and not (named == "debt" and (".PR" in t or re.search(r"\bPFD\b|\bPREF|\bCUM\b|\bPERP|\bPF\b", name, re.I))):
                new, why = named, "name"
            elif stated and (cls == "unknown" or stated not in STOCK_CLASSES):
                new, why = stated, "directory"
            elif sibling:
                new, why = fifth, "ticker"
            elif cls == "unknown" and (not live or group == "OTC") and (cik and group in ("NYSE", "NASDAQ") or listed and group in ("NYSE", "NASDAQ", "NYSE American", "OTC", "")) and _can_infer(t, name):
                new, why = "common_stock", "inferred"
            if new in STOCK_CLASSES and (".PR" in t or stated == "preferred"):
                new, why = "preferred", "ticker"
            if new in STOCK_CLASSES and group in ("NASDAQ", "OTC") and NASDAQ_PREFERRED.fullmatch(t) and not re.sub(r"[^A-Z]", "", name.upper()).startswith(t):
                new, why = "preferred", "ticker"
            if new in STOCK_CLASSES and group in ("NASDAQ", "OTC") and len(t) == 5 and t.isalpha() and t[4] in NASDAQ_FIFTH and \
                    not re.sub(r"[^A-Z]", "", name.upper()).startswith(t):
                new, why = NASDAQ_FIFTH[t[4]], "ticker"
            if cls == "unknown" and new == "unknown" and live and cik and group in ("NYSE", "NASDAQ") and not stated and _can_infer(t, name):
                new, why = "common_stock", "inferred"
            if new in ("common_stock", "unknown") and ".PR" not in t and ADR.search(name) and not NOT_INFERRED.search(REPRESENTS.sub("", name)):
                new, why = "adr", "name"
            if new in STOCK_CLASSES and (t.endswith(".U") or t.endswith(".WD")):
                new, why = "unit" if t.endswith(".U") else "when_issued", "ticker"
            if new in STOCK_CLASSES and n <= WHEN_ISSUED_DAYS and t.endswith("W") and t[:-1] in symbols.get(cik, ()):
                new, why = "when_issued", "ticker"
        if (t, issuer) in (by_hand or {}):
            new, why = by_hand[(t, issuer)], "checked_by_hand"
        classes.append(new)
        basis.append(why)
    return identity.assign(security_class=classes, class_basis=basis)
