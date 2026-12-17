"""Review-priority learning for a fixed source-heldout linker.

The error target is disagreement with a publisher's native CIK, never a legal
identity adjudication. Unassigned records consume review cost without error credit.
"""
from __future__ import annotations

import math
from collections import defaultdict

import numpy as np
import pandas as pd
from rapidfuzz import fuzz, process
from sklearn.metrics import average_precision_score

from . import ml, research_lexical
from . import research_contextual as old
from .research_contextual_v2 import full_name
from .matching import normalize_name

FEATURES = ["link_score", "link_margin", "full_ratio", "core_ratio", "name_wratio",
            "exact_full", "exact_core", "log_exact_full_owners", "log_exact_core_owners",
            "log_candidates", "log_ticker_owners", "ticker_supported", "ticker_multiple_owners",
            "log_ticker_gap_years", "ticker_date_missing", "ticker_near365", "soft_reportyear_overlap",
            "log_ticker_observations", "former_alias", "raw_top_score", "raw_margin",
            "lexical_top_score", "lexical_margin", "frozen_models_disagree", "raw_vs_linker_disagree",
            "lexical_vs_linker_disagree", "legal_form_disjoint", "digits_mismatch", "share_class_disjoint",
            "holding_mismatch", "query_token_count", "query_name_length", "log_alias_count",
            "candidate_score_std", "query_year_scaled"]
OPTIONS = ("LR_C0.1", "LR_C1", "TREE_D3_L10")
BASELINES = ("low_confidence", "ambiguity", "composite_conflict")


def _probability(model, values):
    x = (np.asarray(values, float) - model["mean"]) / model["scale"]
    return float(np.exp(-np.logaddexp(0, -(x @ np.asarray(model["coef"]) + model["intercept"]))))


