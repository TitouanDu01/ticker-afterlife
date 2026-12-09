"""Finite precision/recall experiment: development selection, one test, replay.

No old final rows train/select models. All new models and the threshold family
are registered before fitting/validation scores. Only the selected candidate is
ever run on the new locked test. Replay never fits, selects or predicts.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from ticker_afterlife import research_lexical, research_precision as precision, research_remediation
from prepare_unseen_ml_round4 import alias_keys

STAGE = ROOT / "data/experiments/round5_precision"
OLD = ROOT / "data/experiments/round4_unseen"
ADAPTED = ROOT / "data/experiments/round4_remediation"
POOL = OLD / "pool_historical_stock"
FIGURE = ROOT / "docs/figures/round5_precision_recall.png"
CODE_FILES = ("scripts/evaluate_ml_round5.py", "src/ticker_afterlife/research_precision.py",
              "src/ticker_afterlife/research_lexical.py", "src/ticker_afterlife/research_remediation.py",
              "src/ticker_afterlife/ml.py", "src/ticker_afterlife/matching.py", "scripts/prepare_unseen_ml_round4.py")
LIMITS = [
    "Adaptive follow-up motivated by prior observed false matches; every earlier result and model remains unchanged.",
    "Labels are SEC filer-name metadata associations and constructed different-filer controls, not new primary legal/security adjudications.",
    "Known CIK/component/all-cached-alias exclusions do not establish exhaustive ultimate-parent, time or publisher independence.",
    "Three fixed learners and 91 validation thresholds create selection uncertainty. This is empirical constrained selection, not an NP guarantee.",
    "Purposeful grouped weak-label samples do not estimate market prevalence, population precision or calibrated probabilities.",
    "Full coverage for every classifier; rejected cases are never counted as correct. No automatic production promotion.",
]
ACADEMIC = [
    {"source": "Tong, Feng and Li (2018), Neyman-Pearson classification algorithms and NP receiver operating characteristics",
     "url": "https://pubmed.ncbi.nlm.nih.gov/29423442/",
     "use": "Motivates explicit unequal error objectives; our validation selector does not implement its umbrella algorithm or inherit finite-sample guarantees"},
    {"source": "Saito and Rehmsmeier (2015), The Precision-Recall Plot Is More Informative than the ROC Plot When Evaluating Binary Classifiers on Imbalanced Datasets",
     "url": "https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0118432",
     "use": "Motivates reporting precision/recall/confusions alongside ROC/AP; PR prevalence dependence prevents translating our constructed-sample precision into population precision"},
]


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


def child(parent, name):
    path = (parent / name).resolve()
    if not path.is_relative_to(parent.resolve()) or path == parent.resolve():
        raise ValueError("Manifest path escapes the frozen directory")
    return path


def environment():
    return {"python": sys.version.split()[0], **{name: version(name) for name in
            ("numpy", "pandas", "scipy", "scikit-learn", "rapidfuzz", "cryptography")}}


def inputs():
    paths = [STAGE / "cohort_manifest.json", STAGE / "sampling_protocol.json", OLD / "weak_probe_manifest.json",
             OLD / "weak_development.parquet", ADAPTED / "candidate_freeze.json", ADAPTED / "name_model_lexical_v3_weakdev_v1.json",
             POOL / "pool_manifest.json", POOL / "candidate_pool.csv"]
    if sha(POOL / "candidate_pool.csv") != read(POOL / "pool_manifest.json")["files"]["candidate_pool.csv"]:
        raise ValueError("Frozen historical company pool changed")
    if sha(OLD / "weak_development.parquet") != read(OLD / "weak_probe_manifest.json")["weak_development_sha256"]:
        raise ValueError("Original weak-development bytes changed")
    if sha(ADAPTED / "name_model_lexical_v3_weakdev_v1.json") != read(ADAPTED / "candidate_freeze.json")["model_sha256"]:
        raise ValueError("Frozen adapted-LR baseline changed")
    manifest = read(STAGE / "cohort_manifest.json")
    for name, value in manifest["files"].items():
        expected = value["sha256"] if isinstance(value, dict) else value
        path = child(STAGE, name)
        if sha(path) != expected:
            raise ValueError("Round-five frozen cohort output changed: " + name)
        paths.append(path)
    for name, expected in manifest["inputs"].items():
        path = child(ROOT, name)
        if sha(path) != expected:
            raise ValueError("Round-five sampling input changed: " + name)
        paths.append(path)
    if (STAGE / "training_pairs.parquet").exists():
        paths.append(STAGE / "training_pairs.parquet")
    return {str(path.relative_to(ROOT)).replace("\\", "/"): sha(path) for path in sorted(set(paths))}


def registration():
    protocol = read(STAGE / "evaluation_protocol.json")
    if (protocol["input_hashes"] != inputs() or protocol["code_hashes"] != {name: sha(ROOT / name) for name in CODE_FILES}
            or protocol["environment"] != environment()):
        raise ValueError("Registered code, environment or frozen inputs changed")
    return protocol


def pool_context():
    pool = pd.read_csv(POOL / "candidate_pool.csv", dtype=str, keep_default_na=False).set_index("cik")
    excluded_components = set(pd.read_csv(STAGE / "excluded_components.csv", dtype=str).component_id)
    excluded_aliases = set(read(STAGE / "excluded_alias_keys.json"))
    return pool, excluded_components, excluded_aliases


def cached_aliases(pool, ciks):
    result = set()
    selected_components = set(pool.loc[[str(cik) for cik in ciks], "component_id"])
    for _, row in pool[pool.component_id.isin(selected_components)].iterrows():
        for name in [row["name"], *json.loads(row["aliases_json"])]:
            result.update(alias_keys(name))
    return result


def components(frame):
    return set(frame.component_id_a) | set(frame.component_id_b)


def ciks(frame):
    return set(frame.cik_a.astype(str)) | set(frame.cik_b.astype(str))


def validate_new(frame, split, counts, *, other_components=None, other_aliases=None):
    precision.validate_rows(frame, split)
    if "cohort_scope" not in frame or not frame.cohort_scope.eq("round5_weak_metadata").all():
        raise ValueError("Only explicitly declared round-five weak cohorts are accepted")
    pool, excluded_components, excluded_aliases = pool_context()
    excluded_components |= set(other_components or ())
    excluded_aliases |= set(other_aliases or ())
    expected_pool_split = "locked_test" if split == "locked_test" else "development"
    assignment = {}
    checked_ciks = set()
    for row in frame.itertuples(index=False):
        for cik, component, name in ((str(row.cik_a), row.component_id_a, row.a), (str(row.cik_b), row.component_id_b, row.b)):
            if cik not in pool.index or component in excluded_components:
                raise ValueError("Original/prior/reserved or cross-partition component entered the new cohort")
            source = pool.loc[cik]
            names = [source["name"], *json.loads(source["aliases_json"])]
            if source["component_id"] != component or source["split"] != expected_pool_split or name not in names:
                raise ValueError("Frozen SEC name/company/partition metadata differs")
            if cik not in checked_ciks:
                if cached_aliases(pool, [cik]) & excluded_aliases:
                    raise ValueError("An original/prior/cross-partition cached alias entered the new cohort")
                checked_ciks.add(cik)
            if component in assignment and assignment[component] != row.evaluation_group:
                raise ValueError("A component is reused across connected units")
            assignment[component] = row.evaluation_group
    if frame[["a", "b", "cik_a", "cik_b"]].duplicated().any():
        raise ValueError("Duplicate cohort pairs would inflate evaluation")
    actual = {"rows": len(frame), "units": int(frame.evaluation_group.nunique()), "companies": len(ciks(frame)),
              "positive_pairs": int(frame.label.sum()), "negative_pairs": int((frame.label == 0).sum()), "by_kind": frame.kind.value_counts().to_dict()}
    if actual != counts:
        raise ValueError("Cohort counts differ from the frozen score-blind manifest")
    return actual


def develop():
    STAGE.mkdir(parents=True, exist_ok=True)
    if any((STAGE / name).exists() for name in ("evaluation_protocol.json", "development_started.json", "candidate_freeze.json")):
        raise ValueError("Round-five development is already registered; do not refit or reselect")
    inputs()  # Verify frozen data before reading new development rows.
    manifest = read(STAGE / "cohort_manifest.json")
    new_training = pd.read_parquet(STAGE / "new_training.parquet")
    validation = pd.read_parquet(STAGE / "validation.parquet")
    validate_new(new_training, "training", manifest["counts"]["training"])
    pool, _, _ = pool_context()
    train_aliases = cached_aliases(pool, ciks(new_training))
    validate_new(validation, "validation", manifest["counts"]["validation"], other_components=components(new_training), other_aliases=train_aliases)
    if new_training.evaluation_group.nunique() != 600 or validation.evaluation_group.nunique() != 200:
        raise ValueError("Approved new training/validation sizes are exactly 600/200 units")
    old_training = pd.read_parquet(OLD / "weak_development.parquet")
    if len(old_training) != 444 or old_training.evaluation_group.nunique() != 200 or not old_training.split.eq("development").all():
        raise ValueError("Only the original frozen444weak-development pairs may be reused")
    old_training = old_training.assign(split="training", cohort_scope="round5_weak_metadata")
    training = pd.concat([old_training, new_training], ignore_index=True)
    precision.validate_rows(training, "training")
    training.to_parquet(STAGE / "training_pairs.parquet", index=False)
    protocol = {"experiment_version": precision.VERSION, "registered_utc": now(), "registered_before_fit_and_validation_scores": True,
                "candidate_count": 3, "learners": list(precision.LEARNERS), "parameters": precision.PARAMETERS,
                "feature_set": "lexical_v3", "features": research_lexical.feature_names(),
                "scaling": "Train-only StandardScaler for LR; unchanged raw38feature values for both tree ensembles",
                "thresholds": list(precision.THRESHOLDS), "validation_rule": "Minimize FP subject to recall>=max(.65,baseline validation recall+.02) and FP<baseline; ties higherrecall,LR/GB/ET,higherthreshold",
                "fallback": "If no eligible validation pair, newLR/.5 descriptive nonadoption fallback",
                "no_refit_on_validation": True, "final_rule": "Candidate FP<adaptedLR FP and recall>=adaptedLR recall AND>=.59 on SAMEnewtest; fullcoverage",
                "training": {"pairs": len(training), "total_pairs": len(training), "legacy_pairs": 444, "new_pairs": len(new_training),
                             "units": int(training.evaluation_group.nunique()), "original_pairs": 444, "new_units": 600,
                             "sha256": sha(STAGE / "training_pairs.parquet"), "hashes": {"legacy": sha(OLD / "weak_development.parquet"),
                             "new": sha(STAGE / "new_training.parquet"), "combined": sha(STAGE / "training_pairs.parquet")}},
                "validation": manifest["counts"]["validation"], "locked_counts": manifest["counts"]["locked_test"],
                "baseline_model_sha256": sha(ADAPTED / "name_model_lexical_v3_weakdev_v1.json"),
                "bootstrap": {"unit": "paired whole connected unit", "repetitions": 1000, "seed": 20261115,
                              "scope": "Descriptive purposeful-sample percentile intervals, no NP/population guarantee"},
                "input_hashes": inputs(), "code_hashes": {name: sha(ROOT / name) for name in CODE_FILES},
                "environment": environment(), "academic_background": ACADEMIC, "limits": LIMITS}
    write(STAGE / "evaluation_protocol.json", protocol)
    with (STAGE / "development_started.json").open("x", encoding="utf-8") as handle:
        json.dump({"started_utc": now(), "protocol_sha256": sha(STAGE / "evaluation_protocol.json")}, handle)
    models, diagnostics = precision.fit_candidates(training, protocol["training"]["sha256"])
    for learner, model in models.items():
        write(STAGE / f"model_{learner}.json", model)
    write(STAGE / "training_diagnostics.json", diagnostics)
    baseline = read(ADAPTED / "name_model_lexical_v3_weakdev_v1.json")
    research_remediation.validate_model(baseline)
    scores = validation.copy()
    x = research_lexical.matrix(validation)
    for learner, model in models.items():
        scores["p_" + learner] = precision.predict_matrix(model, x)
    scores["p_adapted_baseline"] = [research_remediation.predict(baseline, a, b) for a, b in zip(scores.a, scores.b)]
    scores.to_parquet(STAGE / "validation_scores.parquet", index=False)
    scores.to_csv(STAGE / "validation_scores.csv", index=False)
    grid, decision = precision.select_candidate(scores)
    grid.to_csv(STAGE / "validation_grid.csv", index=False)
    write(STAGE / "chosen_candidate_decision.json", decision)
    selected = dict(models[decision["learner"]], threshold=decision["threshold"])
    precision.validate_model(selected)
    write(STAGE / "chosen_model.json", selected)
    freeze_names = ["evaluation_protocol.json", "training_pairs.parquet", "training_diagnostics.json", "development_started.json",
                    "model_lr.json", "model_gb.json", "model_et.json", "chosen_candidate_decision.json", "chosen_model.json",
                    "validation_scores.parquet", "validation_scores.csv", "validation_grid.csv"]
    freeze = {"frozen_utc": now(), "protocol_sha256": sha(STAGE / "evaluation_protocol.json"),
              "model_sha256": sha(STAGE / "chosen_model.json"), "decision_sha256": sha(STAGE / "chosen_candidate_decision.json"),
              "cohort_manifest_sha256": sha(STAGE / "cohort_manifest.json"), "selected_learner": decision["learner"],
              "threshold": decision["threshold"], "development_eligible": decision["development_eligible"],
              "files": {name: sha(STAGE / name) for name in freeze_names}, "locked_opened": False, "no_refit_on_validation": True}
    write(STAGE / "candidate_freeze.json", freeze)
    print(json.dumps({"candidate_freeze_sha256": sha(STAGE / "candidate_freeze.json"), "freeze": freeze, "decision": decision}, indent=2))


def verify_freeze():
    freeze = read(STAGE / "candidate_freeze.json")
    for name, expected in freeze["files"].items():
        if sha(child(STAGE, name)) != expected:
            raise ValueError("A trained/selected development artifact changed: " + name)
    if (freeze["protocol_sha256"] != sha(STAGE / "evaluation_protocol.json") or freeze["model_sha256"] != sha(STAGE / "chosen_model.json")
            or freeze["decision_sha256"] != sha(STAGE / "chosen_candidate_decision.json") or freeze["cohort_manifest_sha256"] != sha(STAGE / "cohort_manifest.json")):
        raise ValueError("Candidate freeze binding changed")
    return freeze


def result_rows(scores, threshold):
    return [precision.measures(scores, scores.p_adapted_baseline, "adapted_baseline", .5),
            precision.measures(scores, scores.p_selected_candidate, "selected_candidate", threshold)]


def intervals(scores, threshold):
    groups = list(scores.evaluation_group.unique())
    positions = {group: np.flatnonzero(scores.evaluation_group.to_numpy() == group) for group in groups}
    y = scores.label.to_numpy(dtype=int)
    candidate = scores.p_selected_candidate.to_numpy() >= threshold
    baseline = scores.p_adapted_baseline.to_numpy() >= .5
    def effects(indices):
        labels, a, b = y[indices], candidate[indices], baseline[indices]
        positive, negative = labels == 1, labels == 0
        return {"fp_count_difference": int((a & negative).sum() - (b & negative).sum()),
                "fpr_difference": float(a[negative].mean() - b[negative].mean()),
                "recall_difference": float(a[positive].mean() - b[positive].mean()),
                "error_rate_difference": float((a != labels).mean() - (b != labels).mean())}
    draws = {key: [] for key in effects(np.arange(len(scores)))}
    rng = np.random.default_rng(20261115)
    for _ in range(1000):
        indices = np.concatenate([positions[groups[i]] for i in rng.integers(0, len(groups), len(groups))])
        for key, value in effects(indices).items():
            draws[key].append(value)
    return {"status": "descriptive_paired_connected_unit_percentiles", "units": len(groups), "repetitions": 1000,
            "seed": 20261115, "candidate_minus_baseline": {key: {"point": value, "lower": float(np.quantile(draws[key], .025)), "upper": float(np.quantile(draws[key], .975))}
                for key, value in effects(np.arange(len(scores))).items()},
            "limitation": "Purposeful weak-label sample; no NP or population risk guarantee. Counts resample the same number of connected units."}


def plot(scores, results):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from sklearn.metrics import precision_recall_curve
    figure, axes = plt.subplots(1, 2, figsize=(11.5, 4.8))
    labels = ["Frozen adapted LR", "Validation-selected\ncandidate"]
    x = np.arange(2)
    axes[0].bar(x - .17, [row["fp"] for row in results], .34, label="False matches", color="#c26836")
    axes[0].bar(x + .17, [row["fn"] for row in results], .34, label="Missed same-filer names", color="#426d98")
    axes[0].set_xticks(x, labels)
    axes[0].set(ylabel="Wrong full-coverage decisions", title="Fresh weak test: both error types")
    axes[0].legend(loc="upper center", bbox_to_anchor=(.5, 1.0), frameon=False)
    maximum = max(max(row["fp"], row["fn"]) for row in results)
    axes[0].set_ylim(0, maximum * 1.35 + 2)
    for index, row in enumerate(results):
        axes[0].text(index - .17, row["fp"] + 1, str(row["fp"]), ha="center")
        axes[0].text(index + .17, row["fn"] + 1, str(row["fn"]), ha="center")
    for method, color, label in [("adapted_baseline", "#426d98", "Frozen adapted LR"), ("selected_candidate", "#258574", "Selected candidate")]:
        p, r, _ = precision_recall_curve(scores.label, scores["p_" + method])
        axes[1].step(r, p, where="post", color=color, label=label)
        row = next(row for row in results if row["method"] == method)
        axes[1].scatter([row["recall"]], [row["precision"]], color=color, s=48, edgecolors="white", zorder=4)
    axes[1].axvline(.59, color="#777777", linestyle=":", label="Absolute recall floor .59")
    axes[1].set(xlabel="Positive recall", ylabel="Precision", xlim=(0, 1.01), ylim=(0, 1.04), title="PR curves; dots use frozen thresholds")
    axes[1].legend(loc="lower left", frameon=False, fontsize=9)
    for ax in axes:
        ax.spines[["right", "top"]].set_visible(False)
    figure.suptitle("Round five: one validation-selected candidate, one untouched assessment", fontsize=13)
    figure.text(.5, .015, "Weak SEC filer-name labels; constructed historical-company pairs; full coverage; uncalibrated scores.", ha="center", fontsize=9)
    figure.tight_layout(rect=[0, .065, 1, .94])
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(FIGURE, dpi=180)
    plt.close(figure)


def final(key_path, authorization_path):
    protocol, freeze = registration(), verify_freeze()
    expected = {"candidate_freeze_sha256": sha(STAGE / "candidate_freeze.json"), "protocol_sha256": sha(STAGE / "evaluation_protocol.json"),
                "model_sha256": sha(STAGE / "chosen_model.json"), "cohort_manifest_sha256": sha(STAGE / "cohort_manifest.json")}
    authorization = read(authorization_path)
    if authorization.get("authorized_once_only_final") is not True or any(authorization.get(key) != value for key, value in expected.items()):
        raise ValueError("Root authorization must bind chosen model/threshold/protocol/cohort before test unseal")
    with (STAGE / "final_unseal_started.json").open("x", encoding="utf-8") as handle:
        json.dump({"started_utc": now(), "authorization_sha256": sha(authorization_path), **expected}, handle, indent=2)
    from cryptography.fernet import Fernet
    plaintext = Fernet(Path(key_path).read_bytes()).decrypt((STAGE / "locked_test.fernet").read_bytes())
    manifest = read(STAGE / "cohort_manifest.json")
    if hashlib.sha256(plaintext).hexdigest() != manifest["locked_plaintext_sha256"]:
        raise ValueError("Locked plaintext differs from its prescore hash")
    payload = json.loads(plaintext)
    frame = pd.DataFrame(payload["rows"])
    development = pd.concat([pd.read_parquet(STAGE / "new_training.parquet"), pd.read_parquet(STAGE / "validation.parquet")], ignore_index=True)
    pool, _, _ = pool_context()
    counts = validate_new(frame, "locked_test", manifest["counts"]["locked_test"], other_components=components(development), other_aliases=cached_aliases(pool, ciks(development)))
    if counts["units"] != 200:
        raise ValueError("Final test must use the approved200connected units")
    (STAGE / "final_released_cohort.json").write_bytes(plaintext)
    selected = read(STAGE / "chosen_model.json")
    baseline = read(ADAPTED / "name_model_lexical_v3_weakdev_v1.json")
    precision.validate_model(selected)
    research_remediation.validate_model(baseline)
    scores = frame.copy()
    scores["p_selected_candidate"] = precision.predict_matrix(selected, research_lexical.matrix(frame))
    scores["p_adapted_baseline"] = [research_remediation.predict(baseline, a, b) for a, b in zip(frame.a, frame.b)]
    scores.to_parquet(STAGE / "final_scores.parquet", index=False)
    scores.to_csv(STAGE / "final_scores.csv", index=False)
    results = result_rows(scores, selected["threshold"])
    by_kind = [{"kind": kind, **row} for kind, group in scores.groupby("kind", sort=False) for row in result_rows(group, selected["threshold"])]
    pd.DataFrame(results).to_csv(STAGE / "metrics.csv", index=False)
    pd.DataFrame(by_kind).to_csv(STAGE / "by_kind.csv", index=False)
    uncertainty = intervals(scores, selected["threshold"])
    plot(scores, results)
    criterion = precision.final_criterion(results)
    decision = read(STAGE / "chosen_candidate_decision.json")
    selection = {"status": decision["selection_status"], "learner": decision["learner"], "threshold": decision["threshold"],
                 "validation_recall_floor": decision["validation_recall_floor"], "eligible_operating_points": decision["eligible_operating_points"],
                 "rule": decision["reason"], "validation_baseline_fp": decision["baseline_validation"]["fp"],
                 "validation_baseline_recall": decision["baseline_validation"]["recall"]}
    summary = {"experiment_version": precision.VERSION, "final_test_present": True, "completed_utc": now(), **expected,
               "training": protocol["training"], "selection": selection,
               "validation": {**protocol["validation"], "manifest_sha256": expected["cohort_manifest_sha256"]},
               "fresh_test": {"pairs": counts["rows"], "connected_units": counts["units"], "endpoint_filers": counts["companies"],
                              "positive_pairs": counts["positive_pairs"], "negative_pairs": counts["negative_pairs"],
                              "manifest_sha256": expected["cohort_manifest_sha256"]},
               "selected_learner": selected["learner"], "selected_threshold": selected["threshold"],
               "development_eligible": freeze["development_eligible"], "criterion": criterion,
               "confirmation": ("confirmed_on_new_weak_test" if criterion["passed"] else "failed_final_criterion") if freeze["development_eligible"] else "development_infeasible_descriptive_fallback_only",
               "results": results, "by_kind": by_kind, "paired_intervals": uncertainty, "limits": LIMITS,
               "academic_background": ACADEMIC, "deployment": "No automatic production replacement; no post-test candidate or threshold revision"}
    write(STAGE / "summary.json", summary)
    artifact_names = [*freeze["files"], "candidate_freeze.json", "final_unseal_started.json", "final_released_cohort.json",
                      "final_scores.parquet", "final_scores.csv", "metrics.csv", "by_kind.csv", "summary.json"]
    artifact_manifest = {"artifacts": {name: sha(STAGE / name) for name in artifact_names},
                         "figure": {str(FIGURE.relative_to(ROOT)).replace("\\", "/"): sha(FIGURE)}}
    write(STAGE / "artifact_manifest.json", artifact_manifest)
    write(STAGE / "final_unseal_completed.json", {"completed_utc": summary["completed_utc"], **expected,
          "artifact_manifest_sha256": sha(STAGE / "artifact_manifest.json"), "no_post_test_refit_or_selection": True})
    print(json.dumps({"criterion": criterion, "results": results}, indent=2))


def replay():
    registration()
    verify_freeze()
    completed = read(STAGE / "final_unseal_completed.json")
    if completed["artifact_manifest_sha256"] != sha(STAGE / "artifact_manifest.json"):
        raise ValueError("Completed artifact manifest changed")
    manifest = read(STAGE / "artifact_manifest.json")
    for name, expected in manifest["artifacts"].items():
        if sha(child(STAGE, name)) != expected:
            raise ValueError("Saved round-five artifact changed: " + name)
    for name, expected in manifest["figure"].items():
        if sha(child(ROOT, name)) != expected:
            raise ValueError("Saved round-five figure changed")
    summary = read(STAGE / "summary.json")
    if (summary.get("final_test_present") is not True or any(summary.get(key) != completed[key] for key in
            ("candidate_freeze_sha256", "protocol_sha256", "model_sha256", "cohort_manifest_sha256"))):
        raise ValueError("Summary does not bind completed final assessment")
    scores = pd.read_parquet(STAGE / "final_scores.parquet")
    results = result_rows(scores, summary["selected_threshold"])
    if results != summary["results"] or precision.final_criterion(results) != summary["criterion"]:
        raise ValueError("Saved results contradict frozen prediction arithmetic")
    print(json.dumps({"replay": "passed", "no_refit_selection_prediction_or_decryption": True, "criterion": summary["criterion"]}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=("develop", "final", "replay"), default="replay")
    parser.add_argument("--test-key", type=Path)
    parser.add_argument("--authorization", type=Path)
    args = parser.parse_args()
    if args.phase == "develop":
        develop()
    elif args.phase == "final":
        if args.test_key is None or args.authorization is None:
            parser.error("final requires --test-key and --authorization")
        final(args.test_key, args.authorization)
    else:
        replay()


if __name__ == "__main__":
    main()
