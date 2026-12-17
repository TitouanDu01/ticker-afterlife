"""Prospective external-venue source-association research, never legal identity.

Publisher-native CIK labels are used only after blocking/feature construction.
NULL is an abstention; it never counts as a correct issuer assignment.
"""
from __future__ import annotations

import math
import re
import unicodedata
from collections import defaultdict

import numpy as np
import pandas as pd
from rapidfuzz import fuzz, process

from . import research_contextual as previous
from .matching import normalize_name

KS = (10, 30)
CS = (.1, 1.)
ADDITIONAL = ["exact_full_name", "exact_core_name", "full_ratio", "core_ratio",
              "null_candidate", "null_best_full_ratio", "null_best_core_ratio",
              "null_best_exact", "null_log_candidate_count"]
FEATURES = previous.FEATURES + ADDITIONAL


def full_name(value):
    """Keep word order, digits, legal forms and classes; do not use partial matching."""
    value = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode().upper()
    value = value.replace("&", " AND ")
    return re.sub(r"\s+", " ", re.sub(r"[^A-Z0-9 ]", " ", value)).strip()


def venue(value):
    value = str(value).upper().strip()
    return {"XASE": "AMEX", "NYSE AMERICAN": "AMEX", "NYSEAMERICAN": "AMEX",
            "NYSE MKT": "AMEX", "AMERICAN STOCK EXCHANGE": "AMEX"}.get(value, previous.venue(value))


class Registry(previous.Registry):
    """SEC-only catalogue with distinct-issuer raw and normalized retrieval."""

    def __post_init__(self):
        self.claims = self.claims.copy()
        self.claims["venue"] = self.claims.venue.map(venue)
        super().__post_init__()
        self._full = [full_name(name) for name in self.aliases.name]
        self._core = [normalize_name(name).upper() for name in self.aliases.name]
        self._exact_full, self._exact_core = defaultdict(set), defaultdict(set)
        self._retrieval_cache, self._new_features_cache = {}, {}
        for owner, a, b in zip(self.aliases.cik, self._full, self._core):
            if a:
                self._exact_full[a].add(owner)
            if b:
                self._exact_core[b].add(owner)

    def _distinct(self, name, choices, k):
        """Repeated aliases from one issuer cannot consume the whole retrieval cap."""
        if not name:
            return []
        limit = min(len(choices), max(40, 4 * k))
        while True:
            hits = process.extract(name, choices, scorer=fuzz.ratio, limit=limit, score_cutoff=40)
            found = []
            for _, _, index in hits:
                owner = str(self.aliases.iloc[index].cik)
                if owner not in found:
                    found.append(owner)
                if len(found) == k:
                    return found
            if limit == len(choices) or len(hits) < limit:
                return found
            limit = min(len(choices), limit * 2)

    def candidates(self, query, k=30):
        if k not in KS:
            raise ValueError("Unregistered retrieval cap")
        name, ticker = str(query.get("name", "")), str(query["ticker"])
        key = name, ticker, k
        if key not in self._retrieval_cache:
            a, b = full_name(name), normalize_name(name).upper()
            found = set(self._ticker.get(ticker, {}))
            found.update(self._exact_full.get(a, set()))
            found.update(self._exact_core.get(b, set()))
            found.update(self._distinct(a, self._full, k))
            found.update(self._distinct(b, self._core, k))
            self._retrieval_cache[key] = tuple(sorted(c for c in found if c in self._aliases))
        return list(self._retrieval_cache[key])

    def evidence_features(self, query, owner):
        row = super().evidence_features({**query, "market": venue(query.get("market", ""))}, owner)
        key = str(query.get("name", "")), owner
        if key not in self._new_features_cache:
            qfull, qcore = full_name(key[0]), normalize_name(key[0]).upper()
            scored = []
            for alias in self._aliases[owner]:
                a, b = full_name(alias["name"]), normalize_name(alias["name"]).upper()
                scored.append((int(bool(qfull) and a == qfull), int(bool(qcore) and b == qcore),
                               fuzz.ratio(qfull, a) / 100, fuzz.ratio(qcore, b) / 100,
                               alias["name"], alias["evidence"]))
            best = min(scored, key=lambda x: (-x[0], -x[1], -x[2], -x[3], x[4]))
            self._new_features_cache[key] = best
        exact, core_exact, ratio, core_ratio, name, evidence = self._new_features_cache[key]
        row["features"] = list(row["features"]) + [exact, core_exact, ratio, core_ratio, 0., 0., 0., 0., 0.]
        row.update(exact_full_name=exact, exact_core_name=core_exact, full_ratio=ratio,
                   core_ratio=core_ratio, normalized_alias=name, null_candidate=False)
        row["evidence"] = sorted(set(row["evidence"] + [evidence]))
        return row


