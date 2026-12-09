"""Parse bounded OCC underlying-equity transition memos into proposed evidence.

    python scripts/backfill_occ.py --memo 52179 --memo 52354
    python scripts/backfill_occ.py --manifest data/raw/continuation/occ/manifest.json

Outputs stay under data/raw/continuation/; no events/identity release is changed.
Manifest local text is explicitly attributed as extraction/excerpt, not PDF bytes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd

from ticker_afterlife import config
from ticker_afterlife.sources import occ


def atomic_bytes(path: Path, content: bytes) -> None:
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_bytes(content)
    os.replace(temp, path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--memo", action="append", default=[], help="explicit OCC memo number; max10 per run")
    parser.add_argument("--manifest", type=Path, help="local JSON list of attributed text inputs")
    args = parser.parse_args()
    if not args.memo and args.manifest is None:
        parser.error("specify explicit --memo IDs or --manifest")
    if len(args.memo) > 10:
        parser.error("bounded collector accepts at most10 explicit memo IDs per invocation")
    folder = config.RAW / "continuation" / "occ"
    folder.mkdir(parents=True, exist_ok=True)
    frames, sources = [], []
    if args.manifest:
        inputs = json.loads(args.manifest.read_text(encoding="utf-8"))
        if not isinstance(inputs, list) or len(inputs) > 100:
            parser.error("manifest must list at most100 attributed text inputs")
        for item in inputs:
            path = (args.manifest.parent / item["text_file"]).resolve()
            if not path.is_relative_to(args.manifest.parent.resolve()):
                raise ValueError("manifest text path must stay inside its folder")
            text = path.read_text(encoding="utf-8-sig")
            frame = occ.parse_memo(text, source_url=item["source_url"], retrieved_at=item["retrieved_at"],
                                   transport=item["transport"])
            frames.append(frame)
            sources.append({**item, "text_sha256": hashlib.sha256(text.encode('utf-8')).hexdigest(),
                            "text_bytes": len(text.encode('utf-8')), "parsed_records": len(frame)})
    for number in args.memo:
        content, text, frame = occ.fetch_memo(number)
        atomic_bytes(folder / f"{number}.pdf", content)
        atomic_bytes(folder / f"{number}.txt", text.encode('utf-8'))
        frames.append(frame)
        sources.append({"memo_number": str(number), "source_url": occ.memo_url(number),
                        "pdf_sha256": hashlib.sha256(content).hexdigest(), "pdf_bytes": len(content),
                        "text_sha256": frame.iloc[0].text_sha256, "parsed_records": len(frame),
                        "transport": "publisher PDF bytes and pypdf extraction"})
    facts = pd.concat(frames, ignore_index=True).drop_duplicates()
    config.write_parquet_atomic(facts, config.RAW / "continuation" / "occ_transitions.parquet")
    config.write_parquet_atomic(occ.transition_events(facts), config.RAW / "continuation" / "occ_events.parquet")
    config.write_parquet_atomic(occ.transition_evidence(facts), config.RAW / "continuation" / "occ_evidence.parquet")
    manifest = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "sources": sources,
                "transitions": len(facts), "publication_dates_preserved": True,
                "limitations": "Explicit underlying-stock changes only; no CIK guesses; OCC summaries can be corrected; not an exhaustive stock master."}
    atomic_bytes(folder / "collection_manifest.json", (json.dumps(manifest, indent=2) + '\n').encode('utf-8'))
    print(f"OCC proposed evidence: {len(facts)} explicit underlying-equity transitions; release unchanged")


if __name__ == "__main__":
    main()
