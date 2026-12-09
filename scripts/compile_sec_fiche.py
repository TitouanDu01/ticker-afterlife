"""Microfiche extracts (scripts/backfill_sec_fiche.py) -> dated (ticker, company) sightings.

Three fiche layouts are read:

- Disclosure Inc. (1973-1980): one company per fiche, with a typed header
  "Exch: NYSE/DBD" (exchange / ticker) next to the company name.
- SEC's own film (1979-1980): header "NAME: ... FORM: 10-K PER. OF RPT.: 06/30/79".
- Q-Data "SEC File" (1982-1992): several documents per fiche; the first frame lists
  them (letter, company, form, period). The ticker comes from the document's own words
  ("... listed on the New York Stock Exchange under the symbol XYZ"). When the list and
  the scanned documents do not line up one to one (an extra brief, a fiche scanned as one
  piece), a symbol is given to a listed company only if exactly one nearby company has a
  name the symbol fits (layout "qdata_by_name").

A row says: on `date`, this company's filing gave this symbol. `date_basis` tells how the
date is known: "period" (the report period was read), "fiche_day" (the archive gives the
fiche's day) or "fiche_year" (only the fiche's year is known; the date is its 31 December). The company is linked to an SEC CIK
only when its normalized name equals an SEC name held by exactly one CIK that already
filed when EDGAR started; otherwise the row keeps the printed name only.

    python scripts/compile_sec_fiche.py
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd  # noqa: E402

from backfill_tenk_symbols import NOT_TICKERS, REACH, TOKEN  # noqa: E402
from compile_openfigi_last import name_windows  # noqa: E402
from ticker_afterlife import build, config, matching, scope  # noqa: E402

FOLDER = config.RAW / "sec_fiche"
OUT = config.OUT / "sec_fiche_symbols.parquet"
COLS = ["item", "layout", "company", "form", "date", "date_basis", "ticker", "exchange", "cik", "sentence"]
LAST_DAY = "1992-12-31"         # EDGAR takes over in 1993; a later date on these fiche is a misread
HEADER_EXCH = re.compile(r"E[xX][cC][hH]\s*[:;]\s*([A-Za-z\W]{2,8}?)\s*/\s*([A-Z]{1,5})(?![A-Za-z])")
HEADER_NAME = re.compile(r"^(.{3,60}?)\s*[\[{(].{0,14}?C[oOC0]\s*[:;]", re.M)
HEADER_NYSE = re.compile(r"^[NWH]?[NWH][YE]S[EF]$")          # NYSE, WYSE, NYSF, NWYSE: OCR spellings
HEADER_AMEX = re.compile(r"^A[MB]N?[EF]X$")                  # AMEX, ABEX, AMNEX, AMFX
SEC_NAME = re.compile(r"NAME\s*:\s*(.+?)\s+PUBLIC\b")
SEC_PERIOD = re.compile(r"PER\. OF RPT\.\s*:\s*(\d\d)/(\d\d)/(\d\d)")


def header_exchange(code: str) -> str:
    """Exchange of a Disclosure header code; '' for "OTHER" and unreadable codes."""
    letters = re.sub(r"[^A-Z]", "", code.upper())
    if HEADER_NYSE.match(letters):
        return "NYSE"
    return "NYSE American" if HEADER_AMEX.match(letters) else ""


SLASH_DATE = re.compile(r"(\d\d)\s*/\s*(\d\d)\s*/\s*(\d\d)(?!\d)")
ENTRY_DATE = re.compile(r"\s[^\w\s]?(\d\d)\s*-\s*(\d\d)\s*-\s*(\d\d)\s*$")   # a stray OCR mark may precede it
ENTRY_PARTIAL_DATE = re.compile(r"\s\d\d\s*-\s*\d\d\s*-\s*$")
ENTRY_FORM = re.compile(r"\s(\*?(?:ARK|AR|10K|KA|10Q|QA|PX|8K|[1il][0Oo]Q|[1il][0Oo]K|LOK|100)\.?)$")
ENTRY_TAIL = re.compile(r"\s[.,]?\s?\*?(?:ARK|AR|10K|KA|10Q|QA|PX|8K)\s[^A-Za-z]*(?:[A-Za-z]{1,2}[^A-Za-z]+){0,2}$")
ENTRY_STRAY = re.compile(r"\s(?:AM|MS|ii|Ii)$")      # one stray mark left after the company name
CATALOG_LINE = re.compile(r"^\d{2}\s*-\s*\d+$")
NOTICE = re.compile(r"is published by|Q-Data Corporation|All rights reserved", re.I)
LETTER = re.compile(r"^\S{1,3}\s+(?=\S)")
SYMBOL_WORD = re.compile(r"\b(symbols?)\b", re.I)
FORMER = re.compile(r"\b(?:prior to|formerly|previously|former|changed|until|will trade|will be)\b", re.I)
MARKET_WORDS = re.compile(r"traded|listed|quoted|trading|trades", re.I)
MORE_NOT_TICKERS = frozenset("TOTAL FUND STOCK DATA INFORMATION PRICE HIGH LOW MARKET THAT WITH FROM WHICH".split())
TICKER = re.compile(r"^[A-Z]{1,5}$")
MAX_TICKERS_PER_DOCUMENT = 4
MIN_LISTED_DOCUMENTS = 3        # fewer lines than this is not a document list
DRIFT = 3                       # how far a document may sit from its line in the list
MIN_BY_NAME_LETTERS = 3
SENTENCE_CHARS = 230
EDGAR_START = "1993-01-01"
SHORT_SYMBOL_EXCHANGES = {"NYSE", "NYSE American"}     # one to three letters before 1993
LONG_SYMBOL_EXCHANGES = {"NASDAQ"}                     # four or five letters


def symbol_fits_exchange(ticker: str, exchange: str) -> bool:
    """Before 1993 exchange symbols had at most three letters and NASDAQ symbols four or
    five. A symbol of the wrong length for its exchange is a misread."""
    if exchange in SHORT_SYMBOL_EXCHANGES:
        return len(ticker) <= 3
    if exchange in LONG_SYMBOL_EXCHANGES:
        return len(ticker) >= 4
    return True


def iso(month: str, day: str, year: str) -> str:
    """'12', '31', '90' -> '1990-12-31'; '' when the digits are not a date (OCR)."""
    try:
        return pd.Timestamp(year=1900 + int(year), month=int(month), day=int(day)).date().isoformat()
    except ValueError:
        return ""


def fiche_date(record: dict) -> tuple[str, str]:
    """(day, basis): the day the archive gives for the fiche, else 31 December of its year."""
    found = SLASH_DATE.search(str(record.get("date") or ""))
    day = iso(*found.groups()) if found else ""
    year = record.get("year")
    if day and year and day[:4] == str(year):
        return day, "fiche_day"
    return (f"{year}-12-31", "fiche_year") if year else ("", "")


def header_sighting(cover: str) -> tuple[str, str, str] | None:
    """(company, ticker, exchange) from a Disclosure Inc. header, else None."""
    head = cover[:700]
    exch = HEADER_EXCH.search(head)
    name = HEADER_NAME.search(head)
    exchange = header_exchange(exch.group(1)) if exch else ""
    if not exchange or not name:
        return None
    return name.group(1).strip(" .,|"), exch.group(2), exchange


def sec_film_header(cover: str) -> tuple[str, str] | None:
    """(company, period day) from the SEC's own film header, else None."""
    name = SEC_NAME.search(cover[:700])
    if not name:
        return None
    period = SEC_PERIOD.search(cover[:700])
    return name.group(1).strip(), iso(*period.groups()) if period else ""


