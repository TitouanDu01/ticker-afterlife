"""List every ticker seen in any source, with or without a known company.

    python scripts/build_universe.py        (after scripts/build_release.py)

The list is wider than the ticker history: some of these tickers have no dates and no company.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife import config, inventory  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release-dir", type=Path, default=config.OUT)
    parser.add_argument("--runs-dir", type=Path, default=config.RUNS)
    parser.add_argument("--output-dir", type=Path, help="Defaults to --release-dir")
    args = parser.parse_args()
    frame = inventory.build_universe(pd.read_parquet(args.release_dir / "identity.parquet"),
                                     pd.read_parquet(args.release_dir / "historical_evidence.parquet"),
                                     inventory.load_observations(args.runs_dir))
    inventory.write_universe(frame, args.output_dir or args.release_dir)
    print(f"Discovery universe: {len(frame):,} tickers; "
          f"{int(frame['has_resolved_identity'].sum()):,} with identity periods; "
          f"{int((~frame['has_resolved_identity']).sum()):,} evidence-only; "
          f"{int(frame['vendor_delisted_unconfirmed'].sum()):,} unconfirmed vendor-delisted flags")


if __name__ == "__main__":
    main()
