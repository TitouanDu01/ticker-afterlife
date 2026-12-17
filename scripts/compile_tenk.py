"""10-K Item 5 ticker mentions -> issuer claims for 1993-2003 (runs source "tenk_item5").

The filer states its own symbol, so the CIK is exact. The date is not: the corpus gives a
report year only, so a mention becomes a claim over that calendar year. Dropped:
sentences that also speak of a former symbol, symbols that two CIKs state in the same year
(a subsidiary quoting its parent), and CIKs unknown to the SEC issuer table.

    python scripts/compile_tenk.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife import build, config, runs, scope, symbols  # noqa: E402

SOURCE = "tenk_item5"
FORMER = re.compile(r"\b(?:prior to|formerly|previously|former|changed|until)\b", re.I)
TICKER = r"^[A-Z]{1,5}(?:\.[A-Z])?$"


def claims(mentions: pd.DataFrame, lifetimes: dict, names: dict) -> pd.DataFrame:
    kept = mentions[~mentions["sentence"].str.contains(FORMER) & mentions["cik"].isin(lifetimes)].copy()
    kept["exchange"] = [scope.exchange_from_text(s, t) for s, t in zip(kept["sentence"], kept["ticker"])]
    kept["ticker"] = kept["ticker"].map(symbols.canonical)
    kept = kept[kept["ticker"].str.match(TICKER)]
    kept = kept.sort_values("exchange", key=lambda x: x.eq(""), kind="stable")   # a mention naming the exchange first
    kept = kept.drop_duplicates(["cik", "year", "ticker"])
    owners = kept.groupby(["year", "ticker"])["cik"].transform("nunique")
    kept = kept[owners == 1]
    rows = [{"source": SOURCE, "ticker": t, "cik": c, "figi": "", "key_name": "",
             "name": (names.get(c) or [""])[0], "exchange": x, "sec_type": "",
             "first_seen": f"{y}-01-01", "last_seen": f"{y}-12-31", "n_obs": 1}
            for c, y, t, x in kept[["cik", "year", "ticker", "exchange"]].itertuples(index=False, name=None)]
    return pd.DataFrame(rows, columns=runs.RUN_COLS)


def main() -> None:
    mentions = pd.read_parquet(config.OUT / "tenk_symbol_mentions.parquet")
    out = claims(mentions, build.sec_lifetimes(), build.sec_names_by_cik())
    runs.save_runs(SOURCE, out)
    print(f"tenk_item5: {len(mentions)} mentions -> {len(out)} claims, "
          f"{out['ticker'].nunique()} tickers, {out['cik'].nunique()} CIKs", flush=True)


if __name__ == "__main__":
    main()
