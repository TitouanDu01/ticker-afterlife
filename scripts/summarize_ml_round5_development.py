"""Descriptive report derivative of the frozen validation grid; never selects.

No fits, new model predictions, test files, keys or threshold revisions occur.
The controller's registered outputs are read-only. These outputs are separate.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "data/experiments/round5_precision"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    freeze = json.loads((STAGE / "candidate_freeze.json").read_text())
    names = ("validation_grid.csv", "chosen_candidate_decision.json")
    if any(sha(STAGE / name) != freeze["files"][name] for name in names):
        raise ValueError("Frozen validation grid or decision changed")
    decision = json.loads((STAGE / "chosen_candidate_decision.json").read_text())
    grid = pd.read_csv(STAGE / "validation_grid.csv")
    if len(grid) != 273 or set(grid.method) != {"lr", "gb", "et"}:
        raise ValueError("Not the registered three-learner/91-threshold validation grid")
    floor = decision["validation_recall_floor"]
    baseline = decision["baseline_validation"]
    summaries = []
    for learner, part in grid.groupby("method", sort=False):
        columns = ["method", "threshold", "fp", "fn", "recall", "precision", "f1"]
        at_half = part[part.threshold.eq(.5)][columns].iloc[0].to_dict()
        floor_rows = part[part.tp.ge(decision["validation_minimum_true_positives"])].sort_values(["fp", "recall", "threshold"], ascending=[True, False, False])
        fewer_fp = part[part.fp.lt(baseline["fp"])].sort_values(["recall", "fp", "threshold"], ascending=[False, True, False])
        summaries.append({"learner": learner, "at_half": at_half,
                          "minimum_fp_at_recall_floor": floor_rows[columns].iloc[0].to_dict() if len(floor_rows) else None,
                          "maximum_recall_below_baseline_fp": fewer_fp[columns].iloc[0].to_dict() if len(fewer_fp) else None})
    value = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "role": "Post-selection descriptive arithmetic only; not a new selection or test assessment",
             "validation_grid_sha256": sha(STAGE / "validation_grid.csv"),
             "decision_sha256": sha(STAGE / "chosen_candidate_decision.json"),
             "points": 273, "eligible_points": int(grid.eligible.sum()), "baseline_fp": baseline["fp"],
             "baseline_recall": baseline["recall"], "recall_floor": floor, "learners": summaries,
             "limits": "Only this fixed family/grid and constructed weak validation sample; not proof that every method or name feature is incapable"}
    (STAGE / "development_frontier_diagnostic.json").write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(value, indent=2))


if __name__ == "__main__":
    main()
