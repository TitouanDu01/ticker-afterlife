"""Bounded, score-blind SEC acquisition for the frozen unseen-company cohort.

This writes research caches only. It never reads model predictions or changes
training, production references, or released identities.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time
from urllib.parse import urlparse

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife import config

RAW = ROOT / "data/raw/continuation/2026-11-14-round4-primary"
MAX_REQUESTS = 180
MAX_BYTES = 80 * 1024 * 1024
PARTITION_LIMITS = {"development": (89, 42717618), "locked_test": (91, 41168462)}


def acquire(url: str, key: str, split: str, *, limit: int = 6 * 1024 * 1024) -> dict:
    parsed = urlparse(url)
    assert parsed.scheme == "https" and parsed.hostname in {"www.sec.gov", "data.sec.gov"}
    assert split in {"development", "locked_test"}
    folder = RAW / split
    folder.mkdir(parents=True, exist_ok=True)
    receipt = folder / f"{key}.receipt.json"
    if receipt.exists():
        return json.loads(receipt.read_text(encoding="utf-8"))
    receipts = [json.loads(p.read_text(encoding="utf-8")) for p in RAW.glob("*/*.receipt.json")]
    if len(receipts) >= MAX_REQUESTS or sum(r.get("bytes_received", 0) for r in receipts) >= MAX_BYTES:
        raise RuntimeError("Declared primary-source acquisition budget exhausted")
    own = [r for r in receipts if r.get("split") == split]
    request_cap, byte_cap = PARTITION_LIMITS[split]
    if len(own) >= request_cap or sum(r.get("bytes_received", 0) for r in own) >= byte_cap:
        raise RuntimeError("Reserved partition acquisition budget exhausted")
    # Stop receiving before the aggregate/partition limit, even for sources
    # without a Content-Length header.
    limit = min(limit, byte_cap - sum(r.get("bytes_received", 0) for r in own),
                MAX_BYTES - sum(r.get("bytes_received", 0) for r in receipts))
    row = {"source_id": key, "source_url": url, "split": split,
           "retrieved_at": datetime.now(timezone.utc).isoformat(), "bytes_received": 0}
    try:
        time.sleep(.25)
        with requests.get(url, headers={"User-Agent": config.sec_user_agent()}, timeout=45, stream=True) as response:
            row["http_status"] = response.status_code
            row["content_type"] = response.headers.get("Content-Type", "")
            row["last_modified"] = response.headers.get("Last-Modified", "")
            row["publication_note"] = "HTTP metadata/retrieval do not establish original publication dates."
            if response.status_code != 200:
                row["status"] = "unavailable_http"
            elif int(response.headers.get("Content-Length", "0")) > limit:
                row["status"] = "declared_content_length_exceeds_per_source_cap"
            else:
                chunks = []
                for chunk in response.iter_content(65536):
                    row["bytes_received"] += len(chunk)
                    if row["bytes_received"] > limit:
                        row["status"] = "truncated_per_source_cap"
                        break
                    chunks.append(chunk)
                if "status" not in row:
                    body = b"".join(chunks)
                    path = folder / key
                    path.write_bytes(body)
                    row.update(status="downloaded", raw_path=path.relative_to(ROOT).as_posix(),
                               sha256=hashlib.sha256(body).hexdigest(), bytes=len(body))
    except requests.RequestException as error:
        row.update(status="request_failed", error_type=type(error).__name__)
    receipt.write_text(json.dumps(row, indent=2) + "\n", encoding="utf-8")
    return row


def submissions(cik: str, split: str) -> tuple[dict | None, dict]:
    receipt = acquire(f"https://data.sec.gov/submissions/CIK{int(cik):010}.json",
                      f"CIK{int(cik):010}.json", split, limit=2 * 1024 * 1024)
    return (json.loads((ROOT / receipt["raw_path"]).read_text(encoding="utf-8"))
            if receipt["status"] == "downloaded" else None), receipt


def filing(cik: str, accession: str, document: str, split: str, *, limit: int = 6 * 1024 * 1024) -> dict:
    if not document:
        return acquire(f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession}.txt",
                       f"{int(cik)}_{accession}_complete.txt", split, limit=limit)
    filename = document.split("/")[-1]
    return acquire(f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession.replace('-', '')}/{document}",
                   f"{int(cik)}_{accession}_{filename}", split, limit=limit)


def complete_submission(cik: str, accession: str, split: str, *, legacy: bool = False) -> dict:
    path = f"{accession}.txt" if legacy else f"{accession.replace('-', '')}/{accession}.txt"
    return acquire(f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{path}",
                   f"{int(cik)}_{accession}_complete.txt", split)
