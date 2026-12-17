"""Annotate a financial CSV with the frozen contextual research prototype.

Input columns: ticker,date,name,market. Example:
python scripts/audit_company_links.py --input my_stocks.csv --output reviewed.csv

This prototype uses its restricted independent SEC catalogue. A source-supported
match is not verified security identity or permission to run an unreviewed backtest.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife import research_contextual as rc


def audit(frame, registry, model, policy):
    required = {"ticker", "date", "name", "market"}
    if not required <= set(frame):
        raise ValueError("The CSV needs ticker, date, name and market columns")
    work = frame.copy().fillna("")
    if work.empty:
        for column in ["proposed_cik", "proposed_issuer", "review_status", "review_reason", "candidate_count",
                       "ranking_score", "runner_up_margin", "candidate_kind", "nearest_ticker_gap_days", "evidence"]:
            work[column] = pd.Series(dtype=str)
        return work
    if pd.to_datetime(work.date, errors="coerce").isna().any():
        raise ValueError("Every input date must be a valid calendar date")
    queries, pairs = [], []
    for number, row in enumerate(work.to_dict("records")):
        fields = {key: str(row[key]) for key in required}
        fields["date"] = pd.Timestamp(fields["date"]).strftime("%Y-%m-%d")
        key = f"input_{number:08d}"
        queries.append({**fields, "query_id": key, "group": key, "split": "user_input"})
        for owner in registry.candidates(fields):
            pairs.append({"query_id": key, **registry.evidence_features(fields, owner)})
    queries = pd.DataFrame(queries)
    if pairs:
        pair_frame = pd.DataFrame(pairs)
        ranked = rc.ranked_queries(queries, pair_frame, rc.predict(model, pair_frame))
    else:
        pair_frame = pd.DataFrame(columns=["query_id"])
        ranked = rc.ranked_queries(queries, pair_frame, np.array([]))
    accepted = rc.accepted_mask(ranked, policy)
    ranked["review_status"] = np.where(accepted, "SOURCE_SUPPORTED", "REVIEW")
    ranked = ranked.rename(columns={"score": "ranking_score", "margin": "runner_up_margin"})
    ranked["evidence"] = ranked.evidence.map(json.dumps)
    for column in ["proposed_cik", "proposed_issuer", "review_status", "review_reason", "candidate_count",
                   "ranking_score", "runner_up_margin", "candidate_kind", "nearest_ticker_gap_days", "evidence"]:
        work[column] = ranked[column].to_numpy()
    return work


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--experiment", type=Path, default=ROOT / "data/experiments/contextual_issuer_pilot_v1")
    args = parser.parse_args()
    if args.input.resolve() == args.output.resolve():
        raise ValueError("Use a separate output file to preserve the original CSV")
    stage = args.experiment
    completed = json.loads((stage / "completed.json").read_text())
    decision = json.loads((stage / "decision.json").read_text())
    model = json.loads((stage / "model.json").read_text())
    freeze = json.loads((stage / "freeze.json").read_text())
    for filename in ["model.json", "decision.json", "catalog_aliases.parquet", "catalog_claims.parquet"]:
        book = completed["saved"] if filename in {"model.json", "decision.json"} else freeze["artifacts"]
        expected = [value for path, value in book.items() if Path(path).name == filename]
        if len(expected) != 1 or hashlib.sha256((stage / filename).read_bytes()).hexdigest() != expected[0]:
            raise ValueError("Prototype artifact changed: " + filename)
    registry = rc.Registry(pd.read_parquet(stage / "catalog_aliases.parquet"), pd.read_parquet(stage / "catalog_claims.parquet"))
    result = audit(pd.read_csv(args.input, dtype=str, keep_default_na=False), registry, model, decision["policies"]["contextual_ML"])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(args.output, index=False)
    print(json.dumps({"rows": len(result), "review": int(result.review_status.eq("REVIEW").sum()), "output": str(args.output)}))
