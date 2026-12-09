"""Preserve later feed arrivals without silently expanding the audited release."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife import config, events
STAGE = ROOT / "data/validation/continuation_round2_20261115"

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    observed = STAGE / "event_policy_concurrent_observation/final_change_pages.parquet"
    raw = pd.read_parquet(observed).fillna("").astype(str)
    base = pd.read_parquet(STAGE / "baseline/data/events/change_pages.parquet").fillna("").astype(str)
    keys = [c for c in base if c != "event_type"]
    extra = raw.merge(base[keys], on=keys, how="left", indicator=True)
    extra = extra[extra._merge.eq("left_only")].drop(columns="_merge")
    released = pd.read_parquet(ROOT / "data/release/events.parquet").fillna("").astype(str)
    action = ["date", "old_ticker", "new_ticker"]
    audit = extra.merge(released[action].drop_duplicates().assign(exact_triple_already_released=True), on=action, how="left")
    audit["exact_triple_already_released"] = audit.exact_triple_already_released.fillna(False).astype(bool)
    audit["postfreeze_status"] = audit.exact_triple_already_released.map({True: "additional_route_for_existing_action_not_ingested", False: "new_claim_requires_primary_clock_verification_not_ingested"})
    unverified = audit[~audit.exact_triple_already_released]
    if len(audit) != 15 or len(unverified) != 4:
        raise RuntimeError("Later arrival set changed; keep this registration bounded")
    reference = ROOT / "data/reference/secondary_event_quarantine.csv"
    old = pd.read_csv(reference, dtype=str, keep_default_na=False)
    archive = STAGE / "event_policy_concurrent_observation/pre_postfreeze_quarantine_reference.csv"
    if archive.exists():
        raise RuntimeError("Never repeat this registration")
    shutil.copy2(reference, archive)
    updated = pd.concat([old, unverified.reindex(columns=old.columns)], ignore_index=True).fillna("").drop_duplicates()
    updated.to_csv(reference, index=False)
    # The four new keys do not occur in the frozen source stores; they cannot
    # alter the already released identity, action table or consumed experiment.
    config.DATA = ROOT / "data"
    config.EVENTS = STAGE / "candidate/data/events"
    replay = events.load_all().fillna("").astype(str)
    pd.testing.assert_frame_equal(released, replay)
    audit.to_csv(STAGE / "postfreeze_15_action_registry.csv", index=False)
    receipt = {"baseline_rows": len(base), "live_rows_observed": len(raw), "new_claims": len(audit),
        "additional_routes_for_released_triples": int(audit.exact_triple_already_released.sum()),
        "new_uncorroborated_action_claims": len(unverified), "new_rows_ingested_into_release": 0,
        "new_quarantine_keys": len(updated) - len(old), "prior_reference_sha256": sha(archive),
        "current_reference_sha256": sha(reference), "frozen_event_replay_still_exact": True,
        "preserved_observation_sha256": sha(observed),
        "meaning": "After the original158-row pending audit froze,15 later feed claims arrived:11 match existing released action triples and4 need primary effective-clock verification. All15 remain outside this release. Four precise keys are quarantined for future rebuilds; no new boundary is allowed solely from them."}
    (STAGE / "live_event_policy_reconciliation_final.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    contribution = {"question": "Did further feed arrivals appear after the immutable158-event audit and final release checks?",
        "action": "Compared the final preserved live snapshot with the frozen9895-row source, separating event-type policy rewrites from genuinely new claims. Compared new triples with the released event table and registered precise uncertainty keys for unmatched actions. Replayed all frozen event stores under the updated reference.",
        "outcome": receipt["meaning"] + " Frozen released events replay exactly; core database, ML models/scores and original audit input remain unchanged.",
        "status": "verified", "actor": "Codex / root final source observation", "event_date": "2026-11-15",
        "artifacts": ["data/validation/continuation_round2_20261115/postfreeze_15_action_registry.csv", "data/validation/continuation_round2_20261115/live_event_policy_reconciliation_final.json", "data/reference/secondary_event_quarantine.csv"],
        "limitations": ["The4 postfreeze action claims have no new primary effective-date adjudication in this release. An exact released triple for11 others is corroboration, not validation of the new route/parser.", "The158 original pending actions remain the fixed audited batch; later arrivals do not silently expand its evaluation or the consumed ML test."],
        "next_step": "Verify AMSUE/AMSU, ALEX.WI/ALEX, AGFL/GDFI andALNSD/AWEB from primary dated records in a separately frozen update before any new boundary ingestion."}
    (ROOT / "docs/research_contributions/postfreeze_final_feed_observation_20261115.json").write_text(json.dumps(contribution, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt))

if __name__ == "__main__": main()
