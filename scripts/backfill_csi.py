"""Collect public CSI NYSE/NASDAQ+OTC/AMEX inventory; never pin identity dates.

    python scripts/backfill_csi.py --local-dir data/raw/continuation/csi
    python scripts/backfill_csi.py

The complete requested three-roster collection must validate before release
evidence is replaced. Raw vendor dates remain attributed fields only.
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

from ticker_afterlife import config, http
from ticker_afterlife.sources import csi


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--local-dir", type=Path)
    ap.add_argument("--output", type=Path, default=config.OUT / "csi_evidence.parquet")
    args = ap.parse_args()
    frames, excluded, manifests = [], [], []
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for exchange, url in csi.URLS.items():
        if args.local_dir:
            path = args.local_dir / f"{exchange.lower()}_extracted.csv"
            payload = path.read_bytes()
            text = payload.decode("utf-8-sig")
            sidecar = args.local_dir / f"{exchange.lower()}_manifest.json"
            meta = json.loads(sidecar.read_text(encoding="utf-8")) if sidecar.exists() else {}
            stamp = meta.get("retrieved_at", datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).date().isoformat())
            transport = meta.get("transport", "local extracted source CSV; retrieval clock precision may be day")
        else:
            response = http.get(url, headers={"User-Agent": config.BROWSER_UA}, timeout=60, tries=2)
            payload, text, stamp, transport = response.content, response.text, now, "publisher HTTPS response"
        f, q = csi.parse_inventory(text, exchange=exchange, retrieved_at=stamp)
        if len(f) < 500:
            raise ValueError(f"CSI {exchange} roster unexpectedly small; prior evidence retained")
        frames.append(f)
        excluded.append(q)
        manifests.append({"source_url": url, "exchange_bucket": exchange, "retrieved_at": stamp,
                          "transport": transport, "sha256": hashlib.sha256(payload).hexdigest(),
                          "bytes": len(payload), "accepted_rows": len(f), "quarantined_rows": len(q)})
    evidence = pd.concat(frames, ignore_index=True).drop_duplicates()
    # A CSI number is vendor-local. Conflicting cross-roster claims must be
    # inspected rather than silently collapsed or promoted to a company ID.
    if evidence["vendor_id"].duplicated().any():
        raise ValueError("CSI number repeated across legacy rosters; review before publishing")
    quarantine = pd.concat(excluded, ignore_index=True)
    if not quarantine.empty:
        folder = config.RAW / "quarantine"
        folder.mkdir(parents=True, exist_ok=True)
        config.write_parquet_atomic(quarantine, folder / "csi_inventory.parquet")
    config.write_parquet_atomic(evidence, args.output)
    existing = pd.read_parquet(config.OUT / "universe.parquet", columns=["ticker"]) if (config.OUT / "universe.parquet").exists() else None
    report = {"generated_at": now, "sources": manifests, "rows": len(evidence),
              "unique_tickers": int(evidence["ticker"].nunique()), "unique_vendor_ids": int(evidence["vendor_id"].nunique()),
              "vendor_status_counts": evidence["vendor_status"].value_counts().to_dict(),
              "date_quality_flag_rows": int(evidence["vendor_date_quality_flags"].ne("").sum()),
              "new_symbols_versus_current_universe": int((~evidence["ticker"].isin(existing["ticker"])).groupby(evidence["ticker"]).any().sum()) if existing is not None else None,
              "limitations": "Undated vendor inventory only. CSI identifiers are vendor-local; raw series endpoints are not ticker-use, listing, or delisting dates. Inactive flags are unconfirmed."}
    manifest_path = args.output.with_suffix(".manifest.json")
    temporary = manifest_path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, manifest_path)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
