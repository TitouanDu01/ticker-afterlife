"""Index membership table from the files cached in data/raw/indexes/ (no downloads).

    python scripts/build_indexes.py

Sources (all openly licensed; see docs/METHOD.md):
  sp500  fja05680/sp500 dated rosters (MIT, 1996-)        lawcal/sp500-components-history (MIT, CIK)
         WRDS classroom PERMNO spans (1925-2022)          Wikipedia change table (CC BY-SA)
  djia   unliftedq/index-constitution dow30 (MIT, 1924-)
  ndx    jmccarrell/n100tickers yearly files (MIT, 2007-) Wikipedia change table
  sp400, sp600  Wikipedia current list rolled back through its change table

Writes data/release/index_membership.parquet and index_membership_quality.json.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402
import yaml  # noqa: E402

from ticker_afterlife import config, indexes, matching  # noqa: E402

RAW = config.RAW / "indexes"
TODAY = date.today().isoformat()
MIN_DJIA_NAMES, MAX_DJIA_NAMES = 9, 31     # the average had 11-12 stocks before 1916, 20 to 1928, 30 since
CHECK_DAYS = ["2008-06-30", "2012-06-29", "2016-06-30", "2020-06-30", "2024-06-28"]


def sp500_fja() -> pd.DataFrame:
    raw = pd.read_csv(RAW / "fja_snapshots.csv", dtype=str)
    snaps = {r.date: {t for t in (indexes.clean_ticker(x) for x in r.tickers.split(",")) if t}
             for r in raw.itertuples(index=False)}
    return indexes.spans_from_snapshots(snaps, "sp500", "fja05680")


def sp500_lawcal() -> pd.DataFrame:
    raw = pd.read_csv(RAW / "lawcal_sp500.csv", dtype=str).fillna("")
    rows = []
    for r in raw.itertuples(index=False):
        removed = r.date_removed.rstrip("*")
        rows.append({"index": "sp500", "source": "lawcal", "ticker": indexes.clean_ticker(r.symbol), "name": r.name,
                     "cik": r.cik.lstrip("0"), "start_date": r.date_added.rstrip("*"),
                     # date_removed is the first day outside the index
                     "end_date": indexes._day_before(removed) if removed else "",
                     "start_basis": indexes.APPROX if r.date_added.endswith("*") else indexes.EXACT,
                     "end_basis": "" if not removed else
                     indexes.APPROX if r.date_removed.endswith("*") else indexes.EXACT})
    return indexes.frame(rows)


def sp500_wrds() -> pd.DataFrame:
    raw = pd.read_parquet(config.OUT / "ref_wrds_sp500.parquet")
    first, last = raw["sp500_start"].min(), raw["sp500_end"].max()
    # the table stops at `last` (2022): a span reaching it is right-censored there, not "still a member"
    rows = [{"index": "sp500", "source": "wrds_classroom", "ticker": r.tickers, "name": r.names, "permno": r.permno,
             "start_date": r.sp500_start, "end_date": r.sp500_end,
             "start_basis": indexes.CENSORED if r.sp500_start == first else indexes.EXACT,
             "end_basis": "source_ends" if r.sp500_end >= last else indexes.EXACT}
            for r in raw.itertuples(index=False)]
    return indexes.frame(rows)


def djia_unliftedq() -> pd.DataFrame:
    raw = pd.read_csv(RAW / "unliftedq_dow30.csv", dtype=str, encoding="utf-8-sig").fillna("")
    rows = [{"index": "djia", "source": "unliftedq", "ticker": indexes.clean_ticker(r[0]), "name": r[1],
             "start_date": r[2], "end_date": indexes._day_before(r[3]) if r[3] else "",
             "start_basis": indexes.EXACT, "end_basis": indexes.EXACT if r[3] else ""}
            for r in raw.itertuples(index=False) if r[0]]
    return indexes.frame(rows)


def djia_wikipedia(tickers_by_name: dict[str, str]) -> pd.DataFrame:
    """Full DJIA roster at each change since 1884 (company names, no tickers).
    The ticker is filled only where unliftedq has the same normalized name."""
    from bs4 import BeautifulSoup
    page = RAW / "wiki_Historical_components_of_the_Dow_Jones_Industrial_Average.html"
    soup = BeautifulSoup(page.read_text(encoding="utf-8"), "html.parser")
    snaps, label = {}, {}
    for head in soup.find_all(["h2", "h3"]):
        day = pd.to_datetime(head.get_text(strip=True), errors="coerce", format="%B %d, %Y")
        table = head.find_next("table")
        if pd.isna(day) or table is None:
            continue
        names = set()
        cells = []
        for tr in table.find_all("tr"):
            if "Dropped from" in tr.get_text():      # the rows below list the removed companies
                break
            cells.extend(tr.find_all("td"))
        for cell in cells:
            text = re.sub(r"[^A-Za-z0-9.)]+$", "", cell.get_text(" ", strip=True)).strip()   # change arrows
            if len(text) > 2 and len(text) < 80:
                key = matching.normalize_name(text)
                names.add(key)
                label.setdefault(key, text)
        if MIN_DJIA_NAMES <= len(names) <= MAX_DJIA_NAMES:
            snaps[day.date().isoformat()] = names
    out = indexes.spans_from_snapshots(snaps, "djia", "wikipedia")
    out["name"] = out["ticker"].map(label)
    out["ticker"] = out["ticker"].map(tickers_by_name).fillna("")
    return out


def ndx_jmccarrell() -> tuple[pd.DataFrame, dict]:
    years = {int(p.stem): yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted((RAW / "n100").glob("*.yaml"))}
    first = min(years)
    clean = lambda items: {t for t in (indexes.clean_ticker(str(x)) for x in items or []) if t}  # noqa: E731
    changes = []
    for doc in years.values():
        for day, change in (doc.get("changes") or {}).items():
            change = change or {}
            changes.append((str(day), clean(change.get("difference")), clean(change.get("union"))))
    snaps = indexes.snapshots_from_changes(f"{first}-01-01", clean(years[first]["tickers_on_Jan_1"]), changes)
    # each later file restates the 1 January roster: use it to check the replay
    mismatches = {}
    for year, doc in years.items():
        if year == first:
            continue
        before = [d for d in sorted(snaps) if d < f"{year}-01-01"]
        diff = snaps[before[-1]] ^ clean(doc["tickers_on_Jan_1"])
        if diff:
            mismatches[str(year)] = sorted(diff)
    return indexes.spans_from_snapshots(snaps, "ndx", "jmccarrell"), mismatches


def _wiki_tables(page: str) -> list[pd.DataFrame]:
    return pd.read_html(RAW / f"wiki_{page}.html")


def _events(table: pd.DataFrame) -> list[tuple[str, str, str, str, str]]:
    table = table.copy()
    table.columns = ["date", "add_t", "add_n", "rem_t", "rem_n"] + [f"x{i}" for i in range(table.shape[1] - 5)]
    when = pd.to_datetime(table["date"].astype(str).str.split("[").str[0], errors="coerce")
    out = []
    for day, r in zip(when, table.itertuples(index=False)):
        if pd.isna(day):
            continue
        name = lambda v: v.split("[")[0].strip() if isinstance(v, str) else ""  # noqa: E731
        out.append((day.date().isoformat(), indexes.clean_ticker(r.add_t), name(r.add_n),
                    indexes.clean_ticker(r.rem_t), name(r.rem_n)))
    return out


def wikipedia(index: str, list_page: str, events_page: str, list_at: int, events_at: int) -> pd.DataFrame:
    current = _wiki_tables(list_page)[list_at]
    sym = "Symbol" if "Symbol" in current.columns else "Ticker"
    name = "Security" if "Security" in current.columns else "Company"
    roster = {indexes.clean_ticker(t): n for t, n in zip(current[sym], current[name]) if indexes.clean_ticker(t)}
    out = indexes.spans_from_events(roster, _events(_wiki_tables(events_page)[events_at]), index, "wikipedia", TODAY)
    if "CIK" in current.columns:
        cik = {indexes.clean_ticker(t): str(c) for t, c in zip(current[sym], current["CIK"])}
        out.loc[out["end_date"].eq(""), "cik"] = out.loc[out["end_date"].eq(""), "ticker"].map(cik).fillna("")
    return out


def _resolve_wrds_ticker(table: pd.DataFrame, identity: pd.DataFrame) -> pd.DataFrame:
    """A WRDS row lists every ticker the PERMNO used; keep the one whose identity period fits the span."""
    by_ticker = dict(tuple(identity.groupby("ticker")))
    wrds = table["source"].eq("wrds_classroom")
    picks = []
    for row in table[wrds].itertuples(index=False):
        options = [t for t in (indexes.clean_ticker(x) for x in row.ticker.split(",")) if t]
        fits = [t for t in options if t in by_ticker
                and indexes._best_identity(row, by_ticker[t], TODAY)[0] is not None]
        picks.append((fits or options or [""])[0])
    out = table.copy()
    out.loc[wrds, "ticker"] = picks
    return out


def agreement(table: pd.DataFrame, index: str, a: str, b: str) -> dict:
    out = {}
    for day in CHECK_DAYS:
        x = set(indexes.members(table, index, day, a)["ticker"])
        y = set(indexes.members(table, index, day, b)["ticker"])
        if x and y:
            out[day] = {"n_" + a: len(x), "n_" + b: len(y), "common": len(x & y),
                        "only_" + a: sorted(x - y)[:15], "only_" + b: sorted(y - x)[:15]}
    return out


def main() -> None:
    ndx, ndx_mismatch = ndx_jmccarrell()
    dow = djia_unliftedq()
    dow_names = {matching.normalize_name(n): t for t, n in zip(dow["ticker"], dow["name"])}
    parts = [sp500_fja(), sp500_lawcal(), sp500_wrds(), dow, djia_wikipedia(dow_names), ndx,
             wikipedia("sp500", "List_of_SandP_500_companies", "Historical_components_of_the_SandP_500", 0, 0),
             wikipedia("sp400", "List_of_SandP_400_companies", "List_of_SandP_400_companies", 0, 1),
             wikipedia("sp600", "List_of_SandP_600_companies", "List_of_SandP_600_companies", 0, 1),
             wikipedia("ndx", "List_of_NASDAQ-100_companies", "Historical_components_of_the_Nasdaq-100", 0, 0)]
    table = pd.concat(parts, ignore_index=True)
    identity = pd.read_parquet(config.OUT / "identity.parquet")
    table = indexes.attach_issuers(_resolve_wrds_ticker(table, identity), identity)
    config.write_parquet_atomic(table, config.OUT / "index_membership.parquet")

    summary = (table.assign(resolved=table["issuer_id"].ne(""), current=table["end_date"].eq(""),
                            censored=table["start_basis"].eq(indexes.CENSORED))
               .groupby(["index", "source"])
               .agg(spans=("ticker", "size"), tickers=("ticker", "nunique"), first=("start_date", "min"),
                    current=("current", "sum"), left_censored=("censored", "sum"), resolved=("resolved", "mean")))
    print(table["issuer_basis"].value_counts().to_string())
    post2003 = table[table["end_date"].eq("") | (table["end_date"] >= "2004-01-01")]
    quality = {"built": TODAY, "rows": len(table),
               "summary": summary.reset_index().to_dict("records"),
               "issuer_resolved_share_spans_alive_after_2003": round(float(post2003["issuer_id"].ne("").mean()), 4),
               "ndx_jan1_roster_mismatches": ndx_mismatch,
               "sp500_fja_vs_lawcal": agreement(table, "sp500", "fja05680", "lawcal"),
               "sp500_fja_vs_wikipedia": agreement(table, "sp500", "fja05680", "wikipedia"),
               "ndx_jmccarrell_vs_wikipedia": agreement(table, "ndx", "jmccarrell", "wikipedia")}
    (config.OUT / "index_membership_quality.json").write_text(json.dumps(quality, indent=2, default=str),
                                                               encoding="utf-8")
    print(summary.to_string())
    print("resolved share (spans alive after 2003):", quality["issuer_resolved_share_spans_alive_after_2003"])
    print("ndx Jan-1 mismatches:", {k: v[:8] for k, v in ndx_mismatch.items()})
    for key in ("sp500_fja_vs_lawcal", "sp500_fja_vs_wikipedia", "ndx_jmccarrell_vs_wikipedia"):
        print(key, {d: {k: v for k, v in r.items() if not k.startswith("only")} for d, r in quality[key].items()})


if __name__ == "__main__":
    main()
