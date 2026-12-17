"""Round-five fixed research learners and empirical validation-only selection.

Name features are unchanged. Neither CIKs nor family/group metadata enter a
learner. This empirical constrained selection is not an NP error guarantee.
Portable tree evaluation mirrors sklearn's float32 input conversion.
"""
from __future__ import annotations

import math
import re

import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.preprocessing import StandardScaler

from . import research_lexical

VERSION = "round5_precision_v1"
LEARNERS = ("lr", "gb", "et")
THRESHOLDS = tuple(round(i / 100, 2) for i in range(5, 96))
PARAMETERS = {
    "lr": {"penalty": "l2", "C": 1.0, "solver": "lbfgs", "max_iter": 2000, "random_state": 0},
    "gb": {"n_estimators": 150, "learning_rate": .05, "max_depth": 2, "min_samples_leaf": 25,
           "subsample": 1.0, "max_features": None, "random_state": 0},
    "et": {"n_estimators": 300, "max_depth": 8, "min_samples_leaf": 10, "max_features": 1.0,
           "bootstrap": False, "class_weight": None, "random_state": 0, "n_jobs": 1},
}
PAIR_KINDS = {"same_cik_former_name", "hash_random_distinct_filer", "near_first_core_token"}


def validate_rows(frame: pd.DataFrame, allowed_split: str) -> None:
    required = {"a", "b", "label", "split", "kind", "evaluation_group", "cik_a", "cik_b", "component_id_a", "component_id_b"}
    if (frame.empty or not required <= set(frame) or not frame.split.eq(allowed_split).all()
            or not frame.label.isin([0, 1]).all() or not frame.kind.isin(PAIR_KINDS).all()):
        raise ValueError("Invalid weak-pair schema, split, label or kind")
    for column in required - {"label"}:
        if not frame[column].map(lambda x: isinstance(x, str) and bool(x.strip())).all():
            raise ValueError("Pair names and exclusion metadata must be nonempty strings")
    if "cohort_scope" in frame and not frame.cohort_scope.eq("round5_weak_metadata").all():
        raise ValueError("A primary, secondary or prior-final cohort cannot enter round-five weak training/selection")
    if ((frame.cik_a == frame.cik_b) != frame.label.astype(bool)).any():
        raise ValueError("Weak label contradicts filer identifiers")


def _tree(tree, probability: bool):
    values = tree.value[:, 0, :]
    if probability:
        denominator = values.sum(axis=1)
        if values.shape[1] != 2 or (denominator <= 0).any():
            raise ValueError("Expected binary classification trees")
        value = values[:, 1] / denominator
    else:
        value = values[:, 0]
    return {"left": tree.children_left.tolist(), "right": tree.children_right.tolist(),
            "feature": tree.feature.tolist(), "threshold": tree.threshold.tolist(), "value": value.tolist()}


def _validate_tree(tree, probability):
    if not isinstance(tree, dict) or set(tree) != {"left", "right", "feature", "threshold", "value"}:
        raise ValueError("Unsupported portable tree schema")
    n = len(tree["left"])
    if not 1 <= n <= 2047 or any(len(tree[key]) != n for key in tree):
        raise ValueError("Portable tree arrays have invalid shapes")
    for key in ("left", "right", "feature"):
        if not all(type(x) is int for x in tree[key]):
            raise ValueError("Tree topology must use integer indices")
    for key in ("threshold", "value"):
        if not np.isfinite(np.asarray(tree[key], dtype=float)).all():
            raise ValueError("Tree thresholds and predictions must be finite")
    visited = set()
    pending = [0]
    while pending:
        node = pending.pop()
        if node in visited:
            raise ValueError("Portable tree is cyclic or shares child nodes")
        visited.add(node)
        left, right, feature = (tree[key][node] for key in ("left", "right", "feature"))
        if left == right == -1:
            if feature != -2:
                raise ValueError("Leaf feature marker is invalid")
        elif (0 <= feature < len(research_lexical.feature_names()) and node < left < n and node < right < n and left != right):
            pending.extend([left, right])
        else:
            raise ValueError("Portable tree child/feature indices are invalid")
    if len(visited) != n:
        raise ValueError("Portable tree contains unreachable nodes")
    if probability and ((np.asarray(tree["value"]) < 0) | (np.asarray(tree["value"]) > 1)).any():
        raise ValueError("Classification tree predictions must lie in [0,1]")


