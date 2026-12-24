"""US Markets TimeMachine (github.com/supermodo/us-markets-timemachine): daily copies of the SEC and
Nasdaq files, which their publishers overwrite every day. Used when the daily job missed a day."""
from __future__ import annotations

import gzip
from datetime import date

from .. import http

TM_RAW = "https://raw.githubusercontent.com/supermodo/us-markets-timemachine/main/data/{src}/{name}/{y}/{d}{ext}"
TM_EXT = {"edgar": ".gz", "nasdaq": ".txt.gz"}


def timemachine_fetch(src: str, name: str, day: date) -> bytes | None:
    url = TM_RAW.format(src=src, name=name, y=day.year, d=day.isoformat(), ext=TM_EXT.get(src, ".gz"))
    try:
        content = http.get(url, tries=2, ok_status=(200,)).content
    except http.NotFound:
        return None                       # days the archive did not capture
    return gzip.decompress(content)
