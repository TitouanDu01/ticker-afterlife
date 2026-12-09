"""Maintain the shared research record used by humans, Codex and Claude.

python scripts/log_research.py append --input docs/research_contributions/example.json
python scripts/log_research.py verify
python scripts/log_research.py render
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ticker_afterlife import research_log


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["append", "verify", "render"])
    parser.add_argument("--input", type=Path)
    parser.add_argument("--log", type=Path, default=ROOT / "docs" / "research_log.jsonl")
    parser.add_argument("--markdown", type=Path, default=ROOT / "docs" / "RESEARCH_JOURNAL.md")
    args = parser.parse_args()
    if args.action == "append":
        if args.input is None:
            parser.error("append requires --input")
        entries = json.loads(args.input.read_text(encoding="utf-8-sig"))
        entries = entries if isinstance(entries, list) else [entries]
        added = research_log.append_entries(args.log, entries)
        print(f"Appended {len(added)} research records")
    entries = research_log.read_entries(args.log)
    if args.action in {"append", "render"}:
        args.markdown.parent.mkdir(parents=True, exist_ok=True)
        temp = args.markdown.with_suffix(".md.tmp")
        temp.write_text(research_log.render(entries), encoding="utf-8")
        os.replace(temp, args.markdown)
    print(f"Verified {len(entries)} linked records")


if __name__ == "__main__":
    main()
