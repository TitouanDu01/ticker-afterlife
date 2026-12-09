"""Daily update (run by GitHub Actions; also works locally).

1. SEC company_tickers_exchange.json and Nasdaq Trader directory: today's copy,
   plus any missed days recovered from US Markets TimeMachine.
2. Massive snapshot of active tickers + newly delisted tickers (if a key is set).
3. Events: Nasdaq symbol changes, FINRA daily list, SEC Form 25/15 daily index.
4. Rebuild the identity database, write the change log and status.

Each step is isolated: one failing source is logged and the others still run.
The run fails (exit 1) only if every snapshot source failed.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ticker_afterlife import build, config, events, http, runs, quality  # noqa: E402
from ticker_afterlife.sources import archives, extra, finra, massive, nasdaq, sec, supplemental  # noqa: E402

TODAY = datetime.now(timezone.utc).date()
LOOKBACK_DAYS = 14          # how far back to recover missed days / events
log: list[str] = []


def say(msg: str) -> None:
    print(msg, flush=True)
    log.append(msg)


def _safe(text: str) -> str:
    text = re.sub(r"https?://\S+", "[URL]", text)
    text = re.sub(r"[\w.+-]+@[\w.-]+", "[email]", text)
    text = re.sub(r"(?i)(api[_-]?key|token|secret|password)\s*[=:]\s*[^&\s,;]+", r"\1=***", text)
    return text[:200]


def step(name: str, fn) -> bool:
    try:
        fn()
        return True
    except Exception as exc:                                    # keep other sources running
        # this text goes into docs/STATUS.md (committed): keep it free of URLs and keys
        say(f"FAILED {name}: {type(exc).__name__}: {_safe(str(exc))}")
        return False


def _last(source: str) -> str | None:
    dates = runs.load_state().get(source, {}).get("dates", [])
    return dates[-1] if dates else None


def snapshot_source(source: str, tm: tuple[str, str], parser, live_fetch) -> None:
    last = _last(source)
    start = max(date.fromisoformat(last) + timedelta(days=1) if last else TODAY,
                TODAY - timedelta(days=LOOKBACK_DAYS))
    d = start
    while d < TODAY:                                            # recover missed days
        try:
            payload = archives.timemachine_fetch(tm[0], tm[1], d)
            frame = parser(payload) if payload is not None else None
        except Exception as exc:                                # one bad day must not stop the rest
            say(f"{source}: could not recover {d}: {type(exc).__name__}")
            frame = None
        if frame is not None and len(frame) >= 500 and runs.add_snapshot(source, d.isoformat(), frame):
            say(f"{source}: recovered {d} from TimeMachine ({len(frame)} rows)")
        d += timedelta(days=1)
    frame = live_fetch()
    if len(frame) < 500:
        raise RuntimeError(f"{source}: live file has only {len(frame)} rows")
    if runs.add_snapshot(source, TODAY.isoformat(), frame):
        say(f"{source}: {TODAY} stored ({len(frame)} rows)")


def massive_step() -> None:
    if not config.massive_key():
        say("massive: no key, skipped")
        return
    if _last("massive_daily") != TODAY.isoformat():
        frame = massive.normalize(massive.snapshot(TODAY.isoformat()))
        if len(frame) < 5000:          # a cut-off reply would close thousands of runs
            raise http.FetchError(f"massive_daily: only {len(frame)} tickers, not stored")
        runs.add_snapshot("massive_daily", TODAY.isoformat(), frame)
        say(f"massive_daily: {len(frame)} tickers")
    # Going forward, a ticker leaving the daily active list ends its run (last_seen),
    # so the slow full "inactive" listing is only needed once, in the backfill.


def _days_to_do(key: str) -> list[date]:
    state = runs.load_state()
    last = state.get(key, {}).get("last")
    # Replay a rolling overlap: publishers can correct yesterday's events after
    # the checkpoint was saved, or publish an index late after a transient 404.
    start = min(date.fromisoformat(last) + timedelta(days=1), TODAY - timedelta(days=LOOKBACK_DAYS)) if last else TODAY - timedelta(days=LOOKBACK_DAYS)
    start = max(start, TODAY - timedelta(days=LOOKBACK_DAYS * 4))
    return [start + timedelta(days=i) for i in range((TODAY - start).days + 1)]


def _mark_done(key: str, day: date) -> None:
    state = runs.load_state()
    state.setdefault(key, {})["last"] = day.isoformat()
    runs.save_state(state)


def finra_step() -> None:
    n = 0
    for d in _days_to_do("finra_daily_list"):
        if d.weekday() < 5:
            n += events.upsert("finra_daily_list", finra.fetch_day(d.isoformat()))
        if d < TODAY:                       # today's list may still grow: redo tomorrow
            _mark_done("finra_daily_list", d)
    say(f"finra_daily_list: {n} new events")


def sec_index_step() -> None:
    n = 0
    for d in _days_to_do("sec_daily_index"):
        if d.weekday() < 5 and d < TODAY:   # the index for a day is complete the next day
            n += events.upsert("sec_forms", sec.fetch_daily_form_index(d))
            _mark_done("sec_daily_index", d)
    say(f"sec_forms: {n} new Form 25/15 events")


def nasdaq_changes_step() -> None:
    frame = nasdaq.fetch_symbol_changes().assign(event_type="symbol_change").rename(columns={"name": "new_name"})
    say(f"nasdaq_symbol_changes: {events.upsert('nasdaq_symbol_changes', frame)} new")


def eoddata_step() -> None:
    """eoddata.com shows the last ~2 weeks of symbol changes; keep them every day."""
    if not (Path(__file__).resolve().parent / "backfill_change_pages.py").exists():
        say("eoddata: optional parser unavailable, skipped")
        return
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from backfill_change_pages import parse_eoddata
    page = http.get("https://www.eoddata.com/symbolchanges.aspx", headers={"User-Agent": config.BROWSER_UA}).content
    frame = parse_eoddata(page)
    if frame.empty:
        raise ValueError("eoddata symbol-change page: no rows parsed (format change?)")
    ev = pd.DataFrame({"date": frame["date"], "event_type": "symbol_change", "old_ticker": frame["old_ticker"],
                       "new_ticker": frame["new_ticker"], "reason": "eoddata live page"})
    say(f"eoddata: {len(frame)} recent changes, {events.upsert('change_pages', ev)} new")


def tiingo_step() -> None:
    frame = extra.tiingo_tickers()
    config.write_parquet_atomic(frame, config.RAW / "tiingo_supported_tickers.parquet")
    config.write_parquet_atomic(frame, config.OUT / "tiingo_coverage.parquet")
    say(f"tiingo: {events.upsert('tiingo', extra.tiingo_events(frame, TODAY))} new events")


def kibot_step() -> None:
    """Refresh attributed inventory weekly; never manufacture identity claims."""
    path = config.OUT / "supplemental_inventory.parquet"
    if path.exists() and TODAY.weekday() != 0:
        say("kibot: weekly inventory refresh runs on Mondays")
        return
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    parts = [supplemental.kibot_inventory(universe, stamp) for universe in ("all", "delisted")]
    if any(len(f) < 1000 for f in parts):
        raise ValueError("Kibot inventory unexpectedly small; existing evidence retained")
    inventory = pd.concat(parts, ignore_index=True).drop_duplicates()
    if path.exists():
        previous = pd.read_parquet(path)
        if inventory['ticker'].nunique() < .8 * previous['ticker'].nunique():
            raise ValueError("Kibot universe lost over 20%; existing evidence retained")
    config.write_parquet_atomic(inventory, path)
    config.write_parquet_atomic(supplemental.inventory_evidence(inventory), config.OUT / "additional_listings.parquet")
    say(f"kibot: {len(inventory)} attributed equity inventory records")


def alpaca_step() -> None:
    if extra.alpaca_keys() is None:
        say("alpaca: no keys, skipped")
        return
    start = (TODAY - timedelta(days=LOOKBACK_DAYS)).isoformat()
    say(f"alpaca_actions: {events.upsert('alpaca_actions', extra.alpaca_symbol_changes(start, TODAY.isoformat()))} new")


def rr_step() -> None:
    frame = extra.rr_snapshot("main")
    if len(frame) < 500:
        raise RuntimeError(f"rr_symbols: only {len(frame)} rows")
    if runs.add_snapshot("rr_symbols", TODAY.isoformat(), frame):
        say(f"rr_symbols: {TODAY} stored ({len(frame)} rows)")


def trading_days_step() -> None:
    """Days tickers were seen trading: Nasdaq Reg SHO lists and FINRA short-volume files."""
    import backfill_finra_shvol
    import backfill_regsho
    import compile_regsho
    def regsho() -> None:
        say(f"regsho: {backfill_regsho.update_recent()} new daily lists")
        compile_regsho.main()

    def finra_shvol() -> None:
        backfill_finra_shvol.main()
        say("finra_shvol: traded-day runs updated")

    step("regsho", regsho)                 # two unrelated publishers: one failing must not stop the other
    step("finra_shvol", finra_shvol)


def change_log(old: pd.DataFrame, new: pd.DataFrame) -> pd.DataFrame:
    """Segments that appeared or closed since the previous build."""
    key = ["ticker", "issuer_id", "segment"]
    if old.empty or "segment" not in old:
        return pd.DataFrame()
    old = old.drop_duplicates(key)
    new = new.drop_duplicates(key)
    o = old.set_index(key)
    n = new.set_index(key)
    added = n.loc[n.index.difference(o.index)].reset_index().assign(change="new_segment")
    both = n.index.intersection(o.index)
    closed = n.loc[both][o.loc[both, "is_active"].to_numpy() & ~n.loc[both, "is_active"].to_numpy()]
    closed = closed.reset_index().assign(change="segment_closed")
    cols = ["change", "ticker", "issuer_name", "cik", "valid_from", "valid_to", "end_reason", "next_ticker"]
    out = pd.concat([added, closed], ignore_index=True)
    return out.reindex(columns=cols).assign(detected=TODAY.isoformat())


def main() -> int:
    log.clear()
    ok = [
        step("sec_daily", lambda: snapshot_source(
            "sec_daily", ("edgar", "company_tickers_exchange"), sec.parse_company_tickers, sec.fetch_tickers_exchange)),
        step("nasdaq_daily", lambda: snapshot_source(
            "nasdaq_daily", ("nasdaq", "nasdaqtraded"), nasdaq.parse_symdir, nasdaq.fetch_traded)),
        step("massive", massive_step),
    ]
    step("nasdaq_symbol_changes", nasdaq_changes_step)
    step("finra_daily_list", finra_step)
    step("sec_forms", sec_index_step)
    step("eoddata_changes", eoddata_step)
    step("tiingo", tiingo_step)
    step("kibot_inventory", kibot_step)
    step("alpaca_actions", alpaca_step)
    step("rr_symbols", rr_step)
    step("trading_days", trading_days_step)

    old_path = config.OUT / "identity.parquet"
    old = pd.read_parquet(old_path) if old_path.exists() else pd.DataFrame()
    tables = build.build()
    report = quality.audit_tables(tables)
    if not report["passed"]:
        raise RuntimeError(f"Release invariant checks failed ({report['errors']} errors); prior release retained")
    build.write(tables)
    changes = change_log(old, tables["identity"])
    if not changes.empty:
        path = config.OUT / "changes.csv"
        prior = pd.read_csv(path, dtype=str) if path.exists() else pd.DataFrame()
        pd.concat([prior, changes.astype(str)], ignore_index=True).to_csv(path, index=False)
    status = {
        "updated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "identity_rows": int(len(tables["identity"])), "tickers": int(len(tables["tickers"])),
        "reused_tickers": int(tables["tickers"]["reused"].sum()),
        "active_segments": int(tables["identity"]["is_active"].sum()),
        "events": int(len(tables["events"])), "changes_today": int(len(changes)), "log": log,
    }
    (config.STATE / "last_update.json").write_text(json.dumps(status, indent=1))
    say(f"build: {status['identity_rows']} identity rows, {status['tickers']} tickers, "
        f"{len(changes)} changes")
    return 0 if any(ok[:2]) else 1


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.exit(main())
