"""A bounded, sourced security/venue layer, separate from issuer resolution.

The curated records are worked examples, not an exhaustive security master or
an independent evaluation set. ``security_line_id`` is a project-local label;
it is deliberately neither a CIK nor a claimed permanent market identifier.
Daily episodes exclude intraday cancellation days. Their end can be a review
cutoff, so it must not be interpreted as a delisting or disappearance.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd

from . import config, symbols

REFERENCE_NAME = "security_lifecycle.json"
EVENT_TYPES = {"trading_suspension", "symbol_change", "exchange_delisting",
               "security_cancellation", "security_conversion", "security_issuance", "symbol_deletion",
               "trading_start", "registration"}
PRIMARY_HOSTS = {"www.sec.gov", "www.finra.org", "infomemo.theocc.com", "nasdaqtrader.com",
                 "www.nasdaqtrader.com", "newsroom.hertz.com", "s2.q4cdn.com", "www.nyse.com", "ftp.nyse.com"}
EVENT_COLUMNS = ["event_id", "security_line_id", "related_security_line_id", "cik", "issuer_name", "security_class", "cusip",
                 "event_type", "ticker", "new_ticker", "venue", "effective_date", "effective_time",
                 "effective_timezone", "time_basis", "published_date", "publication_basis",
                 "source_id", "source_url", "source_locator", "fact_summary", "reviewed_on"]
EPISODE_COLUMNS = ["episode_id", "security_line_id", "cik", "issuer_name", "security_class", "cusip", "ticker", "venue",
                   "valid_from", "valid_through", "start_basis", "end_basis", "source_ids",
                   "source_urls", "evidence_available_from", "reviewed_on", "scope_note"]


def _date(value, *, optional=False) -> str:
    if optional and (value is None or (isinstance(value, str) and value == "")):
        return ""
    if not isinstance(value, str):
        raise ValueError("security dates must be ISO calendar-date strings")
    try:
        stamp = pd.Timestamp(value)
    except (ValueError, TypeError):
        raise ValueError("security dates must be ISO calendar-date strings") from None
    if pd.isna(stamp) or stamp.date().isoformat() != value:
        raise ValueError("security dates must be ISO calendar-date strings")
    return value


def _url(value: str) -> bool:
    if not isinstance(value, str):
        return False
    parsed = urlparse(value)
    primary = (parsed.hostname in PRIMARY_HOSTS
               and (parsed.hostname != "s2.q4cdn.com" or parsed.path.startswith("/154085107/"))
               and (parsed.hostname != "ftp.nyse.com" or parsed.path.startswith("/ShortData/")))
    return parsed.scheme == "https" and primary and not parsed.username and not parsed.password


def validate_reference(reference: dict) -> dict:
    """Fail closed on unsupported types, guessed publication dates and broken links."""
    if reference.get("schema_version") != 1:
        raise ValueError("unsupported security reference schema")
    if reference.get("reference_role") != "curated_production_facts_not_independent_benchmark":
        raise ValueError("security reference must identify its non-independent role")
    _date(reference.get("reviewed_on"))
    sources = reference.get("sources", {})
    lines = reference.get("security_lines", {})
    if not sources or not lines:
        raise ValueError("security sources and distinct security lines are required")
    for source in sources.values():
        if not _url(source.get("url", "")):
            raise ValueError("security facts require attributed HTTPS source URLs")
        _date(source.get("published_date"), optional=True)
        if not source.get("publication_basis"):
            raise ValueError("known and unknown publication dates require their meaning")
    for key, line in lines.items():
        if not key.startswith("local:") or not line.get("cik", "").isdigit() or int(line["cik"]) <= 0:
            raise ValueError("security line IDs must be local labels with an explicit issuer CIK")
        if line.get("identifier_basis") != "project_local_nonpermanent_label":
            raise ValueError("local security labels must not claim to be permanent IDs")
        if line.get("cusip") and (not isinstance(line["cusip"], str) or not re.fullmatch(r"[A-Z0-9*@#]{9}", line["cusip"])):
            raise ValueError("CUSIPs must be retained as nine-character strings")
    event_ids = set()
    for event in reference.get("events", []):
        key = event.get("event_id")
        if not key or key in event_ids:
            raise ValueError("security event IDs must be unique")
        event_ids.add(key)
        if event.get("security_line_id") not in lines or event.get("source_id") not in sources:
            raise ValueError("security event references an unknown line or source")
        related = event.get("related_security_line_id", "")
        if related and related not in lines:
            raise ValueError("security event references an unknown related line")
        if event.get("event_type") not in EVENT_TYPES:
            raise ValueError("unsupported security event type")
        _date(event.get("effective_date"))
        for field in ("ticker", "new_ticker"):
            ticker = event.get(field, "")
            if ticker and symbols.canonical(ticker) != ticker:
                raise ValueError("security event ticker is not canonical")
        if event.get("effective_time"):
            if not event.get("effective_timezone") or event.get("time_basis") != "publisher_exact_time":
                raise ValueError("intraday event time needs exact publisher attribution and timezone")
            try:
                import datetime
                datetime.time.fromisoformat(event["effective_time"])
            except ValueError:
                raise ValueError("invalid security event time") from None
        if not event.get("fact_summary") or not event.get("source_locator"):
            raise ValueError("security facts need a factual summary and source locator")
    episode_ids = set()
    for episode in reference.get("episodes", []):
        key = episode.get("episode_id")
        if not key or key in episode_ids:
            raise ValueError("security episode IDs must be unique")
        episode_ids.add(key)
        if episode.get("security_line_id") not in lines:
            raise ValueError("security episode references an unknown line")
        start, end = _date(episode.get("valid_from")), _date(episode.get("valid_through"))
        if end < start or not episode.get("end_basis"):
            raise ValueError("security episodes require a bounded, explained end")
        if not episode.get("source_ids") or any(s not in sources for s in episode["source_ids"]):
            raise ValueError("security episodes require known source IDs")
        available = _date(episode.get("evidence_available_from"), optional=True)
        dates = [sources[s].get("published_date", "") for s in episode["source_ids"]]
        if available and (not all(dates) or available < max(dates)):
            raise ValueError("episode availability must not predate any supporting source")
        if not episode.get("ticker") or symbols.canonical(episode["ticker"]) != episode["ticker"]:
            raise ValueError("security episode ticker is not canonical")
    for gap in reference.get("symbol_gaps", []):
        if (not gap.get("cik", "").isdigit() or not gap.get("ticker")
                or _date(gap.get("valid_through")) < _date(gap.get("valid_from"))):
            raise ValueError("symbol gaps require issuer scope and bounded dates")
        if not gap.get("source_ids") or any(s not in sources for s in gap["source_ids"]):
            raise ValueError("symbol gaps need source attribution")
        if gap.get("scope") != "reviewed_issuer_only_not_global_ticker_absence":
            raise ValueError("symbol gaps cannot claim global ticker absence")
        if symbols.canonical(gap["ticker"]) != gap["ticker"]:
            raise ValueError("symbol gap ticker must be canonical")
        if gap["cik"] not in {line["cik"] for line in lines.values()}:
            raise ValueError("symbol gap must refer to an explicitly reviewed issuer")
        if gap["valid_through"] > reference["reviewed_on"]:
            raise ValueError("symbol gaps cannot assert future ticker non-use")
    for i, left in enumerate(reference.get("episodes", [])):
        for right in reference["episodes"][i+1:]:
            if (left["security_line_id"] == right["security_line_id"] and left["venue"] == right["venue"]
                    and left["valid_from"] <= right["valid_through"]
                    and right["valid_from"] <= left["valid_through"]):
                raise ValueError("security episodes overlap for the same local line and venue")
    return reference


def load_reference(path: str | Path | None = None) -> dict:
    """Load canonical curated input, or its validated data-release snapshot.

    The code-versioned input wins when present. An invalid canonical input must
    fail rather than silently falling back to older release facts. Data-only
    wheel users can restore the release JSON alongside the flattened tables.
    """
    if path is not None:
        file = Path(path)
    else:
        canonical = config.DATA / "reference" / REFERENCE_NAME
        released = config.OUT / REFERENCE_NAME
        file = canonical if canonical.exists() else released
        if not file.exists():
            raise FileNotFoundError(
                "Security lifecycle reference is missing. Restore security_lifecycle.json "
                "to data/release/ in TICKER_AFTERLIFE_HOME, or provide an explicit reference."
            )
    return validate_reference(json.loads(file.read_text(encoding="utf-8")))


def tables(reference: dict | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Flatten factual events and bounded episodes, without editing issuer spans."""
    ref = validate_reference(reference) if reference is not None else load_reference()
    events, episodes = [], []
    for event in ref["events"]:
        line, source = ref["security_lines"][event["security_line_id"]], ref["sources"][event["source_id"]]
        record = {c: event.get(c, "") for c in EVENT_COLUMNS}
        record.update(cik=line["cik"], issuer_name=line["issuer_name"],
                      security_class=line["security_class"], cusip=event.get("cusip", ""),
                      published_date=source.get("published_date", ""),
                      publication_basis=source["publication_basis"], source_url=source["url"],
                      reviewed_on=ref["reviewed_on"])
        events.append(record)
    for episode in ref["episodes"]:
        line = ref["security_lines"][episode["security_line_id"]]
        record = {c: episode.get(c, "") for c in EPISODE_COLUMNS}
        record.update(cik=line["cik"], issuer_name=line["issuer_name"], reviewed_on=ref["reviewed_on"],
                      security_class=line["security_class"], cusip=episode.get("cusip", ""),
                      source_ids="|".join(episode["source_ids"]),
                      source_urls="|".join(ref["sources"][s]["url"] for s in episode["source_ids"]))
        episodes.append(record)
    event_table = pd.DataFrame(events, columns=EVENT_COLUMNS).sort_values(["effective_date", "event_id"]).reset_index(drop=True)
    episode_table = pd.DataFrame(episodes, columns=EPISODE_COLUMNS).sort_values(["valid_from", "episode_id"]).reset_index(drop=True)
    validate_tables(event_table, episode_table)
    return event_table, episode_table


