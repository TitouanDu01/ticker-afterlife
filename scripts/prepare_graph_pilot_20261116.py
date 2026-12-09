"""Freeze fresh SEC name-family graph inputs only; never fit or score a model.

All surviving historically stock-screened issuers and all actual current/former
literal names are retained. CIK equality supplies a weak source-association label,
not independently adjudicated legal/security identity. Existing experiments and
the canonical release are read-only. The output directory cannot be overwritten.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from prepare_unseen_ml_round4 import alias_keys, canonical_cik

OUT = ROOT / "data/experiments/graph_review_pilot_20261116"
V3 = ROOT / "data/experiments/audit_priority_pilot_v3"
POOL = ROOT / "data/experiments/round4_unseen/pool_historical_stock"
SOURCES = {
    "current_names": ROOT / "data/release/sec_issuers.parquet",
    "former_names": ROOT / "data/release/sec_name_history.parquet",
    "historical_stock_pool": POOL / "candidate_pool.csv",
    "family_components": POOL / "family_components.parquet",
    "previous_guard": V3 / "score_blind_exclusion_cache.json",
    "consumed_v3_queries": V3 / "observations.parquet",
    "consumed_v3_candidates": V3 / "candidate_membership.parquet",
    "alias_definition": ROOT / "scripts/prepare_unseen_ml_round4.py",
    "normalization": ROOT / "src/ticker_afterlife/matching.py",
    "source_parser": ROOT / "src/ticker_afterlife/sources/sec.py",
    "added_source_parser": ROOT / "src/ticker_afterlife/sec_additions.py",
    "preparation_script": Path(__file__),
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


def protected_files():
    files = [p for p in (ROOT / "data/experiments").rglob("*")
             if p.is_file() and OUT not in p.parents]
    files += list((ROOT / "data/release").glob("name_model*.json"))
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(set(files))}


def prepare():
    if (OUT / "input").exists():
        raise RuntimeError("Refuse to overwrite existing graph pilot input directory")
    if OUT.exists() and any(p.is_file() and p.relative_to(OUT).as_posix() != "protocol.json"
                            for p in OUT.rglob("*")):
        raise RuntimeError("Refuse to prepare after graph pilot scoring/output artifacts exist")
    protocol = OUT / "protocol.json"
    protocol_hash = sha(protocol) if protocol.is_file() else None
    source_hashes = {key: {"path": p.relative_to(ROOT).as_posix(), "sha256": sha(p)}
                     for key, p in SOURCES.items()}
    preserved = protected_files()
    guard = json.loads(SOURCES["previous_guard"].read_text(encoding="utf-8"))
    blocked, keys = set(guard["blocked_ciks"]), set(guard["blocked_aliases"])
    queries = pd.read_parquet(SOURCES["consumed_v3_queries"], columns=["reference_cik", "name"])
    candidates = pd.read_parquet(SOURCES["consumed_v3_candidates"], columns=["candidate_cik"])
    blocked.update(queries.reference_cik.map(canonical_cik))
    blocked.update(candidates.candidate_cik.map(canonical_cik))
    blocked.discard("")
    for name in queries.name:
        keys.update(alias_keys(name))

    current = pd.read_parquet(SOURCES["current_names"], columns=["cik", "name"]).fillna("")
    former = pd.read_parquet(SOURCES["former_names"], columns=["cik", "name", "from", "to"]).fillna("")
    for frame in (current, former):
        frame["cik"] = frame.cik.map(canonical_cik)
        frame["name"] = frame.name.astype(str)
    aliases = pd.concat([current, former[["cik", "name"]]], ignore_index=True)
    aliases = aliases.loc[aliases.cik.ne("") & aliases.name.str.strip().ne("")].drop_duplicates()
    by = defaultdict(set)
    for cik, name in aliases.itertuples(index=False, name=None):
        by[cik].update(alias_keys(name))
    families = pd.read_parquet(SOURCES["family_components"], columns=["cik", "component_id"]).astype(str)
    owner = families.set_index("cik").component_id.to_dict()
    members = families.groupby("component_id").cik.agg(set).to_dict()
    for iteration in range(50):
        before = len(blocked), len(keys)
        blocked.update(cik for cik, names in by.items() if names & keys)
        for family in {owner[c] for c in blocked if c in owner}:
            blocked.update(members[family])
        for cik in blocked:
            keys.update(by.get(cik, set()))
        if before == (len(blocked), len(keys)):
            break
    else:
        raise RuntimeError("Alias/family exclusion closure did not converge")

    pool = pd.read_csv(SOURCES["historical_stock_pool"], dtype=str, keep_default_na=False)
    eligible = pool.loc[~pool.cik.isin(blocked)].copy()
    eligible = eligible.loc[~eligible.name.map(lambda name: bool(alias_keys(name) & keys))]
    eligible = eligible.sort_values(["component_id", "cik"]).reset_index(drop=True)
    names = aliases.loc[aliases.cik.isin(eligible.cik)].copy()
    if set(names.cik) != set(eligible.cik):
        raise RuntimeError("Eligible issuers are missing actual SEC names")
    if names.cik.isin(blocked).any() or any(alias_keys(name) & keys for name in names.name):
        raise RuntimeError("Consumed CIK or alias entered graph input")
    if names.duplicated(["cik", "name"]).any():
        raise RuntimeError("Repeated literal source-name node")

    current_pairs = set(current.itertuples(index=False, name=None))
    former_groups = {(c, n): part for (c, n), part in former.groupby(["cik", "name"], sort=False)}
    records = []
    for cik, name in names.itertuples(index=False, name=None):
        prior = former_groups.get((cik, name))
        provenance = []
        if (cik, name) in current_pairs:
            provenance.append({"table": source_hashes["current_names"]["path"], "role": "current_registry_name",
                               "from": "", "to": "", "date_basis": "current_name_no_native_validity_interval"})
        if prior is not None:
            for start, end in prior[["from", "to"]].drop_duplicates().itertuples(index=False, name=None):
                provenance.append({"table": source_hashes["former_names"]["path"], "role": "former_registry_name",
                                   "from": str(start), "to": str(end),
                                   "date_basis": "SEC_native_former_name_interval_not_listing_legal_or_publication_clock"})
        records.append({
            "node_id": hashlib.sha256(("graph-name-v1|" + cik + "|" + name).encode()).hexdigest(),
            "name": name, "weak_cik_label": cik, "component_id": owner[cik],
            "source_family": "SEC", "source_url": f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json",
            "source_url_basis": "native_source_locator_not_a_new_retrieval",
            "provenance_json": json.dumps(provenance, sort_keys=True),
            "publication_date": "", "retrieved_at_utc": "",
            "label_scope": "SEC_CIK_name_family_association_weak_not_adjudicated_legal_security_identity",
        })
    nodes = pd.DataFrame(records).sort_values("node_id").reset_index(drop=True)
    if not nodes.node_id.is_unique:
        raise RuntimeError("Node hash collision")
    counts = nodes.groupby("weak_cik_label").size()
    weak_positive_pairs = int(sum(int(n) * (int(n) - 1) // 2 for n in counts))
    summary = {"eligible_CIKs": int(counts.size), "known_family_components": int(eligible.component_id.nunique()),
               "nodes": len(nodes), "all_possible_unordered_pairs": len(nodes) * (len(nodes) - 1) // 2,
               "weak_same_CIK_pairs": weak_positive_pairs,
               "names_per_CIK_distribution": {str(k): int(v) for k, v in counts.value_counts().sort_index().items()},
               "multi_name_CIKs": int((counts >= 2).sum()), "threeplus_name_CIKs": int((counts >= 3).sum()),
               "closure_iterations": iteration + 1, "blocked_CIKs": len(blocked), "blocked_alias_keys": len(keys),
               "models_fitted": 0, "model_predictions": 0,
               "scope": "All surviving historical-stock-screened SEC issuers and all actual literal current/former names; no class-based row sampling",
               "limitations": ["Historical stock screening is inherited derived evidence, not new primary common-stock verification.",
                               "Same-CIK labels describe native SEC name-family association, not authenticated historical legal/security continuity.",
                               "Known family closure may miss undisclosed relations. Graph evaluation must not merge different CIK labels because family components connect them.",
                               "Native former-name intervals are not trading, legal ownership or publication dates; current-name dates are unavailable.",
                               "Only41 multi-name issuers were identified in score-blind feasibility; small positive support limits group conclusions."]}
    for key, item in source_hashes.items():
        if sha(SOURCES[key]) != item["sha256"]:
            raise RuntimeError("Source changed while preparing: " + key)
    if protected_files() != preserved:
        raise RuntimeError("A protected prior experiment/model changed during preparation")
    if protocol_hash is not None and sha(protocol) != protocol_hash:
        raise RuntimeError("Integrator protocol changed during preparation")

    folder = OUT / "input"
    folder.mkdir(parents=True)
    nodes.to_csv(folder / "nodes.csv", index=False)
    eligible.to_csv(folder / "eligible_issuers.csv", index=False)
    pd.DataFrame({"cik": sorted(blocked)}).to_csv(folder / "excluded_CIKs.csv", index=False)
    write(folder / "excluded_alias_keys.json", sorted(keys))
    # Snapshot only the consulted columns, never query outcomes or model scores.
    current.to_parquet(folder / "SEC_current_name_rows.parquet", index=False)
    former.to_parquet(folder / "SEC_former_name_rows.parquet", index=False)
    families.to_parquet(folder / "known_family_components.parquet", index=False)
    queries.to_parquet(folder / "consumed_v3_query_endpoints.parquet", index=False)
    candidates.to_parquet(folder / "consumed_v3_candidate_endpoints.parquet", index=False)
    write(folder / "feasibility.json", summary)
    write(folder / "exclusion_manifest.json", {
        "prepared_at_utc": datetime.now(timezone.utc).isoformat(), "source_inputs": source_hashes,
        "integrator_protocol_sha256_at_preparation": protocol_hash,
        "prior_experiment_and_model_hashes": preserved,
        "closure": "Prior cached CIK/alias guard plus allV3query/candidateCIKs and query aliases, then fixed-point raw/core/sorted-core SEC-name and known-family closure.",
        "forbidden_inputs": "Do not use weak_cik_label/component_id/source URLs/provenance/CIK-containing node hashes as model features or to choose candidate edges.",
        "label_free_selection": "All eligible issuers and all actual literal names retained before scores. No positive/negative pair sampling.",
        "next_step": "Integrator must freeze scoring/evaluation protocol before any predictions; this script performs preparation only.",
        "input_artifacts": {p.name: sha(p) for p in sorted(folder.iterdir()) if p.is_file()},
        "counts": summary,
    })
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    prepare()
