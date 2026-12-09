"""Restate45 uniquely latest unit labels after the isolated timeline build.

This bounded metadata correction cannot change issuer votes or date segments.
It verifies that every other identity field and all stock membership stay equal.
"""
import hashlib
import json
from pathlib import Path
import shutil
import sys
from datetime import datetime, timezone
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife import config, quality, scope
STAGE = ROOT / "data/validation/continuation_round2_20261115"
CAND = STAGE / "candidate/data"
UNIT = ROOT / "data/validation/unit_classification_round2_20261115"

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p, x): p.write_text(json.dumps(x, indent=2) + "\n", encoding="utf-8")

def main():
    archive = STAGE / "candidate_before_unit_corrections"
    if archive.exists():
        raise RuntimeError("Never amend twice")
    if not (STAGE / "candidate_completed.json").exists():
        raise RuntimeError("First candidate must finish before amendment")
    audit = json.loads((UNIT / "independent_unit_audit.json").read_text(encoding="utf-8"))
    if not audit["passed"] or not all(audit["checks"].values()):
        raise RuntimeError("Unit source audit incomplete")
    for rel, expected in audit["input_hashes"].items():
        if sha(ROOT / rel) != expected:
            raise RuntimeError("Unit evidence changed")
    path = UNIT / "primarydatedcorrections.csv"
    corrections = pd.read_csv(path, dtype=str, keep_default_na=False)
    if len(corrections) != 45 or set(corrections.corrected_sec_type) != {"UNIT"}:
        raise RuntimeError("Unexpected unit correction set")
    runpath = CAND / "runs/sec_verified_additions.parquet"
    runs = pd.read_parquet(runpath)
    currentpath = CAND / "release/verified_current_observations.csv"
    current = pd.read_csv(currentpath, dtype=str, keep_default_na=False)
    for r in corrections.to_dict("records"):
        for frame in [runs, current]:
            mask = (frame.source == r["source"]) & (frame.ticker == r["ticker"]) & (frame.cik == r["cik"]) & (frame.first_seen == r["first_seen"]) & (frame.last_seen == r["last_seen"])
            if mask.sum() != 1 or frame.loc[mask, "sec_type"].iloc[0] != r["old_sec_type"]:
                raise RuntimeError("Unit correction target is not exact")
            frame.loc[mask, "sec_type"] = "UNIT"
    identity_path = CAND / "release/identity.parquet"
    identity = pd.read_parquet(identity_path)
    original = identity.copy(deep=True)
    changed_pairs = set()
    for r in corrections.to_dict("records"):
        mask = (identity.ticker == r["ticker"]) & (identity.cik == r["cik"])
        if mask.sum() != 1 or identity.loc[mask, "sec_type"].iloc[0] != r["old_sec_type"]:
            raise RuntimeError("Unexpected latest identity type; stop for review")
        identity.loc[mask, "sec_type"] = "UNIT"
        changed_pairs.add((r["ticker"], r["cik"]))
    identity = scope.annotate(identity)
    unchanged_columns = [c for c in original if c not in {"sec_type", "security_class"}]
    pd.testing.assert_frame_equal(original[unchanged_columns], identity[unchanged_columns])
    if not original.scope.equals(identity.scope):
        raise RuntimeError("Stock membership changed")
    columns_changed = [c for c in original if not original[c].equals(identity[c])]
    if set(columns_changed) != {"sec_type", "security_class"}:
        raise RuntimeError("Unexpected identity fields changed")
    tables = {name: pd.read_parquet(CAND / "release" / (name + ".parquet")) for name in ["tickers", "events", "historical_evidence", "quarantined_source_claims", "vendor_cik_check", "security_events", "security_episodes", "symbol_gap_exclusions"] if (CAND / "release" / (name + ".parquet")).exists()}
    untouched = {name: sha(CAND / "release" / (name + ".parquet")) for name in tables}
    tables["identity"] = identity
    config.DATA = CAND
    config.OUT, config.STATE, config.RUNS, config.EVENTS, config.RAW = [CAND / f for f in ["release", "state", "runs", "events", "raw"]]
    audit_result = quality.audit_tables(tables)
    if not audit_result["passed"]:
        raise RuntimeError("Restated metadata quality fails")
    archive.mkdir()
    shutil.copytree(CAND, archive / "data")
    for name in ["prepared.json", "candidate_completed.json", "executed_code_inputs.json", "independent_review.json"]:
        shutil.copy2(STAGE / name, archive / name)
    config.write_parquet_atomic(runs, runpath)
    current.to_csv(currentpath, index=False)
    config.write_parquet_atomic(identity, identity_path)
    identity.to_csv(CAND / "release/identity.csv.gz", index=False, compression="gzip")
    quality.write_report(audit_result, CAND / "release/quality_report.json", STAGE / "CANDIDATE_QUALITY.md")
    shutil.copy2(path, CAND / "release/round2_unit_type_corrections.csv")
    prepared = json.loads((STAGE / "prepared.json").read_text(encoding="utf-8"))
    prepared["inputs"][path.relative_to(ROOT).as_posix()] = sha(path)
    prepared["inputs"][(UNIT / "independent_unit_audit.json").relative_to(ROOT).as_posix()] = sha(UNIT / "independent_unit_audit.json")
    prepared.update(unit_classification_corrections=len(corrections), unit_amended_at_utc=datetime.now(timezone.utc).isoformat())
    prepared["candidate_sources"] = {p.relative_to(CAND).as_posix(): sha(p) for folder in ["events", "raw", "runs", "reference"] for p in (CAND / folder).rglob("*") if p.is_file()}
    dump(STAGE / "prepared.json", prepared)
    capture = json.loads((STAGE / "executed_code_inputs.json").read_text(encoding="utf-8"))
    for r in capture["files"]:
        if sha(ROOT / r["path"]) != r["sha256"]:
            raise RuntimeError("Reconstruction code changed")
    capture.update(captured_at_utc=datetime.now(timezone.utc).isoformat(),
        capture_timing="Post-build metadata-only restatement; original timeline reconstruction remains archived and unchanged except two metadata fields. No second timeline build claimed.",
        prepared_sha256=sha(STAGE / "prepared.json"))
    own = Path(__file__).resolve()
    capture["files"].append({"path": own.relative_to(ROOT).as_posix(), "sha256": sha(own), "bytes": own.stat().st_size})
    dump(STAGE / "executed_code_inputs_after_unit_amendment.json", capture)
    if any(sha(CAND / "release" / (name + ".parquet")) != expected for name, expected in untouched.items()):
        raise RuntimeError("An unrelated derived table changed")
    receipt = {"at_utc": datetime.now(timezone.utc).isoformat(), "rows": len(corrections),
        "code_sha256": sha(own), "changed_identity_columns": columns_changed,
        "changed_pairs": sorted(changed_pairs), "all_other_identity_columns_equal": True,
        "row_order_keys_owners_dates_votes_confidence_unchanged": True, "stock_scope_membership_unchanged": True,
        "other_derived_table_bytes_unchanged": True, "second_timeline_rebuild": False,
        "proof": "Independent native source audit establishes45 unique latest metadata winners; each already has a CIK and both old/new types are non-funds. sec_type does not enter voting, date segments or summary fields."}
    dump(STAGE / "unit_metadata_restatement.json", receipt)
    completed = json.loads((archive / "candidate_completed.json").read_text(encoding="utf-8"))
    completed.update(at_utc=datetime.now(timezone.utc).isoformat(),
        timeline_reconstruction_at_utc=completed["at_utc"],
        metadata_restatement_sha256=sha(STAGE / "unit_metadata_restatement.json"),
        quality_errors=audit_result["errors"], quality_warnings=audit_result["warnings"],
        outputs={p.relative_to(CAND).as_posix(): sha(p) for p in CAND.rglob("*") if p.is_file()})
    dump(STAGE / "candidate_completed.json", completed)
    print("45 audited current unit labels restated; timeline/other fields unchanged; candidate quality passes")

if __name__ == "__main__": main()
