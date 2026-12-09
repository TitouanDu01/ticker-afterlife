"""Audit round-five historical additions against the immutable prior release.

Only reads source/release data; writes one requested validation report. Row
hashes align candidates, and literal field/multiplicity checks establish the
comparison. This does not authenticate historical truth or complete coverage.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data/raw/continuation/2026-11-14-round5-root/baseline"
STAGE = ROOT / "data/raw/continuation/2026-11-14-round5-historical"
RELEASE = ROOT / "data/release"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def contains_exact(expected, actual, *, numeric_metadata=False):
    columns = list(expected.columns)
    if not set(columns) <= set(actual.columns):
        raise ValueError("Prior columns were lost")
    e = expected[columns].reset_index(drop=True).fillna("").astype(str)
    a = actual[columns].reset_index(drop=True).fillna("").astype(str)
    if numeric_metadata:
        for column in {"n_observations", "page"} & set(columns):
            e[column] = e[column].str.replace(r"^(\d+)\.0$", r"\1", regex=True)
            a[column] = a[column].str.replace(r"^(\d+)\.0$", r"\1", regex=True)
    eh, ah = (pd.util.hash_pandas_object(frame, index=False) for frame in (e, a))
    ec, ac = eh.value_counts(), ah.value_counts()
    if (ec-ac.reindex(ec.index).fillna(0)).clip(lower=0).sum():
        raise ValueError("Prior/source rows or duplicate multiplicity were lost")
    singles = ec[ec.eq(1)].index.intersection(ac[ac.eq(1)].index)
    ei = pd.Series(e.index.to_numpy(), index=eh.to_numpy()).loc[singles].to_numpy()
    ai = pd.Series(a.index.to_numpy(), index=ah.to_numpy()).loc[singles].to_numpy()
    if not e.loc[ei].reset_index(drop=True).equals(a.loc[ai].reset_index(drop=True)):
        raise ValueError("Hash-aligned literal fields differ")
    duplicate_groups = ec.index.difference(singles)
    for group in duplicate_groups:
        et = Counter(e.loc[eh.eq(group)].itertuples(index=False, name=None))
        at = Counter(a.loc[ah.eq(group)].itertuples(index=False, name=None))
        if et-at:
            raise ValueError("Duplicate or collision-group literal fields differ")
    return {"rows": len(expected), "columns": len(columns), "missing_rows": 0,
            "duplicate_or_collision_groups_checked": len(duplicate_groups),
            "null_policy": "Null and empty mean unknown; all other literal strings preserved",
            "numeric_metadata_normalized": numeric_metadata}


def audit():
    baseline = read(BASE / "manifest.json")
    for name, record in baseline["files"].items():
        if sha(BASE / name) != record["sha256"]:
            raise ValueError("Frozen baseline changed: " + name)
    files = {"prior": BASE / "historical_evidence.parquet", "published": RELEASE / "historical_evidence.parquet",
             "prior_documents": BASE / "historical_document_evidence.parquet",
             "documents": RELEASE / "historical_document_evidence.parquet",
             "prior_nyse": BASE / "nyse_action_evidence.parquet", "nyse": RELEASE / "nyse_action_evidence.parquet",
             "new": STAGE / "proposed_historical_evidence.parquet"}
    before = {name: sha(path) for name, path in files.items()}
    frames = {name: pd.read_parquet(path) for name, path in files.items()}
    old, current, new = (frames[name] for name in ("prior", "published", "new"))
    key = ["source", "document_id", "row_locator", "transition_role", "ticker"]
    new_keys = set(new[key].fillna("").astype(str).itertuples(index=False, name=None))
    old_keys = set(old[key].fillna("").astype(str).itertuples(index=False, name=None))
    if len(new_keys) != len(new) or new_keys & old_keys:
        raise ValueError("New provenance is duplicated or overlaps the prior published release")
    if len(current)-len(old) != len(new) or len(frames["documents"])-len(frames["prior_documents"]) != len(new):
        raise ValueError("Evidence growth differs from the staged historical acquisition")
    checks = {"all_prior_published": contains_exact(old, current),
              "all_prior_documents": contains_exact(frames["prior_documents"], frames["documents"]),
              "new_source_in_document_input": contains_exact(new, frames["documents"], numeric_metadata=True),
              "all_document_input_in_published": contains_exact(frames["documents"], current, numeric_metadata=True),
              "old_nyse_unchanged": contains_exact(frames["prior_nyse"], frames["nyse"]),
              "all_nyse_input_in_published": contains_exact(frames["nyse"], current, numeric_metadata=True)}
    checks["exact_document_union"] = contains_exact(pd.concat([frames["prior_documents"], new], ignore_index=True),
                                                   frames["documents"], numeric_metadata=True)
    checks["disjoint_new_provenance"] = {"new_unique_keys": len(new_keys), "overlap_with_prior": 0,
                                         "growth_and_disjoint_containment_explain_all_rows": True}
    if len(frames["nyse"]) != len(frames["prior_nyse"]):
        raise ValueError("This round did not acquire a new NYSE batch")
    if frames["documents"].duplicated(key).any():
        raise ValueError("Duplicate documentary provenance")
    doc = current[current.source.isin(frames["documents"].source.unique())]
    if not (doc.cik.fillna("").eq("").all() and doc.first_date.eq(doc.published_date).all()
            and doc.last_date.eq(doc.published_date).all()):
        raise ValueError("Publication claims acquired inferred CIKs or changed their clocks")
    prior_symbols = set(pd.read_parquet(BASE / "universe.parquet", columns=["ticker"]).ticker)
    novel = sorted(set(new.ticker)-prior_symbols)
    if before != {name: sha(path) for name, path in files.items()}:
        raise ValueError("Inputs changed during the audit")
    return {"validated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "passed": True,
            "published_rows": len(current), "prior_rows": len(old), "added_claims": len(new),
            "novel_symbols": novel, "baseline_symbols": len(prior_symbols), "checks": checks,
            "input_hashes": before, "no_input_mutation": True,
            "limits": "Stored preservation and source clocks only; no inferred identity, complete history or execution guarantee"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "data/validation/round5/historical_preservation.json")
    args = parser.parse_args()
    result = audit()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in result.items() if key not in {"novel_symbols", "input_hashes", "checks"}}, indent=2))


if __name__ == "__main__":
    main()