class Catalog:
    """Fast tuple-indexed SEC catalogue; Massive must never supply a record here."""
    def __init__(self, aliases, claims, raw_model, lexical_model):
        if set(aliases.source_family) | set(claims.source_family) != {"SEC"}:
            raise ValueError("Candidates must come exclusively from independent SEC evidence")
        ml.validate_saved_model(raw_model)
        research_lexical.validate_model(lexical_model)
        if raw_model.get("feature_set") != "raw_v2": raise ValueError("Wrong frozen name model")
        self.raw_model, self.lexical_model = raw_model, lexical_model
        self.aliases = aliases.sort_values(["cik", "name", "role", "evidence"]).drop_duplicates(["cik", "name"]).reset_index(drop=True)
        self._owners, self._full, self._core, self._by = [], [], [], defaultdict(list)
        self.exact_full, self.exact_core, self.tickers = defaultdict(set), defaultdict(set), defaultdict(dict)
        for row in self.aliases.to_dict("records"):
            owner = old.cik(row["cik"])
            if owner != row["cik"]: raise ValueError("Invalid native SEC CIK")
            a, b = full_name(row["name"]), normalize_name(row["name"]).upper()
            self._owners.append(owner); self._full.append(a); self._core.append(b)
            self._by[owner].append({**row, "full": a, "core": b})
            if a: self.exact_full[a].add(owner)
            if b: self.exact_core[b].add(owner)
        ordinals = {}
        def ordinal(day):
            if day not in ordinals: ordinals[day] = pd.Timestamp(day).toordinal()
            return ordinals[day]
        for row in claims.to_dict("records"):
            owner = old.cik(row["cik"])
            if owner not in self._by: continue
            points = row.get("dates", [])
            if row["clock"] == "snapshot_points":
                if points is None or not len(points): raise ValueError("Native point evidence lacks dates")
                record = {**row, "points": np.asarray([ordinal(str(d)) for d in points])}
            elif row["clock"] == "report_year":
                record = {**row, "interval": (ordinal(row["start"]), ordinal(row["end"]))}
            else: raise ValueError("Unregistered source clock")
            self.tickers[row["ticker"]].setdefault(owner, []).append(record)
        self._retrieval, self._pair_cache = {}, {}

    def _distinct(self, text, choices):
        if not text: return []
        limit = min(len(choices), 120)
        while True:
            hits = process.extract(text, choices, scorer=fuzz.ratio, limit=limit, score_cutoff=40)
            found = []
            for _, _, index in hits:
                owner = self._owners[index]
                if owner not in found: found.append(owner)
                if len(found) == 30: return found
            if limit == len(choices) or len(hits) < limit: return found
            limit = min(len(choices), 2 * limit)

    def candidates(self, query):
        name, ticker = str(query.get("name", "")), str(query["ticker"])
        key = name, ticker
        if key not in self._retrieval:
            a, b = full_name(name), normalize_name(name).upper()
            found = set(self.tickers.get(ticker, {})) | self.exact_full.get(a, set()) | self.exact_core.get(b, set())
            found.update(self._distinct(a, self._full)); found.update(self._distinct(b, self._core))
            self._retrieval[key] = tuple(sorted(c for c in found if c in self._by))
        return list(self._retrieval[key])

    def _pair(self, name, owner):
        key = str(name), owner
        if key not in self._pair_cache:
            a, b = full_name(name), normalize_name(name).upper()
            matches = []
            for alias in self._by[owner]:
                values = (int(bool(a) and a == alias["full"]), int(bool(b) and b == alias["core"]),
                          fuzz.ratio(a, alias["full"]) / 100, fuzz.ratio(b, alias["core"]) / 100)
                matches.append((values, alias))
            values, alias = min(matches, key=lambda x: (*[-v for v in x[0]], x[1]["name"]))
            raw = ml.pair_features(str(name), alias["name"], "raw_v2")
            extra = research_lexical.extra_features(str(name), alias["name"])
            self._pair_cache[key] = dict(zip(["exact_full", "exact_core", "full_ratio", "core_ratio"], values)) | {
                "alias": alias, "raw_values": raw, "raw_score": _probability(self.raw_model, raw),
                "lexical_score": _probability(self.lexical_model, raw + extra),
                "name_wratio": fuzz.WRatio(str(name).upper(), alias["name"].upper()) / 100}
        return self._pair_cache[key]

    def link(self, query):
        """Only ticker/name/native lookup date are read, never reference CIK or label."""
        candidates = self.candidates(query)
        if not candidates:
            return {"proposed_cik": "", "proposed_issuer": "", "assigned": False,
                    "candidate_ciks": [], "features": [0.] * len(FEATURES), "evidence": [], "candidate_count": 0}
        day = pd.Timestamp(query["date"]).toordinal()
        rows = []
        for owner in candidates:
            pair = self._pair(query.get("name", ""), owner)
            records = self.tickers.get(str(query["ticker"]), {}).get(owner, [])
            gaps, overlap, observations = [], 0, 0
            for record in records:
                if record["clock"] == "snapshot_points":
                    gaps.append(int(np.min(np.abs(record["points"] - day))))
                    observations += len(record["points"])
                else:
                    left, right = record["interval"]
                    gap = max(left - day, day - right, 0); gaps.append(gap)
                    overlap |= int(gap == 0); observations += 1
            gap = min(gaps) if gaps else 10958
            temporal = math.exp(-min(gap, 10958) / 730.5) if records else 0.
            score = (6 * pair["exact_full"] + 3 * pair["exact_core"] + 1.5 * pair["full_ratio"]
                     + pair["core_ratio"] + .025 * temporal) / 11.525
            rows.append({**pair, "owner": owner, "score": score, "gap": gap,
                         "ticker_supported": bool(records), "overlap": overlap, "observations": observations})
        rows.sort(key=lambda r: (-r["score"], r["owner"]))
        best = rows[0]
        raw_order = sorted(rows, key=lambda r: (-r["raw_score"], r["owner"]))
        lex_order = sorted(rows, key=lambda r: (-r["lexical_score"], r["owner"]))
        get_margin = lambda order, field: order[0][field] - order[1][field] if len(order) > 1 else order[0][field]
        x = {name: 0. for name in FEATURES}
        for name in ["exact_full", "exact_core", "full_ratio", "core_ratio", "name_wratio"]: x[name] = float(best[name])
        qfull, qcore = full_name(query.get("name", "")), normalize_name(query.get("name", "")).upper()
        x.update(link_score=best["score"], link_margin=get_margin(rows, "score"),
                 log_exact_full_owners=math.log1p(len(self.exact_full.get(qfull, set()))),
                 log_exact_core_owners=math.log1p(len(self.exact_core.get(qcore, set()))),
                 log_candidates=math.log1p(len(rows)), log_ticker_owners=math.log1p(len(self.tickers.get(str(query["ticker"]), {}))),
                 ticker_supported=float(best["ticker_supported"]), ticker_multiple_owners=float(len(self.tickers.get(str(query["ticker"]), {})) > 1),
                 log_ticker_gap_years=math.log1p(min(best["gap"], 10958) / 365.25), ticker_date_missing=float(not best["ticker_supported"]),
                 ticker_near365=float(best["ticker_supported"] and best["gap"] <= 365), soft_reportyear_overlap=float(best["overlap"]),
                 log_ticker_observations=math.log1p(min(best["observations"], 1000)), former_alias=float(best["alias"]["role"] == "former"),
                 raw_top_score=raw_order[0]["raw_score"], raw_margin=get_margin(raw_order, "raw_score"),
                 lexical_top_score=lex_order[0]["lexical_score"], lexical_margin=get_margin(lex_order, "lexical_score"),
                 frozen_models_disagree=float(raw_order[0]["owner"] != lex_order[0]["owner"]),
                 raw_vs_linker_disagree=float(raw_order[0]["owner"] != best["owner"]),
                 lexical_vs_linker_disagree=float(lex_order[0]["owner"] != best["owner"]),
                 query_token_count=math.log1p(len(qfull.split())), query_name_length=math.log1p(len(qfull)),
                 log_alias_count=math.log1p(len(self._by[best["owner"]])),
                 candidate_score_std=float(np.std([r["score"] for r in rows])), query_year_scaled=(pd.Timestamp(query["date"]).year - 2000) / 20)
        raw_index = {name: index for index, name in enumerate(ml.feature_names("raw_v2"))}
        for risk, lexical in [("legal_form_disjoint", "legal_form_disjoint"), ("digits_mismatch", "original_digits_mismatch"),
                              ("share_class_disjoint", "share_class_disjoint"), ("holding_mismatch", "holding_designation_mismatch")]:
            x[risk] = best["raw_values"][raw_index[lexical]]
        return {"proposed_cik": best["owner"], "proposed_issuer": best["alias"]["name"], "assigned": True,
                "candidate_ciks": candidates, "candidate_count": len(candidates),
                "features": [float(x[name]) for name in FEATURES], "evidence": [best["alias"]["evidence"]]}


