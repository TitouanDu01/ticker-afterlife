"""Render saved XASE results inside the new experiment, without model scoring."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/experiments/contextual_issuer_pilot_v2"


def main():
    counts = json.loads((OUT / "cohort_counts.json").read_text())
    protocol = json.loads((OUT / "protocol.json").read_text())
    rows = ["# Contextual issuer assignment: new XASE stress study", "",
            "This is a prospective NYSE American/AMEX external-exchange study, with fresh target families. "
            "The old NYSE/Nasdaq pool was exhausted after V1 and was not reused. Accuracy from the two "
            "different cohorts must not be compared as a measured V1-to-V2 improvement.", "",
            "## Frozen cohort", "", "| Partition | Queries | Target groups | K10 candidate coverage | K30 candidate coverage |",
            "| --- | ---: | ---: | ---: | ---: |"]
    for split, item in counts.items():
        rows.append(f"| {split} | {item['queries']} | {item['groups']} | "
                    f"{item['K10_candidate_coverage']:.1%} | {item['K30_candidate_coverage']:.1%} |")
    rows += ["", "All observations are real publisher-native ticker/name/date/venue rows. "
             "Massive/Polygon supplies query labels and legitimate query fields only. Independent SEC current/former "
             "names and attributed ticker observations supply candidates. The catalogue includes accepted current "
             "SEC additions but not quarantined leads. Source labels are not independent legal or security truth.", ""]
    if not (OUT / "summary.json").exists():
        rows += ["**Preparation only: no real model fit or predictive results.** Integrator authorization is required "
                 "before the four fixed development fits, then again before a single final batch."]
    else:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np

        result = json.loads((OUT / "summary.json").read_text())
        decision = json.loads((OUT / "decision.json").read_text())
        rows += ["## Once-only saved final results", "", "| Method | Correct issuer / all | Source agreement | Wrong assigned | Abstained | Source-supported | False supported |",
                 "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
        names = {"contextual_ML": "Contextual ML", "same_K_rule": "Strong DEV rule, same K", "overall_rule": "Best DEV rule across K"}
        order = ["same_K_rule", "overall_rule", "contextual_ML"]
        for name in order:
            m = result["metrics"][name]
            rows.append(f"| {names[name]} | {m['correct_issuer_assignments']}/{m['all_queries']} | "
                        f"{m['top1_source_agreement']:.2%} | {m['wrong_assigned']} | {m['unassigned']} | "
                        f"{m['auto_accept']} | {m['false_accepted_source_links']} |")
        chosen = decision["selected_ML"]
        interval = result["paired_same_K_difference"]
        rows += ["", f"Development selected K={chosen['K']} and C={chosen['C']}. Exactly four fixed learners were fitted; "
                 "neither the choice nor thresholds were revised using final outcomes.", "",
                 f"The paired same-K source-agreement difference is {interval['point']:+.2%}; "
                 f"the descriptive family-bootstrap interval is [{interval['descriptive95pct'][0]:+.2%}, "
                 f"{interval['descriptive95pct'][1]:+.2%}]. This is a small external-exchange sample, not an adoption guarantee.", "",
                 "NULL is an abstention and always contributes zero to the correct-issuer count. Correct unknown rejection "
                 "and rejection of a possible correct issuer are separate outcomes. Review policies use empirical source "
                 "agreement on development; scores are not calibrated identity probabilities.", "",
                 "| Method | Correct unknown abstentions | Rejected available reference | Rejected best-real correct | Source mismatches in audit queue |",
                 "| --- | ---: | ---: | ---: | ---: |"]
        for name in order:
            m = result["metrics"][name]
            rows.append(f"| {names[name]} | {m['correct_unknown_abstentions']} | {m['rejected_reference_available']} | "
                        f"{m['rejected_best_real_correct']} | {m['source_mismatches_at20']}/{m['audit_budget']} |")
        figures = OUT / "figures"
        figures.mkdir(exist_ok=True)
        fig, ax = plt.subplots(figsize=(9.4, 4.9), layout="constrained")
        y = np.arange(len(order)); left = np.zeros(len(order))
        for key, label, color in [("correct_issuer_assignments", "Source CIK agrees", "#168C82"),
                                  ("wrong_assigned", "Source CIK disagrees", "#E7A23A"),
                                  ("unassigned", "Abstained", "#929BAA")]:
            values = np.asarray([result["metrics"][name][key] for name in order])
            ax.barh(y, values, left=left, color=color, label=label)
            for row, value, start in zip(y, values, left):
                if value: ax.text(start + value / 2, row, str(value), ha="center", va="center", fontsize=10)
            left += values
        ax.set_yticks(y, [names[name] for name in order])
        ax.set_xlim(0, max(left) * 1.03); ax.set_xlabel("All untouched XASE test queries")
        ax.set_title("Issuer association on a new exchange cohort\nNULL is abstention, never a correct issuer")
        ax.legend(loc="lower center", bbox_to_anchor=(.5, -0.29), ncol=3, frameon=False)
        ax.spines[["top", "right"]].set_visible(False)
        fig.savefig(figures / "contextual_v2_results.png", dpi=190)
        plt.close(fig)
        rows += ["", "![Saved final XASE outcomes](figures/contextual_v2_results.png)"]
    rows += ["", "## Limits", "", "This is retrospective source association, with vendor-defined security-type scope. "
             "Current SEC profiles and former names do not establish what an investor knew historically. Filing-activity "
             "dates are not listing lifetimes; report years are soft context. Familiar distractor issuers may occur, "
             "but reserved target families never enter earlier supervised candidate pairs. Known-family closure is "
             "not complete ultimate-parent independence. No legal identity, security continuity, trading return, "
             "backtest profit, or production reliability claim is made.", "",
             "The immutable protocol, receipts, source hashes, saved decisions and predictions remain beside this report. "
             "The report regenerates arithmetic and figures without refitting or rescoring."]
    (OUT / "report.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(json.dumps({"report": str(OUT / 'report.md'), "final_results": (OUT / 'summary.json').exists(),
                      "model_fits": 0, "new_predictions": 0, "version": protocol["version"]}))


if __name__ == "__main__":
    main()