def prologue_entries(prologue: str) -> list[dict]:
    """Documents listed on the first frame, in order: company, form, period day ('' if unread)."""
    lines = []
    for raw in prologue.split("\n"):
        line = raw.strip()
        if NOTICE.search(line):
            break
        if line and not CATALOG_LINE.match(line):
            lines.append(line)
    lettered = sum(bool(re.match(r"^\S\s", line)) for line in lines) * 2 >= len(lines) > 0
    entries = []
    for line in lines:
        period = ""
        date = ENTRY_DATE.search(line)
        if date:
            period, line = iso(*date.groups()), line[:date.start()]
        else:
            line = ENTRY_PARTIAL_DATE.sub("", line)
        form = ENTRY_FORM.search(line)
        if form:
            line = line[:form.start()]
        else:                                      # form and date both misread: "... INC AR 06 3 3 me 88"
            line = ENTRY_STRAY.sub("", ENTRY_TAIL.sub("", line + " ").rstrip())
        if lettered:
            line = LETTER.sub("", line, count=1)
        entries.append({"company": line.strip(" .,|"), "form": form.group(1) if form else "", "period": period})
    return entries


def stated_symbols(text: str) -> list[tuple[str, str]]:
    """(ticker, sentence) for symbols a filing gives for its own traded stock.

    After "symbol" only the first candidate counts (the words that follow are often
    upper-case headings); after "symbols" every candidate counts."""
    found: dict[str, str] = {}
    for hit in SYMBOL_WORD.finditer(text):
        after = text[hit.end():hit.end() + REACH]
        stop = re.search(r"\.\s+[A-Z][a-z]", after)
        after = after[:stop.start() + 1] if stop else after
        sentence = " ".join(text[max(0, hit.start() - 110):hit.end() + REACH].split())[:SENTENCE_CHARS]
        if FORMER.search(sentence) or not (MARKET_WORDS.search(sentence) or scope.exchange_from_text(sentence)):
            continue
        tokens = [a or b for a, b in TOKEN.findall(after)]
        tokens = [t for t in tokens if t not in NOT_TICKERS and t not in MORE_NOT_TICKERS and TICKER.match(t)]
        for token in tokens if hit.group(1).lower().endswith("s") else tokens[:1]:
            found.setdefault(token, sentence)
    return list(found.items())