def add_null_rows(queries, pairs):
    """NULL features use retrieval signals only; source labels affect labels only."""
    groups = {q: p for q, p in pairs.groupby("query_id", sort=False)} if len(pairs) else {}
    nulls = []
    for q in queries.to_dict("records"):
        part = groups.get(q["query_id"])
        present = part is not None and len(part) > 0
        extra = [0., 0., 0., 0., 1.,
                 float(part.full_ratio.max()) if present else 0.,
                 float(part.core_ratio.max()) if present else 0.,
                 float(part.exact_full_name.max()) if present else 0.,
                 math.log1p(len(part)) if present else 0.]
        covered = bool(present and part.candidate_cik.eq(str(q.get("reference_cik", ""))).any())
        nulls.append({"query_id": q["query_id"], "group": q["group"], "split": q["split"],
                      "candidate_group": "NULL", "candidate_cik": "", "candidate_name": "",
                      "features": [0.] * len(previous.FEATURES) + extra,
                      "label": int(not covered), "null_candidate": True,
                      "candidate_kind": "none", "evidence": [], "name_similarity": 0.,
                      "temporal_proximity": 0., "venue_match": False, "venue_conflict": False,
                      "ticker_attested": False, "nearest_ticker_gap_days": None,
                      "exact_full_name": 0, "exact_core_name": 0, "full_ratio": 0., "core_ratio": 0.})
    return pd.concat([pairs, pd.DataFrame(nulls)], ignore_index=True)


def matrix(pairs):
    x = np.asarray(pairs.features.tolist(), float)
    if not len(pairs):
        return np.empty((0, len(FEATURES)))
    if x.shape != (len(pairs), len(FEATURES)) or not np.isfinite(x).all():
        raise ValueError("Invalid V2 feature schema")
    return x


def fit(pairs, c):
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    if c not in CS:
        raise ValueError("Unregistered regularization")
    x, y = matrix(pairs), pairs.label.to_numpy(int)
    if set(y) != {0, 1}:
        raise ValueError("Training requires matching and nonmatching candidate labels")
    weights = 1 / pairs.groupby("query_id").query_id.transform("size").to_numpy()
    scaler = StandardScaler().fit(x, sample_weight=weights)
    model = LogisticRegression(C=c, solver="lbfgs", max_iter=3000, random_state=0)
    model.fit(scaler.transform(x), y, sample_weight=weights)
    if model.n_iter_[0] >= 3000:
        raise ValueError("Registered learner did not converge")
    portable = {"version": 2, "features": FEATURES, "C": c, "mean": scaler.mean_.tolist(),
                "scale": scaler.scale_.tolist(), "coef": model.coef_[0].tolist(),
                "intercept": float(model.intercept_[0]),
                "interpretation": "uncalibrated source-association rank; NULL is abstention"}
    parity = float(np.max(np.abs(predict(portable, pairs) - model.predict_proba(scaler.transform(x))[:, 1])))
    if parity > 1e-12:
        raise ValueError("Portable learner differs")
    return portable, parity


def predict(model, pairs):
    if model["features"] != FEATURES:
        raise ValueError("Wrong V2 model schema")
    z = (matrix(pairs) - model["mean"]) / model["scale"]
    return np.exp(-np.logaddexp(0, -(z @ np.asarray(model["coef"]) + model["intercept"])))


