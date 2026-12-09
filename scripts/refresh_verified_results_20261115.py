"""Refresh current release results using saved ML outcomes; never refit models."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
import shutil
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
import evaluate


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    stage = ROOT / "data/validation/verified_sec_integration_20261115"
    if not (stage / "promoted.json").exists():
        raise RuntimeError("Integrate the checked candidate before refreshing release reports")
    old = stage / "prior_reports"
    old.mkdir(exist_ok=True)
    for name in ("RESULTS.md", "STATUS.md", "AUDIT.md"):
        target = old / name
        if not target.exists():
            shutil.copy2(ROOT / "docs" / name, target)
    identity = pd.read_parquet(ROOT / "data/release/identity.parquet")
    tickers = pd.read_parquet(ROOT / "data/release/tickers.parquet")
    prepared = read(stage / "prepared.json")
    quality = read(ROOT / "data/release/quality_report.json")
    gold = evaluate.gold()
    gold.to_csv(stage / "current_gold_smoke_checks.csv", index=False)
    v1 = read(ROOT / "data/experiments/contextual_issuer_pilot_v1/summary.json")
    lines = ["# Current results", "", "Generated: " + datetime.now(timezone.utc).isoformat(), "",
             "The release is a retrospective issuer-link reconstruction with explicit source clocks and uncertain boundaries. "
             "It is not complete US market history, an investor-time database or independently verified security truth.", "",
             "## Verified source integration", "",
             f"All 542 raw-symbol leads were reviewed. After canonical spelling normalization, 530 were already known. "
             f"The verified transfer admits {prepared['accepted_current_rows']} current associations: "
             f"{prepared['accepted_by_profile']} profile-confirmed and {prepared['accepted_by_primary_adjudication']} separately primary-adjudicated. "
             f"{prepared['quarantined_rows']} remain quarantined. The seven actual new symbols comprise three common-share names, "
             "two warrants, one right and one preferred security; they are not seven new common-stock firms.", "",
             f"Nine attributed filing-date symbol observations extend the evidence for these additions. "
             "First filed observation, current directory observation, scheduled action and first executed trade remain different dates. "
             "Facebook's IPO proxy was corrected from 17 May to 18 May 2012 using the issuer's annual report.", "",
             "[Integration audit and graph](VERIFIED_SEC_INTEGRATION_20261115.md). "
             "[What the historical database actually contains](HISTORICAL_COVERAGE_EXPLAINED.md).", "",
             "| Current release measure | Count |", "| --- | ---: |",
             f"| Ticker × issuer periods | {len(identity):,} |", f"| Distinct canonical symbols | {len(tickers):,} |",
             f"| NYSE/Nasdaq stock-labelled periods | {int(identity.scope.eq('nyse_nasdaq_stock').sum()):,} |",
             f"| Internal audit errors | {quality['errors']:,} |", f"| Warning occurrences | {quality['warnings']:,} |", "",
             "Scope relies partly on vendor labels/name rules; it is not a certified operating-company census. "
             "Passing invariants does not certify historical accuracy.", "",
             f"## Existing documentary smoke checks: {int(gold.correct.sum())}/{len(gold)}", "",
             "Previously inspected selected cases are regression checks, not new held-out ML data or population accuracy.", "",
             gold.to_markdown(index=False), "", "## Machine learning", "",
             "The original contextual experiment is preserved: 238/293 source agreements for ML versus 233/293 for its registered fuzzy rule; "
             "both 20-case queues found 20 source disagreements. It is not rescored or used to tune a new model. "
             "[Original contextual report](CONTEXTUAL_ISSUER_ML_PILOT.md).", ""]
    v2 = ROOT / "data/experiments/contextual_issuer_pilot_v2"
    if (v2 / "completed.json").exists():
        summary = read(v2 / "summary.json")
        results = summary["metrics"]
        lines += ["### New external-exchange test", "",
                  "The old eligible NYSE/Nasdaq target pool was exhausted. A prospectively registered NYSE American/AMEX "
                  "study therefore uses fresh target families, richer SEC-only retrieval, stronger full-name rules and an explicit unknown-candidate hypothesis. "
                  "Four fixed learners were compared on development data; the final test was scored once. "
                  "The two cohorts' percentages are not a measured before/after improvement.", "",
                  "| Method | Correct issuer / all | Source agreement | Wrong assignments | Abstentions | Source-supported | False supported |",
                  "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
        for name, metric in results.items():
            lines.append(f"| {name} | {metric['correct_issuer_assignments']}/{metric['all_queries']} | "
                         f"{metric['top1_source_agreement']:.2%} | {metric['wrong_assigned']} | {metric['unassigned']} | "
                         f"{metric['auto_accept']} | {metric['false_accepted_source_links']} |")
        lines += ["", "NULL is an abstention and never counts as an issuer-correct prediction. "
                  "Publisher-native CIK agreement is not independent legal/security truth, and scores are uncalibrated. "
                  "[Full frozen protocol, limits and graph](../data/experiments/contextual_issuer_pilot_v2/report.md).", "",
                  "The two extra correct proposals are modest evidence: the descriptive family-bootstrap gain interval "
                  "is -3.08 to +10.61 percentage points and includes zero. Fixed error-review prioritization is worse: "
                  "the ML's 20 assigned-row checks find 0 source mismatches versus 4 for the rule (DEV 1 versus 7). "
                  "No development threshold met the registered acceptance criterion; all 65 final rows remain REVIEW. "
                  "Zero false automatic acceptances follows from zero automatic acceptances, not a validated safety rate. "
                  "No automatic production replacement is claimed.", "",
                  "![New external-exchange results](../data/experiments/contextual_issuer_pilot_v2/figures/contextual_v2_results.png)", ""]
    else:
        raise RuntimeError("Finish the registered new experiment before publishing a completed-results report")
    lines += ["### Earlier experiments remain available", "",
              "[Precision/recall experiment](ROUND5_CONTINUATION_REVIEW.md), "
              "[unseen-name experiments](ROUND4_CONTINUATION_REVIEW.md), "
              "[reuse forecasting pilot](TICKER_REASSIGNMENT_ML_PILOT.md). "
              "These retain their original data, scores, successes and failures. The fuller prior results page is archived in "
              "`data/validation/verified_sec_integration_20261115/prior_reports/RESULTS.md`.", "",
              "## Reproduce and inspect", "",
              "Run `python scripts/run_verified_update_checks_20261115.py` to regenerate current audits/reports and run regression checks. "
              "This uses saved ML outcomes and does not refit or rescore consumed final tests. "
              "The new experiment separately supports `python scripts/evaluate_contextual_v2.py --phase replay`.", ""]
    (ROOT / "docs/RESULTS.md").write_text("\n".join(lines), encoding="utf-8")
    print("Updated current results from release artifacts and saved ML predictions; no fit or new score")


if __name__ == "__main__":
    main()