def matrix(frame):
    x = np.asarray(frame.features.tolist(), float)
    if x.shape != (len(frame), len(FEATURES)) or not np.isfinite(x).all(): raise ValueError("Invalid review feature schema")
    return x


def fit(frame, option):
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    from sklearn.tree import DecisionTreeClassifier
    if option not in OPTIONS: raise ValueError("Unregistered reviewer")
    data = frame.loc[frame.assigned].copy()
    y = data.source_error.to_numpy(int); x = matrix(data)
    if set(y) != {0, 1}: raise ValueError("Review learning needs both source-matching and mismatching assignments")
    if option.startswith("LR"):
        c = .1 if option == "LR_C0.1" else 1.
        scaler = StandardScaler().fit(x)
        learner = LogisticRegression(C=c, max_iter=3000, solver="lbfgs", random_state=0).fit(scaler.transform(x), y)
        if learner.n_iter_[0] >= 3000: raise ValueError("Registered review learner failed convergence")
        result = {"kind": "logistic", "option": option, "features": FEATURES, "mean": scaler.mean_.tolist(),
                  "scale": scaler.scale_.tolist(), "coef": learner.coef_[0].tolist(), "intercept": float(learner.intercept_[0])}
        expected = learner.predict_proba(scaler.transform(x))[:, 1]
    else:
        learner = DecisionTreeClassifier(max_depth=3, min_samples_leaf=10, random_state=0).fit(x, y)
        tree = learner.tree_
        result = {"kind": "tree", "option": option, "features": FEATURES, "children_left": tree.children_left.tolist(),
                  "children_right": tree.children_right.tolist(), "feature": tree.feature.tolist(), "threshold": tree.threshold.tolist(),
                  "value": tree.value[:, 0, :].tolist(), "classes": learner.classes_.tolist()}
        expected = learner.predict_proba(x)[:, 1]
    parity = float(np.max(np.abs(predict(result, data) - expected)))
    if parity > 1e-12: raise ValueError("Portable review model differs")
    return result, parity


