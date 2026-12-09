"""NYSE Fact Books 1979-1994 -> dated listing/removal events for the symbol-list pass.

Input: data/raw/nyse_factbook/events_parsed.csv (new listings and removals read from the
Fact Book scans on archive.org: item, event, company, ticker, date, date_basis, exchange,
reason, page). Many rows print no ticker. A row without one gets the ticker of a symbol list
or SEC microfiche row that names the same company (build._same_company) on the NYSE or on
an unknown exchange within five years, on the right side of the event (seen after a listing,
before a removal), only when exactly one ticker matches.

A removal dated only by its year says the stock was still listed on 1 January; a listing
dated only by its year says it was listed on 31 December.

Output: data/raw/symbol_lists_extra/nyse_factbook_events_1979_1994.csv, read by
backfill_symbol_lists.extra_rows.

    python scripts/build_nyse_factbook_events.py
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife import build, config  # noqa: E402

SOURCE = config.RAW / "nyse_factbook" / "events_parsed.csv"
OUT = config.RAW / "symbol_lists_extra" / "nyse_factbook_events_1979_1994.csv"
WINDOW_DAYS = 5 * 365
NYSE_LIKE = {"NYSE", ""}


def candidates() -> dict[str, list[tuple[int, str]]]:
    """first token of a company name -> [(day, ticker, name)] from lists and microfiche."""
    frames = [pd.read_parquet(config.OUT / f, columns=["date", "ticker", "company", "exchange"])
              for f in ("symbol_list_sightings.parquet", "sec_fiche_symbols.parquet")]
    frame = pd.concat(frames).fillna("")
    frame = frame[frame["exchange"].isin(NYSE_LIKE) & frame["date"].ne("")]
    index: dict[str, list] = defaultdict(list)
    for day, ticker, name in frame[["date", "ticker", "company"]].drop_duplicates().itertuples(index=False):
        tokens = build._start_tokens(name)
        if tokens:
            index[tokens[0]].append((build._d(day), ticker, name))
    return index


def ticker_by_name(company: str, day: int, event: str, index: dict) -> str:
    tokens = build._start_tokens(company)
    if not tokens:
        return ""
    found = set()
    for seen, ticker, name in index.get(tokens[0], ()):
        after = 0 <= seen - day <= WINDOW_DAYS
        before = 0 <= day - seen <= WINDOW_DAYS
        if (after if event == "listing" else before) and build._same_company(name, [company]):
            found.add(ticker)
    return found.pop() if len(found) == 1 else ""


def build_events(frame: pd.DataFrame, index: dict) -> pd.DataFrame:
    frame = frame.fillna("").copy()
    year = frame["date_basis"].eq("printed_year")
    frame.loc[year & frame["event"].eq("removal"), "date"] = frame["date"].str[:4] + "-01-02"
    frame.loc[year & frame["event"].eq("listing"), "date"] = frame["date"].str[:4] + "-12-31"
    missing = frame["ticker"].eq("")
    frame.loc[missing, "ticker"] = [ticker_by_name(c, build._d(d), e, index)
                                    for c, d, e in frame.loc[missing, ["company", "date", "event"]].itertuples(index=False)]
    frame.loc[missing & frame["ticker"].ne(""), "date_basis"] += "+ticker_by_name"
    frame = frame[frame["ticker"].ne("")]
    return frame[["item", "event", "date", "date_basis", "ticker", "company", "exchange"]]


def main() -> None:
    out = build_events(pd.read_csv(SOURCE, dtype=str, keep_default_na=False), candidates())
    out.to_csv(OUT, index=False)
    named = out["date_basis"].str.endswith("+ticker_by_name").sum()
    print(f"nyse factbook events: {len(out)} rows ({named} tickers found by name), {out['ticker'].nunique()} tickers")


if __name__ == "__main__":
    main()
