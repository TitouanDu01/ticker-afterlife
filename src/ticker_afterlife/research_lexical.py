"""Versioned research-only lexical features; the production matcher is unchanged.

One predeclared block extends raw_v2 with character/token multiset comparisons.
No corpus, vocabulary, issuer identifiers or adjudication labels are consulted.
Empty bags provide no similarity evidence; initials are lexical inputs, never
proof of common legal ownership. See the round-three registered experiment.
"""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import re

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from . import ml
from .matching import normalize_name

VERSION = "lexical_v3"
EXTRA_FEATURES = [
    "raw_bigram_bag_dice", "raw_trigram_bag_dice",
    "core_bigram_bag_dice", "core_trigram_bag_dice",
    "raw_token_bag_dice", "raw_token_bag_containment",
    "core_token_bag_dice", "core_token_bag_containment",
    "core_initialism_name_match", "core_initials_equal",
]


def feature_names() -> list[str]:
    return ml.feature_names("raw_v2") + EXTRA_FEATURES


def _raw(name: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^A-Z0-9 ]", " ", str(name).upper())).strip()


def _dice(a: Counter, b: Counter) -> float:
    denominator = sum(a.values()) + sum(b.values())
    return 2 * sum((a & b).values()) / denominator if denominator else 0.


def _containment(a: Counter, b: Counter) -> float:
    denominator = min(sum(a.values()), sum(b.values()))
    return sum((a & b).values()) / denominator if denominator else 0.


def _grams(text: str, q: int) -> Counter:
    # Non-padded overlapping grams retain spaces and their multiplicity.
    return Counter(text[i:i + q] for i in range(len(text) - q + 1))


def _initials(tokens: list[str]) -> str:
    return "".join(token[0] for token in tokens) if len(tokens) >= 2 else ""


def extra_features(a: str, b: str) -> list[float]:
    raw_a, raw_b = _raw(a), _raw(b)
    core_a, core_b = normalize_name(a), normalize_name(b)
    values = [_dice(_grams(aa, q), _grams(bb, q))
              for aa, bb in ((raw_a, raw_b), (core_a, core_b)) for q in (2, 3)]
    for aa, bb in ((raw_a, raw_b), (core_a, core_b)):
        left, right = Counter(aa.split()), Counter(bb.split())
        values.extend([_dice(left, right), _containment(left, right)])
    tokens_a, tokens_b = core_a.split(), core_b.split()
    initials_a, initials_b = _initials(tokens_a), _initials(tokens_b)
    joined_a, joined_b = "".join(tokens_a), "".join(tokens_b)
    values.extend([
        float(bool(initials_a and initials_a == joined_b) or bool(initials_b and initials_b == joined_a)),
        float(bool(initials_a) and initials_a == initials_b),
    ])
    return values


def features(a: str, b: str) -> list[float]:
    return ml.pair_features(a, b, "raw_v2") + extra_features(a, b)


def matrix(pairs: pd.DataFrame) -> np.ndarray:
    return np.asarray([features(a, b) for a, b in zip(pairs.a, pairs.b)], dtype=float)


