"""Separate, fixed retrospective roster-reassignment experiment.

python scripts/evaluate_reassignment_pilot.py --phase prepare
python scripts/evaluate_reassignment_pilot.py --phase fit
python scripts/evaluate_reassignment_pilot.py --phase replay

prepare freezes source/code/cohort hashes before any fit; fit is once-only;
replay verifies saved predictions/arithmetic without fitting or rescoring.
"""
from __future__ import annotations

import argparse
import json
import math
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from ticker_afterlife import research_reassignment as rr

OUT = ROOT / "data/experiments/reassignment_pilot_v1"
CODE = ["src/ticker_afterlife/research_reassignment.py", "scripts/evaluate_reassignment_pilot.py",
        "tests/test_reassignment_pilot.py"]
PROTOCOL = {
    "version": 1,
    "target": "First observed roster return has a different native CIK within eight quarterly steps after first absence",
    "not_targets": ["verified unrelated-company ticker reuse", "exchange symbol release", "bankruptcy", "exact action date"],
    "source": "Cached Massive date-specific active US stocks roster; retrospectively maintained, not archived knowledge-at-time",
    "scope_at_last_presence": {"venues": sorted(rr.VENUES), "types": sorted(rr.STOCK_TYPES), "symbol": "[A-Z]{1,5}"},
    "presence": "ALL raw roster types; one landmark at first absent quarter OF EACH vacancy spell after prior known scoped CIK; repeated episodes retained within one component. Leading empty files excluded; internal empty/truncated/gapped files rejected.",
    "endpoint": {"different_CIK": 1, "same_CIK_first_return": "terminal competing event",
                 "blank_CIK_first_return": "unresolved/censor BEFORE interval, never negative",
                 "no_return_eight_steps": 0, "short_followup": "right-censored, never negative"},
    "features": rr.FEATURES + [f"quarter_{q}" for q in range(1, 9)],
    "feature_time": "Landmark prefix only, metadata from last actual raw observation. Quarter index describes forecast horizon.",
    "split_windows": {"train": [2004, 2012], "validation": [2015, 2017], "test": [2020, 2023]},
    "outcome_cutoffs": {"train": "2014-12-31", "validation": "2019-12-31", "test": "2025-12-31"},
    "split_guard": "Whole full-series native CIK/ticker components; later windows exclude components reserved in earlier windows, all candidate rows including unresolved. Future graph for partition only, never predictors. No ultimate-parent independence claim.",
    "reviewed_exclusions": "S/HTZ/HTZGQ/GOOG/GOOGL/GORO plus eight previously adjudicated diagnostic symbols and16CIKs; full linked components excluded.",
    "learner": {"type": "StandardScaler + multinomial LogisticRegression", "C": 1., "solver": "lbfgs", "max_iter": 3000,
                "seed": 0, "class_weight": None, "resampling": None, "fit_data": "train risk intervals only"},
    "baselines": ["train quarterly three-state hazards, Jeffreys0.5 smoothing", "same quarterly hazards by symbol length1–3 versus4–5"],
    "forecast": "F_diff(q)=sum_k<=q S(k-1)*h_diff(k); S(k)=S(k-1)*h_none(k). Same-CIK return remains competing, never censor it.",
    "evaluation": "Same known-label rows for all models at quarters1/2/4/8; report excluded unknown/right-censored coverage. Complete-case metrics do not establish population calibration.",
    "primary_metrics": ["24-month average precision", "24-month Brier score"],
    "success": "Both AP greater and Brier lower than fixed length-stratified baseline on final test; descriptive, no significance or adoption claim",
    "validation_role": "Drift diagnostics only; no tuning/selection/retraining. Exactly one fixed model fit and one final prediction batch.",
    "uncertainty": "500 paired component bootstrap resamples seed0 of saved final24month scores; descriptive intervals, no refitting",
    "prior_experiments": "Earlier name-match labels/models/finals unchanged; this is a distinct endpoint with conservative reviewed-component exclusions.",
}


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True, allow_nan=False), encoding="utf-8")


