"""Entity resolution: is name A (no CIK) the same issuer as name B (with CIK)?

Labels come for free from sources that carry a CIK:
  positive  = Massive name and SEC name of the same CIK at the same date
  hard neg. = names of two different CIKs that used the same ticker (ticker reuse)
  near neg. = names of two different CIKs that share their first name token
  easy neg. = random different CIKs
Evaluation: split CIKs first, then hold out each unordered pair of issuer folds.
Every pair is scored once; both endpoint issuers are excluded from its training
set. Up to k(k+1)/2 fits avoid the earlier selection bias caused by dropping
cross-fold negatives. This is retrospective cold-start entity matching, not a
temporal trading backtest. Training-set size varies by held-out fold pair.
Models: the rule used by the build (name_score >= 0.80), logistic regression,
gradient boosting. The chosen model's parameters are saved as JSON (no pickle).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from rapidfuzz import fuzz
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import KFold
from sklearn.preprocessing import StandardScaler

from . import config
from .matching import MATCH_THRESHOLD, name_score, normalize_name

FEATURES = ["token_set", "token_sort", "partial", "ratio", "raw_token_set", "jaccard",
            "first_token_eq", "len_ratio", "digits_mismatch", "nospace_ratio", "rule_score"]

# The legacy representation deliberately remains available for old saved models.
# Its normalization discards digits/legal/security words, which can erase useful
# comparison information. The extension exposes disagreements as learned signals,
# never as proof that a legal issuer or security has changed.
RAW_FEATURES = ["raw_ratio", "raw_token_sort", "raw_token_jaccard", "raw_length_ratio",
                "original_digits_mismatch", "original_digit_jaccard", "digits_both_present",
                "legal_forms_both_present", "legal_form_disjoint", "legal_form_jaccard",
                "share_classes_both_present", "share_class_disjoint", "share_class_jaccard",
                "slash_tags_both_present", "slash_tag_disjoint", "old_designation_mismatch",
                "holding_designation_mismatch"]
FEATURE_SETS = {"baseline": FEATURES, "raw_v2": FEATURES + RAW_FEATURES}
_LEGAL_FORM_PATTERNS = {
    "inc": r"\b(?:INC|INCORPORATED)\b", "corp": r"\b(?:CORP|CORPORATION)\b",
    "ltd": r"\b(?:LTD|LIMITED)\b", "llc": r"\bL\.?\s*L\.?\s*C\.?\b",
    "lp": r"\bL\.?\s*P\.?\b", "plc": r"\bPLC\b",
    "nv": r"\bN\.?\s*V\.?\b", "ag": r"\bAG\b", "sa": r"\bS\.?\s*A\.?\b",
}


def feature_names(feature_set: str = "baseline") -> list[str]:
    if feature_set not in FEATURE_SETS:
        raise ValueError(f"Unknown feature set: {feature_set}")
    return list(FEATURE_SETS[feature_set])


def _overlap(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a | b else 0.0


def raw_comparison_features(a: str, b: str) -> list[float]:
    """Symmetric pair comparisons without issuer-specific vocabularies or IDs.

    Literal comparison tags are not verified legal jurisdictions. A form, class,
    digit or tag discrepancy is a model input, not an automatic negative label.
    The function is stateless, so no vocabulary/statistic is fit using test names.
    """
    aa, bb = str(a).upper(), str(b).upper()
    ra, rb = (re.sub(r"\s+", " ", re.sub(r"[^A-Z0-9 ]", " ", s)).strip() for s in (aa, bb))
    ta, tb = set(ra.split()), set(rb.split())
    da, db = set(re.findall(r"\d+", aa)), set(re.findall(r"\d+", bb))
    fa = {key for key, pattern in _LEGAL_FORM_PATTERNS.items() if re.search(pattern, aa)}
    fb = {key for key, pattern in _LEGAL_FORM_PATTERNS.items() if re.search(pattern, bb)}
    ca, cb = (set(re.findall(r"\b(?:CLASS|CL)\s+([A-Z0-9]{1,2})\b", s)) for s in (aa, bb))
    sa, sb = (set(re.findall(r"/([A-Z]{2,3})\s*$", s)) for s in (aa, bb))
    return [fuzz.ratio(ra, rb) / 100, fuzz.token_sort_ratio(ra, rb) / 100,
            _overlap(ta, tb), min(len(ra), len(rb)) / max(len(ra), len(rb), 1),
            float(da != db), _overlap(da, db), float(bool(da) and bool(db)),
            float(bool(fa) and bool(fb)), float(bool(fa) and bool(fb) and not fa & fb), _overlap(fa, fb),
            float(bool(ca) and bool(cb)), float(bool(ca) and bool(cb) and not ca & cb), _overlap(ca, cb),
            float(bool(sa) and bool(sb)), float(bool(sa) and bool(sb) and not sa & sb),
            float(("OLD" in ta) != ("OLD" in tb)),
            float(bool(ta & {"HOLDINGS", "HOLDING", "HLDGS"}) != bool(tb & {"HOLDINGS", "HOLDING", "HLDGS"}))]


def pair_features(a: str, b: str, feature_set: str = "baseline") -> list[float]:
    feature_names(feature_set)  # fail before silently changing a saved schema
    base = features(a, b)
    return base if feature_set == "baseline" else base + raw_comparison_features(a, b)


def features(a: str, b: str) -> list[float]:
    na, nb = normalize_name(a), normalize_name(b)
    ta, tb = set(na.split()), set(nb.split())
    da, db = set(re.findall(r"\d+", na)), set(re.findall(r"\d+", nb))
    return [
        fuzz.token_set_ratio(na, nb) / 100, fuzz.token_sort_ratio(na, nb) / 100,
        fuzz.partial_ratio(na, nb) / 100, fuzz.ratio(na, nb) / 100,
        fuzz.token_set_ratio(str(a).upper(), str(b).upper()) / 100,
        len(ta & tb) / len(ta | tb) if ta | tb else 0.0,
        float(bool(na) and bool(nb) and na.split()[0] == nb.split()[0]),
        min(len(na), len(nb)) / max(len(na), len(nb), 1),
        float(da != db),
        fuzz.ratio(na.replace(" ", ""), nb.replace(" ", "")) / 100,
        name_score(a, b),
    ]


def name_at(sec_names: pd.DataFrame, cik: str, day: str) -> str:
    """SEC name of `cik` valid on `day`: a former name whose [from, to] covers it, else the
    current name (rows with empty `to`)."""
    g = sec_names[sec_names["cik"] == cik]
    if g.empty:
        raise ValueError(f"no SEC names for CIK {cik}")
    hit = g[(g["from"] <= day) & (g["to"] >= day) & (g["to"] != "")]
    if len(hit):
        return hit.iloc[0]["name"]
    current = g[g["to"] == ""]
    return (current if len(current) else g).iloc[0]["name"]


def make_pairs(massive_snaps: dict[str, pd.DataFrame], sec_names: pd.DataFrame,
               max_per_class: int = 20000) -> pd.DataFrame:
    """sec_names: cik, name, from, to (current name has empty from/to).
    Returns a, b, label, kind and both endpoint CIKs for issuer-disjoint CV.
    Different CIKs are weak negative labels: reorganizations can share names.
    """
    if not massive_snaps:
        raise ValueError("at least one source snapshot is required")
    rng = np.random.default_rng(42)
    obs = pd.concat([s.assign(date=d) for d, s in massive_snaps.items()], ignore_index=True)
    obs = obs[(obs["cik"] != "") & (obs["name"] != "")].drop_duplicates(["ticker", "cik", "name"])
    by_cik = sec_names.groupby("cik")["name"].apply(list).to_dict()
    obs = obs[obs["cik"].isin(by_cik)]
    rows = []
    pos = obs.sample(min(len(obs), max_per_class), random_state=1)
    for cik, name, day in zip(pos["cik"], pos["name"], pos["date"]):
        rows.append((name, name_at(sec_names, cik, day), 1, "positive", cik, cik))
    # hard negatives: same ticker, different CIK
    multi = obs.groupby("ticker")["cik"].nunique()
    for t in multi[multi > 1].index:
        g = obs[obs["ticker"] == t].drop_duplicates("cik")
        for i in range(len(g)):
            for j in range(len(g)):
                if i != j:
                    rows.append((g.iloc[i]["name"], by_cik[g.iloc[j]["cik"]][0], 0, "hard_same_ticker",
                                 g.iloc[i]["cik"], g.iloc[j]["cik"]))
    # near negatives: same first normalized token, different CIK
    sec_first = sec_names.assign(first=sec_names["name"].map(lambda x: (normalize_name(x).split() or [""])[0]))
    sec_first = sec_first[sec_first["first"] != ""]
    groups = sec_first.groupby("first")
    sample = obs.sample(min(len(obs), max_per_class), random_state=2)
    for cik, name in zip(sample["cik"], sample["name"]):
        first = (normalize_name(name).split() or [""])[0]
        if first in groups.groups:
            g = groups.get_group(first)
            g = g[g["cik"] != cik]
            if len(g):
                other = g.iloc[rng.integers(len(g))]
                rows.append((name, other["name"], 0, "near_same_first_word", cik, other["cik"]))
    # easy negatives
    ciks = list(by_cik)
    for cik, name in zip(sample["cik"][: max_per_class // 2], sample["name"][: max_per_class // 2]):
        other = ciks[rng.integers(len(ciks))]
        if other != cik:
            rows.append((name, by_cik[other][0], 0, "random", cik, other))
    pairs = pd.DataFrame(rows, columns=["a", "b", "label", "kind", "cik_a", "cik_b"])
    # Do not silently keep the first label for contradictory weak labels.
    labels = pairs.groupby(["a", "b"])["label"].transform("nunique")
    pairs = pairs[labels == 1].drop_duplicates(["a", "b", "cik_a", "cik_b"]).reset_index(drop=True)
    pairs["group"] = pairs["cik_a"]  # retained for consumers of older pair files
    return pairs


def _metrics(y, p, thr):
    yhat = p >= thr
    return {"precision": precision_score(y, yhat, zero_division=0), "recall": recall_score(y, yhat, zero_division=0),
            "f1": f1_score(y, yhat, zero_division=0),
            "auc": roc_auc_score(y, p) if len(np.unique(y)) == 2 else float("nan"),
            "avg_precision": average_precision_score(y, p) if np.any(y) else float("nan")}


def _issuer_fold_assignments(pairs: pd.DataFrame, folds: int):
    """Canonical endpoint arrays and a deterministic fold for each issuer."""
    if not {"cik_a", "cik_b"} <= set(pairs):
        raise ValueError("issuer-disjoint evaluation requires cik_a and cik_b")
    endpoints = []
    for column in ("cik_a", "cik_b"):
        raw = pairs[column]
        if raw.isna().any():
            raise ValueError("issuer-disjoint evaluation requires non-missing endpoint CIKs")
        cleaned = raw.astype(str).str.strip().str.replace(r"\.0$", "", regex=True).str.lstrip("0")
        if not cleaned.str.fullmatch(r"[1-9]\d*").all():
            raise ValueError("issuer-disjoint evaluation requires positive integer endpoint CIKs")
        endpoints.append(cleaned.to_numpy())
    entities = np.array(sorted(set(endpoints[0]) | set(endpoints[1])))
    if folds < 2 or len(entities) < folds:
        raise ValueError("folds must be between 2 and the number of distinct issuers")
    assignment = {}
    for fold, (_, heldout) in enumerate(KFold(folds, shuffle=True, random_state=42).split(entities)):
        assignment.update({entity: fold for entity in entities[heldout]})
    return endpoints, np.array([assignment[c] for c in endpoints[0]]), np.array([assignment[c] for c in endpoints[1]])


def issuer_folds(pairs: pd.DataFrame, folds: int = 5):
    """Legacy within-fold-only evaluation; cross-fold pairs are omitted.

    Retained explicitly for reproducing the earlier selected-population result.
    Use issuer_pair_folds for full coverage without shared endpoint issuers.
    """
    _, a_fold, b_fold = _issuer_fold_assignments(pairs, folds)
    for fold in range(folds):
        tr = np.flatnonzero((a_fold != fold) & (b_fold != fold))
        te = np.flatnonzero((a_fold == fold) & (b_fold == fold))
        if len(te):
            yield tr, te


def issuer_pair_folds(pairs: pd.DataFrame, folds: int = 5):
    """Score each pair once while excluding both endpoint issuers from training.

    A same-fold pair holds out one issuer fold; a cross-fold pair holds out the
    union of its two folds. Only pairs whose endpoint fold numbers equal the
    current unordered fold pair enter that test set. Other withheld pairs are
    neither training nor testing in that split. At least three folds are needed
    so a cross-fold test leaves issuers available for training.
    """
    if folds < 3:
        raise ValueError("full-pair issuer-disjoint evaluation requires at least 3 folds")
    _, a_fold, b_fold = _issuer_fold_assignments(pairs, folds)
    low, high = np.minimum(a_fold, b_fold), np.maximum(a_fold, b_fold)
    for first in range(folds):
        for second in range(first, folds):
            te = np.flatnonzero((low == first) & (high == second))
            if not len(te):
                continue
            train = (a_fold != first) & (b_fold != first) & (a_fold != second) & (b_fold != second)
            yield np.flatnonzero(train), te


def evaluate(pairs: pd.DataFrame, folds: int = 5, *, full_pair_coverage: bool = True,
             feature_set: str = "baseline", exclude_kinds_from_training: tuple[str, ...] = ()) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compare fixed-threshold models on the supplied weak-label pair population.

    Default full coverage avoids selecting only within-fold negatives. The pair
    population remains deliberately sampled and weakly labeled; even complete
    coverage does not establish deployment precision or historical identity
    accuracy. ``table.attrs['validation']`` contains reproducible split counts,
    pair/issuer training fractions, class prevalence and coverage diagnostics.
    """
    names = feature_names(feature_set)
    X = np.array([pair_features(a, b, feature_set) for a, b in zip(pairs["a"], pairs["b"])])
    y = pairs["label"].to_numpy()
    if not len(y) or not np.isin(y, [0, 1]).all():
        raise ValueError("evaluation requires nonempty binary pair labels")
    preds = {m: np.full(len(y), np.nan) for m in ("rule", "logistic", "boosting")}
    # Fixed thresholds avoid optimizing on training predictions and then mixing
    # thresholds from folds that have seen other folds' held-out labels.
    thresholds = {"rule": MATCH_THRESHOLD, "logistic": 0.5, "boosting": 0.5}
    splits = issuer_pair_folds(pairs, folds) if full_pair_coverage else issuer_folds(pairs, folds)
    endpoints, _, _ = _issuer_fold_assignments(pairs, folds)
    n_issuers = len(set(endpoints[0]) | set(endpoints[1]))
    tested = np.zeros(len(y), dtype=int)
    prediction_split = np.full(len(y), -1, dtype=int)
    split_metadata = []
    eligible = ~pairs["kind"].isin(exclude_kinds_from_training).to_numpy()
    for number, (tr, te) in enumerate(splits, 1):
        original_train_size = len(tr)
        tr = tr[eligible[tr]]
        if len(np.unique(y[tr])) < 2:
            raise ValueError("each issuer-disjoint training split needs positive and negative pairs; use more issuers or folds")
        train_issuers = set(endpoints[0][tr]) | set(endpoints[1][tr])
        test_issuers = set(endpoints[0][te]) | set(endpoints[1][te])
        if train_issuers & test_issuers:
            raise RuntimeError("issuer-disjoint validation leaked an endpoint issuer")
        tested[te] += 1
        prediction_split[te] = number
        split_metadata.append({"split": number, "train_pairs": int(len(tr)), "test_pairs": int(len(te)),
                               "excluded_training_pairs": original_train_size - len(tr),
                               "train_pair_share": float(len(tr) / len(y)),
                               "train_issuers": len(train_issuers), "test_issuers": len(test_issuers),
                               "train_issuer_share": float(len(train_issuers) / n_issuers),
                               "train_positive_share": float(y[tr].mean()), "test_positive_share": float(y[te].mean())})
        preds["rule"][te] = X[te, names.index("rule_score")]
        sc = StandardScaler().fit(X[tr])
        lr = LogisticRegression(max_iter=2000).fit(sc.transform(X[tr]), y[tr])
        preds["logistic"][te] = lr.predict_proba(sc.transform(X[te]))[:, 1]
        hgb = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.08, random_state=0).fit(X[tr], y[tr])
        preds["boosting"][te] = hgb.predict_proba(X[te])[:, 1]
    scored = np.isfinite(preds["logistic"])
    if tested.max(initial=0) > 1 or (full_pair_coverage and not np.all(tested == 1)):
        raise RuntimeError("full-pair evaluation must score each pair exactly once")
    if not scored.any():
        raise ValueError("no pairs have both issuers in the same held-out fold")
    table = pd.DataFrame({m: _metrics(y[scored], preds[m][scored], thresholds[m]) for m in preds}).T
    table["threshold"] = [thresholds[m] for m in table.index]
    table["evaluated_pairs"] = int(scored.sum())
    table["evaluation_share"] = float(scored.mean())
    table["validation_splits"] = len(split_metadata)
    table["min_train_pair_share"] = min(s["train_pair_share"] for s in split_metadata)
    table["max_train_pair_share"] = max(s["train_pair_share"] for s in split_metadata)
    by_kind = pairs.assign(**{f"p_{m}": preds[m] for m in preds})[scored]
    kind_cols = ["label"] + [f"p_{m}" for m in preds]
    kinds = by_kind.groupby("kind")[kind_cols].apply(
        lambda g: pd.Series({f"acc_{m}": float(((g[f"p_{m}"] >= table.loc[m, "threshold"]) == g["label"]).mean())
                             for m in preds} | {"n": len(g)}))
    table = table.round(4)
    table.attrs["validation"] = {
        "scheme": "unordered_issuer_fold_pairs" if full_pair_coverage else "legacy_within_issuer_fold_only",
        "issuer_folds": folds, "random_state": 42, "validation_splits": len(split_metadata),
        "feature_set": feature_set, "features": names,
        "training_excluded_kinds": list(exclude_kinds_from_training),
        "input_pairs": int(len(y)), "evaluated_pairs": int(scored.sum()), "evaluation_share": float(scored.mean()),
        "input_positive_share": float(y.mean()), "evaluation_positive_share": float(y[scored].mean()),
        "all_pairs_scored_once": bool(np.all(tested == 1)), "splits": split_metadata,
        "interpretation": "Issuer-disjoint retrospective matching on sampled weak labels; not population accuracy or a lookahead-free trading evaluation.",
    }
    # Retain only genuine held-out predictions for repeatable error review and
    # fixed abstention diagnostics. Fitted-on-all-data model scores are not an
    # evaluation substitute. Pair order is positional, even with custom indices.
    prediction_columns = [c for c in ("a", "b", "label", "kind", "cik_a", "cik_b") if c in pairs]
    prediction_rows = pairs.iloc[np.flatnonzero(scored)][prediction_columns].reset_index(drop=True).copy()
    prediction_rows["pair_position"] = np.flatnonzero(scored)
    prediction_rows["validation_split"] = prediction_split[scored]
    for model, scores in preds.items():
        prediction_rows[f"p_{model}"] = scores[scored]
    table.attrs["predictions"] = prediction_rows
    return table, kinds.round(4)