def validate_tables(events: pd.DataFrame, episodes: pd.DataFrame) -> None:
    """Release invariant gate for flattened tables; raises on invalid evidence.

    This checks internal consistency, not historical truth or completeness.
    Blank source publication dates remain legitimate unknown values.
    """
    if not set(EVENT_COLUMNS).issubset(events) or not set(EPISODE_COLUMNS).issubset(episodes):
        raise ValueError("security release tables have missing required columns")
    if events.event_id.isna().any() or events.event_id.duplicated().any():
        raise ValueError("security event IDs must be present and unique")
    if episodes.episode_id.isna().any() or episodes.episode_id.duplicated().any():
        raise ValueError("security episode IDs must be present and unique")
    for row in events.to_dict("records"):
        _date(row["effective_date"])
        _date(row["published_date"], optional=True)
        if row["event_type"] not in EVENT_TYPES or not _url(row["source_url"]):
            raise ValueError("security release events have unsupported types or nonprimary source URLs")
        if not str(row["security_line_id"]).startswith("local:") or not str(row["cik"]).isdigit() or int(row["cik"]) <= 0:
            raise ValueError("security release events require a local line and explicit CIK")
        for column in ("ticker", "new_ticker"):
            if row[column] and symbols.canonical(row[column]) != row[column]:
                raise ValueError("security release event ticker is not canonical")
        if row["cusip"] and (not isinstance(row["cusip"], str) or not re.fullmatch(r"[A-Z0-9*@#]{9}", row["cusip"])):
            raise ValueError("security release CUSIPs must be nine-character strings")
        if row["effective_time"]:
            if not row["effective_timezone"] or row["time_basis"] != "publisher_exact_time":
                raise ValueError("security release event time needs exact source meaning and timezone")
            try:
                import datetime
                datetime.time.fromisoformat(row["effective_time"])
            except ValueError:
                raise ValueError("invalid security release event time") from None
    for row in episodes.to_dict("records"):
        if _date(row["valid_from"]) > _date(row["valid_through"]):
            raise ValueError("security release episode is reversed")
        _date(row["evidence_available_from"], optional=True)
        if not row["ticker"] or symbols.canonical(row["ticker"]) != row["ticker"]:
            raise ValueError("security release episode ticker is not canonical")
        if not str(row["security_line_id"]).startswith("local:") or not str(row["cik"]).isdigit() or int(row["cik"]) <= 0:
            raise ValueError("security release episodes require a local line and explicit CIK")
        if row["cusip"] and (not isinstance(row["cusip"], str) or not re.fullmatch(r"[A-Z0-9*@#]{9}", row["cusip"])):
            raise ValueError("security release CUSIPs must be nine-character strings")
        if not row["end_basis"] or not row["source_urls"] or any(not _url(u) for u in row["source_urls"].split("|")):
            raise ValueError("security release episodes need explained bounds and primary sources")
    for _, group in episodes.groupby(["security_line_id", "venue"]):
        ordered = group.sort_values(["valid_from", "valid_through"])
        previous_end = None
        for row in ordered.to_dict("records"):
            if previous_end is not None and row["valid_from"] <= previous_end:
                raise ValueError("security release episodes overlap for the same local line and venue")
            previous_end = row["valid_through"]
    both = pd.concat([events[["security_line_id", "cik", "security_class"]],
                      episodes[["security_line_id", "cik", "security_class"]]], ignore_index=True).drop_duplicates()
    if both.security_line_id.duplicated().any():
        raise ValueError("a local security line has conflicting issuer or class metadata")


