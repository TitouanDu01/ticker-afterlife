"""Collect SEC FTD ticker/name/CUSIP evidence without inferring delistings.

    python scripts/backfill_ftd.py --start-year 2004 --end-year 2006
    python scripts/backfill_ftd.py --start-year 2004 --limit 2
    python scripts/backfill_ftd.py --zip path/to/cnsfails202610a.zip
    python scripts/backfill_ftd.py --offline

Online access requires SEC_USER_AGENT. Raw ZIPs, daily observations and SHA-256
manifests are cached under data/raw/sec_ftd. --offline rebuilds the compact
release evidence using only cached observations and never makes a request.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import zipfile
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife import config, http  # noqa: E402
from ticker_afterlife.sources import ftd  # noqa: E402


def _atomic_bytes(path: Path, content: bytes) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(content)
    os.replace(tmp, path)


def _import(content: bytes, archive_name: str, source_url: str, folder: Path, *, raw_path: Path | None = None) -> None:
    frame = ftd.parse_zip(content, source_url=source_url)
    if raw_path is None:
        raw_path = folder / archive_name
        _atomic_bytes(raw_path, content)
    config.write_parquet_atomic(frame, folder / f"{archive_name}.parquet")
    # This sidecar contains no contact headers or credential-bearing request URL.
    manifest = {"source_url": source_url, "retrieved_at": str(frame["retrieved_at"].iloc[0]),
                "sha256": ftd.sha256(content), "bytes": len(content), "observations": len(frame),
                "rejected_rows": frame.attrs.get("rejected_rows", 0), "tickers": int(frame["ticker"].nunique()),
                "recovered_description_rows": frame.attrs.get("recovered_description_rows", 0),
                "first_date": frame["date"].min(), "last_date": frame["date"].max(), "raw_file": raw_path.name}
    _atomic_bytes(folder / f"{archive_name}.json", json.dumps(manifest, indent=2).encode("utf-8"))
    print(f"{archive_name}: {len(frame):,} observations, {manifest['tickers']:,} tickers, "
          f"{manifest['rejected_rows']:,} rejected", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-year", type=int, default=2004)
    parser.add_argument("--end-year", type=int, default=date.today().year)
    parser.add_argument("--limit", type=int, help="maximum archives to process on this invocation")
    parser.add_argument("--zip", type=Path, action="append", default=[], help="local official ZIP; repeatable")
    parser.add_argument("--offline", action="store_true", help="only rebuild from local/cached inputs")
    args = parser.parse_args()
    if args.start_year < 2004 or args.end_year < args.start_year or (args.limit is not None and args.limit < 1):
        parser.error("use 2004 <= start-year <= end-year and a positive limit")
    folder = config.RAW / "sec_ftd"
    folder.mkdir(parents=True, exist_ok=True)
    failures = []
    for path in args.zip:
        _import(path.read_bytes(), path.name, f"local-file:{path.name}", folder)
    if not args.offline and not args.zip:
        urls = ftd.discover_archives(start_year=args.start_year, end_year=args.end_year)
        count = 0
        for url in urls:
            name = Path(urlparse(url).path).name
            if (folder / f"{name}.parquet").exists():
                continue
            if args.limit is not None and count >= args.limit:
                break
            count += 1
            try:
                raw_path = folder / name
                content = raw_path.read_bytes() if raw_path.exists() else http.get(
                    url, headers={"User-Agent": config.sec_user_agent()}, tries=2, timeout=90).content
                _import(content, name, url, folder, raw_path=raw_path if raw_path.exists() else None)
            except (http.FetchError, ValueError, OSError, zipfile.BadZipFile) as exc:
                failures.append(name)
                print(f"FAILED {name}: {type(exc).__name__}", flush=True)
    files = sorted(folder.glob("*.zip.parquet"))
    if not files:
        raise SystemExit("No FTD cache observations to publish; existing release was left unchanged")
    # Compact each archive separately: memory use does not grow with daily rows.
    compact = pd.concat([ftd.evidence(pd.read_parquet(path)) for path in files], ignore_index=True)
    config.write_parquet_atomic(compact, config.OUT / "ftd_evidence.parquet")
    print(f"FTD release: {len(compact):,} sparse evidence spans, {compact['ticker'].nunique():,} tickers, "
          f"{len(files):,} archives. Run scripts/build_release.py to include evidence.", flush=True)
    if failures:
        raise SystemExit(f"{len(failures)} FTD archives failed; successes retained, rerun to recover")


if __name__ == "__main__":
    main()
