"""Rebuild data/release/ from the stored runs and events (no downloads)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ticker_afterlife import build, quality, config  # noqa: E402


if __name__ == "__main__":
    tables = build.build()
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
