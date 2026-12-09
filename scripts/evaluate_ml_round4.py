"""Frozen unseen-company evaluation: develop, once-only final unseal, replay.

Default replay consumes saved score files and never retunes or opens test keys.
The primary adjudicated case-control cohort and SEC weak probe stay separate.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import io
from importlib.metadata import version
import json
from pathlib import Path
import sys

from cryptography.fernet import Fernet
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from ticker_afterlife import research_unseen as unseen
from prepare_unseen_ml_round4 import alias_keys

STAGE = ROOT / "data/experiments/round4_unseen"
POOL = STAGE / "pool_historical_stock"
PRIMARY = STAGE / "primary_cohort"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def file_digest(manifest, filename):
    value = manifest["files"][filename]
    return value["sha256"] if isinstance(value, dict) else value


def validate_cohort(frame, split, *, pool, original_ciks, original_aliases, reserved, primary,
                    expected_scope=None, allow_empty=False):
    required = {"a", "b", "label", "cik_a", "cik_b", "evaluation_group", "component_id_a", "component_id_b", "split"}
    if (frame.empty and not allow_empty) or not required <= set(frame) or not frame.label.isin([0, 1]).all() or not frame.split.eq(split).all():
        raise ValueError("Cohort schema, labels or declared partition is invalid")
    if primary:
        scope = expected_scope or "strict_primary"
        if "cohort_scope" not in frame or not frame.cohort_scope.eq(scope).all():
            raise ValueError("Strict and secondary primary-source scopes must remain explicitly separate")
    lookup = pool.set_index("cik")
    assigned = {}
    for row in frame.itertuples(index=False):
        if not isinstance(row.evaluation_group, str) or not row.evaluation_group.strip():
            raise ValueError("Every pair needs a nonempty connected evaluation unit")
        if (str(row.cik_a) == str(row.cik_b)) != bool(row.label):
            raise ValueError("Filer-identity label contradicts endpoint identifiers; review primary scope before scoring")
        for cik, component, name in [(str(row.cik_a), row.component_id_a, row.a), (str(row.cik_b), row.component_id_b, row.b)]:
            if not isinstance(name, str) or not name.strip():
                raise ValueError("Every evaluation endpoint needs a nonempty documented name")
            if cik in original_ciks or cik not in lookup.index or alias_keys(name) & original_aliases:
                raise ValueError("A training CIK/name alias or out-of-pool company entered the unseen cohort")
            if lookup.loc[cik, "component_id"] != component or lookup.loc[cik, "split"] != split:
                raise ValueError("Company family component/partition metadata differs from the frozen pool")
            if (component in reserved) != primary:
                raise ValueError("Primary and weak probes must use their disjoint reserved components")
            if component in assigned and assigned[component] != row.evaluation_group:
                raise ValueError("A known family component is reused across connected evaluation units")
            assigned[component] = row.evaluation_group
    if frame[["a", "b", "cik_a", "cik_b"]].duplicated().any():
        raise ValueError("Duplicate evaluation pairs would inflate the cohort")


def frozen_inputs():
    pool_manifest = read(POOL / "pool_manifest.json")
    for name, expected in pool_manifest["files"].items():
        if sha(POOL / name) != expected:
            raise ValueError("Frozen pool output changed: " + name)
    design = read(POOL / "pool_design.json")["design"]
    for name, expected in design["input_hashes"].items():
        if sha(POOL / "input_snapshot" / name) != expected:
            raise ValueError("Frozen exclusion input changed: " + name)
    weak = read(STAGE / "weak_probe_manifest.json")
    if sha(STAGE / "weak_development.parquet") != weak["weak_development_sha256"] or sha(STAGE / "weak_locked_test.fernet") != weak["locked_encrypted_sha256"]:
        raise ValueError("Frozen weak probe changed")
    primary = read(PRIMARY / "cohort_manifest.json")
    names = ["development_pairs.csv", "locked_test.fernet"]
    if "secondary_development_pairs.csv" in primary["files"]:
        names.append("secondary_development_pairs.csv")
    elif (PRIMARY / "secondary_development_pairs.csv").exists():
        raise ValueError("Secondary cohort exists without a frozen hash")
    for name in names:
        if sha(PRIMARY / name) != file_digest(primary, name):
            raise ValueError("Primary cohort hash mismatch: " + name)
    pool = pd.read_csv(POOL / "candidate_pool.csv", dtype=str, keep_default_na=False)
    original_ciks = set(pd.read_csv(POOL / "original_benchmark_ciks.csv", dtype=str).cik)
    original_aliases = set(read(POOL / "original_benchmark_alias_keys.json"))
    reserved_file = STAGE / "primary_reserved_components.csv"
    reserved = set(pd.read_csv(reserved_file, dtype=str).component_id)
    # Derive the reservation independently rather than trusting another CSV.
    expected_reserved = set()
    for split, group in pool.groupby("split"):
        expected_reserved.update(group.sort_values("component_rank").drop_duplicates("component_id").head(256).component_id)
    if reserved != expected_reserved:
        raise ValueError("Primary reservation no longer matches first256 component ranks per partition")
    return design, weak, primary, {"pool": pool, "original_ciks": original_ciks,
                                   "original_aliases": original_aliases, "reserved": reserved}


def register(design, weak, primary):
    dependencies = [Path(__file__), ROOT / "src/ticker_afterlife/research_unseen.py", ROOT / "src/ticker_afterlife/ml.py",
                    ROOT / "src/ticker_afterlife/research_lexical.py", ROOT / "src/ticker_afterlife/matching.py",
                    ROOT / "scripts/prepare_unseen_ml_round4.py", ROOT / "scripts/prepare_unseen_probe_round4.py"]
    protocol = {"frozen_models": design["frozen_model_hashes"], "pool_design_sha256": sha(POOL / "pool_design.json"),
                "weak_probe_manifest_sha256": sha(STAGE / "weak_probe_manifest.json"),
                "primary_cohort_manifest_sha256": sha(PRIMARY / "cohort_manifest.json"),
                "primary_development_sha256": file_digest(primary, "development_pairs.csv"),
                "primary_test_cipher_sha256": file_digest(primary, "locked_test.fernet"),
                "policy_family": "Agreement between frozen logistic raw_v2/lexical_v3 at .5 and minimum absolute score margin",
                "margins": list(unseen.MARGINS), "overall_coverage_floor": unseen.MIN_COVERAGE,
                "each_label_coverage_floor": unseen.MIN_CLASS_COVERAGE,
                "floor_cohorts": ["primary_development", "weak_development"],
                "strict_development_feasibility": {"minimum_connected_units": unseen.MIN_PRIMARY_UNITS,
                    "minimum_units_per_label": unseen.MIN_PRIMARY_CLASS_UNITS,
                    "failure_action": "Retain lexical_v3 and label the policy experiment infeasible WITHOUT evaluating the margin grid"},
                "secondary_handling": "CIK/alias-novel cases with known later-parent links are descriptive only, scored after decision freeze in final phase; never used for selection, coverage floors, or strict confirmation",
                "single_class_metrics": "Report counts/error/coverage, but precision/recall/F1/AUC/AP are undefined unless both labels are represented; do not interpret conventional F1=0 as evidence of failure in negative-only strata",
                "objective": "Minimize primary-development accepted error subject to both cohorts' floors; tie highest primary coverage then lowest margin; adopt only if strictly below full-decision lexical_v3 primary-development error, else retain lexical_v3",
                "candidate_count": "One predeclared agreement-margin policy family; no classifier refit, feature search or test-driven revision",
                "model_dependence": "Both frozen models share original training pairs and nested lexical features; agreement is not independent corroboration or calibrated confidence",
                "final_test_rule": "Once-only unseal after root verifies decision/protocol/model/cohort hashes; replay uses saved scores without selection or keys",
                "test_confirmation_not_selection": "A development-adopted policy is descriptively confirmed only if locked primary accepted error is strictly below full-decision lexical_v3 and BOTH locked primary/weak cohorts meet the same overall/class coverage floors; otherwise report not confirmed without changing the policy",
                "weak_counts": weak["counts"], "bootstrap": {"unit": "connected evaluation unit", "repetitions": 1000, "seed": 20261114, "minimum_units": 10},
                "implementation_hashes": {p.relative_to(ROOT).as_posix(): sha(p) for p in dependencies},
                "environment": {"python": sys.version.split()[0], **{name: version(name) for name in
                                ("numpy", "pandas", "scikit-learn", "rapidfuzz", "cryptography")}},
                "scope": "Historically observed NYSE/Nasdaq operating stock-company candidates outside all original endpoint CIK/known alias components; primary listing proof separate from weak filer-name association",
                "limits": "Historical-domain composition shift, same cached SEC publisher conventions, incomplete ultimate-parent graph, purposeful case-control primary cohort; not population legal accuracy or independent time/source holdout"}
    protocol["academic_background"] = {"title": "On the Foundations of Noise-free Selective Classification",
                                       "authors": "Ran El-Yaniv and Yair Wiener", "year": 2010,
                                       "url": "https://www.jmlr.org/papers/v11/el-yaniv10a.html",
                                       "implementation_difference": "Fixed frozen-model agreement-margin gate; not their noise-free learning algorithms or risk guarantees"}
    path = STAGE / "evaluation_protocol.json"
    if path.exists():
        if read(path)["protocol"] != protocol:
            raise ValueError("Registered scoring/policy protocol changed; do not reuse the locked test")
    else:
        write(path, {"registered_utc": now(), "registered_before_development_scores": True, "protocol": protocol})
    return protocol


def save_scores(frame, name, artifact_manifest):
    path = STAGE / name
    frame.to_parquet(path, index=False)
    artifact_manifest["files"][name] = sha(path)
    write(STAGE / "score_artifact_manifest.json", artifact_manifest)


def verify_saved(artifact_manifest):
    for name, expected in artifact_manifest["files"].items():
        if sha(STAGE / name) != expected:
            raise ValueError("Saved evaluation artifact changed: " + name)


def payload_rows(rows, scope):
    columns = ["a", "b", "label", "cik_a", "cik_b", "evaluation_group", "component_id_a", "component_id_b", "split", "cohort_scope"]
    frame = pd.DataFrame(rows) if rows else pd.DataFrame(columns=columns)
    frame["cik_a"], frame["cik_b"] = frame.cik_a.astype(str), frame.cik_b.astype(str)
    return frame


def summarize_frames(frames, policy):
    results, intervals = [], {}
    for (partition, cohort), frame in frames.items():
        for version in ("raw_v2", "lexical_v3", "chosen_policy"):
            selected_policy = policy if version == "chosen_policy" else None
            baseline = "raw_v2" if version == "raw_v2" else "lexical_v3"
            key = f"{partition}:{cohort}:{version}"
            results.append({"partition": partition, "cohort": cohort, "method": version,
                            **unseen.measures(frame, selected_policy, baseline)})
            intervals[key] = unseen.grouped_intervals(frame, selected_policy, baseline)
    return pd.DataFrame(results), intervals


def plot_results(table):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    partitions = [phase for phase in ("development", "final_test") if table.partition.eq(phase).any()]
    figure, axes = plt.subplots(2, len(partitions), figsize=(6 * len(partitions), 8),
                                constrained_layout=True, squeeze=False)
    colors = {"raw_v2": "#2166ac", "lexical_v3": "#7b3294", "chosen_policy": "#238b45"}
    for column, phase in enumerate(partitions):
        for row, cohort in enumerate(("primary", "weak")):
            ax = axes[row, column]
            group = table[table.partition.eq(phase) & table.cohort.eq(cohort)]
            for offset, item in enumerate(group.itertuples(index=False)):
                if item.pairs == 0 or not np.isfinite(item.accepted_error):
                    continue
                ax.scatter(item.coverage, item.accepted_error, s=65, color=colors[item.method], zorder=3)
                ax.annotate(item.method, (item.coverage, item.accepted_error),
                            xytext=(-8, 9 + offset * 12), textcoords="offset points", ha="right", fontsize=9)
            ax.set_xlim(0, 1.08)
            ax.set_ylim(-.04, 1.12)
            ax.set_xlabel("Share receiving a decision")
            ax.set_ylabel("Error among accepted pairs")
            ax.set_title(f"{phase}: {cohort} cohort\n{int(group.pairs.iloc[0])} pairs / {int(group.connected_units.iloc[0])} connected units")
            if int(group.pairs.iloc[0]) == 0:
                ax.text(.5, .5, "No eligible strict-primary rows\nRates undefined; no predictions computed",
                        ha="center", va="center", transform=ax.transAxes)
            ax.grid(alpha=.18)
    figure.suptitle("Unseen historical companies: frozen models\nDevelopment-selected abstention; uncalibrated scores", fontsize=12)
    figure.savefig(STAGE / "unseen_risk_coverage.png", dpi=180, facecolor="white")
    plt.close(figure)


def render(frames, decision, secondary_frames=None):
    table, intervals = summarize_frames(frames, decision["chosen_policy"])
    table.to_csv(STAGE / "unseen_metrics.csv", index=False)
    write(STAGE / "connected_unit_intervals.json", intervals)
    kind_rows = []
    for (partition, cohort), frame in frames.items():
        categorized = frame.copy()
        if "kind" not in categorized:
            categorized["kind"] = np.where(categorized.label.eq(1), "primary_same_filer", "primary_distinct_filer")
        for kind, group in categorized.groupby("kind"):
            for version in ("raw_v2", "lexical_v3", "chosen_policy"):
                kind_rows.append({"partition": partition, "cohort": cohort, "kind": kind, "method": version,
                                  **unseen.measures(group, decision["chosen_policy"] if version == "chosen_policy" else None,
                                                   "raw_v2" if version == "raw_v2" else "lexical_v3")})
    pd.DataFrame(kind_rows).to_csv(STAGE / "unseen_metrics_by_kind.csv", index=False)
    plot_results(table)
    final_assessment = {"status": "test_remains_sealed"}
    if {("final_test", "primary"), ("final_test", "weak")} <= set(frames):
        indexed = table[table.partition.eq("final_test")].set_index(["cohort", "method"])
        selected = [indexed.loc[(cohort, "chosen_policy")] for cohort in ("primary", "weak")]
        floors = all(row.coverage >= unseen.MIN_COVERAGE and row.positive_coverage >= unseen.MIN_CLASS_COVERAGE
                     and row.negative_coverage >= unseen.MIN_CLASS_COVERAGE for row in selected)
        lower_error = selected[0].accepted_error < indexed.loc[("primary", "lexical_v3"), "accepted_error"]
        confirmed = decision["chosen_policy"]["development_criterion_passed"] and floors and lower_error
        status = "descriptively_confirmed_on_selected_locked_cohorts" if confirmed else "not_confirmed_on_locked_cohorts"
        if decision["chosen_policy"].get("selection_status") == "infeasible_strict_primary_development":
            status = "policy_experiment_infeasible_strict_development"
        elif int(selected[0].pairs) == 0:
            status = "no_eligible_strict_primary_test"
        final_assessment = {"status": status,
                            "same_coverage_floors_pass": bool(floors), "strictly_lower_primary_accepted_error": bool(lower_error),
                            "no_policy_revision_after_unseal": True,
                            "limits": "Small purposeful primary test; no population risk or universal improvement claim"}
    secondary_table = pd.DataFrame()
    if secondary_frames:
        secondary_table, secondary_intervals = summarize_frames(secondary_frames, decision["chosen_policy"])
        secondary_table.to_csv(STAGE / "secondary_unseen_metrics.csv", index=False)
        write(STAGE / "secondary_connected_unit_intervals.json", secondary_intervals)
    lines = ["# New-company evaluation: frozen classifiers and development-only abstention", "", f"Generated: {now()}", "",
             "The original classifiers are frozen. The cohort excludes all 15,817 original endpoint CIKs "
             "and all cached exact-name/known legal-family components touching their aliases. Development "
             "and encrypted final-test companies use disjoint components, and the primary adjudicated "
             "sample is disjoint from the larger weak-label probe. This does not prove complete ultimate-parent "
             "exclusion or independent publisher/time coverage. The companies were historically observed "
             "as NYSE/Nasdaq stock candidates; current listing is not claimed.", "",
             "The new cohorts differ from the earlier benchmark in class mix, selected name variations "
             "and historical-domain composition. Comparing old versus new F1 is not a paired estimate "
             "of improvement; compare frozen methods within each new cohort.", "",
             "Current-exchange-only screening left one preferred-symbol candidate and was rejected before "
             "any model scoring. The historical-stock amendment and all partitions, sampling rules, policy "
             "margins, floors and objective were frozen before development scores.", "",
             "Primary adjudicated cases and SEC current/former-name weak associations have different "
             "label strength and remain separate. The primary sampling plan sought both rename-positive "
             "and distinct-filer negative units, but source/family attrition creates recorded shortfalls "
             "and potentially asymmetric final counts. Neither sample estimates population precision.", "",
             "## Frozen development decision", "", json.dumps(decision["chosen_policy"], indent=2), "",
             "Strict policy selection requires at least ten connected primary-development units and "
             "three units of each label. Below those source-feasibility floors the policy experiment is "
             "infeasible: retain lexical_v3 without evaluating the margin grid. Parent-linked secondary "
             "cases cannot rescue the strict sample or change this decision.", "",
             "The only candidate is acceptance when both frozen classifiers agree and their minimum "
             "distance from .5 reaches a development-selected margin from {0,.1,.2,.3,.4,.45}. "
             "Both primary and weak development samples must retain at least60% overall and50% of each "
             "label. The objective minimizes primary-development accepted error, ties favoring coverage "
             "then the smaller margin. Strict improvement over full-decision lexical_v3 is required. "
             "Otherwise the candidate is rejected and lexical_v3 remains the research baseline. "
             "The forced classifier predictions do not change, so this is not a classifier F1 improvement claim.", "",
             "The two models share training pairs and nested features. Agreement is therefore correlated "
             "model behavior, not independent corroborating evidence or calibrated confidence.", "",
             "## Separate cohort results", "",
             "Locked-test confirmation (an assessment only, never a new selection step): " + final_assessment["status"] + ".", "",
             "Unconditional frozen-classifier results:", "",
             table[table.method.ne("chosen_policy")][["partition", "cohort", "method", "pairs", "endpoint_filers", "forced_decision_errors",
                   "forced_precision", "forced_recall", "forced_f1", "forced_auc", "forced_average_precision"]].round(5).to_markdown(index=False), "",
             "Decision coverage and unresolved cases:", "",
             table[["partition", "cohort", "method", "pairs", "connected_units", "forced_decision_errors",
                    "accepted_errors", "accepted_pairs", "rejected_pairs", "coverage", "accepted_error",
                    "accepted_errors_per_all_pairs", "positive_coverage", "negative_coverage", "errors_or_unresolved"]].round(5).to_markdown(index=False), "",
             "Accepted error is conditional on receiving a decision; accepted-errors/all-pairs is a different "
             "quantity. Rejection is unresolved work, not a correct answer. Forced-decision errors show the "
             "unchanged classifier's mistakes before abstention, and class coverage exposes rejecting positives. "
             "Scores remain uncalibrated and no deployment-risk guarantee is derived.", "",
             "Connected-unit percentile intervals resample all rows of each family-connected sample unit "
             "together (1,000 draws, fixed seed) when at least ten units exist; otherwise no interval "
             "is estimated. Small primary samples have wide or boundary-degenerate "
             "intervals; zero observed errors do not establish a zero upper risk. These are descriptive "
             "resampling intervals for selected cohorts, not population legal-identity confidence claims.", "",
             "Development intervals condition on the selected policy and do not correct development "
             "selection optimism; the separately locked cohort provides the final assessment.", "",
             "Academic background: [El-Yaniv and Wiener (2010), selective classification and the "
             "risk-coverage tradeoff](https://www.jmlr.org/papers/v11/el-yaniv10a.html). "
             "This experiment uses a fixed agreement-margin gate, not their noise-free learning "
             "algorithms or guarantees. Sampled weak labels and a small case-control primary cohort "
             "do not satisfy a claimed noise-free deployment setting.", "",
             "Final-test rows are scored only after the policy decision is hash-frozen and root authorizes "
             "unseal. A final result may reject the apparent development gain. Report replay never retunes "
             "or reads decryption keys; it verifies saved score/model/policy/input hashes.", "",
             "Per-kind error/coverage results are retained in unseen_metrics_by_kind.csv; grouped intervals "
             "are in connected_unit_intervals.json.", "",
             "![Unseen risk and coverage](unseen_risk_coverage.png)", "",
             "Reproduce saved outputs: `python scripts/evaluate_ml_round4.py --phase replay`.", ""]
    if not secondary_table.empty:
        lines += ["## Secondary parent-linked cases: descriptive only", "",
                  "These cases have new CIKs and nonoverlapping cached aliases but known later-parent "
                  "links to original-company groups. They are not an economic-family cold-start test. "
                  "Their development and final rows were both scored only after the strict decision "
                  "was frozen and final unseal authorized. They never enter selection, coverage floors "
                  "or strict test confirmation, and are not pooled with strict or weak rows.", "",
                  secondary_table[secondary_table.method.ne("chosen_policy")][["partition", "method", "pairs", "connected_units",
                     "endpoint_filers", "positive_pairs", "negative_pairs", "forced_decision_errors", "forced_decision_error"]]
                    .round(5).to_markdown(index=False), "",
                  "Single-class strata do not provide a positive-recall, matching F1, AUC or average-precision "
                  "estimate. Their error counts describe only the observed class; undefined metrics are left blank.", ""]
    (STAGE / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    write(STAGE / "summary.json", {"generated_utc": now(), "decision_sha256": sha(STAGE / "chosen_policy_decision.json"),
                                   "chosen_policy": decision["chosen_policy"],
                                   "final_assessment": final_assessment,
                                   "results": json.loads(table.to_json(orient="records", double_precision=15)),
                                   "secondary_results": json.loads(secondary_table.to_json(orient="records", double_precision=15)),
                                   "final_test_present": any(key[0] == "final_test" for key in frames),
                                   "limits": read(STAGE / "evaluation_protocol.json")["protocol"]["limits"]})
    print(table[["partition", "cohort", "method", "pairs", "forced_decision_errors", "accepted_errors", "coverage", "accepted_error", "positive_coverage", "negative_coverage"]].round(5).to_string(index=False))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=["develop", "final", "replay"], default="replay")
    parser.add_argument("--primary-key", type=Path)
    parser.add_argument("--authorization", type=Path)
    args = parser.parse_args(argv)
    if args.phase != "develop" and not (STAGE / "evaluation_protocol.json").exists():
        raise ValueError("A saved development protocol is required; replay/final never creates one")
    design, weak_manifest, primary_manifest, checks = frozen_inputs()
    if args.phase == "develop":
        # Validate source/partition eligibility before committing a protocol.
        # A malformed cohort must fail without creating a fake scored-study
        # registration that would prevent a source-only correction.
        primary_dev = pd.read_csv(PRIMARY / "development_pairs.csv", dtype={"cik_a": str, "cik_b": str}, keep_default_na=False)
        weak_dev = pd.read_parquet(STAGE / "weak_development.parquet")
        validate_cohort(primary_dev, "development", primary=True, allow_empty=True, **checks)
        validate_cohort(weak_dev, "development", primary=False, **checks)
    protocol = register(design, weak_manifest, primary_manifest)
    models = unseen.load_models(POOL / "frozen_models", protocol["frozen_models"])
    manifest_path = STAGE / "score_artifact_manifest.json"
    artifacts = read(manifest_path) if manifest_path.exists() else {"files": {}}
    verify_saved(artifacts)
    decision_path = STAGE / "chosen_policy_decision.json"
    if args.phase == "develop":
        if (STAGE / "final_unseal_started.json").exists():
            raise ValueError("No development selection is allowed after test unseal")
        if decision_path.exists():
            raise ValueError("Development decision is already frozen; use replay rather than retuning")
        primary_scores, weak_scores = unseen.score_pairs(primary_dev, models), unseen.score_pairs(weak_dev, models)
        save_scores(primary_scores, "development_primary_scores.parquet", artifacts)
        save_scores(weak_scores, "development_weak_scores.parquet", artifacts)
        feasibility = unseen.development_feasibility(primary_dev)
        if feasibility["eligible_for_policy_selection"]:
            grid, policy = unseen.policy_grid(primary_scores, weak_scores)
        else:
            # Do not inspect or score secondary cases to rescue feasibility.
            grid = pd.DataFrame(columns=["margin", "feasible"])
            policy = unseen.infeasible_policy()
        grid.to_csv(STAGE / "development_policy_grid.csv", index=False)
        artifacts["files"]["development_policy_grid.csv"] = sha(STAGE / "development_policy_grid.csv")
        write(decision_path, {"frozen_utc": now(), "phase": "development_only", "chosen_policy": policy,
                              "strict_development_feasibility": feasibility,
                              "protocol_sha256": sha(STAGE / "evaluation_protocol.json"),
                              "frozen_model_hashes": protocol["frozen_models"],
                              "development_score_hashes": dict(artifacts["files"]),
                              "primary_manifest_sha256": sha(PRIMARY / "cohort_manifest.json"),
                              "weak_manifest_sha256": sha(STAGE / "weak_probe_manifest.json"),
                              "final_test_unsealed": False})
        artifacts["files"][decision_path.name] = sha(decision_path)
        if policy["development_criterion_passed"]:
            policy_path = STAGE / "research_abstention_policy.json"
            write(policy_path, {"schema_version": 1, "role": "development_selected_research_policy_not_production",
                                "policy": policy, "frozen_model_hashes": protocol["frozen_models"],
                                "decision_sha256": sha(decision_path),
                                "protocol_sha256": sha(STAGE / "evaluation_protocol.json"),
                                "score_calibration": "uncalibrated", "locked_confirmation": "see immutable decision and later summary; no policy revision after test"})
            artifacts["files"][policy_path.name] = sha(policy_path)
        write(manifest_path, artifacts)
        print("Frozen development decision SHA256:", sha(decision_path), flush=True)
    if not decision_path.exists():
        raise ValueError("Finish the primary development cohort and freeze a decision first")
    decision = read(decision_path)
    if decision["protocol_sha256"] != sha(STAGE / "evaluation_protocol.json"):
        raise ValueError("Policy decision no longer matches the frozen evaluation protocol")
    if args.phase == "replay" and (STAGE / "final_unseal_started.json").exists():
        completion = STAGE / "final_unseal_completed.json"
        if (not completion.exists() or read(completion).get("decision_sha256") != sha(decision_path)
                or not {"final_primary_scores.parquet", "final_weak_scores.parquet"} <= set(artifacts["files"])):
            raise ValueError("Final unseal/scoring is incomplete; do not publish a partial final-test report")
    if args.phase == "final":
        if args.primary_key is None or args.authorization is None:
            parser.error("Final scoring requires the adjudicator key and root's hash-bound unseal authorization")
        authorization = read(args.authorization)
        if (authorization.get("test_unseal_authorized") is not True
                or authorization.get("decision_sha256") != sha(decision_path)
                or authorization.get("protocol_sha256") != sha(STAGE / "evaluation_protocol.json")):
            raise ValueError("Final-test authorization does not match the frozen candidate/protocol")
        marker = STAGE / "final_unseal_started.json"
        with marker.open("x", encoding="utf-8") as stream:
            json.dump({"unsealed_utc": now(), "decision_sha256": sha(decision_path),
                       "authorization_sha256": sha(args.authorization)}, stream, indent=2)
        weak_plain = Fernet((STAGE / "private/weak_locked_test.key").read_bytes()).decrypt((STAGE / "weak_locked_test.fernet").read_bytes())
        primary_plain = Fernet(args.primary_key.read_bytes()).decrypt((PRIMARY / "locked_test.fernet").read_bytes())
        if hashlib.sha256(weak_plain).hexdigest() != weak_manifest["locked_plaintext_sha256"]:
            raise ValueError("Weak final-test plaintext hash mismatch")
        if hashlib.sha256(primary_plain).hexdigest() != primary_manifest["locked_plaintext_sha256"]:
            raise ValueError("Primary final-test plaintext hash mismatch")
        primary_payload = json.loads(primary_plain)
        primary_test = payload_rows(primary_payload["rows"], "strict_primary")
        weak_test = pd.DataFrame(json.loads(weak_plain))
        for frame in (primary_test, weak_test):
            frame["cik_a"], frame["cik_b"] = frame.cik_a.astype(str), frame.cik_b.astype(str)
        validate_cohort(primary_test, "locked_test", primary=True, allow_empty=True, **checks)
        validate_cohort(weak_test, "locked_test", primary=False, **checks)
        # Preserve the full source/locator/rejection audit after authorized
        # unseal, byte-identical to the committed plaintext. It is never used
        # for choosing or revising the frozen policy.
        audit_path = STAGE / "final_primary_adjudication.json"
        audit_path.write_bytes(primary_plain)
        artifacts["files"][audit_path.name] = sha(audit_path)
        write(manifest_path, artifacts)
        save_scores(unseen.score_pairs(primary_test, models), "final_primary_scores.parquet", artifacts)
        save_scores(unseen.score_pairs(weak_test, models), "final_weak_scores.parquet", artifacts)
        # Both secondary partitions are scored only now, after decision freeze.
        secondary_cases = [("final", payload_rows(primary_payload.get("secondary_rows", []), "secondary_parent_linked"), "locked_test")]
        secondary_dev_path = PRIMARY / "secondary_development_pairs.csv"
        if secondary_dev_path.exists():
            secondary_cases.insert(0, ("development", pd.read_csv(secondary_dev_path,
                                      dtype={"cik_a": str, "cik_b": str}, keep_default_na=False), "development"))
        for prefix, frame, split in secondary_cases:
            if frame.empty:
                continue
            validate_cohort(frame, split, primary=True, expected_scope="secondary_parent_linked", **checks)
            save_scores(unseen.score_pairs(frame, models), f"secondary_{prefix}_scores.parquet", artifacts)
        write(STAGE / "final_unseal_completed.json", {"completed_utc": now(), "decision_sha256": sha(decision_path),
                                                     "score_hashes": dict(artifacts["files"]), "no_refit_or_policy_revision": True})
    frames = {}
    for partition, prefix in [("development", "development"), ("final_test", "final")]:
        for cohort in ("primary", "weak"):
            name = f"{prefix}_{cohort}_scores.parquet"
            if name in artifacts["files"]:
                frame = pd.read_parquet(STAGE / name)
                validate_cohort(frame, "development" if partition == "development" else "locked_test", primary=cohort == "primary",
                                allow_empty=cohort == "primary", **checks)
                unseen.validate_scores(frame)
                frames[(partition, cohort)] = frame
    if args.phase == "replay" and not (STAGE / "final_unseal_completed.json").exists():
        print("Development-only replay; final test remains sealed", flush=True)
    secondary_frames = {}
    for partition, prefix in [("development", "development"), ("final_test", "final")]:
        name = f"secondary_{prefix}_scores.parquet"
        if name in artifacts["files"]:
            frame = pd.read_parquet(STAGE / name)
            validate_cohort(frame, "development" if partition == "development" else "locked_test", primary=True,
                            expected_scope="secondary_parent_linked", **checks)
            unseen.validate_scores(frame)
            secondary_frames[(partition, "secondary_parent_linked")] = frame
    if secondary_frames:
        render(frames, decision, secondary_frames)
    else:
        render(frames, decision)


if __name__ == "__main__":
    main()
