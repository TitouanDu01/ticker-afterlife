"""One bounded NYSE CorpAx acquisition, evidence only; no release publication.

Defaults to three pages; an explicit bounded continuation permits five pages per
predefined range. Nine network attempts across the
cache lifetime; at least five seconds between requests. No retry after 403/429.
Use --offline for byte-verified deterministic reconstruction of the staging data.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife.sources import nyse_actions as nyse

DEFAULT_STAGE = ROOT / "data/raw/continuation/2026-11-14-round3-nyse"
DEFAULT_BASELINE = ROOT / "data/raw/continuation/2026-11-14-round3-root/baseline/universe.parquet"


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def write_json(path: Path, value) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)


class Cache:
    def __init__(self, stage: Path, *, offline: bool = False, session=None, clock=time.monotonic, sleep=time.sleep):
        self.stage, self.offline = stage, offline
        stage.mkdir(parents=True, exist_ok=True)
        self.session = session if session is not None else requests.Session()
        self.clock, self.sleep, self.last_request = clock, sleep, None
        self.blocked = False
        self.requests_this_run = 0
        self.previous_attempts = 0
        for path in stage.glob("corpax_*.json.acquisition.json"):
            metadata = json.loads(path.read_text(encoding="utf-8"))
            self.previous_attempts += 1
            if metadata.get("http_status") in (403, 429):
                self.blocked = True
        self.log = []

    def obtain(self, start: str, end: str, page: int):
        url = nyse.page_url(start, end, page)
        filename = f"corpax_{start.replace('-', '')}_{end.replace('-', '')}_p{page}.json"
        path = self.stage / filename
        metadata_path = self.stage / (filename + ".acquisition.json")
        if path.exists() or metadata_path.exists():
            if not path.exists() or not metadata_path.exists():
                raise ValueError("Incomplete NYSE cached bytes/metadata: " + filename)
            raw = path.read_bytes()
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            if (metadata.get("source_url") != url or metadata.get("sha256") != sha(raw)
                    or metadata.get("bytes") != len(raw)):
                raise ValueError("NYSE cache hash/size/URL mismatch: " + filename)
            self.log.append({"source_url": url, "outcome": "verified_cache", "http_status": metadata.get("http_status")})
            if metadata.get("http_status") != 200:
                return None
            return raw, metadata
        if self.offline or self.blocked or self.previous_attempts + self.requests_this_run >= 9:
            self.log.append({"source_url": url, "outcome": "offline_missing" if self.offline else
                             "stopped_after_host_block" if self.blocked else "nine_request_lifetime_cap"})
            return None
        if self.last_request is not None:
            pause = 5 - (self.clock() - self.last_request)
            if pause > 0:
                self.sleep(pause)
        self.last_request = self.clock()
        self.requests_this_run += 1
        metadata = {"source_url": url, "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "raw_file": filename, "http_status": None, "outcome": "request_failed"}
        raw = b""
        try:
            with self.session.get(url, timeout=(10, 30), stream=True, allow_redirects=False) as response:
                metadata.update(http_status=response.status_code, content_type=response.headers.get("Content-Type", ""),
                                retry_after=response.headers.get("Retry-After", ""))
                chunks, length = [], 0
                for chunk in response.iter_content(65536):
                    length += len(chunk)
                    if length > 4 * 1024 * 1024:
                        raise ValueError("NYSE response exceeds the 4 MiB page cap")
                    chunks.append(chunk)
                raw = b"".join(chunks)
                metadata["outcome"] = "downloaded" if response.status_code == 200 else "http_failure"
                if response.status_code in (403, 429):
                    self.blocked = True
        except (requests.RequestException, ValueError) as exc:
            metadata["error_type"] = type(exc).__name__
        metadata.update(bytes=len(raw), sha256=sha(raw))
        path.write_bytes(raw)
        write_json(metadata_path, metadata)
        self.log.append(metadata)
        if metadata.get("http_status") != 200 or metadata.get("outcome") != "downloaded":
            return None
        return raw, metadata


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, default=DEFAULT_STAGE)
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--max-pages", type=int, default=3)
    args = parser.parse_args(argv)
    if not 1 <= args.max_pages <= nyse.MAX_PAGES:
        parser.error(f"--max-pages must be 1 through {nyse.MAX_PAGES}; at most nine requests are allowed")
    stage = args.stage.resolve()
    cache = Cache(stage, offline=args.offline)
    facts, quarantined, ranges = [], [], []
    for start, end in nyse.RANGES:
        details = {"query_start": start, "query_end": end, "pages": [], "query_completeness": "not_established"}
        for page in range(1, args.max_pages + 1):
            item = cache.obtain(start, end, page)
            if item is None:
                details["stop_reason"] = "no_verified_page_or_request_blocked"
                break
            raw, metadata = item
            try:
                frame, rejected, info = nyse.parse_page(raw, start=start, end=end, page=page, retrieved_at=metadata["retrieved_at"])
            except ValueError as exc:
                details["stop_reason"] = "schema_or_pagination_rejected"
                details["rejection"] = str(exc)
                break
            facts.append(frame)
            quarantined.append(rejected)
            details["pages"].append({"page": page, "raw_sha256": metadata["sha256"], **info})
            print(f"{start}..{end} page {page}: {info['returned_rows']} returned, {len(frame)} accepted, {len(rejected)} quarantined", flush=True)
            if info["next"] is None:
                details["stop_reason"] = "server_terminal_page_not_proof_of_complete_history"
                break
            if page == args.max_pages:
                details["stop_reason"] = "bounded_page_cap_truncated"
        ranges.append(details)
    accepted = pd.concat(facts, ignore_index=True) if facts else pd.DataFrame(columns=nyse.FACT_COLUMNS)
    quarantine = pd.concat(quarantined, ignore_index=True) if quarantined else pd.DataFrame(columns=nyse.QUARANTINE_COLUMNS)
    # Duplicate UUIDs with differing native claims are disputed revisions, not
    # extra confirmations or grounds to choose a preferred version silently.
    native = ["ticker", "name", "action_date", "action_status", "action_type", "updated_at"]
    conflicts = accepted.groupby("market_event")[native].nunique().gt(1).any(axis=1)
    disputed = set(conflicts[conflicts].index)
    if disputed:
        bad = accepted[accepted.market_event.isin(disputed)]
        extra = pd.DataFrame([{"reason": "conflicting_market_event_versions", "row_locator": r["row_locator"],
                              "source_url": r["source_url"], "raw_sha256": r["raw_sha256"],
                              "raw_record": json.dumps(r, sort_keys=True)} for r in bad.to_dict("records")])
        quarantine = pd.concat([quarantine, extra], ignore_index=True)
        accepted = accepted[~accepted.market_event.isin(disputed)]
    before_dedup = len(accepted)
    accepted = accepted.drop_duplicates("market_event").reset_index(drop=True)
    baseline = pd.read_parquet(args.baseline, columns=["ticker"])
    baseline_symbols = set(baseline.ticker)
    novel = sorted(set(accepted.ticker) - baseline_symbols)
    accepted.to_parquet(stage / "accepted_facts.parquet", index=False)
    quarantine.to_parquet(stage / "quarantine.parquet", index=False)
    proposed = nyse.evidence(accepted)
    proposed.to_parquet(stage / "proposed_nyse_evidence.parquet", index=False)
    raw_files = sorted(p for p in stage.glob("corpax_*.json") if not p.name.endswith(".acquisition.json"))
    manifest = {"collected_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "source": "nyse_corpax", "endpoint": nyse.ENDPOINT, "ranges": ranges,
                "requests_this_run": cache.requests_this_run,
                "network_attempts_in_cache_lifetime": cache.previous_attempts + cache.requests_this_run,
                "offline": args.offline, "request_log": cache.log,
                "raw_files": [{"file": p.name, "bytes": p.stat().st_size, "sha256": sha(p.read_bytes())} for p in raw_files],
                "accepted_facts": len(accepted), "accepted_symbols": int(accepted.ticker.nunique()),
                "quarantined_rows": len(quarantine), "quarantine_reasons": quarantine.reason.value_counts().to_dict(),
                "duplicate_uuid_rows_removed": before_dedup - len(accepted),
                "baseline_symbols": len(baseline_symbols), "baseline_sha256": sha(args.baseline.read_bytes()),
                "novel_symbols_against_frozen_baseline": novel,
                "proposed_evidence_sha256": sha((stage / "proposed_nyse_evidence.parquet").read_bytes()),
                "parser_sha256": sha((ROOT / "src/ticker_afterlife/sources/nyse_actions.py").read_bytes()),
                "collector_sha256": sha(Path(__file__).read_bytes()),
                "semantics": "Primary exchange action claims only; no historical completeness, actual execution, publication date, CIK, common-stock classification, identity/event vote or ML truth label inferred. updated_at is not publication."}
    previous = stage / "manifest.json"
    if previous.exists():
        old = json.loads(previous.read_text(encoding="utf-8"))
        stamp = old["collected_at"].replace(":", "").replace("-", "").replace("+", "")
        archive = stage / ("collection_run_" + stamp + ".json")
        if not archive.exists():
            write_json(archive, old)
    write_json(previous, manifest)
    print(json.dumps({"accepted_facts": len(accepted), "symbols": int(accepted.ticker.nunique()),
                      "quarantined": len(quarantine), "novel_symbols": novel,
                      "network_attempts": manifest["network_attempts_in_cache_lifetime"]}, indent=2))


if __name__ == "__main__":
    main()
