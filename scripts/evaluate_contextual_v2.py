"""Registered XASE stress experiment: prepare, authorized develop/final, replay.

No fit or test scoring is possible without a separate integrator authorization
matching the frozen inputs. Previous experiment files are never modified.
"""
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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from ticker_afterlife import research_contextual_v2 as method
from ticker_afterlife import research_contextual as previous
import audit_contextual_feasibility as original_inputs
from evaluate_contextual_pilot import groups_for

OUT = ROOT / "data/experiments/contextual_issuer_pilot_v2"
BASE = ROOT / "data/validation/verified_sec_integration_20261115/baseline/data/release"
ADDITIONS = ROOT / "data/validation/sec_additions_20261115"
CODE = ["src/ticker_afterlife/research_contextual_v2.py", "scripts/evaluate_contextual_v2.py",
        "scripts/report_contextual_v2.py", "tests/test_contextual_v2.py",
        "src/ticker_afterlife/research_contextual.py", "src/ticker_afterlife/research_lexical.py",
        "src/ticker_afterlife/matching.py", "src/ticker_afterlife/ml.py",
        "scripts/audit_contextual_feasibility.py", "scripts/evaluate_contextual_pilot.py",
        "scripts/prepare_unseen_ml_round4.py", "src/ticker_afterlife/symbols.py"]
PROTOCOL = {
    "version": 2,
    "scope": "Prospectively reserved XASE (NYSE American/AMEX) external-exchange stress study ONLY",
    "initial_dead_end": "All fresh XNYS/XNAS targets were consumed in V1; zero remain. Never relax prior exclusions or rescore V1.",
    "score_blind_gate": "XASE478real issuer-era queries/261CIKs >=200queries/80CIKs. No OTC observations survive. XASE only.",
    "query_publisher": "Native actual Massive/Polygon CS/ADRC uppercase1-5letter XASE rows. Publisher wholly withheld from candidate features/history.",
    "query_sampling": "All eligible XASE rows in frozen score-blind pool; one lowestSHA actual row perCIK/era; cap1200only byquerySHA, not outcomes. All eras of a family remain together.",
    "source_scope": "Retrospective current/former SEC aliases, actual SEC snapshot points and soft report-year own-filer mentions. No investor-time forecast, legal/security identity or complete market coverage.",
    "catalogue": "Stable preintegration SEC catalogue plus explicit accepted276profiles/237former names/493current observations. Current profiles with blanktickers supply filer-name hypotheses, not listing proof. Quarantined leads excluded.",
    "freshness": "All old name/reuse exclusions plus every V1 query and candidate CIK and consumed aliases; full known alias/family closure. Candidates may be familiar distractors; target families are new.",
    "split": "Deterministic SHA-family split60/20/20. All eras together; no chronological prediction claim. Actual date points never become continuous validity.",
    "purging": "Before any fit, remove WHOLE TRAIN queries touching reservedDEV/TEST target candidates; remove WHOLE DEV queries touching TEST target candidates, using largest K30 union. Never alter candidate sets or remove TEST misses.",
    "minimums": {"train_queries": 100, "validation_queries": 40, "validation_groups": 20, "test_queries": 40, "test_groups": 20},
    "blocking": "Union all SEC exact ticker owners, all exact normalized full/core-name owners, topKdistinctCIKs by normalized full-string ratio and topKby normalized core-string ratio; cutoff40. K10/30, no gold injection. Distinct issuers, not first10aliases.",
    "null": "One NULL hypothesis with retrieval-derived features. Its training label is reference absent from candidate set. NULLwinner=abstention, ALWAYS incorrect for issuer-assignment count. Report correctunknown rejection and rejectedpossiblecorrectlinks separately.",
    "features": method.FEATURES,
    "learners": {"K": [10, 30], "C": [.1, 1.], "maximum_real_fits": 4, "algorithm": "train-only weighted StandardScaler+LogisticRegression lbfgs maxiter3000 seed0; each query totalweight1; no balancing or resampling"},
    "selection": "DEV-only lexicographic correct issuer assignments, fewer wrong assignments, issuer-hypothesisMRR, smallerK,C. No further refits. Four options maximum.",
    "baselines": "Normalized strict-full-name equality dominates core equality, which dominates full-string similarity; tiny date/venue tie-break. Also fuzzy-context weights0,.25,.5,.75. Select strongest onDEV. Primary comparison same selectedMLK; report overall bestDEV rule separately.",
    "review": "Same finite126DEV score/margin policies asV1: >=50accepted queries,>=25groups,>=99%empirical sourceagreement, otherwise acceptnone. NULL and name-only hypotheses cannotautoaccept. These are uncalibrated scores, never legal probabilities.",
    "metrics": ["all-query sourceCIK identity agreement (NULLwrong)", "candidate coverage", "wrongassigned/unassigned", "falseaccepted source links andcoverage", "correctunknown abstentions", "rejectedreferenceavailable andbestrealcorrect", "source mismatches at20assigned checks", "byera", "500pairedfamily bootstrap"],
    "comparison_limits": "Different external exchange cohort; no direct V1/V2accuracy improvement or legal/backtest-gain claim. No expected gain, adoption or success promised.",
    "authorization": "Integrator reviews frozen preparation before develop; integrator reviews DEV decision before once-only final. Replay reads saved predictions only.",
}


