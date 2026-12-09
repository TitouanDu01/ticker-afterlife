"""Freeze one fresh metadata-weak company test, without models or acquisition.

The already consumed round-four test motivated this one remediation experiment;
it is never reused as the new assessment.  The new selection is mechanical and
score-blind.  Default validation only checks hashes/exclusion metadata.  The
adjudicator keeps the emitted key off disk until root authorizes final scoring.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

from cryptography.fernet import Fernet
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife.matching import normalize_name

from prepare_unseen_ml_round4 import alias_keys

STAGE = ROOT / "data/experiments/round4_remediation"
PRIOR = ROOT / "data/experiments/round4_unseen"
POOL = PRIOR / "pool_historical_stock"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def hashed(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def first(name: str) -> str:
    return (normalize_name(name).split() or [""])[0]


def select_rows(pool: pd.DataFrame, excluded_components: set[str],
                excluded_aliases: set[str], *, unit_target: int = 200) -> tuple[pd.DataFrame, dict]:
    """Use the prior weak construction with fixed original hashes, never scores."""
    part = pool[pool.split.eq("locked_test") & ~pool.component_id.isin(excluded_components)].copy()
    # Reject an entire known component when any cached alias overlaps, rather
    # than checking only the eventual displayed pair name.
    aliases_bad = {row.component_id for row in part.itertuples()
                   if any(alias_keys(name) & excluded_aliases for name in json.loads(row.aliases_json))}
    part = part[~part.component_id.isin(aliases_bad)].copy()
    part["numeric_cik"] = part.cik.astype(int)
    part = part.sort_values(["component_rank", "numeric_cik"]).drop_duplicates("component_id")
    records = part.drop(columns="numeric_cik").to_dict("records")
    used, rows, units = set(), [], 0
    for anchor in records:
        if units >= unit_target:
            break
        anchor_id = anchor["component_id"]
        if anchor_id in used:
            continue
        aliases = [name for name in json.loads(anchor["aliases_json"])
                   if name.strip() and name.casefold() != anchor["name"].casefold()]
        if not aliases:
            continue
        former = min(aliases, key=lambda name: hashed("former-v1|" + anchor_id + "|" + name))
        other = [row for row in records if row["component_id"] not in used | {anchor_id}]
        if len(other) < 2:
            break
        near_pool = [row for row in other if first(anchor["name"]) and first(row["name"]) == first(anchor["name"])]
        near = min(near_pool, key=lambda row: row["component_rank"]) if near_pool else None
        random_pool = [row for row in other if near is None or row["component_id"] != near["component_id"]]
        random_row = min(random_pool, key=lambda row: hashed("random-v1|" + anchor_id + "|" + row["component_id"]))
        unit = f"fresh_weak_locked_test_{units:04d}"
        base = {"a": anchor["name"], "cik_a": anchor["cik"], "component_id_a": anchor_id,
                "split": "locked_test", "evaluation_group": unit,
                "cohort_scope": "fresh_weak_metadata",
                "label_scope": "SEC_filer_name_association_weak_not_date_or_business_continuity",
                "source_url_a": f"https://data.sec.gov/submissions/CIK{int(anchor['cik']):010d}.json"}
        rows.append({**base, "b": former, "label": 1, "kind": "same_cik_former_name",
                     "cik_b": anchor["cik"], "component_id_b": anchor_id,
                     "source_url_b": base["source_url_a"]})
        for kind, partner in [("near_first_core_token", near), ("hash_random_distinct_filer", random_row)]:
            if partner is not None:
                rows.append({**base, "b": partner["name"], "label": 0, "kind": kind,
                             "cik_b": partner["cik"], "component_id_b": partner["component_id"],
                             "source_url_b": f"https://data.sec.gov/submissions/CIK{int(partner['cik']):010d}.json"})
                used.add(partner["component_id"])
        used.add(anchor_id)
        units += 1
    if units != unit_target:
        raise ValueError(f"Only {units} units available; do not alter sample after seeing scores")
    frame = pd.DataFrame(rows)
    frame["pair_id"] = frame.evaluation_group + ":" + frame.kind
    frame["source_urls_json"] = [json.dumps(list(dict.fromkeys([a, b])))
                                  for a, b in zip(frame.source_url_a, frame.source_url_b)]
    validate_rows(frame, pool, excluded_components, excluded_aliases)
    return frame, {"eligible_remaining_locked_components": len(records),
                   "extra_alias_overlap_components_rejected": len(aliases_bad)}


def validate_rows(frame: pd.DataFrame, pool: pd.DataFrame,
                  excluded_components: set[str], excluded_aliases: set[str]) -> dict:
    lookup = pool.set_index("cik", drop=False)
    assignments = {}
    if frame.empty or not frame.pair_id.is_unique or not frame.split.eq("locked_test").all():
        raise ValueError("Empty, duplicated, or wrong-partition fresh rows")
    for row in frame.itertuples():
        if int(row.label) != int(row.cik_a == row.cik_b):
            raise ValueError("Weak label disagrees with registered filer association")
        for cik, component, name in [(row.cik_a, row.component_id_a, row.a),
                                      (row.cik_b, row.component_id_b, row.b)]:
            if component in excluded_components or alias_keys(name) & excluded_aliases:
                raise ValueError("Prior-company/alias overlap in fresh test")
            if cik not in lookup.index:
                raise ValueError("Fresh company absent from frozen historical pool")
            candidate = lookup.loc[cik]
            if candidate["component_id"] != component or candidate["split"] != "locked_test":
                raise ValueError("Fresh component/partition mismatch")
            if name not in set(json.loads(candidate["aliases_json"])):
                raise ValueError("Fresh name absent from cached SEC aliases")
            if assignments.setdefault(component, row.evaluation_group) != row.evaluation_group:
                raise ValueError("Component reused across fresh connected units")
    return {"rows": len(frame), "units": int(frame.evaluation_group.nunique()),
            "companies": len(set(frame.cik_a) | set(frame.cik_b)),
            "positive_pairs": int(frame.label.sum()),
            "negative_pairs": int(frame.label.eq(0).sum()), "by_kind": frame.kind.value_counts().to_dict()}


def exclusions() -> tuple[pd.DataFrame, set[str], set[str], dict]:
    pool_manifest = json.loads((POOL / "pool_manifest.json").read_text(encoding="utf-8"))
    if sha(POOL / "pool_design.json") != pool_manifest["pool_design_sha256"]:
        raise ValueError("Original pool protocol hash mismatch")
    design = json.loads((POOL / "pool_design.json").read_text(encoding="utf-8"))["design"]
    for filename in ["sec_issuers.parquet", "sec_name_history.parquet"]:
        if sha(POOL / "input_snapshot" / filename) != design["input_hashes"][filename]:
            raise ValueError("Original cached alias input changed")
    for filename in ["candidate_pool.csv", "family_components.parquet", "original_benchmark_alias_keys.json"]:
        if sha(POOL / filename) != pool_manifest["files"][filename]:
            raise ValueError("Original frozen pool hash mismatch")
    pool = pd.read_csv(POOL / "candidate_pool.csv", dtype=str, keep_default_na=False)
    families = pd.read_parquet(POOL / "family_components.parquet")
    reserved = pd.read_csv(PRIOR / "primary_reserved_components.csv", dtype=str)
    expected = set()
    for split in ["development", "locked_test"]:
        expected.update(pool[pool.split.eq(split)].sort_values("component_rank").drop_duplicates("component_id").head(256).component_id)
    if set(reserved.component_id) != expected or len(expected) != 512:
        raise ValueError("Entire primary reservation not reproduced")
    # Column projection deliberately does not load old outcomes/probabilities.
    columns = ["cik_a", "cik_b", "component_id_a", "component_id_b"]
    old_dev = pd.read_parquet(PRIOR / "weak_development.parquet", columns=columns)
    old_test = pd.read_parquet(PRIOR / "final_weak_scores.parquet", columns=columns)
    weak_manifest = json.loads((PRIOR / "weak_probe_manifest.json").read_text(encoding="utf-8"))
    if sha(PRIOR / "weak_development.parquet") != weak_manifest["weak_development_sha256"]:
        raise ValueError("Prior weak development input changed")
    for split, frame in [("development", old_dev), ("locked_test", old_test)]:
        if len(frame) != weak_manifest["counts"][split]["rows"]:
            raise ValueError("Prior weak cohort size changed")
    prior_weak = set(pd.concat([old_dev.component_id_a, old_dev.component_id_b,
                                old_test.component_id_a, old_test.component_id_b]))
    original = set(families[families.excluded].component_id)
    blocked = original | expected | prior_weak
    forbidden_ciks = set(families[families.component_id.isin(blocked)].cik.astype(str))
    profiles = pd.read_parquet(POOL / "input_snapshot/sec_issuers.parquet", columns=["cik", "name"])
    history = pd.read_parquet(POOL / "input_snapshot/sec_name_history.parquet", columns=["cik", "name"])
    aliases = pd.concat([profiles, history]).drop_duplicates().fillna("")
    alias_blocked = set(json.loads((POOL / "original_benchmark_alias_keys.json").read_text(encoding="utf-8")))
    for name in aliases[aliases.cik.astype(str).isin(forbidden_ciks)].name:
        alias_blocked.update(alias_keys(name))
    # The completed primary investigation may have authenticated additional
    # former spellings absent from the older pool snapshot. They remain
    # exclusions, never training evidence or a basis for selecting easy rows.
    primary_inventory = PRIOR / "primary_cohort/source_inventory.json"
    extra_paths = [primary_inventory.relative_to(ROOT).as_posix()]
    inventory = json.loads(primary_inventory.read_text(encoding="utf-8"))
    extra_registry_count = 0
    for source in inventory["sources"]:
        if "/submissions/CIK" not in source["source_url"]:
            continue
        path = ROOT / source["raw_path"]
        if sha(path) != source["sha256"]:
            raise ValueError("Cached primary registry input changed")
        profile = json.loads(path.read_text(encoding="utf-8"))
        if str(int(profile["cik"])) not in forbidden_ciks:
            raise ValueError("Prior primary candidate is not covered by reserved exclusions")
        for name in [profile["name"]] + [item["name"] for item in profile.get("formerNames", [])]:
            alias_blocked.update(alias_keys(name))
        extra_paths.append(source["raw_path"])
        extra_registry_count += 1
    reasons = []
    for component in sorted(blocked):
        tags = [name for name, values in [("original_benchmark_closure", original),
                                         ("full_primary_reservation", expected),
                                         ("prior_weak_DEV_or_TEST", prior_weak)] if component in values]
        reasons.append({"component_id": component, "reasons": "|".join(tags)})
    info = {"primary_reserved_components": len(expected), "prior_weak_components": len(prior_weak),
            "original_excluded_components": len(original), "excluded_components": len(blocked),
            "excluded_known_ciks": len(forbidden_ciks), "excluded_alias_keys": len(alias_blocked),
            "additional_primary_registry_sources": extra_registry_count,
            "additional_alias_input_paths": extra_paths, "reasons": reasons}
    return pool, blocked, alias_blocked, info


def freeze() -> dict:
    STAGE.mkdir(parents=True, exist_ok=True)
    if (STAGE / "fresh_cohort_manifest.json").exists():
        raise ValueError("Fresh assessment is already frozen; no regeneration or search")
    pool, blocked, aliases, info = exclusions()
    protocol = {"registered_at_utc": now(), "role": "One fresh metadata-weak heldout assessment after failed prior evaluation",
                "new_scores_accessed": False, "new_source_acquisitions": 0, "target_units": 200,
                "selection": ("Original frozen locked_test component hash rank; numeric CIK representative. "
                              "Same former-v1 and random-v1 hashes as prior weak construction: one current/former positive, "
                              "one hash-random distinct-filer negative and available same-first-normalized-token negative."),
                "exclusions": ("Original benchmark closure, entire first256 components of BOTH primary partitions, "
                               "all prior weakDEV/TEST components and all their cached current/former aliases. No outcome-dependent replacements."),
                "training_contract": "One fixed L2 logistic C=1 fit on ONLY prior444weakDEV rows, same lexical features and fixed0.5 threshold; model implementation/freeze is owned separately by ML agent/root.",
                "fixed_model_parameters": {"features": "unchanged38 lexical_v3 stateless features",
                                           "scaler": "StandardScaler fit on prior444weakDEV only",
                                           "penalty": "l2", "C": 1.0, "solver": "lbfgs",
                                           "max_iter": 2000, "random_state": 0, "threshold": 0.5},
                "success_criterion": "Strictly fewer fresh forced errors than BOTH frozen old models, and positive recall no lower than frozen old lexical_v3. One candidate only; retain the negative result if criterion fails.",
                "assessment_contract": ("Root authorization bound to frozen cohort/model/protocol before key release; "
                                        "one fresh assessment only, no further search or post-test tuning regardless of outcome."),
                "limits": ["Cached SEC metadata weak labels, not newly document-adjudicated legal identity.",
                           "Historical listed-stock screening, not current stock coverage or random population sampling.",
                           "Disjoint known CIK/alias components, not exhaustive ultimate-parent independence.",
                           ("Publisher conventions/time are not held out. Blinding is procedural: developers must "
                            "not reconstruct deterministic heldout rows from public cached inputs.")]}
    write(STAGE / "fresh_protocol.json", protocol)
    frame, selection_info = select_rows(pool, blocked, aliases)
    info.update(selection_info)
    extra_alias_paths = info.pop("additional_alias_input_paths")
    pd.DataFrame(info.pop("reasons")).to_csv(STAGE / "excluded_prior_components.csv", index=False)
    write(STAGE / "excluded_prior_alias_keys.json", sorted(aliases))
    counts = validate_rows(frame, pool, blocked, aliases)
    payload = {"created_at_utc": now(), "rows": frame.to_dict("records"),
               "role": "Fresh metadata-weak test, never training/tuning", "counts": counts,
               "source_scope": "Frozen cached SEC current/former names, historical-stock candidate screening only",
               "protocol_sha256": sha(STAGE / "fresh_protocol.json")}
    plaintext = (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    key = Fernet.generate_key()
    (STAGE / "fresh_locked_test.fernet").write_bytes(Fernet(key).encrypt(plaintext))
    inputs = [POOL / "pool_design.json", POOL / "pool_manifest.json", POOL / "candidate_pool.csv",
              POOL / "family_components.parquet", POOL / "original_benchmark_alias_keys.json",
              POOL / "input_snapshot/sec_issuers.parquet", POOL / "input_snapshot/sec_name_history.parquet",
              PRIOR / "weak_probe_manifest.json", PRIOR / "weak_development.parquet", PRIOR / "final_weak_scores.parquet",
              PRIOR / "primary_reserved_components.csv", Path(__file__)]
    inputs.extend(ROOT / filename for filename in extra_alias_paths)
    input_hashes = {p.relative_to(ROOT).as_posix(): sha(p) for p in inputs}
    names = ["fresh_protocol.json", "excluded_prior_components.csv", "excluded_prior_alias_keys.json", "fresh_locked_test.fernet"]
    files = {name: sha(STAGE / name) for name in names}
    manifest = {"frozen_at_utc": now(), "role": "Single fresh weak heldout cohort; immutable before new scores",
                "counts": counts, "exclusions": info, "files": files, "inputs": input_hashes,
                "file_bytes": {name: (STAGE / name).stat().st_size for name in names},
                "locked_plaintext_sha256": hashlib.sha256(plaintext).hexdigest(),
                "locked_encrypted_sha256": sha(STAGE / "fresh_locked_test.fernet"),
                "fresh_locked_test_sha256": sha(STAGE / "fresh_locked_test.fernet"),
                "protocol_sha256": sha(STAGE / "fresh_protocol.json"), "test_key_retained": True,
                "no_new_scores_accessed": True, "new_source_acquisitions": 0,
                "prior_test_results_motivated_remediation": True,
                "training_eligible": False, "source_scope": protocol["limits"]}
    write(STAGE / "fresh_cohort_manifest.json", manifest)
    return {"key": key.decode("ascii"), "manifest_sha256": sha(STAGE / "fresh_cohort_manifest.json"),
            "protocol_sha256": manifest["protocol_sha256"], "counts": counts, "exclusions": info}


def validate(released: Path | None = None) -> dict:
    manifest_path = STAGE / "fresh_cohort_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for filename, expected in manifest["inputs"].items():
        path = (ROOT / filename).resolve()
        if not path.is_relative_to(ROOT.resolve()) or not path.is_file():
            raise ValueError("Invalid bound artifact path")
        if sha(path) != expected:
            raise ValueError("Fresh cohort bound artifact changed")
    for filename, expected in manifest["files"].items():
        path = (STAGE / filename).resolve()
        if not path.is_relative_to(STAGE.resolve()) or not path.is_file():
            raise ValueError("Invalid frozen output path")
        if sha(path) != expected or path.stat().st_size != manifest["file_bytes"][filename]:
            raise ValueError("Fresh frozen output changed")
    result = {"validated_at_utc": now(), "passed": True, "manifest_sha256": sha(manifest_path),
              "bound_artifact_hashes_checked": len(manifest["files"]) + len(manifest["inputs"]), "new_scores_accessed": False,
              "counts": manifest["counts"], "heldout_rows_inspected": False}
    if released is not None:
        if sha(released) != manifest["locked_plaintext_sha256"]:
            raise ValueError("Released fresh test differs from original encrypted payload")
        frame = pd.DataFrame(json.loads(released.read_text(encoding="utf-8"))["rows"])
        pool = pd.read_csv(POOL / "candidate_pool.csv", dtype=str, keep_default_na=False)
        blocked = set(pd.read_csv(STAGE / "excluded_prior_components.csv", dtype=str).component_id)
        aliases = set(json.loads((STAGE / "excluded_prior_alias_keys.json").read_text(encoding="utf-8")))
        if validate_rows(frame, pool, blocked, aliases) != manifest["counts"]:
            raise ValueError("Released fresh counts differ from immutable freeze")
        result["heldout_rows_inspected"] = True
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", action="store_true")
    parser.add_argument("--released", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.freeze and args.output:
        raise ValueError("Do not save the key-bearing freeze response; save a key-free validation result instead")
    result = freeze() if args.freeze else validate(args.released)
    if args.output:
        write(args.output, result)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