def predict(model, frame):
    if model["features"] != FEATURES: raise ValueError("Wrong review model schema")
    x = matrix(frame)
    if model["kind"] == "logistic":
        z = (x - model["mean"]) / model["scale"]
        return np.exp(-np.logaddexp(0, -(z @ np.asarray(model["coef"]) + model["intercept"])))
    scores = []
    positive = model["classes"].index(1)
    for row in x:
        node = 0
        while model["children_left"][node] != -1:
            node = model["children_left"][node] if row[model["feature"][node]] <= model["threshold"][node] else model["children_right"][node]
        counts = model["value"][node]; scores.append(counts[positive] / sum(counts))
    return np.asarray(scores)


def baseline_scores(frame, name):
    x = pd.DataFrame(matrix(frame), columns=FEATURES)
    if name == "low_confidence": return 1 - x.link_score.to_numpy()
    if name == "ambiguity": return (1 - x.link_margin + .25 * x.log_exact_core_owners).to_numpy()
    if name == "composite_conflict":
        return (2 * x.frozen_models_disagree + x.raw_vs_linker_disagree + x.lexical_vs_linker_disagree
                + (1 - x.ticker_supported) + x.legal_form_disjoint + x.digits_mismatch + x.share_class_disjoint
                + .5 * x.log_ticker_gap_years + .5 * x.log_exact_core_owners + (1 - x.link_margin)).to_numpy()
    raise ValueError("Unregistered review baseline")


def queue(frame, scores, budget=20):
    """Mandatory unknowns consume identical cost for every method, with no credit."""
    data = frame.copy(); data["review_score"] = np.asarray(scores, float)
    mandatory = data.loc[~data.assigned].sort_values("query_hash", kind="stable")
    assigned = data.loc[data.assigned].sort_values(["review_score", "query_hash"], ascending=[False, True], kind="stable")
    return pd.concat([mandatory, assigned], ignore_index=True).head(min(budget, len(frame)))


def metrics(frame, scores):
    selected = queue(frame, scores)
    assigned = frame.assigned.to_numpy(bool)
    y = frame.loc[assigned, "source_error"].to_numpy(int)
    score = np.asarray(scores)[assigned]
    errors = int(y.sum())
    credit = int(selected.loc[selected.assigned, "source_error"].sum())
    slots = int(selected.assigned.sum())
    return {"all_queries": len(frame), "target_families": int(frame.group.nunique()),
            "assigned": int(assigned.sum()), "mandatory_unassigned": int((~assigned).sum()),
            "candidate_coverage": float(frame.reference_in_candidates.mean()), "source_mismatches": errors,
            "review_budget": len(selected), "mandatory_review_slots": int((~selected.assigned).sum()),
            "assigned_review_slots": slots, "source_mismatches_found": credit,
            "source_mismatch_recall_at20": credit / errors if errors else None,
            "average_precision_assigned": float(average_precision_score(y, score)) if errors else None,
            "random_expected_mismatches_same_mandatory_cost": float(slots * errors / len(y)) if len(y) else None,
            "distinct_families_reviewed": int(selected.group.nunique())}