def security_history(ticker: str, *, reference: dict | None = None,
                     as_known_on: str | None = None) -> pd.DataFrame:
    """Events for security lines explicitly linked to this ticker in visible facts.

    ``as_known_on`` uses day-end publication granularity. Undated publication is
    excluded; an effective date never stands in for a publication date. This
    reports document availability, not that a trading system had acquired it.
    Source filtering precedes line expansion, so a future alias cannot select
    past records through a connection not yet documented at the cutoff.
    """
    events, _ = tables(reference)
    ticker = symbols.canonical(ticker)
    if as_known_on is not None:
        known = _date(as_known_on)
        events = events[events["published_date"].ne("") & events["published_date"].le(known)]
    lines = set(events.loc[events.ticker.eq(ticker) | events.new_ticker.eq(ticker), "security_line_id"])
    return events[events.security_line_id.isin(lines)].reset_index(drop=True)


def assess_security(ticker: str, day: str, *, cik: str | int | None = None,
                    reference: dict | None = None, as_known_on: str | None = None) -> dict:
    """Return documented security/venue context inside bounded reviewed periods.

    The answer is separate from ``resolve``. A symbol gap is scoped to the
    reviewed issuer, never a claim that nobody in the world used that ticker.
    An event day is returned conservatively as ``transition_day`` because a
    date-only API cannot place a trade before/after an intraday cancellation.
    Missing or out-of-coverage evidence returns ``unknown`` rather than a
    continuing security assumption. Historical publication filters are strict.
    """
    ref = validate_reference(reference) if reference is not None else load_reference()
    events, episodes = tables(ref)
    ticker, day = symbols.canonical(ticker), _date(day)
    issuer = _query_cik(cik)
    known = _date(as_known_on) if as_known_on is not None else None
    return _assess_prepared(ticker, day, issuer, ref, events, episodes, known)


