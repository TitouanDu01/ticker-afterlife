"""SEC fails-to-deliver: sparse dated ticker/name/CUSIP observations, since 2004.

This source is NOT a listing directory. A security is present only when it has
reportable fails; no record never means a delisting. The archive's first/last
observations do not establish continuous ownership or listing dates. Publication
is delayed, so settlement dates must not be interpreted as data-known-at dates.
"""
from __future__ import annotations

import csv
import calendar
import hashlib
import io
import re
import zipfile
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from pathlib import PurePosixPath
from urllib.parse import unquote, urljoin, urlparse

import pandas as pd

from .. import config, http, symbols

INDEX_URL = "https://www.sec.gov/data-research/sec-markets-data/fails-deliver-data"
OBS_COLS = ["ticker", "name", "date", "cusip", "quantity_fails", "source_url", "source_member", "retrieved_at", "parse_quality"]
EVIDENCE_COLS = ["ticker", "source", "name", "first_date", "last_date", "permno", "cik", "cusip", "note",
                 "evidence_kind", "date_basis", "source_url", "retrieved_at", "n_observations"]
MAX_ARCHIVE_BYTES = 512 * 1024 * 1024
MAX_MEMBER_BYTES = 128 * 1024 * 1024
_DATE = re.compile(r"\d{8}\Z")
_CUSIP = re.compile(r"[A-Z0-9*@#]{9}\Z")
_PRICE = re.compile(r"(?:\.|\d+(?:\.\d*)?|\.\d+)\Z")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.hrefs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "a":
            self.hrefs.extend(v for k, v in attrs if k.lower() == "href" and v)


def archive_links(html: str, *, start_year: int = 2004, end_year: int | None = None) -> list[str]:
    """Discover actual SEC archive links instead of guessing renamed old paths."""
    end_year = end_year if end_year is not None else date.today().year
    if not 2004 <= start_year <= end_year:
        raise ValueError("FTD year range must start in 2004 or later, and end >= start")
    parser = _Links()
    parser.feed(html)
    out = set()
    for href in parser.hrefs:
        url = urljoin(INDEX_URL, href)
        parsed = urlparse(url)
        name = PurePosixPath(unquote(parsed.path)).name.lower()
        # Historical paths include /foia/docs/failsdata/, newer paths /files/data/.
        # Only download SEC-hosted ZIPs whose basename actually identifies FTD.
        if parsed.scheme != "https" or parsed.hostname not in {"www.sec.gov", "sec.gov"}:
            continue
        if not name.endswith(".zip") or not any(x in name for x in ("fails", "ftd")):
            continue
        years = re.findall(r"(?<!\d)(20\d{2})(?=\d|\D|$)", name)
        if not years:
            # cnsfailsYYYYMM and failsYYYYqN need no separator before their year.
            years = re.findall(r"(?:fails|ftd)(20\d{2})", name)
        if any(start_year <= int(y) <= end_year for y in years):
            out.add(url)
    return sorted(out)


def discover_archives(*, start_year: int = 2004, end_year: int | None = None) -> list[str]:
    response = http.get(INDEX_URL, headers={"User-Agent": config.sec_user_agent()}, tries=2, timeout=60)
    links = archive_links(response.text, start_year=start_year, end_year=end_year)
    if not links:
        raise ValueError("SEC FTD index contained no matching archive links; format may have changed")
    return links


def _settlement_date(raw: str) -> str:
    if not _DATE.fullmatch(raw):
        return ""
    try:
        result = date(int(raw[:4]), int(raw[4:6]), int(raw[6:]))
    except ValueError:
        return ""
    return result.isoformat() if result >= date(2004, 1, 1) else ""


def archive_period(source_url: str) -> tuple[str, str] | None:
    """Validation envelope from an official quarterly or semi-monthly basename.

    SEC second-half files can begin on day 15: independently checked publisher
    bytes for October 2020, June 2021 and September 2026 contain that date. Allow
    the boundary in either half instead of imposing an unsupported day-16 start.
    This envelope is not an exact coverage or publication/knowledge window.
    """
    name = PurePosixPath(urlparse(source_url).path).name.lower()
    quarterly = re.search(r"fails_?(20\d{2})q([1-4])\.zip$", name)
    if quarterly:
        year, quarter = map(int, quarterly.groups())
        first_month, last_month = quarter * 3 - 2, quarter * 3
        return (date(year, first_month, 1).isoformat(),
                date(year, last_month, calendar.monthrange(year, last_month)[1]).isoformat())
    monthly = re.search(r"fails_?(20\d{2})(\d{2})([ab]?)\.zip$", name)
    if monthly:
        year, month, half = int(monthly[1]), int(monthly[2]), monthly[3]
        if not 1 <= month <= 12:
            raise ValueError("Invalid month in FTD archive basename")
        first = 15 if half == "b" else 1
        last = 15 if half == "a" else calendar.monthrange(year, month)[1]
        return date(year, month, first).isoformat(), date(year, month, last).isoformat()
    return None