def evaluate(pairs: pd.DataFrame, folds: int = 5) -> tuple[pd.DataFrame, dict]:
    """Same learners/folds as raw_v2; all hard diagnostics globally withheld."""
    x, y = matrix(pairs), pairs.label.to_numpy()
    if len(y) == 0 or not np.isin(y, [0, 1]).all():
        raise ValueError("Nonempty binary weak labels are required")
    eligible = pairs.kind.ne("hard_same_ticker").to_numpy()
    scored = pairs[["a", "b", "label", "kind", "cik_a", "cik_b"]].reset_index(drop=True).copy()
    scored["pair_position"] = np.arange(len(pairs))
    scored["validation_split"] = -1
    for model in ("rule", "logistic", "boosting"):
        scored[f"p_{model}"] = np.nan
    tested = np.zeros(len(y), dtype=int)
    endpoints, _, _ = ml._issuer_fold_assignments(pairs, folds)
    splits = []
    for number, (train, test) in enumerate(ml.issuer_pair_folds(pairs, folds), 1):
        original_train = train
        train = train[eligible[train]]
        train_issuers = set(endpoints[0][train]) | set(endpoints[1][train])
        test_issuers = set(endpoints[0][test]) | set(endpoints[1][test])
        if train_issuers & test_issuers:
            raise RuntimeError("An endpoint issuer leaked into training")
        if len(np.unique(y[train])) != 2:
            raise ValueError("Every issuer-disjoint training split needs both classes")
        scaler = StandardScaler().fit(x[train])
        logistic = LogisticRegression(max_iter=2000).fit(scaler.transform(x[train]), y[train])
        boosting = HistGradientBoostingClassifier(max_iter=300, learning_rate=.08, random_state=0).fit(x[train], y[train])
        scored.loc[test, "p_logistic"] = logistic.predict_proba(scaler.transform(x[test]))[:, 1]
        scored.loc[test, "p_boosting"] = boosting.predict_proba(x[test])[:, 1]
        scored.loc[test, "p_rule"] = x[test, feature_names().index("rule_score")]
        scored.loc[test, "validation_split"] = number
        tested[test] += 1
        splits.append({"split": number, "train_pairs": len(train), "test_pairs": len(test),
                       "excluded_training_pairs": len(original_train) - len(train),
                       "train_issuers": len(train_issuers), "test_issuers": len(test_issuers),
                       "train_positive_share": float(y[train].mean()), "test_positive_share": float(y[test].mean())})
    if not np.all(tested == 1):
        raise RuntimeError("Every supplied pair must be scored exactly once")
    return scored, {"scheme": "unordered_issuer_fold_pairs", "feature_set": VERSION,
                    "features": feature_names(), "issuer_folds": folds, "random_state": 42,
                    "training_excluded_kinds": ["hard_same_ticker"], "all_pairs_scored_once": True,
                    "input_pairs": len(pairs), "evaluated_pairs": len(pairs),
                    "validation_splits": len(splits), "splits": splits}


def validate_model(model: dict) -> None:
    if (type(model.get("schema_version")) is not int or model.get("schema_version") != 1
            or model.get("feature_set") != VERSION or model.get("features") != feature_names()):
        raise ValueError("Unsupported lexical research model schema")
    # Preserve the same strict numeric contract as the ordinary portable model.
    try:
        vectors = [np.asarray(model[key], dtype=float) for key in ("mean", "scale", "coef")]
        intercept, threshold = float(model["intercept"]), float(model["threshold"])
    except (KeyError, ValueError, TypeError) as exc:
        raise ValueError("Research model parameters must be numeric") from exc
    if any(v.shape != (len(feature_names()),) or not np.isfinite(v).all() for v in vectors):
        raise ValueError("Research model vectors must be finite and match the declared feature schema")
    if (vectors[1] <= 0).any() or not np.isfinite(intercept) or not np.isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError("Research model scales, intercept or threshold are invalid")


def fit_and_save(pairs: pd.DataFrame, path: Path, metadata: dict) -> dict:
    if pairs.kind.eq("hard_same_ticker").any():
        raise ValueError("Diagnostic cases must never enter the research model training data")
    x = matrix(pairs)
    scaler = StandardScaler().fit(x)
    logistic = LogisticRegression(max_iter=2000).fit(scaler.transform(x), pairs.label)
    model = {"schema_version": 1, "feature_set": VERSION, "features": feature_names(),
             "mean": scaler.mean_.tolist(), "scale": scaler.scale_.tolist(),
             "coef": logistic.coef_[0].tolist(), "intercept": float(logistic.intercept_[0]),
             "threshold": .5, "training_pairs": len(pairs), "training_excluded_kinds": ["hard_same_ticker"],
             "score_calibration": "uncalibrated", **metadata}
    validate_model(model)
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(model, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)
    return model


def predict(model: dict, a: str, b: str) -> float:
    validate_model(model)
    x = (np.asarray(features(a, b)) - np.asarray(model["mean"], dtype=float)) / np.asarray(model["scale"], dtype=float)
    z = float(x @ np.asarray(model["coef"], dtype=float) + float(model["intercept"]))
    return float(1 / (1 + np.exp(-z))) if z >= 0 else float(np.exp(z) / (1 + np.exp(z)))
