"""Machine-learning-ready tables with the permanent stock ID (TAID), NYSE + NASDAQ stocks.

Writes data/public/ml/:
  stock_periods  one row per (stock, ticker) period: taid, ticker, dates, exchange, why it
                 ended, previous/next ticker of the same stock, who held the ticker before
  stocks         one row per TAID: all its tickers in order, first/last listing day, alive or
                 not, last end reason (delisted, ticker change, ...), years listed
  ticker_timeline one row per (ticker, holder): the n-th company to use the symbol, the days the
                 symbol stayed free before it, so a "forgotten" ticker period is visible
and data/reference/taid_registry.csv (kept in git: TAIDs never change once given).

    python scripts/build_ml_export.py
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife.permanent_id import label_periods  # noqa: E402

SOURCE = ROOT / "data" / "release" / "nyse_nasdaq_stocks.parquet"
REGISTRY = ROOT / "data" / "reference" / "taid_registry.csv"
OUT = ROOT / "data" / "public" / "ml"
END_REASON = {"delisted": "delisted", "delisting_exchange": "delisted", "deletion": "delisted",
              "delisting_voluntary": "delisted_voluntary", "deregistration": "deregistered",
              "ticker_change": "ticker_change", "verified_issuer_transition": "ticker_change",
              "primary_verified_symbol_gap": "delisted"}
KEEP = ["taid", "ticker", "line_seq", "prev_ticker_same_stock", "next_ticker_same_stock", "cik", "issuer_id",
        "issuer_name", "exchange_group", "security_class", "valid_from", "valid_to", "is_active", "ended_because",
        "exchange_changed", "ticker_holder_no", "ticker_free_days_before", "ticker_taken_again_on",
        "confidence", "n_sources", "start_date_basis", "boundary_basis"]


def end_label(row: dict, next_in_line: str) -> str:
    if row["is_active"]:
        return "active"
    if next_in_line:
        return "ticker_change"
    return END_REASON.get(row["end_reason"] or "", "ended_reason_unknown")


def periods_table(labelled: pd.DataFrame) -> pd.DataFrame:
    d = labelled.sort_values(["taid", "line_seq"]).copy()
    d["next_ticker_same_stock"] = d.groupby("taid")["ticker"].shift(-1).fillna("")
    d["exchange_changed"] = d["exchange_group"] != d.groupby("taid")["exchange_group"].shift(1).fillna(d["exchange_group"])
    d["ended_because"] = [end_label(r, n) for r, n in zip(d.to_dict("records"), d["next_ticker_same_stock"])]
    # same ticker again for the same stock is not a ticker change
    same = d["next_ticker_same_stock"] == d["ticker"]
    d.loc[same & ~d["is_active"], "ended_because"] = "listing_gap_same_ticker"
    # who held the ticker: order of distinct stocks using the symbol
    t = d.sort_values(["ticker", "valid_from"])
    holder_no, free_before, taken_again = [], [], []
    for _, g in t.groupby("ticker", sort=False):
        seen: list[str] = []
        prev_end, prev_taid = None, None
        rows = g.to_dict("records")
        for i, r in enumerate(rows):
            if r["taid"] not in seen:
                seen.append(r["taid"])
            holder_no.append(seen.index(r["taid"]) + 1)
            if prev_end is not None and prev_taid != r["taid"]:
                free_before.append(max((pd.Timestamp(r["valid_from"]) - pd.Timestamp(prev_end)).days, 0))
            else:
                free_before.append(pd.NA)
            later = next((x for x in rows[i + 1:] if x["taid"] != r["taid"]), None)
            taken_again.append(later["valid_from"] if later is not None and r["valid_to"] else "")
            prev_end = r["valid_to"] or None
            prev_taid = r["taid"]
    t["ticker_holder_no"] = holder_no
    t["ticker_free_days_before"] = pd.array(free_before, dtype="Int64")
    t["ticker_taken_again_on"] = taken_again
    return t[KEEP].sort_values(["taid", "line_seq"]).reset_index(drop=True)


def stocks_table(p: pd.DataFrame) -> pd.DataFrame:
    g = p.sort_values(["taid", "line_seq"]).groupby("taid", sort=True)
    out = pd.DataFrame({
        "cik": g["cik"].last(),
        "name": g["issuer_name"].last(),
        "tickers": g["ticker"].apply(lambda s: "|".join(dict.fromkeys(s))),
        "first_ticker": g["ticker"].first(),
        "last_ticker": g["ticker"].last(),
        "n_ticker_changes": g["ended_because"].apply(lambda s: int((s == "ticker_change").sum())),
        "first_exchange": g["exchange_group"].first(),
        "last_exchange": g["exchange_group"].last(),
        "security_class": g["security_class"].last(),
        "listed_from": g["valid_from"].min(),
        "listed_to": g["valid_to"].last(),
        "is_active": g["is_active"].last(),
        "end_reason": g["ended_because"].last(),
    })
    out["listed_to"] = out["listed_to"].fillna("")
    end = pd.to_datetime(out["listed_to"].replace("", None)).fillna(pd.Timestamp(date.today()))
    out["years_listed"] = ((end - pd.to_datetime(out["listed_from"])).dt.days / 365.25).round(2)
    out["delisted"] = ~out["is_active"]
    return out.reset_index()


def timeline_table(p: pd.DataFrame) -> pd.DataFrame:
    t = p.sort_values(["ticker", "valid_from"])
    g = t.groupby(["ticker", "ticker_holder_no", "taid"], sort=False)
    out = g.agg(name=("issuer_name", "last"), cik=("cik", "last"), exchange=("exchange_group", "last"),
                held_from=("valid_from", "min"), held_to=("valid_to", "last"),
                free_days_before=("ticker_free_days_before", "first"), is_active=("is_active", "last")).reset_index()
    return out


def main() -> None:
    src = pd.read_parquet(SOURCE)
    src["valid_to"] = src["valid_to"].fillna("")
    src["issuer_id"] = src["issuer_id"].astype(str)
    labelled, registry = label_periods(src, REGISTRY, date.today().isoformat())
    REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    registry.to_csv(REGISTRY, index=False)
    periods = periods_table(labelled)
    stocks = stocks_table(periods)
    timeline = timeline_table(periods)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, frame in (("stock_periods", periods), ("stocks", stocks), ("ticker_timeline", timeline)):
        frame.to_parquet(OUT / f"{name}.parquet", index=False)
        frame.to_csv(OUT / f"{name}.csv.gz", index=False)
    print(f"{len(periods)} periods -> {len(stocks)} stocks (TAID), {stocks['n_ticker_changes'].gt(0).sum()} with a ticker change, "
          f"{stocks['delisted'].sum()} no longer listed; {len(timeline)} ticker x holder rows; registry {len(registry)}")


if __name__ == "__main__":
    main()