def _query_cik(cik) -> str | None:
    issuer = None
    if cik is not None:
        issuer = str(cik).strip().removesuffix(".0").lstrip("0")
        if not issuer or not issuer.isdigit():
            raise ValueError("CIK must be a positive integer")
    return issuer


def _assess_prepared(ticker, day, issuer, ref, events, episodes, known):
    if issuer:
        events, episodes = events[events.cik.eq(issuer)], episodes[episodes.cik.eq(issuer)]
    if known:
        events = events[events.published_date.ne("") & events.published_date.le(known)]
        episodes = episodes[episodes.evidence_available_from.ne("") & episodes.evidence_available_from.le(known)]
    result = {"ticker": ticker, "date": day, "status": "unknown", "scope": "curated_security_facts",
              "identifier_basis": "project_local_nonpermanent_label",
              "retrospective": known is None,
              "coverage_note": "Bounded reviewed examples; absence is not proof of delisting or ticker non-use."}
    if known:
        result.update(as_known_on=known, availability_basis="publisher_date_end_of_day_not_system_acquisition")
    boundary = events[(events.ticker.eq(ticker) | events.new_ticker.eq(ticker)) & events.effective_date.eq(day)]
    if not boundary.empty:
        result.update(status="transition_day", events=boundary.to_dict("records"))
        return result
    active = episodes[episodes.ticker.eq(ticker) & episodes.valid_from.le(day) & episodes.valid_through.ge(day)]
    if len(active) == 1:
        result.update(status="documented_episode", **active.iloc[0].to_dict())
        return result
    if len(active) > 1:
        result.update(status="conflicting_episodes", candidates=active.to_dict("records"))
        return result
    for gap in ref.get("symbol_gaps", []):
        if gap["ticker"] != ticker or not gap["valid_from"] <= day <= gap["valid_through"]:
            continue
        if issuer and gap["cik"] != issuer:
            continue
        if known:
            dates = [ref["sources"][s].get("published_date", "") for s in gap["source_ids"]]
            if not all(dates) or max(dates) > known:
                continue
        alternatives = episodes[episodes.cik.eq(gap["cik"]) & episodes.valid_from.le(day) & episodes.valid_through.ge(day)]
        result.update(status="documented_symbol_gap", cik=gap["cik"], gap_scope=gap["scope"],
                      source_urls=[ref["sources"][s]["url"] for s in gap["source_ids"]],
                      alternative_episodes=alternatives.to_dict("records"), note=gap["note"])
        return result
    return result


