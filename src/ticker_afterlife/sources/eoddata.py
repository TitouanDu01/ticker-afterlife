"""eoddata.com: the symbol changes of the last two weeks (exchange, old and new ticker, date)."""
from __future__ import annotations

import html
import re
from datetime import datetime

import pandas as pd

from .. import config, http

URL = "https://www.eoddata.com/symbolchanges.aspx"
US = {"NYSE", "NASDAQ", "AMEX", "OTCBB", "OTC", "ARCA", "BATS"}
TR = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S | re.I)
TD = re.compile(r"<td[^>]*>(.*?)</td>", re.S | re.I)
COLS = ["date", "old_ticker", "new_ticker", "exchange"]


def _date(text: str) -> str:
    for fmt in ("%m/%d/%Y", "%d %b %Y", "%Y-%m-%d", "%b %d %Y"):
        try:
            return datetime.strptime(text.strip(), fmt).date().isoformat()
        except ValueError:
            pass
    return ""


def _cells(page: str) -> list[list[str]]:
    rows = [[html.unescape(re.sub(r"<[^>]+>", "", x)).replace("\xa0", " ").strip() for x in TD.findall(r)]
            for r in TR.findall(page)]
    return [cells for cells in rows if cells]


def parse(raw: bytes) -> pd.DataFrame:
    rows = [{"date": _date(c[0]), "old_ticker": c[2], "new_ticker": c[4], "exchange": c[3]}
            for c in _cells(raw.decode("latin-1")) if len(c) >= 5 and _date(c[0]) and c[1] in US and c[3] in US]
    return pd.DataFrame(rows, columns=COLS)


def fetch() -> pd.DataFrame:
    return parse(http.get(URL, headers={"User-Agent": config.BROWSER_UA}).content)