def now(): return datetime.now(timezone.utc).isoformat()
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path, value): Path(path).write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False), encoding="utf-8")
def hashes(paths): return {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(set(paths)) if p.is_file()}


def preserved():
    paths = []
    for folder in (ROOT / "data/experiments").iterdir():
        if folder.is_dir() and folder.name != OUT.name:
            paths.extend(p for p in folder.rglob("*") if p.is_file())
    return hashes(paths)


def snapshot_inputs():
    dest = OUT / "input_snapshot"
    dest.mkdir(exist_ok=True)
    files = [BASE / n for n in ["sec_issuers.parquet", "sec_name_history.parquet", "tenk_symbol_mentions.parquet"]]
    files += [ADDITIONS / n for n in ["transfer_manifest.json", "accepted_current_observations.csv",
                                     "verified_issuer_profiles.csv", "native_former_names.csv"]]
    for path in files:
        target = dest / path.name
        if target.exists():
            if sha(path) != sha(target): raise RuntimeError("Existing snapshot differs: " + path.name)
        else:
            shutil.copyfile(path, target)
    transfer = json.loads((dest / "transfer_manifest.json").read_text())
    for item in transfer["files"]:
        target = dest / item["path"]
        if target.exists() and sha(target) != item["sha256"]:
            raise RuntimeError("Accepted SEC transfer changed")
    return dest


def aliases_from(dest):
    profiles = pd.read_parquet(dest / "sec_issuers.parquet", columns=["cik", "name"])
    former = pd.read_parquet(dest / "sec_name_history.parquet", columns=["cik", "name"])
    added = pd.read_csv(dest / "verified_issuer_profiles.csv", dtype=str, keep_default_na=False)
    added_former = pd.read_csv(dest / "native_former_names.csv", dtype=str, keep_default_na=False)
    result = pd.concat([profiles.assign(role="current"), former.assign(role="former"),
                        added[["cik", "name"]].assign(role="current"), added_former[["cik", "name"]].assign(role="former")], ignore_index=True).fillna("")
    result["cik"] = result.cik.map(previous.cik)
    result = result.loc[result.cik.ne("") & result.name.str.strip().ne("")].copy()
    result["source_family"] = "SEC"
    result["evidence"] = [f"https://data.sec.gov/submissions/CIK{int(c):010d}.json" for c in result.cik]
    return result.drop_duplicates(["cik", "name", "role"]).reset_index(drop=True)


