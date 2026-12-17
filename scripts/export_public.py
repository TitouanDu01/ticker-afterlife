"""Copy the published release files to data/public/, without CUSIPs.

CUSIP identifiers are licensed by CUSIP Global Services (American Bankers Association), so
the files attached to a GitHub release drop every column or JSON key whose name contains
"cusip". The full files stay in data/release/ and in the internal state archive.
See DATA_TERMS.md.

    python scripts/export_public.py
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife import config  # noqa: E402

PUBLIC = config.ROOT / "data" / "public"
FILES = ["identity.parquet", "identity.csv.gz", "nyse_nasdaq_stocks.parquet", "nyse_nasdaq_stocks.csv.gz",
         "tickers.parquet", "events.parquet", "universe.parquet", "universe.csv.gz", "quality_report.json",
         "security_events.parquet", "security_episodes.parquet", "security_lifecycle.json",
         "symbol_gap_exclusions.parquet"]


def without_cusip(value):
    """JSON value with every key containing 'cusip' removed, at any depth."""
    if isinstance(value, dict):
        return {k: without_cusip(v) for k, v in value.items() if "cusip" not in k.lower()}
    if isinstance(value, list):
        return [without_cusip(v) for v in value]
    return value


def export(name: str, source: Path, target: Path) -> None:
    if name.endswith(".parquet"):
        frame = pd.read_parquet(source)
        config.write_parquet_atomic(frame[[c for c in frame.columns if "cusip" not in c.lower()]], target)
    elif name.endswith(".json"):
        target.write_text(json.dumps(without_cusip(json.loads(source.read_text(encoding="utf-8"))), indent=2),
                          encoding="utf-8")
    elif name.endswith(".csv.gz"):
        frame = pd.read_csv(source, dtype=str, keep_default_na=False)
        frame[[c for c in frame.columns if "cusip" not in c.lower()]].to_csv(target, index=False)
    else:
        shutil.copyfile(source, target)


def main() -> None:
    PUBLIC.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        source = config.OUT / name
        if not source.exists():
            raise FileNotFoundError(f"release file missing: {source}")
        export(name, source, PUBLIC / name)
    print(f"public release: {len(FILES)} files in {PUBLIC}")


if __name__ == "__main__":
    main()
