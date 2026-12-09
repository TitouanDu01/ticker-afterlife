"""Frozen source-heldout contextual issuer/review pilot.

Stages: prepare (no model), develop (one training fit and DEV-only decisions),
final (one final score batch), replay (saved arithmetic, no fit/rescoring).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from ticker_afterlife import research_contextual as rc
import audit_contextual_feasibility as inputs

OUT = ROOT / "data/experiments/contextual_issuer_pilot_v1"
CODE = ["src/ticker_afterlife/research_contextual.py", "scripts/evaluate_contextual_pilot.py",
        "scripts/audit_contextual_feasibility.py", "tests/test_contextual_pilot.py",
        "src/ticker_afterlife/research_lexical.py", "src/ticker_afterlife/ml.py", "src/ticker_afterlife/matching.py",
        "scripts/prepare_unseen_ml_round4.py", "src/ticker_afterlife/symbols.py", "scripts/repair_contextual_prefit.py"]
WEIGHTS = [0., .25, .5, .75, 1.]
PROTOCOL = {
    "version": 1, "query_publisher": "Massive/Polygon, entirely withheld from candidate features/history",
    "task": "Retrospective native-source CIK assignment and review routing for ticker/date/name/market CSV records",
    "label_scope": "Vendor native CIK agreement, not independently verified legal/security identity or financial gains",
    "queries": "Real raw Massive CS/ADRC, XNYS/XNAS, uppercase1–5letter observations; one lowest-SHA actual row per nativeCIK per2003–09/2010–16/2017–21/2022–26 era",
    "catalogue": "Independent SEC registry current/former names and native ticker observations plus regex Item5 filer-symbol claims. Restricted to fresh CIK/alias families. Registry-only hypotheses need review, not stock verification.",
    "excluded_sources": ["all Massive/Polygon descendants except legitimate query fields and partition exclusions",
                         "merged identity/resolver/risk flags", "wb_sec_company_tickers quarantined archives",
                         "EDGAR-FTS owner heuristic", "name-linked OpenFIGI/fiche/RegSHO CIKs", "CIK-free CMU"],
    "blocking": "All independent exact-tickerCIKs UNION at most5distinctCIKs from10 best SEC aliases byWRatio>=55. No gold-CIK injection, no candidate-miss deletion.",
    "time": "Use actual SEC snapshot date sets; 10Kyear is a soft report-year interval only. Allnames/data are reconstructed asof2026, not an investor-time forecast.",
    "features": rc.FEATURES, "model": {"learner": "StandardScaler + LogisticRegression", "C": 1., "solver": "lbfgs", "max_iter": 3000, "seed": 0,
        "weights": "Each query's candidate rows sum to one; no resampling or class balancing", "fits": 1},
    "split": "SHA of exact cached name/alias+known-family component:60%TRAIN/20%DEV/20%TEST. All query eras for a target family together. Unseen target families, familiar distractors possible.",
    "purging": "Drop WHOLE TRAIN query if any candidate belongs to a reservedDEV/TEST target family; drop WHOLE DEV query if anycandidate belongs to reservedTEST target family. Keep original candidate sets and dropped counts. TESTneverpurged for candidate misses.",
    "prior_exclusions": "All earlier name-study families/aliases, all consumed reassignment-pilot native components, reviewed components; known cached closure only, not complete ultimate-parent map",
    "baselines": {"name_only": "WRatio plusfixed0.025venueagreement/conflict", "context_rule": "(1-w)*name+w*exp(-nearest_actual_ticker_gap/730.5)+0.025venueadjustment",
                  "weights": WEIGHTS, "select": "DEVall-querytop1, thenMRR, thensmallerw; no final selection"},
    "review": "MandatoryREVIEW for missing candidates or registry-name-only hypothesis. Otherwise choose from126DEV score/margin settings requiring>=50acceptedqueries,>=25groups,>=99%empirical sourceagreement. Ifnone, acceptnone. No population guarantee.",
    "assignment_audit_queue": "AmongALLassignedqueries including anysource-supported cases, smallesttopscore thenmargin thenqueryhash; fixed20checks. This audit queue is distinct fromroutedREVIEW status. Report source-mismatches, not independently verified errors. Unassignedqueries remain separatelyreported mandatoryreviews.",
    "primary_metrics": ["all-querytop1 sourceCIKagreement", "source-mismatches amongtop20assignedreviews"],
    "additional_metrics": ["candidatecoverage", "top3/MRR", "wrongassigned/unassigned", "acceptedcoverage andsourceagreement", "conditionalaccuracyifgoldcandidateavailable", "candidatecounts", "byera"],
    "comparison": "Samequeries/candidates forML/namebaseline/DEV-selectedcontextbaseline. Numerical improvement requireshigherall-queryagreement,or equalagreementwithhigher20reviewyield; descriptive only. No productionadoption without primary adjudication.",
    "bootstrap": "500pairedtarget-family resamples seed0 fromsavedfinalqueryscores for all-queryagreementdifference",
    "previous_reuse": "Differentendpoint: no apples-to-apples comparison ofassignmentaccuracy withreuseAP/AUC. Preserveoldmodels/finals.",
}


def now(): return datetime.now(timezone.utc).isoformat()
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path, data): Path(path).write_text(json.dumps(data, indent=2, sort_keys=True, allow_nan=False), encoding="utf-8")
def hashes(paths): return {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(set(paths)) if p.is_file()}


def preserved():
    paths = list((ROOT / "data/release").glob("*"))
    for folder in ["round4_unseen", "round4_remediation", "round5_precision", "reassignment_pilot_v1"]:
        for suffix in ["*.json", "*.csv", "*.parquet"]:
            paths += list((ROOT / "data/experiments" / folder).rglob(suffix))
    return hashes(paths)


def source_paths():
    paths = list((ROOT / "data/raw/massive_hist").glob("*.parquet"))
    paths += list((ROOT / "data/raw/snap/sec_daily").glob("*.parquet"))
    paths += [ROOT / "data/release" / name for name in ["sec_issuers.parquet", "sec_name_history.parquet", "tenk_symbol_mentions.parquet"]]
    for folder, names in [
        ("data/experiments/round5_precision", ["excluded_components.csv", "excluded_alias_keys.json", "new_training.parquet", "validation.parquet", "final_scores.parquet"]),
        ("data/experiments/round4_unseen/pool_historical_stock", ["family_components.parquet"]),
        ("data/experiments/reassignment_pilot_v1", ["episodes.csv", "reviewed_exclusions.json"]),
        ("data/state", ["source_assessments.json"])]:
        paths += [ROOT / folder / name for name in names]
    return paths


def groups_for(aliases, query_ciks):
    parent = {}
    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    def union(a, b):
        a, b = find(a), find(b)
        if a != b: parent[max(a, b)] = min(a, b)
    key_owner = {}
    for owner, name in aliases[["cik", "name"]].itertuples(index=False, name=None):
        find(owner)
        for key in inputs.alias_keys(name):
            if key in key_owner: union(owner, key_owner[key])
            else: key_owner[key] = owner
    old = pd.read_parquet(ROOT / "data/experiments/round4_unseen/pool_historical_stock/family_components.parquet", columns=["cik", "component_id"]).astype(str)
    old = old.loc[old.cik.isin(parent)]
    for _, frame in old.groupby("component_id"):
        ids = list(frame.cik)
        for owner in ids[1:]: union(ids[0], owner)
    for owner in query_ciks: find(owner)
    members = {}
    for owner in list(parent): members.setdefault(find(owner), []).append(owner)
    keys = {root: rc.sha_text("\n".join(sorted(values))) for root, values in members.items()}
    return {owner: keys[find(owner)] for owner in parent}


def prepare():
    if OUT.exists(): raise RuntimeError("Refuse to replace existing contextual freeze")
    before = hashes(source_paths())
    blocked, alias_keys, exclusion_info = inputs.build_exclusions()
    names = inputs.registry_names()
    names = names.loc[~names.cik.isin(blocked)].copy()
    aliases = names.rename(columns={"alias_kind": "role"})
    aliases["role"] = aliases.role.map({"current_registry_name": "current", "former_registry_name": "former"})
    aliases["source_family"] = "SEC"
    aliases["evidence"] = [f"https://data.sec.gov/submissions/CIK{int(owner):010d}.json" for owner in aliases.cik]
    raw = inputs.independent_claims()
    raw = raw.loc[~raw.cik.isin(blocked) & raw.cik.isin(aliases.cik)].copy()
    claims = raw.rename(columns={"first_observed": "start", "last_observed": "end", "exchange": "venue"})
    claims["clock"] = np.where(claims.source.eq("sec_daily"), "snapshot_points", "report_year")
    claims["source_family"] = "SEC"
    claims["evidence"] = claims.source_path
    claims["dates"] = claims.observed_dates_json.map(json.loads)
    keep = ["ticker", "cik", "start", "end", "venue", "clock", "source_family", "evidence", "dates"]
    claims = claims[keep].reset_index(drop=True)
    registry = rc.Registry(aliases, claims)
    query = inputs.sample_queries(blocked, alias_keys).rename(columns={"cik": "reference_cik", "primary_exchange": "market"})
    query["query_id"] = query.query_hash
    group_map = groups_for(aliases, set(query.reference_cik))
    query["group"] = query.reference_cik.map(group_map)
    query["split"] = query.group.map(lambda g: "train" if int(rc.sha_text("context-split-v1|" + g)[:8], 16) / 2**32 < .6 else
                                     "validation" if int(rc.sha_text("context-split-v1|" + g)[:8], 16) / 2**32 < .8 else "test")
    query["reserved_split"] = query.split
    held_test = set(query.loc[query.split.eq("test"), "group"])
    held_dev = set(query.loc[query.split.eq("validation"), "group"])
    records = []
    counts = []
    for q in query.to_dict("records"):
        # Only genuine input fields are passed into blocking and feature generation.
        fields = {key: q[key] for key in ["ticker", "date", "name", "market"]}
        candidates = registry.candidates(fields)
        candidate_groups = {group_map[c] for c in candidates}
        split = q["split"]
        if split == "train" and candidate_groups & (held_dev | held_test): split = "purged_train"
        if split == "validation" and candidate_groups & held_test: split = "purged_validation"
        counts.append({"query_id": q["query_id"], "split_final": split, "candidate_count": len(candidates),
                       "reference_in_candidates": q["reference_cik"] in candidates})
        for owner in candidates:
            pair = registry.evidence_features(fields, owner)
            records.append({"query_id": q["query_id"], "split": split, "group": q["group"],
                            "candidate_group": group_map[owner], "label": int(owner == q["reference_cik"]), **pair})
    counts = pd.DataFrame(counts).set_index("query_id")
    query["split"] = query.query_id.map(counts.split_final)
    query["candidate_count"] = query.query_id.map(counts.candidate_count)
    query["reference_in_candidates"] = query.query_id.map(counts.reference_in_candidates)
    pairs = pd.DataFrame(records)
    for split in ["train", "validation", "test"]:
        part = query.loc[query.split.eq(split)]
        if len(part) < 50 or part.group.nunique() < 25:
            raise RuntimeError("Too few independently grouped queries; stop before any fit: " + split)
    if pairs.loc[pairs.split.eq("train"), "label"].sum() < 50: raise RuntimeError("Too few positive training pairs")
    if set(pairs.loc[pairs.split.eq("train"), "candidate_group"]) & (held_dev | held_test): raise RuntimeError("Heldout issuer entered supervised training")
    if set(pairs.loc[pairs.split.eq("validation"), "candidate_group"]) & held_test: raise RuntimeError("Test issuer entered policy validation")
    after = hashes(source_paths())
    if before != after: raise RuntimeError("Source changed during preparation")
    OUT.mkdir(parents=True)
    write(OUT / "protocol.json", PROTOCOL)
    write(OUT / "exclusions.json", exclusion_info)
    aliases.to_parquet(OUT / "catalog_aliases.parquet", index=False)
    claims.to_parquet(OUT / "catalog_claims.parquet", index=False)
    pd.DataFrame(sorted(group_map.items()), columns=["cik", "group"]).to_parquet(OUT / "catalog_groups.parquet", index=False)
    query.to_parquet(OUT / "queries.parquet", index=False)
    pairs.to_parquet(OUT / "candidate_pairs.parquet", index=False)
    summary = {}
    for split, frame in query.groupby("split"):
        summary[split] = {"queries": len(frame), "CIKs": int(frame.reference_cik.nunique()), "groups": int(frame.group.nunique()),
                          "candidate_pairs": int(frame.candidate_count.sum()), "candidate_coverage": float(frame.reference_in_candidates.mean()),
                          "no_candidates": int(frame.candidate_count.eq(0).sum()), "by_era": frame.era.value_counts().to_dict()}
    write(OUT / "cohort_counts.json", summary)
    write(OUT / "freeze.json", {"at": now(), "real_fits": 0, "real_predictions": 0,
         "sources": before, "code": hashes([ROOT / path for path in CODE]), "artifacts": hashes(list(OUT.iterdir())),
         "preserved": preserved(), "environment": {"python": platform.python_version(), "pandas": pd.__version__, "numpy": np.__version__}})
    print(json.dumps({"phase": "prepare", "counts": summary}))


def verify_freeze():
    data = json.loads((OUT / "freeze.json").read_text())
    for group in ["sources", "code", "artifacts", "preserved"]:
        for path, expected in data[group].items():
            if sha(ROOT / path) != expected: raise RuntimeError("Changed " + group + ": " + path)
    if json.loads((OUT / "protocol.json").read_text()) != PROTOCOL: raise RuntimeError("Protocol changed")
    return data


def load_data(split):
    query = pd.read_parquet(OUT / "queries.parquet")
    pairs = pd.read_parquet(OUT / "candidate_pairs.parquet")
    return query.loc[query.split.eq(split)].copy(), pairs.loc[pairs.split.eq(split)].copy()


def develop():
    verify_freeze()
    if (OUT / "development_started.json").exists(): raise RuntimeError("Development already started; no refit")
    write(OUT / "development_started.json", {"at": now()})
    _, train = load_data("train")
    model, parity = rc.fit(train)
    write(OUT / "model.json", model)
    write(OUT / "model_frozen.json", {"at": now(), "sha256": sha(OUT / "model.json"), "fit_calls": 1,
                                     "training_pairs": len(train), "portable_parity": parity})
    query, pairs = load_data("validation")
    ranked_ml = rc.ranked_queries(query, pairs, rc.predict(model, pairs))
    baselines = {}
    grid = []
    for weight in WEIGHTS:
        ranked = rc.ranked_queries(query, pairs, rc.rule_scores(pairs, weight))
        baselines[weight] = ranked
        grid.append({"weight": weight, "correct": int(ranked.top1_agreement.sum()),
                     "MRR": rc.metrics(ranked, {"accept_none": True})["MRR"]})
    chosen = max(grid, key=lambda row: (row["correct"], row["MRR"], -row["weight"]))["weight"]
    all_ranked = {"contextual_ML": ranked_ml, "context_rule": baselines[chosen], "name_rule": baselines[0.]}
    policies = {name: rc.select_policy(frame) for name, frame in all_ranked.items()}
    val_metrics = {name: rc.metrics(frame, policies[name]) for name, frame in all_ranked.items()}
    for name, frame in all_ranked.items(): frame.to_parquet(OUT / ("validation_" + name + ".parquet"), index=False)
    write(OUT / "decision.json", {"at": now(), "model_sha256": sha(OUT / "model.json"), "time_weight": chosen,
         "baseline_grid": grid, "policies": policies, "validation_metrics": val_metrics,
         "note": "DEV-only selection complete; no final query scores accessed"})
    verify_freeze()
    write(OUT / "development_completed.json", {"at": now(), "saved": hashes([OUT / p for p in ["model.json", "model_frozen.json", "decision.json"]])})
    print(json.dumps({"phase": "develop", "weight": chosen, "metrics": val_metrics, "policies": policies}))


def summary_from_saved(frames, decision):
    result = {"metrics": {name: rc.metrics(frame, decision["policies"][name]) for name, frame in frames.items()}}
    result["by_era"] = {}
    queries = pd.read_parquet(OUT / "queries.parquet", columns=["query_id", "era"]).set_index("query_id").era.to_dict()
    for name, frame in frames.items():
        part = frame.assign(era=frame.query_id.map(queries))
        result["by_era"][name] = {era: rc.metrics(sub, decision["policies"][name]) for era, sub in part.groupby("era")}
    ml, base = frames["contextual_ML"], frames["context_rule"]
    if ml.query_id.tolist() != base.query_id.tolist(): raise RuntimeError("Unpaired final queries")
    diff = ml.top1_agreement.to_numpy(int) - base.top1_agreement.to_numpy(int)
    units = [np.flatnonzero(ml.group.to_numpy() == group) for group in sorted(set(ml.group))]
    rng = np.random.default_rng(0)
    boot = []
    for _ in range(500):
        idx = np.concatenate([units[i] for i in rng.integers(0, len(units), len(units))])
        boot.append(float(diff[idx].mean()))
    result["paired_top1_difference"] = {"point": float(diff.mean()), "descriptive95pct": np.quantile(boot, [.025, .975]).tolist(), "resamples": 500}
    m, b = result["metrics"]["contextual_ML"], result["metrics"]["context_rule"]
    result["descriptive_improvement"] = bool(m["correct"] > b["correct"] or (m["correct"] == b["correct"] and
        m["source_mismatches_in_top20_assigned_reviews"] > b["source_mismatches_in_top20_assigned_reviews"]))
    result["decision"] = "Research-only source association/review prototype. No legal-identity, calibrated-probability, backtest gain or production adoption claim."
    return result


def final():
    verify_freeze()
    dev = json.loads((OUT / "development_completed.json").read_text())
    for path, expected in dev["saved"].items():
        if sha(ROOT / path) != expected: raise RuntimeError("Development decision changed")
    if (OUT / "final_started.json").exists(): raise RuntimeError("Final score batch already started; use replay")
    write(OUT / "final_started.json", {"at": now(), "decision_sha256": sha(OUT / "decision.json")})
    model = json.loads((OUT / "model.json").read_text())
    decision = json.loads((OUT / "decision.json").read_text())
    query, pairs = load_data("test")
    frames = {"contextual_ML": rc.ranked_queries(query, pairs, rc.predict(model, pairs)),
              "context_rule": rc.ranked_queries(query, pairs, rc.rule_scores(pairs, decision["time_weight"])),
              "name_rule": rc.ranked_queries(query, pairs, rc.rule_scores(pairs, 0.))}
    for name, frame in frames.items():
        accepted = rc.accepted_mask(frame, decision["policies"][name])
        frame["review_status"] = np.where(accepted, "SOURCE_SUPPORTED", "REVIEW")
        frame.to_parquet(OUT / ("final_" + name + ".parquet"), index=False)
        example = frame.copy()
        example["evidence"] = example.evidence.map(json.dumps)
        example.to_csv(OUT / ("final_" + name + ".csv"), index=False)
    summary = summary_from_saved(frames, decision)
    write(OUT / "summary.json", summary)
    verify_freeze()
    write(OUT / "completed.json", {"at": now(), "one_final_batch": True, "prior_artifacts_unchanged": True,
        "saved": hashes([OUT / p for p in ["summary.json", "decision.json", "model.json", "model_frozen.json", "development_completed.json",
                  "final_contextual_ML.parquet", "final_context_rule.parquet", "final_name_rule.parquet",
                  "final_contextual_ML.csv", "final_context_rule.csv", "final_name_rule.csv"]])})
    print(json.dumps({"phase": "final", "summary": summary}))


def replay():
    verify_freeze()
    completed = json.loads((OUT / "completed.json").read_text())
    for path, expected in completed["saved"].items():
        if sha(ROOT / path) != expected: raise RuntimeError("Saved experiment changed")
    frames = {name: pd.read_parquet(OUT / ("final_" + name + ".parquet")) for name in ["contextual_ML", "context_rule", "name_rule"]}
    decision = json.loads((OUT / "decision.json").read_text())
    if summary_from_saved(frames, decision) != json.loads((OUT / "summary.json").read_text()): raise RuntimeError("Saved arithmetic mismatch")
    print(json.dumps({"verified": True, "fits": 0, "new_model_scores": 0, "prior_artifacts_unchanged": True}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=["prepare", "develop", "final", "replay"], required=True)
    {"prepare": prepare, "develop": develop, "final": final, "replay": replay}[parser.parse_args().phase]()
