"""Freeze, execute once, and replay the bounded name-family graph pilot.

No fitting, threshold selection, canonical data changes or oracle edge repair.
Default action is replay. See the experiment's pre-score protocol.json.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import itertools
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife import ml
from ticker_afterlife.matching import name_score
from ticker_afterlife.research_graph_review import closure_metrics, rank_review_edges

EXPERIMENT = ROOT / "data/experiments/graph_review_pilot_20261116"
METHODS = ("confidence", "bridge", "bridge_confidence")
QUEUE_COLUMNS = ["left", "right", "score", "is_bridge", "separated_pairs", "component_size",
                 "priority", "betweenness", "rank", "scorer", "method", "source_disagreement"]


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def save_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def stamp():
    return datetime.now(timezone.utc).isoformat()


def check_hashes(mapping: dict[str, str]):
    changed = [name for name, sha in mapping.items() if not (ROOT / name).exists() or digest(ROOT / name) != sha]
    if changed:
        raise RuntimeError(f"Frozen artifacts changed: {changed[:12]}")


def frozen_paths() -> list[Path]:
    # Inputs and code are immutable after freeze; every old experiment/model is
    # guarded so this isolated run cannot silently alter a consumed final.
    paths = [EXPERIMENT / "protocol.json", Path(__file__),
             ROOT / "scripts/prepare_graph_pilot_20261116.py",
             ROOT / "src/ticker_afterlife/ml.py", ROOT / "src/ticker_afterlife/matching.py",
             ROOT / "src/ticker_afterlife/research_graph_review.py"]
    paths.extend(p for p in (EXPERIMENT / "input").rglob("*") if p.is_file())
    prepared = read_json(EXPERIMENT / "input/exclusion_manifest.json")
    paths.extend(ROOT / item["path"] for item in prepared["source_inputs"].values())
    paths.extend((ROOT / "data/release").glob("name_model*.json"))
    for name in ("identity.parquet", "tickers.parquet", "events.parquet", "historical_evidence.parquet"):
        if (ROOT / "data/release" / name).exists():
            paths.append(ROOT / "data/release" / name)
    for parent in (ROOT / "data/experiments").iterdir():
        if parent.is_dir() and parent != EXPERIMENT:
            paths.extend(p for p in parent.rglob("*") if p.is_file())
    return sorted(set(paths))


def freeze():
    manifest_path = EXPERIMENT / "registered_manifest.json"
    if manifest_path.exists() or (EXPERIMENT / "execution_started.json").exists():
        raise RuntimeError("Experiment already frozen or started; use replay")
    if not (EXPERIMENT / "input/nodes.csv").exists():
        raise RuntimeError("Prepare and audit the eligible input cohort first")
    prepared = read_json(EXPERIMENT / "input/exclusion_manifest.json")
    check_hashes(prepared["prior_experiment_and_model_hashes"])
    check_hashes({item["path"]: item["sha256"] for item in prepared["source_inputs"].values()})
    for name, sha in prepared["input_artifacts"].items():
        if digest(EXPERIMENT / "input" / name) != sha:
            raise RuntimeError(f"Prepared input changed: {name}")
    if digest(EXPERIMENT / "protocol.json") != prepared["integrator_protocol_sha256_at_preparation"]:
        raise RuntimeError("Protocol changed after cohort preparation")
    protocol = read_json(EXPERIMENT / "protocol.json")
    nodes = pd.read_csv(EXPERIMENT / "input/nodes.csv", dtype=str, keep_default_na=False)
    truth_col = "weak_cik_label"
    if nodes.node_id.duplicated().any() or nodes[["node_id", "name", truth_col]].eq("").any().any():
        raise ValueError("Nodes need unique nonempty IDs, names and weak labels")
    counts = nodes.groupby(truth_col).size()
    expected = protocol["eligibility_counts_before_scoring"]
    observed = {"ciks": int(len(counts)), "unique_cik_literal_name_nodes": len(nodes),
                "known_family_components": int(nodes.component_id.nunique()),
                "multi_name_ciks": int((counts > 1).sum()),
                "source_label_positive_pairs": int(sum(n * (n - 1) // 2 for n in counts))}
    for key, value in observed.items():
        if expected[key] != value:
            raise RuntimeError(f"Eligibility differs from pre-score protocol: {key}={value}")
    model = read_json(ROOT / "data/release/name_model.json")
    if ml.validate_saved_model(model) != "baseline" or model["threshold"] != 0.5:
        raise ValueError("Predeclared baseline model/threshold unavailable")
    hashes = {p.relative_to(ROOT).as_posix(): digest(p) for p in frozen_paths()}
    save_json(manifest_path, {"frozen_at_utc": stamp(), "hashes": hashes,
                              "cohort_counts": observed, "protocol_sha256": digest(EXPERIMENT / "protocol.json"),
                              "new_fits": 0, "permitted_score_executions": 1})
    print(f"Frozen {len(hashes)} artifacts before predictions; {len(nodes)} nodes", flush=True)


def score_names(names: list[str], model: dict, progress=False) -> pd.DataFrame:
    """Inputs contain names only; labels/CIKs never enter this function."""
    feature_set = ml.validate_saved_model(model)
    means, scales, coef = (np.asarray(model[k], dtype=float) for k in ("mean", "scale", "coef"))
    pending = list(itertools.combinations(range(len(names)), 2))
    chunks = []
    for start in range(0, len(pending), 10000):
        batch = pending[start:start + 10000]
        x = np.asarray([ml.pair_features(names[i], names[j], feature_set) for i, j in batch], dtype=float)
        if not len(x):
            continue
        z = ((x - means) / scales) @ coef + float(model["intercept"])
        logistic = np.empty_like(z)
        nonnegative = z >= 0
        logistic[nonnegative] = 1 / (1 + np.exp(-z[nonnegative]))
        exp_z = np.exp(z[~nonnegative])
        logistic[~nonnegative] = exp_z / (1 + exp_z)
        chunks.append(pd.DataFrame({"left_index": [p[0] for p in batch], "right_index": [p[1] for p in batch],
                                    "rule_score": [name_score(names[i], names[j]) for i, j in batch],
                                    "logistic_score": logistic}))
        if progress and (start % 50000 == 0 or start + len(batch) == len(pending)):
            print(f"Scored {start + len(batch):,}/{len(pending):,} name pairs", flush=True)
    return pd.concat(chunks, ignore_index=True) if chunks else pd.DataFrame(
        columns=["left_index", "right_index", "rule_score", "logistic_score"])


def ratio(a, b):
    return a / b if b else None


def pair_metrics(y: np.ndarray, scores: np.ndarray, threshold: float) -> dict:
    selected = scores >= threshold
    tp = int((selected & y).sum())
    fp = int((selected & ~y).sum())
    fn = int((~selected & y).sum())
    tn = int((~selected & ~y).sum())
    return {"threshold": threshold, "pairs": len(y), "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "precision": ratio(tp, tp + fp), "recall": ratio(tp, tp + fn),
            "f1": ratio(2 * tp, 2 * tp + fp + fn),
            "average_precision": float(average_precision_score(y, scores)) if y.any() else None,
            "positive_prevalence": float(y.mean()) if len(y) else None,
            "accepted_edges": int(selected.sum()), "accepted_pair_share": float(selected.mean()) if len(y) else None}


def evaluate_saved_pairs(nodes: pd.DataFrame, pairs: pd.DataFrame, thresholds: dict[str, float]):
    if nodes.node_id.duplicated().any():
        raise ValueError("Duplicate graph node IDs")
    expected_pairs = len(nodes) * (len(nodes) - 1) // 2
    if len(pairs) != expected_pairs or pairs.duplicated(["left_index", "right_index"]).any():
        raise ValueError("Expected every unordered pair exactly once")
    left, right = (pairs[c].to_numpy() for c in ("left_index", "right_index"))
    if len(pairs) and (not all(np.issubdtype(a.dtype, np.integer) for a in (left, right))
                       or not ((left >= 0) & (right < len(nodes)) & (left < right)).all()):
        raise ValueError("Pair indices must be integral, ordered and within the node range")
    for scorer in thresholds:
        values = pairs[f"{scorer}_score"].to_numpy(dtype=float)
        if not np.isfinite(values).all() or ((values < 0) | (values > 1)).any():
            raise ValueError("Pair scores must be finite in [0, 1]")
    ids = nodes.node_id.tolist()
    labels = dict(zip(ids, nodes.weak_cik_label))
    families = dict(zip(ids, nodes.component_id))
    y = np.asarray([labels[ids[i]] == labels[ids[j]] for i, j in
                    zip(pairs.left_index, pairs.right_index)], dtype=bool)
    graphs = {}
    result = {"nodes": len(nodes), "weak_label_ciks": len(set(labels.values())),
              "known_family_components": len(set(families.values())), "total_pairs": len(pairs),
              "source_label_positive_pairs": int(y.sum()), "candidate_pair_coverage": 1.0,
              "new_fits": 0, "scorers": {}}
    for scorer, threshold in thresholds.items():
        scores = pairs[f"{scorer}_score"].to_numpy(dtype=float)
        graphs[scorer] = [(ids[int(i)], ids[int(j)], float(score)) for i, j, score in
                          zip(pairs.left_index, pairs.right_index, scores) if score >= threshold]
        result["scorers"][scorer] = {"direct_pairs": pair_metrics(y, scores, threshold)}
    budget = min([20] + [len(edges) for edges in graphs.values()])
    result["common_review_budget"] = budget
    all_queues = []
    for scorer, edges in graphs.items():
        before = closure_metrics(ids, edges, labels)
        rank_bridge = rank_review_edges(ids, edges, method="bridge")
        before["bridge_edges"] = sum(row["is_bridge"] for row in rank_bridge)
        before["largest_component"] = max([1] + [row["component_size"] for row in rank_bridge])
        before["graph_density"] = ratio(2 * len(edges), len(ids) * (len(ids) - 1))
        info = result["scorers"][scorer]
        info["before"] = before
        info["review"] = {}
        for method in METHODS:
            queue = rank_review_edges(ids, edges, method=method)[:budget]
            chosen = {tuple(sorted((row["left"], row["right"]))) for row in queue}
            kept = [e for e in edges if tuple(sorted(e[:2])) not in chosen]
            after = closure_metrics(ids, kept, labels)
            errors = sum(labels[r["left"]] != labels[r["right"]] for r in queue)
            info["review"][method] = {
                "budget": budget, "source_disagreements_found": errors,
                "review_precision": ratio(errors, budget),
                "distinct_endpoint_family_components": len({families[r[k]] for r in queue for k in ("left", "right")}),
                "after_blind_withdrawal": after,
                "false_implied_pairs_removed": before["fp"] - after["fp"],
                "true_implied_pairs_lost": before["tp"] - after["tp"],
                "withdrawn_true_direct_edges": budget - errors,
            }
            for row in queue:
                all_queues.append(dict(row, scorer=scorer, method=method,
                                       source_disagreement=labels[row["left"]] != labels[row["right"]]))
        base, combined = (info["review"][m] for m in ("confidence", "bridge_confidence"))
        info["registered_graph_pilot_gate"] = bool(
            budget > 0 and combined["after_blind_withdrawal"]["fp"] < base["after_blind_withdrawal"]["fp"]
            and combined["true_implied_pairs_lost"] <= base["true_implied_pairs_lost"]
            and combined["source_disagreements_found"] >= base["source_disagreements_found"])
    result["registered_joint_graph_pilot_gate"] = all(
        x["registered_graph_pilot_gate"] for x in result["scorers"].values())
    return result, pd.DataFrame(all_queues, columns=QUEUE_COLUMNS)


def execute():
    registered_sha = digest(EXPERIMENT / "registered_manifest.json")
    manifest = read_json(EXPERIMENT / "registered_manifest.json")
    check_hashes(manifest["hashes"])
    marker = EXPERIMENT / "execution_started.json"
    with marker.open("x", encoding="utf-8") as f:
        json.dump({"started_at_utc": stamp(), "registered_manifest_sha256": registered_sha}, f)
    nodes = pd.read_csv(EXPERIMENT / "input/nodes.csv", dtype=str, keep_default_na=False)
    model = read_json(ROOT / "data/release/name_model.json")
    # No reference labels enter the scoring function. All labels are joined
    # only after the complete, fixed pair score vector has been computed.
    pairs = score_names(nodes.name.tolist(), model, progress=True)
    if len(pairs) != len(nodes) * (len(nodes) - 1) // 2:
        raise RuntimeError("All-pairs enumeration omitted observations")
    result, queues = evaluate_saved_pairs(nodes, pairs, {"rule": 0.8, "logistic": float(model["threshold"])})
    out = EXPERIMENT / "output"
    out.mkdir(exist_ok=False)
    pairs.to_parquet(out / "pair_scores.parquet", index=False)
    queues.to_csv(out / "review_queues.csv", index=False)
    result["finished_at_utc"] = stamp()
    result["interpretation"] = "Fresh weak native SEC CIK name-family agreement; not primary legal identity truth, market-wide accuracy or point-in-time prediction"
    save_json(out / "metrics.json", result)
    check_hashes(manifest["hashes"])
    if digest(EXPERIMENT / "registered_manifest.json") != registered_sha:
        raise RuntimeError("Registration changed during execution")
    output_hashes = {p.relative_to(ROOT).as_posix(): digest(p) for p in sorted(out.iterdir()) if p.is_file()}
    save_json(EXPERIMENT / "execution_completed.json", {"completed_at_utc": stamp(), "output_hashes": output_hashes,
              "guarded_files_unchanged": len(manifest["hashes"]), "new_fits": 0, "score_runs": 1,
              "registered_manifest_sha256": registered_sha})
    print(json.dumps({"joint_graph_gate": result["registered_joint_graph_pilot_gate"], "budget": result["common_review_budget"],
                      "nodes": result["nodes"], "pairs": result["total_pairs"]}), flush=True)


def replay():
    """Reproduce reported metrics from saved scores; never invokes scoring."""
    manifest = read_json(EXPERIMENT / "registered_manifest.json")
    completed = read_json(EXPERIMENT / "execution_completed.json")
    check_hashes(manifest["hashes"])
    check_hashes(completed["output_hashes"])
    if digest(EXPERIMENT / "registered_manifest.json") != completed["registered_manifest_sha256"]:
        raise RuntimeError("Registration changed after execution")
    nodes = pd.read_csv(EXPERIMENT / "input/nodes.csv", dtype=str, keep_default_na=False)
    model = read_json(ROOT / "data/release/name_model.json")
    recalculated, queues = evaluate_saved_pairs(nodes, pd.read_parquet(EXPERIMENT / "output/pair_scores.parquet"),
                                               {"rule": 0.8, "logistic": float(model["threshold"])})
    saved = read_json(EXPERIMENT / "output/metrics.json")
    comparable = {k: saved[k] for k in recalculated}
    if comparable != recalculated:
        raise RuntimeError("Saved metrics do not reproduce")
    saved_queues = pd.read_csv(EXPERIMENT / "output/review_queues.csv")
    queues["betweenness"] = pd.to_numeric(queues["betweenness"])
    pd.testing.assert_frame_equal(queues, saved_queues, check_dtype=False, check_exact=False, rtol=1e-12)
    print(f"Replay PASS: {recalculated['total_pairs']:,} saved pairs; no new fits/predictions; {len(manifest['hashes'])} guarded artifacts unchanged")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["freeze", "run", "replay"], nargs="?", default="replay")
    args = parser.parse_args()
    {"freeze": freeze, "run": execute, "replay": replay}[args.action]()
