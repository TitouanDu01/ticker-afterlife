"""Report saved review-priority results without fitting or model prediction."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/experiments/audit_priority_pilot_v3"


def main():
    counts = json.loads((OUT / "cohort_counts.json").read_text())
    lines = ["# Audit-priority ML: underspecified historical vendor records", "",
             "The question is which proposed issuer links deserve the first 20 record checks. "
             "The target is disagreement with the query publisher's native CIK, not independently adjudicated legal/security error.", "",
             "This prospectively selected population has native market `stocks`, but blank security type and exchange. "
             "It is not a common-stock, ADR, OTC or operating-company census. Historical date lookups are retrospective "
             "query context, not original publication or trading clocks. The alternative inactive-reference pool was not used.", "",
             "## Frozen groups and records", "", "| Split | Records | Families | Assigned | Mandatory unassigned | Source errors available before fitting |",
             "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for name, item in counts.items():
        errors = item.get("source_errors", "held until final")
        lines.append(f"| {name} | {item['queries']} | {item['families']} | {item['assigned']} | {item['unassigned']} | {errors} |")
    lines += ["", "The fixed normalized-name linker was declared before constructing source-error labels and was not trained. "
              "The SEC catalogue, older name-model feature generators and all cohort inputs were frozen. Native Massive "
              "names/CIKs/date lookups supply the query side; that entire publisher is absent from candidate evidence. "
              "Unassigned records have no fabricated error label. Their mandatory checks consume the same budget for every method.", ""]
    if not (OUT / "summary.json").exists():
        lines += ["**Preparation only. No reviewer has been fitted or scored.** Separate integrator reviews are required "
                  "before the three development fits and before one final scoring batch."]
    else:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        decision = json.loads((OUT / "decision.json").read_text())
        summary = json.loads((OUT / "summary.json").read_text())
        lines += ["## Development selection", "", "| Option | Source mismatches found / total checks | Assigned-only error AP |",
                  "| --- | ---: | ---: |"]
        for item in decision["options"]:
            m = item["metrics"]
            lines.append(f"| {item['option']} | {m['source_mismatches_found']}/{m['review_budget']} | {m['average_precision_assigned']:.4f} |")
        for item in decision["baselines"]:
            m = item["metrics"]
            lines.append(f"| Rule: {item['name']} | {m['source_mismatches_found']}/{m['review_budget']} | {m['average_precision_assigned']:.4f} |")
        lines += ["", f"Development selected **{decision['selected']['option']}**, with **{decision['selected_baseline']['name']}** "
                  "as the registered strongest rule. Exactly three reviewer fits were allowed, with no final-based retuning.", "",
                  "## Untouched final", "", "| Method | Source mismatches found | Total record checks | Mandatory unassigned cost | Distinct families reviewed | Error AP (assigned) |",
                  "| --- | ---: | ---: | ---: | ---: | ---: |"]
        names = [*summary["metrics"]]
        for name in names:
            m = summary["metrics"][name]
            ap = "not defined" if m["average_precision_assigned"] is None else f"{m['average_precision_assigned']:.4f}"
            lines.append(f"| {name} | {m['source_mismatches_found']} | {m['review_budget']} | {m['mandatory_review_slots']} | "
                         f"{m['distinct_families_reviewed']} | {ap} |")
        difference = summary["paired_review_yield_difference"]
        lo, hi = difference["descriptive95pct"]
        lines += ["", f"Compared with the DEV-selected rule, the final difference is **{difference['point']:+d} source mismatches "
                  f"per fixed review budget**. The descriptive 500-family-bootstrap interval is [{lo:+.2f}, {hi:+.2f}]. "
                  "It expresses uncertainty in this cohort, not guaranteed review savings or legal accuracy.", "",
                  "Twenty records need not represent twenty companies. The table reports actual distinct reviewed families. "
                  "Mandatory unassigned checks receive zero error-discovery credit. All baselines remain visible; the strongest "
                  "comparator was selected on development, not retrospectively on this test."]
        figure = OUT / "figures"; figure.mkdir(exist_ok=True)
        fig, ax = plt.subplots(figsize=(9.2, 4.8), layout="constrained")
        labels = ["Review ML" if x == "review_ML" else x.replace("_", " ") for x in names]
        values = [summary["metrics"][x]["source_mismatches_found"] for x in names]
        colors = ["#168C82" if x == "review_ML" else "#64748B" for x in names]
        ax.barh(labels, values, color=colors)
        for index, value in enumerate(values): ax.text(value + .2, index, str(value), va="center")
        ax.set_xlim(0, 21); ax.set_xlabel("Source-CIK mismatches found within 20 record checks")
        ax.set_title("Which financial records should be reviewed first?\nNew underspecified historical-source cohort")
        ax.spines[["top", "right"]].set_visible(False)
        fig.savefig(figure / "audit_priority_v3_results.png", dpi=190); plt.close(fig)
        lines += ["", "![Fixed review-budget source disagreements](figures/audit_priority_v3_results.png)"]
    lines += ["", "## Scope and limits", "", "Source CIK disagreement is a weak, publisher-specific reference. "
              "It is not a primary legal-error adjudication, security-ID guarantee, bankruptcy event, return result or "
              "measured backtest improvement. The pending-action and quarantined-case review batches are not automatic labels "
              "and were not added to the frozen inputs. No prior V1/V2 final was rescored or used for selection. Familiar "
              "candidate distractors can occur; reserved target families are protected by whole-query purges and known "
              "alias/family closure, which is not a complete ultimate-parent map.", "",
              "The learner prioritizes source checks; it does not introduce automatic acceptance. Any numerical review advantage "
              "must be interpreted with the comparator, mandatory review cost, uncertainty and source-label limits. Further "
              "changes require a new untouched cohort. This report reads saved arithmetic and creates figures without fitting or scoring."]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"report": str(OUT / 'report.md'), "final_results": (OUT / 'summary.json').exists(), "reviewer_fits": 0, "new_review_scores": 0}))


if __name__ == "__main__": main()
