"""Reconstruct and promote the second bounded primary-source audit, in isolation."""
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
from ticker_afterlife import build, config, events, quality, runs, start_constraints

STAGE = ROOT / "data/validation/continuation_round2_20261115"
BASE = STAGE / "baseline"
CAND = STAGE / "candidate/data"
Q = ROOT / "data/validation/quarantine_round2_20261115"
E = ROOT / "data/validation/pending_events_round2_20261115"

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def dump(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

def now():
    return datetime.now(timezone.utc).isoformat()

def csv(p):
    return pd.read_csv(p, dtype=str, keep_default_na=False)

def prepare():
    if CAND.exists():
        raise RuntimeError("Never replace a prepared candidate")
    baseline = json.loads((STAGE / "baseline_manifest.json").read_text(encoding="utf-8"))
    for row in baseline["files"]:
        if sha(BASE / row["path"]) != row["sha256"]:
            raise RuntimeError("Archived input changed: " + row["path"])
    paths = [Q / x for x in ["per42_audit.csv", "accepted_current_observations.csv", "primary_symbol_observation_points.csv", "unresolved_leads.csv", "dated_listing_observations.csv", "primary_listing_actions.csv"]]
    paths += [E / x for x in ["event_registry.csv", "accepted_primary_event_transfer.csv", "narrow_history_constraints.json"]]
    paths += [STAGE / "pending_events_at_start.csv"]
    inputs = {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}
    for folder in ["release", "runs", "state", "reference", "events", "raw"]:
        source = BASE / "data" / folder
        if source.exists():
            shutil.copytree(source, CAND / folder)
    accepted, points, unresolved = [csv(Q / x) for x in ["accepted_current_observations.csv", "primary_symbol_observation_points.csv", "unresolved_leads.csv"]]
    if len(csv(Q / "per42_audit.csv")) != 42 or len(accepted) != 39 or len(unresolved) != 3:
        raise RuntimeError("Incomplete fixed42 audit")
    if set(accepted.ticker) & set(unresolved.ticker):
        raise RuntimeError("An unresolved symbol was accepted")
    state = json.loads((CAND / "state/snapshots.json").read_text(encoding="utf-8"))
    for source, frame in [("sec_verified_round2", accepted), ("sec_primary_round2", points)]:
        snapshots = {day: part.reindex(columns=runs.OBS_COLS).fillna("") for day, part in frame.groupby("first_seen")}
        config.write_parquet_atomic(runs.runs_from_snapshots(source, snapshots), CAND / "runs" / (source + ".parquet"))
        state[source] = {"dates": sorted(snapshots), "source_family": "sec", "full_daily_universe": False,
                         "coverage_mode": "bounded_primary_observations_not_complete_listing_lifetimes"}
    dump(CAND / "state/snapshots.json", state)
    for filename, addition in [("verified_current_observations.csv", accepted), ("primary_symbol_observation_points.csv", points)]:
        path = CAND / "release" / filename
        prior = csv(path)
        pd.concat([prior, addition], ignore_index=True).fillna("").drop_duplicates().to_csv(path, index=False)
    unresolved.to_csv(CAND / "release/current_symbol_quarantine.csv", index=False)
    for name in ["per42_audit.csv", "dated_listing_observations.csv", "primary_listing_actions.csv"]:
        shutil.copy2(Q / name, CAND / "release" / ("round2_" + name))
    for name in ["event_registry.csv", "accepted_primary_event_transfer.csv"]:
        shutil.copy2(E / name, CAND / "release" / ("round2_" + name))
    aliases = CAND / "release/ticker_spelling_aliases.csv"
    pd.concat([csv(aliases), accepted.reindex(columns=["raw_ticker", "ticker", "cik", "observed_at_utc", "source_url", "source_sha256"])], ignore_index=True).fillna("").drop_duplicates().to_csv(aliases, index=False)
    pending = csv(STAGE / "pending_events_at_start.csv")
    if len(pending) != 158 or len(csv(E / "event_registry.csv")) != 158:
        raise RuntimeError("Pending event audit no longer matches frozen158")
    blocked = pending[pending.reason.str.contains("eoddata", case=False)]
    blocked[events.EVENT_COLS].to_csv(CAND / "reference/secondary_event_quarantine.csv", index=False)
    primary = csv(E / "accepted_primary_event_transfer.csv")
    for row in primary.to_dict("records"):
        if sha(ROOT / row["source_path"]) != row["source_sha256"]:
            raise RuntimeError("Primary action bytes changed")
    config.write_parquet_atomic(primary[events.EVENT_COLS], CAND / "events/primary_historical_round2.parquet")
    # Do not rewrite issuer/name profiles: the 39 associations concern already
    # acquired native profiles. Keeping identical bytes also preserves caches.
    known = set(pd.read_parquet(BASE / "data/release/identity.parquet", columns=["ticker"]).ticker)
    constraints = csv(CAND / "reference" / start_constraints.REFERENCE)
    additions = []
    for row in accepted[~accepted.ticker.isin(known)].to_dict("records"):
        earlier = points[(points.ticker == row["ticker"]) & (points.cik == row["cik"])].sort_values("first_seen")
        p = earlier.iloc[0].to_dict() if len(earlier) else row
        additions.append({"ticker": row["ticker"], "cik": row["cik"], "date": p["first_seen"],
            "constraint_kind": "primary_filing_observation_start" if len(earlier) else "current_observation_only",
            "source_url": p["source_url"], "evidence": "Isolated primary symbol observation; first execution remains unverified. Future announced listing is not execution."})
    start_constraints.validate(pd.concat([constraints, pd.DataFrame(additions)], ignore_index=True)).to_csv(CAND / "reference" / start_constraints.REFERENCE, index=False)
    fiche = pd.read_parquet(CAND / "release/sec_fiche_symbols.parquet")
    rejected = fiche.loc[~fiche.index.isin(build.usable_fiche_rows(fiche).index)].copy()
    rejected["quarantine_reason"] = "OCR fiscal-year/SIC metadata is not an issuer name; raw extract retained unchanged"
    rejected.to_csv(CAND / "release/fiche_extraction_quarantine.csv", index=False)
    dump(STAGE / "prepared.json", {"at_utc": now(), "inputs": inputs, "accepted_current": len(accepted),
        "unresolved": len(unresolved), "primary_points": len(points), "pending_events_audited": len(pending),
        "secondary_EOD_claims_quarantined": len(blocked), "primary_actions": len(primary),
        "new_symbols": sorted(set(accepted.ticker) - known), "fiche_metadata_rows_quarantined": len(rejected),
        "candidate_sources": {p.relative_to(CAND).as_posix(): sha(p) for folder in ["events", "raw", "runs", "reference"] for p in (CAND / folder).rglob("*") if p.is_file()}})
    print("Prepared fixed-input candidate", flush=True)

def candidate():
    if (STAGE / "candidate_completed.json").exists():
        raise RuntimeError("Candidate already completed")
    prepared = json.loads((STAGE / "prepared.json").read_text(encoding="utf-8"))
    for relative, expected in prepared["inputs"].items():
        if sha(ROOT / relative) != expected:
            raise RuntimeError("Transfer changed: " + relative)
    for relative, expected in prepared["candidate_sources"].items():
        if sha(CAND / relative) != expected:
            raise RuntimeError("Candidate input changed: " + relative)
    for attr, folder in [("OUT", "release"), ("RUNS", "runs"), ("STATE", "state"), ("EVENTS", "events"), ("RAW", "raw")]:
        setattr(config, attr, CAND / folder)
    config.DATA = CAND
    os.environ["TICKER_AFTERLIFE_PROGRESS"] = "1"
    tables = build.build()
    report = quality.audit_tables(tables)
    quality.write_report(report, CAND / "release/quality_report.json", STAGE / "CANDIDATE_QUALITY.md")
    if not report["passed"]:
        raise RuntimeError("Candidate quality failed; production untouched")
    build.write(tables)
    identity = tables["identity"]
    before = pd.read_parquet(BASE / "data/release/identity.parquet")
    if set(identity.ticker) - set(before.ticker) != set(prepared["new_symbols"]):
        raise RuntimeError("Unexpected new ticker set")
    if identity.issuer_name.fillna("").str.match(r"^Fiscal Year Ends:", case=False).any():
        raise RuntimeError("Metadata header survived into identity")
    floors = []
    for r in csv(CAND / "reference" / start_constraints.REFERENCE).to_dict("records"):
        own = identity[(identity.ticker == r["ticker"]) & (identity.cik == r["cik"])].sort_values("valid_from")
        if own.empty or own.iloc[0].valid_from < r["date"] or own.iloc[0].valid_from_min < r["date"]:
            raise RuntimeError("Coverage floor violated: " + r["ticker"])
        floors.append({"ticker": r["ticker"], "start": own.iloc[0].valid_from, "floor": r["date"]})
    dump(STAGE / "candidate_completed.json", {"at_utc": now(), "identity_rows": len(identity),
        "symbols": identity.ticker.nunique(), "quality_errors": report["errors"], "quality_warnings": report["warnings"],
        "floor_checks": floors, "outputs": {p.relative_to(CAND).as_posix(): sha(p) for p in CAND.rglob("*") if p.is_file()}})
    print("Candidate quality and identity guard pass", flush=True)

def amend_primary_floors():
    """Reviewed pre-build correction; preserve the original preparation receipt."""
    archive = STAGE / "prepared_before_primary_transition_floors.json"
    if archive.exists() or (STAGE / "candidate_completed.json").exists():
        raise RuntimeError("Never amend twice or after a completed candidate")
    receipt = STAGE / "prepared.json"
    prepared = json.loads(receipt.read_text(encoding="utf-8"))
    source = E / "narrow_history_constraints.json"
    if sha(source) != prepared["inputs"][source.relative_to(ROOT).as_posix()]:
        raise RuntimeError("Primary constraint transfer changed")
    records = json.loads(source.read_text(encoding="utf-8"))
    primary = csv(E / "accepted_primary_event_transfer.csv")
    constraints = csv(CAND / "reference" / start_constraints.REFERENCE)
    additions, observations = [], []
    for r in records:
        exact = primary[(primary.new_ticker == r["ticker"]) & (primary.cik == r["cik"]) & (primary.date == r["start_date"])]
        if len(exact) != 1 or exact.iloc[0].source_sha256 != r["source_sha256"]:
            raise RuntimeError("Unbound primary transition")
        action = exact.iloc[0]
        additions.append({"ticker": r["ticker"], "cik": r["cik"], "date": r["start_date"],
            "constraint_kind": "primary_symbol_transition", "source_url": r["source_url"],
            "evidence": "Named filer explicitly reports this ticker transition effective on this date; announcement, board adoption and filing clocks differ."})
        observations.append({"ticker": r["ticker"], "cik": r["cik"], "name": action.new_name,
            "exchange": "", "sec_type": "CS", "figi": "", "first_seen": r["start_date"], "last_seen": r["start_date"],
            "date_basis": "primary_explicit_symbol_transition", "source_url": r["source_url"], "source_sha256": r["source_sha256"]})
    combined = start_constraints.validate(pd.concat([constraints, pd.DataFrame(additions)], ignore_index=True))
    shutil.copy2(receipt, archive)
    combined.to_csv(CAND / "reference" / start_constraints.REFERENCE, index=False)
    obs = pd.DataFrame(observations)
    obs.to_csv(CAND / "release/round2_primary_transition_observations.csv", index=False)
    path = CAND / "runs/sec_primary_round2.parquet"
    more = runs.runs_from_snapshots("sec_primary_round2", {d: g.reindex(columns=runs.OBS_COLS) for d, g in obs.groupby("first_seen")})
    config.write_parquet_atomic(pd.concat([pd.read_parquet(path), more], ignore_index=True), path)
    statepath = CAND / "state/snapshots.json"
    state = json.loads(statepath.read_text(encoding="utf-8"))
    state["sec_primary_round2"]["dates"] = sorted(set(state["sec_primary_round2"]["dates"]) | set(obs.first_seen))
    dump(statepath, state)
    prepared.update(primary_transition_observations=len(obs), amended_at_utc=now(),
        amendment_reason="Independent review found early current-symbol back-projection; exact primary transition floors and two action observations added before reconstruction")
    prepared["candidate_sources"] = {p.relative_to(CAND).as_posix(): sha(p) for folder in ["events", "raw", "runs", "reference"] for p in (CAND / folder).rglob("*") if p.is_file()}
    dump(receipt, prepared)
    print("Added two primary transition floors and observations before reconstruction", flush=True)

def promote():
    if (STAGE / "promoted.json").exists():
        raise RuntimeError("Already promoted")
    completed = json.loads((STAGE / "candidate_completed.json").read_text(encoding="utf-8"))
    baseline = json.loads((STAGE / "baseline_manifest.json").read_text(encoding="utf-8"))["files"]
    old = {r["path"]: r["sha256"] for r in baseline}
    protected = [r for r in baseline if r["path"].startswith("data/experiments/") or Path(r["path"]).name.startswith("name_model")]
    for r in protected:
        if sha(ROOT / r["path"]) != r["sha256"]:
            raise RuntimeError("Consumed experiment/model changed: " + r["path"])
    changes = []
    for rel, expected in completed["outputs"].items():
        source = CAND / rel
        if sha(source) != expected:
            raise RuntimeError("Candidate changed: " + rel)
        # Existing raw event stores are independently updated. They were read
        # from the frozen candidate and must never be overwritten by promotion.
        if rel.startswith("raw/") or (rel.startswith("events/") and rel != "events/primary_historical_round2.parquet"):
            continue
        target = ROOT / "data" / rel
        current = sha(target) if target.exists() else None
        if current == expected:
            continue
        rootrel = target.relative_to(ROOT).as_posix()
        if current != old.get(rootrel):
            raise RuntimeError("Concurrent target change: " + rootrel)
        changes.append((source, target, current, expected))
    # All guards are checked before the first production write.
    for source, target, _, _ in changes:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    dump(STAGE / "promoted.json", {"at_utc": now(), "protected_old_files": len(protected),
        "old_files_changed": 0, "raw_stores_overwritten": False,
        "changes": [{"path": t.relative_to(ROOT).as_posix(), "before_sha256": a, "after_sha256": b} for _, t, a, b in changes]})
    print("Promoted", len(changes), "guarded outputs", flush=True)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("phase", choices=["prepare", "amend-primary-floors", "candidate", "promote"])
    {"prepare": prepare, "amend-primary-floors": amend_primary_floors, "candidate": candidate, "promote": promote}[p.parse_args().phase]()
