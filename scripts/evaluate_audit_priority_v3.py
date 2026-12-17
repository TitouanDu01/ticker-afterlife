"""Frozen review-priority experiment; prepare, authorized develop/final, replay."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import rapidfuzz
import sklearn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts"))
from ticker_afterlife import research_audit_priority_v3 as method
from ticker_afterlife import research_contextual as common
from evaluate_contextual_pilot import groups_for
from prepare_unseen_ml_round4 import alias_keys

OUT = ROOT / "data/experiments/audit_priority_pilot_v3"
V2 = ROOT / "data/experiments/contextual_issuer_pilot_v2"
ARCHIVE = ROOT / "data/validation/verified_sec_integration_20261115/baseline/data/release"
FAMILIES = ROOT / "data/experiments/round4_unseen/pool_historical_stock/family_components.parquet"
CODE = ["src/ticker_afterlife/research_audit_priority_v3.py", "scripts/evaluate_audit_priority_v3.py",
        "scripts/report_audit_priority_v3.py", "tests/test_audit_priority_v3.py",
        "src/ticker_afterlife/research_contextual.py", "src/ticker_afterlife/research_contextual_v2.py",
        "src/ticker_afterlife/research_lexical.py", "src/ticker_afterlife/ml.py", "src/ticker_afterlife/matching.py",
        "scripts/evaluate_contextual_pilot.py", "scripts/audit_contextual_feasibility.py",
        "scripts/prepare_unseen_ml_round4.py", "src/ticker_afterlife/symbols.py"]
PROTOCOL = {
    "version": 3, "task": "Learn which proposed issuer links deserve the first20record reviews",
    "source_label": "Fixed normalized SEC-only linker proposed CIK differs from query publisher native CIK. Source association only, not primary-adjudicated legal/security error.",
    "scope": "Historical native Massive market=stocks rows with type AND primary_exchange blank. This is underspecified vendor metadata, not CS/ADR/OTC or an operating-company census.",
    "scope_selection": "Initial inactive-cache alternative approved from input-only counts; then historical blank-type/venue discovery1554rows/1130CIKs prospectively chosen for real query-date context before linking/outcomes/freeze. Inactive reference pool remains untested/reserved.",
    "queries": "All fresh1554CIK-era actual rows, one lowestSHA perCIK/era/type/venue; cap2000byhash only if needed. Prior V1/V2 targets/candidateCIKs/aliases and known-family closure excluded. No source-error based sampling.",
    "hash_recipe": "sha256(('audit-priority-v3-feasibility|'+'|'.join(cik,ticker,date,name,primary_exchange,type)).encode()); original native strings except canonical CIK; dates=source lookup filename stems; era2003-09/2010-16/2017-21/2022-26",
    "clock": "Native quarterly date lookup is retrospective query context, not original publication, first/last trading or delisted_utc. No invented venue/type or investor-time claim.",
    "catalogue": "Immutable V2 SEC-only aliases/claims copied; no evolving release, Massive-derived candidates, new pending events or quarantine adjudications. Independent source clock types retained.",
    "linker": "FIXED before labels: all SEC ticker/exact-full/exact-core owners UNION top30distinctCIKs by full-name ratio andtop30bycore ratio cutoff40. Exact-full6 +exact-core3 +1.5full-ratio +core-ratio +.025date-proximity, divided11.525. No linker fit or label tuning.",
    "frozen_name_features": "Archived immutable raw_v2 andlexical_v3 models score fresh candidate/name pairs for disagreement features ONLY. Their trained/consumed target families are excluded. These feature inferences are not new reviewer fits or final review scores.",
    "features": method.FEATURES,
    "forbidden_features": ["reference CIK or candidate coverage", "rawCIK/ticker/company identifiers", "source_error labels", "collision_risk_score/reused flags", "legal-error inference from pending events"],
    "split": "SHA-family60TRAIN/20DEV/20TEST; all issuer eras together. Familiar distractors allowed; reserved target families excluded from earlier candidate comparisons by whole-query purges.",
    "purges": "Drop whole TRAIN query touching DEV/TEST target candidate family and whole DEV query touching TEST target family, using complete fixed K30union. No TEST misses removed.",
    "minimums": {"train_queries": 100, "train_source_errors": 20, "development_queries": 40, "development_source_errors": 10, "development_groups": 20, "test_queries": 40, "test_groups": 20},
    "no_test_error_gate": True,
    "reviewers": {"max_fits": 3, "options_in_tiebreak_order": list(method.OPTIONS), "LR": "C.1/C1, train-only StandardScaler,lbfgs3000iterations,seed0,noresampling/classbalancing", "tree": "max_depth3,min_samples_leaf10,seed0"},
    "training_labels": "Assigned queries only; unassigned rows have source_error missing, never fake negatives. A fixed unfitted linker creates genuine source-disagreement labels, so no in-sample trained-linker accuracy is used as the review target.",
    "baselines": {"report_all": list(method.BASELINES), "low_confidence": "1-normalized fixed-link score", "ambiguity": "1-link margin +.25log exact-core owner count", "composite_conflict": "2frozen-model disagreement +raw-vs-linker +lexical-vs-linker +unsupported-ticker +legal/digit/class conflicts +.5log ticker-date gap +.5log exact-core owners +1-margin"},
    "selection": "DEV source mismatches found at20, then average precision on assigned rows, then predeclared option order LR.1/LR1/tree. Strongest baseline similarly DEV-only in named order. Exactly3fits, no subsequent tuning/refits.",
    "budget": "20RECORDS. All unassigned mandatory reviews sorted query_hash FIRST for every method; consume same slots with NO source-error credit. Remaining slots assigned rows descendingrisk, thenquery_hash. Distinct families reported separately, never call20rows20companies.",
    "metrics": ["source mismatches found/20 total row checks", "same-cost random expected yield", "source mismatch recall", "assigned-only error AP", "all-query/candidate availability", "mandatory review cost", "distinct reviewed families", "era diagnostics", "500pairedfamily bootstrap fromsaved scores"],
    "interpretation": "No automatic acceptance or deployment criterion. All links still need evidence review. Review benefit must beat the DEV-selected strong baseline on a new untouched final, with uncertainty; no before/after comparison to consumed V2final.",
    "authorization": "Root reviews preparation before any reviewerfit; separately reviews DEV decision before one final batch. Replay/report only saved arithmetic, no new prediction.",
}


def now(): return datetime.now(timezone.utc).isoformat()
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path, value): Path(path).write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False), encoding="utf-8")
def hashes(paths): return {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(set(paths)) if p.is_file()}


def preserved():
    files = []
    for folder in (ROOT / "data/experiments").iterdir():
        if folder.is_dir() and folder != OUT:
            files += [p for p in folder.rglob("*") if p.is_file()]
    return hashes(files)


def snapshots():
    folder = OUT / "input_snapshot"; folder.mkdir(exist_ok=True)
    pairs = [(V2 / "catalog_aliases.parquet", "SEC_aliases.parquet"), (V2 / "catalog_claims.parquet", "SEC_claims.parquet"),
             (ARCHIVE / "name_model_raw_v2.json", "name_model_raw_v2.json"),
             (ARCHIVE / "name_model_lexical_v3.json", "name_model_lexical_v3.json")]
    for original, filename in pairs:
        target = folder / filename
        before = sha(original)
        if target.exists():
            if sha(target) != before: raise RuntimeError("Existing snapshot differs")
        else: shutil.copyfile(original, target)
        if sha(target) != before or sha(original) != before: raise RuntimeError("Source changed during snapshot")
    return folder


def guards(aliases):
    cache = json.loads((OUT / "score_blind_exclusion_cache.json").read_text())
    blocked, names = set(cache["blocked_ciks"]), set(cache["blocked_aliases"])
    by = {}
    for owner, name in aliases[["cik", "name"]].itertuples(index=False, name=None): by.setdefault(owner, set()).update(alias_keys(name))
    families = pd.read_parquet(FAMILIES, columns=["cik", "component_id"]).astype(str)
    owner = families.set_index("cik").component_id.to_dict(); members = families.groupby("component_id").cik.agg(set).to_dict()
    for iteration in range(25):
        before = len(blocked), len(names)
        blocked.update(c for c, keys in by.items() if keys & names)
        for family in {owner[c] for c in blocked if c in owner}: blocked.update(members[family])
        for c in blocked: names.update(by.get(c, set()))
        if before == (len(blocked), len(names)): break
    else: raise RuntimeError("Exclusion closure did not converge")
    return blocked, names


def prepare():
    if (OUT / "freeze.json").exists(): raise RuntimeError("Do not replace frozen review experiment")
    if not all((ROOT / f).is_file() for f in CODE): raise RuntimeError("Complete scripts and tests before freeze")
    folder = snapshots()
    source_paths = list(folder.glob("*")) + list((ROOT / "data/raw/massive_hist").glob("*.parquet")) + [FAMILIES]
    source_paths += [OUT / n for n in ["untouched_type_venue_pool.parquet", "score_blind_exclusion_cache.json"]]
    before, code_before = hashes(source_paths), hashes([ROOT / f for f in CODE])
    aliases, claims = pd.read_parquet(folder / "SEC_aliases.parquet"), pd.read_parquet(folder / "SEC_claims.parquet")
    blocked, names = guards(aliases)
    pool = pd.read_parquet(OUT / "untouched_type_venue_pool.parquet")
    query = pool.loc[pool.type.eq("") & pool.primary_exchange.eq("") & pool.market.eq("stocks") & ~pool.cik.isin(blocked)].copy()
    query = query.loc[~query.name.map(lambda name: bool(alias_keys(name) & names))].sort_values("query_hash").head(2000).reset_index(drop=True)
    query = query.rename(columns={"cik": "reference_cik", "market": "native_market"})
    query["query_id"] = query.query_hash
    group_map = groups_for(aliases, set(query.reference_cik))
    query["group"] = query.reference_cik.map(group_map)
    def split(group):
        value = int(common.sha_text("audit-priority-family-v3|" + group)[:8], 16) / 2**32
        return "train" if value < .6 else "development" if value < .8 else "test"
    query["split"] = query.group.map(split); query["reserved_split"] = query.split
    test = set(query.loc[query.split.eq("test"), "group"]); dev = set(query.loc[query.split.eq("development"), "group"])
    catalog = method.Catalog(aliases, claims, json.loads((folder / "name_model_raw_v2.json").read_text()), json.loads((folder / "name_model_lexical_v3.json").read_text()))
    rows, pairs = [], []
    for index, q in enumerate(query.to_dict("records")):
        result = catalog.link({key: q[key] for key in ["name", "ticker", "date"]})
        groups = {group_map[c] for c in result["candidate_ciks"]}
        final_split = q["split"]
        if final_split == "train" and groups & (dev | test): final_split = "purged_train"
        if final_split == "development" and groups & test: final_split = "purged_development"
        for c in result["candidate_ciks"]: pairs.append(dict(query_id=q["query_id"], split=final_split, candidate_cik=c, candidate_group=group_map[c]))
        covered = q["reference_cik"] in result["candidate_ciks"]
        error = int(result["proposed_cik"] != q["reference_cik"]) if result["assigned"] else None
        rows.append({**q, **result, "split": final_split, "reference_in_candidates": covered, "source_error": error})
        if index % 100 == 0: print(json.dumps({"prepared_queries": index, "total": len(query)}), flush=True)
    observations, membership = pd.DataFrame(rows), pd.DataFrame(pairs)
    observations["source_error"] = observations.source_error.astype("Int64")
    if set(membership.loc[membership.split.eq("train"), "candidate_group"]) & (test | dev): raise RuntimeError("Reserved target in review training inputs")
    if set(membership.loc[membership.split.eq("development"), "candidate_group"]) & test: raise RuntimeError("Test target in review development")
    counts = {}
    for name, part in observations.groupby("split"):
        counts[name] = dict(queries=len(part), families=int(part.group.nunique()), CIKs=int(part.reference_cik.nunique()),
                            assigned=int(part.assigned.sum()), unassigned=int((~part.assigned).sum()),
                            candidate_coverage=float(part.reference_in_candidates.mean()), by_era=part.era.value_counts().to_dict())
        if name != "test": counts[name]["source_errors"] = int(part.source_error.sum())
    minimums = PROTOCOL["minimums"]
    for name in ["train", "development", "test"]:
        part = counts.get(name, {})
        if part.get("queries", 0) < minimums[name + "_queries"]: raise RuntimeError("Too few queries: " + name)
        if name != "train" and part["families"] < minimums[name + "_groups"]: raise RuntimeError("Too few families: " + name)
        if name != "test" and part["source_errors"] < minimums[name + "_source_errors"]: raise RuntimeError("Too few train/DEV source errors: " + name)
    if before != hashes(source_paths) or code_before != hashes([ROOT / f for f in CODE]): raise RuntimeError("Input/code changed during preparation")
    observations.to_parquet(OUT / "observations.parquet", index=False); membership.to_parquet(OUT / "candidate_membership.parquet", index=False)
    pd.DataFrame(sorted(group_map.items()), columns=["cik", "group"]).to_parquet(OUT / "catalog_groups.parquet", index=False)
    write(OUT / "protocol.json", PROTOCOL); write(OUT / "cohort_counts.json", counts)
    write(OUT / "exclusions.json", {"blocked_CIKs": len(blocked), "blocked_alias_keys": len(names), "V1_V2_guard_maintained": True})
    write(OUT / "feature_construction.json", {"fixed_linker_fits": 0, "reviewer_fits": 0, "reviewer_predictions": 0,
                                               "frozen_name_pair_feature_inferences": 2 * len(catalog._pair_cache),
                                               "models": {n: sha(folder / n) for n in ["name_model_raw_v2.json", "name_model_lexical_v3.json"]}})
    write(OUT / "freeze.json", {"at": now(), "reviewer_fits": 0, "reviewer_predictions": 0, "sources": before, "code": code_before,
                                "artifacts": hashes(list(OUT.glob("*"))), "preserved": preserved(),
                                "environment": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__, "sklearn": sklearn.__version__, "rapidfuzz": rapidfuzz.__version__}})
    print(json.dumps({"prepared": True, "counts": counts, "freeze_sha256": sha(OUT / "freeze.json")}), flush=True)


def verify():
    f = json.loads((OUT / "freeze.json").read_text())
    for section in ["sources", "code", "artifacts", "preserved"]:
        for name, value in f[section].items():
            if sha(ROOT / name) != value: raise RuntimeError("Changed frozen file: " + name)
    if json.loads((OUT / "protocol.json").read_text()) != PROTOCOL: raise RuntimeError("Registered design changed")
    return f


def authorize(stage):
    path = OUT / (stage + "_authorized.json")
    if not path.exists(): raise RuntimeError("Integrator must authorize " + stage)
    item = json.loads(path.read_text())
    if item.get("freeze_sha256") != sha(OUT / "freeze.json"): raise RuntimeError("Wrong authorization freeze")
    if stage == "final" and item.get("decision_sha256") != sha(OUT / "decision.json"): raise RuntimeError("Wrong final decision authorization")


def load(split):
    d = pd.read_parquet(OUT / "observations.parquet")
    return d.loc[d.split.eq(split)].reset_index(drop=True)


def criterion(metrics):
    return metrics["source_mismatches_found"], metrics["average_precision_assigned"] or 0.


def develop():
    verify(); authorize("development")
    if (OUT / "development_started.json").exists(): raise RuntimeError("Registered reviewer development already started")
    write(OUT / "development_started.json", {"at": now(), "max_fits": 3})
    training, development = load("train"), load("development")
    options, baselines = [], []
    for option in method.OPTIONS:
        model, parity = method.fit(training, option); filename = "model_" + option + ".json"
        write(OUT / filename, model)
        scores = method.predict(model, development)
        metric = method.metrics(development, scores)
        development.assign(review_score=scores).to_parquet(OUT / ("development_" + option + ".parquet"), index=False)
        options.append(dict(option=option, model=filename, metrics=metric, parity=parity))
    for name in method.BASELINES:
        baselines.append(dict(name=name, metrics=method.metrics(development, method.baseline_scores(development, name))))
    chosen = max(options, key=lambda x: (*criterion(x["metrics"]), -method.OPTIONS.index(x["option"])))
    baseline = max(baselines, key=lambda x: (*criterion(x["metrics"]), -method.BASELINES.index(x["name"])))
    write(OUT / "decision.json", {"at": now(), "reviewer_fits": 3, "final_review_scores": 0, "options": options,
                                  "baselines": baselines, "selected": chosen, "selected_baseline": baseline,
                                  "selected_model_sha256": sha(OUT / chosen["model"])})
    verify()
    write(OUT / "development_completed.json", {"at": now(), "saved": hashes(list(OUT.glob("model_*.json")) + [OUT / "decision.json"])})
    print(json.dumps({"selected": chosen, "baseline": baseline, "decision_sha256": sha(OUT / "decision.json")}), flush=True)


def summarize(frame, score_map, selected_baseline):
    result = {"metrics": {name: method.metrics(frame, score) for name, score in score_map.items()}, "selected_baseline": selected_baseline}
    result["by_era"] = {name: {era: method.metrics(part, np.asarray(score)[part.index]) for era, part in frame.groupby("era")} for name, score in score_map.items()}
    groups = [np.flatnonzero(frame.group.to_numpy() == g) for g in sorted(set(frame.group))]
    rng = np.random.default_rng(0); differences = []
    for _ in range(500):
        index = np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        part = frame.iloc[index].reset_index(drop=True)
        a = method.metrics(part, np.asarray(score_map["review_ML"])[index])["source_mismatches_found"]
        b = method.metrics(part, np.asarray(score_map[selected_baseline])[index])["source_mismatches_found"]
        differences.append(a - b)
    result["paired_review_yield_difference"] = {"point": result["metrics"]["review_ML"]["source_mismatches_found"] - result["metrics"][selected_baseline]["source_mismatches_found"], "descriptive95pct": np.quantile(differences, [.025, .975]).tolist(), "family_resamples": 500}
    result["interpretation"] = "Source-CIK disagreements in20record reviews, not legal-error proof,20independentcompanies or measured financial benefit. Unassigned reviews cost slots without error credit. No cross-cohort comparison to V2final."
    return result


def final():
    verify(); authorize("final")
    if (OUT / "final_started.json").exists(): raise RuntimeError("Final already consumed; replay saved results")
    done = json.loads((OUT / "development_completed.json").read_text())
    for name, value in done["saved"].items():
        if sha(ROOT / name) != value: raise RuntimeError("Development choice changed")
    decision = json.loads((OUT / "decision.json").read_text()); chosen = decision["selected"]
    write(OUT / "final_started.json", {"at": now(), "decision_sha256": sha(OUT / "decision.json")})
    frame = load("test"); model = json.loads((OUT / chosen["model"]).read_text())
    score_map = {"review_ML": method.predict(model, frame)}
    score_map.update({name: method.baseline_scores(frame, name) for name in method.BASELINES})
    saved = frame.copy()
    for name, score in score_map.items():
        saved["risk_" + name] = score
        queue = method.queue(frame, score); queue["evidence"] = queue.evidence.map(json.dumps)
        queue.to_csv(OUT / ("final_queue_" + name + ".csv"), index=False)
    saved.to_parquet(OUT / "final_saved_scores.parquet", index=False)
    write(OUT / "summary.json", summarize(frame, score_map, decision["selected_baseline"]["name"]))
    verify()
    write(OUT / "completed.json", {"at": now(), "one_final_batch": True, "saved": hashes([OUT / "final_saved_scores.parquet", OUT / "summary.json", OUT / "decision.json"] + list(OUT.glob("final_queue_*.csv")))})
    print((OUT / "summary.json").read_text(), flush=True)


def replay():
    verify(); done = json.loads((OUT / "completed.json").read_text())
    for name, value in done["saved"].items():
        if sha(ROOT / name) != value: raise RuntimeError("Saved review results changed")
    frame = pd.read_parquet(OUT / "final_saved_scores.parquet")
    scores = {name: frame["risk_" + name].to_numpy() for name in ["review_ML", *method.BASELINES]}
    decision = json.loads((OUT / "decision.json").read_text())
    if summarize(frame, scores, decision["selected_baseline"]["name"]) != json.loads((OUT / "summary.json").read_text()): raise RuntimeError("Saved review arithmetic differs")
    print(json.dumps({"saved_replay_verified": True, "reviewer_fits": 0, "new_reviewer_scores": 0}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument("--phase", choices=["prepare", "develop", "final", "replay"], required=True)
    {"prepare": prepare, "develop": develop, "final": final, "replay": replay}[parser.parse_args().phase]()