def rule_scores(pairs, kind="normalized_full", time_weight=0.):
    null = pairs.null_candidate.to_numpy(bool)
    if kind == "normalized_full":
        # Strict full-name equality dominates core equality, which dominates fuzziness.
        score = (6 * pairs.exact_full_name.to_numpy(float) + 3 * pairs.exact_core_name.to_numpy(float)
                 + 1.5 * pairs.full_ratio.to_numpy(float) + pairs.core_ratio.to_numpy(float)
                 + .025 * pairs.temporal_proximity.to_numpy(float)
                 + .005 * pairs.venue_match.to_numpy(float) - .005 * pairs.venue_conflict.to_numpy(float)) / 11.53
    elif kind == "fuzzy_context":
        score = previous.rule_scores(pairs, time_weight)
    else:
        raise ValueError("Unregistered baseline")
    score[null] = -1.  # Transparent baselines propose a real candidate if one exists.
    return score


def rank(queries, pairs, scores):
    work = pairs.copy()
    work["score"] = np.asarray(scores, float)
    real = work.loc[~work.null_candidate].copy()
    result = previous.ranked_queries(queries, real, real.score.to_numpy()).copy()
    null_scores = work.loc[work.null_candidate].set_index("query_id").score.to_dict()
    result["best_real_source_agreement"] = result.top1_agreement
    result["null_score"] = result.query_id.map(null_scores).fillna(-1.)
    result["abstained"] = result.candidate_count.eq(0) | result.null_score.ge(result.score)
    reject = result.abstained
    result.loc[reject, "proposed_cik"] = ""
    result.loc[reject, "proposed_issuer"] = ""
    result.loc[reject, "top1_agreement"] = False
    result.loc[reject, "review_reason"] = "unknown_candidate_abstention"
    return result


def accepted_mask(ranked, policy):
    return previous.accepted_mask(ranked, policy) & ~ranked.abstained.to_numpy(bool)


def select_policy(ranked):
    eligible = ranked.copy()
    # Preserve the source-evidence requirement; NULL can never be source-supported.
    eligible.loc[eligible.abstained, "candidate_kind"] = "none"
    return previous.select_policy(eligible)


def metrics(ranked, policy):
    if ranked.empty:
        raise ValueError("No queries")
    assigned = ~ranked.abstained
    wrong = assigned & ~ranked.top1_agreement
    accepted = accepted_mask(ranked, policy)
    queue = ranked.loc[assigned].sort_values(["score", "margin", "query_id"], kind="stable").head(20)
    return {"all_queries": len(ranked), "target_groups": int(ranked.group.nunique()),
            "candidate_coverage": float(ranked.candidate_coverage.mean()),
            "correct_issuer_assignments": int(ranked.top1_agreement.sum()),
            "top1_source_agreement": float(ranked.top1_agreement.mean()),
            "wrong_assigned": int(wrong.sum()), "unassigned": int((~assigned).sum()),
            "correct_unknown_abstentions": int((~assigned & ~ranked.candidate_coverage).sum()),
            "rejected_reference_available": int((~assigned & ranked.candidate_coverage).sum()),
            "rejected_best_real_correct": int((~assigned & ranked.best_real_source_agreement).sum()),
            "MRR_issuer_hypotheses": float(np.mean(np.where(ranked.reference_rank.gt(0), 1 / ranked.reference_rank.clip(lower=1), 0))),
            "auto_accept": int(accepted.sum()), "auto_accept_coverage": float(accepted.mean()),
            "false_accepted_source_links": int((accepted & ~ranked.top1_agreement.to_numpy()).sum()),
            "accepted_source_agreement": float(ranked.loc[accepted, "top1_agreement"].mean()) if accepted.any() else None,
            "review": int((~accepted).sum()), "audit_budget": len(queue),
            "source_mismatches_at20": int((~queue.top1_agreement).sum())}