def validate_model(model):
    learner = model.get("learner")
    if (type(model.get("schema_version")) is not int or model.get("schema_version") != 1
            or model.get("model_version") != VERSION or learner not in LEARNERS
            or model.get("feature_set") != "lexical_v3" or model.get("features") != research_lexical.feature_names()
            or model.get("parameters") != PARAMETERS[learner]
            or not re.fullmatch(r"[0-9a-f]{64}", str(model.get("training_sha256", "")))
            or type(model.get("training_pairs")) is not int or model["training_pairs"] <= 0
            or type(model.get("threshold")) not in (int, float) or model["threshold"] not in THRESHOLDS):
        raise ValueError("Unsupported round-five portable model contract")
    if learner == "lr":
        for key in ("mean", "scale", "coef"):
            vector = np.asarray(model[key], dtype=float)
            if vector.shape != (len(research_lexical.feature_names()),) or not np.isfinite(vector).all():
                raise ValueError("Logistic model vectors must be finite and match features")
        if (np.asarray(model["scale"]) <= 0).any() or not math.isfinite(float(model["intercept"])):
            raise ValueError("Logistic scale/intercept is invalid")
    else:
        if len(model["trees"]) != PARAMETERS[learner]["n_estimators"]:
            raise ValueError("Portable ensemble has the wrong number of trees")
        for tree in model["trees"]:
            _validate_tree(tree, learner == "et")
        if learner == "gb" and not math.isfinite(float(model["initial_log_odds"])):
            raise ValueError("Boosting initial score is invalid")


def _leaf(tree, row):
    node = 0
    while tree["left"][node] != -1:
        node = tree["left"][node] if row[tree["feature"][node]] <= tree["threshold"][node] else tree["right"][node]
    return tree["value"][node]


def _sigmoid(score):
    return 1 / (1 + math.exp(-score)) if score >= 0 else math.exp(score) / (1 + math.exp(score))


def predict_matrix(model, x):
    validate_model(model)
    x = np.asarray(x, dtype=float)
    if x.ndim != 2 or x.shape[1] != len(research_lexical.feature_names()) or not np.isfinite(x).all():
        raise ValueError("Inference features must be a finite matrix matching the schema")
    if model["learner"] == "lr":
        z = ((x - np.asarray(model["mean"])) / np.asarray(model["scale"])) @ np.asarray(model["coef"]) + model["intercept"]
        return np.asarray([_sigmoid(float(value)) for value in z])
    x = x.astype(np.float32)
    if not np.isfinite(x).all():
        raise ValueError("Tree inputs overflow float32 inference representation")
    if model["learner"] == "gb":
        return np.asarray([_sigmoid(model["initial_log_odds"] + PARAMETERS["gb"]["learning_rate"] * sum(_leaf(tree, row) for tree in model["trees"])) for row in x])
    return np.asarray([sum(_leaf(tree, row) for tree in model["trees"]) / len(model["trees"]) for row in x])


def predict(model, a, b):
    if not isinstance(a, str) or not isinstance(b, str) or not a.strip() or not b.strip():
        raise ValueError("Research name inference requires two nonempty names")
    return float(predict_matrix(model, [research_lexical.features(a, b)])[0])


def decide(model, a, b):
    probability = predict(model, a, b)
    return {"prediction": int(probability >= model["threshold"]), "score": probability,
            "threshold": model["threshold"], "calibrated": False,
            "scope": "Research weak SEC filer-name association; not verified legal identity"}


def fit_candidates(frame, training_sha256):
    validate_rows(frame, "training")
    if frame.label.nunique() != 2:
        raise ValueError("Both classes must occur in training")
    x, y = research_lexical.matrix(frame), frame.label.to_numpy(dtype=int)
    scaler = StandardScaler().fit(x)
    fitted = {
        "lr": LogisticRegression(**PARAMETERS["lr"]).fit(scaler.transform(x), y),
        "gb": GradientBoostingClassifier(**PARAMETERS["gb"]).fit(x, y),
        "et": ExtraTreesClassifier(**PARAMETERS["et"]).fit(x, y),
    }
    if int(fitted["lr"].n_iter_[0]) >= PARAMETERS["lr"]["max_iter"]:
        raise RuntimeError("Fixed logistic solver failed to converge")
    models, diagnostics = {}, {}
    for learner, estimator in fitted.items():
        model = {"schema_version": 1, "model_version": VERSION, "learner": learner, "feature_set": "lexical_v3",
                 "features": research_lexical.feature_names(), "parameters": dict(PARAMETERS[learner]),
                 "training_sha256": training_sha256, "training_pairs": len(frame), "threshold": .5,
                 "score_calibration": "uncalibrated", "scope": "Weak SEC filer-name association research only"}
        if learner == "lr":
            model.update(mean=scaler.mean_.tolist(), scale=scaler.scale_.tolist(), coef=estimator.coef_[0].tolist(), intercept=float(estimator.intercept_[0]))
            probability = estimator.predict_proba(scaler.transform(x))[:, 1]
        elif learner == "gb":
            prior = estimator.init_.class_prior_
            model.update(trees=[_tree(tree.tree_, False) for tree in estimator.estimators_[:, 0]], initial_log_odds=float(np.log(prior[1] / prior[0])))
            probability = estimator.predict_proba(x)[:, 1]
        else:
            model.update(trees=[_tree(tree.tree_, True) for tree in estimator.estimators_])
            probability = estimator.predict_proba(x)[:, 1]
        portable = predict_matrix(model, x)
        difference = float(np.max(abs(probability - portable)))
        if not np.allclose(probability, portable, rtol=0, atol=1e-12):
            raise RuntimeError("Portable inference parity failed for " + learner)
        models[learner] = model
        diagnostics[learner] = {"portable_max_abs_difference": difference, "portable_prediction_parity": True}
    diagnostics["logistic_solver_iterations"] = int(fitted["lr"].n_iter_[0])
    return models, diagnostics


