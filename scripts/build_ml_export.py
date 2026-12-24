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

import re
import sys
from datetime import date
from itertools import groupby
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife.permanent_id import label_periods  # noqa: E402

SOURCE = ROOT / "data" / "release" / "nyse_nasdaq_stocks.parquet"
DECISIONS = ROOT / "data" / "reference" / "same_stock.csv"
CHANGES = ROOT / "data" / "reference" / "next_symbols.csv"
REGISTRY = ROOT / "data" / "reference" / "taid_registry.csv"
IDENTITY = ROOT / "data" / "release" / "identity.parquet"
OUT = ROOT / "data" / "public" / "ml"
COVERED = ("NYSE", "NASDAQ", "TXSE")     # the exchanges of these tables
SEAM_DAYS = 10                          # two sources meet here (1 and 2 October 2003): not a gap in the listing
END_REASON = {"delisted": "delisted", "delisting_exchange": "delisted", "deletion": "delisted",
              "delisting_voluntary": "delisted_voluntary", "deregistration": "deregistered",
              "ticker_change": "ticker_change", "verified_issuer_transition": "ticker_change",
              "primary_verified_symbol_gap": "delisted", "moved_to_otc": "moved_to_otc",
              "moved_to_other_exchange": "moved_to_other_exchange"}
BROKEN_NAME = re.compile(r"\ufffd|[Cc]opyright|[Mm]icro ?[Ff]i(?:le|che)|[Qq][-+ ]?[Ff]ile|\b\d[a-z][A-Z]"
                         r"|securities of any company|purposes only|^Item \d|check mark whether|^Sec Pile|^Legend \{|regulatory agencies|circumstances only|^Directors, Officers|Contract modification")
SCAN_TAIL = re.compile(r"\s+[-_]{2,}.*$|\s+-_.*$|\s+(?:_ ?ARK|ARK|R|<\d?|_|\d*)\s*[=<_©¢“\"].*$|\s+_ARK\b.*$")          # what the scanner read after the end of the name
LOST_LETTER = {"Am\ufffdricas": "Américas"}
KEEP = ["taid", "ticker", "line_seq", "prev_ticker_same_stock", "next_ticker_same_stock", "cik", "issuer_id",
        "issuer_name", "exchange_group", "exchanges", "exchanges_since", "security_class", "class_basis", "valid_from", "valid_to", "is_active", "ended_because",
        "exchange_changed", "ticker_holder_no", "ticker_free_days_before", "ticker_taken_again_on",
        "confidence", "n_sources", "start_date_basis", "boundary_basis"]


def shown_name(name: str) -> str:
    """Name without SEC state suffixes; '' when the scanned text is not a company name."""
    text = " ".join(str(name or "").split())
    for wrong, right in LOST_LETTER.items():
        text = text.replace(wrong, right)
    text = re.sub(r"\s*[/\\][A-Z]{2,3}[/\\]?\s*$", "", SCAN_TAIL.sub("", text)).strip()
    return "" if len(text) < 2 or BROKEN_NAME.search(text) else text


def best_name(name: str, names_seen: str) -> str:
    """The name of the row, or the first readable one among the other names seen."""
    return next((n for n in map(shown_name, [name, *str(names_seen or "").split(" | ")]) if n), "")


def cut_overlaps(labelled: pd.DataFrame) -> pd.DataFrame:
    """A stock has one ticker at a time: the old one stops on the day before the new one starts."""
    d = labelled.sort_values(["taid", "line_seq"]).reset_index(drop=True)
    after = d.groupby("taid")["valid_from"].shift(-1)
    late = after.notna() & d["valid_to"].ne("") & (d["valid_to"] >= after)
    day_before = (pd.to_datetime(after) - pd.Timedelta(days=1)).dt.strftime("%Y-%m-%d")
    d.loc[late, "valid_to"] = day_before[late]
    return d[d["valid_to"].eq("") | (d["valid_to"] >= d["valid_from"])].reset_index(drop=True)


def same_sec_number(a: pd.Series, b: pd.Series) -> pd.Series:
    """True when one of the two is missing: nothing says that the company changed."""
    a, b = (c.fillna("").astype(str).str.lstrip("0") for c in (a, b))
    return a.eq("") | b.eq("") | a.eq(b)


def join_paths(rows: pd.DataFrame) -> tuple[str, str]:
    """Exchanges of several rows one after the other, each written once, with the first day on it."""
    path, since = [], []
    for names, days in zip(rows["exchanges"].fillna(""), rows["exchanges_since"].fillna("")):
        for name, day in zip(names.split(">"), days.split(">")):
            if name and (not path or path[-1] != name):
                path.append(name)
                since.append(day)
    return ">".join(path), ">".join(since)


