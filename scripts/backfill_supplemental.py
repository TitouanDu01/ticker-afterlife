"""Collect public equity inventories without manufacturing identity intervals.

    python scripts/backfill_supplemental.py --local-dir data/raw/supplemental
    python scripts/backfill_supplemental.py  # online; bounded HTTP retries
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd

from ticker_afterlife import config
from ticker_afterlife.sources import supplemental


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--local-dir", type=Path, help="Folder with kibot_{all,delisted}_extracted.txt and retrieval.json")
    args = ap.parse_args()
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    records, frames = [], []
    retrieved_at = now
    if args.local_dir:
        meta = json.loads((args.local_dir / "retrieval.json").read_text(encoding="utf-8"))
        retrieved_at = meta["retrieved_at"]
    for universe in ("all", "delisted"):
        if args.local_dir:
            path = args.local_dir / f"kibot_{universe}_extracted.txt"
            payload = path.read_bytes()
            text = payload.decode("utf-8-sig")
            transport = meta.get("transport", "local source text")
        else:
            from ticker_afterlife import http
            response = http.get(supplemental.KIBOT_URLS[universe], headers={"User-Agent": config.BROWSER_UA}, timeout=120)
            payload, text = response.content, response.text
            transport = "publisher HTTPS response bytes"
        f = supplemental.parse_kibot(text, universe=universe, retrieved_at=retrieved_at)
        if len(f) < 1000:
            raise RuntimeError("Kibot inventory unexpectedly small; existing release not replaced")
        frames.append(f)
        records.append({"source_url": supplemental.KIBOT_URLS[universe], "sha256": hashlib.sha256(payload).hexdigest(),
                        "bytes": len(payload), "equity_rows": len(f), "retrieved_at": retrieved_at, "transport": transport})
    inventory = pd.concat(frames, ignore_index=True).drop_duplicates()
    evidence = supplemental.inventory_evidence(inventory)
    config.write_parquet_atomic(inventory, config.OUT / "supplemental_inventory.parquet")
    config.write_parquet_atomic(evidence, config.OUT / "additional_listings.parquet")
    manifest = {"generated_at": now, "sources": records,
                "rows": len(inventory), "unique_tickers": int(inventory["ticker"].nunique()),
                "limitations": "Vendor inventory only; archive start is not listing date; delisted flag is unconfirmed; no CIK mapping inferred."}
    (config.OUT / "supplemental_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
