"""Scientific comparison from locked saved ML metrics; no model calls."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]

def main():
    source = ROOT / "data/experiments/audit_priority_pilot_v3/summary.json"
    result = json.loads(source.read_text(encoding="utf-8"))
    names = ["review_ML", "low_confidence", "ambiguity", "composite_conflict"]
    labels = ["Decision tree", "Low confidence", "Ambiguity*", "Composite conflict"]
    values = [result["metrics"][name] for name in names]
    colors = ["#0c8585", "#6b7f98", "#6b7f98", "#6b7f98"]
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
    fig, axes = plt.subplots(1, 3, figsize=(14, 5.3), gridspec_kw={"width_ratios": [1.2, 1.2, 1]})
    fig.patch.set_facecolor("#faf9f6")
    for ax in axes:
        ax.set_facecolor("#faf9f6")
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].barh(labels, [v["source_mismatches_found"] for v in values], color=colors)
    axes[0].invert_yaxis()
    axes[0].set_xlim(0, 20)
    axes[0].set_title("A  Fixed review cost", loc="left", weight="bold")
    axes[0].set_xlabel("Source disagreements found / 20 records")
    for i, v in enumerate(values):
        axes[0].text(v["source_mismatches_found"] + .35, i, str(v["source_mismatches_found"]), va="center")
    axes[1].barh(labels, [v["average_precision_assigned"] for v in values], color=colors)
    axes[1].invert_yaxis()
    axes[1].set_xlim(0, .52)
    axes[1].tick_params(axis="y", left=False, labelleft=False)
    axes[1].set_title("B  Ranking across all records", loc="left", weight="bold")
    axes[1].set_xlabel("Average precision (higher is better)")
    for i, v in enumerate(values):
        axes[1].text(v["average_precision_assigned"] + .012, i, f"{v['average_precision_assigned']:.3f}", va="center")
    diff = result["paired_review_yield_difference"]
    lo, hi = diff["descriptive95pct"]
    point = diff["point"]
    axes[2].axvline(0, color="#b27727", linestyle="--", lw=1.5)
    axes[2].errorbar([point], [0], xerr=[[point - lo], [hi - point]], fmt="o", color=colors[0], capsize=7, lw=2)
    axes[2].set_ylim(-1, 1)
    axes[2].set_xlim(-3, 11)
    axes[2].set_yticks([])
    axes[2].spines["left"].set_visible(False)
    axes[2].set_title("C  Gain remains uncertain", loc="left", weight="bold")
    axes[2].set_xlabel("Extra finds vs DEV-selected rule")
    axes[2].text(point, .27, f"{point:+d}  [{lo:+g}, {hi:+g}]", ha="center", weight="bold")
    axes[2].text(4, -.6, "Descriptive 95% family-bootstrap range\nIncludes zero; 500 resamples", ha="center", fontsize=10, color="#52616c")
    fig.suptitle("A modest gain in review yield, with important limits", x=.06, ha="left", fontsize=20, weight="bold", color="#17343d")
    fig.text(.06, .86, "Untouched final: 345 historical records, 239 families, 31 source-CIK disagreements | 2003–2016", fontsize=11, color="#52616c")
    fig.text(.06, .07, "* Ambiguity selected on development data before the final. ML's 20 reviews span 14 families.\nNative-source disagreement is not primary legal-error proof. No operational adoption or financial-benefit claim.", fontsize=10, color="#52616c")
    fig.subplots_adjust(left=.16, right=.98, top=.76, bottom=.25, wspace=.25)
    path = ROOT / "docs/figures/review_tradeoffs_20261115.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=180, facecolor=fig.get_facecolor())
    plt.close(fig)
    print(path)

if __name__ == "__main__": main()