def audit_security(frame: pd.DataFrame, ticker_col: str = "ticker", date_col: str = "date",
                   cik_col: str | None = None, *, reference: dict | None = None,
                   as_known_on: str | None = None) -> pd.DataFrame:
    """Attach bounded security context and flag same-ticker security changes.

    The original data, order and index are retained, including duplicate index
    labels. Unique (ticker, calendar date, supplied CIK) queries are assessed
    once. Input dates keep their caller-supplied meaning: a settlement date
    does not become a trade date. ``mixed_security_lines`` is a join-review
    signal, not proof of a market error or unlawful trade. Only resolved
    documented episodes count toward the number of security lines.

    Output names use the reserved ``ta_security_`` prefix. A preexisting
    output column raises rather than silently overwriting a caller's data.
    """
    added = ["ta_security_status", "ta_security_line_id", "ta_security_class", "ta_security_cusip",
             "ta_security_venue", "ta_security_cik", "ta_security_lines_in_series", "ta_security_flag"]
    if any(column in frame for column in added):
        raise ValueError("security audit output columns already exist; preserve or rename them before auditing")
    for column in [ticker_col, date_col] + ([cik_col] if cik_col else []):
        if column not in frame:
            raise ValueError(f"security audit input is missing column {column}")
    ref = validate_reference(reference) if reference is not None else load_reference()
    events, episodes = tables(ref)
    known = _date(as_known_on) if as_known_on is not None else None
    cache, assessed, canonical_tickers = {}, [], []
    for row in frame[[ticker_col, date_col] + ([cik_col] if cik_col else [])].itertuples(index=False, name=None):
        ticker = symbols.canonical("" if pd.isna(row[0]) else str(row[0]))
        try:
            stamp = pd.Timestamp(row[1])
        except (ValueError, TypeError):
            raise ValueError("security audit dates must be non-missing calendar dates") from None
        if pd.isna(stamp):
            raise ValueError("security audit dates must be non-missing calendar dates")
        day = stamp.date().isoformat()
        issuer = _query_cik(row[2]) if cik_col and pd.notna(row[2]) and str(row[2]).strip() else None
        key = (ticker, day, issuer)
        if key not in cache:
            cache[key] = _assess_prepared(ticker, day, issuer, ref, events, episodes, known)
        assessed.append(cache[key])
        canonical_tickers.append(ticker)
    context = pd.DataFrame([{
        "_ticker": ticker, "ta_security_status": result["status"],
        "ta_security_line_id": result.get("security_line_id", ""),
        "ta_security_class": result.get("security_class", ""),
        "ta_security_cusip": result.get("cusip", ""),
        "ta_security_venue": result.get("venue", ""),
        "ta_security_cik": result.get("cik", ""),
    } for ticker, result in zip(canonical_tickers, assessed)],
        columns=["_ticker"] + added[:6])
    lines = context.ta_security_line_id.replace("", pd.NA)
    context["ta_security_lines_in_series"] = lines.groupby(context._ticker).transform("nunique").astype(int)
    flags = {"documented_episode": "ok", "unknown": "unknown_security",
             "documented_symbol_gap": "symbol_gap", "transition_day": "transition_day",
             "conflicting_episodes": "conflicting_security"}
    context["ta_security_flag"] = context.ta_security_status.map(flags)
    mixed = context.ta_security_lines_in_series.gt(1) & context.ta_security_status.eq("documented_episode")
    context.loc[mixed, "ta_security_flag"] = "mixed_security_lines"
    result = frame.copy()
    for column in added:
        result[column] = context[column].to_numpy()
    return result


def write_tables(output_dir: str | Path | None = None, *, reference: dict | None = None) -> dict:
    """Write separate release artifacts; issuer identity and benchmark files stay untouched."""
    output = Path(output_dir) if output_dir is not None else config.OUT
    output.mkdir(parents=True, exist_ok=True)
    ref = validate_reference(reference) if reference is not None else load_reference()
    event_table, episode_table = tables(ref)
    for name, frame in (("security_events", event_table), ("security_episodes", episode_table)):
        config.write_parquet_atomic(frame, output / f"{name}.parquet")
        frame.to_csv(output / f"{name}.csv", index=False)
    # The flattened tables cannot reconstruct symbol gaps, source definitions
    # and reference roles. Ship the validated reviewed snapshot as a data asset;
    # never overwrite the canonical data/reference input when restoring state.
    target = output / REFERENCE_NAME
    temporary = target.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(ref, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    os.replace(temporary, target)
    return {"security_events": len(event_table), "security_episodes": len(episode_table),
            "security_lines": event_table.security_line_id.nunique(),
            "reference_reviewed_on": ref["reviewed_on"],
            "reference_role": "curated_production_facts_not_independent_benchmark"}
