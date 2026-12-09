"""NASDAQ Fact Book & Company Directory, editions 1982-1993 -> dated (symbol, name) sightings.

The National Association of Securities Dealers printed, every year, a list of NASDAQ
securities with their symbol. The Internet Archive holds microfiche scans with OCR text
(collection "statistical-reference-index"). The archive labels the 1982-1984 scans by
the year they describe and the later ones by publication year (checked against IPO
dates: no company listed in a book went public after the year-end assigned here), so a
sighting is dated 31 December of the label for 1982-1984 and of the label minus one after.

The OCR is rough and the books also print market-maker identifiers that look like
symbols, so these rows are evidence only: the build uses a row only when its name
matches a company already known under the same ticker (see build.start_from_directory).
The 1985 edition is not in the archive; the 1986 and 1989 OCR is mostly unreadable.

    python scripts/backfill_nasdaq_factbook.py            # download missing texts, then parse
    python scripts/backfill_nasdaq_factbook.py --offline  # parse only
"""
from __future__ import annotations

import argparse
import re
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife import config  # noqa: E402

EDITIONS = {
    1982: "micro_IA40706911_0059", 1983: "micro_IA40706914_0408", 1984: "micro_IA40706917_0426",
    1986: "micro_IA40706920_0415", 1987: "micro_IA40706924_0026", 1988: "micro_IA40706927_0155",
    1989: "micro_IA4070630_0329", 1990: "micro_IA40706934_0051", 1991: "micro_IA40706937_0202",
    1992: "micro_IA40706940_0387", 1993: "micro_IA40706944_0143",
    1994: "micro_IA40706947_0223", 1995: "micro_IA40706950_0476",   # year-ends 1993 and 1994
}
URL = "https://archive.org/download/{item}/{item}_djvu.txt"
FOLDER = config.RAW / "nasdaq_factbook"
OUT = config.OUT / "nasdaq_factbook_listings.parquet"
PAUSE = 3.0
LINE = re.compile(r"^([A-Z]{4,5})[ _\u2014:\-]+([A-Z].+)$")
NAME_END = re.compile(r",|\s\(|\s{2,}|\s[\d$+]|\s[A-Z][a-z]+ [A-Z]\. ")   # contact, tier mark, figures
MIN_NAME_LETTERS = 4
LAST_LABEL_BY_DATA_YEAR = 1984      # later scans are labelled by publication year


def data_year(label: int) -> int:
    return label if label <= LAST_LABEL_BY_DATA_YEAR else label - 1


def download() -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    for edition, item in EDITIONS.items():
        path = FOLDER / f"{edition}.txt"
        if path.exists() and path.stat().st_size > 0:
            continue
        req = urllib.request.Request(URL.format(item=item), headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            path.write_bytes(resp.read())
        time.sleep(PAUSE)


def parse(text: str, edition: int) -> pd.DataFrame:
    """Lines that start with a 4-5 letter symbol followed by a capitalised name."""
    rows = []
    for line in text.splitlines():
        found = LINE.match(line.strip())
        if not found:
            continue
        name = NAME_END.split(found.group(2), maxsplit=1)[0].strip(" .*_")
        if sum(ch.isalpha() for ch in name) >= MIN_NAME_LETTERS and any(ch.islower() for ch in name):
            rows.append((edition, f"{data_year(edition)}-12-31", found.group(1), name))
    out = pd.DataFrame(rows, columns=["edition", "date", "ticker", "printed_name"])
    return out.drop_duplicates(["edition", "ticker", "printed_name"])


REOCR = FOLDER / "reocr_rows.csv"   # page images re-read with a better OCR on 2026-11-15/16


def reocr_rows(path: Path = REOCR) -> pd.DataFrame:
    """Rows of the 13 editions re-read from the page images (item, date, ticker, company)."""
    cols = ["edition", "date", "ticker", "printed_name"]
    if not path.exists():
        return pd.DataFrame(columns=cols)
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    edition = {item: label for label, item in EDITIONS.items()}
    frame = frame[frame["item"].isin(edition) & frame["ticker"].str.match(r"^[A-Z]{4,5}$")]
    frame = frame[frame["company"].map(lambda n: sum(c.isalpha() for c in n) >= MIN_NAME_LETTERS)]
    frame = frame.assign(edition=frame["item"].map(edition), printed_name=frame["company"].str.strip())
    bad = frame["date"] != frame["edition"].map(lambda e: f"{data_year(e)}-12-31")
    if bad.any():
        raise ValueError(f"re-OCR rows with a date that does not match their edition: {int(bad.sum())}")
    return frame[cols]


def main(offline: bool = False) -> None:
    if not offline:
        download()
    parts = [parse(path.read_text(encoding="utf-8", errors="replace"), int(path.stem))
             for path in sorted(FOLDER.glob("*.txt"))]
    out = pd.concat(parts + [reocr_rows()], ignore_index=True)
    out = out.drop_duplicates(["edition", "ticker", "printed_name"]).reset_index(drop=True)
    config.write_parquet_atomic(out, OUT)
    print(f"nasdaq_factbook: {len(out)} rows, {out['ticker'].nunique()} symbols, "
          f"editions {out['edition'].min()}-{out['edition'].max()}", flush=True)
    print(out.groupby("edition").size().to_string(), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    main(parser.parse_args().offline)
