"""Separate one-candidate weak-development adaptation and fresh sealed assessment.

train registers the fixed protocol BEFORE fitting. final requires a reviewed,
hash-bound authorization and exclusive once-only marker. Default replay verifies
saved outputs without fitting, predicting, decrypting, or selecting a model.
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
from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from ticker_afterlife import research_lexical, research_remediation as remediation, research_unseen
from prepare_unseen_ml_round4 import alias_keys

STAGE = ROOT / "data/experiments/round4_remediation"
OLD = ROOT / "data/experiments/round4_unseen"
POOL = OLD / "pool_historical_stock"
MODEL = "name_model_lexical_v3_weakdev_v1.json"
FIGURE = ROOT / "docs/figures/round4_remediation_fresh_test.png"
METHODS = ("raw_v2", "lexical_v3", remediation.VERSION)
CODE_FILES = ("scripts/evaluate_ml_remediation_round4.py", "src/ticker_afterlife/research_remediation.py",
              "src/ticker_afterlife/research_lexical.py", "src/ticker_afterlife/research_unseen.py",
              "src/ticker_afterlife/ml.py", "src/ticker_afterlife/matching.py", "scripts/prepare_unseen_ml_round4.py")
LIMITATIONS = [
    "Separate follow-up hypothesis informed by the original released test; original round-four results are unchanged.",
    "Only 444 prior weak-development rows train this one fixed candidate; no primary, secondary or prior final row trains it.",
    "Fresh assessment uses SEC current/former filer-name weak labels and historical-stock metadata, not new primary legal adjudications.",
    "CIK, known component and all cached alias exclusions do not guarantee exhaustive ultimate-parent, publisher or time independence.",
    "Scores are uncalibrated. Purposeful constructed pairs and connected-unit intervals do not establish population accuracy.",
    "One candidate and one fresh assessment; no automatic production promotion and no further tuning after unseal.",
]


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(path, value):
    path = Path(path)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def safe_child(parent, relative):
    candidate = (parent / relative).resolve()
    if not candidate.is_relative_to(parent.resolve()) or candidate == parent.resolve():
        raise ValueError("Manifest path escapes its frozen directory")
    return candidate


def environment():
    return {"python": sys.version.split()[0], **{name: version(name) for name in
            ("numpy", "pandas", "scipy", "scikit-learn", "rapidfuzz", "cryptography")}}


def inputs():
    """Hash all relevant old exclusions and sealed new bytes, without decrypting."""
    paths = [OLD / "weak_probe_manifest.json", OLD / "weak_development.parquet", OLD / "final_weak_scores.parquet",
             OLD / "primary_reserved_components.csv", OLD / "final_unseal_completed.json",
             OLD / "evaluation_protocol.json",
             POOL / "pool_manifest.json", POOL / "pool_design.json", STAGE / "fresh_protocol.json",
             STAGE / "fresh_cohort_manifest.json", STAGE / "fresh_locked_test.fernet"]
    weak = read(OLD / "weak_probe_manifest.json")
    if sha(OLD / "weak_development.parquet") != weak["weak_development_sha256"]:
        raise ValueError("Frozen weak-development training bytes changed")
    completed = read(OLD / "final_unseal_completed.json")
    if sha(OLD / "final_weak_scores.parquet") != completed["score_hashes"]["final_weak_scores.parquet"]:
        raise ValueError("Prior final weak rows changed; exclusions are no longer frozen")
    for name, expected in read(POOL / "pool_manifest.json")["files"].items():
        path = safe_child(POOL, name)
        if sha(path) != expected:
            raise ValueError("Original frozen pool/exclusion changed: " + name)
        paths.append(path)
    for name in ("name_model_raw_v2.json", "name_model_lexical_v3.json"):
        path = POOL / "frozen_models" / name
        if sha(path) != read(OLD / "evaluation_protocol.json")["protocol"]["frozen_models"][name]:
            raise ValueError("Original frozen baseline model changed: " + name)
        paths.append(path)
    fresh = read(STAGE / "fresh_cohort_manifest.json")
    for name, value in fresh["files"].items():
        expected = value["sha256"] if isinstance(value, dict) else value
        path = safe_child(STAGE, name)
        if sha(path) != expected:
            raise ValueError("Fresh sealed cohort hash mismatch: " + name)
        paths.append(path)
    for name, expected in fresh.get("inputs", {}).items():
        path = safe_child(ROOT, name)
        if sha(path) != expected:
            raise ValueError("Fresh sampling input changed: " + name)
        paths.append(path)
    cipher_hash = fresh.get("fresh_locked_test_sha256", fresh.get("locked_encrypted_sha256"))
    if sha(STAGE / "fresh_locked_test.fernet") != cipher_hash:
        raise ValueError("Fresh ciphertext does not match its frozen manifest")
    return {str(path.relative_to(ROOT)).replace("\\", "/"): sha(path) for path in sorted(set(paths))}


def verify_registration():
    protocol = read(STAGE / "evaluation_protocol.json")
    if protocol["input_hashes"] != inputs():
        raise ValueError("A registered training, model, exclusion or sealed-cohort input changed")
    if protocol["code_hashes"] != {name: sha(ROOT / name) for name in CODE_FILES} or protocol["environment"] != environment():
        raise ValueError("Registered scorer code or numerical environment changed")
    return protocol


def register_and_train():
    STAGE.mkdir(parents=True, exist_ok=True)
    if any((STAGE / name).exists() for name in ("evaluation_protocol.json", MODEL, "candidate_freeze.json", "training_started.json")):
        raise ValueError("Candidate training is already registered; do not refit/reselect")
    frozen_inputs = inputs()
    training = pd.read_parquet(OLD / "weak_development.parquet")
    remediation.validate_training_rows(training)
    if len(training) != 444 or training.evaluation_group.nunique() != 200 or int(training.label.sum()) != 200:
        raise ValueError("Training must be exactly the frozen 444-pair/200-unit weak-development population")
    old_models = {name: sha(POOL / "frozen_models" / name) for name in ("name_model_raw_v2.json", "name_model_lexical_v3.json")}
    protocol = {"experiment": "round4_separate_weakdev_remediation_v1", "registered_utc": now(),
                "registered_before_fit": True, "fresh_test_scores_computed": False,
                "hypothesis": "Development-only adaptation may reduce historical filer-name domain-shift errors using unchanged lexical features",
                "candidate_count": 1, "feature_set": "lexical_v3", "features": research_lexical.feature_names(),
                "training_parameters": remediation.PARAMETERS, "scaler": "StandardScaler fit on training rows only",
                "threshold": .5, "training_pairs": 444, "training_units": 200,
                "training_input": "data/experiments/round4_unseen/weak_development.parquet",
                "training_sha256": sha(OLD / "weak_development.parquet"), "baseline_model_hashes": old_models,
                "criterion": "Strictly fewer fresh forced errors than BOTH frozen raw_v2 and lexical_v3, AND positive recall no lower than frozen lexical_v3",
                "selection": "No feature, hyperparameter, threshold or model search; one fresh assessment, stop regardless of result",
                "input_hashes": frozen_inputs, "code_hashes": {name: sha(ROOT / name) for name in CODE_FILES},
                "environment": environment(), "limitations": LIMITATIONS}
    write(STAGE / "evaluation_protocol.json", protocol)
    with (STAGE / "training_started.json").open("x", encoding="utf-8") as handle:
        json.dump({"started_utc": now(), "protocol_sha256": sha(STAGE / "evaluation_protocol.json")}, handle)
    # No test row is opened; the protocol above is durable before the only fit.
    model, diagnostics = remediation.fit(training, protocol["training_sha256"])
    write(STAGE / MODEL, model)
    write(STAGE / "training_diagnostics.json", diagnostics)
    freeze = {"frozen_utc": now(), "candidate_count": 1, "model_version": remediation.VERSION,
              "model_sha256": sha(STAGE / MODEL), "model_filename": MODEL,
              "protocol_sha256": sha(STAGE / "evaluation_protocol.json"), "training_sha256": protocol["training_sha256"],
              "fresh_cohort_manifest_sha256": sha(STAGE / "fresh_cohort_manifest.json"),
              "fresh_cipher_sha256": sha(STAGE / "fresh_locked_test.fernet"), "code_hashes": protocol["code_hashes"],
              "training_diagnostics_sha256": sha(STAGE / "training_diagnostics.json"),
              "fresh_test_opened": False, "no_selection_or_production_promotion": True}
    write(STAGE / "candidate_freeze.json", freeze)
    print(json.dumps({"candidate_freeze_sha256": sha(STAGE / "candidate_freeze.json"), **freeze}, indent=2))


def validate_fresh(frame):
    required = {"a", "b", "label", "kind", "cik_a", "cik_b", "evaluation_group", "component_id_a", "component_id_b", "split", "cohort_scope"}
    if (frame.empty or not required <= set(frame) or not frame.split.eq("locked_test").all()
            or not frame.cohort_scope.eq("fresh_weak_metadata").all() or not frame.label.isin([0, 1]).all()):
        raise ValueError("Invalid fresh weak-test schema/scope/partition")
    pool = pd.read_csv(POOL / "candidate_pool.csv", dtype=str, keep_default_na=False).set_index("cik")
    prior = pd.concat([pd.read_parquet(OLD / "weak_development.parquet"), pd.read_parquet(OLD / "final_weak_scores.parquet")], ignore_index=True)
    prior_ciks = set(prior.cik_a.astype(str)) | set(prior.cik_b.astype(str))
    prior_components = set(prior.component_id_a) | set(prior.component_id_b)
    reserved = set(pd.read_csv(OLD / "primary_reserved_components.csv", dtype=str).component_id)
    excluded_components = set(pd.read_csv(STAGE / "excluded_prior_components.csv", dtype=str).component_id)
    excluded_aliases = set(read(STAGE / "excluded_prior_alias_keys.json"))
    old_ciks = set(pd.read_csv(POOL / "original_benchmark_ciks.csv", dtype=str).cik)
    old_aliases = set(read(POOL / "original_benchmark_alias_keys.json"))
    prior_aliases = set()
    for cik in prior_ciks:
        row = pool.loc[cik]
        for name in [row["name"], *json.loads(row["aliases_json"])]:
            prior_aliases.update(alias_keys(name))
    assignment = {}
    for row in frame.itertuples(index=False):
        if not isinstance(row.evaluation_group, str) or not row.evaluation_group.strip():
            raise ValueError("Fresh connected units need nonempty IDs")
        if row.kind not in {"same_cik_former_name", "near_first_core_token", "hash_random_distinct_filer"}:
            raise ValueError("Fresh holdout includes an unregistered pair kind")
        if (str(row.cik_a) == str(row.cik_b)) != bool(row.label):
            raise ValueError("Fresh weak label contradicts SEC filer identifiers")
        for cik, component, name in ((str(row.cik_a), row.component_id_a, row.a), (str(row.cik_b), row.component_id_b, row.b)):
            if (cik in prior_ciks | old_ciks or component in prior_components | reserved | excluded_components
                    or cik not in pool.index):
                raise ValueError("A prior test/development/primary-reserved/original company leaked into fresh test")
            record = pool.loc[cik]
            if record["component_id"] != component or record["split"] != "locked_test":
                raise ValueError("Fresh company component/partition differs from the original frozen pool")
            if not isinstance(name, str) or not name.strip() or name not in [record["name"], *json.loads(record["aliases_json"])]:
                raise ValueError("Fresh endpoint name is not in its frozen SEC profile")
            all_aliases = set().union(*(alias_keys(x) for x in [record["name"], *json.loads(record["aliases_json"])]))
            if all_aliases & (prior_aliases | old_aliases | excluded_aliases):
                raise ValueError("A prior/original cached name alias leaked into fresh test")
            if component in assignment and assignment[component] != row.evaluation_group:
                raise ValueError("Fresh component is reused across independent connected units")
            assignment[component] = row.evaluation_group
    if frame[["a", "b", "cik_a", "cik_b"]].duplicated().any() or frame.evaluation_group.nunique() != 200:
        raise ValueError("Fresh holdout needs exactly 200 disjoint units and no duplicate pairs")
    expected = read(STAGE / "fresh_cohort_manifest.json")["counts"]
    actual = {"rows": len(frame), "units": int(frame.evaluation_group.nunique()),
              "companies": len(set(frame.cik_a.astype(str)) | set(frame.cik_b.astype(str))),
              "positive_pairs": int(frame.label.sum()), "negative_pairs": int((frame.label == 0).sum()),
              "by_kind": frame.kind.value_counts().to_dict()}
    if any(expected.get(key) != value for key, value in actual.items()):
        raise ValueError("Fresh decrypted counts differ from prescore frozen manifest")
    return actual


def measures(frame, method):
    y = frame.label.to_numpy(dtype=int)
    probability = frame["p_" + method].to_numpy(dtype=float)
    if not np.isfinite(probability).all() or ((probability < 0) | (probability > 1)).any():
        raise ValueError("Saved probabilities must be finite and bounded")
    prediction = probability >= .5
    both = len(np.unique(y)) == 2
    return {"method": method, "pairs": len(frame), "connected_units": int(frame.evaluation_group.nunique()),
            "positive_pairs": int((y == 1).sum()), "negative_pairs": int((y == 0).sum()),
            "errors": int((prediction != y).sum()), "error_rate": float((prediction != y).mean()),
            "precision": float(precision_score(y, prediction, zero_division=0)) if both else None,
            "recall": float(recall_score(y, prediction, zero_division=0)) if both else None,
            "f1": float(f1_score(y, prediction, zero_division=0)) if both else None,
            "auc": float(roc_auc_score(y, probability)) if both else None,
            "average_precision": float(average_precision_score(y, probability)) if both else None,
            "coverage": 1., "fp": int(((prediction == 1) & (y == 0)).sum()),
            "fn": int(((prediction == 0) & (y == 1)).sum()), "tp": int(((prediction == 1) & (y == 1)).sum()),
            "tn": int(((prediction == 0) & (y == 0)).sum())}


def criterion(results):
    rows = {row["method"]: row for row in results}
    candidate, raw, lexical = (rows[method] for method in (remediation.VERSION, "raw_v2", "lexical_v3"))
    passed = (candidate["errors"] < raw["errors"] and candidate["errors"] < lexical["errors"]
              and candidate["recall"] is not None and lexical["recall"] is not None
              and candidate["recall"] >= lexical["recall"])
    return {"passed": bool(passed), "candidate_errors": candidate["errors"], "raw_v2_errors": raw["errors"],
            "lexical_v3_errors": lexical["errors"], "candidate_positive_recall": candidate["recall"],
            "lexical_v3_positive_recall": lexical["recall"],
            "rule": "Strictly fewer errors than BOTH baselines and no lower positive recall than frozen lexical_v3"}


def paired_intervals(frame):
    # Paired whole-unit resampling compares fixed predictions; no refit or tuning.
    groups = list(frame.evaluation_group.unique())
    positions = {group: np.flatnonzero(frame.evaluation_group.to_numpy() == group) for group in groups}
    y = frame.label.to_numpy(dtype=int)
    errors = {method: (frame["p_" + method].to_numpy() >= .5) != y for method in METHODS}
    rng = np.random.default_rng(20261114)
    differences = {method: [] for method in METHODS[:2]}
    for _ in range(1000):
        indices = np.concatenate([positions[groups[i]] for i in rng.integers(0, len(groups), len(groups))])
        for baseline in differences:
            differences[baseline].append(float(errors[remediation.VERSION][indices].mean() - errors[baseline][indices].mean()))
    return {"status": "descriptive_paired_connected_unit_percentiles", "units": len(groups), "repetitions": 1000,
            "seed": 20261114, "candidate_minus_baseline_error_rate": {
                key: {"point": float(errors[remediation.VERSION].mean() - errors[key].mean()),
                      "lower": float(np.quantile(values, .025)), "upper": float(np.quantile(values, .975))}
                for key, values in differences.items()},
            "limitation": "Purposeful weak-label sample; these grouped resampling intervals are not population guarantees"}


def plot_results(results):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    figure, axes = plt.subplots(1, 2, figsize=(10, 4.3))
    labels = ["Frozen raw v2", "Frozen lexical v3", "WeakDEV adapted\nlexical v3"]
    x = np.arange(3)
    axes[0].bar(x, [row["errors"] for row in results], color=["#8295ac", "#547aa5", "#218a78"])
    axes[0].set(ylabel="Wrong forced decisions at threshold 0.5", title="Fresh weak-label test: errors")
    for index, row in enumerate(results):
        axes[0].text(index, row["errors"] + 1, str(row["errors"]), ha="center")
    axes[0].set_ylim(0, max(row["errors"] for row in results) * 1.18 + 1)
    axes[1].bar(x - .17, [row["precision"] for row in results], width=.34, label="Precision", color="#326b9d")
    axes[1].bar(x + .17, [row["recall"] for row in results], width=.34, label="Positive recall", color="#d18a3d")
    axes[1].set(ylim=(0, 1.08), title="Class tradeoff; full coverage for every model")
    axes[1].legend(loc="upper left")
    for ax in axes:
        ax.set_xticks(x, labels, fontsize=9)
        ax.spines[["right", "top"]].set_visible(False)
    figure.suptitle("One fixed adaptation; one fresh 200-unit assessment", fontsize=13)
    figure.text(.5, .015, "SEC filer-name weak labels; historical-stock sample; uncalibrated scores; original unseen study unchanged.", ha="center", fontsize=9)
    figure.tight_layout(rect=[0, .06, 1, .94])
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(FIGURE, dpi=180)
    plt.close(figure)


def final(key_path, authorization_path):
    protocol = verify_registration()
    freeze = read(STAGE / "candidate_freeze.json")
    if (freeze["protocol_sha256"] != sha(STAGE / "evaluation_protocol.json")
            or freeze["model_sha256"] != sha(STAGE / MODEL)
            or freeze["training_diagnostics_sha256"] != sha(STAGE / "training_diagnostics.json")):
        raise ValueError("Candidate freeze changed before final assessment")
    authorization = read(authorization_path)
    expected = {"candidate_freeze_sha256": sha(STAGE / "candidate_freeze.json"),
                "protocol_sha256": sha(STAGE / "evaluation_protocol.json"), "model_sha256": sha(STAGE / MODEL),
                "fresh_cohort_manifest_sha256": sha(STAGE / "fresh_cohort_manifest.json")}
    if authorization.get("authorized_once_only_final") is not True or any(authorization.get(k) != v for k, v in expected.items()):
        raise ValueError("Final assessment requires root authorization bound to all frozen candidate/cohort hashes")
    # Exclusivity precedes decryption and inference. A failure must be audited,
    # not retried after score inspection with a different model or threshold.
    with (STAGE / "final_unseal_started.json").open("x", encoding="utf-8") as handle:
        json.dump({"started_utc": now(), "authorization_sha256": sha(authorization_path), **expected}, handle, indent=2)
    from cryptography.fernet import Fernet
    plaintext = Fernet(Path(key_path).read_bytes()).decrypt((STAGE / "fresh_locked_test.fernet").read_bytes())
    if hashlib.sha256(plaintext).hexdigest() != read(STAGE / "fresh_cohort_manifest.json")["locked_plaintext_sha256"]:
        raise ValueError("Fresh decrypted bytes differ from the prescore plaintext hash")
    payload = json.loads(plaintext)
    frame = pd.DataFrame(payload["rows"])
    counts = validate_fresh(frame)
    (STAGE / "fresh_released_adjudication.json").write_bytes(plaintext)
    models = research_unseen.load_models(POOL / "frozen_models", protocol["baseline_model_hashes"])
    candidate = read(STAGE / MODEL)
    remediation.validate_model(candidate)
    scores = research_unseen.score_pairs(frame, models)
    scores["p_" + remediation.VERSION] = [remediation.predict(candidate, a, b) for a, b in zip(frame.a, frame.b)]
    scores.to_parquet(STAGE / "fresh_scores.parquet", index=False)
    scores.to_csv(STAGE / "fresh_scores.csv", index=False)
    results = [measures(scores, method) for method in METHODS]
    kinds = [{"kind": kind, **measures(group, method)} for kind, group in scores.groupby("kind", sort=False) for method in METHODS]
    pd.DataFrame(results).to_csv(STAGE / "metrics.csv", index=False)
    pd.DataFrame(kinds).to_csv(STAGE / "by_kind.csv", index=False)
    intervals = paired_intervals(scores)
    plot_results(results)
    summary = {"experiment_version": "round4_separate_weakdev_remediation_v1", "final_test_present": True,
               "completed_utc": now(), "protocol_sha256": expected["protocol_sha256"],
               "candidate_freeze_sha256": expected["candidate_freeze_sha256"],
               "training": {"pairs": 444, "units": 200, "sha256": protocol["training_sha256"]},
               "fresh_test": {"pairs": counts["rows"], "connected_units": counts["units"],
                              "positive_pairs": counts["positive_pairs"], "negative_pairs": counts["negative_pairs"],
                              "endpoint_filers": counts["companies"], "manifest_sha256": expected["fresh_cohort_manifest_sha256"]},
               "criterion": criterion(results), "results": results, "by_kind": kinds,
               "paired_intervals": intervals, "limitations": LIMITATIONS,
               "deployment": "No automatic production model replacement; stop after this single fresh assessment"}
    write(STAGE / "summary.json", summary)
    artifact_names = [MODEL, "evaluation_protocol.json", "candidate_freeze.json", "training_started.json", "training_diagnostics.json",
                      "fresh_scores.parquet", "fresh_scores.csv", "metrics.csv", "by_kind.csv", "summary.json",
                      "fresh_released_adjudication.json", "final_unseal_started.json"]
    artifact_hashes = {name: sha(STAGE / name) for name in artifact_names}
    write(STAGE / "artifact_manifest.json", {"artifacts": artifact_hashes, "figure": {str(FIGURE.relative_to(ROOT)).replace("\\", "/"): sha(FIGURE)}})
    write(STAGE / "final_unseal_completed.json", {"completed_utc": summary["completed_utc"], **expected,
          "artifact_manifest_sha256": sha(STAGE / "artifact_manifest.json"), "no_post_test_refit_or_selection": True})
    print(json.dumps({"criterion": summary["criterion"], "results": results}, indent=2))


def replay():
    verify_registration()
    completed = read(STAGE / "final_unseal_completed.json")
    if completed["artifact_manifest_sha256"] != sha(STAGE / "artifact_manifest.json"):
        raise ValueError("Completed artifact manifest changed")
    manifest = read(STAGE / "artifact_manifest.json")
    for name, expected in manifest["artifacts"].items():
        if sha(safe_child(STAGE, name)) != expected:
            raise ValueError("Saved remediation output changed: " + name)
    for name, expected in manifest["figure"].items():
        if sha(safe_child(ROOT, name)) != expected:
            raise ValueError("Saved remediation figure changed")
    summary = read(STAGE / "summary.json")
    if (summary.get("final_test_present") is not True or summary["protocol_sha256"] != completed["protocol_sha256"]
            or summary["candidate_freeze_sha256"] != completed["candidate_freeze_sha256"]):
        raise ValueError("Saved summary is not the completed frozen assessment")
    # Recompute only descriptive arithmetic from saved scores, never predictions.
    scores = pd.read_parquet(STAGE / "fresh_scores.parquet")
    results = [measures(scores, method) for method in METHODS]
    if results != summary["results"] or criterion(results) != summary["criterion"]:
        raise ValueError("Saved metrics contradict the immutable saved scores")
    print(json.dumps({"replay": "passed", "no_refit_prediction_decryption_or_selection": True,
                      "criterion": summary["criterion"]}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=("train", "final", "replay"), default="replay")
    parser.add_argument("--fresh-key", type=Path)
    parser.add_argument("--authorization", type=Path)
    args = parser.parse_args()
    if args.phase == "train":
        register_and_train()
    elif args.phase == "final":
        if args.fresh_key is None or args.authorization is None:
            parser.error("final requires --fresh-key and --authorization")
        final(args.fresh_key, args.authorization)
    else:
        replay()


if __name__ == "__main__":
    main()
