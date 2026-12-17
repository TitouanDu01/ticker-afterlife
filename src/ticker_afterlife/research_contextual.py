"""Research-only retrospective issuer assignment, with source-backed review output.

The catalogue must come from a publisher other than the query publisher.
Scores rank source-CIK associations; they are not legal-identity probabilities.
"""
from __future__ import annotations

import hashlib
import math
import re
from collections import defaultdict
from dataclasses import dataclass

import numpy as np
import pandas as pd
from rapidfuzz import fuzz, process

from . import research_lexical
from .matching import normalize_name

CONTEXT_FEATURES = ["ticker_attested", "log_ticker_date_gap_years", "ticker_date_missing",
                    "ticker_near_365days", "report_year_overlap", "venue_match", "venue_conflict",
                    "log_ticker_observations", "best_alias_is_former", "name_wratio"]
FEATURES = research_lexical.feature_names() + CONTEXT_FEATURES


def sha_text(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def cik(value):
    result = str(value).strip().removesuffix(".0").lstrip("0")
    return result if re.fullmatch(r"[1-9]\d*", result) else ""


def venue(value):
    value = str(value).upper().strip()
    return {"XNYS": "NYSE", "XNAS": "NASDAQ", "NASDAQ GLOBAL SELECT MARKET": "NASDAQ",
            "NASDAQ CAPITAL MARKET": "NASDAQ", "NEW YORK STOCK EXCHANGE": "NYSE"}.get(value, value)


def gap_days(day, start, end):
    d, a, b = pd.Timestamp(day), pd.Timestamp(start), pd.Timestamp(end)
    if pd.isna(d) or pd.isna(a) or pd.isna(b) or a > b:
        raise ValueError("Invalid observation clock")
    return max((a - d).days, (d - b).days, 0)


@dataclass
class Registry:
    aliases: pd.DataFrame
    claims: pd.DataFrame

    def __post_init__(self):
        required_alias = {"cik", "name", "role", "source_family", "evidence"}
        required_claim = {"ticker", "cik", "start", "end", "venue", "clock", "source_family", "evidence"}
        if not required_alias <= set(self.aliases) or not required_claim <= set(self.claims):
            raise ValueError("Incomplete independent-catalogue schema")
        families = set(self.aliases.source_family) | set(self.claims.source_family)
        if families != {"SEC"}:
            raise ValueError("Only the registered independent SEC publisher family is permitted")
        if self.aliases.cik.map(cik).ne(self.aliases.cik).any() or self.claims.cik.map(cik).ne(self.claims.cik).any():
            raise ValueError("Invalid catalogue CIK")
        if self.aliases.name.fillna("").str.strip().eq("").any():
            raise ValueError("Blank alias")
        self.aliases = self.aliases.sort_values(["cik", "name", "role", "evidence"]).drop_duplicates(["cik", "name"]).reset_index(drop=True)
        self._names = [str(x).upper() for x in self.aliases.name]
        self._aliases = {key: list(part.to_dict("records")) for key, part in self.aliases.groupby("cik", sort=False)}
        self._ticker = defaultdict(dict)
        self._lexical_cache = {}
        for (ticker, owner), frame in self.claims.groupby(["ticker", "cik"], sort=False):
            records = frame.to_dict("records")
            for record in records:
                if record["clock"] == "snapshot_points":
                    if record.get("dates") is None or len(record["dates"]) == 0:
                        raise ValueError("Snapshot-point evidence lacks actual dates")
                    record["_points"] = np.asarray([pd.Timestamp(d).toordinal() for d in record["dates"]])
            self._ticker[ticker][owner] = records

    def candidates(self, query):
        """Gold-independent blocking: attested ticker union fixed fuzzy-name retrieval.

        At most ten alias hits, then at most five different issuers, WRatios>=55.
        It is deliberately possible for the reference CIK to be absent.
        """
        name = str(query.get("name", "")).strip()
        ticker = str(query["ticker"]).strip()
        found = set(self._ticker.get(ticker, {}))
        hits = process.extract(name.upper(), self._names, scorer=fuzz.WRatio,
                               limit=10, score_cutoff=55) if name else []
        name_owners = []
        for _, _, index in hits:
            owner = self.aliases.iloc[index].cik
            if owner not in name_owners:
                name_owners.append(owner)
            if len(name_owners) == 5:
                break
        found.update(name_owners)
        return sorted(owner for owner in found if owner in self._aliases)

    def evidence_features(self, query, owner):
        """Use only query inputs and independent records, never its reference CIK."""
        if owner not in self._aliases:
            raise ValueError("Candidate missing independent name evidence")
        aliases = self._aliases[owner]
        cache_key = (str(query.get("name", "")), owner)
        if cache_key not in self._lexical_cache:
            best = min(aliases, key=lambda a: (-fuzz.WRatio(cache_key[0].upper(), a["name"].upper()), a["name"], a["role"]))
            name_score = fuzz.WRatio(cache_key[0].upper(), best["name"].upper()) / 100
            lexical = research_lexical.features(cache_key[0], best["name"])
            self._lexical_cache[cache_key] = best, name_score, lexical
        best, name_score, lexical = self._lexical_cache[cache_key]
        records = self._ticker.get(str(query["ticker"]), {}).get(owner, [])
        missing = not records
        gap, year_overlap = 10958, 0
        near, agreement, conflict = 0, 0, 0
        selected_evidence = []
        if records:
            day = pd.Timestamp(query["date"]).toordinal()
            gaps = [int(np.min(np.abs(r["_points"] - day))) if r["clock"] == "snapshot_points" else
                    gap_days(query["date"], r["start"], r["end"]) for r in records]
            gap = min(gaps)
            near = int(gap <= 365)
            year_overlap = int(any(r["clock"] == "report_year" and g == 0 for r, g in zip(records, gaps)))
            known = [r for r, g in zip(records, gaps) if r["venue"] and g == gap]
            qv = venue(query.get("market", ""))
            agreement = int(bool(qv and any(venue(r["venue"]) == qv for r in known)))
            conflict = int(bool(qv and known and not agreement))
            selected_evidence = [r["evidence"] for r, g in zip(records, gaps) if g == gap][:3]
        observations = sum(len(r["dates"]) if r["clock"] == "snapshot_points" else 1 for r in records)
        context = [int(bool(records)), math.log1p(min(gap, 10958) / 365.25), int(missing), near,
                   year_overlap, agreement, conflict, math.log1p(min(observations, 1000)),
                   int(best["role"] == "former"), name_score]
        values = lexical + context
        return {"features": values, "candidate_cik": owner, "candidate_name": best["name"],
                "name_similarity": name_score, "temporal_proximity": math.exp(-min(gap, 10958) / 730.5) if records else 0.,
                "ticker_attested": bool(records), "nearest_ticker_gap_days": None if missing else gap,
                "venue_match": bool(agreement), "venue_conflict": bool(conflict),
                "evidence": sorted(set([best["evidence"]] + selected_evidence)),
                "candidate_kind": "ticker_and_registry" if records else "registry_name_hypothesis"}


def feature_matrix(pairs):
    values = np.asarray(pairs.features.tolist(), dtype=float)
    if values.shape != (len(pairs), len(FEATURES)) or not np.isfinite(values).all():
        raise ValueError("Invalid contextual feature matrix")
    return values


def fit(pairs):
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler

    x = feature_matrix(pairs)
    y = pairs.label.to_numpy(int)
    if set(y) != {0, 1}:
        raise ValueError("Need both source-matching and nonmatching candidates")
    # Each real query contributes total weight one, irrespective of candidate count.
    weights = 1 / pairs.groupby("query_id").query_id.transform("size").to_numpy()
    scaler = StandardScaler().fit(x, sample_weight=weights)
    model = LogisticRegression(C=1., solver="lbfgs", max_iter=3000, random_state=0)
    model.fit(scaler.transform(x), y, sample_weight=weights)
    if max(model.n_iter_) >= model.max_iter:
        raise ValueError("Contextual fit did not converge")
    result = {"version": "contextual_source_assignment_v1", "features": FEATURES, "C": 1.,
              "mean": scaler.mean_.tolist(), "scale": scaler.scale_.tolist(),
              "coef": model.coef_[0].tolist(), "intercept": float(model.intercept_[0]),
              "interpretation": "uncalibrated candidate-association score, not legal-identity probability"}
    error = float(np.max(np.abs(predict(result, pairs) - model.predict_proba(scaler.transform(x))[:, 1])))
    if error > 1e-12:
        raise ValueError("Portable contextual model differs")
    return result, error


def predict(model, pairs):
    if model["features"] != FEATURES:
        raise ValueError("Wrong contextual feature schema")
    z = (feature_matrix(pairs) - np.asarray(model["mean"])) / np.asarray(model["scale"])
    logits = z @ np.asarray(model["coef"]) + model["intercept"]
    return np.exp(-np.logaddexp(0, -logits))


def rule_scores(pairs, time_weight):
    """Strong transparent name/date/venue comparator, same candidate sets."""
    return ((1 - time_weight) * pairs.name_similarity.to_numpy() +
            time_weight * pairs.temporal_proximity.to_numpy() +
            .025 * pairs.venue_match.to_numpy(float) - .025 * pairs.venue_conflict.to_numpy(float))


def ranked_queries(queries, pairs, scores):
    """All queries survive, including empty/incorrect candidate sets."""
    pairs = pairs.copy()
    pairs["score"] = scores
    grouped = {key: value for key, value in pairs.groupby("query_id", sort=False)}
    rows = []
    for query in queries.to_dict("records"):
        group = grouped.get(query["query_id"])
        base = {"query_id": query["query_id"], "group": query["group"], "split": query["split"],
                "ticker": query["ticker"], "date": query["date"], "name": query["name"],
                "market": query["market"], "reference_cik": query.get("reference_cik", "")}
        if group is None or group.empty:
            rows.append({**base, "proposed_cik": "", "proposed_issuer": "", "candidate_count": 0,
                         "candidate_coverage": False, "top1_agreement": False, "reference_rank": 0,
                         "score": 0., "margin": 0., "evidence": [], "candidate_kind": "none",
                         "nearest_ticker_gap_days": None,
                         "review_reason": "no_independent_candidate"})
            continue
        group = group.sort_values(["score", "candidate_cik"], ascending=[False, True], kind="stable")
        top = group.iloc[0]
        correct = np.flatnonzero(group.candidate_cik.to_numpy() == str(query.get("reference_cik", "")))
        rows.append({**base, "proposed_cik": top.candidate_cik, "proposed_issuer": top.candidate_name,
                     "candidate_count": len(group), "candidate_coverage": bool(len(correct)),
                     "top1_agreement": bool(len(correct) and correct[0] == 0),
                     "reference_rank": int(correct[0] + 1) if len(correct) else 0,
                     "score": float(top.score), "margin": float(top.score - group.iloc[1].score) if len(group) > 1 else float(top.score),
                     "evidence": list(top.evidence), "candidate_kind": top.candidate_kind,
                     "nearest_ticker_gap_days": top.nearest_ticker_gap_days,
                     "review_reason": "registry_name_only" if not top.ticker_attested else
                                      "venue_conflict" if top.venue_conflict else "score_or_margin"})
    return pd.DataFrame(rows)


def select_policy(ranked):
    """Finite development-only score/margin grid; empirical source agreement."""
    eligible = []
    for score in np.arange(0, 1.0001, .05):
        for margin in [0., .05, .1, .2, .3, .5]:
            accepted = ((ranked.candidate_count > 0) & ranked.score.ge(score) & ranked.margin.ge(margin)
                        & ranked.candidate_kind.eq("ticker_and_registry"))
            part = ranked[accepted]
            if len(part) >= 50 and part.group.nunique() >= 25 and part.top1_agreement.mean() >= .99:
                eligible.append((int(accepted.sum()), -float(score), -margin, float(score), margin))
    if not eligible:
        return {"accept_none": True, "reason": "No development setting met min50queries/25groups/99%sourceagreement"}
    _, _, _, score, margin = max(eligible)
    return {"accept_none": False, "min_score": score, "min_margin": margin,
            "criterion": "empirical development agreement only, no population guarantee"}


def accepted_mask(ranked, policy):
    if policy["accept_none"]:
        return np.zeros(len(ranked), dtype=bool)
    return ((ranked.candidate_count > 0) & ranked.score.ge(policy["min_score"]) & ranked.margin.ge(policy["min_margin"])
            & ranked.candidate_kind.eq("ticker_and_registry")).to_numpy()


def metrics(ranked, policy):
    assigned = ranked.candidate_count.gt(0)
    errors = assigned & ~ranked.top1_agreement
    accepted = accepted_mask(ranked, policy)
    queue = ranked.loc[assigned].sort_values(["score", "margin", "query_id"], kind="stable").head(20)
    found = int((~queue.top1_agreement).sum())
    return {"all_queries": len(ranked), "target_groups": int(ranked.group.nunique()),
            "candidate_coverage": float(ranked.candidate_coverage.mean()),
            "top1_source_agreement": float(ranked.top1_agreement.mean()),
            "correct": int(ranked.top1_agreement.sum()), "wrong_assignments": int(errors.sum()),
            "unassigned": int((~assigned).sum()),
            "MRR": float(np.mean(np.where(ranked.reference_rank.gt(0), 1 / ranked.reference_rank.clip(lower=1), 0))),
            "top3_source_agreement": float((ranked.reference_rank.gt(0) & ranked.reference_rank.le(3)).mean()),
            "conditional_top1_if_reference_available": float(ranked.loc[ranked.candidate_coverage, "top1_agreement"].mean()) if ranked.candidate_coverage.any() else None,
            "auto_accept": int(accepted.sum()), "auto_accept_coverage": float(np.mean(accepted)),
            "accepted_source_disagreements": int((accepted & ~ranked.top1_agreement.to_numpy()).sum()),
            "accepted_source_agreement": float(ranked.loc[accepted, "top1_agreement"].mean()) if np.any(accepted) else None,
            "review": int((~accepted).sum()), "reviewed_assigned_budget": len(queue),
            "source_mismatches_in_top20_assigned_reviews": found,
            "source_mismatch_recall_at20": found / int(errors.sum()) if errors.any() else None,
            "random_review_expected_mismatches_at20": float(len(queue) * errors.sum() / assigned.sum()) if assigned.any() else None}