def _symbols_of(part: dict) -> dict[str, str]:
    found: dict[str, str] = {}
    for mention in part["mentions"]:
        for ticker, sentence in stated_symbols(mention):
            found.setdefault(ticker, sentence)
    return found


def _by_name_rows(base: dict, entries: list[dict], parts: list[dict], when: str) -> list[dict]:
    """Documents that cannot be paired with the list by position: a symbol goes to the one
    nearby listed company whose name it fits; none or several such companies -> no row."""
    rows = []
    for index, part in enumerate(parts):
        near = entries if len(parts) == 1 else entries[max(0, index - DRIFT):index + DRIFT + 1]
        for ticker, sentence in _symbols_of(part).items():
            if len(ticker) < MIN_BY_NAME_LETTERS:
                continue                           # one or two letters fit almost any name
            fits = {e["company"]: e for e in near if e["company"] and build.ticker_fits_name(ticker, e["company"])}
            if len(fits) != 1:
                continue
            entry = next(iter(fits.values()))
            rows.append({**base, "layout": "qdata_by_name", "company": entry["company"], "form": entry["form"],
                             "date": entry["period"] or when, "ticker": ticker,
                             "exchange": scope.exchange_from_text(sentence, ticker), "sentence": sentence})
    return rows


def _text_rows(base: dict, layout: str, company: str, form: str, when: str, part: dict) -> list[dict]:
    found = _symbols_of(part)
    if not company or not found or len(found) > MAX_TICKERS_PER_DOCUMENT:
        return []
    return [{**base, "layout": layout, "company": company, "form": form, "date": when, "ticker": ticker,
             "exchange": scope.exchange_from_text(sentence, ticker), "sentence": sentence}
            for ticker, sentence in found.items()]


