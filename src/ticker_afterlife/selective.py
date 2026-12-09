"""Fixed abstention diagnostics for held-out, weak-label name matching.

Model scores are not calibrated identity probabilities. These diagnostics
describe a sampled issuer-disjoint benchmark, not deployment risk guarantees.
All margins are fixed before examining outcomes; no best threshold is selected.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

DEFAULT_MARGINS = (0.0, 0.1, 0.2, 0.3, 0.4, 0.45, 0.49)
MODELS = ("logistic", "boosting")


def _validated(predictions: pd.DataFrame) -> pd.DataFrame:
    required = {"label", "kind", "pair_position", "validation_split", "p_logistic", "p_boosting"}
    missing = required - set(predictions)
    if missing:
        raise ValueError(f"Missing held-out prediction columns: {sorted(missing)}")
    frame = predictions.copy()
    if frame.empty or not frame["label"].isin([0, 1]).all():
        raise ValueError("Nonempty binary labels are required")
    positions = pd.to_numeric(frame["pair_position"], errors="coerce")
    splits = pd.to_numeric(frame["validation_split"], errors="coerce")
    if (positions.isna().any() or positions.lt(0).any() or positions.mod(1).ne(0).any()
            or positions.duplicated().any()):
        raise ValueError("Each nonnegative integer pair position must appear exactly once")
    if splits.isna().any() or splits.lt(1).any() or splits.mod(1).ne(0).any():
        raise ValueError("Every prediction must carry a positive held-out split number")
    for model in MODELS:
        score = pd.to_numeric(frame[f"p_{model}"], errors="coerce")
        if score.isna().any() or not np.isfinite(score).all() or not score.between(0, 1).all():
            raise ValueError("Held-out model scores must be finite numbers in [0, 1]")
        frame[f"p_{model}"] = score
    return frame


def risk_coverage(predictions: pd.DataFrame, margins=DEFAULT_MARGINS) -> pd.DataFrame:
    """Error among accepted pairs versus coverage, overall and for every kind.

    Accept p <= .5-margin or p >= .5+margin; classify accepted pairs at .5.
    Zero accepted cases have undefined error (NaN), never a fictitious zero.
    Labels are not used to choose a margin or determine whether to abstain.
    """
    frame = _validated(predictions)
    margins = tuple(float(margin) for margin in margins)
    if (not margins or not all(np.isfinite(m) and 0 <= m < .5 for m in margins)
            or len(set(margins)) != len(margins)):
        raise ValueError("Use distinct finite margins in [0, 0.5)")
    groups = [("all", frame)] + [(str(kind), group) for kind, group in frame.groupby("kind", sort=True)]
    rows = []
    for kind, group in groups:
        y = group["label"].astype(int)
        for model in MODELS:
            score = group[f"p_{model}"]
            for margin in margins:
                distance = (score - .5).abs()
                # Treat mathematically equal decimal boundaries consistently
                # (for example .1 is exactly on the margin-.4 boundary).
                accepted = distance.ge(margin) | np.isclose(distance, margin, rtol=0, atol=1e-12)
                n = int(accepted.sum())
                wrong = accepted & score.ge(.5).ne(y.astype(bool))
                positives, negatives = int(y.eq(1).sum()), int(y.eq(0).sum())
                accepted_positive = int((accepted & y.eq(1)).sum())
                accepted_negative = n - accepted_positive
                rows.append({"kind": kind, "model": model, "margin": margin,
                             "pairs": len(group), "accepted_pairs": n,
                             "abstained_pairs": len(group) - n,
                             "coverage": n / len(group), "errors": int(wrong.sum()),
                             "accepted_error": int(wrong.sum()) / n if n else float("nan"),
                             "positive_pairs": positives, "negative_pairs": negatives,
                             "accepted_positives": accepted_positive, "accepted_negatives": accepted_negative,
                             "positive_coverage": accepted_positive / positives if positives else float("nan"),
                             "negative_coverage": accepted_negative / negatives if negatives else float("nan")})
    return pd.DataFrame(rows)


def review_queue(predictions: pd.DataFrame, limit: int = 100) -> pd.DataFrame:
    """Prioritize unresolved model disagreement without using benchmark labels.

    All same-ticker examples are prioritized because similar corporate names
    cannot settle reorganizations. Scores guide review, never automatic relabels.
    Labels are retained solely to let a researcher review weak-label defects.
    """
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
        raise ValueError("limit must be a positive integer")
    frame = _validated(predictions)
    frame["model_disagreement"] = frame.p_logistic.ge(.5).ne(frame.p_boosting.ge(.5))
    frame["score_gap"] = (frame.p_logistic - frame.p_boosting).abs()
    frame["distance_to_decision"] = np.minimum((frame.p_logistic - .5).abs(),
                                               (frame.p_boosting - .5).abs())
    frame["needs_event_evidence"] = frame["kind"].eq("hard_same_ticker")
    frame["review_reason"] = np.select(
        [frame.needs_event_evidence, frame.model_disagreement],
        ["same_ticker_requires_security_and_event_evidence", "model_disagreement"],
        default="close_to_model_decision")
    return (frame.sort_values(["needs_event_evidence", "model_disagreement", "distance_to_decision", "pair_position"],
                              ascending=[False, False, True, True])
                 .head(limit).reset_index(drop=True))


def plot_risk_coverage(curves: pd.DataFrame, path) -> None:
    """Export a scientific figure; matplotlib is a research extra."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.5), constrained_layout=True)
    colors = {"logistic": "#2166ac", "boosting": "#7b3294"}
    for ax, kind, title in zip(axes, ("all", "hard_same_ticker"),
                               ("All sampled name pairs", "Same ticker, different issuer IDs")):
        data = curves[curves.kind.eq(kind)]
        for model in MODELS:
            part = data[data.model.eq(model)].sort_values("coverage")
            if not part.empty:
                ax.plot(part.coverage, part.accepted_error, marker="o", color=colors[model],
                        label=model.capitalize(), linewidth=1.8, markersize=4)
        count = int(data.pairs.iloc[0]) if len(data) else 0
        ax.set_title(f"{title}\nn = {count:,}", fontsize=11)
        ax.set_xlabel("Share receiving a decision")
        ax.set_ylabel("Error versus weak labels among accepted pairs")
        ax.xaxis.set_major_formatter(PercentFormatter(1))
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.set_xlim(-.02, 1.03)
        ax.grid(alpha=.2)
        if len(data):
            ax.legend(frameon=False)
    fig.suptitle("Abstention trades coverage for error; high model scores can still be wrong", fontsize=13)
    fig.savefig(path, dpi=180, facecolor="white")
    plt.close(fig)
