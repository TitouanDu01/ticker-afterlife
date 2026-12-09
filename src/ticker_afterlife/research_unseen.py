"""Frozen-model name agreement and a development-selected abstention policy.

Never fit a classifier or infer legal identity from names/CIKs here. Endpoint
CIKs/component IDs are exclusion and grouped-evaluation metadata, not features.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score, roc_auc_score

from . import ml, research_lexical

MARGINS = (0., .1, .2, .3, .4, .45)
MIN_COVERAGE = .60
MIN_CLASS_COVERAGE = .50
MIN_PRIMARY_UNITS = 10
MIN_PRIMARY_CLASS_UNITS = 3


def load_models(folder: Path, expected_hashes: dict) -> dict:
    models = {}
    for version, name in [("raw_v2", "name_model_raw_v2.json"), ("lexical_v3", "name_model_lexical_v3.json")]:
        path = folder / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected_hashes[name]:
            raise ValueError("Frozen model bytes changed: " + name)
        models[version] = json.loads(path.read_text(encoding="utf-8"))
    ml.validate_saved_model(models["raw_v2"])
    research_lexical.validate_model(models["lexical_v3"])
    return models


def score_pairs(pairs: pd.DataFrame, models: dict) -> pd.DataFrame:
    out = pairs.reset_index(drop=True).copy()
    if not out.label.isin([0, 1]).all():
        raise ValueError("Expected binary evaluation labels")
    if out.empty:
        out["p_raw_v2"] = pd.Series(dtype=float)
        out["p_lexical_v3"] = pd.Series(dtype=float)
        validate_scores(out)
        return out
    out["p_raw_v2"] = [ml.predict(models["raw_v2"], a, b) for a, b in zip(out.a, out.b)]
    out["p_lexical_v3"] = [research_lexical.predict(models["lexical_v3"], a, b) for a, b in zip(out.a, out.b)]
    validate_scores(out)
    return out


def validate_scores(frame: pd.DataFrame) -> None:
    if not {"a", "b", "label", "evaluation_group", "p_raw_v2", "p_lexical_v3"} <= set(frame):
        raise ValueError("Scored rows lack required inputs, labels or connected-unit metadata")
    scores = frame[["p_raw_v2", "p_lexical_v3"]].to_numpy(dtype=float)
    if not np.isfinite(scores).all() or ((scores < 0) | (scores > 1)).any():
        raise ValueError("Frozen scores must be finite numbers in [0,1]")
    if not frame.label.isin([0, 1]).all():
        raise ValueError("Expected binary labels")


def accepted(frame: pd.DataFrame, policy: dict) -> np.ndarray:
    validate_scores(frame)
    if policy.get("mode") == "retain_lexical_v3":
        if policy.get("margin") is not None:
            raise ValueError("Retained baseline policy must not declare a margin")
        return np.ones(len(frame), dtype=bool)
    if (policy.get("mode") != "agreement_margin" or type(policy.get("margin")) not in (int, float)
            or policy.get("margin") not in MARGINS):
        raise ValueError("Policy is outside the predeclared finite family")
    a, b = frame.p_raw_v2.to_numpy(), frame.p_lexical_v3.to_numpy()
    distance = np.minimum(abs(a - .5), abs(b - .5))
    return ((a >= .5) == (b >= .5)) & ((distance >= policy["margin"]) | np.isclose(distance, policy["margin"], rtol=0, atol=1e-12))


def measures(frame: pd.DataFrame, policy: dict | None = None, baseline: str = "lexical_v3") -> dict:
    validate_scores(frame)
    if frame.empty:
        return {"pairs": 0, "connected_units": 0, "endpoint_filers": 0, "accepted_pairs": 0,
                "rejected_pairs": 0, "coverage": float("nan"), "forced_decision_errors": 0,
                "forced_decision_error": float("nan"), "accepted_errors": 0, "accepted_error": float("nan"),
                "accepted_errors_per_all_pairs": float("nan"), "errors_or_unresolved": 0,
                "positive_pairs": 0, "negative_pairs": 0, "positive_coverage": float("nan"),
                "negative_coverage": float("nan"), "forced_precision": float("nan"), "forced_recall": float("nan"),
                "forced_f1": float("nan"), "forced_auc": float("nan"), "forced_average_precision": float("nan")}
    keep = accepted(frame, policy) if policy is not None else np.ones(len(frame), dtype=bool)
    prediction = frame["p_" + baseline].ge(.5).to_numpy()
    y = frame.label.to_numpy(dtype=int)
    wrong = prediction != y
    n, accepted_n = len(frame), int(keep.sum())
    both_classes = len(np.unique(y)) == 2
    return {"pairs": n, "connected_units": int(frame.evaluation_group.nunique()),
            "endpoint_filers": len(set(frame.cik_a.astype(str)) | set(frame.cik_b.astype(str))) if {"cik_a", "cik_b"} <= set(frame) else None,
            "accepted_pairs": accepted_n, "rejected_pairs": n - accepted_n,
            "coverage": accepted_n / n, "forced_decision_errors": int(wrong.sum()),
            "forced_decision_error": float(wrong.mean()), "accepted_errors": int((keep & wrong).sum()),
            "accepted_error": float(wrong[keep].mean()) if accepted_n else float("nan"),
            "accepted_errors_per_all_pairs": float((keep & wrong).mean()),
            "errors_or_unresolved": int((keep & wrong).sum()) + n - accepted_n,
            "positive_pairs": int((y == 1).sum()), "negative_pairs": int((y == 0).sum()),
            "positive_coverage": float(keep[y == 1].mean()) if (y == 1).any() else float("nan"),
            "negative_coverage": float(keep[y == 0].mean()) if (y == 0).any() else float("nan"),
            "forced_precision": precision_score(y, prediction, zero_division=0) if both_classes else float("nan"),
            "forced_recall": recall_score(y, prediction, zero_division=0) if both_classes else float("nan"),
            "forced_f1": f1_score(y, prediction, zero_division=0) if both_classes else float("nan"),
            "forced_auc": roc_auc_score(y, frame["p_" + baseline]) if both_classes else float("nan"),
            "forced_average_precision": average_precision_score(y, frame["p_" + baseline]) if both_classes else float("nan")}


def development_feasibility(primary_dev: pd.DataFrame) -> dict:
    counts = {"units": int(primary_dev.evaluation_group.nunique()),
              "positive_units": int(primary_dev.loc[primary_dev.label.eq(1), "evaluation_group"].nunique()),
              "negative_units": int(primary_dev.loc[primary_dev.label.eq(0), "evaluation_group"].nunique())}
    eligible = (counts["units"] >= MIN_PRIMARY_UNITS and counts["positive_units"] >= MIN_PRIMARY_CLASS_UNITS
                and counts["negative_units"] >= MIN_PRIMARY_CLASS_UNITS)
    return {"eligible_for_policy_selection": bool(eligible), **counts, "minimum_units": MIN_PRIMARY_UNITS,
            "minimum_units_per_label": MIN_PRIMARY_CLASS_UNITS,
            "scope": "Feasibility floor, not a statistical accuracy or risk guarantee"}


def infeasible_policy() -> dict:
    return {"mode": "retain_lexical_v3", "margin": None, "development_criterion_passed": False,
            "selection_status": "infeasible_strict_primary_development",
            "reason": "Strict primary development lacks the prespecified ten connected units and/or three units of each label; no margin grid was evaluated and secondary cases were not substituted"}


def policy_grid(primary_dev: pd.DataFrame, weak_dev: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    if any(frame.get("split", pd.Series(dtype=str)).eq("locked_test").any() for frame in (primary_dev, weak_dev)):
        raise ValueError("Locked test rows must never enter development selection")
    if "cohort_scope" in primary_dev and not primary_dev.cohort_scope.eq("strict_primary").all():
        raise ValueError("Secondary parent-linked cases must never enter strict policy selection")
    if not development_feasibility(primary_dev)["eligible_for_policy_selection"]:
        return pd.DataFrame(columns=["margin", "feasible"]), infeasible_policy()
    rows = []
    for margin in MARGINS:
        policy = {"mode": "agreement_margin", "margin": margin}
        primary, weak = measures(primary_dev, policy), measures(weak_dev, policy)
        feasible = all(result["coverage"] >= MIN_COVERAGE and result["positive_coverage"] >= MIN_CLASS_COVERAGE
                       and result["negative_coverage"] >= MIN_CLASS_COVERAGE for result in (primary, weak))
        rows.append({"margin": margin, "feasible": feasible,
                     **{"primary_" + key: value for key, value in primary.items()},
                     **{"weak_" + key: value for key, value in weak.items()}})
    grid = pd.DataFrame(rows)
    feasible = grid[grid.feasible].sort_values(["primary_accepted_error", "primary_coverage", "margin"], ascending=[True, False, True])
    baseline_error = measures(primary_dev)["accepted_error"]
    if feasible.empty or not feasible.iloc[0].primary_accepted_error < baseline_error:
        selected = {"mode": "retain_lexical_v3", "margin": None, "development_criterion_passed": False,
                    "reason": "No feasible agreement-margin policy strictly improved primary-development accepted error over the full-decision lexical baseline"}
    else:
        selected = {"mode": "agreement_margin", "margin": float(feasible.iloc[0].margin),
                    "development_criterion_passed": True,
                    "reason": "Minimum primary-development accepted error within both cohorts' fixed coverage floors; ties highest primary coverage then lowest margin"}
    return grid, selected


def grouped_intervals(frame: pd.DataFrame, policy: dict | None, baseline: str = "lexical_v3", repetitions: int = 1000) -> dict:
    """Descriptive resampling of connected units, never individual pair rows."""
    groups = list(frame.evaluation_group.unique())
    if len(groups) < 10:
        return {"status": "not_estimated_fewer_than_ten_units", "units": len(groups)}
    indices = {key: np.flatnonzero(frame.evaluation_group.to_numpy() == key) for key in groups}
    rng = np.random.default_rng(20261114)
    draws = {key: [] for key in ("coverage", "accepted_error", "accepted_errors_per_all_pairs", "positive_coverage", "negative_coverage")}
    # Calculate arrays once; resampling preserves all pairs within each unit.
    keep = accepted(frame, policy) if policy is not None else np.ones(len(frame), dtype=bool)
    y = frame.label.to_numpy()
    wrong = frame["p_" + baseline].ge(.5).to_numpy() != y
    for _ in range(repetitions):
        selected = np.concatenate([indices[groups[i]] for i in rng.integers(len(groups), size=len(groups))])
        k, w, labels = keep[selected], wrong[selected], y[selected]
        values = {"coverage": k.mean(), "accepted_error": w[k].mean() if k.any() else np.nan,
                  "accepted_errors_per_all_pairs": (k & w).mean(),
                  "positive_coverage": k[labels == 1].mean() if (labels == 1).any() else np.nan,
                  "negative_coverage": k[labels == 0].mean() if (labels == 0).any() else np.nan}
        for key, value in values.items():
            if np.isfinite(value):
                draws[key].append(float(value))
    return {"status": "descriptive_connected_unit_percentiles", "units": len(groups), "repetitions": repetitions,
            "seed": 20261114, "intervals": {key: {"lower": float(np.quantile(values, .025)),
                                                   "upper": float(np.quantile(values, .975)), "finite_draws": len(values)}
                                              for key, values in draws.items() if values},
            "limitation": "Purposeful case-control and weak-label samples; intervals describe these grouped samples, not population accuracy or calibrated risk."}


def predict(models: dict, policy: dict, a: str, b: str) -> dict:
    raw = ml.predict(models["raw_v2"], a, b)
    lexical = research_lexical.predict(models["lexical_v3"], a, b)
    row = pd.DataFrame([{"a": a, "b": b, "label": 0, "evaluation_group": "query",
                         "p_raw_v2": raw, "p_lexical_v3": lexical}])
    keep = bool(accepted(row, policy)[0])
    return {"status": "name_comparison_decision" if keep else "abstain_for_documentary_review",
            "prediction": int(lexical >= .5) if keep else None,
            "raw_v2_score": raw, "lexical_v3_score": lexical, "calibrated": False,
            "scope": "Research name comparison; not verified legal identity"}
