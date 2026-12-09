"""Freeze unseen-company exclusions and dev/locked-test pools before scoring.

No predictor or fitted model is imported/called. Known family aliases mean
documented legal edges plus exact normalized SEC current/former-name components;
they are a conservative exclusion proxy, not a complete ultimate-parent map.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
from datetime import datetime, timezone

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife.matching import normalize_name

STAGE = ROOT / "data/experiments/round4_unseen/pool_historical_stock"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def alias_keys(name):
    raw = re.sub(r"\s+", " ", re.sub(r"[^A-Z0-9 ]", " ", str(name).upper())).strip()
    core = normalize_name(name)
    return {prefix + value for prefix, value in
            [("raw:", raw), ("core:", core), ("sorted_core:", " ".join(sorted(core.split())))] if value}


def canonical_cik(value):
    text = str(value).strip().removesuffix(".0").lstrip("0")
    return text if re.fullmatch(r"[1-9]\d*", text) else ""


class Components:
    def __init__(self):
        self.parent = {}
    def find(self, item):
        self.parent.setdefault(item, item)
        if self.parent[item] != item:
            self.parent[item] = self.find(self.parent[item])
        return self.parent[item]
    def union(self, a, b):
        a, b = self.find(a), self.find(b)
        if a != b:
            self.parent[max(a, b)] = min(a, b)


def main():
    STAGE.mkdir(parents=True, exist_ok=True)
    snapshot = STAGE / "input_snapshot"
    snapshot.mkdir(exist_ok=True)
    sources = {"sec_issuers.parquet": ROOT / "data/release/sec_issuers.parquet",
               "sec_name_history.parquet": ROOT / "data/release/sec_name_history.parquet",
               "nyse_nasdaq_stocks.parquet": ROOT / "data/release/nyse_nasdaq_stocks.parquet",
               "verified_issuer_transitions.csv": ROOT / "data/raw/continuation/2026-11-14-round4-root/baseline/verified_issuer_transitions.csv",
               "original_pairs.parquet": ROOT / "data/experiments/round2_ml/baseline_release/name_model_oof.parquet"}
    for name, source in sources.items():
        target = snapshot / name
        if not target.exists():
            shutil.copy2(source, target)
    model_folder = STAGE / "frozen_models"
    model_folder.mkdir(exist_ok=True)
    baseline = ROOT / "data/raw/continuation/2026-11-14-round4-root/baseline"
    for name in ("name_model_raw_v2.json", "name_model_lexical_v3.json"):
        target = model_folder / name
        if not target.exists():
            shutil.copy2(baseline / name, target)
    input_hashes = {p.name: sha(p) for p in snapshot.iterdir() if p.is_file()}
    model_hashes = {p.name: sha(p) for p in model_folder.iterdir() if p.is_file()}
    registration = {"input_hashes": input_hashes, "frozen_model_hashes": model_hashes,
                    "pool_script_sha256": sha(__file__),
                    "alias_definition": "union exact raw/core/sorted-core current/former SEC aliases and verified legal old/new CIK edges; exclude components touching any original endpoint CIK or original endpoint alias",
                    "public_scope": "Historical NYSE/Nasdaq stock-company candidates: SEC operating issuer with at least one observed in-scope stock period. Current listing is not required or claimed. Primary subset additionally needs explicit filing-cover/listing evidence; debt/private/preferred-only cases are rejected there.",
                    "pre_score_amendment": "The frozen current-exchange-only pilot left one preferred-symbol candidate after exclusions, insufficient for a company cohort. This historical-public scope is registered before any cohort scores, preserving the failed pilot under the parent round4_unseen folder.",
                    "split": "sha256(round4-split-v1|sorted-component-CIKs) integer modulo10<6 is development; otherwise locked_test",
                    "rank": "ascending sha256(round4-rank-v1|sorted-component-CIKs), then numeric CIK",
                    "primary_selection": "First hash-ranked eligible components in each split; adjudicator logs unavailable/uncertain primary evidence and uses next hash-ranked component without score access. Both negative endpoints must be novel and same split; merges crossing splits or original exclusions are excluded, never reassigned.",
                    "model_scope": "Frozen portable logistic models only; no claim of frozen boosting inference availability",
                    "no_scores_accessed": True,
                    "limitations": "Unseen from model-training CIKs and exact known alias/verified-family graph only. SEC publisher/source conventions and historical periods are not held out; unknown ultimate-parent connections remain possible."}
    registration_path = STAGE / "pool_design.json"
    if registration_path.exists():
        existing = json.loads(registration_path.read_text(encoding="utf-8"))
        if existing["design"] != registration:
            raise ValueError("Frozen pool inputs/protocol changed; do not overwrite the registered pool")
    else:
        registration_path.write_text(json.dumps({"registered_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                                 "registered_before_any_new_cohort_scores": True,
                                                 "design": registration}, indent=2) + "\n", encoding="utf-8")
    profiles = pd.read_parquet(snapshot / "sec_issuers.parquet").fillna("")
    history = pd.read_parquet(snapshot / "sec_name_history.parquet").fillna("")
    original = pd.read_parquet(snapshot / "original_pairs.parquet")
    stocks = pd.read_parquet(snapshot / "nyse_nasdaq_stocks.parquet").fillna("")
    for frame in (profiles, history, stocks):
        frame["cik"] = frame.cik.map(canonical_cik)
    old_ciks = {canonical_cik(x) for x in set(original.cik_a) | set(original.cik_b)} - {""}
    old_aliases = set().union(*(alias_keys(name) for name in pd.concat([original.a, original.b]).unique()))
    aliases = pd.concat([profiles[["cik", "name"]], history[["cik", "name"]]], ignore_index=True).drop_duplicates()
    graph = Components()
    owners = {}
    for cik, name in aliases.itertuples(index=False, name=None):
        if not cik:
            continue
        graph.find(cik)
        for key in alias_keys(name):
            if key in owners:
                graph.union(cik, owners[key])
            else:
                owners[key] = cik
    transitions = pd.read_csv(snapshot / "verified_issuer_transitions.csv", dtype=str, keep_default_na=False)
    for old, new in transitions[["old_cik", "new_cik"]].itertuples(index=False, name=None):
        graph.union(canonical_cik(old), canonical_cik(new))
    for cik in old_ciks:
        graph.find(cik)
    seeded = old_ciks | {owners[key] for key in old_aliases if key in owners}
    forbidden_roots = {graph.find(cik) for cik in seeded}
    members = {}
    for cik in graph.parent:
        members.setdefault(graph.find(cik), []).append(cik)
    component_rows = []
    metadata = {}
    for root, ciks in members.items():
        serial = ",".join(sorted(ciks, key=int))
        component_hash = hashlib.sha256(serial.encode()).hexdigest()
        split_hash = hashlib.sha256(("round4-split-v1|" + serial).encode()).hexdigest()
        rank = hashlib.sha256(("round4-rank-v1|" + serial).encode()).hexdigest()
        split = "development" if int(split_hash, 16) % 10 < 6 else "locked_test"
        for cik in ciks:
            row = {"cik": cik, "component_id": component_hash, "component_ciks": serial,
                   "split": split, "component_rank": rank, "excluded": root in forbidden_roots,
                   "original_endpoint_cik": cik in old_ciks}
            component_rows.append(row)
            metadata[cik] = row
    components = pd.DataFrame(component_rows)
    scope_ciks = set(stocks.cik) - {""}
    candidate = profiles[profiles.cik.isin(scope_ciks) & profiles.entity_type.eq("operating")].copy()
    candidate = candidate[candidate.cik.map(lambda cik: not metadata[cik]["excluded"])]
    alias_lists = aliases.groupby("cik").name.agg(lambda values: sorted(set(values))).to_dict()
    candidate["aliases_json"] = candidate.cik.map(lambda cik: json.dumps(alias_lists[cik], ensure_ascii=False))
    candidate["alias_count"] = candidate.cik.map(lambda cik: len(alias_lists[cik]))
    grouped_stocks = stocks[stocks.cik.ne("")].groupby("cik")
    historical_symbols = grouped_stocks.ticker.agg(lambda values: "|".join(sorted(set(values)))).to_dict()
    historical_exchanges = grouped_stocks.exchange.agg(lambda values: "|".join(sorted(set(values) - {""}))).to_dict()
    observed_start = grouped_stocks.valid_from.min().to_dict()
    observed_end = grouped_stocks.valid_to.agg(lambda values: max((x for x in values if x), default="")).to_dict()
    candidate["historical_stock_symbols"] = candidate.cik.map(historical_symbols)
    candidate["historical_stock_exchanges"] = candidate.cik.map(historical_exchanges)
    candidate["historical_stock_first_observation"] = candidate.cik.map(observed_start)
    candidate["historical_stock_last_closed_observation"] = candidate.cik.map(observed_end)
    for column in ("component_id", "component_ciks", "split", "component_rank"):
        candidate[column] = candidate.cik.map(lambda cik: metadata[cik][column])
    candidate["numeric_cik"] = candidate.cik.astype(int)
    candidate = candidate.sort_values(["component_rank", "numeric_cik"]).drop(columns="numeric_cik")
    assert not set(candidate.cik) & old_ciks
    for row in candidate.itertuples():
        assert not any(alias_keys(name) & old_aliases for name in json.loads(row.aliases_json))
    components.to_parquet(STAGE / "family_components.parquet", index=False)
    components[components.excluded].to_csv(STAGE / "excluded_ciks.csv", index=False)
    pd.DataFrame({"cik": sorted(old_ciks, key=int)}).to_csv(STAGE / "original_benchmark_ciks.csv", index=False)
    (STAGE / "original_benchmark_alias_keys.json").write_text(json.dumps(sorted(old_aliases), indent=1) + "\n", encoding="utf-8")
    candidate.to_csv(STAGE / "candidate_pool.csv", index=False)
    outputs = ["family_components.parquet", "excluded_ciks.csv", "original_benchmark_ciks.csv", "original_benchmark_alias_keys.json", "candidate_pool.csv"]
    manifest = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "original_endpoint_ciks": len(old_ciks), "original_alias_keys": len(old_aliases),
                "excluded_known_component_ciks": int(components.excluded.sum()), "public_candidate_issuers": len(candidate),
                "public_candidate_components": int(candidate.component_id.nunique()),
                "candidates_by_split": candidate.groupby("split").size().to_dict(),
                "candidates_with_former_names_by_split": candidate[candidate.alias_count.gt(1)].groupby("split").size().to_dict(),
                "files": {name: sha(STAGE / name) for name in outputs}, "pool_design_sha256": sha(registration_path),
                "scores_computed": False}
    (STAGE / "pool_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in manifest.items() if key != "files"}, indent=2))


if __name__ == "__main__":
    main()