def now():
    return datetime.now(timezone.utc).isoformat()


def hashes(paths):
    return {str(p.relative_to(ROOT)).replace("\\", "/"): rr.digest(p) for p in sorted(paths) if p.is_file()}


def preserved():
    paths = list((ROOT / "data/release").glob("*"))
    for folder in ["round4_unseen", "round4_remediation", "round5_precision"]:
        paths += list((ROOT / "data/experiments" / folder).rglob("*.json"))
        paths += list((ROOT / "data/experiments" / folder).rglob("*.csv"))
    return hashes(paths)


def prepare():
    if OUT.exists():
        raise RuntimeError("Experiment directory already exists; refuse to replace freeze")
    snapshots, source_audit = rr.read_snapshots(ROOT / "data/raw/massive_hist")
    components = rr.component_map(snapshots)
    packet = ROOT / "data/reference/proposals/2026-11-14_round2_reuse/adjudication_packet.json"
    cases = json.loads(packet.read_text(encoding="utf-8"))["cases"]
    excluded = ["S", "HTZ", "HTZGQ", "GOOG", "GOOGL", "GORO"]
    for case in cases:
        excluded += [case["ticker"], "C:" + case["old_cik"], "C:" + case["new_cik"]]
    episodes = rr.assign_splits(rr.build_episodes(snapshots), components, excluded)
    selected = episodes.loc[episodes.split.isin(["train", "validation", "test"])]
    for name in ["train", "validation", "test"]:
        subset = selected.loc[selected.split.eq(name)]
        if subset.empty:
            raise RuntimeError("Empty split")
        last_maturity = snapshots[int(subset.origin_index.max()) + 8][0]
        if last_maturity > PROTOCOL["outcome_cutoffs"][name]:
            raise RuntimeError("Insufficient split outcome maturity")
    groups = {s: set(selected.loc[selected.split.eq(s), "component"]) for s in ["train", "validation", "test"]}
    if groups["train"] & groups["validation"] or groups["train"] & groups["test"] or groups["validation"] & groups["test"]:
        raise RuntimeError("Component leakage")
    if selected.loc[selected.split.eq("train") & selected.status.eq("different_cik")].shape[0] < 30:
        raise RuntimeError("Insufficient train events")
    if any(selected.loc[selected.split.eq(s) & selected.status.eq("different_cik")].shape[0] < 10 for s in ["validation", "test"]):
        raise RuntimeError("Insufficient evaluation events")
    OUT.mkdir(parents=True)
    write_json(OUT / "protocol.json", PROTOCOL)
    write_json(OUT / "source_audit.json", source_audit)
    write_json(OUT / "reviewed_exclusions.json", sorted(set(excluded)))
    episodes.to_csv(OUT / "episodes.csv", index=False)
    train_rows = rr.risk_rows(selected.loc[selected.split.eq("train")], snapshots, PROTOCOL["outcome_cutoffs"]["train"])
    train_rows.to_csv(OUT / "train_risk_rows.csv", index=False)
    counts = {s: {"episodes": len(selected.loc[selected.split.eq(s)]), "components": len(groups[s]),
                   "statuses": selected.loc[selected.split.eq(s), "status"].value_counts().to_dict()}
              for s in ["train", "validation", "test"]}
    write_json(OUT / "cohort_counts.json", counts)
    write_json(OUT / "freeze.json", {
        "prepared_at": now(), "real_cohort_fits_at_freeze": 0, "real_cohort_predictions_at_freeze": 0,
        "inputs": hashes(list((ROOT / "data/raw/massive_hist").glob("*.parquet")) + [packet]),
        "code": hashes([ROOT / p for p in CODE]), "artifacts": hashes(list(OUT.iterdir())),
        "preserved_prior_release": preserved(),
        "environment": {"python": platform.python_version(), "pandas": pd.__version__, "numpy": np.__version__},
    })
    print(json.dumps({"phase": "prepare", "counts": counts, "train_intervals": len(train_rows)}))