def claims_from(dest):
    chunks = []
    for path in sorted((ROOT / "data/raw/snap/sec_daily").glob("*.parquet")):
        d = pd.read_parquet(path, columns=["ticker", "cik", "exchange"]).fillna("")
        d["cik"] = d.cik.map(previous.cik)
        d["date"] = path.stem
        chunks.append(d)
    d = pd.concat(chunks, ignore_index=True)
    rows = []
    for (ticker, owner, venue), part in d.groupby(["ticker", "cik", "exchange"], sort=False):
        points = sorted(set(part.date))
        rows.append(dict(ticker=str(ticker), cik=owner, start=points[0], end=points[-1], venue=venue,
                         clock="snapshot_points", dates=points, source_family="SEC", evidence="data/raw/snap/sec_daily"))
    tenk = pd.read_parquet(dest / "tenk_symbol_mentions.parquet").fillna("")
    tenk["cik"] = tenk.cik.map(previous.cik)
    tenk = tenk.loc[~tenk.sentence.str.contains(original_inputs.FORMER) & tenk.cik.ne("")
                    & tenk.ticker.str.fullmatch(r"[A-Z]{1,5}(?:\.[A-Z])?")].drop_duplicates(["cik", "year", "ticker"])
    tenk = tenk.loc[tenk.groupby(["year", "ticker"]).cik.transform("nunique").eq(1)]
    for row in tenk.to_dict("records"):
        rows.append(dict(ticker=row["ticker"], cik=row["cik"], start=f"{row['year']}-01-01", end=f"{row['year']}-12-31",
                         venue="", clock="report_year", dates=[], source_family="SEC",
                         evidence="SEC-10K-report-year#" + str(row["file"])))
    added = pd.read_csv(dest / "accepted_current_observations.csv", dtype=str, keep_default_na=False)
    venue_column = "resolved_exchange" if "resolved_exchange" in added else "exchange"
    for row in added.to_dict("records"):
        day = row["observed_at_utc"][:10]
        rows.append(dict(ticker=row["ticker"], cik=previous.cik(row["cik"]), start=day, end=day,
                         venue=row[venue_column], clock="snapshot_points", dates=[day],
                         source_family="SEC", evidence=row["source_url"]))
    return pd.DataFrame(rows)


def expanded_exclusions(aliases):
    cache = json.loads((OUT / "score_blind_exclusion_cache.json").read_text())
    blocked, keys = set(cache["blocked_ciks"]), set(cache["blocked_aliases"])
    by = {}
    for c, name in aliases[["cik", "name"]].itertuples(index=False, name=None):
        by.setdefault(c, set()).update(original_inputs.alias_keys(name))
    family = pd.read_parquet(ROOT / "data/experiments/round4_unseen/pool_historical_stock/family_components.parquet", columns=["cik", "component_id"]).astype(str)
    owner = family.set_index("cik").component_id.to_dict()
    members = family.groupby("component_id").cik.agg(set).to_dict()
    for iteration in range(25):
        before = len(blocked), len(keys)
        blocked.update(c for c, names in by.items() if names & keys)
        for group in {owner[c] for c in blocked if c in owner}: blocked.update(members[group])
        for c in blocked: keys.update(by.get(c, set()))
        if before == (len(blocked), len(keys)): break
    else: raise RuntimeError("Freshness closure failed")
    return blocked, keys, {"blocked_CIKs": len(blocked), "blocked_alias_keys": len(keys),
                           "V1_consumed_CIKs": cache["v1_consumed_ciks"], "added_alias_closure_iterations": iteration + 1}


