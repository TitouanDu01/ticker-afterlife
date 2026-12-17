"""Big private companies over time: the Wikipedia "List of unicorn startup companies", read as it was.

Wikipedia keeps every version of a page. Taking the version in force at the end of each
quarter gives a dated list of private companies valued at USD 1 billion or more, from the end
of 2016 (the page's first real table) to today. A company that lists moves to the "Former
unicorns" section, so the main table is the list of big companies NOT yet listed on that day.

The last snapshot is today's page, used only by the daily ranking (the model rows all end
before it). Output: research/ticker_reuse/unicorns.parquet, one row per (snapshot, company):
snapshot (quarter end), rev_time, name, valuation_bn (when readable), country.

    python research/ticker_reuse/collect_unicorns.py
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
RAW = HERE.parents[1] / "data" / "raw" / "unicorns"
OUT = HERE / "unicorns.parquet"
API = "https://en.wikipedia.org/w/api.php"
PAGE = "List of unicorn startup companies"
HEADERS = {"User-Agent": "ticker-research-script/1.0 (university course project)"}
FIRST = "2016-12-31"


def revision_at(day: str) -> tuple[str, str]:
    """Wikitext of the page as it was at the end of `day` (latest revision on or before it)."""
    cache = RAW / f"{day}.wiki"
    meta = RAW / f"{day}.json"
    if cache.exists() and meta.exists():
        return json.loads(meta.read_text())["timestamp"], cache.read_text(encoding="utf-8")
    p = {"action": "query", "prop": "revisions", "titles": PAGE, "rvlimit": 1, "rvdir": "older",
         "rvstart": f"{day}T23:59:59Z", "rvprop": "timestamp|ids|content", "rvslots": "main",
         "format": "json", "formatversion": 2}
    req = urllib.request.Request(API + "?" + urllib.parse.urlencode(p), headers=HEADERS)
    for wait in (0, 20, 60, 180, 400):
        time.sleep(wait)
        try:
            r = json.load(urllib.request.urlopen(req, timeout=60))
            break
        except urllib.error.HTTPError as e:      # 429: Wikipedia asks to slow down
            if e.code != 429:
                raise
            print(f"  rate limited, waiting {wait or 20}s more", flush=True)
    else:
        raise RuntimeError(f"Wikipedia kept refusing the revision for {day}")
    v = r["query"]["pages"][0]["revisions"][0]
    text = v["slots"]["main"]["content"]
    cache.write_text(text, encoding="utf-8")
    meta.write_text(json.dumps({"timestamp": v["timestamp"], "revid": v["revid"]}))
    time.sleep(4.0)
    return v["timestamp"], text


def clean(cell: str) -> str:
    cell = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", cell, flags=re.S)
    cell = re.sub(r"\{\{\s*(?:ndash|snd|mdash)\s*\}\}|&ndash;|–", "-", cell)     # ranges: 80{{ndash}}90
    cell = re.sub(r"\{\{[Ff]lag(?:icon|country)?\|([^}|]+)[^}]*\}\}", r"\1", cell)
    cell = re.sub(r"\{\{[^}]*\}\}", "", cell)
    cell = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", cell)
    cell = re.sub(r"'''?|<[^>]+>", "", cell)
    if "|" in cell and "=" in cell.split("|")[0]:            # cell attributes: style="..." | value
        cell = cell.split("|", 1)[1]
    return " ".join(cell.split()).strip()


def main_table(text: str) -> str:
    """The section between the list heading and 'Former unicorns'."""
    end = re.search(r"\n==+\s*Former", text)
    body = text[:end.start()] if end else text
    head = None
    for m in re.finditer(r"\n==+\s*([^=\n]+?)\s*==+", body):
        if re.search(r"list", m.group(1), re.I):
            head = m
    body = body[head.end():] if head else body
    # keep only the company tables: the section also holds a table of unicorns by country
    tables = re.findall(r"\{\|.*?\n\|\}", body, flags=re.S)
    keep = [x for x in tables if re.search(r"^\s*!.*(company|valuation)", x, flags=re.I | re.M)]
    return "\n".join(keep) if keep else body


def parse(text: str) -> list[dict]:
    rows = []
    for block in main_table(text).split("\n|-")[1:]:
        cells = []
        for line in block.split("\n"):
            line = line.strip()
            if line.startswith("|}"):
                break
            if line.startswith("|") or line.startswith("!"):
                cells += [c for c in re.split(r"\|\||!!", line[1:])]
        cells = [clean(c) for c in cells]
        cells = [c for c in cells if c]
        if len(cells) < 2 or not re.search(r"[A-Za-z]", cells[0]):
            continue
        val = None
        for c in cells[1:3]:
            m = re.search(r"(\d+(?:\.\d+)?)", c.replace(",", ""))
            if m and ("billion" in c.lower() or "$" in c or re.fullmatch(r"[\d.+ -]+", c)):
                val = float(m.group(1))
                break
        country = next((c for c in cells[2:] if re.fullmatch(r"[A-Za-z .'-]{2,30}", c)
                        and not re.search(r"\d|billion", c, re.I)), "")
        if val is not None and val > 2000:              # no private company is worth USD 2 trillion: a parsing slip
            val = None
        rows.append({"name": cells[0], "valuation_bn": val, "country": country})
    return rows


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    days = pd.date_range(FIRST, pd.Timestamp.today(), freq="QE").strftime("%Y-%m-%d").tolist()
    days.append(pd.Timestamp.today().strftime("%Y-%m-%d"))      # today's list, for the live ranking
    out = []
    for day in days:
        ts, text = revision_at(day)
        rows = parse(text)
        print(f"{day}: revision {ts[:10]}, {len(rows)} companies", flush=True)
        out += [{"snapshot": pd.Timestamp(day), "rev_time": pd.Timestamp(ts[:10]), **r} for r in rows]
    d = pd.DataFrame(out).drop_duplicates(["snapshot", "name"])
    d.to_parquet(OUT, index=False)
    print(f"{len(d)} rows, {d['name'].nunique()} different companies, {d['snapshot'].nunique()} quarters")


if __name__ == "__main__":
    main()