def check_freeze():
    frozen = json.loads((OUT / "freeze.json").read_text(encoding="utf-8"))
    for group in ["inputs", "code", "artifacts", "preserved_prior_release"]:
        for path, expected in frozen[group].items():
            if rr.digest(ROOT / path) != expected:
                raise RuntimeError("Frozen " + group + " changed: " + path)
    if json.loads((OUT / "protocol.json").read_text()) != PROTOCOL:
        raise RuntimeError("Protocol changed")
    return frozen


def metrics(y, p):
    y, p = np.asarray(y, int), np.asarray(p, float)
    result = {"n": len(y), "events": int(y.sum()), "prevalence": float(y.mean()),
              "mean_prediction": float(p.mean()), "brier": float(brier_score_loss(y, p)),
              "average_precision": float(average_precision_score(y, p)),
              "roc_auc": float(roc_auc_score(y, p)) if len(set(y)) == 2 else None}
    # Fractionally include ties at the top-decile boundary; constant scores
    # receive exactly random-review performance instead of an arbitrary order.
    budget = max(1, math.ceil(.1 * len(y)))
    boundary = np.sort(p)[-budget]
    above, tied = p > boundary, p == boundary
    caught = float(y[above].sum() + y[tied].sum() * (budget - above.sum()) / tied.sum())
    result.update({"top_decile_budget": budget, "top_decile_precision": caught / budget,
                   "top_decile_recall": caught / y.sum() if y.sum() else None})
    return result


def summarize(predictions):
    summary = {"splits": {}}
    for split in ["validation", "test"]:
        summary["splits"][split] = {}
        for horizon in [1, 2, 4, 8]:
            part = predictions.loc[predictions.split.eq(split) & predictions.horizon.eq(horizon)]
            known = part.label.notna()
            item = {"all_origins": len(part), "known": int(known.sum()), "unresolved": int((~known).sum()),
                    "coverage": float(known.mean()), "models": {}}
            part = part.loc[known]
            for name in ["pooled_baseline", "length_baseline", "logistic_hazard"]:
                item["models"][name] = metrics(part.label, part[name])
            summary["splits"][split][str(horizon)] = item
    final = predictions.loc[predictions.split.eq("test") & predictions.horizon.eq(8) & predictions.label.notna()].copy()
    y = final.label.to_numpy(int)
    p, b = final.logistic_hazard.to_numpy(), final.length_baseline.to_numpy()
    summary["success"] = bool(average_precision_score(y, p) > average_precision_score(y, b) and
                              brier_score_loss(y, p) < brier_score_loss(y, b))
    # Resample entire components, including all episodes belonging to a component.
    units = [np.flatnonzero(final.component.to_numpy() == c) for c in sorted(set(final.component))]
    rng = np.random.default_rng(0)
    deltas = []
    for _ in range(500):
        idx = np.concatenate([units[i] for i in rng.integers(0, len(units), len(units))])
        if len(set(y[idx])) < 2:
            continue
        deltas.append([average_precision_score(y[idx], p[idx]) - average_precision_score(y[idx], b[idx]),
                       brier_score_loss(y[idx], p[idx]) - brier_score_loss(y[idx], b[idx])])
    summary["paired_component_bootstrap"] = {"resamples": len(deltas), "seed": 0,
        "AP_difference_95pct": np.quantile(np.asarray(deltas)[:, 0], [.025, .975]).tolist(),
        "Brier_difference_95pct": np.quantile(np.asarray(deltas)[:, 1], [.025, .975]).tolist()}
    return summary