MAX_YEARS_FROM_LABEL = 2        # a period further than this from the fiche year is a misread date


def rows_of(record: dict) -> list[dict]:
    """Sightings of one fiche; a date far from the fiche's year is replaced by the fiche date."""
    (when, basis), year = fiche_date(record), record.get("year")
    rows = []
    for row in _rows_of(record, ""):               # "" = no period read on the document
        row = {"date_basis": "period", **row}
        far = row["date"] and year and abs(int(row["date"][:4]) - int(year)) > MAX_YEARS_FROM_LABEL
        if not row["date"] or far or row["date"] > LAST_DAY:
            row = {**row, "date": when, "date_basis": basis}
        if row["date"] and row["date"] <= LAST_DAY:
            rows.append(row)
    return rows


def _rows_of(record: dict, when: str) -> list[dict]:
    """Sightings of one fiche (company, date, ticker, exchange), before any CIK link."""
    parts = record.get("parts") or []
    if not parts:
        return []
    base = {"item": record["item"], "cik": ""}
    if not record.get("prologue") and len(parts) == 1:
        cover = parts[0]["cover"]
        header = header_sighting(cover)
        if header:
            company, ticker, exchange = header
            return [{**base, "layout": "disclosure_header", "company": company, "form": "", "date": when,
                     "ticker": ticker, "exchange": exchange, "sentence": ""}]
        film = sec_film_header(cover)
        if film:
            return _text_rows(base, "sec_film", film[0], "10-K", film[1] or when, parts[0])
        entries = prologue_entries(cover)          # a Q-Data fiche scanned as one piece
        return _by_name_rows(base, entries, parts, when) if len(entries) >= MIN_LISTED_DOCUMENTS else []
    entries = prologue_entries(record.get("prologue") or "")
    if len(entries) != len(parts):
        return _by_name_rows(base, entries, parts, when)
    rows = []
    for entry, part in zip(entries, parts):
        rows += _text_rows(base, "qdata", entry["company"], entry["form"], entry["period"] or when, part)
    return rows


def link_cik(company: str, windows: dict, lifetimes: dict) -> str:
    """CIK whose SEC name equals the printed name, if exactly one such CIK was already
    filing when EDGAR opened (a later registrant with the same name is another company)."""
    hits = set()
    for cik, _, _ in windows.get(matching.normalize_name(company), []):
        window = build._lifetime_window(cik, lifetimes)
        if window and window[0] <= EDGAR_START:
            hits.add(cik)
    return next(iter(hits)) if len(hits) == 1 else ""


def main() -> None:
    rows, layouts = [], Counter()
    files = sorted(FOLDER.glob("micro_*.json"))
    for path in files:
        record = json.loads(path.read_text(encoding="utf-8"))
        found = rows_of(record)
        layouts["with_symbol" if found else "no_text" if not record.get("parts") else "nothing_read"] += 1
        rows += found
    frame = pd.DataFrame(rows, columns=COLS).drop_duplicates(["company", "date", "ticker"])
    frame = frame[[symbol_fits_exchange(t, x) for t, x in zip(frame["ticker"], frame["exchange"])]].copy()
    lifetimes = build.sec_lifetimes()
    windows = name_windows(lifetimes)
    frame["cik"] = [link_cik(c, windows, lifetimes) for c in frame["company"]]
    config.write_parquet_atomic(frame.sort_values(["ticker", "date"]).reset_index(drop=True), OUT)
    print(f"sec_fiche: {len(files)} fiche {dict(layouts)} -> {len(frame)} sightings, "
          f"{frame['ticker'].nunique()} tickers, {frame['company'].nunique()} companies, "
          f"{frame['cik'].ne('').sum()} linked to a CIK", flush=True)
    if len(frame):
        print(frame.groupby(["layout", "exchange"]).size().to_string(), flush=True)


if __name__ == "__main__":
    main()
