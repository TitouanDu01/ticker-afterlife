"""Correct one reviewed feature before fitting, reusing a bound preparation cache.

The score-blind candidate roster, queries, labels, split and sources are unchanged.
The original complete preparation is preserved. Only actual-observation count
replaces grouped-record count in the feature matrix, with a new pre-fit freeze.
"""
from __future__ import annotations

import json
from pathlib import Path
import shutil

import numpy as np
import pandas as pd

import evaluate_contextual_pilot as exp

ROOT, OUT = exp.ROOT, exp.OUT
OLD = ROOT / "data/experiments/contextual_issuer_prefit_superseded_20261115"


def main():
    if OUT.exists(): raise RuntimeError("Refuse to replace a registered experiment")
    if list(OLD.glob("*started.json")) or (OLD / "model.json").exists(): raise RuntimeError("Cache has already been fitted/scored")
    frozen = json.loads((OLD / "freeze.json").read_text())
    for category in ["sources", "preserved"]:
        for path, expected in frozen[category].items():
            if exp.sha(ROOT / path) != expected: raise RuntimeError("Changed pre-fit input: " + path)
    for path, expected in frozen["artifacts"].items():
        if exp.sha(OLD / Path(path).name) != expected: raise RuntimeError("Changed preparation cache: " + path)
    # Verify archived executed versions, rather than misrepresenting later edits.
    for name in ["research_contextual.py", "evaluate_contextual_pilot.py", "test_contextual_pilot.py"]:
        original = [v for k, v in frozen["code"].items() if Path(k).name == name]
        if len(original) != 1 or exp.sha(OLD / "executed_code" / name) != original[0]:
            raise RuntimeError("Executed pre-fit code is not preserved")
    claims = pd.read_parquet(OLD / "catalog_claims.parquet")
    counts = {}
    for record in claims.to_dict("records"):
        key = (record["ticker"], record["cik"])
        counts[key] = counts.get(key, 0) + (len(record["dates"]) if record["clock"] == "snapshot_points" else 1)
    query = pd.read_parquet(OLD / "queries.parquet")
    tickers = query.set_index("query_id").ticker.to_dict()
    pairs = pd.read_parquet(OLD / "candidate_pairs.parquet")
    old_matrix = np.array(pairs.features.tolist(), dtype=float)
    matrix = old_matrix.copy()
    index = exp.rc.FEATURES.index("log_ticker_observations")
    matrix[:, index] = [np.log1p(min(counts.get((tickers[q], owner), 0), 1000))
                        for q, owner in zip(pairs.query_id, pairs.candidate_cik)]
    unchanged = [i for i in range(matrix.shape[1]) if i != index]
    if not np.array_equal(matrix[:, unchanged], old_matrix[:, unchanged]): raise RuntimeError("Unexpected feature modification")
    pairs["features"] = list(matrix)
    OUT.mkdir(parents=True)
    for name in ["catalog_aliases.parquet", "catalog_claims.parquet", "catalog_groups.parquet", "queries.parquet", "exclusions.json", "cohort_counts.json"]:
        shutil.copyfile(OLD / name, OUT / name)
    pairs.to_parquet(OUT / "candidate_pairs.parquet", index=False)
    exp.write(OUT / "protocol.json", exp.PROTOCOL)
    exp.write(OUT / "prefit_cache_correction.json", {
        "at": exp.now(), "old_preparation_freeze_sha256": exp.sha(OLD / "freeze.json"),
        "old_preparation": OLD.relative_to(ROOT).as_posix(), "real_fits_before_correction": 0,
        "real_model_scores_before_correction": 0, "unchanged_candidate_roster_labels_queries_splits": True,
        "changed_feature": "log_ticker_observations", "changed_pair_values": int(np.sum(matrix[:, index] != old_matrix[:, index])),
        "correction": "Count actual SEC snapshot dates plus one per report-year claim, rather than number of grouped records.",
        "metadata_changes": ["Freeze symbols.py and this cache-repair recipe", "Name-and-venue baseline and fixed assigned-case audit queue wording"]})
    if exp.hashes(exp.source_paths()) != frozen["sources"]: raise RuntimeError("Source changed during correction")
    exp.write(OUT / "freeze.json", {"at": exp.now(), "real_fits": 0, "real_predictions": 0,
        "sources": frozen["sources"], "preserved": frozen["preserved"], "code": exp.hashes([ROOT / p for p in exp.CODE]),
        "artifacts": exp.hashes(list(OUT.iterdir())), "environment": frozen["environment"]})
    exp.verify_freeze()
    print(json.dumps({"phase": "prefit_cache_correction", "fits": 0, "predictions": 0,
                      "changed_pair_values": int(np.sum(matrix[:, index] != old_matrix[:, index])),
                      "counts": json.loads((OUT / "cohort_counts.json").read_text())}))


if __name__ == "__main__": main()
