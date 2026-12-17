"""Backfill the extra sources (see sources/extra.py).

    python scripts/backfill_extra.py --part finra_archive   # 2010-2018 OTC Daily Lists
    python scripts/backfill_extra.py --part tiingo
    python scripts/backfill_extra.py --part alpaca          # needs APCA_API_KEY_ID / SECRET
    python scripts/backfill_extra.py --part wikidata
    python scripts/backfill_extra.py --part rr              # weekly 2021 -> 2026 lists
"""
from __future__ import annotations

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife import config, events, http, runs  # noqa: E402
from ticker_afterlife.sources import extra  # noqa: E402

TODAY = date.today()


def finra_archive() -> None:
    total = 0
    for year in range(2010, 2015):
        frames = [extra.parse_finra_archive(t) for t in extra.finra_archive_year_zip(year)]
        if frames:
            total += events.upsert("finra_daily_list", pd.concat(frames, ignore_index=True).assign(source=""))
        print(f"finra archive {year}: {total} new events so far", flush=True)
    day, batch = date(2014, 9, 1), []
    while day <= date(2018, 12, 21):
        if day.weekday() < 5:
            try:
                text = extra.finra_archive_day(day)
            except http.FetchError as exc:
                print(f"  skip {day}: {exc}", flush=True)
                text = None
            if text:
                batch.append(extra.parse_finra_archive(text))
        if day.day == 1 and batch:
            total += events.upsert("finra_daily_list", pd.concat(batch, ignore_index=True))
            batch = []
            print(f"finra archive {day}: {total} new events so far", flush=True)
        day += timedelta(days=1)
    if batch:
        total += events.upsert("finra_daily_list", pd.concat(batch, ignore_index=True))
    print(f"finra archive: {total} new events", flush=True)


def tiingo() -> None:
    frame = extra.tiingo_tickers()
    frame.to_parquet(config.RAW / "tiingo_supported_tickers.parquet", index=False)
    config.write_parquet_atomic(frame, config.OUT / "tiingo_coverage.parquet")
    n = events.upsert("tiingo", extra.tiingo_events(frame, TODAY))
    print(f"tiingo: {len(frame)} US ticker lifetimes, {n} new events", flush=True)


def alpaca() -> None:
    n = 0
    for year in range(2016, TODAY.year + 1):
        frame = extra.alpaca_symbol_changes(f"{year}-01-01", min(f"{year}-12-31", TODAY.isoformat()))
        n += events.upsert("alpaca_actions", frame)
        print(f"alpaca {year}: {len(frame)} symbol changes", flush=True)
    print(f"alpaca: {n} new events", flush=True)


def wikidata() -> None:
    frame = extra.wikidata_listings()
    frame.to_parquet(config.OUT / "wikidata_listings.parquet", index=False)
    n = events.upsert("wikidata", extra.wikidata_events(frame))
    print(f"wikidata: {len(frame)} listings ({(frame['cik'] != '').sum()} with CIK), {n} new events", flush=True)


def rr() -> None:
    folder = config.RAW / "snap" / "rr_symbols"
    folder.mkdir(parents=True, exist_ok=True)
    commits = sorted(extra.rr_commits())
    kept, last = [], None
    for day, sha in commits:                       # one commit per 7 days
        d = date.fromisoformat(day)
        if last is None or (d - last).days >= 7:
            kept.append((day, sha))
            last = d
    print(f"rr: {len(commits)} commits, {len(kept)} weekly kept", flush=True)
    for day, sha in kept:
        path = folder / f"{day}.parquet"
        if path.exists():
            continue
        frame = extra.rr_snapshot(sha)
        if len(frame) >= 500:
            frame.to_parquet(path, index=False)
    snaps = {p.stem: pd.read_parquet(p) for p in sorted(folder.glob("*.parquet"))}
    runs.compile_source("rr_symbols", snaps)
    print(f"rr: {len(snaps)} snapshots compiled", flush=True)


def ritter() -> None:
    frame = extra.ritter_ipos()
    frame.to_parquet(config.OUT / "ritter_ipos.parquet", index=False)
    n = events.upsert("ritter_ipos", extra.ritter_events(frame))
    print(f"ritter: {len(frame)} IPOs ({frame['date'].min()} .. {frame['date'].max()}), {n} new events", flush=True)


