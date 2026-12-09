"""Offline, score-blind train/validation/locked cohorts for round five.

No model, inference, HTTP client or mutable production source is used. Only
cached metadata creates weak filer-name associations. The encrypted payload is
canonical and timestamp-free; its key is persisted before writing the envelope.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys

from cryptography.fernet import Fernet
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import prepare_fresh_unseen_round4 as prior
from prepare_unseen_ml_round4 import alias_keys
from ticker_afterlife.matching import normalize_name

STAGE = ROOT / "data/experiments/round5_precision"
REMEDIATION = ROOT / "data/experiments/round4_remediation"
POOL = prior.POOL


def now():
    return datetime.now(timezone.utc).isoformat()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def first(name):
    return (normalize_name(name).split() or [""])[0]


def build_exclusions():
    prior.validate()  # All92 original fresh-study bound artifacts are unchanged.
    pool, blocked, aliases, old_info = prior.exclusions()
    artifact_manifest = json.loads((REMEDIATION / "artifact_manifest.json").read_text(encoding="utf-8"))
    completion = json.loads((REMEDIATION / "final_unseal_completed.json").read_text(encoding="utf-8"))
    if sha(REMEDIATION / "artifact_manifest.json") != completion["artifact_manifest_sha256"]:
        raise ValueError("Prior remediation artifact manifest changed")
    score_path = REMEDIATION / "fresh_scores.parquet"
    if sha(score_path) != artifact_manifest["artifacts"][score_path.name]:
        raise ValueError("Prior remediation metadata source changed")
    # Projection never loads the prior outcomes or probability columns.
    old = pd.read_parquet(score_path, columns=["cik_a", "cik_b", "component_id_a", "component_id_b"])
    previous_fresh = set(old.component_id_a) | set(old.component_id_b)
    blocked = blocked | previous_fresh
    families = pd.read_parquet(POOL / "family_components.parquet")
    new_ciks = set(families[families.component_id.isin(previous_fresh)].cik.astype(str))
    profiles = pd.read_parquet(POOL / "input_snapshot/sec_issuers.parquet", columns=["cik", "name"])
    history = pd.read_parquet(POOL / "input_snapshot/sec_name_history.parquet", columns=["cik", "name"])
    names = pd.concat([profiles, history]).fillna("").drop_duplicates()
    for name in names[names.cik.astype(str).isin(new_ciks)].name:
        aliases.update(alias_keys(name))
    reasons = list(old_info["reasons"])
    existing = {row["component_id"] for row in reasons}
    if previous_fresh & existing:
        raise ValueError("Prior fresh components unexpectedly overlap older exclusions")
    reasons.extend({"component_id": component, "reasons": "prior_remediation_fresh_test"}
                   for component in sorted(previous_fresh))
    pool = pool.copy()
    owner = families.set_index("cik").component_id.to_dict()
    available_components = set(pool.component_id) - blocked
    bad = {owner[str(row.cik)] for row in names.itertuples()
           if str(row.cik) in owner and owner[str(row.cik)] in available_components
           and alias_keys(row.name) & aliases}
    blocked |= bad
    reasons.extend({"component_id": component, "reasons": "all_cached_alias_overlap"} for component in sorted(bad))
    remaining = pool[~pool.component_id.isin(blocked)].copy()
    remaining["numeric_cik"] = remaining.cik.astype(int)
    representatives = remaining.sort_values(["component_rank", "numeric_cik"]).drop_duplicates("component_id")
    feasibility = {}
    for split, part in representatives.groupby("split"):
        ready = sum(any(name.strip() and name.casefold() != row.name.casefold()
                        for name in json.loads(row.aliases_json)) for row in part.itertuples())
        feasibility[split] = {"unused_components": len(part), "former_name_anchor_ready_components": ready}
    fresh_manifest = json.loads((REMEDIATION / "fresh_cohort_manifest.json").read_text(encoding="utf-8"))
    inputs = dict(fresh_manifest["inputs"])
    inputs.update({(REMEDIATION / name).relative_to(ROOT).as_posix(): digest
                   for name, digest in fresh_manifest["files"].items()})
    for path in [REMEDIATION / "fresh_cohort_manifest.json", score_path,
                 REMEDIATION / "artifact_manifest.json", REMEDIATION / "final_unseal_completed.json", Path(__file__)]:
        inputs[path.relative_to(ROOT).as_posix()] = sha(path)
    info = {"primary_reserved_components": old_info["primary_reserved_components"],
            "prior_weak_components": old_info["prior_weak_components"],
            "prior_remediation_components": len(previous_fresh),
            "original_excluded_components": old_info["original_excluded_components"],
            "excluded_components": len(blocked), "excluded_alias_keys": len(aliases),
            "extra_alias_overlap_components": len(bad),
            "cached_primary_registry_sources": old_info["additional_primary_registry_sources"],
            "feasibility": feasibility}
    return pool, blocked, aliases, reasons, inputs, info


def construct_units(pool, blocked, original_split, roles):
    """Construct one deterministic unit stream, then assign registered roles."""
    part = pool[pool.split.eq(original_split) & ~pool.component_id.isin(blocked)].copy()
    part["numeric_cik"] = part.cik.astype(int)
    records = part.sort_values(["component_rank", "numeric_cik"]).drop_duplicates("component_id").to_dict("records")
    first_tokens = {row["component_id"]: first(row["name"]) for row in records}
    role_sequence = [role for role, size in roles for _ in range(size)]
    role_offsets = {role: 0 for role, _ in roles}
    used, rows, units = set(), [], 0
    for anchor in records:
        if units == len(role_sequence):
            break
        aid = anchor["component_id"]
        if aid in used:
            continue
        former_names = [name for name in json.loads(anchor["aliases_json"])
                        if name.strip() and name.casefold() != anchor["name"].casefold()]
        if not former_names:
            continue
        former = min(former_names, key=lambda name: prior.hashed("former-v1|" + aid + "|" + name))
        other = [row for row in records if row["component_id"] not in used | {aid}]
        if len(other) < 2:
            break
        token = first_tokens[aid]
        near_pool = [row for row in other if token and first_tokens[row["component_id"]] == token]
        near = min(near_pool, key=lambda row: row["component_rank"]) if near_pool else None
        random_pool = [row for row in other if near is None or row["component_id"] != near["component_id"]]
        random_row = min(random_pool, key=lambda row: prior.hashed("random-v1|" + aid + "|" + row["component_id"]))
        role = role_sequence[units]
        unit = f"round5_{role}_{role_offsets[role]:04d}"
        role_offsets[role] += 1
        base = {"a": anchor["name"], "cik_a": anchor["cik"], "component_id_a": aid,
                "split": role, "original_pool_split": original_split,
                "evaluation_group": unit, "cohort_scope": "round5_weak_metadata",
                "label_scope": "SEC_filer_name_association_weak_not_date_or_business_continuity",
                "source_url_a": f"https://data.sec.gov/submissions/CIK{int(anchor['cik']):010d}.json"}
        rows.append({**base, "b": former, "label": 1, "kind": "same_cik_former_name",
                     "cik_b": anchor["cik"], "component_id_b": aid, "source_url_b": base["source_url_a"]})
        for kind, counterpart in [("near_first_core_token", near), ("hash_random_distinct_filer", random_row)]:
            if counterpart is not None:
                rows.append({**base, "b": counterpart["name"], "label": 0, "kind": kind,
                             "cik_b": counterpart["cik"], "component_id_b": counterpart["component_id"],
                             "source_url_b": f"https://data.sec.gov/submissions/CIK{int(counterpart['cik']):010d}.json"})
                used.add(counterpart["component_id"])
        used.add(aid)
        units += 1
    if units != len(role_sequence):
        raise ValueError(f"Only {units} eligible connected units for {original_split}; disclose before scoring, do not pad/resample")
    frame = pd.DataFrame(rows)
    frame["pair_id"] = frame.evaluation_group + ":" + frame.kind
    frame["source_urls_json"] = [json.dumps(list(dict.fromkeys([a, b])))
                                  for a, b in zip(frame.source_url_a, frame.source_url_b)]
    return frame


def counts(frame):
    return {"rows": len(frame), "units": int(frame.evaluation_group.nunique()),
            "companies": len(set(frame.cik_a) | set(frame.cik_b)),
            "positive_pairs": int(frame.label.sum()), "negative_pairs": int(frame.label.eq(0).sum()),
            "by_kind": frame.kind.value_counts().to_dict()}


def all_component_aliases(components):
    families = pd.read_parquet(POOL / "family_components.parquet")
    owner = families[families.component_id.isin(components)].set_index("cik").component_id.to_dict()
    profiles = pd.read_parquet(POOL / "input_snapshot/sec_issuers.parquet", columns=["cik", "name"])
    history = pd.read_parquet(POOL / "input_snapshot/sec_name_history.parquet", columns=["cik", "name"])
    result = {component: set() for component in components}
    for row in pd.concat([profiles, history]).fillna("").drop_duplicates().itertuples():
        if str(row.cik) in owner:
            result[owner[str(row.cik)]].update(alias_keys(row.name))
    return result


def validate_partitions(frames, pool, blocked, forbidden_aliases):
    lookup = pool.set_index("cik", drop=False)
    assignments, roles = {}, {}
    summaries = {}
    for role, frame in frames.items():
        original_split = "locked_test" if role == "locked_test" else "development"
        if frame.empty or not frame.pair_id.is_unique or not frame.split.eq(role).all():
            raise ValueError("Empty, duplicate or wrong-role cohort")
        for row in frame.itertuples():
            if int(row.label) != int(row.cik_a == row.cik_b):
                raise ValueError("Weak labels disagree with filer IDs")
            for cik, component, name in [(row.cik_a, row.component_id_a, row.a), (row.cik_b, row.component_id_b, row.b)]:
                if component in blocked or alias_keys(name) & forbidden_aliases:
                    raise ValueError("Prior company/alias overlap")
                if cik not in lookup.index:
                    raise ValueError("Endpoint absent from original pool")
                candidate = lookup.loc[cik]
                if candidate["component_id"] != component or candidate["split"] != original_split:
                    raise ValueError("Original split/component mismatch")
                if name not in set(json.loads(candidate["aliases_json"])):
                    raise ValueError("Name is not in cached filer aliases")
                if assignments.setdefault(component, (role, row.evaluation_group)) != (role, row.evaluation_group):
                    raise ValueError("Component reused across connected units/cohorts")
                roles[component] = role
        summaries[role] = counts(frame)
    aliases_by_component = all_component_aliases(set(assignments))
    alias_owner, aliases_by_role = {}, {role: set() for role in frames}
    for component, keys in aliases_by_component.items():
        if keys & forbidden_aliases:
            raise ValueError("An undisplayed cached alias overlaps previous cases")
        for key in keys:
            if alias_owner.setdefault(key, assignments[component]) != assignments[component]:
                raise ValueError("Cached aliases overlap separate connected units/cohorts")
        aliases_by_role[roles[component]].update(keys)
    proof = {"component_reuse": 0, "all_cached_alias_reuse": 0, "old_alias_overlap": 0,
             "all_component_aliases_checked": len(aliases_by_component),
             "alias_key_counts_by_partition": {role: len(keys) for role, keys in aliases_by_role.items()},
             "alias_key_sha256_by_partition": {role: hashlib.sha256(canonical(sorted(keys))).hexdigest()
                                                for role, keys in aliases_by_role.items()}}
    return summaries, proof


def persist_key(plaintext, vault=None):
    vault = vault or (Path(os.environ["TEMP"]) / "ticker_afterlife_adjudicator_round5")
    vault.mkdir(parents=True, exist_ok=True)
    path = vault / (hashlib.sha256(plaintext).hexdigest() + ".key")
    if path.exists():
        key = path.read_bytes()
        Fernet(key)
    else:
        key = Fernet.generate_key()
        with path.open("xb") as stream:
            stream.write(key)
            stream.flush()
            os.fsync(stream.fileno())
    return key, path


def freeze():
    STAGE.mkdir(parents=True, exist_ok=True)
    if (STAGE / "cohort_manifest.json").exists():
        raise ValueError("Round5 cohorts already frozen; refuse replacement")
    partial = ["sampling_protocol.json", "locked_test.fernet", "new_training.parquet", "validation.parquet",
               "feasibility.json", "excluded_components.csv", "excluded_alias_keys.json"]
    if any((STAGE / filename).exists() for filename in partial):
        raise ValueError("Existing partial cohort freeze; preserve protocol/artifacts and use explicit recovery, never overwrite")
    pool, blocked, aliases, reasons, inputs, exclusion_info = build_exclusions()
    feasibility = {"recorded_at_utc": now(), "computed_before_construction": True,
                   "target_units": {"training": 600, "validation": 200, "locked_test": 200},
                   "metadata_bounds": exclusion_info["feasibility"],
                   "root_approval": "600NEWtrain/200validation from one unusedDEV stream and200unusedLOCKED approved before construction/scores."}
    write(STAGE / "feasibility.json", feasibility)
    protocol = {"registered_at_utc": now(), "role": "Round5 offline weak-metadata cohort freeze before all new model scores",
                "no_new_scores_accessed": True, "new_source_acquisitions": 0,
                "target_units": feasibility["target_units"],
                "sampling": "Original component hash rank, numericCIK representative; unchanged former-v1/random-v1 hashes. One current/former positive, one hash-random different-filer negative and available first-normalized-token negative per connected unit.",
                "allocation": "Construct800unused originalDEV units once: first600training,next200validation. Construct200unused originalLOCKED units for encrypted assessment; every endpoint stays in its original partition.",
                "exclusions": "Original closure, entire512primary reservation, all873priorweakDEV/TEST components, all433priorremediationfresh components and ALL cached aliases, including73authenticated primary registry extensions.",
                "legacy_training": "Original444weakDEV rows remain separately allowed legacy training for model owner; none of their component/CIK/alias families enters any new cohort.",
                "blinding": "All3cohorts freeze simultaneously; only new training/validation readable. Locked rows/key withheld until selected candidate/threshold/code freeze and root authorization. Deterministic public-source blinding is procedural.",
                "payload": "Canonical sorted-key UTF8 JSON, no volatile timestamp in locked plaintext; private key persisted and flushed before envelope creation.",
                "limits": ["Cached SEC filer-name association weak labels, not new document-adjudicated legal issuer/business/security truth.",
                           "Historical-stock metadata screening, not current listing or random population prevalence.",
                           "Known component/CIK/all-cached-alias separation, not exhaustive ultimate-parent independence.",
                           "Shared publisher conventions and historical time are not held out."]}
    write(STAGE / "sampling_protocol.json", protocol)
    development = construct_units(pool, blocked, "development", [("training", 600), ("validation", 200)])
    test = construct_units(pool, blocked, "locked_test", [("locked_test", 200)])
    frames = {"training": development[development.split.eq("training")].reset_index(drop=True),
              "validation": development[development.split.eq("validation")].reset_index(drop=True),
              "locked_test": test.reset_index(drop=True)}
    summaries, proof = validate_partitions(frames, pool, blocked, aliases)
    frames["training"].to_parquet(STAGE / "new_training.parquet", index=False)
    frames["validation"].to_parquet(STAGE / "validation.parquet", index=False)
    pd.DataFrame(reasons).to_csv(STAGE / "excluded_components.csv", index=False)
    write(STAGE / "excluded_alias_keys.json", sorted(aliases))
    test_rows = frames["locked_test"].to_dict("records")
    payload = {"rows": test_rows, "counts": summaries["locked_test"], "scope": "round5_weak_metadata",
               "sampling_protocol_sha256": sha(STAGE / "sampling_protocol.json")}
    plaintext = canonical(payload)
    key, key_path = persist_key(plaintext)
    cipher = Fernet(key).encrypt(plaintext)
    if Fernet(key).decrypt(cipher) != plaintext:
        raise ValueError("Locked encryption roundtrip failed")
    (STAGE / "locked_test.fernet").write_bytes(cipher)
    filenames = ["feasibility.json", "sampling_protocol.json", "new_training.parquet", "validation.parquet",
                 "excluded_components.csv", "excluded_alias_keys.json", "locked_test.fernet"]
    manifest = {"frozen_at_utc": now(), "role": "Simultaneously frozen round5training/validation/locked weak cohorts",
                "counts": summaries, "exclusions": exclusion_info, "disjointness_before_encryption": proof,
                "files": {name: sha(STAGE / name) for name in filenames},
                "inputs": inputs, "locked_plaintext_sha256": hashlib.sha256(plaintext).hexdigest(),
                "locked_rows_canonical_sha256": hashlib.sha256(canonical(test_rows)).hexdigest(),
                "locked_encrypted_sha256": sha(STAGE / "locked_test.fernet"),
                "sampling_protocol_sha256": sha(STAGE / "sampling_protocol.json"),
                "test_key_retained": True, "no_new_scores_accessed": True, "new_source_acquisitions": 0,
                "legacy_training_is_not_in_new_training": True, "source_scope": protocol["limits"]}
    write(STAGE / "cohort_manifest.json", manifest)
    result = validate()
    write(STAGE / "cohort_validation.json", result)
    return {"retained_key_artifact": str(key_path), "manifest_sha256": sha(STAGE / "cohort_manifest.json"),
            "sampling_protocol_sha256": manifest["sampling_protocol_sha256"], "counts": summaries,
            "exclusions": exclusion_info, "disjointness": proof, "validation": result}


def validate(released=None):
    manifest_path = STAGE / "cohort_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for name, expected in manifest["inputs"].items():
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT.resolve()) or not path.is_file() or sha(path) != expected:
            raise ValueError("Frozen cohort input changed")
    for name, expected in manifest["files"].items():
        path = (STAGE / name).resolve()
        if not path.is_relative_to(STAGE.resolve()) or not path.is_file() or sha(path) != expected:
            raise ValueError("Frozen cohort output changed")
    pool = pd.read_csv(POOL / "candidate_pool.csv", dtype=str, keep_default_na=False)
    blocked = set(pd.read_csv(STAGE / "excluded_components.csv", dtype=str).component_id)
    aliases = set(json.loads((STAGE / "excluded_alias_keys.json").read_text(encoding="utf-8")))
    frames = {"training": pd.read_parquet(STAGE / "new_training.parquet"),
              "validation": pd.read_parquet(STAGE / "validation.parquet")}
    if released is not None:
        if sha(released) != manifest["locked_plaintext_sha256"]:
            raise ValueError("Released locked payload differs from original bytes")
        payload = json.loads(Path(released).read_text(encoding="utf-8"))
        if hashlib.sha256(canonical(payload["rows"])).hexdigest() != manifest["locked_rows_canonical_sha256"]:
            raise ValueError("Released locked row hash mismatch")
        frames["locked_test"] = pd.DataFrame(payload["rows"])
    summaries, proof = validate_partitions(frames, pool, blocked, aliases)
    for role, actual in summaries.items():
        if actual != manifest["counts"][role]:
            raise ValueError("Frozen cohort counts changed")
    return {"validated_at_utc": now(), "passed": True, "manifest_sha256": sha(manifest_path),
            "bound_artifact_hashes_checked": len(manifest["inputs"]) + len(manifest["files"]),
            "validated_partitions": summaries, "all_cached_alias_checks": proof,
            "locked_rows_inspected": released is not None, "model_or_scores_read": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", action="store_true")
    parser.add_argument("--released", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.freeze and args.output:
        raise ValueError("Do not publish the private key-artifact path in a validation file")
    result = freeze() if args.freeze else validate(args.released)
    if args.output:
        write(args.output, result)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
