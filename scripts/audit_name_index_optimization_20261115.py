"""Check lookup equivalence against the pre-optimization code and saved cache.

No ML model is fitted or scored. These are deterministic reconstruction lookups.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time

import pandas as pd
from rapidfuzz import fuzz, process

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife import build, config, matching

STAGE = ROOT / "data/validation/continuation_round2_20261115"


def main():
    config.OUT = STAGE / "baseline/data/release"
    cache_path = STAGE / "baseline/data/state/name_cik_cache.parquet"
    cache = pd.read_parquet(cache_path).fillna("").astype(str)
    signature = build._name_reference_signature()
    current = cache[cache.reference_signature.eq(signature)].copy()
    if len(current) < 1000:
        raise RuntimeError("Archived cache does not bind the archived reference files")
    names, lifetimes = build.sec_names_by_cik(), build.sec_lifetimes()
    new = build._NameIndex(names)
    mismatches = []
    started = time.perf_counter()
    for position, row in enumerate(current.to_dict("records"), 1):
        end = row["valid_to"] or row["checked_as_of"]
        if not end:
            raise ValueError("An open cached match needs its original check date")
        result = new.find(row["issuer_name"], row["valid_from"], end, lifetimes)
        if result != row["found"]:
            mismatches.append({"ticker": row["ticker"], "name": row["issuer_name"], "old": row["found"], "new": result})
        if position % 1000 == 0:
            print("Cache equivalence checked", position, "/", len(current), flush=True)
    elapsed = time.perf_counter() - started
    spec = importlib.util.spec_from_file_location("ticker_afterlife._before_name_index", STAGE / "performance/before_build.py")
    old = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)
    reference = old._NameIndex(names)
    current["selection"] = current.issuer_name.map(lambda n: hashlib.sha256(n.encode()).hexdigest())
    sample = current.sort_values("selection").drop_duplicates("issuer_name").head(40)
    sample_rows = sample.to_dict("records")
    start = time.perf_counter()
    old_results = [reference.find(r["issuer_name"], r["valid_from"], r["valid_to"] or r["checked_as_of"], lifetimes) for r in sample_rows]
    old_seconds = time.perf_counter() - start
    fresh_new = build._NameIndex(names)
    start = time.perf_counter()
    new_results = [fresh_new.find(r["issuer_name"], r["valid_from"], r["valid_to"] or r["checked_as_of"], lifetimes) for r in sample_rows]
    new_seconds = time.perf_counter() - start
    candidate_mismatches = 0
    for row in sample_rows:
        key = matching.normalize_name(row["issuer_name"])
        expected = process.extract(key, reference.keys, scorer=fuzz.token_sort_ratio, score_cutoff=90, limit=25)
        if new._lexical_hits.get(key, []) != expected:
            candidate_mismatches += 1
    result = {"at_utc": datetime.now(timezone.utc).isoformat(), "saved_cache_rows_checked": len(current),
              "saved_cache_rows_not_current": len(cache) - len(current), "normalized_names": len(new.keys),
              "cache_mismatches": mismatches, "old_new_sample": len(sample),
              "old_new_result_mismatches": sum(a != b for a, b in zip(old_results, new_results)),
              "ordered_candidate_mismatches": candidate_mismatches,
              "all_cache_optimized_seconds": elapsed, "old_sample_seconds": old_seconds,
              "optimized_cold_sample_seconds": new_seconds,
              "sample_speed_ratio": old_seconds / new_seconds if new_seconds else None,
              "model_fits": 0, "ML_model_predictions": 0,
              "status": "PASS" if not mismatches and old_results == new_results and not candidate_mismatches else "FAIL"}
    (STAGE / "performance/name_index_parity.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2), flush=True)
    if result["status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
