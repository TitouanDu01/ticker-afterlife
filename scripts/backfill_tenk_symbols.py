"""Ticker symbols stated in 10-K annual reports, 1993-2003 (EDGAR-CORPUS, CC BY 4.0).

EDGAR-CORPUS (Loukas et al. 2021, Zenodo record 5528490) holds every 10-K split by item,
one zip per year. Item 5 ("Market for the registrant's common equity") usually says
under which symbol the stock trades. Each yearly zip is downloaded, read and deleted, so
no more than about 0.5 GB sits on disk. Output: one row per (cik, year, ticker) with the
sentence that gave it, in data/release/tenk_symbol_mentions.parquet.

The corpus year is the report year of the file name; it carries no filing date.

    python scripts/backfill_tenk_symbols.py [first_year last_year]
"""
from __future__ import annotations

import json
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife import config  # noqa: E402

URL = "https://zenodo.org/api/records/5528490/files/{year}.zip/content"
FOLDER = config.RAW / "edgar_corpus"
OUT = config.OUT / "tenk_symbol_mentions.parquet"
FIRST_YEAR, LAST_YEAR = 1993, 2003
REACH = 90                      # characters read after the word "symbol"
SYMBOL_WORD = re.compile(r"\b[Ss]ymbols?\b")
TOKEN = re.compile(r"""(?<![A-Za-z0-9&])(?:["'`\u201c(]\s?([A-Z]{1,5}(?:[./][A-Z])?)\s?["'\u201d)]|([A-Z]{2,5}(?:[./][A-Z])?))(?![A-Za-z0-9&])""")
BEFORE = re.compile(r"""(?<![A-Za-z0-9&])["'\u201c]?([A-Z]{2,5})["'\u201d]?\s+is\s+the\s+(?:trading|ticker|stock)\s+$""")
NOT_TICKERS = frozenset("""THE AND FOR OF IN ON NYSE AMEX NASD NASDAQ INC IS TO NEW NONE OTC NMS COMMON STOCK CLASS
    UNDER SYMBOL SYMBOLS ASE PSE CSE BSE NNM NM SEC US USA NA ITEM PART II III IV CO CORP LTD LP NO YORK AS BY
    OR AT IT ITS THIS ALL ARE WAS NOT ADR ADS BB EX SCM NMM NAS NASDQ TSE LSE PHLX CBOE AMERICAN NATIONAL MARKET
    SERIES UNITS UNIT TRUST SHARES ISE CUSIP OTCBB NQB""".split())


def symbols_in(text: str) -> list[tuple[str, str]]:
    """(ticker, sentence) pairs stated next to the word "symbol" in Item 5 text."""
    found: dict[str, str] = {}
    for hit in SYMBOL_WORD.finditer(text):
        after = text[hit.end():hit.end() + REACH]
        stop = re.search(r"\.\s+[A-Z][a-z]|\n\n", after)
        after = after[:stop.start() + 1] if stop else after
        tokens = [a or b for a, b in TOKEN.findall(after)]
        before = BEFORE.search(text[max(0, hit.start() - 40):hit.start()])
        if before:
            tokens.append(before.group(1))
        sentence = " ".join(text[max(0, hit.start() - 100):hit.end() + REACH].split())
        for token in tokens:
            if token not in NOT_TICKERS:
                found.setdefault(token.replace("/", "."), sentence)
    return list(found.items())


def read_year(path: Path) -> list[dict]:
    rows = []
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            if not name.endswith(".json"):
                continue
            try:
                doc = json.loads(archive.read(name))
            except (json.JSONDecodeError, zipfile.BadZipFile) as exc:
                print(f"  tenk: unreadable {name}: {exc}", flush=True)
                continue
            for ticker, sentence in symbols_in(doc.get("section_5", "")):
                rows.append({"cik": str(doc.get("cik", "")).lstrip("0"), "year": int(doc["year"]),
                             "file": doc.get("filename", ""), "ticker": ticker, "sentence": sentence})
    return rows


def main() -> None:
    first, last = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) == 3 else (FIRST_YEAR, LAST_YEAR)
    FOLDER.mkdir(parents=True, exist_ok=True)
    done = pd.read_parquet(OUT) if OUT.exists() else pd.DataFrame(columns=["cik", "year", "file", "ticker", "sentence"])
    for year in range(first, last + 1):
        if (done["year"] == year).any():
            continue
        path = FOLDER / f"{year}.zip"
        urllib.request.urlretrieve(URL.format(year=year), path)
        rows = read_year(path)
        path.unlink()
        done = pd.concat([done, pd.DataFrame(rows)], ignore_index=True)
        config.write_parquet_atomic(done, OUT)
        print(f"  tenk {year}: {len(rows)} mentions, {len({r['cik'] for r in rows})} companies", flush=True)
    print(f"tenk: {len(done)} mentions, {done['cik'].nunique()} CIKs, {done['ticker'].nunique()} tickers", flush=True)


if __name__ == "__main__":
    main()
