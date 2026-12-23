"""Write the small table of hand-checked securities (data/reference/security_lifecycle.json)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ticker_afterlife import security  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", help="Explicit versioned security-lifecycle JSON")
    parser.add_argument("--output-dir", help="Default: data/release")
    args = parser.parse_args()
    ref = security.load_reference(args.reference)
    print(json.dumps(security.write_tables(args.output_dir, reference=ref), indent=2))


if __name__ == "__main__":
    main()
