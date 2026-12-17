"""Verify staged public references and preservation without fitting any model."""
from __future__ import annotations

import hashlib
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "data/holdouts/external_security_masters/2026-11-15"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guard-root", type=Path, default=ROOT,
                        help="Original workspace, or archived baseline after an authorized integration")
    args = parser.parse_args()
    guard_root = args.guard_root.resolve()
    errors, checks = [], {}
    guarded = json.loads((STAGE / "preservation_before.json").read_text())
    changed = [p for p, h in guarded.items() if not (guard_root / p).exists() or digest(guard_root / p) != h]
    checks["preservation_guard_root"] = str(guard_root)
    checks["guarded_release_experiment_run_files"] = len(guarded)
    checks["changed_guarded_files"] = changed
    errors.extend("changed guarded file: " + p for p in changed)
    receipts = 0
    for folder in sorted(p for p in STAGE.iterdir() if p.is_dir()):
        manifest = folder / "collection_manifest.json"
        if not manifest.exists():
            errors.append("missing source manifest: " + folder.name)
            continue
        obj = json.loads(manifest.read_text(encoding="utf-8-sig"))
        entries = obj if isinstance(obj, list) else obj.get("requests", obj.get("entries", obj.get("files", [])))
        for entry in entries:
            if not isinstance(entry, dict) or not entry.get("sha256"):
                continue
            name = entry.get("path") or entry.get("local_path") or entry.get("filename")
            if not name:
                errors.append("receipt has no path: " + folder.name)
                continue
            name = name.replace("\\", "/")
            if folder.name == "adanos":
                target = folder / "snapshot" / name
            elif name.startswith("data/"):
                target = ROOT / name
            else:
                target = folder / name
            if not target.exists() or digest(target) != entry["sha256"]:
                errors.append("receipt mismatch: " + str(target.relative_to(ROOT)))
            elif entry.get("bytes") is not None and target.stat().st_size != entry["bytes"]:
                errors.append("byte length mismatch: " + str(target.relative_to(ROOT)))
            receipts += 1
    checks["source_receipt_hashes_checked"] = receipts
    local = STAGE / "sec_openfigi_massive"
    protocol = json.loads((local / "protocol.json").read_text())
    if digest(ROOT / protocol["input_path"]) != protocol["input_sha256"]:
        errors.append("SEC sampling input hash mismatch")
    if digest(local / "openfigi_selection.csv") != protocol["selection_sha256"]:
        errors.append("OpenFIGI fixed query selection changed")
    queries = pd.read_csv(local / "openfigi_selection.csv", keep_default_na=False)
    outcomes = pd.read_csv(local / "openfigi_query_outcomes.csv", keep_default_na=False)
    mappings = pd.read_csv(local / "openfigi_mapping_observations.csv", keep_default_na=False)
    if len(queries) != 200 or len(outcomes) != 200 or outcomes.query_ticker.duplicated().any():
        errors.append("OpenFIGI query accounting failed")
    if set(queries.ticker) != set(outcomes.query_ticker):
        errors.append("OpenFIGI outcome/query membership differs")
    if int(outcomes.n_records.sum()) != len(mappings):
        errors.append("OpenFIGI flattened row count differs from raw outcomes")
    if not set(mappings.query_ticker).issubset(set(queries.ticker)):
        errors.append("Unrequested OpenFIGI ticker found")
    checks["OpenFIGI_queries"] = len(queries)
    checks["OpenFIGI_mapping_rows"] = len(mappings)
    checks["OpenFIGI_multi_result_queries"] = int((outcomes.n_records > 1).sum())
    sec = pd.read_csv(local / "sec_listing_observations.csv", dtype=str, keep_default_na=False)
    if not sec.cik.str.fullmatch("[0-9]+").all():
        errors.append("SEC CIKs must remain explicit numeric strings")
    checks["SEC_listing_rows"] = len(sec)
    files = sorted(p for p in STAGE.rglob("*") if p.is_file() and p.name not in {
        "all_files_inventory.json", "validation.json"})
    inventory = [{"path": p.relative_to(STAGE).as_posix(), "bytes": p.stat().st_size,
                  "sha256": digest(p)} for p in files]
    (STAGE / "all_files_inventory.json").write_text(json.dumps(inventory, indent=2) + "\n", encoding="utf-8")
    result = {"recorded_at_utc": datetime.now(timezone.utc).isoformat(),
              "status": "PASS" if not errors else "FAIL", "checks": checks,
              "errors": errors, "inventory_files": len(inventory),
              "inventory_bytes": sum(r["bytes"] for r in inventory),
              "scope": "Staging/receipt/preservation checks only; no temporal identity truth, legal license certification or ML scoring"}
    (STAGE / "validation.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
