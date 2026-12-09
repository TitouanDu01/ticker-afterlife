"""One registered lexical representation versus frozen raw_v2; no model search.

    python scripts/evaluate_ml_round3.py

Original 13 diagnostic pairs are excluded from EVERY training fit. This is an
adaptively revisited weak-label benchmark, not a new independent test set.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from ticker_afterlife import config, ml, research_lexical as lexical, selective
from evaluate_ml_round2 import metrics, verify_prediction_cache


REFERENCES = [
    {"authors": "Peter Christen", "year": 2006,
     "title": "A Comparison of Personal Name Matching: Techniques and Practical Issues",
     "url": "https://users.cecs.anu.edu.au/~christen/publications/mcd2006.pdf",
     "use": "Section 3.2 describes q-gram overlap normalized by minimum/average/maximum gram counts; this experiment uses multiset average-normalized overlap (Dice). Personal-name experiments are background, not evidence of issuer-model gains."},
    {"authors": "William W. Cohen, Pradeep Ravikumar, Stephen E. Fienberg", "year": 2003,
     "title": "A Comparison of String Distance Metrics for Name-Matching Tasks",
     "url": "https://www.cs.cmu.edu/~wcohen/postscript/ijcai-ws-2003.pdf",
     "use": "Character, token and hybrid entity-name comparisons motivate combining generic similarities. Their corpus-weighted TFIDF/SoftTFIDF algorithms and benchmark are not replicated here."},
]


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def verify_candidate(scored: pd.DataFrame, validation: dict, reference: pd.DataFrame) -> None:
    if validation.get("feature_set") != lexical.VERSION or validation.get("features") != lexical.feature_names():
        raise ValueError("Candidate feature schema does not match the registered representation")
    # Everything except the declared feature schema has exactly the raw_v2
    # population and split contract. Reuse that independently tested validator.
    contract = dict(validation, feature_set="raw_v2", features=ml.feature_names("raw_v2"))
    verify_prediction_cache(scored, {"validation": contract}, reference, "raw_v2")


def paired_changes(reference: pd.DataFrame, candidate: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for scope, mask in [("primary_nonhard", reference.kind.ne("hard_same_ticker")),
                        ("posthoc_hard_same_ticker", reference.kind.eq("hard_same_ticker"))]:
        y = reference.loc[mask, "label"].to_numpy()
        for model in ("logistic", "boosting"):
            old = reference.loc[mask, f"p_{model}"].ge(.5).to_numpy() != y
            new = candidate.loc[mask, f"p_{model}"].ge(.5).to_numpy() != y
            rows.append({"scope": scope, "model": model, "pairs": len(y),
                         "corrected_errors": int((old & ~new).sum()), "new_errors": int((~old & new).sum()),
                         "unchanged_wrong": int((old & new).sum()), "unchanged_correct": int((~old & ~new).sum())})
    return pd.DataFrame(rows)


def decisions(table: pd.DataFrame) -> dict:
    part = table[table.scope.eq("primary_nonhard")].set_index(["feature_set", "model"])
    return {model: bool(part.loc[(lexical.VERSION, model), "f1"] > part.loc[("raw_v2", model), "f1"]
                        and part.loc[(lexical.VERSION, model), "errors"] < part.loc[("raw_v2", model), "errors"])
            for model in ("logistic", "boosting")}


def curves(frame: pd.DataFrame, feature_set: str) -> pd.DataFrame:
    return pd.concat([selective.risk_coverage(frame).assign(feature_set=feature_set, scope="all_and_kind"),
                      selective.risk_coverage(frame[frame.kind.ne("hard_same_ticker")]).assign(
                          feature_set=feature_set, scope="primary_nonhard")], ignore_index=True)


def plot(table: pd.DataFrame, changes: pd.DataFrame, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    figure, axes = plt.subplots(1, 2, figsize=(10, 4.6), constrained_layout=True)
    for ax, metric, title in [(axes[0], "f1", "Primary weak-label F1"), (axes[1], "errors", "Primary weak-label errors")]:
        for offset, feature_set, color in [(-.18, "raw_v2", "#2166ac"), (.18, lexical.VERSION, "#7b3294")]:
            part = table[table.scope.eq("primary_nonhard") & table.feature_set.eq(feature_set)].set_index("model")
            bars = ax.bar(np.arange(2) + offset, part.loc[["logistic", "boosting"], metric], width=.34,
                          color=color, label=feature_set)
            ax.bar_label(bars, fmt="%.4f" if metric == "f1" else "%d", padding=3, fontsize=10)
        ax.set_xticks([0, 1], ["Logistic", "Boosting"])
        ax.set_ylim(0, 1.08 if metric == "f1" else max(table[table.scope.eq("primary_nonhard") & table.model.ne("rule")].errors) * 1.15)
        ax.set_title(title)
        ax.grid(axis="y", alpha=.18)
        ax.set_axisbelow(True)
    handles, labels = axes[0].get_legend_handles_labels()
    figure.legend(handles, labels, loc="outside lower center", ncol=2, frameon=False)
    figure.suptitle("One predeclared lexical block: same 20,591 primary pairs and issuer splits\nRepeated benchmark research; no new independent generalization estimate", fontsize=12)
    figure.savefig(path, dpi=180, facecolor="white")
    plt.close(figure)


def report(output: Path, table: pd.DataFrame, changes: pd.DataFrame, decision: dict, risk: pd.DataFrame) -> None:
    primary = table[table.scope.eq("primary_nonhard") & table.model.ne("rule")]
    diagnostic = table[table.scope.eq("posthoc_hard_same_ticker") & table.model.ne("rule")]
    overview = risk[risk.scope.eq("primary_nonhard") & risk.kind.eq("all") & risk.margin.isin([0, .3, .45])]
    lines = ["# Round-three lexical representation experiment", "", f"Generated: {now()}", "",
             "One predeclared block of ten stateless features adds character bigram/trigram multiset Dice, "
             "token-multiplicity similarity/containment and core-name initialism comparisons to raw_v2. "
             "It uses no learned vocabulary, IDF, issuer identifiers, ticker features or adjudications. "
             "The production resolver and ml.py are unchanged.", "",
             "The frozen 20,604 pair population and 15 issuer-fold-pair splits are unchanged. "
             "Both endpoint issuers are held out. All 13 original same-ticker diagnostic rows are excluded "
             "from every training fit for BOTH representations. The primary comparison has 20,591 "
             "non-diagnostic weak-label pairs; logistic/boosting settings and .5 thresholds are fixed.", "",
             primary[["feature_set", "model", "n", "errors", "precision", "recall", "f1", "auc", "avg_precision"]].round(5).to_markdown(index=False), "",
             "Paired changes on primary pairs:", "", changes[changes.scope.eq("primary_nonhard")].to_markdown(index=False), "",
             f"Predeclared model-specific criterion: strictly higher primary F1 AND fewer primary errors. "
             f"Logistic meets criterion: **{decision['logistic']}**; boosting: **{decision['boosting']}**. "
             "The criterion chooses a bounded research artifact only, never a calibrated acceptance policy.", "",
             "If logistic meets the criterion, its portable research artifact is "
             "data/release/name_model_lexical_v3.json and its strict predictor is "
             "ticker_afterlife.research_lexical.predict. Otherwise raw_v2 remains the portable research choice. "
             "The staged experimental logistic artifact is retained even for a negative finding.", "",
             "Original 13-row post-hoc diagnostics (not used for representation or threshold selection):", "",
             diagnostic[["feature_set", "model", "n", "errors", "accuracy"]].round(5).to_markdown(index=False), "",
             "Fixed-margin primary risk/coverage diagnostics:", "",
             overview[["feature_set", "model", "margin", "coverage", "accepted_error", "positive_coverage", "negative_coverage"]].round(5).to_markdown(index=False), "",
             "The margins were fixed in advance; none was optimized here. Scores are uncalibrated. "
             "Accepted error means disagreement with sampled weak labels, not verified historical/legal error.", "",
             "## Scope and limitations", "",
             "This benchmark has now been inspected and revisited across multiple rounds. The experiment is "
             "adaptive research on the same benchmark, not a new independent generalization estimate. "
             "Issuer exclusion does not establish corporate-family, time or source independence. Shared issuers "
             "and overlapping training sets prevent treating rows/folds as independent for naive significance tests. "
             "Name similarity cannot establish legal continuity or security-class identity. New external "
             "adjudicated families and dates are needed before deployment conclusions.", "",
             "## Academic grounding and implementation differences", ""]
    for reference in REFERENCES:
        lines += [f"- {reference['authors']} ({reference['year']}), [{reference['title']}]({reference['url']}). {reference['use']}"]
    lines += ["", "The precise multiset formulas and empty-name/initialism rules are this project's "
              "predeclared feature design. It does not reproduce either paper's datasets or claimed results. "
              "Containment and initialism are generic project features; the cited papers do not validate this whole block.", "",
              "![Paired lexical comparison](feature_comparison.png)", "",
              "Reproduce: `python scripts/evaluate_ml_round3.py`. Cached predictions, model coefficients "
              "and validation metadata are hash checked; source, implementation, dependency, script and "
              "environment fingerprints must match the registered design before reuse.", ""]
    (output / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=config.DATA / "experiments/round3_ml")
    args = parser.parse_args()
    output = args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    prior = config.DATA / "experiments/round2_ml"
    prior_manifest = json.loads((prior / "fitted_artifact_manifest.json").read_text(encoding="utf-8"))
    for name, expected in prior_manifest["files"].items():
        if sha(prior / name) != expected:
            raise ValueError("Frozen round-two fitted artifact changed: " + name)
    reference_paths = [prior / "oof_raw_v2.parquet", prior / "validation_raw_v2.json", prior / "fitted_artifact_manifest.json",
                       prior / "baseline_release/name_model_oof.parquet"]
    reference_folder = output / "reference_raw_v2"
    reference_folder.mkdir(exist_ok=True)
    for source in reference_paths:
        destination = reference_folder / source.name
        if destination.exists():
            if sha(destination) != sha(source):
                raise ValueError("Frozen reference differs from the registered source: " + source.name)
        else:
            shutil.copy2(source, destination)
    reference = pd.read_parquet(reference_folder / "oof_raw_v2.parquet")
    original = pd.read_parquet(reference_folder / "name_model_oof.parquet")
    reference_metadata = json.loads((reference_folder / "validation_raw_v2.json").read_text(encoding="utf-8"))
    verify_prediction_cache(reference, reference_metadata, original, "raw_v2")
    if reference_metadata.get("prediction_sha256") != sha(reference_folder / "oof_raw_v2.parquet"):
        raise ValueError("Reference held-out prediction hash does not match its metadata")
    pairs = reference[["a", "b", "label", "kind", "cik_a", "cik_b"]].copy()
    if len(pairs) != 20604 or pairs.kind.eq("hard_same_ticker").sum() != 13:
        raise ValueError("This registered comparison requires exactly the frozen 20,604/13 pair population")
    dependency_paths = [Path(__file__), config.ROOT / "src/ticker_afterlife/research_lexical.py",
                        config.ROOT / "src/ticker_afterlife/ml.py", config.ROOT / "src/ticker_afterlife/matching.py",
                        config.ROOT / "src/ticker_afterlife/selective.py", config.ROOT / "scripts/evaluate_ml_round2.py"]
    design = {"candidate_count": 1, "candidate": lexical.VERSION, "reference": "raw_v2",
              "features": lexical.feature_names(), "new_features": lexical.EXTRA_FEATURES,
              "formulas": {"bag_dice": "2*sum(min(count_a[g],count_b[g]))/(sum(count_a)+sum(count_b)); zero if both empty",
                  "bag_containment": "sum(min(count_a[t],count_b[t]))/min(sum(count_a),sum(count_b)); zero if either empty",
                  "characters": "Nonpadded overlapping bigrams/trigrams, including spaces, preserving multiplicity; raw punctuation-folded uppercase alphanumeric and legacy normalized core versions",
                  "tokens": "Whitespace-separated tokens on the same two versions, preserving multiplicity",
                  "initialism": "Exact core token initials (at least two tokens) equal the other joined core name; separate initials equality requires both at least two tokens"},
              "learners": {"logistic": {"max_iter": 2000, "scaler": "training-only StandardScaler"},
                           "boosting": {"max_iter": 300, "learning_rate": .08, "random_state": 0}},
              "thresholds": {"logistic": .5, "boosting": .5}, "margins": list(selective.DEFAULT_MARGINS),
              "issuer_folds": 5, "fold_seed": 42, "validation_splits": 15,
              "training_excluded_kinds": ["hard_same_ticker"], "primary_scope": "20,591 non-diagnostic weak-label pairs",
              "diagnostic_scope": "Original 13 weak-negative rows, post-hoc only, no adjudications read",
              "research_promotion_criterion": "For each model independently: strictly higher primary F1 AND fewer primary errors than raw_v2; portable logistic export only if logistic passes",
              "hyperparameter_search": False, "additional_candidates_if_negative": False,
              "reuse_limitation": "Benchmark repeatedly inspected; adaptive research, not a new independent generalization estimate",
              "reference_hashes": {p.name: sha(p) for p in reference_folder.iterdir() if p.is_file()},
              "implementation_hashes": {str(p.relative_to(config.ROOT)).replace('\\', '/'): sha(p) for p in dependency_paths},
              "environment": {name: version(name) for name in ("scikit-learn", "pandas", "numpy", "rapidfuzz", "threadpoolctl")},
              "cpu_threads": 2, "references": REFERENCES}
    registration_path = output / "design.json"
    if registration_path.exists():
        if json.loads(registration_path.read_text(encoding="utf-8"))["design"] != design:
            raise ValueError("Registered design/code changed; use a new experiment directory")
    else:
        write_json(registration_path, {"registered_at_utc": now(), "registered_before_candidate_fitting": True, "design": design})
    manifest_path = output / "artifact_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {"files": {}}
    for name, expected in manifest["files"].items():
        if sha(output / name) != expected:
            raise ValueError("Saved experiment artifact changed: " + name)
    def anchor(*paths):
        for path in paths:
            manifest["files"][path.name] = sha(path)
        manifest["generated_utc"] = now()
        write_json(manifest_path, manifest)
    oof_path, validation_path = output / "oof_lexical_v3.parquet", output / "validation_lexical_v3.json"
    with threadpool_limits(limits=2):
        if oof_path.exists() or validation_path.exists():
            if not all(p.name in manifest["files"] for p in (oof_path, validation_path)):
                raise ValueError("Candidate cache is incomplete or lacks integrity hashes")
            candidate = pd.read_parquet(oof_path)
            validation = json.loads(validation_path.read_text(encoding="utf-8"))
            print("Reusing verified lexical_v3 held-out predictions", flush=True)
        else:
            print("Registered one candidate; fitting lexical_v3 on the frozen issuer splits", flush=True)
            candidate, validation = lexical.evaluate(pairs)
            config.write_parquet_atomic(candidate, oof_path)
            write_json(validation_path, validation)
            anchor(oof_path, validation_path)
        verify_candidate(candidate, validation, reference)
        tables = pd.concat([metrics(reference, "raw_v2"), metrics(candidate, lexical.VERSION)], ignore_index=True)
        changes = paired_changes(reference, candidate)
        decision = decisions(tables)
        model_path = output / "experimental_name_model_lexical_v3.json"
        if model_path.exists():
            if model_path.name not in manifest["files"]:
                raise ValueError("Saved model lacks an integrity hash")
            model = json.loads(model_path.read_text(encoding="utf-8"))
            lexical.validate_model(model)
        else:
            model = lexical.fit_and_save(pairs[pairs.kind.ne("hard_same_ticker")], model_path,
                         {"role": "experimental_research_name_matching", "benchmark_sha256": sha(reference_folder / "name_model_oof.parquet"),
                          "design_sha256": sha(registration_path), "model_version": "lexical_v3_20261114"})
            anchor(model_path)
        if (model.get("training_pairs") != 20591 or model.get("training_excluded_kinds") != ["hard_same_ticker"]
                or model.get("design_sha256") != sha(registration_path) or model.get("threshold") != .5):
            raise ValueError("Candidate model does not match registered training population/protocol")
    if decision["logistic"]:
        promoted = dict(model, role="research_name_matching_not_production_resolver", meets_predeclared_primary_criterion=True)
        write_json(config.OUT / "name_model_lexical_v3.json", promoted)
        for a, b in [("Example 12 Inc", "Example 34 LLC"), ("IBM", "International Business Machines")]:
            assert lexical.predict(promoted, a, b) == lexical.predict(model, a, b)
    risk = pd.concat([curves(reference, "raw_v2"), curves(candidate, lexical.VERSION)], ignore_index=True)
    tables.to_csv(output / "metrics.csv", index=False)
    changes.to_csv(output / "paired_error_changes.csv", index=False)
    risk.to_csv(output / "risk_coverage.csv", index=False)
    error_rows = []
    for learner in ("logistic", "boosting"):
        old_error = reference[f"p_{learner}"].ge(.5).ne(reference.label.astype(bool))
        new_error = candidate[f"p_{learner}"].ge(.5).ne(candidate.label.astype(bool))
        changed = old_error.ne(new_error) & reference.kind.ne("hard_same_ticker")
        rows = candidate.loc[changed].copy()
        rows["model"] = learner
        rows["p_raw_v2"] = reference.loc[changed, f"p_{learner}"]
        rows["change"] = np.where(old_error[changed], "corrected_error", "new_error")
        error_rows.append(rows)
    pd.concat(error_rows, ignore_index=True).to_csv(output / "changed_primary_pairs.csv", index=False)
    plot(tables, changes, output / "feature_comparison.png")
    report(output, tables, changes, decision, risk)
    write_json(output / "summary.json", {"generated_utc": now(), "design": design,
              "metrics": json.loads(tables.to_json(orient="records")), "paired_changes": json.loads(changes.to_json(orient="records")),
              "research_criterion_passes": decision, "production_resolver_changed": False,
              "interpretation": design["reuse_limitation"]})
    print(tables[tables.scope.eq("primary_nonhard") & tables.model.ne("rule")].round(5).to_string(index=False), flush=True)
    print(changes.to_string(index=False), flush=True)
    print("Research promotion criterion:", decision, flush=True)


if __name__ == "__main__":
    main()