def nasdaq_cross() -> None:
    folder = config.RAW / "snap" / "nasdaq_cross"
    folder.mkdir(parents=True, exist_ok=True)
    for path in extra.nasdaq_cross_files():
        stamp = path[-12:-4]
        day = f"{stamp[4:]}-{stamp[:2]}-{stamp[2:4]}"
        if (folder / f"{day}.parquet").exists():
            continue
        try:
            day, frame = extra.nasdaq_cross_fetch(path)
        except Exception as exc:                       # noqa: BLE001  one bad file is skipped
            print(f"  skip {path}: {type(exc).__name__}", flush=True)
            continue
        if len(frame) >= 500:
            frame.to_parquet(folder / f"{day}.parquet", index=False)
    snaps = {p.stem: pd.read_parquet(p) for p in sorted(folder.glob("*.parquet"))}
    runs.compile_source("nasdaq_cross", snaps)
    print(f"nasdaq_cross: {len(snaps)} daily lists compiled", flush=True)


def references() -> None:
    ql, ro = extra.quantlodge_changes(), extra.royelee_observations()
    ql.to_parquet(config.OUT / "ref_quantlodge_changes.parquet", index=False)
    ro.to_parquet(config.OUT / "ref_royelee_observations.parquet", index=False)
    print(f"references: Quant-Lodge {len(ql)} old->new pairs, royelee {len(ro)} mapped observations", flush=True)


EFTS_MIN_HITS, EFTS_MIN_SHARE = 2, 0.4


def edgar_fts() -> None:
    """Resolve tickers alive in 2001-2003 (Tiingo / Ritter) to a CIK via SEC full-text search."""
    tiingo = pd.read_parquet(config.RAW / "tiingo_supported_tickers.parquet")
    tiingo = tiingo[tiingo["exchange"].isin(["NYSE", "NASDAQ", "AMEX", "NYSE MKT", "NYSE ARCA"])]
    out_path = config.RAW / "edgar_fts_owners.parquet"
    done = pd.read_parquet(out_path) if out_path.exists() else pd.DataFrame(columns=["ticker", "year"])
    seen = set(zip(done["ticker"], done["year"].astype(int)))
    rows = done.to_dict("records")
    todo = []
    for year in (2001, 2002, 2003):
        alive = tiingo[(tiingo["startDate"] <= f"{year}-12-31") &
                       ((tiingo["endDate"] == "") | (tiingo["endDate"] >= f"{year}-01-01"))]
        todo += [(t, year) for t in sorted(set(alive["ticker"])) if len(t) >= 3 and "." not in t
                 and (t, year) not in seen]
    print(f"edgar_fts: {len(todo)} (ticker, year) queries to run", flush=True)
    for i, (t, year) in enumerate(todo, 1):
        try:
            res = extra.edgar_ticker_owner(t, year)
        except http.FetchError as exc:
            print(f"  skip {t} {year}: {exc}", flush=True)
            continue
        rows.append({"ticker": t, "year": year, **(res or {"cik": "", "name": "", "hits": 0, "share": 0.0})})
        if i % 500 == 0:
            pd.DataFrame(rows).to_parquet(out_path, index=False)
            print(f"  {i}/{len(todo)}", flush=True)
    frame = pd.DataFrame(rows)
    frame.to_parquet(out_path, index=False)
    ok = frame[(frame["hits"] >= EFTS_MIN_HITS) & (frame["share"] >= EFTS_MIN_SHARE) & (frame["cik"] != "")]
    snaps = {}
    for year in (2001, 2002, 2003):
        y = ok[ok["year"] == year]
        snaps[f"{year}-07-01"] = pd.DataFrame({"ticker": y["ticker"], "cik": y["cik"], "name": y["name"],
                                              "exchange": "", "sec_type": "", "figi": ""})
    runs.compile_source("edgar_fts", snaps)
    print(f"edgar_fts: {len(ok)} confident owners compiled", flush=True)


def old_lists() -> None:
    wrds = extra.wrds_sp500()
    wrds.to_parquet(config.OUT / "ref_wrds_sp500.parquet", index=False)
    fja = extra.fja_sp500()
    fja.to_parquet(config.OUT / "ref_fja_sp500.parquet", index=False)
    print(f"old_lists: fja05680 S&P 500 {len(fja)} ticker spans ({fja['start_date'].min()}..)", flush=True)
    cmu = extra.cmu_2008()
    runs.compile_source("cmu_2008", {"2008-01-15": cmu})
    print(f"old_lists: WRDS S&P 500 {len(wrds)} PERMNOs ({wrds['sp500_start'].min()}..), CMU 2008 {len(cmu)} symbols",
          flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", choices=["finra_archive", "tiingo", "alpaca", "wikidata", "rr", "ritter", "nasdaq_cross", "references", "edgar_fts", "old_lists"], required=True)
    part = ap.parse_args().part
    globals()[part]()
    print(f"exit backfill_extra {part} done", flush=True)


if __name__ == "__main__":
    main()