def join_seams(labelled: pd.DataFrame) -> pd.DataFrame:
    """One period where two sources meet: the same stock on the same ticker, with a few days between them.

    Two rows stay when the SEC number changes, or Google in 2012 would be called Alphabet.
    """
    d = labelled.sort_values(["taid", "line_seq"]).reset_index(drop=True)
    before = d.groupby("taid")[["ticker", "valid_to", "cik"]].shift(1)
    gap = (pd.to_datetime(d["valid_from"]) - pd.to_datetime(before["valid_to"].replace("", None))).dt.days
    joined = d["ticker"].eq(before["ticker"]) & gap.le(SEAM_DAYS) & same_sec_number(before["cik"], d["cik"])
    in_order = d.sort_values(["ticker", "valid_from"])
    joined &= in_order.groupby("ticker")["taid"].shift(1).eq(in_order["taid"]).reindex(d.index)      # nobody else in between
    block = (~joined).cumsum()
    first, out = d.groupby(block).head(1).reset_index(drop=True), d.groupby(block).tail(1).reset_index(drop=True)
    for column in ("valid_from", "start_date_basis", "prev_ticker_same_stock"):
        out[column] = first[column]
    out["n_sources"] = d.groupby(block)["n_sources"].max().to_numpy()
    if "exchanges" in d:
        paths = [join_paths(g) for _, g in d[["exchanges", "exchanges_since"]].groupby(block)]
        out["exchanges"], out["exchanges_since"] = [p[0] for p in paths], [p[1] for p in paths]
    out["line_seq"] = out.groupby("taid").cumcount() + 1
    return out


def end_label(row: dict, next_in_line: str, unlisted: set[str]) -> str:
    if row["is_active"]:
        return "active"
    if next_in_line:
        return "ticker_change"
    if row["end_reason"] == "ticker_change" and row["next_ticker"] in unlisted:
        return "moved_to_otc"
    return END_REASON.get(row["end_reason"] or "", "ended_reason_unknown")


def periods_table(labelled: pd.DataFrame, unlisted: set[str] = frozenset()) -> pd.DataFrame:
    d = labelled.sort_values(["taid", "line_seq"]).copy()
    d["next_ticker_same_stock"] = d.groupby("taid")["ticker"].shift(-1).fillna("")
    d["exchange_changed"] = d["exchange_group"] != d.groupby("taid")["exchange_group"].shift(1).fillna(d["exchange_group"])
    d["ended_because"] = [end_label(r, n, unlisted) for r, n in zip(d.to_dict("records"), d["next_ticker_same_stock"])]
    # same ticker again for the same stock is not a ticker change
    same = d["next_ticker_same_stock"] == d["ticker"]
    d.loc[same & ~d["is_active"], "ended_because"] = "listing_gap_same_ticker"
    gap = pd.to_datetime(d.groupby("taid")["valid_from"].shift(-1)) - pd.to_datetime(d["valid_to"].replace("", None))
    d.loc[same & ~d["is_active"] & gap.dt.days.le(SEAM_DAYS), "ended_because"] = "new_sec_number"
    # who held the ticker: order of distinct stocks using the symbol
    t = d.sort_values(["ticker", "valid_from"])
    holder_no, free_before, taken_again = [], [], []
    for _, held in groupby(t[["ticker", "taid", "valid_from", "valid_to"]].to_dict("records"), key=lambda r: r["ticker"]):
        seen: list[str] = []
        prev_end, prev_taid = None, None
        rows = list(held)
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


def first_covered(path: str, group: str) -> str:
    """The first exchange of a path like "NYSE American>NYSE>NASDAQ" that the tables cover. The group of a period is its last one."""
    return next((name for name in (path or "").split(">") if name in COVERED), group)


def stocks_table(p: pd.DataFrame) -> pd.DataFrame:
    g = p.sort_values(["taid", "line_seq"]).groupby("taid", sort=True)
    start = g[["exchanges", "exchange_group"]].first().fillna("")
    out = pd.DataFrame({
        "cik": g["cik"].last(),
        "name": g["issuer_name"].last(),
        "tickers": g["ticker"].apply(lambda s: "|".join(dict.fromkeys(s))),
        "first_ticker": g["ticker"].first(),
        "last_ticker": g["ticker"].last(),
        "n_ticker_changes": g["ended_because"].apply(lambda s: int((s == "ticker_change").sum())),
        "first_exchange": [first_covered(path, group) for path, group in zip(start["exchanges"], start["exchange_group"])],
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
                free_days_before=("ticker_free_days_before", lambda s: s.iloc[0]), is_active=("is_active", "last")).reset_index()
    out["free_days_before"] = out["free_days_before"].astype("Int64")
    return out


def main() -> None:
    src = pd.read_parquet(SOURCE)
    src["valid_to"] = src["valid_to"].fillna("")
    src["issuer_id"] = src["issuer_id"].astype(str)
    src["issuer_name"] = [best_name(n, seen) for n, seen in zip(src["issuer_name"], src["names_seen"])]
    labelled, registry = label_periods(src, REGISTRY, date.today().isoformat(), DECISIONS, CHANGES)
    REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    registry.to_csv(REGISTRY, index=False)
    everything = pd.read_parquet(IDENTITY, columns=["ticker", "exchange_group"])
    listed = set(everything.loc[everything["exchange_group"].isin(["NYSE", "NASDAQ", "NYSE American", "NYSE Arca", "Cboe", "TXSE"]), "ticker"])
    unlisted = {t for t in everything.loc[everything["exchange_group"].eq("OTC"), "ticker"]} - listed
    unlisted |= {t for t in src["next_ticker"].fillna("") if len(t) == 5 and t.endswith("Q")} - listed    # bankrupt
    periods = periods_table(join_seams(cut_overlaps(labelled)), unlisted)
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
