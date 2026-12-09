"""Paired feature ablation on frozen issuer-disjoint weak-label pairs.

The 13 original same-ticker cases are excluded from EVERY training fit. They
are retained only as post-hoc diagnostics. This script never reads adjudication
files, changes the production resolver or overwrites the previous release OOF.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
import pandas as pd

from ticker_afterlife import config, ml, selective


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def same_training_implementation(registered_path: Path, current_path: Path) -> bool:
    """Allow only explicit inference-validation changes around frozen fitting.

    Compare the full module AST, including imports/constants/feature extraction,
    after removing only the two inference entry points. Any training change
    requires a new experiment directory rather than cached-protocol reuse.
    """
    def training_ast(path):
        module = ast.parse(path.read_text(encoding="utf-8"))
        module.body = [node for node in module.body if not
                       (isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                        and node.name in ("predict", "validate_saved_model"))]
        return ast.dump(module, include_attributes=False)
    return training_ast(registered_path) == training_ast(current_path)


def verify_prediction_cache(scored: pd.DataFrame, metadata: dict, released: pd.DataFrame,
                            feature_set: str) -> None:
    """Check population, score range and actual split/exclusion semantics."""
    columns = ["a", "b", "label", "kind", "cik_a", "cik_b", "pair_position", "validation_split"]
    if len(scored) != len(released) or not set(columns + ["p_rule", "p_logistic", "p_boosting"]) <= set(scored):
        raise ValueError("Cached predictions have an incomplete pair/schema population")
    if not scored[columns].fillna("").astype(str).reset_index(drop=True).equals(
            released[columns].fillna("").astype(str).reset_index(drop=True)):
        raise ValueError("Cached predictions changed original pair values, labels, ordering or folds")
    probabilities = scored[["p_rule", "p_logistic", "p_boosting"]].to_numpy(dtype=float)
    if not np.isfinite(probabilities).all() or ((probabilities < 0) | (probabilities > 1)).any():
        raise ValueError("Cached model scores must be finite values in [0, 1]")
    validation = metadata.get("validation", {})
    expected = {"scheme": "unordered_issuer_fold_pairs", "issuer_folds": 5, "random_state": 42,
                "feature_set": feature_set, "features": ml.feature_names(feature_set),
                "training_excluded_kinds": ["hard_same_ticker"], "input_pairs": len(released),
                "evaluated_pairs": len(released), "all_pairs_scored_once": True}
    if any(validation.get(key) != value for key, value in expected.items()):
        raise ValueError("Cached validation metadata does not match the registered feature/exclusion protocol")
    actual_splits = list(ml.issuer_pair_folds(released, folds=5))
    splits = validation.get("splits", [])
    if validation.get("validation_splits") != len(actual_splits) or len(splits) != len(actual_splits):
        raise ValueError("Cached validation split count differs from the registered folds")
    eligible = released.kind.ne("hard_same_ticker").to_numpy()
    for number, ((train, test), details) in enumerate(zip(actual_splits, splits), start=1):
        if (details.get("split") != number or details.get("train_pairs") != int(eligible[train].sum())
                or details.get("excluded_training_pairs") != int((~eligible[train]).sum())
                or details.get("test_pairs") != len(test)
                or not scored.iloc[test].validation_split.eq(number).all()):
            raise ValueError("Cached split counts do not preserve diagnostic training exclusion")


def metrics(frame: pd.DataFrame, feature_set: str) -> pd.DataFrame:
    scopes = [("all", frame), ("primary_nonhard", frame[frame.kind.ne("hard_same_ticker")]),
              ("posthoc_hard_same_ticker", frame[frame.kind.eq("hard_same_ticker")])]
    scopes += [("kind:" + kind, group) for kind, group in frame.groupby("kind")]
    rows = []
    for scope, group in scopes:
        if group.empty:
            continue
        for model in ("rule", "logistic", "boosting"):
            threshold = ml.MATCH_THRESHOLD if model == "rule" else .5
            wrong = group[f"p_{model}"].ge(threshold).ne(group.label.astype(bool))
            rows.append({"scope": scope, "feature_set": feature_set, "model": model,
                         "n": len(group), "errors": int(wrong.sum()), "accuracy": 1 - wrong.mean(),
                         **ml._metrics(group.label.to_numpy(), group[f"p_{model}"].to_numpy(), threshold)})
    return pd.DataFrame(rows)


def plot_comparison(table: pd.DataFrame, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.2), constrained_layout=True)
    for ax, metric, scope, title in zip(axes, ("f1", "avg_precision", "errors"),
            ("primary_nonhard", "primary_nonhard", "posthoc_hard_same_ticker"),
            ("Primary non-diagnostic pairs: F1", "Primary pairs: average precision", "Post-hoc only: 13 weak-negative cases")):
        for offset, feature_set, color, label in [(-.18, "baseline", "#2166ac", "Legacy comparison features"),
                                                 (.18, "raw_v2", "#7b3294", "Raw-information extension")]:
            part = table[table.scope.eq(scope) & table.feature_set.eq(feature_set)].set_index("model")
            values = part.loc[["logistic", "boosting"], metric].to_numpy()
            bars = ax.bar(np.arange(2) + offset, values, width=.34, label=label, color=color)
            ax.bar_label(bars, fmt="%d" if metric == "errors" else "%.3f", fontsize=9, padding=3)
        ax.set_xticks([0, 1], ["Logistic", "Boosting"])
        ax.set_title(title, fontsize=10)
        ax.set_ylim(0, 13.8 if metric == "errors" else 1.06)
        ax.grid(axis="y", alpha=.18)
        ax.set_axisbelow(True)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=True, facecolor="white", edgecolor="none", fontsize=8,
               loc="outside lower center", ncol=2)
    fig.suptitle("Same pairs and issuer splits; diagnostic cases never enter training", fontsize=13)
    fig.savefig(path, dpi=180, facecolor="white")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=config.DATA / "experiments" / "round2_ml")
    parser.add_argument("--source-oof", type=Path, default=config.OUT / "name_model_oof.parquet")
    args = parser.parse_args()
    output = args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    frozen = output / "baseline_release"
    frozen.mkdir(exist_ok=True)
    baseline_oof = frozen / "name_model_oof.parquet"
    if not baseline_oof.exists():
        sources = [args.source_oof] + [config.OUT / name for name in
            ("name_model_validation.json", "name_model_selective.json", "name_model_risk_coverage.csv",
             "name_model_review_queue.csv", "name_model.json")]
        sources += [config.ROOT / "docs" / "RESULTS.md"]
        for source in sources:
            if source.exists():
                shutil.copy2(source, frozen / source.name)
        (frozen / "manifest.json").write_text(json.dumps({
            "frozen_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source_role": "Previous released weak-label experiment, frozen before this feature comparison",
            "files": {p.name: sha(p) for p in frozen.iterdir() if p.is_file()}}, indent=2) + "\n", encoding="utf-8")
    frozen_manifest = json.loads((frozen / "manifest.json").read_text(encoding="utf-8"))
    for name, expected in frozen_manifest["files"].items():
        if sha(frozen / name) != expected:
            raise ValueError("Frozen baseline bytes changed: " + name)
    released = pd.read_parquet(baseline_oof)
    pairs = released[["a", "b", "label", "kind", "cik_a", "cik_b"]].copy().reset_index(drop=True)
    artifact_manifest_path = output / "fitted_artifact_manifest.json"
    artifact_manifest = (json.loads(artifact_manifest_path.read_text(encoding="utf-8"))
                         if artifact_manifest_path.exists() else {"files": {}})
    for name, expected_hash in artifact_manifest["files"].items():
        if sha(output / name) != expected_hash:
            raise ValueError("Frozen fitted artifact bytes changed: " + name)
    def anchor_artifacts(*paths):
        for path in paths:
            artifact_manifest["files"][path.name] = sha(path)
        artifact_manifest.setdefault("recorded_at_utc", datetime.now(timezone.utc).isoformat(timespec="seconds"))
        artifact_manifest.setdefault("scope", "Post-fit integrity hashes, not preregistered expected results")
        temporary = artifact_manifest_path.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(artifact_manifest, indent=2) + "\n", encoding="utf-8")
        temporary.replace(artifact_manifest_path)
    design = {
        "benchmark_sha256": sha(baseline_oof), "pair_count": len(pairs),
        "feature_sets": {name: ml.feature_names(name) for name in ("baseline", "raw_v2")},
        "excluded_from_every_training_fit": ["hard_same_ticker"], "issuer_folds": 5,
        "split_seed": 42, "learners": ["logistic", "boosting"],
        "fixed_threshold": .5, "hyperparameter_search": False,
        "primary_scope": "All supplied weak-label pairs except hard_same_ticker",
        "diagnostic_scope": "Original 13 hard_same_ticker weak-negative cases; no tuning or adjudication labels",
        "production_promotion": "none; no resolver or threshold replacement",
        "ml_implementation_sha256": sha(config.ROOT / "src/ticker_afterlife/ml.py"),
        "script_sha256": sha(Path(__file__)),
        "environment": {name: version(name) for name in ("scikit-learn", "pandas", "numpy")},
    }
    design_path = output / "design.json"
    fitting_allowed = True
    if design_path.exists():
        registered = json.loads(design_path.read_text(encoding="utf-8"))
        expected = dict(registered["design"])
        observed = dict(design)
        registered_script = expected.pop("script_sha256")
        current_script = observed.pop("script_sha256")
        registered_ml = expected.pop("ml_implementation_sha256")
        current_ml = observed.pop("ml_implementation_sha256")
        if expected != observed:
            raise ValueError("Registered experiment differs; choose a new output directory rather than overwrite its design")
        if registered_script != current_script or registered_ml != current_ml:
            # Model fitting and the pair population are frozen. A reporting /
            # artifact-export revision may consume the already verified scores,
            # but must never silently fit new candidates under an old protocol.
            snapshot = output / "registered_protocol.py"
            complete = all((output / f"oof_{name}.parquet").exists() and
                           (output / f"validation_{name}.json").exists() for name in ("baseline", "raw_v2"))
            complete = complete and (output / "experimental_name_model_raw_v2.json").exists()
            if not complete or not snapshot.exists() or sha(snapshot) != registered_script:
                raise ValueError("Changed report script requires complete frozen predictions and exact registered-protocol bytes; choose a new experiment for refitting")
            if registered_ml != current_ml:
                implementation = output / "registered_ml_implementation.py"
                if (not implementation.exists() or sha(implementation) != registered_ml
                        or not same_training_implementation(implementation, config.ROOT / "src/ticker_afterlife/ml.py")):
                    raise ValueError("Changed ML training/feature implementation requires a new experiment; only verified inference-validation changes may reuse frozen results")
            fitting_allowed = False
            amendment = {"recorded_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                         "scope": "Reporting/research export and stricter inference/cache validation only; no candidate, feature, fitting or threshold changes",
                         "registered_script_sha256": registered_script, "report_script_sha256": current_script,
                         "registered_ml_sha256": registered_ml, "current_ml_sha256": current_ml,
                         "training_module_ast_unchanged_excluding_inference": True,
                         "fitting_allowed_in_this_revision": False}
            amendment_path = output / ("validation_revision.json" if registered_ml != current_ml else "reporting_revision.json")
            amendment_path.write_text(json.dumps(amendment, indent=2) + "\n", encoding="utf-8")
            design = registered["design"]
    else:
        shutil.copy2(Path(__file__), output / "registered_protocol.py")
        shutil.copy2(config.ROOT / "src/ticker_afterlife/ml.py", output / "registered_ml_implementation.py")
        design_path.write_text(json.dumps({"registered_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "registered_before_candidate_fitting": True, "design": design}, indent=2) + "\n", encoding="utf-8")
    print(f"Frozen benchmark: {len(pairs):,} pairs; {pairs.kind.eq('hard_same_ticker').sum()} diagnostic pairs excluded from all training", flush=True)
    outputs, tables = {}, []
    for feature_set in ("baseline", "raw_v2"):
        path = output / f"oof_{feature_set}.parquet"
        metadata_path = output / f"validation_{feature_set}.json"
        if path.exists() and metadata_path.exists():
            if not {path.name, metadata_path.name} <= set(artifact_manifest["files"]):
                raise ValueError("Cached predictions lack an integrity manifest; use a new output directory")
            scored = pd.read_parquet(path)
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            if metadata.get("prediction_sha256") != sha(path):
                raise ValueError("Cached held-out predictions changed")
            print(f"Reusing verified {feature_set} held-out predictions", flush=True)
        else:
            if not fitting_allowed:
                raise ValueError("Reporting/inference-validation revision cannot fit missing candidates")
            print(f"Fitting paired {feature_set} representation", flush=True)
            table, _ = ml.evaluate(pairs, feature_set=feature_set,
                                   exclude_kinds_from_training=("hard_same_ticker",))
            scored = table.attrs["predictions"]
            config.write_parquet_atomic(scored, path)
            metadata = {"validation": table.attrs["validation"], "prediction_sha256": sha(path)}
            metadata_path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
            anchor_artifacts(path, metadata_path)
        verify_prediction_cache(scored, metadata, released, feature_set)
        outputs[feature_set] = scored
        tables.append(metrics(scored, feature_set))
        curves = selective.risk_coverage(scored)
        curves.to_csv(output / f"risk_coverage_{feature_set}.csv", index=False)
    results = pd.concat(tables, ignore_index=True)
    results.to_csv(output / "metrics.csv", index=False)
    differences = []
    primary = pairs.kind.ne("hard_same_ticker").to_numpy()
    for model in ("logistic", "boosting"):
        old = outputs["baseline"][f"p_{model}"].to_numpy() >= .5
        new = outputs["raw_v2"][f"p_{model}"].to_numpy() >= .5
        y = pairs.label.to_numpy()
        old_error, new_error = old != y, new != y
        differences.append({"model": model, "primary_pairs": int(primary.sum()),
            "paired_errors_corrected": int((primary & old_error & ~new_error).sum()),
            "paired_new_errors": int((primary & ~old_error & new_error).sum()),
            "unchanged_wrong": int((primary & old_error & new_error).sum()),
            "unchanged_correct": int((primary & ~old_error & ~new_error).sum())})
    pd.DataFrame(differences).to_csv(output / "paired_error_changes.csv", index=False)
    candidate_path = output / "experimental_name_model_raw_v2.json"
    if candidate_path.exists():
        if candidate_path.name not in artifact_manifest["files"]:
            raise ValueError("Cached research candidate lacks an integrity hash")
        model = json.loads(candidate_path.read_text(encoding="utf-8"))
    else:
        if not fitting_allowed:
            raise ValueError("Reporting/inference-validation revision cannot fit a missing research model")
        model = ml.fit_and_save(pairs[pairs.kind.ne("hard_same_ticker")], .5, feature_set="raw_v2",
                                output_path=candidate_path)
        model.update(role="experimental_not_promoted", training_excluded_kinds=["hard_same_ticker"],
                     training_pairs=int(primary.sum()), benchmark_sha256=design["benchmark_sha256"])
        candidate_path.write_text(json.dumps(model, indent=2) + "\n", encoding="utf-8")
        anchor_artifacts(candidate_path)
    ml.validate_saved_model(model)
    if (model.get("feature_set") != "raw_v2" or model.get("features") != ml.feature_names("raw_v2")
            or model.get("benchmark_sha256") != design["benchmark_sha256"]
            or model.get("training_excluded_kinds") != ["hard_same_ticker"]
            or model.get("training_pairs") != int(primary.sum()) or model.get("threshold") != .5):
        raise ValueError("Saved research candidate does not match the registered population and representation")
    legacy_path = config.OUT / "name_model.json"
    legacy_hash = sha(legacy_path) if legacy_path.exists() else None
    research_model = dict(model, role="research_name_matching_not_production_resolver",
                          research_model_version="raw_v2_20261114", score_calibration="uncalibrated",
                          comparison_scope="Paired 20,591 non-diagnostic weak-label rows; 13 post-hoc diagnostic rows excluded from all fitting",
                          validation_artifacts="data/experiments/round2_ml/summary.json",
                          production_rejection_threshold_changed=False)
    target = config.OUT / "name_model_raw_v2.json"
    temporary = target.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(research_model, indent=2) + "\n", encoding="utf-8")
    temporary.replace(target)
    if (sha(legacy_path) if legacy_path.exists() else None) != legacy_hash:
        raise RuntimeError("Legacy model unexpectedly changed during versioned research export")
    plot_comparison(results, output / "feature_comparison.png")
    summary = {"generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "design": design,
        "metrics": json.loads(results.to_json(orient="records")), "paired_changes": differences,
        "interpretation": "Paired descriptive ablation on sampled weak labels; folds share training observations, so no independent-fold significance claim. CIK exclusion is not corporate-family exclusion. Legal forms/classes/tags are comparisons, never automatic identity labels. No production promotion.",
        "prior_release_difference": "All 13 diagnostic pairs are now globally excluded from training for BOTH baseline and extension; compare these paired reruns, not just the older release metrics."}
    (output / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(results[results.scope.eq("primary_nonhard")].round(5).to_string(index=False), flush=True)
    print("Post-hoc weak-label diagnostics:", flush=True)
    print(results[results.scope.eq("posthoc_hard_same_ticker")][["feature_set", "model", "n", "errors", "accuracy"]].to_string(index=False), flush=True)
    print("Versioned research logistic model exported; legacy model and production resolver unchanged.", flush=True)


if __name__ == "__main__":
    main()
