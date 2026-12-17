"""Rebuild data/release/ from the stored runs and events (no downloads)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ticker_afterlife import build, quality, config  # noqa: E402


def apply_reviewed_venue_clock(tables):
    """Reapply the bounded six-pair native-clock policy on future rebuilds."""
    import json
    import resolve_latest_venue_ambiguity_20261115 as venue_review
    contract_path = venue_review.STAGE / "venue_contract.json"
    if not contract_path.exists():
        return tables
    contract = json.loads(contract_path.read_text(encoding="utf-8"))
    if contract["code_sha256"] != venue_review.sha(Path(venue_review.__file__)):
        raise RuntimeError("Registered venue-clock policy code changed; review before rebuilding")
    fingerprints = venue_review.fingerprints(config.DATA)
    matches = {key: fingerprints[key] == contract["input_fingerprints"][key] for key in venue_review.PAIRS}
    tables["identity"], changed, skipped = venue_review.restate_frame(tables["identity"], contract["decisions"], matches)
    print(f"Native venue-clock policy: {len(changed)} reviewed pairs; {len(skipped)} changed-input pairs await new review")
    return tables

if __name__ == "__main__":
    tables = apply_reviewed_venue_clock(build.build())
    report = quality.audit_tables(tables)
    if not report["passed"]:
        candidate = config.RAW / "quarantine" / "release_candidate"
        candidate.mkdir(parents=True, exist_ok=True)
        for name, frame in tables.items():
            config.write_parquet_atomic(frame, candidate / f"{name}.parquet")
        quality.write_report(report, candidate / "quality_report.json")
        for issue in report["issues"]:
            if issue["severity"] == "error":
                print(f"{issue['table']}.{issue['code']}: {issue['count']}; {issue.get('examples', [])}")
        raise RuntimeError(f"Release invariant checks failed ({report['errors']} errors); prior release retained")
    build.write(tables)
    t = tables["tickers"]
    print(f"identity rows {len(tables['identity'])}, tickers {len(t)}, reused {int(t['reused'].sum())}, "
          f"cik changed {int(t['cik_changed'].sum())}, events {len(tables['events'])}")