def prepare():
    if (OUT / "freeze.json").exists(): raise RuntimeError("Refuse to overwrite frozen V2")
    if not all((ROOT / f).is_file() for f in CODE): raise RuntimeError("Complete code/tests/report driver before freeze")
    dest = snapshot_inputs()
    aliases, claims = aliases_from(dest), claims_from(dest)
    blocked, keys, exclusion_info = expanded_exclusions(aliases)
    query = pd.read_parquet(OUT / "score_blind_venue_pool.parquet")
    query = query.loc[query.primary_exchange.eq("XASE") & ~query.cik.isin(blocked)].copy()
    query = query.loc[~query.name.map(lambda name: bool(original_inputs.alias_keys(name) & keys))].copy()
    query = query.sort_values("query_hash").head(1200).reset_index(drop=True)
    query = query.rename(columns={"cik": "reference_cik", "primary_exchange": "market"})
    query["query_id"] = query.query_hash
    group_map = groups_for(aliases, set(query.reference_cik))
    query["group"] = query.reference_cik.map(group_map)
    def split(g):
        fraction = int(previous.sha_text("context-external-XASE-v2|" + g)[:8], 16) / 2**32
        return "train" if fraction < .6 else "validation" if fraction < .8 else "test"
    query["split"] = query.group.map(split)
    query["reserved_split"] = query.split
    test_groups = set(query.loc[query.split.eq("test"), "group"])
    dev_groups = set(query.loc[query.split.eq("validation"), "group"])
    registry = method.Registry(aliases, claims.loc[claims.cik.isin(aliases.cik)].copy())
    records = []
    counts = []
    for position, q in enumerate(query.to_dict("records")):
        fields = {k: q[k] for k in ["ticker", "date", "name", "market"]}
        small, large = set(registry.candidates(fields, 10)), registry.candidates(fields, 30)
        if not small <= set(large): raise RuntimeError("Non-nested retrieval")
        candidate_groups = {group_map[c] for c in large}
        target_split = q["split"]
        if target_split == "train" and candidate_groups & (test_groups | dev_groups): target_split = "purged_train"
        if target_split == "validation" and candidate_groups & test_groups: target_split = "purged_validation"
        counts.append((q["query_id"], target_split, len(small), len(large)))
        for owner in large:
            records.append(dict(query_id=q["query_id"], group=q["group"], split=target_split,
                                candidate_group=group_map[owner], label=int(owner == q["reference_cik"]),
                                in_k10=owner in small, **registry.evidence_features(fields, owner)))
        if position % 50 == 0: print(json.dumps({"prepared_queries": position, "total": len(query)}), flush=True)
    count_frame = pd.DataFrame(counts, columns=["query_id", "final_split", "k10_count", "k30_count"]).set_index("query_id")
    query["split"] = query.query_id.map(count_frame.final_split)
    pairs = pd.DataFrame(records)
    for c in query.reference_cik:
        if c in blocked: raise RuntimeError("Consumed target entered new study")
    if set(pairs.loc[pairs.split.eq("train"), "candidate_group"]) & (test_groups | dev_groups): raise RuntimeError("Reserved target entered training candidates")
    if set(pairs.loc[pairs.split.eq("validation"), "candidate_group"]) & test_groups: raise RuntimeError("Test target entered development candidates")
    summary = {}
    for s, frame in query.groupby("split"):
        pp = pairs.loc[pairs.split.eq(s)]
        summary[s] = {"queries": len(frame), "CIKs": int(frame.reference_cik.nunique()), "groups": int(frame.group.nunique()), "by_era": frame.era.value_counts().to_dict()}
        for k in method.KS:
            part = pp if k == 30 else pp.loc[pp.in_k10]
            covered = set(part.loc[part.label.eq(1), "query_id"])
            summary[s][f"K{k}_candidate_coverage"] = len(covered) / len(frame)
            summary[s][f"K{k}_pairs"] = len(part)
    minimums = PROTOCOL["minimums"]
    for s in ["train", "validation", "test"]:
        if summary.get(s, {}).get("queries", 0) < minimums[s + "_queries"]:
            raise RuntimeError("Pre-fit minimum queries failed: " + s)
        if s != "train" and summary[s]["groups"] < minimums[s + "_groups"]:
            raise RuntimeError("Pre-fit minimum groups failed: " + s)
    query.to_parquet(OUT / "queries.parquet", index=False)
    pairs.to_parquet(OUT / "candidate_pairs.parquet", index=False)
    aliases.to_parquet(OUT / "catalog_aliases.parquet", index=False)
    registry.claims.to_parquet(OUT / "catalog_claims.parquet", index=False)
    pd.DataFrame(sorted(group_map.items()), columns=["cik", "group"]).to_parquet(OUT / "catalog_groups.parquet", index=False)
    write(OUT / "protocol.json", PROTOCOL)
    write(OUT / "exclusions.json", exclusion_info)
    write(OUT / "cohort_counts.json", summary)
    source_paths = list(dest.glob("*")) + list((ROOT / "data/raw/massive_hist").glob("*.parquet")) + list((ROOT / "data/raw/snap/sec_daily").glob("*.parquet"))
    source_paths += [ROOT / "data/experiments/round4_unseen/pool_historical_stock/family_components.parquet"]
    write(OUT / "freeze.json", {"at": now(), "real_fits": 0, "real_predictions": 0, "scope": "XASE only",
                                "sources": hashes(source_paths), "code": hashes([ROOT / p for p in CODE]),
                                "artifacts": hashes(list(OUT.glob("*"))), "preserved": preserved(),
                                "environment": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__}})
    print(json.dumps({"prepared": True, "counts": summary, "freeze_sha256": sha(OUT / "freeze.json")}), flush=True)


