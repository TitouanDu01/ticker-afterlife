"""Render the frozen graph pilot's saved results; never predict or fit."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data/experiments/graph_review_pilot_20261116"
OUT = ROOT / "docs/GRAPH_ML_PILOT_20261116.md"
FIG = ROOT / "docs/figures/graph_ml_pilot_20261116.png"


def percent(value):
    return "undefined" if value is None else f"{value:.2%}"


def main():
    metrics = json.loads((BASE / "output/metrics.json").read_text(encoding="utf-8"))
    completion = json.loads((BASE / "execution_completed.json").read_text(encoding="utf-8"))
    registration = json.loads((BASE / "registered_manifest.json").read_text(encoding="utf-8"))
    passed = metrics["registered_joint_graph_pilot_gate"]
    text = ["# Small ML matcher and graph review: measured pilot", "", "Executed 16 November 2026.", "",
            "**" + ("The registered graph pilot criterion passed." if passed else
                       "The registered graph pilot criterion failed: no general graph benefit was demonstrated.") + "**", "",
            "This is a fresh, fixed-method **weak-label SEC name-family** experiment. It is not independently adjudicated legal identity accuracy, a point-in-time backtest or a production change.", "",
            "## Cohort and fixed methods", "",
            f"All {metrics['nodes']:,} actual literal company-name records from {metrics['weak_label_ciks']:,} SEC CIKs were retained, including isolated nodes. There are {metrics['known_family_components']:,} known exclusion-family components. After earlier training, development, test and inspected CIK/alias/family exclusions, every unordered pair was scored: **{metrics['total_pairs']:,} pairs**, including only **{metrics['source_label_positive_pairs']} source-labelled positive pairs** ({metrics['source_label_positive_pairs']/metrics['total_pairs']:.4%}). This extreme imbalance must accompany the precision figures.", "",
            "There are 41 multi-name CIKs and only eight three-name groups. Exact native CIK equality supplies the reference label; known successor families are exclusion units and are not merged into truth groups. Names, not CIKs, labels, source URLs or family IDs, are supplied to the scorers. SEC current/former-name association is weaker than independently verified legal continuity.", "",
            "The fuzzy-name rule remains at 0.80. The existing 11-feature logistic model remains at its saved 0.50 threshold. **No model was fitted or selected.** All-pairs enumeration provides complete pair coverage inside this bounded cohort; it says nothing about companies or aliases missing outside the cohort. The comparison is retrospective, with unavailable publication/retrieval clocks left blank.", "",
            "## Direct matching before graph closure", "",
            "| Method | Accepted edges | True matches | False matches | Missed matches | Precision | Recall | F1 | Average precision |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for name, item in metrics["scorers"].items():
        m = item["direct_pairs"]
        text.append(f"| {name} | {m['accepted_edges']:,} | {m['tp']} | {m['fp']:,} | {m['fn']} | {percent(m['precision'])} | {percent(m['recall'])} | {m['f1']:.4f} | {m['average_precision']:.4f} |")
    text += ["", "The two scorers use their existing operational thresholds and accept different numbers of links. These rows are not an equal-coverage comparison. Pair labels, graph implications and direct review outcomes must not be conflated.", "",
             "## Transitive group effects and blind withdrawal", "",
             "A connected component implies every pair inside it matches. One false edge can therefore create many additional wrong implied links. Rankings are static, computed from the original graph without labels. Bridge priority is `s*(n-s)` with lower-confidence ties; combined priority is `s*(n-s)*(1-score)`, also with lower-confidence ties. Nonbridges have zero impact and fall back to confidence/opaque-ID ordering. No component-size cap is used.", "",
             f"Every review arm receives the same **{metrics['common_review_budget']} edges**. The withdrawal diagnostic removes all selected edges, including any that are correct, without consulting labels. It measures a review/abstention tradeoff; it is not observed human repair or proof that automatic deletion is safe.", "",
             "| Scorer | Policy | Wrong implied pairs | Correct implied pairs | Group precision | Group recall | Wrong direct links found | Correct implied links lost |", "|---|---|---:|---:|---:|---:|---:|---:|"]
    for name, item in metrics["scorers"].items():
        b = item["before"]
        text.append(f"| {name} | no withdrawal | {b['fp']:,} | {b['tp']} | {percent(b['precision'])} | {percent(b['recall'])} | — | 0 |")
        for policy, r in item["review"].items():
            a = r["after_blind_withdrawal"]
            text.append(f"| {name} | {policy} | {a['fp']:,} | {a['tp']} | {percent(a['precision'])} | {percent(a['recall'])} | {r['source_disagreements_found']}/{r['budget']} | {r['true_implied_pairs_lost']} |")
    for name, item in metrics["scorers"].items():
        b = item["before"]
        text += ["", f"**{name}:** {b['bridge_edges']} bridge edges; largest component {b['largest_component']} nodes; {b['merged_components']} impure components before withdrawal. Registered graph gate: **{'PASS' if item['registered_graph_pilot_gate'] else 'FAIL'}**.", ""]
    text += ["The registered gate required combined ranking to leave strictly fewer wrong implied pairs than confidence ranking, lose no more correct implied pairs, and find at least as many wrong direct edges, separately for both scorers. Ties do not pass. Neither model, threshold, queue formula nor criterion was revised after scoring.", "",
             "## Interpretation", ""]
    rule, logit = (metrics["scorers"][k]["direct_pairs"] for k in ("rule", "logistic"))
    text.append(f"On the same new source-derived cohort, logistic regression produces {logit['fp']} false direct links versus {rule['fp']} for the rule, while recovering {logit['tp']} of {metrics['source_label_positive_pairs']} reference matches versus {rule['tp']}. Its precision is {percent(logit['precision'])} and recall is {percent(logit['recall'])}. These counts describe this small, unusually imbalanced SEC-name task; they do not establish market-wide historical accuracy.")
    text += ["", "All six review queues find 20/20 source-disagreeing direct edges, so none demonstrates better error-discovery yield. The ML graph loses three correct *implied* links under bridge-based withdrawal even though all 20 withdrawn direct edges are source-disagreeing: incorrect intermediary paths had also connected same-CIK names. Direct-edge correctness and group connectivity are different outcomes.", "",
             "Historical-stock-pool membership is a derived eligibility screen, not new primary verification that every registrant is a common stock. The unchanged classifier was trained on deliberately sampled name pairs; this all-pairs deployment has a much smaller positive prevalence. The result exposes that transfer limitation without estimating how much each source of shift contributes."]
    text += ["", ("The graph result warrants a separate primary-adjudicated validation; it does not authorize production adoption." if passed else
                   "The graph mechanism did not meet its predeclared joint benefit criterion. Keep the failure and per-arm tradeoffs in the project story. Do not adopt automatic graph deletion or tune these consumed cases into a claimed new result."), "",
             "No primary legal group accuracy was measured. Many reference groups have only one name, and only eight groups permit a true three-node chain. A bridge can be a real rename; false cycles can survive bridge-based review. Different CIKs may be related economic businesses despite remaining different source registrants. These limitations constrain the graph conclusion.", "",
             "The learned matcher is real ML; bridge cleanup is an independently written graph heuristic inspired by [GraLMatch (EDBT2025)](https://openproceedings.org/2025/conf/edbt/paper-10.pdf). This is not a reproduction of its DistilBERT training or its provider-specific grouping convention. See the [paper review](ACADEMIC_ML_RECOMMENDATIONS_20261116.md).", "",
             "## Reproduction and preservation", "",
             f"The scoring run checked **{completion['guarded_files_unchanged']} frozen code, input, previous-experiment and release artifacts** before and after execution. The preparation separately guarded 359 earlier experiment/model artifacts. One score execution was completed with zero fits. A saved-score replay recalculates metrics and review queues without predicting or fitting.", "",
             f"Registration time: `{registration['frozen_at_utc']}`. Completion time: `{completion['completed_at_utc']}`. Full hashes and source provenance are retained with the experiment.", "",
             "```powershell", "python scripts/evaluate_graph_pilot_20261116.py replay", "python scripts/report_graph_pilot_20261116.py", "```", "",
             "- [Registered protocol](../data/experiments/graph_review_pilot_20261116/protocol.json)",
             "- [Registration and artifact hashes](../data/experiments/graph_review_pilot_20261116/registered_manifest.json)",
             "- [Input provenance/exclusion manifest](../data/experiments/graph_review_pilot_20261116/input/exclusion_manifest.json)",
             "- [Exact metrics](../data/experiments/graph_review_pilot_20261116/output/metrics.json)",
             "- [Review queues](../data/experiments/graph_review_pilot_20261116/output/review_queues.csv)",
             "- [Saved pair predictions](../data/experiments/graph_review_pilot_20261116/output/pair_scores.parquet)", "",
             "![Graph review tradeoffs](figures/graph_ml_pilot_20261116.png)", ""]
    checks = BASE / "checks/verification.json"
    if checks.exists():
        verification = json.loads(checks.read_text(encoding="utf-8"))
        suite = verification["full_suite"]
        text += [f"Full project regression: **{suite['passed']} tests passed**, {suite['failed']} failures and {suite['warnings']} warnings. The focused graph/runner suite has 30 passing tests. Software checks do not establish legal-label accuracy. [Verification receipt](../data/experiments/graph_review_pilot_20261116/checks/verification.json).", ""]
    OUT.write_text("\n".join(text), encoding="utf-8")
    fig, axes = plt.subplots(1, 3, figsize=(15, 6.2), gridspec_kw={"width_ratios": [1.25, 1, 1]})
    labels, fps, tps, colours = [], [], [], []
    palette = {"rule": "#577590", "logistic": "#d66b35"}
    for name, item in metrics["scorers"].items():
        for policy in ("unchanged", "confidence", "bridge", "bridge_confidence"):
            m = item["before"] if policy == "unchanged" else item["review"][policy]["after_blind_withdrawal"]
            labels.append(f"{name}: {policy.replace('bridge_confidence', 'combined')}")
            fps.append(m["fp"])
            tps.append(m["tp"])
            colours.append(palette[name])
    y = np.arange(len(labels))
    axes[0].barh(y, fps, color=colours)
    axes[0].set_yticks(y, labels, fontsize=9)
    axes[0].invert_yaxis()
    axes[0].set_title("Wrong implied links\nLower is better")
    axes[1].barh(y, tps, color=colours)
    axes[1].set_yticks(y, [])
    axes[1].invert_yaxis()
    axes[1].set_xlim(0, max(60, metrics["source_label_positive_pairs"]))
    axes[1].set_title("Correct implied links retained\nHigher is better")
    for ax, values in zip(axes[:2], (fps, tps)):
        ax.bar_label(ax.containers[0], labels=[str(x) for x in values], padding=3, fontsize=8)
        ax.margins(x=0.22)
        ax.grid(axis="x", alpha=.15)
        ax.set_axisbelow(True)
    yy = np.arange(3)
    for delta, (name, item) in zip((-.18, .18), metrics["scorers"].items()):
        values = [item["review"][m]["source_disagreements_found"] for m in ("confidence", "bridge", "bridge_confidence")]
        bars = axes[2].barh(yy + delta, values, height=.34, color=palette[name], label=name)
        axes[2].bar_label(bars, padding=3, fontsize=8)
    axes[2].set_yticks(yy, ["confidence", "bridge", "combined"])
    axes[2].invert_yaxis()
    axes[2].set_xlim(0, max(23, metrics["common_review_budget"] + 3))
    axes[2].set_title(f"Wrong direct links found\nSame {metrics['common_review_budget']}-edge budget")
    axes[2].legend(loc="lower right", frameon=False, fontsize=8)
    fig.suptitle("Fixed ML matcher + graph review: fresh SEC name-family pilot", fontsize=14, weight="bold")
    fig.text(.02, .02, "815 names · 766 CIKs · 57 weak positive pairs · zero refits · graph withdrawal also removes correct links", fontsize=10)
    fig.tight_layout(rect=(0, .055, 1, .91), w_pad=2)
    FIG.parent.mkdir(exist_ok=True)
    fig.savefig(FIG, dpi=170, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {OUT.relative_to(ROOT)} and {FIG.relative_to(ROOT)}; no new predictions/fits")


if __name__ == "__main__":
    main()
