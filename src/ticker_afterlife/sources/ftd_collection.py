"""Bounded, staged collection of official FTD evidence.

Raw publisher bytes and failed validations are retained together.  Nothing in
this module creates identity intervals or treats an FTD disappearance as a
delisting.  A bad archive label is quarantined, even if some rows look usable.
"""
from __future__ import annotations

import io
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd

from . import ftd


def raw_period_diagnostics(content: bytes, period: tuple[str, str]) -> dict:
    """Audit raw settlement-date fields independently of the production row parser."""
    members, outside_dates = [], Counter()
    with zipfile.ZipFile(io.BytesIO(content)) as source:
        for info in source.infolist():
            if info.is_dir() or not info.filename.lower().endswith((".txt", ".csv")):
                continue
            raw = source.read(info)
            try:
                text = raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                text = raw.decode("cp1252", errors="replace")
            dated, dates, examples = [], Counter(), []
            for line in text.splitlines():
                raw_date = line.split("|", 1)[0].strip()
                if len(raw_date) != 8 or not raw_date.isdecimal():
                    continue
                try:
                    day = datetime.strptime(raw_date, "%Y%m%d").date().isoformat()
                except ValueError:
                    continue
                dates[day] += 1
                dated.append((day, line))
                if not period[0] <= day <= period[1]:
                    outside_dates[day] += 1
                    if len(examples) < 2:
                        examples.append(line)
            members.append({"member": info.filename, "raw_settlement_rows": sum(dates.values()),
                            "first_raw_date_line": dated[0] if dated else None,
                            "last_raw_date_line": dated[-1] if dated else None,
                            "raw_date_min": min(dates) if dates else None,
                            "raw_date_max": max(dates) if dates else None,
                            "outside_date_examples": examples})
    return {"raw_outside_date_counts": dict(sorted(outside_dates.items())), "raw_members": members}


def select_archives(urls: list[str], *, start_year: int, end_year: int,
                    recent_year: int | None = None, recent_limit: int = 0) -> list[str]:
    """Select discovered official archives by their advertised period, not URL order."""
    if not 2004 <= start_year <= end_year or recent_limit < 0:
        raise ValueError("invalid collection years or recent limit")
    periods = []
    for url in sorted(set(urls)):
        host = urlparse(url).hostname
        if urlparse(url).scheme != "https" or host not in {"www.sec.gov", "sec.gov"}:
            continue
        period = ftd.archive_period(url)
        if period:
            periods.append((url, period))
    selected = {u for u, (start, _) in periods if start_year <= int(start[:4]) <= end_year}
    if recent_year is not None and recent_limit:
        recent = [(u, p) for u, p in periods if int(p[0][:4]) == recent_year]
        selected.update(u for u, _ in sorted(recent, key=lambda x: x[1], reverse=True)[:recent_limit])
    return [u for u, _ in sorted(periods, key=lambda x: (x[1], x[0])) if u in selected]


def inspect_archive(content: bytes, *, source_url: str, retrieved_at: str) -> tuple[pd.DataFrame | None, dict]:
    """Return accepted observations or a quarantine summary; never relax date validation."""
    manifest = {
        "source_url": source_url, "source_authority": "official_sec_download",
        "retrieved_at": retrieved_at, "sha256": ftd.sha256(content),
        "bytes": len(content), "advertised_period": ftd.archive_period(source_url),
        "period_basis": "basename validation envelope; day15 boundary allowed in either half; not exact coverage/publication dates",
        "transport": "publisher ZIP bytes", "disposition": "quarantined",
    }
    try:
        frame = ftd.parse_zip(content, source_url=source_url, retrieved_at=retrieved_at)
    except (ValueError, OSError) as exc:
        manifest["validation_error"] = str(exc)
        # Actual dates help investigate a mislabeled publisher file. This second
        # parse is diagnostic only; no frame from it is returned for ingestion.
        if "outside the archive" in str(exc):
            diagnostic = ftd.parse_zip(content, source_url="", retrieved_at=retrieved_at)
            start, end = manifest["advertised_period"]
            manifest.update({
                "diagnostic_valid_rows": len(diagnostic),
                "diagnostic_first_date": diagnostic["date"].min(),
                "diagnostic_last_date": diagnostic["date"].max(),
                "out_of_period_rows": int((~diagnostic["date"].between(start, end)).sum()),
            })
            manifest.update(raw_period_diagnostics(content, (start, end)))
        return None, manifest
    manifest.update({
        "disposition": "accepted", "observations": len(frame),
        "tickers": int(frame["ticker"].nunique()), "cusips": int(frame["cusip"].nunique()),
        "first_date": frame["date"].min(), "last_date": frame["date"].max(),
        "members": sorted(frame["source_member"].unique()),
        "rejected_rows": int(frame.attrs.get("rejected_rows", 0)),
        "recovered_description_rows": int(frame.attrs.get("recovered_description_rows", 0)),
    })
    # The source contains explicitly named clearing-system test securities.
    # Preserve them in observations/raw bytes, but do not expand the stock
    # discovery universe with those test symbols.
    frame["explicit_test_security"] = frame["name"].str.match(r"(?i)^CLOSEOUT TEST(?:\s|$)")
    manifest["explicit_test_rows_excluded_from_evidence"] = int(frame["explicit_test_security"].sum())
    return frame, manifest


def compact_evidence(frame: pd.DataFrame) -> pd.DataFrame:
    """Exclude explicit system-test descriptions, retain dated sparse real-source facts."""
    accepted = frame.loc[~frame.get("explicit_test_security", pd.Series(False, index=frame.index))]
    result = ftd.evidence(accepted)
    result["source_authority"] = "official_sec_download"
    return result


def file_retrieval_time(path: Path) -> str:
    """Use retained cache write time when the original request manifest is absent."""
    return datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(timespec="seconds")
