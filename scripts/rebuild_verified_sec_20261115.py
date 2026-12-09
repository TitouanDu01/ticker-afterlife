"""Integrate the verified partial SEC batch in an isolated, checked candidate.

Never treat the 542-lead sample as a complete SEC daily snapshot. Existing
benchmarks/models are preserved; rejected symbol claims remain quarantined.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife import build, config, quality, runs, start_constraints

STAGE = ROOT / "data/validation/verified_sec_integration_20261115"
BASE = STAGE / "baseline"
CANDIDATE = STAGE / "candidate/data"
VERIFIED = ROOT / "data/validation/sec_additions_20261115"
SOURCE = "sec_verified_additions"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def now():
    return datetime.now(timezone.utc).isoformat()


def prepare():
    if (STAGE / "prepared.json").exists() or CANDIDATE.exists():
        raise RuntimeError("Refuse to replace a prepared integration candidate")
    manifest = json.loads((STAGE / "baseline_manifest.json").read_text(encoding="utf-8"))
    for row in manifest["files"]:
        if sha(BASE / row["path"]) != row["sha256"]:
            raise RuntimeError("Archived baseline changed")
    transfer = json.loads((VERIFIED / "transfer_manifest.json").read_text(encoding="utf-8"))
    for row in transfer["files"]:
        path = VERIFIED / row["path"]
        if sha(path) != row["sha256"] or path.stat().st_size != row["bytes"]:
            raise RuntimeError("Transfer manifest bytes/hash mismatch")
    # Bind the transfer's own outputs independently of its upstream HTTP receipts.
    outputs = ["accepted_current_observations.csv", "verified_issuer_profiles.csv",
               "native_former_names.csv", "per542_audit.csv", "quarantined_leads.csv",
               "genuine_new_symbol_matrix.csv", "transfer_manifest.json", "accepted_primary_current.csv",
               "primary_symbol_observation_points.csv", "primary_adjudication_transfer.json"]
    primary_transfer = json.loads((VERIFIED / "primary_adjudication_transfer.json").read_text(encoding="utf-8"))
    for row in primary_transfer["files"]:
        if sha(VERIFIED / row["path"]) != row["sha256"]:
            raise RuntimeError("Primary adjudication transfer changed")
    inputs = {str((VERIFIED / name).relative_to(ROOT)).replace("\\", "/"): sha(VERIFIED / name) for name in outputs}
    for folder in ("release", "runs", "state", "reference"):
        shutil.copytree(BASE / "data" / folder, CANDIDATE / folder)
    accepted = pd.read_csv(VERIFIED / outputs[0], dtype=str, keep_default_na=False)
    primary_current = pd.read_csv(VERIFIED / "accepted_primary_current.csv", dtype=str, keep_default_na=False)
    primary_points = pd.read_csv(VERIFIED / "primary_symbol_observation_points.csv", dtype=str, keep_default_na=False)
    audit = pd.read_csv(VERIFIED / "per542_audit.csv", dtype=str, keep_default_na=False)
    if len(audit) != 542 or not audit.raw_ticker.is_unique:
        raise ValueError("Every fixed raw-symbol lead must retain exactly one audit outcome")
    if not set(accepted.raw_ticker).issubset(set(audit.loc[audit.verification_status.eq("accepted_current_association"), "raw_ticker"])):
        raise ValueError("Unaccepted symbol entered proposed ingestion")
    if len(primary_current) != primary_transfer["accepted_current_rows"] or len(primary_points) != primary_transfer["accepted_primary_observation_points"]:
        raise ValueError("Primary claim accounting differs")
    if "resolved_exchange" in accepted:
        accepted["exchange"] = accepted["resolved_exchange"]
    accepted = pd.concat([accepted, primary_current], ignore_index=True).fillna("")
    accepted["source"] = SOURCE
    observations = accepted.reindex(columns=runs.OBS_COLS).fillna("")
    dates = sorted(set(accepted.first_seen))
    if len(dates) != 1 or not accepted.first_seen.eq(accepted.last_seen).all():
        raise ValueError("This batch must remain actual single-day observations")
    day = dates[0]
    frame = runs.runs_from_snapshots(SOURCE, {day: observations})
    config.write_parquet_atomic(frame, CANDIDATE / "runs" / (SOURCE + ".parquet"))
    primary_runs = runs.runs_from_snapshots("sec_primary_additions", {
        date: part.reindex(columns=runs.OBS_COLS).fillna("") for date, part in primary_points.groupby("first_seen")})
    config.write_parquet_atomic(primary_runs, CANDIDATE / "runs/sec_primary_additions.parquet")
    state_path = CANDIDATE / "state/snapshots.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state[SOURCE] = {"dates": [day], "coverage_mode": "bounded_partial_native_profile_confirmations",
                     "full_daily_universe": False, "source_family": "sec"}
    state["sec_primary_additions"] = {"dates": sorted(set(primary_points.first_seen)),
        "coverage_mode": "partial_filing_symbol_observation_points_not_exchange_lifetimes", "full_daily_universe": False, "source_family": "sec"}
    dump(state_path, state)
    profiles_path = CANDIDATE / "release/sec_issuers.parquet"
    profiles = pd.read_parquet(profiles_path)
    profiles["cik"] = profiles.cik.astype(str).str.lstrip("0")
    additions = pd.read_csv(VERIFIED / "verified_issuer_profiles.csv", dtype=str, keep_default_na=False)
    previous = profiles.set_index("cik").to_dict("index")
    changed_profiles = 0
    for row in additions.to_dict("records"):
        cik = row["cik"]
        old = previous.get(cik, {})
        recent_first = row.get("first_covered_filing_date", "")
        recent_last = row.get("last_covered_filing_date", "")
        firsts = [str(x) for x in [old.get("first_filing"), recent_first] if pd.notna(x) and str(x)]
        lasts = [str(x) for x in [old.get("last_filing"), recent_last] if pd.notna(x) and str(x)]
        new = {"name": row["name"], "tickers": "|".join(json.loads(row["tickers_json"])),
               "exchanges": "|".join(x or "" for x in json.loads(row["exchanges_json"])),
               "sic": row["sic"], "entity_type": row["entity_type"], "state": row["state"],
               "first_filing": min(firsts) if firsts else None,
               "last_filing": max(lasts) if lasts else None}
        if new != old:
            changed_profiles += 1
        previous[cik] = new
    combined = pd.DataFrame([{"cik": cik, **values} for cik, values in previous.items()]).reindex(columns=profiles.columns)
    config.write_parquet_atomic(combined, profiles_path)
    history_path = CANDIDATE / "release/sec_name_history.parquet"
    history = pd.read_parquet(history_path)
    new_names = pd.read_csv(VERIFIED / "native_former_names.csv", dtype=str, keep_default_na=False)
    # Preserve the native former-name dates. They never become ticker-validity dates.
    rename = {"from_date": "from", "to_date": "to"}
    new_names = new_names.rename(columns=rename)
    for column in ("from", "to"):
        new_names[column] = pd.to_datetime(new_names[column], errors="raise", utc=True).dt.strftime("%Y-%m-%d").fillna("")
    combined_names = pd.concat([history.fillna(""), new_names.reindex(columns=history.columns)], ignore_index=True).drop_duplicates()
    config.write_parquet_atomic(combined_names, history_path)
    accepted.to_csv(CANDIDATE / "release/verified_current_observations.csv", index=False)
    accepted[[c for c in ["raw_ticker", "ticker", "cik", "observed_at_utc", "source_url", "source_sha256"] if c in accepted]].to_csv(
        CANDIDATE / "release/ticker_spelling_aliases.csv", index=False)
    primary_points.to_csv(CANDIDATE / "release/primary_symbol_observation_points.csv", index=False)
    quarantined = pd.read_csv(VERIFIED / "quarantined_leads.csv", dtype=str, keep_default_na=False)
    quarantined = quarantined[~quarantined.ticker.isin(set(primary_current.ticker))]
    quarantined.to_csv(
        CANDIDATE / "release/current_symbol_quarantine.csv", index=False)
    evidence_path = ROOT / "data/validation/history_coverage_primary_20261115/source_excerpts.json"
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    fb = evidence["excerpts"][0]
    if fb["stated_first_trading_date"] != "2012-05-18" or sha(evidence_path.parent / fb["source_file"]) != fb["source_sha256"]:
        raise ValueError("Facebook first-trading evidence changed")
    constraints = [{"ticker": "FB", "cik": "1326801", "date": "2012-05-18",
                    "constraint_kind": "primary_first_trading_day", "source_url": fb["SEC_canonical_URL"],
                    "evidence": "Issuer 2012 Form10-K Item5 p32: ClassA stock listed as FB since May18,2012; actual issuer-hosted PDF archived."}]
    # Only genuinely new accepted symbols receive a coverage floor. None is
    # presumed accepted just because it appeared in the initial current feed.
    known = set(pd.read_parquet(BASE / "data/release/identity.parquet", columns=["ticker"]).ticker)
    for row in accepted[~accepted.ticker.isin(known)].to_dict("records"):
        earlier = primary_points[(primary_points.ticker == row["ticker"]) & (primary_points.cik == row["cik"])].sort_values("first_seen")
        point = earlier.iloc[0].to_dict() if len(earlier) else row
        constraints.append({"ticker": row["ticker"], "cik": row["cik"], "date": point["first_seen"],
                            "constraint_kind": "primary_filing_observation_start" if len(earlier) else "current_observation_only", "source_url": point["source_url"],
                            "evidence": "Native issuer filing plus current directory support; first trading date remains unverified."})
    constraints = start_constraints.validate(pd.DataFrame(constraints)).drop_duplicates()
    constraints.to_csv(CANDIDATE / "reference" / start_constraints.REFERENCE, index=False)
    dump(STAGE / "prepared.json", {"at_utc": now(), "inputs": inputs,
         "lead_rows": len(audit), "accepted_current_rows": len(accepted), "quarantined_rows": len(quarantined),
         "accepted_by_profile": len(accepted) - len(primary_current), "accepted_by_primary_adjudication": len(primary_current),
         "primary_filing_observation_points": len(primary_points), "primary_runs": len(primary_runs),
         "partial_run_rows": len(frame), "profile_rows_before": len(profiles), "profile_rows_after": len(combined),
         "changed_or_new_profile_rows": changed_profiles, "former_name_rows_before": len(history),
         "former_name_rows_after": len(combined_names), "constraints": constraints.to_dict("records"),
         "source_family": "sec", "observation_day": day, "old_sec_daily_closed_or_modified": False})
    print((STAGE / "prepared.json").read_text(encoding="utf-8"), flush=True)


def candidate():
    os.environ.setdefault("TICKER_AFTERLIFE_PROGRESS", "1")
    if (STAGE / "candidate_completed.json").exists():
        raise RuntimeError("Refuse to rebuild an already completed candidate")
    for relative, expected in json.loads((STAGE / "prepared.json").read_text(encoding="utf-8"))["inputs"].items():
        if sha(ROOT / relative) != expected:
            raise RuntimeError("Verified transfer changed")
    config.OUT = CANDIDATE / "release"
    config.RUNS = CANDIDATE / "runs"
    config.STATE = CANDIDATE / "state"
    config.DATA = CANDIDATE
    config.EVENTS = BASE / "data/events"
    tables = build.build()
    report = quality.audit_tables(tables)
    quality.write_report(report, CANDIDATE / "release/quality_report.json", STAGE / "CANDIDATE_QUALITY.md")
    if not report["passed"]:
        raise RuntimeError("Candidate quality failed; production release untouched")
    build.write(tables)
    fb = tables["identity"].query("ticker == 'FB' and cik == '1326801'").sort_values("valid_from")
    if fb.empty or fb.iloc[0].valid_from != "2012-05-18":
        raise RuntimeError("Primary FB start correction did not survive candidate build")
    dump(STAGE / "candidate_completed.json", {"at_utc": now(), "quality_errors": report["errors"],
         "quality_warnings": report["warnings"], "identity_rows": len(tables["identity"]),
         "ticker_rows": len(tables["tickers"]), "FB_start": fb.iloc[0].valid_from,
         "outputs": {p.relative_to(CANDIDATE).as_posix(): sha(p) for p in CANDIDATE.rglob("*") if p.is_file()}})
    print("Candidate built and checked; production release untouched", flush=True)


def promote():
    if (STAGE / "promoted.json").exists():
        raise RuntimeError("Refuse to promote twice")
    completed = json.loads((STAGE / "candidate_completed.json").read_text(encoding="utf-8"))
    for rel, expected in completed["outputs"].items():
        if sha(CANDIDATE / rel) != expected:
            raise RuntimeError("Candidate output changed since checks")
    identity = pd.read_parquet(CANDIDATE / "release/identity.parquet")
    baseline_identity = pd.read_parquet(BASE / "data/release/identity.parquet", columns=["ticker"])
    expected_new = set(pd.read_csv(VERIFIED / "accepted_primary_current.csv", dtype=str).ticker)
    actual_new = set(identity.ticker) - set(baseline_identity.ticker)
    if actual_new != expected_new:
        raise RuntimeError("Unexpected new-symbol set; inspect before promotion")
    constraints = pd.read_csv(CANDIDATE / "reference" / start_constraints.REFERENCE, dtype=str)
    floor_checks = []
    for record in constraints.to_dict("records"):
        rows = identity[(identity.ticker == record["ticker"]) & (identity.cik == record["cik"])].sort_values("valid_from")
        if rows.empty or str(rows.iloc[0].valid_from) < record["date"] or str(rows.iloc[0].valid_from_min) < record["date"]:
            raise RuntimeError("An admitted ticker was backdated before its explicit evidence floor")
        if record["constraint_kind"] == "primary_first_trading_day" and rows.iloc[0].valid_from != record["date"]:
            raise RuntimeError("Primary first-trading date differs from the explicit reference")
        floor_checks.append({"ticker": record["ticker"], "date": record["date"], "valid_from": rows.iloc[0].valid_from,
                             "basis": rows.iloc[0].get("start_date_basis", "")})
    before = json.loads((STAGE / "baseline_manifest.json").read_text(encoding="utf-8"))["files"]
    reconciliation_path = STAGE / "event_snapshot_reconciliation.json"
    concurrent = json.loads(reconciliation_path.read_text(encoding="utf-8")) if reconciliation_path.exists() else None
    allowed_external = {}
    if concurrent:
        path = concurrent["live_raw_event_path"]
        if path != "data/events/change_pages.parquet" or concurrent["candidate_identity_changed"]:
            raise RuntimeError("Unsupported concurrent-update reconciliation")
        expected = concurrent["live_raw_event_sha256"]
        if sha(STAGE / "concurrent_event_update/change_pages.parquet") != expected:
            raise RuntimeError("Concurrent source archive changed")
        if not (STAGE / "event_snapshot_independent_review.json").exists():
            raise RuntimeError("Independent event-snapshot review is required before promotion")
        allowed_external[path] = expected
    # Fail rather than overwriting any concurrently updated production input.
    for row in before:
        expected = allowed_external.get(row["path"], row["sha256"])
        if sha(ROOT / row["path"]) != expected:
            raise RuntimeError("Production data changed after the integration baseline: " + row["path"])
    shared = STAGE / "runtime_shared_inputs.json"
    if shared.exists():
        for row in json.loads(shared.read_text(encoding="utf-8")):
            if sha(ROOT / row["path"]) != allowed_external.get(row["path"], row["sha256"]):
                raise RuntimeError("Shared reconstruction input changed during the build")
    protected = [r for r in before if r["path"].startswith("data/experiments/") or
                 (r["path"].startswith("data/release/") and Path(r["path"]).name.startswith("name_model"))]
    for row in protected:
        if sha(ROOT / row["path"]) != row["sha256"]:
            raise RuntimeError("Earlier experiment/model changed")
    for filename in ("sec_daily.parquet",):
        if sha(ROOT / "data/runs" / filename) != sha(BASE / "data/runs" / filename):
            raise RuntimeError("Original complete SEC daily source changed")
    changes = []
    for p in sorted(CANDIDATE.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(CANDIDATE)
        target = ROOT / "data" / rel
        new_hash = sha(p)
        old_hash = sha(target) if target.exists() else None
        if old_hash != new_hash:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, target)
            changes.append({"path": target.relative_to(ROOT).as_posix(), "before_sha256": old_hash, "after_sha256": new_hash})
    dump(STAGE / "promoted.json", {"at_utc": now(), "changes": changes,
         "earlier_model_experiment_files_checked": len(protected), "earlier_model_experiment_files_changed": 0,
         "original_sec_daily_run_unchanged": True, "accepted_partial_source": SOURCE,
         "new_symbols": sorted(actual_new), "start_floor_checks": floor_checks,
         "event_snapshot_reconciliation": concurrent})
    print("Promoted", len(changes), "checked files; earlier models and full SEC source preserved", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["prepare", "candidate", "promote"])
    {"prepare": prepare, "candidate": candidate, "promote": promote}[parser.parse_args().phase]()
