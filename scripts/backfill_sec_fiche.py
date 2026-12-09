"""SEC filings on microfiche, 1974-1992 -> extracts that mention a trading symbol.

The Internet Archive holds scans of the Q-Data "SEC File" and Disclosure Inc. microfiche
(collection "securities-exchange-commission"): annual reports and 10-Ks filed before
EDGAR, one fiche per few companies, each with OCR text. The fiche's first frame (the
"Prologue") lists its documents: letter, company name, document code and period date.

This script keeps facts only, never the documents: for each fiche the prologue lines, the
first characters of each document (the cover page) and the sentences around the words
"symbol" or "ticker". One small JSON file per fiche in data/raw/sec_fiche/. The scans are
several GB; nothing but these extracts is written to disk.

    python scripts/backfill_sec_fiche.py                 # every fiche dated up to 1992
    python scripts/backfill_sec_fiche.py --limit 40      # a sample
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ticker_afterlife import config  # noqa: E402

COLLECTION = "securities-exchange-commission"
SCRAPE = "https://archive.org/services/search/v1/scrape"
META = "https://archive.org/metadata/{item}"
FILE = "https://archive.org/download/{item}/{name}"
FOLDER = config.RAW / "sec_fiche"
LAST_YEAR = 1992
COVER_CHARS = 1500
WINDOW = 350                    # characters kept on each side of a keyword
KEYWORD = re.compile(r"symbol|ticker", re.I)
PART_FILE = re.compile(r"^ (\d+)\.\s+(.+)_djvu\.txt$")      # " 04.  D_djvu.txt"; labels are hand-typed
WORKERS = 20
TRIES = 4
AGENT = {"User-Agent": "ticker-afterlife research script"}


def fetch(url: str) -> bytes:
    for attempt in range(TRIES):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=120) as reply:
                return reply.read()
        except Exception:                                    # noqa: BLE001 - retried, then raised
            if attempt == TRIES - 1:
                raise
            time.sleep(5 * (attempt + 1))
    raise RuntimeError("unreachable")


def full_year(year) -> int | None:
    """Archive year labels: 1974..1992, or two digits (78 -> 1978). Anything else is a misread."""
    try:
        year = int(year)
    except (TypeError, ValueError):
        return None
    if 70 <= year <= 99:
        year += 1900
    return year if 1960 <= year <= 2000 else None


def list_items() -> list[dict]:
    """Every fiche of the collection with its year label (None when the archive gives none)."""
    items, cursor = [], None
    while True:
        query = {"q": f"collection:{COLLECTION}", "fields": "identifier,year", "count": 10000}
        if cursor:
            query["cursor"] = cursor
        page = json.loads(fetch(SCRAPE + "?" + urllib.parse.urlencode(query)))
        items += [{"item": d["identifier"], "year": full_year(d.get("year"))} for d in page["items"]]
        cursor = page.get("cursor")
        if not cursor:
            return items


def extracts(text: str) -> list[str]:
    """Text windows around each keyword; overlapping windows are merged."""
    spans: list[list[int]] = []
    for found in KEYWORD.finditer(text):
        lo, hi = max(0, found.start() - WINDOW), min(len(text), found.end() + WINDOW)
        if spans and lo <= spans[-1][1]:
            spans[-1][1] = hi
        else:
            spans.append([lo, hi])
    return [" ".join(text[lo:hi].split()) for lo, hi in spans]


def part_slices(files: list[dict], item: str) -> list[tuple[str, int]] | None:
    """(letter, size in bytes) of the fiche's documents, in the order of the whole-fiche text.

    The whole text is the per-document texts glued together ("0. Prologue", "1. A", ...),
    so their sizes cut it without downloading each one. None when the fiche has no parts."""
    parts = []
    for entry in files:
        found = PART_FILE.match(entry["name"][len(item):])
        if found and entry.get("size"):
            parts.append((int(found.group(1)), found.group(2), int(entry["size"])))
    return [(letter, size) for _, letter, size in sorted(parts)] or None


def cut(raw: bytes, slices: list[tuple[str, int]] | None) -> list[tuple[str, str]]:
    """(letter, text) per document; one unnamed document when the sizes do not add up."""
    if not slices or sum(size for _, size in slices) != len(raw):
        return [("", raw.decode("utf-8", "replace"))]
    out, at = [], 0
    for letter, size in slices:
        out.append((letter, raw[at:at + size].decode("utf-8", "replace")))
        at += size
    return out


def collect(item: str, year: int | None) -> dict:
    meta = json.loads(fetch(META.format(item=item)))
    files = meta.get("files", [])
    record = {"item": item, "year": year, "date": meta.get("metadata", {}).get("date", ""),
              "catalog": meta.get("metadata", {}).get("catalog_number", ""), "prologue": "", "parts": []}
    whole = f"{item}_djvu.txt"
    if whole not in {f["name"] for f in files}:
        return record                                        # scanned, text not made yet
    for letter, text in cut(fetch(FILE.format(item=item, name=whole)), part_slices(files, item)):
        if letter.strip().lower() == "prologue":
            record["prologue"] = text
        else:
            record["parts"].append({"letter": letter, "chars": len(text), "cover": text[:COVER_CHARS],
                                    "mentions": extracts(text)})
    return record


def save(item: str, year: int | None) -> str:
    path = FOLDER / f"{item}.json"
    if path.exists():
        return "kept"
    try:
        record = collect(item, year)
    except Exception as error:                               # noqa: BLE001 - one fiche must not stop the run
        return f"FAILED {item}: {error}"
    partial = path.with_suffix(".part")                      # never leave a half-written JSON behind
    partial.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    partial.replace(path)
    return "new"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--last-year", type=int, default=LAST_YEAR)
    args = parser.parse_args()
    FOLDER.mkdir(parents=True, exist_ok=True)
    listing = FOLDER / "_items.json"
    if not listing.exists():
        listing.write_text(json.dumps(list_items()), encoding="utf-8")
    items = [i for i in json.loads(listing.read_text(encoding="utf-8")) if i["year"] and i["year"] <= args.last_year]
    if args.limit:
        items = items[:: max(1, len(items) // args.limit)][: args.limit]
    print(f"{len(items)} fiche dated up to {args.last_year}", flush=True)
    counts: dict[str, int] = {}
    with ThreadPoolExecutor(WORKERS) as pool:
        for done, status in enumerate(pool.map(lambda i: save(i["item"], i["year"]), items), 1):
            key = status.split(" ")[0]
            counts[key] = counts.get(key, 0) + 1
            if key == "FAILED":
                print(status, flush=True)
            if done % 200 == 0:
                print(done, counts, flush=True)
    print("done", counts, flush=True)


if __name__ == "__main__":
    main()