def measures(frame, probability, method, threshold=.5):
    y = frame.label.to_numpy(dtype=int)
    p = np.asarray(probability, dtype=float)
    if len(p) != len(y) or not np.isfinite(p).all() or ((p < 0) | (p > 1)).any() or not len(y):
        raise ValueError("Expected nonempty bounded scored binary pairs")
    predicted = p >= threshold
    both = len(np.unique(y)) == 2
    return {"method": method, "threshold": threshold, "pairs": len(frame),
            "connected_units": int(frame.evaluation_group.nunique()), "positive_pairs": int((y == 1).sum()),
            "negative_pairs": int((y == 0).sum()), "coverage": 1., "errors": int((predicted != y).sum()),
            "error_rate": float((predicted != y).mean()),
            "precision": float(precision_score(y, predicted, zero_division=0)) if both else None,
            "recall": float(recall_score(y, predicted, zero_division=0)) if (y == 1).any() else None,
            "f1": float(f1_score(y, predicted, zero_division=0)) if both else None,
            "auc": float(roc_auc_score(y, p)) if both else None,
            "average_precision": float(average_precision_score(y, p)) if both else None,
            "fp": int(((predicted == 1) & (y == 0)).sum()), "fn": int(((predicted == 0) & (y == 1)).sum()),
            "tp": int(((predicted == 1) & (y == 1)).sum()), "tn": int(((predicted == 0) & (y == 0)).sum())}


def select_candidate(validation):
    validate_rows(validation, "validation")
    if validation.label.nunique() != 2:
        raise ValueError("Validation must contain both classes")
    baseline = measures(validation, validation.p_adapted_baseline, "adapted_baseline")
    floor = max(.65, baseline["recall"] + .02)
    minimum_tp = math.ceil(floor * int(validation.label.sum()) - 1e-12)
    rows = []
    for learner in LEARNERS:
        for threshold in THRESHOLDS:
            values = measures(validation, validation["p_" + learner], learner, threshold)
            rows.append({**values, "recall_floor": floor, "eligible": values["tp"] >= minimum_tp and values["fp"] < baseline["fp"]})
    grid = pd.DataFrame(rows)
    eligible = grid[grid.eligible].copy()
    if eligible.empty:
        decision = {"learner": "lr", "threshold": .5, "development_eligible": False,
                    "selection_status": "infeasible_validation_constraints_descriptive_fallback",
                    "reason": "No finite candidate-threshold pair met the fixed recall floor and strict false-positive reduction; predefined new LR/.5 fallback, not adoption"}
    else:
        eligible["learner_order"] = eligible.method.map({learner: i for i, learner in enumerate(LEARNERS)})
        best = eligible.sort_values(["fp", "recall", "learner_order", "threshold"], ascending=[True, False, True, False]).iloc[0]
        decision = {"learner": best.method, "threshold": float(best.threshold), "development_eligible": True,
                    "selection_status": "validation_only_fixed_family_selection",
                    "reason": "Minimum validation FP subject to recall floor and strict FP reduction; ties higher recall, LR/GB/ET, higher threshold"}
    return grid, {**decision, "validation_recall_floor": floor, "baseline_validation": baseline,
                  "validation_minimum_true_positives": minimum_tp,
                  "eligible_operating_points": int(grid.eligible.sum()),
                  "candidate_count": 3, "threshold_count": len(THRESHOLDS), "no_refit_on_validation": True}


def final_criterion(results):
    lookup = {row["method"]: row for row in results}
    selected, baseline = lookup["selected_candidate"], lookup["adapted_baseline"]
    lower_fp = selected["fp"] < baseline["fp"]
    no_loss = selected["recall"] is not None and baseline["recall"] is not None and selected["recall"] >= baseline["recall"]
    absolute = selected["recall"] is not None and selected["recall"] >= .59
    full = selected["coverage"] == baseline["coverage"] == 1.
    passed = lower_fp and no_loss and absolute and full
    return {"passed": bool(passed), "candidate_fp": selected["fp"], "baseline_fp": baseline["fp"],
            "candidate_recall": selected["recall"], "baseline_recall": baseline["recall"], "absolute_recall_floor": .59,
            "lower_fp": bool(lower_fp), "paired_recall_noloss": bool(no_loss), "absolute_recall_at_least_059": bool(absolute), "full_coverage": bool(full),
            "rule": "Strictly fewer FP than frozen adapted LR on the SAME fresh test, recall no lower than that baseline and at least .59, full coverage"}
