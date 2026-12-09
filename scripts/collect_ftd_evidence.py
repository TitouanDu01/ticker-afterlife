"""Collect a bounded official FTD sample into staging without changing the release.

python scripts/collect_ftd_evidence.py --start-year 2004 --end-year 2006 --recent-year 2026 --recent-limit 2
python scripts/collect_ftd_evidence.py --offline --start-year 2004 --end-year 2006 --recent-year 2026 --recent-limit 2

Requires the existing SEC contact configuration for network requests. Archive
URLs must come from the official index. Failed validations preserve raw ZIPs
and manifests; only accepted, non-test observations form the evidence proposal.
"""
from __future__ import annotations

import argparse
import json
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd

from ticker_afterlife import config, http
from ticker_afterlife.sources import ftd, ftd_collection


def atomic_bytes(path: Path, content: bytes) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_bytes(content)
    temporary.replace(path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-year", type=int, default=2004)
    parser.add_argument("--end-year", type=int, default=2006)
    parser.add_argument("--recent-year", type=int)
    parser.add_argument("--recent-limit", type=int, default=0)
    parser.add_argument("--archive-name", action="append", default=[],
                        help="additional exact ZIP basename from the official index; repeatable")
    parser.add_argument("--only-explicit", action="store_true", help="collect only the supplied archive basenames")
    parser.add_argument("--max-download-mb", type=float, default=80)
    parser.add_argument("--folder", type=Path, default=config.RAW / "continuation" / "2026-11-14-ftd")
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    if args.max_download_mb <= 0:
        parser.error("max-download-mb must be positive")
    if args.only_explicit and not args.archive_name:
        parser.error("only-explicit requires at least one archive-name")
    folder = args.folder
    folder.mkdir(parents=True, exist_ok=True)
    index = folder / "index.html"
    if not index.exists():
        if args.offline:
            parser.error("offline collection needs a cached official index.html")
        atomic_bytes(index, http.get(ftd.INDEX_URL, headers={"User-Agent": config.sec_user_agent()}, tries=2).content)
    urls = ftd.archive_links(index.read_text(encoding="utf-8-sig"), start_year=2004,
                             end_year=max(datetime.now(timezone.utc).year, args.end_year,
                                          args.recent_year or args.end_year))
    selected = ftd_collection.select_archives(urls, start_year=args.start_year, end_year=args.end_year,
                                              recent_year=args.recent_year, recent_limit=args.recent_limit)
    if args.only_explicit:
        selected = []
    for name in args.archive_name:
        matching = [url for url in urls if Path(urlparse(url).path).name == name]
        if len(matching) != 1:
            parser.error(f"explicit archive basename must match exactly one official index link: {name}")
        if matching[0] not in selected:
            selected.append(matching[0])
    if not selected:
        parser.error("no matching archives in the cached official index")
    downloads, archive_records, evidence_parts = 0, [], []
    for url in selected:
        name = Path(urlparse(url).path).name
        path = folder / name
        if not path.exists():
            if args.offline:
                archive_records.append({"source_url": url, "disposition": "offline_missing"})
                continue
            # The selected SEC ZIPs are small quarterly/half-monthly releases.
            # Leave space for a 16 MiB archive rather than knowingly exceed the
            # requested bounded total. Existing cached bytes do not redownload.
            if downloads + 16 * 1024 * 1024 > args.max_download_mb * 1024 * 1024:
                archive_records.append({"source_url": url, "disposition": "budget_skipped"})
                continue
            try:
                raw = http.get(url, headers={"User-Agent": config.sec_user_agent()}, tries=2, timeout=90).content
                downloads += len(raw)
                atomic_bytes(path, raw)
            except http.FetchError as exc:
                archive_records.append({"source_url": url, "disposition": "fetch_failed", "error": str(exc)})
                print(f"{name}: fetch failed", flush=True)
                continue
        sidecar = folder / f"{name}.json"
        prior = json.loads(sidecar.read_text(encoding="utf-8")) if sidecar.exists() else {}
        retrieved = prior.get("retrieved_at", ftd_collection.file_retrieval_time(path))
        try:
            frame, record = ftd_collection.inspect_archive(path.read_bytes(), source_url=url, retrieved_at=retrieved)
        except zipfile.BadZipFile:
            record = {"source_url": url, "disposition": "quarantined", "validation_error": "not a valid ZIP",
                      "sha256": ftd.sha256(path.read_bytes()), "bytes": path.stat().st_size}
            frame = None
        record["raw_file"] = path.name
        record["retrieval_time_basis"] = prior.get("retrieval_time_basis", "raw cache write time")
        history = list(prior.get("validation_history", []))
        if prior.get("disposition") and prior["disposition"] != record["disposition"]:
            history.append({k: prior[k] for k in ("disposition", "validation_error", "advertised_period") if k in prior})
        if history:
            record["validation_history"] = history
        atomic_bytes(sidecar, (json.dumps(record, indent=2) + "\n").encode("utf-8"))
        archive_records.append(record)
        if frame is not None:
            config.write_parquet_atomic(frame, folder / f"{name}.observations.parquet")
            evidence_parts.append(ftd_collection.compact_evidence(frame))
            print(f"{name}: accepted {len(frame):,} observations", flush=True)
        else:
            print(f"{name}: quarantined ({record['validation_error']})", flush=True)
    evidence = pd.concat(evidence_parts, ignore_index=True) if evidence_parts else pd.DataFrame(columns=ftd.EVIDENCE_COLS)
    config.write_parquet_atomic(evidence, folder / "ftd_evidence_proposal.parquet")
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "official_index_url": ftd.INDEX_URL, "index_sha256": ftd.sha256(index.read_bytes()),
        "index_cache_written_at": ftd_collection.file_retrieval_time(index),
        "selected_archives": len(selected), "accepted_archives": sum(r['disposition'] == 'accepted' for r in archive_records),
        "quarantined_archives": sum(r['disposition'] == 'quarantined' for r in archive_records),
        "downloaded_bytes_this_run": downloads, "raw_archive_bytes": sum(r.get('bytes', 0) for r in archive_records),
        "accepted_observations": sum(r.get('observations', 0) for r in archive_records),
        "evidence_spans": len(evidence), "tickers": int(evidence['ticker'].nunique()),
        "cusips": int(evidence['cusip'].nunique()),
        "first_date": evidence['first_date'].min() if not evidence.empty else None,
        "last_date": evidence['last_date'].max() if not evidence.empty else None,
        "archives": archive_records,
        "limitations": ["A bounded selection, not complete FTD history.",
                        "Sparse settlement observations do not establish interior continuity or listing boundaries.",
                        "Printed symbols can lag corporate actions and persist after share cancellation; they are not live/trading-security claims.",
                        "Settlement time differs from publication/knowledge time.",
                        "CUSIPs identify securities; no CIK is inferred.",
                        "Equity files include funds and other security types, not only common stocks.",
                        "Official publication does not guarantee accuracy; period-mismatched archives remain quarantined."],
    }
    atomic_bytes(folder / "collection_manifest.json", (json.dumps(summary, indent=2) + "\n").encode("utf-8"))
    print(json.dumps({k: summary[k] for k in ('accepted_archives', 'quarantined_archives', 'accepted_observations',
                                             'evidence_spans', 'tickers', 'cusips', 'first_date', 'last_date')}, indent=2))
    print("Staged evidence only; release unchanged.")


if __name__ == "__main__":
    main()