def fit_and_save(pairs: pd.DataFrame, threshold: float, *, feature_set: str = "baseline",
                 output_path: str | Path | None = None) -> dict:
    """Fit the logistic model on all pairs and save it as JSON."""
    names = feature_names(feature_set)
    X = np.array([pair_features(a, b, feature_set) for a, b in zip(pairs["a"], pairs["b"])])
    sc = StandardScaler().fit(X)
    lr = LogisticRegression(max_iter=2000).fit(sc.transform(X), pairs["label"])
    model = {"schema_version": 2, "feature_set": feature_set, "features": names,
             "mean": sc.mean_.tolist(), "scale": sc.scale_.tolist(),
             "coef": lr.coef_[0].tolist(), "intercept": float(lr.intercept_[0]), "threshold": threshold}
    target = Path(output_path) if output_path is not None else config.OUT / "name_model.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(target.suffix + ".tmp")
    temporary.write_text(json.dumps(model, indent=1) + "\n", encoding="utf-8")
    temporary.replace(target)
    return model


def validate_saved_model(model: dict) -> str:
    """Validate portable coefficients before NumPy can silently broadcast them.

    Unversioned legacy JSON is the original baseline schema. Explicit versions
    and feature sets must be supported, with finite, correctly sized vectors.
    This does not change fitting or the feature definitions.
    """
    if "schema_version" in model and (type(model["schema_version"]) is not int or model["schema_version"] != 2):
        raise ValueError("Unsupported saved model schema version")
    feature_set = model.get("feature_set", "baseline")
    if not isinstance(feature_set, str):
        raise ValueError("Saved model feature set must be a supported string")
    if model.get("features") != feature_names(feature_set):
        raise ValueError("Saved model feature schema does not match its declared feature set")
    size = len(feature_names(feature_set))
    try:
        vectors = {key: np.asarray(model[key], dtype=float) for key in ("mean", "scale", "coef")}
        scalars = {key: float(model[key]) for key in ("intercept", "threshold")}
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("Saved model requires numeric scaler, coefficients, intercept and threshold") from exc
    if any(vector.shape != (size,) or not np.isfinite(vector).all() for vector in vectors.values()):
        raise ValueError("Saved model vectors must match the feature schema and contain finite values")
    if (vectors["scale"] <= 0).any():
        raise ValueError("Saved model scales must be positive")
    if not all(np.isfinite(value) for value in scalars.values()) or not 0 <= scalars["threshold"] <= 1:
        raise ValueError("Saved model intercept and threshold must be finite, with threshold in [0, 1]")
    return feature_set


def predict(model: dict, a: str, b: str) -> float:
    feature_set = validate_saved_model(model)
    x = (np.array(pair_features(a, b, feature_set)) - np.array(model["mean"], dtype=float)) / np.array(model["scale"], dtype=float)
    z = float(x @ np.array(model["coef"], dtype=float) + float(model["intercept"]))
    return float(1 / (1 + np.exp(-z))) if z >= 0 else float(np.exp(z) / (1 + np.exp(z)))
