"""Plot reviewed security episodes against sparse SEC settlement observations.

This is a worked evidence comparison, not a trading backtest. Run after collecting
the documented FTD stress archives; the original issuer identity stays intact.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from ticker_afterlife import config, security


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ftd-folder", type=Path, action="append")
    parser.add_argument("--output", type=Path, default=config.ROOT / "docs/figures/security_lifecycle.png")
    args = parser.parse_args()
    folders = args.ftd_folder or [config.RAW / "continuation/2026-11-14-ftd-stress"]
    _, episodes = security.tables()
    frames = []
    wanted = {"42806J106", "42806J700", "38259P508", "38259P706"}
    for folder in folders:
        for path in sorted(folder.glob("*.observations.parquet")):
            frame = pd.read_parquet(path, columns=["date", "ticker", "cusip", "source_url"])
            frames.append(frame[frame.cusip.isin(wanted)])
    if not frames:
        raise SystemExit("Collect the documented official FTD stress archives before plotting")
    observed = pd.concat(frames, ignore_index=True).drop_duplicates().sort_values(["date", "ticker"])
    observed["date_basis"] = "SEC settlement obligation observation, not a trading record"
    observed.to_csv(config.OUT / "security_settlement_comparison.csv", index=False)
    panels = [
        {"title": "Hertz: one continuing issuer, cancelled and newly issued common shares",
         "cusips": ["42806J106", "42806J700"], "labels": ["Old common shares\nCUSIP 42806J106", "New common shares\nCUSIP 42806J700"],
         "start": "2020-10-15", "end": "2021-12-31", "colors": ["#2166ac", "#7b3294"]},
        {"title": "Google: ticker GOOG changes from Class A to Class C",
         "cusips": ["38259P508", "38259P706"], "labels": ["Class A\nCUSIP 38259P508", "Class C\nCUSIP 38259P706"],
         "start": "2014-03-26", "end": "2014-04-16", "colors": ["#2166ac", "#7b3294"]},
    ]
    fig, axes = plt.subplots(2, 1, figsize=(12.3, 6.8), constrained_layout=True)
    for ax, panel in zip(axes, panels):
        left, right = pd.Timestamp(panel["start"]), pd.Timestamp(panel["end"])
        for y, (cusip, color) in enumerate(zip(panel["cusips"], panel["colors"])):
            for row in episodes[episodes.cusip.eq(cusip)].itertuples():
                start, end = max(pd.Timestamp(row.valid_from), left), min(pd.Timestamp(row.valid_through), right)
                if start <= end:
                    ax.plot([start, end], [y, y], color=color, linewidth=12, alpha=.28, solid_capstyle="butt")
                    ax.text(start + (end - start) / 2, y + .12, row.ticker, ha="center", va="bottom", color=color, fontsize=9)
            rows = observed[observed.cusip.eq(cusip) & observed.date.ge(panel["start"]) & observed.date.le(panel["end"])]
            ax.scatter(pd.to_datetime(rows.date), [y] * len(rows), marker="x", color=color, s=24, zorder=3)
        ax.set_xlim(left, right)
        ax.set_ylim(-.45, 1.58)
        ax.set_yticks([0, 1], panel["labels"])
        ax.set_title(panel["title"], loc="left", fontsize=12)
        ax.xaxis.set_major_locator(mdates.AutoDateLocator(minticks=5, maxticks=8))
        ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(ax.xaxis.get_major_locator()))
        ax.grid(axis="x", alpha=.2)
        ax.spines[["top", "right"]].set_visible(False)
    for date, label in [("2020-10-30", "OTC symbol HTZGQ"), ("2021-06-30", "Cancellation / reissue"),
                        ("2021-11-09", "Nasdaq symbol HTZ")]:
        day = pd.Timestamp(date)
        axes[0].axvline(day, color="#555555", linestyle="--", linewidth=.8)
        axes[0].text(day, 1.48, label, rotation=0, ha="center", va="top", fontsize=8)
    axes[0].annotate("Old-security settlement record on 1 July",
                     xy=(pd.Timestamp("2021-07-01"), 0), xytext=(pd.Timestamp("2021-08-15"), .53),
                     fontsize=8, ha="center", arrowprops={"arrowstyle": "->", "color": "#555555"})
    axes[1].axvline(pd.Timestamp("2014-04-03"), color="#555555", linestyle="--", linewidth=.8)
    axes[1].text(pd.Timestamp("2014-04-03"), 1.46, "3 April class/ticker transition", ha="center", fontsize=8)
    fig.suptitle("Primary documented episodes (bands) and SEC settlement records (crosses) use different clocks", fontsize=13)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, dpi=180, facecolor="white")
    plt.close(fig)
    print(f"Saved reviewed security comparison: {len(observed)} attributed observations")


if __name__ == "__main__":
    main()
