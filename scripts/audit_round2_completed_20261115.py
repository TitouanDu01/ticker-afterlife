"""Independent read-only comparison of completed timeline and unit restatement.

Writes only its review receipt outside the candidate. No model/scoring calls.
"""
from __future__ import annotations

from datetime import datetime, timezone
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife import build, config, events, quality, scope

STAGE = ROOT / "data/validation/continuation_round2_20261115"
CAND = STAGE / "candidate/data"
FIRST = STAGE / "candidate_before_unit_corrections"
UNIT = ROOT / "data/validation/unit_classification_round2_20261115"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def csv(p):
    return pd.read_csv(p, dtype=str, keep_default_na=False)


def same(a, b):
    try:
        pd.testing.assert_frame_equal(a, b)
        return True
    except AssertionError:
        return False


def main():
    completed_path = STAGE / "candidate_completed.json"
    completed = json.loads(completed_path.read_text(encoding="utf-8"))
    completed_sha = sha(completed_path)
    restatement_path = STAGE / "unit_metadata_restatement.json"
    if completed.get("metadata_restatement_sha256") != sha(restatement_path):
        raise ValueError("Completed candidate is not bound to the unit restatement")
    prepared = json.loads((STAGE / "prepared.json").read_text(encoding="utf-8"))
    capture = json.loads((STAGE / "executed_code_inputs_after_unit_amendment.json").read_text(encoding="utf-8"))
    checks = {}
    detail = {}
    checks["all_completed_output_hashes_match"] = all(sha(CAND / p) == h for p, h in completed["outputs"].items())
    first_completed = json.loads((FIRST / "candidate_completed.json").read_text(encoding="utf-8"))
    checks["first_timeline_candidate_preserved_against_receipt"] = all(sha(FIRST / "data" / p) == h for p, h in first_completed["outputs"].items())
    checks["original_prepared_and_code_receipts_preserved"] = (FIRST / "prepared.json").exists() and (FIRST / "executed_code_inputs.json").exists()
    checks["current_code_and_preparation_bound"] = capture["prepared_sha256"] == sha(STAGE / "prepared.json") and all(sha(ROOT / r["path"]) == r["sha256"] for r in capture["files"])
    checks["all_frozen_transfer_inputs_match"] = all(sha(ROOT / p) == h for p, h in prepared["inputs"].items())
    checks["all_current_candidate_source_hashes_match"] = all(sha(CAND / p) == h for p, h in prepared["candidate_sources"].items())
    baseline = json.loads((STAGE / "baseline_manifest.json").read_text(encoding="utf-8"))["files"]
    protected = [r for r in baseline if r["path"].startswith("data/experiments/") or Path(r["path"]).name.startswith("name_model")]
    checks["all_old_experiments_and_models_unchanged"] = all(sha(ROOT / r["path"]) == r["sha256"] for r in protected)
    checks["all_archived_baseline_inputs_unchanged"] = all(sha(STAGE / "baseline" / r["path"]) == r["sha256"] for r in baseline)
    identity = pd.read_parquet(CAND / "release/identity.parquet")
    old_identity = pd.read_parquet(FIRST / "data/release/identity.parquet")
    base_identity = pd.read_parquet(STAGE / "baseline/data/release/identity.parquet")
    checks["expected_new_symbols_only"] = set(identity.ticker) - set(base_identity.ticker) == set(prepared["new_symbols"])
    checks["no_baseline_symbols_removed"] = not (set(base_identity.ticker) - set(identity.ticker))
    checks["all_identity_fields_except_two_metadata_columns_equal"] = same(old_identity.drop(columns=["sec_type", "security_class"]), identity.drop(columns=["sec_type", "security_class"]))
    checks["identity_column_order_unchanged"] = old_identity.columns.tolist() == identity.columns.tolist()
    corrections = csv(UNIT / "primarydatedcorrections.csv")
    expected_keys = set(corrections[["ticker", "cik"]].itertuples(index=False, name=None))
    changed = identity.sec_type.ne(old_identity.sec_type)
    checks["only45_named_identity_type_cells_changed"] = int(changed.sum()) == 45 and set(identity.loc[changed, ["ticker", "cik"]].itertuples(index=False, name=None)) == expected_keys
    checks["all45_current_identity_types_are_UNIT"] = identity.loc[changed, "sec_type"].eq("UNIT").all() and identity.loc[changed, "security_class"].eq("unit").all()
    checks["unchanged_identity_types_outside45"] = identity.loc[~changed, "sec_type"].equals(old_identity.loc[~changed, "sec_type"]) and identity.loc[~changed, "security_class"].equals(old_identity.loc[~changed, "security_class"])
    for label, rel in [("run", "runs/sec_verified_additions.parquet"), ("current_export", "release/verified_current_observations.csv")]:
        before = pd.read_parquet(FIRST / "data" / rel) if rel.endswith("parquet") else csv(FIRST / "data" / rel)
        after = pd.read_parquet(CAND / rel) if rel.endswith("parquet") else csv(CAND / rel)
        diff = after.sec_type.ne(before.sec_type)
        checks[label + "_only45_type_cells_changed"] = same(before.drop(columns="sec_type"), after.drop(columns="sec_type")) and int(diff.sum()) == 45 and set(after.loc[diff, ["ticker", "cik"]].itertuples(index=False, name=None)) == expected_keys and after.loc[diff, "sec_type"].eq("UNIT").all()
    unaffected = ["tickers", "events", "historical_evidence", "quarantined_source_claims", "vendor_cik_check", "security_events", "security_episodes", "symbol_gap_exclusions", "nyse_nasdaq_stocks"]
    checks["all_other_derived_table_bytes_unchanged"] = all(sha(CAND / "release" / (name + ".parquet")) == sha(FIRST / "data/release" / (name + ".parquet")) for name in unaffected if (CAND / "release" / (name + ".parquet")).exists())
    checks["scope_values_and_core_stock_membership_unchanged"] = identity.scope.equals(old_identity.scope) and same(identity[identity.scope.eq(scope.CORE_SCOPE)], old_identity[old_identity.scope.eq(scope.CORE_SCOPE)])
    core = pd.read_parquet(CAND / "release/nyse_nasdaq_stocks.parquet")
    checks["core_stock_export_matches_final_identity"] = same(core, identity[identity.scope.eq(scope.CORE_SCOPE)].reset_index(drop=True))
    exported = pd.read_csv(CAND / "release/identity.csv.gz", dtype=str, keep_default_na=False)
    expected_csv = identity.fillna("").astype(str)
    checks["identity_CSV_regenerated_from_final_metadata"] = exported.equals(expected_csv)
    accepted = csv(ROOT / "data/validation/quarantine_round2_20261115/accepted_current_observations.csv")
    type_mismatches = []
    for r in accepted.to_dict("records"):
        own = identity[identity.ticker.eq(r["ticker"]) & identity.cik.eq(r["cik"])].sort_values("valid_from")
        if own.empty or own.iloc[-1].sec_type != r["sec_type"]:
            type_mismatches.append({"ticker": r["ticker"], "cik": r["cik"], "expected": r["sec_type"], "actual": "missing" if own.empty else own.iloc[-1].sec_type})
    checks["all39_accepted_latest_types_match_primary_transfer"] = not type_mismatches
    glld = identity[identity.ticker.eq("GLLD") & identity.cik.eq("927971")]
    checks["GLLD_is_debt_outside_common_stock_scope"] = not glld.empty and glld.sec_type.eq("NOTE").all() and glld.security_class.eq("debt").all() and glld.scope.eq("other_security").all()
    floors = csv(CAND / "reference/ticker_start_constraints.csv")
    floor_results = []
    for r in floors.to_dict("records"):
        own = identity[identity.ticker.eq(r["ticker"]) & identity.cik.eq(r["cik"])].sort_values("valid_from")
        ok = not own.empty and own.iloc[0].valid_from >= r["date"] and own.iloc[0].valid_from_min >= r["date"]
        if r["constraint_kind"] == "primary_symbol_transition":
            ok = ok and own.iloc[0].valid_from == r["date"] and own.iloc[0].valid_from_min == r["date"]
        floor_results.append({"ticker": r["ticker"], "cik": r["cik"], "date": r["date"], "kind": r["constraint_kind"], "passes": bool(ok), "actual": None if own.empty else own.iloc[0].valid_from})
    checks["all12_start_floors_pass_including_exact_primary_transitions"] = len(floors) == 12 and all(r["passes"] for r in floor_results)
    checks["metadata_header_not_an_identity_name"] = not identity.issuer_name.fillna("").str.match(r"^\s*Fiscal\s+Year\s+Ends\s*:", case=False).any()
    config.DATA = CAND
    config.EVENTS = CAND / "events"
    normalized = events.load_all()
    saved_events = pd.read_parquet(CAND / "release/events.parquet")
    checks["released_events_equal_normalization_of_frozen_stores"] = same(saved_events, normalized)
    raw = pd.read_parquet(CAND / "events/change_pages.parquet").fillna("")
    checks["original_raw_event_bytes_preserved"] = sha(CAND / "events/change_pages.parquet") == sha(STAGE / "baseline/data/events/change_pages.parquet")
    reconciliation_path = STAGE / "live_event_policy_reconciliation.json"
    reconciliation = json.loads(reconciliation_path.read_text(encoding="utf-8"))
    preserved_live_path = STAGE / "event_policy_concurrent_observation/change_pages.parquet"
    preserved_live = pd.read_parquet(preserved_live_path).reindex(columns=events.EVENT_COLS).fillna("").astype(str)
    expected_live = raw.reindex(columns=events.EVENT_COLS).fillna("").astype(str).copy()
    live_sa = expected_live.reason.eq("archived page cdx_stockanalysis") & expected_live.event_type.eq("symbol_change")
    expected_live.loc[live_sa, "event_type"] = "symbol_change_unconfirmed"
    checks["preserved_concurrent_live_policy_rewrite_exactly2044_type_cells"] = (
        sha(preserved_live_path) == reconciliation["current_sha256"] and
        sha(CAND / "events/change_pages.parquet") == reconciliation["baseline_sha256"] and
        len(preserved_live) == len(raw) == 9895 and int(live_sa.sum()) == 2044 and
        Counter(preserved_live.itertuples(index=False, name=None)) == Counter(expected_live.itertuples(index=False, name=None)))
    detail["concurrent_live_event_reconciliation"] = {"receipt_sha256": sha(reconciliation_path),
        "archived_live_sha256": sha(preserved_live_path), "candidate_uses_archived_original": True,
        "live_source_sha256_observed_during_review": sha(ROOT / "data/events/change_pages.parquet"),
        "meaning": "A preserved live2044-cell policy rewrite has no new/removed claim keys. Candidate keeps original frozen raw bytes; promotion skips the live store. Later live changes are outside this candidate scope."}
    conformed = events.conform(raw, "change_pages")
    sa = conformed.reason.eq("archived page cdx_stockanalysis")
    quarantine = csv(CAND / "reference/secondary_event_quarantine.csv")
    keycols = ["date", "old_ticker", "new_ticker", "reason"]
    blocked_keys = set(quarantine[keycols].itertuples(index=False, name=None))
    eod = conformed[keycols].apply(tuple, axis=1).isin(blocked_keys)
    checks["all2044_SA_and_exact58_pending_EOD_unconfirmed"] = int(sa.sum()) == 2044 and int(eod.sum()) == 58 and conformed.loc[sa | eod, "event_type"].eq("symbol_change_unconfirmed").all()
    checks["unconfirmed_rows_produce_no_boundary_index"] = not build._event_index(conformed[sa | eod])[0]
    tables = {name: pd.read_parquet(CAND / "release" / (name + ".parquet")) for name in quality.TABLES + quality.OPTIONAL_TABLES if (CAND / "release" / (name + ".parquet")).exists()}
    q = quality.audit_tables(tables)
    checks["independent_final_quality_passes_zero_errors"] = q["passed"] and q["errors"] == 0 and completed["quality_errors"] == 0
    checks["completed_and_preparation_still_unchanged_at_review_end"] = sha(completed_path) == completed_sha and capture["prepared_sha256"] == sha(STAGE / "prepared.json")
    detail.update(identity_rows=len(identity), symbols=identity.ticker.nunique(), event_rows=len(saved_events), stock_rows=len(core), latest_type_mismatches=type_mismatches, floors=floor_results, quality_errors=q["errors"], quality_warnings=q["warnings"], old_experiment_model_files=len(protected), unit_metadata_change_pairs=45)
    result = {"recorded_at_utc": datetime.now(timezone.utc).isoformat(), "passed": all(checks.values()), "checks": {k: bool(v) for k, v in checks.items()},
              "candidate_completed_sha256": completed_sha, "prepared_sha256": sha(STAGE / "prepared.json"), "metadata_restatement_sha256": sha(restatement_path),
              "original_timeline_completed_sha256": sha(FIRST / "candidate_completed.json"), "review_code_sha256": sha(Path(__file__)),
              "promotion_wrapper_sha256": sha(ROOT / "scripts/promote_reviewed_round2_20261115.py"), "details": detail,
              "limitations": ["This audit verifies frozen-source consistency and a narrow metadata-only equivalence, not complete historical accuracy or investor-time availability.",
                              "Latest class/venue metadata is not a historical security-type or listing-venue timeline.",
                              "Original model/experiment files were hashed for integrity; no model fit, prediction or saved ML score interpretation occurred.",
                              "The original reconstruction and its postbuild metadata restatement are separate archived stages; no second timeline reconstruction is claimed."]}
    output = STAGE / "independent_completed_candidate_review.json"
    if output.exists():
        raise ValueError("Never overwrite a completed-candidate independent receipt")
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({"passed": result["passed"], "checks": result["checks"], "details": {k: v for k, v in detail.items() if k not in {"floors"}}}))
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
