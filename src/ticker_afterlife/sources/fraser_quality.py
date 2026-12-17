"""Conservative FRASER OCR quality filters; accepted names remain unverified."""
from __future__ import annotations

import re


def full_name_key(raw: str) -> str:
    """Normalize punctuation/case only, preserving all identity and legal words."""
    text = str(raw or "").upper().replace("&", " AND ")
    return re.sub(r"\s+", " ", re.sub(r"[^A-Z0-9 ]", " ", text)).strip()


_BOILERPLATE = re.compile(
    r"\b(?:FRASER|STLOUISFED|DIGITIZED FOR|DIGITI[ZS]ED BY|ALL RIGHTS RESERVED|COPYRIGHT|"
    r"BANK (?:AND |SC |QND |ND )?QUOTATION (?:RECORD|SECTION)|BANK QUOTATION|"
    r"COMMERCIAL AND FINANCIAL CHRONICLE|FEDERAL RESERVE BANK OF ST LOUIS)\b")
_PROSE_HEAD = re.compile(
    r"^(?:FOR FOOTNOTES|SEE (?:FOOTNOTE|PAGE|NOTES)|PRICES? (?:ARE|AS)|THE FOLLOWING|"
    r"THIS TABLE|IN THE TABLE|THE ABOVE|IT WILL BE|SUBSCRIPTIONS? (?:TO|FOR)|"
    r"PUBLISHED (?:BY|MONTHLY)|RANGE (?:OF|SINCE|FOR)|IN SINCE(?: |$)|OPENING OR|CLOSING OR)\b")
_MONTH_WORDS = set(("JAN JANUARY FEB FEBRUARY MAR MARCH APR APRIL MAY JUN JUNE JUL JULY AUG AUGUST "
                    "SEP SEPT SEPTEMBER OCT OCTOBER NOV NOVEMBER DEC DECEMBER MON MONDAY TUE TUESDAY "
                    "WED WEDNESDAY THU THURSDAY FRI FRIDAY SAT SATURDAY SUN SUNDAY K J SINCE IN TO AND").split())
_COLUMN_WORDS = set(("BID ASK ASKED HIGH LOW HIGHEST LOWEST OPEN OPENING CLOSE CLOSING SALE SALES PRICE PRICES "
                     "PAR VALUE VALUES SHARE SHARES VOLUME AGGREGATE TOTAL AMOUNT OUTSTANDING RANGE LAST "
                     "PREVIOUS WEEK WEEKS MONTH MONTHS YEAR YEARS INTEREST PAYABLE DATED MATURITY RATE OF "
                     "OR AND THE IN SINCE STOCK STOCKS BONDS SECURITIES QUOTATIONS").split())
_SECURITY_WORDS = set(("COMMON COM PREFERRED PREF PFD PRIOR FIRST SECOND REGISTERED CLASS CL SERIES SER CONV "
                       "CONVERTIBLE CUM CUMULATIVE NON STOCK STOCKS SHARES RIGHTS WARRANTS WITHOUT WITH "
                       "CERTIFICATES CERTIFICATE OF DEPOSIT DEPOSITS ISSUED NEW OLD NOTES BONDS BOND "
                       "DEBENTURES DEBENTURE DEB DEBS MTGE MORTGAGE REF REFUNDING CAPITAL CO COMPANY CORP "
                       "CORPORATION INC INCORPORATED LTD LIMITED THE AND IN S M 1ST 2ND 2D 3RD 3D 4TH "
                       "A B C D E F G H I J K").split())
_HEADINGS = {
    "RECORD", "QUOTATION RECORD", "AND QUOTATION RECORD", "STOCK EXCHANGE", "STOCK EXCHANGE STOCKS",
    "STOCK EXCHANGE BONDS", "NEW YORK STOCK EXCHANGE", "NEW YORK CURB MARKET", "NEW YORK CURB EXCHANGE",
    "AMERICAN STOCK EXCHANGE", "CHICAGO STOCK EXCHANGE", "BOSTON STOCK EXCHANGE", "PACIFIC STOCK EXCHANGE",
    "PHILADELPHIA STOCK EXCHANGE", "PITTSBURGH STOCK EXCHANGE", "BALTIMORE STOCK EXCHANGE",
    "N Y STOCK EXCHANGE STOCKS", "N Y STOCK EXCHANGE BONDS", "BANKS AND TRUST COMPANIES", "BANK STOCKS",
    "INSURANCE STOCKS", "INDUSTRIAL STOCKS", "INDUSTRIAL AND MISCELLANEOUS", "PUBLIC UTILITY STOCKS",
    "RAILROAD STOCKS", "OVER THE COUNTER", "OVER THE COUNTER STOCKS", "GENERAL QUOTATIONS",
}
_MERGED_COMPANIES = re.compile(
    r"\b(?:CORP|CORPORATION|INC|INCORPORATED|LTD|LIMITED|CO|COMPANY)\b"
    r"(?:\s+[A-Z0-9]+){2,}\s+(?:CORP|CORPORATION|INC|INCORPORATED|LTD|LIMITED|CO|COMPANY)\b")


def noise_reason(raw: str, section: str = "") -> str:
    """Return a rejection reason or '' for plausible, unverified name text."""
    if section == "NYSE_BONDS":
        return "bond_section"
    key = full_name_key(raw)
    if len(re.sub(r"[^A-Z]", "", key)) < 5:
        return "too_few_letters"
    if _BOILERPLATE.search(key) or re.search(r"\bHTTPS?\b", key):
        return "publication_footer"
    if key in _HEADINGS or key.startswith("INDEX TO "):
        return "section_heading"
    if _PROSE_HEAD.search(key):
        return "table_instruction"
    tokens = key.split()
    words = [t for t in tokens if not t.isdigit()]
    if words and all(t in _MONTH_WORDS for t in words):
        return "date_heading"
    if words and all(t in _COLUMN_WORDS for t in words):
        return "column_heading"
    if words and all(t in _SECURITY_WORDS or re.fullmatch(r"\d+(?:ST|ND|RD|TH|D|S)?", t) for t in words):
        return "security_fragment"
    if len(tokens) > 24:
        return "long_prose_or_merged_columns"
    if _MERGED_COMPANIES.search(key):
        return "merged_companies_or_annotation"
    return ""
