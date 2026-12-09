"""Prepare disjoint historical-company weak probes without model-score access."""
from __future__ import annotations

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

STAGE = ROOT / "data/experiments/round4_unseen"
POOL = STAGE / "pool_historical_stock"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    if (STAGE / "weak_probe_manifest.json").exists():
        raise ValueError("Weak probe is already frozen; do not recreate/re-randomize it")
    pool_manifest = json.loads((POOL / "pool_manifest.json").read_text(encoding="utf-8"))
    pool_file = POOL / "candidate_pool.csv"
    assert digest(pool_file.read_bytes()) == pool_manifest["files"][pool_file.name]
    pool = pd.read_csv(pool_file, dtype=str, keep_default_na=False)
    rows, reserved_rows, used_by_split = [], [], {}
    for split in ("development", "locked_test"):
        part = pool[pool.split.eq(split)].copy()
        ranked = part.drop_duplicates("component_id").sort_values("component_rank")
        reserved = set(ranked.head(256).component_id)
        reserved_rows.extend(ranked.head(256)[["component_id", "component_rank", "split"]].to_dict("records"))
        available = part[~part.component_id.isin(reserved)].sort_values(["component_rank", "cik"])
        available = available.drop_duplicates("component_id")
        records = available.to_dict("records")
        used = set()
        units = 0
        for anchor in records:
            if units >= 200:
                break
            if anchor["component_id"] in used:
                continue
            aliases = [name for name in json.loads(anchor["aliases_json"]) if name.strip() and name.casefold() != anchor["name"].casefold()]
            if not aliases:
                continue
            current, anchor_id = anchor["name"], anchor["component_id"]
            former = min(aliases, key=lambda name: digest(("former-v1|" + anchor_id + "|" + name).encode()))
            first = (normalize_name(current).split() or [""])[0]
            other = [row for row in records if row["component_id"] not in used | {anchor_id}]
            if len(other) < 2:
                break
            near_pool = [row for row in other if first and (normalize_name(row["name"]).split() or [""])[0] == first]
            near = min(near_pool, key=lambda row: row["component_rank"]) if near_pool else None
            random_pool = [row for row in other if near is None or row["component_id"] != near["component_id"]]
            random_row = min(random_pool, key=lambda row: digest(("random-v1|" + anchor_id + "|" + row["component_id"]).encode()))
            unit = f"weak_{split}_{units:04d}"
            base = {"cik_a": anchor["cik"], "component_id_a": anchor_id, "split": split,
                    "evaluation_group": unit, "a": current,
                    "label_scope": "SEC_filer_name_association_weak_not_date_or_business_continuity",
                    "source_url_a": f"https://data.sec.gov/submissions/CIK{int(anchor['cik']):010d}.json"}
            rows.append({**base, "b": former, "label": 1, "kind": "same_cik_former_name",
                         "cik_b": anchor["cik"], "component_id_b": anchor_id, "source_url_b": base["source_url_a"]})
            for kind, counterpart in [("near_first_core_token", near), ("hash_random_distinct_filer", random_row)]:
                if counterpart is not None:
                    rows.append({**base, "b": counterpart["name"], "label": 0, "kind": kind,
                                 "cik_b": counterpart["cik"], "component_id_b": counterpart["component_id"],
                                 "source_url_b": f"https://data.sec.gov/submissions/CIK{int(counterpart['cik']):010d}.json"})
                    used.add(counterpart["component_id"])
            used.add(anchor_id)
            units += 1
        if units != 200:
            raise ValueError(f"Only {units} disjoint units available for {split}; register a smaller probe before scoring")
        used_by_split[split] = sorted(used)
    frame = pd.DataFrame(rows)
    frame["pair_id"] = frame.evaluation_group + ":" + frame.kind
    assert frame.pair_id.is_unique
    assert not set(used_by_split["development"]) & set(used_by_split["locked_test"])
    # Every known family component belongs to exactly one connected sample unit.
    assignments = {}
    for row in frame.itertuples():
        for component in (row.component_id_a, row.component_id_b):
            assert component not in assignments or assignments[component] == row.evaluation_group
            assignments[component] = row.evaluation_group
    development = frame[frame.split.eq("development")].reset_index(drop=True)
    locked = frame[frame.split.eq("locked_test")].reset_index(drop=True)
    development.to_parquet(STAGE / "weak_development.parquet", index=False)
    plain = locked.to_json(orient="records").encode()
    key = Fernet.generate_key()
    private = STAGE / "private"
    private.mkdir(exist_ok=True)
    (private / "weak_locked_test.key").write_bytes(key)
    encrypted = Fernet(key).encrypt(plain)
    (STAGE / "weak_locked_test.fernet").write_bytes(encrypted)
    pd.DataFrame(reserved_rows).to_csv(STAGE / "primary_reserved_components.csv", index=False)
    counts = {split: {"rows": len(group), "units": int(group.evaluation_group.nunique()),
                       "companies": len(set(group.cik_a) | set(group.cik_b)), "by_kind": group.kind.value_counts().to_dict()}
              for split, group in frame.groupby("split")}
    manifest = {"frozen_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "scores_computed": False,
                "pool_design_sha256": pool_manifest["pool_design_sha256"], "counts": counts,
                "primary_reserved_components_per_split": 256,
                "weak_development_sha256": digest((STAGE / "weak_development.parquet").read_bytes()),
                "locked_encrypted_sha256": digest(encrypted), "locked_plaintext_sha256": digest(plain),
                "sampling_script_sha256": digest(Path(__file__).read_bytes()),
                "source": "Cached SEC current/former names plus historical in-scope stock-company screening; same publisher context, not independent time/publisher holdout",
                "sampling": "200 disjoint connected anchor units per partition after reserving first256components for primary-only work. One hash-chosen current/former positive, one same-first-core-token negative if available, one hash-random distinct-filer negative; no component reused across units.",
                "locked_test_policy": "No test scores/error inspection until root receives frozen policy decision and authorizes once-only unseal. Routine report replay consumes hash-verified saved outputs and never retunes."}
    (STAGE / "weak_probe_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