def fit():
    check_freeze()
    if (OUT / "fit_started.json").exists():
        raise RuntimeError("Once-only fit already started; use saved replay")
    write_json(OUT / "fit_started.json", {"at": now(), "freeze_sha256": rr.digest(OUT / "freeze.json")})
    episodes = pd.read_csv(OUT / "episodes.csv", keep_default_na=False)
    train = pd.read_csv(OUT / "train_risk_rows.csv")
    model, parity = rr.fit_hazard(train)
    write_json(OUT / "model.json", model)
    baselines = {"pooled": rr.baseline_hazards(train).tolist(),
                 "short": rr.baseline_hazards(train, True).tolist(),
                 "long": rr.baseline_hazards(train, False).tolist()}
    write_json(OUT / "baselines.json", baselines)
    write_json(OUT / "model_frozen.json", {"at": now(), "model_sha256": rr.digest(OUT / "model.json"),
        "baselines_sha256": rr.digest(OUT / "baselines.json"), "portable_parity_max_abs_error": parity,
        "fit_intervals": len(train), "fit_calls": 1, "no_validation_selection": True})
    predictions = []
    for ep in episodes.loc[episodes.split.isin(["validation", "test"])].to_dict("records"):
        rows = pd.DataFrame([{**{k: ep[k] for k in rr.FEATURES}, "step": q} for q in range(1, 9)])
        hazard = rr.predict_hazard(model, rows)
        curves = {"logistic_hazard": rr.cumulative_incidence(hazard),
                  "pooled_baseline": rr.cumulative_incidence(np.array(baselines["pooled"])),
                  "length_baseline": rr.cumulative_incidence(np.array(baselines["short" if ep["symbol_length"] <= 3 else "long"]))}
        for q in [1, 2, 4, 8]:
            predictions.append({"episode_id": ep["episode_id"], "ticker": ep["ticker"], "component": ep["component"],
                "origin": ep["origin"], "split": ep["split"], "horizon": q, "label": rr.known_label(ep, q),
                "status": ep["status"], **{name: curve[q - 1] for name, curve in curves.items()}})
    frame = pd.DataFrame(predictions)
    frame.to_csv(OUT / "saved_predictions.csv", index=False)
    summary = summarize(frame)
    summary["portable_parity_max_abs_error"] = parity
    write_json(OUT / "summary.json", summary)
    check_freeze()
    write_json(OUT / "completed.json", {"at": now(), "scores_computed_once": True,
        "saved": hashes([OUT / p for p in ["model.json", "baselines.json", "model_frozen.json", "saved_predictions.csv", "summary.json", "fit_started.json"]]),
        "prior_release_unchanged": True})
    print(json.dumps({"phase": "fit", "success": summary["success"], "test24": summary["splits"]["test"]["8"]}))


def replay():
    check_freeze()
    completed = json.loads((OUT / "completed.json").read_text())
    for path, expected in completed["saved"].items():
        if rr.digest(ROOT / path) != expected:
            raise RuntimeError("Saved experiment changed: " + path)
    saved = json.loads((OUT / "summary.json").read_text())
    computed = summarize(pd.read_csv(OUT / "saved_predictions.csv"))
    saved.pop("portable_parity_max_abs_error")
    if saved != computed:
        # CSV round trip may change last floating point bits.
        def equal(a, b):
            if isinstance(a, dict): return a.keys() == b.keys() and all(equal(a[k], b[k]) for k in a)
            if isinstance(a, list): return len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
            if isinstance(a, float): return math.isclose(a, b, rel_tol=1e-10, abs_tol=1e-12)
            return a == b
        if not equal(saved, computed):
            raise RuntimeError("Saved metrics arithmetic mismatch")
    print(json.dumps({"phase": "replay", "verified": True, "fits": 0, "model_scores": 0,
                      "prior_release_unchanged": True, "success": computed["success"]}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=["prepare", "fit", "replay"], required=True)
    {"prepare": prepare, "fit": fit, "replay": replay}[parser.parse_args().phase]()
