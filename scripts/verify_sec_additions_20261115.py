"""Stage verification of all 542 SEC symbol leads; never change canonical data."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import threading
import time
import urllib.error
import urllib.request

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
SOURCE = ROOT / "data/holdouts/external_security_masters/2026-11-15/sec_openfigi_massive/sec_tickers_outside_canonical.csv"
STAGE = ROOT / "data/validation/sec_additions_20261115"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


class Limiter:
    """At most 2.86 request starts/sec across every worker, below the4/sec cap."""
    def __init__(self):
        self.lock = threading.Lock()
        self.next_start = 0.

    def wait(self):
        with self.lock:
            delay = self.next_start - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            self.next_start = time.monotonic() + .35


def collect():
    from ticker_afterlife import config
    user_agent = config.sec_user_agent()  # Never print or save the private contact header.
    STAGE.mkdir(parents=True, exist_ok=True)
    raw = STAGE / "raw"
    raw.mkdir(exist_ok=True)
    leads = pd.read_csv(SOURCE, dtype=str, keep_default_na=False)
    if len(leads) != 542 or not leads.ticker.is_unique:
        raise ValueError("The fixed 542-row lead input changed")
    limiter = Limiter()
    previous_path = STAGE / "collection_manifest.json"
    previous = json.loads(previous_path.read_text(encoding="utf-8")) if previous_path.exists() else {"files": []}
    previous_by_key = {row["key"]: row for row in previous["files"]}

    def fetch(key, url, relative, sec=False):
        path = STAGE / relative
        old = previous_by_key.get(key)
        if old and path.exists() and sha(path) == old.get("sha256") and old.get("http_status") == 200:
            return old
        attempts = []
        for attempt in range(2):
            limiter.wait()
            stamp = datetime.now(timezone.utc).isoformat()
            status, body, failure = None, b"", None
            headers = {"User-Agent": user_agent if sec else "TickerAfterlifeResearchAudit/1.0", "Accept-Encoding": "identity"}
            try:
                request = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(request, timeout=40) as response:
                    status, body = response.status, response.read()
            except urllib.error.HTTPError as exc:
                status, body = exc.code, exc.read()
            except (urllib.error.URLError, TimeoutError) as exc:
                failure = type(exc).__name__  # No request headers or private contact in errors.
            path.parent.mkdir(parents=True, exist_ok=True)
            attempt_path = path if attempt == 0 else path.with_name(path.name + f".attempt{attempt + 1}")
            attempt_path.write_bytes(body)
            receipt = {"key": key, "url": url, "retrieved_at_utc": stamp,
                       "completed_at_utc": datetime.now(timezone.utc).isoformat(), "http_status": status,
                       "local_path": attempt_path.relative_to(STAGE).as_posix(), "bytes": len(body),
                       "sha256": hashlib.sha256(body).hexdigest(), "failure": failure}
            attempts.append(receipt)
            if status == 200 or status not in {429, 500, 502, 503, 504}:
                return {**receipt, "attempts": attempts}
            time.sleep(3)
        return {**attempts[-1], "attempts": attempts}

    jobs = [("CIK" + str(int(cik)).zfill(10),
             f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json",
             f"raw/submissions/CIK{int(cik):010d}.json", True) for cik in sorted(leads.cik.unique(), key=int)]
    jobs += [("nasdaqlisted", "https://www.nasdaqtrader.com/dynamic/symdir/nasdaqlisted.txt", "raw/nasdaqlisted.txt", False),
             ("otherlisted", "https://www.nasdaqtrader.com/dynamic/symdir/otherlisted.txt", "raw/otherlisted.txt", False)]
    receipts = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(fetch, *job) for job in jobs]
        for future in as_completed(futures):
            receipts.append(future.result())
            # A resumable snapshot preserves failures and successes as they arrive.
            write_json(previous_path, {"source_input": SOURCE.relative_to(ROOT).as_posix(), "source_sha256": sha(SOURCE),
                        "input_rows": len(leads), "unique_CIK_requests": int(leads.cik.nunique()),
                        "request_start_interval_seconds": .35, "private_headers_saved": False,
                        "files": sorted(receipts, key=lambda row: row["key"])})
            if len(receipts) % 30 == 0:
                print(f"Captured {len(receipts)}/{len(jobs)} public source responses", flush=True)
    print(json.dumps({"responses": len(receipts), "HTTP200": sum(row["http_status"] == 200 for row in receipts),
                      "other_statuses": {str(status): sum(row["http_status"] == status for row in receipts)
                                         for status in set(row["http_status"] for row in receipts) if status != 200}}), flush=True)


def audit():
    from ticker_afterlife.sec_additions import stage_audit
    result = stage_audit(ROOT, STAGE, SOURCE)
    print(json.dumps(result, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--collect-only", action="store_true")
    parser.add_argument("--audit-only", action="store_true")
    args = parser.parse_args()
    if not args.audit_only:
        collect()
    if not args.collect_only:
        audit()


if __name__ == "__main__":
    main()
