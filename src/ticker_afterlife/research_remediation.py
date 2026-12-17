"""One fixed development-only adaptation of the lexical research name model.

This is not a legal-identity resolver. Company identifiers, registry labels and
evaluation groups are validation metadata only; the predictor consumes names.
The original round-four models and once-only results remain separate.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from . import research_lexical

VERSION = "lexical_v3_weakdev_v1"
PARAMETERS = {"penalty": "l2", "C": 1.0, "solver": "lbfgs", "max_iter": 2000, "random_state": 0}


def validate_training_rows(frame: pd.DataFrame) -> None:
    required = {"a", "b", "label", "split", "kind", "evaluation_group", "component_id_a", "component_id_b"}
    if frame.empty or not required <= set(frame):
        raise ValueError("Nonempty development rows with exclusion metadata are required")
    if not frame.split.eq("development").all() or not frame.label.isin([0, 1]).all() or frame.label.nunique() != 2:
        raise ValueError("Only binary, two-class development rows may train this candidate")
    allowed = {"same_cik_former_name", "hash_random_distinct_filer", "near_first_core_token"}
    if not frame.kind.isin(allowed).all():
        raise ValueError("Primary, secondary and diagnostic pair kinds must not enter remediation training")
    for column in ("a", "b", "evaluation_group", "component_id_a", "component_id_b"):
        if not frame[column].map(lambda x: isinstance(x, str) and bool(x.strip())).all():
            raise ValueError("Training names and group metadata must be nonempty strings")
    if "cohort_scope" in frame and not frame.cohort_scope.eq("weak_metadata").all():
        raise ValueError("Primary, secondary and fresh-test scopes must never enter training")


def validate_model(model: dict) -> None:
    research_lexical.validate_model(model)
    if (model.get("model_version") != VERSION or model.get("training_parameters") != PARAMETERS
            or model.get("threshold") != .5 or model.get("training_scope") != "round4_weak_development_only"
            or not re.fullmatch(r"[0-9a-f]{64}", str(model.get("training_sha256", "")))
            or type(model.get("training_pairs")) is not int or model["training_pairs"] <= 0):
        raise ValueError("Unsupported fixed remediation model contract")


def fit(frame: pd.DataFrame, training_sha256: str) -> tuple[dict, dict]:
    """Fit exactly one predeclared model; no validation/test data are accepted."""
    validate_training_rows(frame)
    x = research_lexical.matrix(frame)
    if not np.isfinite(x).all():
        raise ValueError("Training feature values must be finite")
    scaler = StandardScaler().fit(x)
    classifier = LogisticRegression(**PARAMETERS).fit(scaler.transform(x), frame.label.to_numpy(dtype=int))
    if int(classifier.n_iter_[0]) >= PARAMETERS["max_iter"]:
        raise RuntimeError("The fixed solver did not converge; do not change it after fresh unseal")
    model = {"schema_version": 1, "feature_set": research_lexical.VERSION,
             "features": research_lexical.feature_names(), "model_version": VERSION,
             "mean": scaler.mean_.tolist(), "scale": scaler.scale_.tolist(),
             "coef": classifier.coef_[0].tolist(), "intercept": float(classifier.intercept_[0]),
             "threshold": .5, "training_parameters": dict(PARAMETERS),
             "training_pairs": len(frame), "training_sha256": training_sha256,
             "training_scope": "round4_weak_development_only", "score_calibration": "uncalibrated",
             "scope": "Research SEC filer-name association; not verified legal identity",
             "deployment": "No automatic production promotion"}
    validate_model(model)
    fitted = classifier.predict_proba(scaler.transform(x))[:, 1]
    portable = np.asarray([predict(model, a, b) for a, b in zip(frame.a, frame.b)])
    difference = float(np.max(abs(fitted - portable)))
    if not np.allclose(fitted, portable, rtol=0, atol=1e-12):
        raise RuntimeError("Portable inference differs from the fitted estimator")
    return model, {"solver_iterations": int(classifier.n_iter_[0]), "portable_max_abs_difference": difference,
                   "portable_prediction_parity": True, "feature_count": x.shape[1],
                   "training_positive_pairs": int(frame.label.sum()), "training_negative_pairs": int((frame.label == 0).sum())}


def predict(model: dict, a: str, b: str) -> float:
    validate_model(model)
    if not isinstance(a, str) or not isinstance(b, str) or not a.strip() or not b.strip():
        raise ValueError("Research inference requires two nonempty names")
    return research_lexical.predict(model, a, b)
