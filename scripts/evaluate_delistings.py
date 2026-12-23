"""Compare the last day of each ticker with an outside list of 478 delistings (Quotelinks).

    python scripts/evaluate_delistings.py

The list is used only for this check, never to build the table. It covers large recent
companies, so the result is not an accuracy rate for the whole table.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd

from ticker_afterlife import config
from ticker_afterlife.sources import holdouts


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--reference", type=Path, default=config.DATA / "holdouts" / "quotelinks_delistings_extracted.csv")
    ap.add_argument("--adjudications", type=Path, default=config.DATA / "holdouts" / "primary_adjudications.csv")
    ap.add_argument("--identity", type=Path, default=config.OUT / "identity.parquet")
    ap.add_argument("--output-dir", type=Path, default=config.DATA / "validation")
    args = ap.parse_args()
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    reference = holdouts.parse_quotelinks(args.reference.read_text(encoding="utf-8-sig"), retrieved_at=stamp)
    adjudications = pd.read_csv(args.adjudications, dtype=str, keep_default_na=False) if args.adjudications.exists() else None
    result = holdouts.evaluate_delistings(pd.read_parquet(args.identity), reference, adjudications)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    config.write_parquet_atomic(result, args.output_dir / "quotelinks_boundary_diagnostics.parquet")
    csv_path = args.output_dir / "quotelinks_boundary_diagnostics.csv"
    tmp = csv_path.with_suffix(".csv.tmp")
    result.to_csv(tmp, index=False)
    os.replace(tmp, csv_path)
    report = {"generated_utc": stamp, "reference_rows": len(result),
              "status_counts": result.model_status_at_reference.value_counts().to_dict(),
              "boundary_relation_counts": result.boundary_relation.value_counts().to_dict(),
              "primary_adjudicated_rows": int(result.reference_verification.eq("primary_last_trade_adjudicated").sum()),
              "publisher_primary_date_conflicts": int(result.reference_date_conflict.sum()),
              "reference_file_url": holdouts.QUOTELINKS_CSV, "attribution_url": holdouts.QUOTELINKS_REPORT,
              "interpretation": "Selected recent large-company secondary source holdout, not unseen-issuer validation; no CIK truth and unlike date semantics. No population accuracy is estimated. Raw references and primary adjudications are not used in identity build, training, or boundary fitting."}
    p = args.output_dir / "quotelinks_boundary_summary.json"
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, p)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
