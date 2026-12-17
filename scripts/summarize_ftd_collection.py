"""Verify staged FTD caches and combine accepted sparse evidence proposals.

python scripts/summarize_ftd_collection.py --folder data/raw/continuation/2026-11-14-ftd --folder data/raw/continuation/2026-11-14-ftd-stress

No release is changed. Raw ZIP hashes and per-archive provenance must match the
retained collection manifest. Observations remain in per-archive Parquet files.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd

from ticker_afterlife import config
from ticker_afterlife.sources import ftd, ftd_collection


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, action="append", required=True)
    parser.add_argument("--output-folder", type=Path)
    parser.add_argument("--publish-ftd-evidence", action="store_true",
                        help="after validation, merge compact evidence into data/release/ftd_evidence.parquet")
    args = parser.parse_args()
    output = args.output_folder or args.folder[0]
    output.mkdir(parents=True, exist_ok=True)
    evidence_parts, stress_parts, records = [], [], []
    seen_sources = set()
    observations, raw_bytes, explicit_tests = 0, 0, 0
    for folder in args.folder:
        manifest = json.loads((folder / "collection_manifest.json").read_text(encoding="utf-8"))
        for item in manifest["archives"]:
            if item.get("disposition") not in {"accepted", "quarantined"}:
                continue
            url = urlparse(item["source_url"])
            if (url.scheme != "https" or url.hostname not in {"www.sec.gov", "sec.gov"}
                    or url.username or url.password or item.get("source_authority") != "official_sec_download"):
                raise ValueError("staged publication requires attributed official SEC download provenance")
            raw_name = item["raw_file"]
            if Path(raw_name).name != raw_name:
                raise ValueError("archive filename must be a basename")
            path = folder / raw_name
            if ftd.sha256(path.read_bytes()) != item["sha256"]:
                raise ValueError(f"raw ZIP hash mismatch: {raw_name}")
            if item["source_url"] in seen_sources:
                raise ValueError("the same source archive must not be counted twice")
            seen_sources.add(item["source_url"])
            raw_bytes += item["bytes"]
            records.append({**item, "staging_folder": str(folder).replace("\\", "/")})
            if item["disposition"] != "accepted":
                continue
            frame = pd.read_parquet(folder / f"{raw_name}.observations.parquet")
            if len(frame) != item["observations"] or not frame["source_url"].eq(item["source_url"]).all():
                raise ValueError(f"observation provenance/count mismatch: {raw_name}")
            if not frame["date"].between(*ftd.archive_period(item["source_url"])).all():
                raise ValueError(f"date envelope mismatch: {raw_name}")
            observations += len(frame)
            explicit_tests += int(frame["explicit_test_security"].sum())
            evidence_parts.append(ftd_collection.compact_evidence(frame))
            stress_parts.append(frame[frame["ticker"].isin(["GOOG", "GOOGL", "HTZ", "HTZGQ", "HTZZ"])])
    evidence = pd.concat(evidence_parts, ignore_index=True)
    stress = pd.concat(stress_parts, ignore_index=True)
    config.write_parquet_atomic(evidence, output / "ftd_evidence_combined.parquet")
    config.write_parquet_atomic(stress, output / "ftd_stress_security_observations.parquet")
    diagnostic = (stress.groupby(["ticker", "cusip", "source_member"], sort=True)
                  .agg(first_report_date=("date", "min"), last_report_date=("date", "max"),
                       reported_dates=("date", "nunique")).reset_index())
    diagnostic.to_csv(output / "ftd_stress_security_summary.csv", index=False)
    ticker_cusips = evidence.groupby("ticker")["cusip"].nunique()
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "archives_verified_by_raw_sha256": len(records),
        "accepted_archives": sum(item["disposition"] == "accepted" for item in records),
        "quarantined_archives": sum(item["disposition"] == "quarantined" for item in records),
        "raw_zip_bytes": raw_bytes, "accepted_daily_observations": observations,
        "explicit_test_rows_excluded_from_evidence": explicit_tests,
        "evidence_spans": len(evidence), "tickers": int(evidence["ticker"].nunique()),
        "cusips": int(evidence["cusip"].nunique()), "source_families": 1,
        "tickers_with_multiple_observed_cusips": int(ticker_cusips.gt(1).sum()),
        "first_report_date": evidence["first_date"].min(), "last_report_date": evidence["last_date"].max(),
        "stress_observations": len(stress), "archives": records,
        "limitations": "A bounded official-source sample. Multiple archives are not independent confirmations. Report dates can lag corporate actions and share cancellation. No continuous listing, live-security status, issuer CIK, exact transition date or market completeness is inferred.",
    }
    universe = config.OUT / "universe.parquet"
    if universe.exists():
        baseline = pd.read_parquet(universe, columns=["ticker"])
        known = set(baseline["ticker"])
        novel = sorted(set(evidence["ticker"]) - known)
        summary["discovery_comparison"] = {
            "baseline_file": "data/release/universe.parquet", "baseline_sha256": ftd.sha256(universe.read_bytes()),
            "baseline_tickers": len(known), "previously_unseen_symbols": len(novel),
            "novel_symbols_are_not_new_companies": True,
        }
        (output / "new_evidenced_symbols.txt").write_text("\n".join(novel) + "\n", encoding="utf-8")
    (output / "combined_collection_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    if args.publish_ftd_evidence:
        target = config.OUT / "ftd_evidence.parquet"
        prior = pd.read_parquet(target) if target.exists() else evidence.iloc[:0].copy()
        accepted_urls = {item["source_url"] for item in records if item["disposition"] == "accepted"}
        if (not evidence["source"].eq("sec_ftd").all()
                or not evidence["source_url"].isin(accepted_urls).all()
                or evidence["cik"].fillna("").ne("").any()):
            raise ValueError("only accepted sparse SEC evidence without inferred CIKs can be published")
        merged = pd.concat([prior, evidence], ignore_index=True).drop_duplicates().reset_index(drop=True)
        config.write_parquet_atomic(merged, target)
        receipt = {"generated_at": summary["generated_at"], "prior_rows": len(prior),
                   "staged_rows": len(evidence), "release_rows": len(merged),
                   "added_rows": len(merged) - len(prior), "release_sha256": ftd.sha256(target.read_bytes()),
                   "accepted_source_urls": sorted(accepted_urls),
                   "scope": "compact settlement evidence only; issuer identity and benchmark tables unchanged"}
        receipt_path = config.OUT / "ftd_import_manifest.json"
        temporary = receipt_path.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        temporary.replace(receipt_path)
        print(f"Published {len(merged):,} compact FTD evidence rows ({receipt['added_rows']:,} added)")
    print(json.dumps({k: v for k, v in summary.items() if k not in {"archives", "limitations"}}, indent=2))
    print("Combined staging proposal ready." + (" Run build_release.py to rebuild historical evidence."
                                              if args.publish_ftd_evidence else " Release unchanged."))


if __name__ == "__main__":
    main()
