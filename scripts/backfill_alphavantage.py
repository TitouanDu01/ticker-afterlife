"""Optional listing inventory: python scripts/backfill_alphavantage.py --state both."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ticker_afterlife import http  # noqa: E402
from ticker_afterlife.sources import alphavantage  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect Alpha Vantage listing-status evidence (personal key required)")
    parser.add_argument("--state", choices=["both", "active", "delisted"], default="both")
    parser.add_argument("--date", help="Optional historical date YYYY-MM-DD, from 2010-01-01")
    args = parser.parse_args()
    try:
        frame = alphavantage.update_evidence(state=args.state, day=args.date)
    except (http.FetchError, RuntimeError, ValueError) as exc:
        parser.exit(1, f"Alpha Vantage collection failed: {exc}\n")
    print(f"Alpha Vantage: {len(frame):,} evidence records collected ({args.state}, {args.date or 'latest'})")


if __name__ == "__main__":
    main()
