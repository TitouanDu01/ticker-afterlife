"""Report overlapping source attribution and evidence-link review priorities.

    python scripts/source_diagnostics.py
    python scripts/source_diagnostics.py --release-dir PATH --output-dir PATH
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd

from ticker_afterlife import config, source_diagnostics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release-dir", type=Path, default=config.OUT)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    frames, manifest = {}, {}
    def read_table(name):
        # Hash exactly the bytes parsed, even if another process replaces a
        # release file during this bounded read-only diagnostic.
        raw = (args.release_dir / f"{name}.parquet").read_bytes()
        frame = pd.read_parquet(io.BytesIO(raw))
        manifest[name] = {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw), "rows": len(frame)}
        return frame
    for name in ("identity", "historical_evidence", "events"):
        frames[name] = read_table(name)
    universe_path = args.release_dir / "universe.parquet"
    report = source_diagnostics.diagnose_sources(frames["identity"], frames["historical_evidence"], frames["events"],
        universe=read_table("universe") if universe_path.exists() else None)
    report["input_manifest"] = manifest
    source_diagnostics.write_diagnostics(report, args.output_dir or args.release_dir)
    print(json.dumps({"summary": report["summary"], "warnings": report["warnings"],
                      "top_review_priorities": report["acquisition_priorities"][:5]}, indent=2))


if __name__ == "__main__":
    main()
