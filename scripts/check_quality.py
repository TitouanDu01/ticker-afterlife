"""Check the built tables: no overlap, no impossible date, no missing key. Writes quality_report.json.

    python scripts/check_quality.py
    python scripts/check_quality.py --check-only
    python scripts/check_quality.py --release-dir /path/to/release --as-of 2026-11-12
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ticker_afterlife import config, quality  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release-dir", type=Path, default=config.OUT)
    parser.add_argument("--json", type=Path, help="Default: RELEASE_DIR/quality_report.json")
    parser.add_argument("--markdown", type=Path, default=config.ROOT / "docs" / "DATA_QUALITY.md")
    parser.add_argument("--as-of", help="Audit date, exactly YYYY-MM-DD")
    parser.add_argument("--check-only", action="store_true", help="Read and check without writing reports")
    args = parser.parse_args()
    report = quality.audit_release(args.release_dir, as_of=args.as_of)
    if not args.check_only:
        quality.write_report(report, args.json or args.release_dir / "quality_report.json", args.markdown)
    print(f"{'PASS' if report['passed'] else 'FAIL'}: {report['errors']} errors, {report['warnings']} warnings")
    for issue in report["issues"]:
        print(f"{issue['severity']}: {issue['table']}.{issue['code']}: {issue['count']}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
