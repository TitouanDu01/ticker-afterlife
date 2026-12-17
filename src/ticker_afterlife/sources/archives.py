"""Historical copies of files that publishers overwrite every day.

- Internet Archive Wayback Machine (CDX API): SEC ticker files from 2017,
  Nasdaq Trader directories from 2008 (sparse).
- US Markets TimeMachine (github.com/supermodo/us-markets-timemachine): daily
  copies of the SEC and Nasdaq files from 2026-05-15.
"""
from __future__ import annotations

import gzip
from datetime import date, timedelta

from .. import config, http

CDX = "https://web.archive.org/cdx/search/cdx"
RAW_SNAPSHOT = "https://web.archive.org/web/{ts}id_/{url}"
TM_RAW = "https://raw.githubusercontent.com/supermodo/us-markets-timemachine/main/data/{src}/{name}/{y}/{d}{ext}"
TM_EXT = {"edgar": ".gz", "nasdaq": ".txt.gz"}
TM_START = date(2026, 5, 15)

WAYBACK_TARGETS = {
    # kind -> list of URL variants archived over the years
    "sec_company_tickers": ["sec.gov/files/company_tickers.json"],
    "sec_ticker_txt": ["sec.gov/include/ticker.txt"],
    "nasdaq_traded": ["nasdaqtrader.com/dynamic/SymDir/nasdaqtraded.txt",
                      "ftp.nasdaqtrader.com/symboldirectory/nasdaqtraded.txt"],
    "nasdaq_other": ["nasdaqtrader.com/dynamic/SymDir/otherlisted.txt",
                     "ftp.nasdaqtrader.com/symboldirectory/otherlisted.txt"],
    "nasdaq_listed": ["nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt",
                      "ftp.nasdaqtrader.com/symboldirectory/nasdaqlisted.txt"],
}


def wayback_index(url: str, collapse: str = "timestamp:8") -> list[tuple[str, str]]:
    """[(timestamp, original_url)] of successful captures, one per day by default."""
    params = {"url": url, "output": "json", "fl": "timestamp,original,statuscode",
              "collapse": collapse, "filter": "statuscode:200"}
    rows = http.get(CDX, params=params, headers={"User-Agent": config.BROWSER_UA}).json()
    return [(r[0], r[1]) for r in rows[1:]]


def wayback_fetch(ts: str, original: str) -> bytes:
    resp = http.get(RAW_SNAPSHOT.format(ts=ts, url=original), headers={"User-Agent": config.BROWSER_UA},
                    timeout=120)
    return resp.content


def timemachine_dates(until: date) -> list[date]:
    days, d = [], TM_START
    while d <= until:
        days.append(d)
        d += timedelta(days=1)
    return days


def timemachine_fetch(src: str, name: str, day: date) -> bytes | None:
    url = TM_RAW.format(src=src, name=name, y=day.year, d=day.isoformat(), ext=TM_EXT.get(src, ".gz"))
    try:
        content = http.get(url, tries=2, ok_status=(200,)).content
    except http.NotFound:
        return None                       # days the archive did not capture
    return gzip.decompress(content)
