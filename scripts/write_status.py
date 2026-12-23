"""Write docs/STATUS.md and refresh the figures in README.md (run by the daily job).

The counts come from the public tables: data/public/ml/, or the copies in site/files/ when
that folder does not exist. The model scores come from the "model" object of
site/watchlist.json. In README.md only the text between the markers changes:
<!-- counts:start --> ... <!-- counts:end --> and <!-- model:start --> ... <!-- model:end -->.

    python scripts/write_status.py        (after build_ml_export.py and build_watchlist.py)
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
NO_SCORES = "The scores are not available yet. `scripts/write_status.py` adds them after each training run."


def table(name: str) -> pd.DataFrame:
    fresh = ROOT / "data" / "public" / "ml" / f"{name}.parquet"
    if fresh.exists():
        return pd.read_parquet(fresh)
    return pd.read_csv(ROOT / "site" / "files" / f"{name}.csv.gz", dtype={"cik": str},
                       keep_default_na=False, na_values=[""], low_memory=False)


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def counts(periods: pd.DataFrame, n_free: int | None) -> list[tuple[str, str]]:
    """The headline figures, all recomputed from the table of ticker periods."""
    stocks = periods["taid"].nunique()
    listed = periods.loc[periods["is_active"], "taid"].nunique()
    reused = int((periods.groupby("ticker")["taid"].nunique() > 1).sum())
    rows = [("Stocks, dead or alive (one permanent ID each)", f"{stocks:,}"),
            ("Stocks no longer listed", f"{stocks - listed:,} ({(stocks - listed) / stocks:.0%})"),
            ("Ticker periods (one stock, one ticker, two dates)", f"{len(periods):,}"),
            ("Different tickers", f"{periods['ticker'].nunique():,}"),
            ("Tickers held by at least two different stocks", f"{reused:,}")]
    return rows + ([("Free tickers ranked by the model", f"{n_free:,}")] if n_free else [])


def quality(periods: pd.DataFrame) -> list[tuple[str, str]]:
    """What is thin in the data."""
    ended = periods[~periods["is_active"]]
    unknown = int(ended["ended_because"].eq("ended_reason_unknown").sum())
    single = int(periods["n_sources"].le(1).sum())
    return [("Periods starting before 1993", f"{int((periods['valid_from'] < '1993-01-01').sum()):,}"),
            ("Periods known from one source only", f"{single:,} ({single / len(periods):.0%})"),
            ("Ended periods without a known reason", f"{unknown:,} ({unknown / max(len(ended), 1):.0%})")]


def grid(rows: list[tuple[str, str]]) -> list[str]:
    return ["| | |", "|---|---:|", *[f"| {name} | {value} |" for name, value in rows]]


def number(value, digits: int) -> str:
    return "" if value is None or pd.isna(value) else f"{value:.{digits}f}"


def model_text(model: dict | None) -> list[str]:
    """Scores on the test quarters, next to simpler rankings. Missing fields are left blank."""
    if not model or model.get("auc") is None:
        return [NO_SCORES]
    n, events, ci = model.get("n"), model.get("events"), model.get("auc_ci") or []
    ci = ci if len(ci) == 2 and not any(pd.isna(v) for v in ci) else []
    auc = number(model["auc"], 2) + (f" ({ci[0]:.2f} to {ci[1]:.2f})" if ci else "")
    lines = [f"| | AUC{' (95% interval)' if ci else ''} | Average precision | Taken in the first 100 | Taken in the first 400 |", "|---|---:|---:|---:|---:|",
             f"| **This model** | {auc} | {number(model.get('ap'), 3)} | {number(model.get('top100'), 1)} | {number(model.get('top400'), 1)} |"]
    lines += [f"| {b.get('name', '')} | {number(b.get('auc'), 2)} | {number(b.get('ap'), 3)} | {number(b.get('top100'), 1)} | {number(b.get('top400'), 1)} |"
              for b in model.get("benchmarks") or [] if "random" not in str(b.get("name", "")).lower()]
    base = events / n if n and events is not None else None
    lines += [f"| Random order | 0.50 | {number(base, 3)} | {number(model.get('random_top100'), 1)} | {number(model.get('random_top400'), 1)} |", ""]
    period = f"Test: {model['test_from']} to {model['test_until']}. " if model.get("test_from") and model.get("test_until") else ""
    size = f"{n:,} rows, of which {events:,} were followed by a new holder within three months. " if base is not None else ""
    return lines + [f"{period}{size}Taken in the first 100: tickers really taken among the 100 ranked first, average per quarter. AUC: how often a ticker that was taken is ranked above one that was not (0.50 is a coin flip). Average precision: high when the tickers really taken are near the top of the list."]


def fill(text: str, name: str, lines: list[str]) -> str:
    """Replace what stands between the two markers `name`."""
    pattern = re.compile(rf"(<!-- {name}:start -->\n).*?(<!-- {name}:end -->)", re.S)
    if len(pattern.findall(text)) != 1:
        raise ValueError(f"README.md needs exactly one pair of {name} markers")
    return pattern.sub(lambda m: m.group(1) + "\n".join(lines) + "\n" + m.group(2), text)


def status_page(rows: list[tuple[str, str]], weak: list[tuple[str, str]], model: list[str], update: dict, last: str) -> str:
    """`last` is the most recent listing in the table. A reading older than that belongs to an earlier table
    (last_update.json is written by update_daily.py only), so it is left out."""
    day = (update.get("updated_utc") or "")[:10]
    known = day >= last[:10]
    failed = sorted({line.split()[1].rstrip(":") for line in update.get("log", []) if line.startswith("FAILED")})
    read = f" Sources last read on {day}." if known else ""
    missed = f" Not refreshed in that run: {', '.join(failed)}." if failed and known else ""
    return "\n".join(["# Data status", "", f"Most recent listing in the table: {last}.{read}{missed}", "",
                      "NYSE and NASDAQ common stocks and ADRs, the tables shown on the site.", "", *grid(rows), "",
                      "## Weak points", "", *grid(weak), "", "## Model", "", *model, "",
                      "This page is written by `scripts/write_status.py`.", ""])


def main() -> None:
    periods = table("stock_periods")
    watch = read_json(ROOT / "site" / "watchlist.json")
    update = read_json(ROOT / "data" / "state" / "last_update.json")
    rows, model = counts(periods, watch.get("n_free")), model_text(watch.get("model"))
    status = ROOT / "docs" / "STATUS.md"
    status.parent.mkdir(exist_ok=True)
    status.write_text(status_page(rows, quality(periods), model, update, periods["valid_from"].max()), encoding="utf-8")
    readme = ROOT / "README.md"
    text = fill(fill(readme.read_text(encoding="utf-8"), "counts", grid(rows)), "model", model)
    readme.write_text(text, encoding="utf-8")
    print(f"docs/STATUS.md and README.md: {rows[0][1]} stocks, scores {'missing' if model == [NO_SCORES] else 'written'}")


if __name__ == "__main__":
    main()