def verify_freeze():
    freeze = json.loads((OUT / "freeze.json").read_text())
    for section in ["sources", "code", "artifacts", "preserved"]:
        for name, expected in freeze[section].items():
            if sha(ROOT / name) != expected: raise RuntimeError("Frozen file changed: " + name)
    if json.loads((OUT / "protocol.json").read_text()) != PROTOCOL: raise RuntimeError("Protocol changed")
    return freeze


def load(split, k):
    query = pd.read_parquet(OUT / "queries.parquet")
    query = query.loc[query.split.eq(split)].copy()
    pairs = pd.read_parquet(OUT / "candidate_pairs.parquet")
    pairs = pairs.loc[pairs.split.eq(split) & (pairs.in_k10 if k == 10 else True)].copy()
    return query, method.add_null_rows(query, pairs)


def authorize(stage):
    approval = OUT / (stage + "_authorized.json")
    if not approval.exists(): raise RuntimeError("Integrator must review and authorize " + stage)
    content = json.loads(approval.read_text())
    if content.get("freeze_sha256") != sha(OUT / "freeze.json"): raise RuntimeError("Authorization refers to a different freeze")
    if stage == "final" and content.get("decision_sha256") != sha(OUT / "decision.json"): raise RuntimeError("Final authorization refers to another DEV decision")


def criterion(metric):
    return metric["correct_issuer_assignments"], -metric["wrong_assigned"], metric["MRR_issuer_hypotheses"]


def develop():
    verify_freeze(); authorize("development")
    if (OUT / "development_started.json").exists(): raise RuntimeError("Four-option development was already started")
    write(OUT / "development_started.json", {"at": now(), "max_real_fits": 4})
    learners, rules = [], []
    for k in method.KS:
        _, training = load("train", k)
        query, dev = load("validation", k)
        for c in method.CS:
            model, parity = method.fit(training, c)
            model_name = f"model_K{k}_C{c:g}.json"
            write(OUT / model_name, model)
            ranked = method.rank(query, dev, method.predict(model, dev))
            policy = method.select_policy(ranked)
            metric = method.metrics(ranked, policy)
            ranked.to_parquet(OUT / f"validation_K{k}_C{c:g}.parquet", index=False)
            learners.append(dict(K=k, C=c, model=model_name, parity=parity, metrics=metric, policy=policy))
        for kind, weight in [("normalized_full", 0.)] + [("fuzzy_context", w) for w in [0., .25, .5, .75]]:
            ranked = method.rank(query, dev, method.rule_scores(dev, kind, weight))
            policy = method.select_policy(ranked)
            rules.append(dict(K=k, kind=kind, time_weight=weight, metrics=method.metrics(ranked, policy), policy=policy))
    chosen = max(learners, key=lambda x: (*criterion(x["metrics"]), -x["K"], -x["C"]))
    same = max((x for x in rules if x["K"] == chosen["K"]), key=lambda x: (*criterion(x["metrics"]), x["kind"] == "normalized_full", -x["time_weight"]))
    overall = max(rules, key=lambda x: (*criterion(x["metrics"]), -x["K"], x["kind"] == "normalized_full", -x["time_weight"]))
    write(OUT / "decision.json", {"at": now(), "learners": learners, "rules": rules, "selected_ML": chosen,
                                  "same_K_baseline": same, "overall_baseline": overall,
                                  "real_fits": 4, "final_predictions": 0, "model_sha256": sha(OUT / chosen["model"])})
    verify_freeze()
    write(OUT / "development_completed.json", {"at": now(), "decision_sha256": sha(OUT / "decision.json"),
                                                "saved": hashes(list(OUT.glob("model_*.json")) + [OUT / "decision.json"])})
    print(json.dumps({"developed": True, "chosen": chosen, "same_K_baseline": same, "overall_baseline": overall}), flush=True)


