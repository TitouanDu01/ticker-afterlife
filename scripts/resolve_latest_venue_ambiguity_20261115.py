"""Six-pair venue metadata restatement using original observation clocks.

Synthetic ownership-envelope endpoints never choose a venue. Every application
is guarded by original claim-row, reference and code fingerprints; changed
inputs are skipped for a new review. This does not establish exchange history.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife import build, config, quality, scope

STAGE = ROOT / "data/validation/latest_venue_round2_20261115"
SOURCE_STAGE = ROOT / "data/validation/continuation_round2_20261115"
PAIRS = {"AAII": "1013243", "HOFF": "1051431", "MCEL": "1114872",
         "NVIV": "1292519", "UCBH": "1061580", "DMPI": "1498382"}
ALLOWED = {"exchange", "exchange_group", "scope"}
PROXY_SOURCES = build.UNDATED_SOURCES | build.YEAR_SOURCES | {"edgar_fts", "nasdaq_com"}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def records_hash(frame):
    return canonical_hash(sorted(frame.fillna("").astype(str).to_dict("records"), key=lambda r: json.dumps(r, sort_keys=True)))


def dump(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")


def source_rows(data):
    parts = []
    for p in sorted((data / "runs").glob("*.parquet")):
        f = pd.read_parquet(p).fillna("").astype(str)
        f = f[f.ticker.isin(PAIRS)].copy()
        if len(f):
            f["source"] = p.stem
            parts.append(f)
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["ticker", "source"])


def fingerprints(data, native=None):
    native = source_rows(data) if native is None else native
    files = ["release/sec_issuers.parquet", "release/sec_name_history.parquet",
             "reference/verified_issuer_transitions.csv", "reference/security_lifecycle.json"]
    context = {p: sha(data / p) if (data / p).exists() else None for p in files}
    code = {p: sha(ROOT / "src/ticker_afterlife" / p) for p in ["build.py", "matching.py", "observed.py", "runs.py"]}
    return {ticker: canonical_hash({"claims": records_hash(native[native.ticker.eq(ticker)]), "context": context, "code": code}) for ticker in PAIRS}


def select_latest(candidates):
    """Return only an observed clock; equal latest conflicting groups abstain."""
    if not candidates:
        return {"selected_exchange": "", "selected_group": "", "native_last_seen": "", "selection_status": "no_eligible_original_clock"}
    last = max(r["native_last_seen"] for r in candidates)
    at_last = [r for r in candidates if r["native_last_seen"] == last]
    groups = {r["exchange_group"] for r in at_last}
    if len(groups) != 1:
        return {"selected_exchange": "", "selected_group": "", "native_last_seen": last, "selection_status": "equal_original_date_conflicting_venues"}
    group = next(iter(groups))
    return {"selected_exchange": group, "selected_group": group, "native_last_seen": last, "selection_status": "latest_original_observation_clock"}


def prepare(data):
    STAGE.mkdir(parents=True, exist_ok=True)
    contract_path = STAGE / "venue_contract.json"
    if contract_path.exists():
        raise RuntimeError("Never replace a registered venue contract")
    trace_path = SOURCE_STAGE / "scope_six_effective_claims.csv"
    trace = pd.read_csv(trace_path, dtype=str, keep_default_na=False)
    native = source_rows(data)
    candidates = []
    for r in native.to_dict("records"):
        if r["source"] not in build.CIK_SOURCES or r["source"] in PROXY_SOURCES or not r.get("exchange"):
            continue
        owner = PAIRS[r["ticker"]]
        effective = trace[trace.ticker.eq(r["ticker"]) & trace.issuer.eq(owner) & trace.source.eq(r["source"])]
        # Keep ownership context from the actual pipeline, including relabelled
        # vendor CIKs. Never infer owner from a bare ticker or a current lookup.
        same_row = effective[effective.raw_claim_cik.eq(r.get("cik", "")) & effective.name.eq(r.get("name", "")) & effective.figi.eq(r.get("figi", ""))]
        observed_last = r["last_seen"]
        same_row = same_row[(same_row.first_seen <= observed_last) & (same_row.last_seen >= observed_last)]
        group = scope.exchange_group(r["exchange"])
        if same_row.empty or not group or group == "other":
            continue
        candidates.append({"ticker": r["ticker"], "cik": owner, "source": r["source"],
            "raw_claim_cik": r.get("cik", ""), "issuer_link_basis": "compiled_name_linked_RegSHO_CIK" if r["source"] == "regsho" else "effective_pipeline_owner_context_not_immutable_security_truth",
            "native_first_seen": r["first_seen"], "native_last_seen": observed_last,
            "exchange_raw": r["exchange"], "exchange_group": group, "source_name": r.get("name", ""),
            "raw_row_sha256": canonical_hash(r), "effective_coverage_end_not_venue_clock": "|".join(sorted(set(same_row.last_seen))),
            "clock_semantics": "original_threshold_list_observation_span" if r["source"] == "regsho" else "original_retrospective_vendor_or_directory_snapshot_asof_span",
            "not_investor_time_availability": True})
    candidate_frame = pd.DataFrame(candidates).sort_values(["ticker", "native_last_seen", "source"])
    candidate_frame.to_csv(STAGE / "all_native_candidates.csv", index=False)
    baseline = pd.read_parquet(SOURCE_STAGE / "baseline/data/release/identity.parquet")
    identity = pd.read_parquet(data / "release/identity.parquet")
    fp = fingerprints(data, native)
    decisions = []
    for ticker, cik in PAIRS.items():
        own = identity[identity.ticker.eq(ticker) & identity.cik.eq(cik)]
        prior = baseline[baseline.ticker.eq(ticker) & baseline.cik.eq(cik)]
        if len(own) != 1 or len(prior) != 1:
            raise ValueError("A registered pair is not a unique identity period")
        selected = select_latest([r for r in candidates if r["ticker"] == ticker and r["cik"] == cik])
        decisions.append({"ticker": ticker, "cik": cik, "prior_exchange": prior.iloc[0].exchange,
            "current_before_exchange": own.iloc[0].exchange, **selected, "input_fingerprint": fp[ticker],
            "alternatives": "|".join(sorted({r["exchange_group"] for r in candidates if r["ticker"] == ticker})),
            "claim": "latest observed metadata; not a primary listing/transfer history or native CIK proof"})
    pd.DataFrame(decisions).to_csv(STAGE / "venue_decisions.csv", index=False)
    contract = {"registered_at_utc": datetime.now(timezone.utc).isoformat(), "pairs": PAIRS,
        "decisions": decisions, "input_fingerprints": fp, "ownership_trace_sha256": sha(trace_path),
        "candidate_observations_sha256": sha(STAGE / "all_native_candidates.csv"), "code_sha256": sha(Path(__file__)),
        "policy": "Venue-only: latest original observation span endpoint among rows attributed by the frozen effective-owner trace; never use synthetically widened end. Same-date distinct venue groups abstain. Changed native rows/reference/code fingerprints skip for explicit new review."}
    dump(contract_path, contract)
    print(json.dumps(decisions))


def restate_frame(identity, decisions, matching):
    out = identity.copy(deep=True)
    changed = []
    skipped = []
    for r in decisions:
        key = (r["ticker"], r["cik"])
        own = out.ticker.eq(key[0]) & out.cik.eq(key[1])
        if not matching.get(r["ticker"], False) or own.sum() != 1:
            skipped.append({"ticker": key[0], "cik": key[1], "status": "fresh_input_or_owner_context_requires_review"})
            continue
        current = out.loc[own, "exchange"].iloc[0]
        if current not in {r["prior_exchange"], r["current_before_exchange"], r["selected_exchange"]}:
            skipped.append({"ticker": key[0], "cik": key[1], "status": "unreviewed_existing_venue_requires_review"})
            continue
        out.loc[own, "exchange"] = r["selected_exchange"]
        changed.append({**r, "exchange_immediately_before": current})
    out = scope.annotate(out)
    pd.testing.assert_frame_equal(identity.drop(columns=list(ALLOWED)), out.drop(columns=list(ALLOWED)))
    return out, changed, skipped


def apply(data, dry_run=False):
    contract_path = STAGE / "venue_contract.json"
    contract = json.loads(contract_path.read_text(encoding="utf-8"))
    if contract["code_sha256"] != sha(Path(__file__)):
        raise RuntimeError("Registered postprocessor code changed")
    current_fp = fingerprints(data)
    matches = {t: current_fp[t] == contract["input_fingerprints"][t] for t in PAIRS}
    identity = pd.read_parquet(data / "release/identity.parquet")
    updated, changed, skipped = restate_frame(identity, contract["decisions"], matches)
    now = datetime.now(timezone.utc)
    receipt_name = "dry_run_receipt.json" if dry_run else "followup_restatement.json"
    receipt_path = STAGE / receipt_name
    if receipt_path.exists():
        raise RuntimeError("Never overwrite a venue restatement receipt")
    paths = ["release/identity.parquet", "release/identity.csv.gz", "release/nyse_nasdaq_stocks.parquet", "release/nyse_nasdaq_stocks.csv.gz", "release/quality_report.json"]
    before = {p: sha(data / p) for p in paths if (data / p).exists()}
    derived = {p.name: sha(p) for p in (data / "release").glob("*.parquet") if p.name not in {"identity.parquet", "nyse_nasdaq_stocks.parquet"}}
    config.DATA = data
    config.OUT = data / "release"
    tables = {name: pd.read_parquet(data / "release" / (name + ".parquet")) for name in quality.TABLES + quality.OPTIONAL_TABLES if (data / "release" / (name + ".parquet")).exists()}
    tables["identity"] = updated
    report = quality.audit_tables(tables)
    if not report["passed"]:
        raise RuntimeError("Venue-only restatement violates release invariants")
    target = STAGE / "dry_run_copy/data" if dry_run else data
    if dry_run:
        (target / "release").mkdir(parents=True, exist_ok=False)
        for p in paths:
            if (data / p).exists():
                shutil.copy2(data / p, target / p)
    else:
        archive = STAGE / "before_followup"
        archive.mkdir(exist_ok=False)
        for p in paths:
            if (data / p).exists():
                saved = archive / p
                saved.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(data / p, saved)
        if any(sha(data / p) != h for p, h in before.items()):
            raise RuntimeError("Concurrent metadata output change before writes")
    config.write_parquet_atomic(updated, target / "release/identity.parquet")
    updated.to_csv(target / "release/identity.csv.gz", index=False, compression="gzip")
    core = updated[updated.scope.eq(scope.CORE_SCOPE)]
    config.write_parquet_atomic(core, target / "release/nyse_nasdaq_stocks.parquet")
    core.to_csv(target / "release/nyse_nasdaq_stocks.csv.gz", index=False, compression="gzip")
    quality.write_report(report, target / "release/quality_report.json", STAGE / ("DRY_RUN_QUALITY.md" if dry_run else "FOLLOWUP_QUALITY.md"))
    after = {p: sha(target / p) for p in paths if (target / p).exists()}
    other_equal = all(sha(data / "release" / p) == h for p, h in derived.items())
    projection = lambda f: canonical_hash({"columns": [c for c in f if c not in ALLOWED], "records": f.drop(columns=list(ALLOWED)).fillna("").astype(str).to_dict("records")})
    result = {"at_utc": now.isoformat(), "status": "dry_run_on_copy" if dry_run else "applied_metadata_only_followup", "passed": other_equal,
        "dry_run": dry_run, "data_root": str(data), "contract_sha256": sha(contract_path), "fingerprint_matches": matches,
        "changed_pairs": changed, "skipped_pairs": skipped, "before_hashes": before, "after_hashes": after, "effective_outputs": after,
        "identity_nonvenue_projection_before_sha256": projection(identity), "identity_nonvenue_projection_after_sha256": projection(updated),
        "all_nonvenue_identity_columns_equal": True, "other_derived_table_hashes": derived, "other_derived_tables_unchanged": other_equal,
        "timeline_rebuild": False, "quality_errors": report["errors"], "quality_warnings": report["warnings"],
        "counts": {"identity_rows": len(updated), "symbols": updated.ticker.nunique(), "stock_rows": len(core), "stock_symbols": core.ticker.nunique(), "stock_issuer_ids": core.issuer_id.nunique()},
        "limitations": ["Latest observation metadata is not an executed listing history. RegSHO CIKs are compiled/name-linked, not native CIK attestations.", "Changed native claim/reference/code fingerprints skip the affected pair for a new explicit review; no global venue policy or name/type/owner/date change is applied."]}
    if result["identity_nonvenue_projection_before_sha256"] != result["identity_nonvenue_projection_after_sha256"]:
        raise RuntimeError("Nonvenue identity projection changed")
    dump(receipt_path, result)
    print(json.dumps({"receipt": str(receipt_path), "passed": result["passed"], "counts": result["counts"], "skipped_pairs": skipped}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["prepare", "dry-run", "apply"])
    parser.add_argument("--data-root", type=Path, default=ROOT / "data")
    args = parser.parse_args()
    prepare(args.data_root.resolve()) if args.phase == "prepare" else apply(args.data_root.resolve(), args.phase == "dry-run")