def parse_text(text: str, *, source_url: str = "", source_member: str = "", retrieved_at: str = "") -> pd.DataFrame:
    """Parse the official six-column pipe format; count malformed data rows.

    Rejects never participate in identity evidence. The original ZIP remains in
    cache, so every rejected line is recoverable for manual inspection.
    """
    rows, rejected, recovered = [], 0, 0
    reader = csv.reader(io.StringIO(text.lstrip("\ufeff")), delimiter="|", quoting=csv.QUOTE_NONE)
    for raw_fields in reader:
        fields = [value.strip() for value in raw_fields]
        if not fields or not any(fields):
            continue
        if fields[0].upper().replace("_", " ") == "SETTLEMENT DATE":
            continue
        # Some files include a harmless final pipe.
        if len(fields) > 6 and not fields[-1] and _PRICE.fullmatch(fields[-2]):
            fields.pop()
            raw_fields.pop()
        parse_quality = "standard"
        # Some SEC-origin descriptions contain literal pipes, documented for
        # e.g. BAM| ENTMT INC. The first four fields and final numeric/missing
        # price still locate the description unambiguously. Preserve those
        # literal bytes rather than guessing that the intended character was !.
        if len(fields) > 6 and _PRICE.fullmatch(fields[-1]):
            fields = fields[:4] + ["|".join(raw_fields[4:-1]).strip(), fields[-1]]
            parse_quality = "description_delimiter_recovered"
        if len(fields) != 6:
            rejected += 1
            continue
        raw_date, cusip, raw_ticker, quantity, name, _price = fields
        day, ticker, cusip = _settlement_date(raw_date), symbols.canonical(raw_ticker), cusip.upper()
        if not day or not ticker or not _CUSIP.fullmatch(cusip) or not quantity.isdigit():
            rejected += 1
            continue
        # Zero fails do not supply an observation under the published inclusion rule.
        if int(quantity) == 0:
            rejected += 1
            continue
        rows.append({"ticker": ticker, "name": name, "date": day, "cusip": cusip,
                     "quantity_fails": int(quantity), "source_url": source_url,
                     "source_member": source_member, "retrieved_at": retrieved_at,
                     "parse_quality": parse_quality})
        recovered += parse_quality == "description_delimiter_recovered"
    result = pd.DataFrame(rows, columns=OBS_COLS).drop_duplicates(["ticker", "cusip", "name", "date"])
    result.attrs["rejected_rows"] = rejected
    result.attrs["recovered_description_rows"] = recovered
    return result


def parse_zip(content: bytes, *, source_url: str = "", retrieved_at: str = "") -> pd.DataFrame:
    """Read all TXT/CSV members in a ZIP without extracting any paths to disk."""
    frames, rejected, recovered = [], 0, 0
    retrieved_at = retrieved_at or utc_now()
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        infos = [i for i in archive.infolist() if not i.is_dir() and i.filename.lower().endswith((".txt", ".csv"))]
        if not infos:
            raise ValueError("FTD archive has no text data members")
        if sum(i.file_size for i in infos) > MAX_ARCHIVE_BYTES or any(i.file_size > MAX_MEMBER_BYTES for i in infos):
            raise ValueError("FTD archive exceeds uncompressed size limit")
        for info in infos:
            raw = archive.read(info)
            try:
                text = raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                text = raw.decode("cp1252", errors="replace")
            frame = parse_text(text, source_url=source_url,
                               source_member=info.filename, retrieved_at=retrieved_at)
            frames.append(frame)
            rejected += frame.attrs.get("rejected_rows", 0)
            recovered += frame.attrs.get("recovered_description_rows", 0)
    result = pd.concat(frames, ignore_index=True).drop_duplicates(["ticker", "cusip", "name", "date"])
    if result.empty:
        raise ValueError("FTD archive has no valid observations")
    period = archive_period(source_url)
    if period and not result["date"].between(*period).all():
        raise ValueError("FTD settlement dates fall outside the archive's stated coverage")
    result.attrs["rejected_rows"] = rejected
    result.attrs["recovered_description_rows"] = recovered
    return result


def evidence(observations: pd.DataFrame) -> pd.DataFrame:
    """Compact daily observations per archive; explicitly preserve sparse semantics."""
    if observations.empty:
        return pd.DataFrame(columns=EVIDENCE_COLS)
    group = ["ticker", "cusip", "name", "source_url"]
    out = observations.groupby(group, dropna=False, sort=True).agg(
        first_date=("date", "min"), last_date=("date", "max"),
        n_observations=("date", "nunique"), retrieved_at=("retrieved_at", "min")).reset_index()
    out["source"] = "sec_ftd"
    out["permno"], out["cik"] = "", ""
    out["evidence_kind"] = "sparse_observation_span"
    out["date_basis"] = "settlement-report observations, not trading dates; publication delayed"
    out["note"] = ("First/last reported FTD observations in this archive; no continuous listing or identity "
                   "is inferred. Absence is not a delisting. CUSIP can change; issuer names can be truncated. "
                   "Printed symbols can lag corporate actions and persist after share cancellation; "
                   "a report row does not establish a live or trading security on that date.")
    return out.reindex(columns=EVIDENCE_COLS)


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()