def summarize(frames, policies):
    result = {"metrics": {name: method.metrics(frame, policies[name]) for name, frame in frames.items()}}
    era = pd.read_parquet(OUT / "queries.parquet", columns=["query_id", "era"]).set_index("query_id").era.to_dict()
    result["by_era"] = {name: {e: method.metrics(part, policies[name]) for e, part in frame.assign(era=frame.query_id.map(era)).groupby("era")} for name, frame in frames.items()}
    ml, baseline = frames["contextual_ML"], frames["same_K_rule"]
    if ml.query_id.tolist() != baseline.query_id.tolist(): raise RuntimeError("Unpaired test observations")
    delta = ml.top1_agreement.to_numpy(int) - baseline.top1_agreement.to_numpy(int)
    groups = [np.flatnonzero(ml.group.to_numpy() == g) for g in sorted(set(ml.group))]
    rng = np.random.default_rng(0); boot = []
    for _ in range(500):
        index = np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        boot.append(float(delta[index].mean()))
    result["paired_same_K_difference"] = {"point": float(delta.mean()), "descriptive95pct": np.quantile(boot, [.025, .975]).tolist()}
    result["interpretation"] = "New XASE stress cohort; source agreement only. NULL is never identity-correct. No direct comparison with V1 cohort accuracy or adoption claim."
    return result


def final():
    verify_freeze(); authorize("final")
    if (OUT / "final_started.json").exists(): raise RuntimeError("Final already consumed; use replay")
    decision = json.loads((OUT / "decision.json").read_text())
    dev = json.loads((OUT / "development_completed.json").read_text())
    for name, expected in dev["saved"].items():
        if sha(ROOT / name) != expected: raise RuntimeError("DEV decision/model changed")
    write(OUT / "final_started.json", {"at": now(), "decision_sha256": sha(OUT / "decision.json")})
    chosen = decision["selected_ML"]
    query, pairs = load("test", chosen["K"])
    model = json.loads((OUT / chosen["model"]).read_text())
    frames = {"contextual_ML": method.rank(query, pairs, method.predict(model, pairs))}
    policies = {"contextual_ML": chosen["policy"]}
    for name, key in [("same_K_rule", "same_K_baseline"), ("overall_rule", "overall_baseline")]:
        option = decision[key]
        q, p = load("test", option["K"])
        frames[name] = method.rank(q, p, method.rule_scores(p, option["kind"], option["time_weight"]))
        policies[name] = option["policy"]
    for name, frame in frames.items():
        frame["review_status"] = np.where(method.accepted_mask(frame, policies[name]), "SOURCE_SUPPORTED", "REVIEW")
        frame.to_parquet(OUT / ("final_" + name + ".parquet"), index=False)
        csv = frame.copy(); csv["evidence"] = csv.evidence.map(json.dumps)
        csv.to_csv(OUT / ("final_" + name + ".csv"), index=False)
    write(OUT / "summary.json", summarize(frames, policies))
    verify_freeze()
    write(OUT / "completed.json", {"at": now(), "one_final_batch": True, "preserved_prior_experiments": True,
                                   "saved": hashes(list(OUT.glob("final_*.parquet")) + list(OUT.glob("final_*.csv")) + [OUT / "summary.json", OUT / "decision.json"])})
    print((OUT / "summary.json").read_text(), flush=True)


def replay():
    verify_freeze()
    completed = json.loads((OUT / "completed.json").read_text())
    for name, expected in completed["saved"].items():
        if sha(ROOT / name) != expected: raise RuntimeError("Saved result changed")
    frames = {name: pd.read_parquet(OUT / ("final_" + name + ".parquet")) for name in ["contextual_ML", "same_K_rule", "overall_rule"]}
    decision = json.loads((OUT / "decision.json").read_text())
    policies = {"contextual_ML": decision["selected_ML"]["policy"], "same_K_rule": decision["same_K_baseline"]["policy"], "overall_rule": decision["overall_baseline"]["policy"]}
    if summarize(frames, policies) != json.loads((OUT / "summary.json").read_text()): raise RuntimeError("Saved arithmetic differs")
    print(json.dumps({"replay_verified": True, "fits": 0, "new_model_scores": 0}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=["prepare", "develop", "final", "replay"], required=True)
    {"prepare": prepare, "develop": develop, "final": final, "replay": replay}[parser.parse_args().phase]()
