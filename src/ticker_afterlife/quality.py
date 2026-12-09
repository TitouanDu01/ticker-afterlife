"""Release invariants and transparent coverage diagnostics.

Passing these checks establishes internal consistency, not completeness or
historical ground truth. Ambiguous identities and sparse evidence are reported
as warnings rather than silently converted into certain observations.
"""
from __future__ import annotations

import json
import os
import re
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd

from . import symbols

TABLES = ("identity", "tickers", "events", "historical_evidence", "quarantined_source_claims")
SECURITY_TABLES = ("security_events", "security_episodes")
OPTIONAL_TABLES = SECURITY_TABLES + ("symbol_gap_exclusions",)
SYMBOL_GAP_SCOPE = "reviewed_issuer_only_not_global_ticker_absence"
_ISO = re.compile(r"\d{4}-\d{2}-\d{2}\Z")


def _text(value) -> str:
    return "" if pd.isna(value) else str(value).strip()


def is_iso_date(value) -> bool:
    """Require a real calendar date written exactly YYYY-MM-DD."""
    text = "" if pd.isna(value) else str(value)
    if not _ISO.fullmatch(text):
        return False
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True


def audit_tables(tables: dict[str, pd.DataFrame], *, as_of: str | None = None) -> dict:
    """Audit data frames without changing them. Return a JSON-serializable report."""
    cutoff = as_of or date.today().isoformat()
    if not is_iso_date(cutoff):
        raise ValueError("as_of must be an ISO calendar date")
    issues: list[dict] = []

    def issue(severity, code, table, count, message, examples=None):
        if count:
            issues.append({"severity": severity, "code": code, "table": table,
                           "count": int(count), "message": message,
                           "examples": (examples or [])[:5]})

    def require(name, columns):
        frame = tables.get(name)
        if frame is None:
            issue("error", "missing_table", name, 1, "Required release table is absent.")
            return None
        missing = sorted(set(columns) - set(frame.columns))
        issue("error", "missing_columns", name, len(missing), "Required columns are absent.", missing)
        return frame if not missing else None

    def dates(name, frame, columns, required=()):
        for column in columns:
            if column not in frame:
                continue
            values = frame[column].map(_text)
            # Pandas can retain Arrow string dtype when mapping an empty
            # series. Make the predicate type explicit before boolean masks.
            invalid = values.ne("") & ~frame[column].map(is_iso_date).astype(bool)
            issue("error", "invalid_date", name, invalid.sum(),
                  f"{column} contains non-ISO or impossible calendar dates.", values[invalid].tolist())
            if column in required:
                issue("error", "missing_date", name, values.eq("").sum(), f"{column} is required.")

    def tickers(name, frame, columns, required=()):
        for column in columns:
            if column not in frame:
                continue
            values = frame[column].map(_text)
            invalid = values.ne("") & values.map(symbols.canonical).ne(values)
            issue("error", "noncanonical_ticker", name, invalid.sum(),
                  f"{column} must use canonical ticker spelling.", values[invalid].tolist())
            if column in required:
                issue("error", "missing_ticker", name, values.eq("").sum(), f"{column} is required.")

    def order(name, frame, left, right):
        if left not in frame or right not in frame:
            return
        a, b = frame[left].map(_text), frame[right].map(_text)
        invalid = a.map(is_iso_date).astype(bool) & b.map(is_iso_date).astype(bool) & a.gt(b)
        issue("error", "date_order", name, invalid.sum(), f"{left} must not be after {right}.",
              frame.loc[invalid, ["ticker", left, right]].fillna("").to_dict("records"))

    identity = require("identity", ["ticker", "segment", "issuer_id", "cik", "valid_from", "valid_to",
                                    "is_active", "sources", "n_sources", "confidence"])
    summary = require("tickers", ["ticker", "n_segments", "n_issuers", "is_active"])
    events = require("events", ["date", "event_type", "source", "old_ticker", "new_ticker"])
    evidence = require("historical_evidence", ["ticker", "source", "first_date", "last_date"])

    if any(name in tables for name in SECURITY_TABLES):
        if not all(name in tables for name in SECURITY_TABLES):
            issue("error", "incomplete_security_layer", "security", 1,
                  "Security events and bounded episodes must be released together.")
        else:
            from . import security
            try:
                security.validate_tables(tables["security_events"], tables["security_episodes"])
            except (ValueError, TypeError, KeyError) as exc:
                issue("error", "invalid_security_layer", "security", 1, str(exc))
            else:
                unknown_publication = tables["security_events"]["published_date"].map(_text).eq("")
                issue("warning", "unknown_publication_date", "security_events", unknown_publication.sum(),
                      "Effective dates must not substitute for unknown document publication dates.")

    # Issuer-scoped exclusions can be released without the worked security
    # examples. Do not make this independent table part of that paired layer.
    valid_gaps = None
    if "symbol_gap_exclusions" in tables:
        gaps = require("symbol_gap_exclusions", ["ticker", "cik", "valid_from", "valid_through",
                                                 "scope", "source_urls", "note", "reviewed_on"])
        if gaps is not None and not gaps.empty:
            from . import security

            name = "symbol_gap_exclusions"
            ticker_text = gaps["ticker"].map(lambda value: "" if pd.isna(value) else str(value))
            canonical = ticker_text.ne("") & ticker_text.map(symbols.canonical).eq(ticker_text)
            issue("error", "noncanonical_ticker", name, (~canonical).sum(),
                  "Gap exclusions require an exact canonical ticker.", ticker_text[~canonical].tolist())
            cik_text = gaps["cik"].map(_text)
            cik_valid = cik_text.str.fullmatch(r"[1-9]\d{0,9}")
            issue("error", "invalid_cik", name, (~cik_valid).sum(),
                  "Gap exclusions require an unpadded positive issuer CIK.", cik_text[~cik_valid].tolist())
            dates(name, gaps, ["valid_from", "valid_through", "reviewed_on"],
                  ["valid_from", "valid_through", "reviewed_on"])
            order(name, gaps, "valid_from", "valid_through")
            order(name, gaps, "valid_through", "reviewed_on")
            scope_valid = gaps["scope"].eq(SYMBOL_GAP_SCOPE).fillna(False)
            issue("error", "invalid_symbol_gap_scope", name, (~scope_valid).sum(),
                  "A documented symbol gap must be scoped to its reviewed issuer, not global ticker absence.")

            def attributed_urls(value):
                if not isinstance(value, str):
                    return False
                try:
                    urls = json.loads(value)
                    return isinstance(urls, list) and bool(urls) and all(security._url(url) for url in urls)
                except (TypeError, ValueError):
                    return False

            urls_valid = gaps["source_urls"].map(attributed_urls)
            issue("error", "invalid_symbol_gap_sources", name, (~urls_valid).sum(),
                  "Gap exclusions require a JSON list of nonempty attributed primary HTTPS source URLs.")
            starts, ends, reviewed = (gaps[column].map(_text)
                                      for column in ("valid_from", "valid_through", "reviewed_on"))
            date_valid = (starts.map(is_iso_date) & ends.map(is_iso_date) & reviewed.map(is_iso_date)
                          & starts.le(ends) & ends.le(reviewed))
            valid_gaps = gaps.loc[canonical & cik_valid & date_valid & scope_valid & urls_valid]

    if identity is not None:
        tickers("identity", identity, ["ticker", "next_ticker"], ["ticker"])
        dates("identity", identity, ["valid_from", "valid_to", "valid_from_min", "valid_to_max"], ["valid_from"])
        for left, right in [("valid_from_min", "valid_from"), ("valid_from", "valid_to"),
                            ("valid_to", "valid_to_max"), ("valid_from_min", "valid_to_max")]:
            order("identity", identity, left, right)
        duplicate = identity.duplicated(["ticker", "segment"], keep=False)
        issue("error", "duplicate_identity_key", "identity", duplicate.sum(),
              "Ticker and segment must identify one period.",
              identity.loc[duplicate, ["ticker", "segment"]].to_dict("records"))
        issuer = identity["issuer_id"].map(_text)
        cik = identity["cik"].map(_text)
        issue("error", "missing_issuer", "identity", issuer.eq("").sum(), "Issuer identifier is required.")
        wrong_id = cik.ne("") & issuer.ne(cik)
        issue("error", "cik_issuer_mismatch", "identity", wrong_id.sum(),
              "A period with a CIK must use that CIK as issuer_id.",
              identity.loc[wrong_id, ["ticker", "cik", "issuer_id"]].to_dict("records"))
        bad_cik = cik.ne("") & ~cik.str.fullmatch(r"[1-9]\d{0,9}")
        issue("error", "invalid_cik", "identity", bad_cik.sum(), "CIKs must be unpadded positive integers.", cik[bad_cik].tolist())
        conf = pd.to_numeric(identity["confidence"], errors="coerce")
        bad_conf = conf.isna() | ~conf.between(0, 1)
        issue("error", "invalid_confidence", "identity", bad_conf.sum(), "Confidence must be a finite number in [0, 1].")
        issue("warning", "zero_confidence_period", "identity", conf.eq(0).sum(),
              "Zero-confidence candidates must remain uncertain in public resolution results.")
        if "identity_quality_flags" in identity:
            heuristic = identity["identity_quality_flags"].fillna("").str.contains("cik_lifetime_heuristic", regex=False)
            issue("warning", "filing_coverage_heuristic", "identity", heuristic.sum(),
                  "Filing-coverage screening does not establish exact legal-entity or reorganization dates.")
            issue("error", "heuristic_overconfidence", "identity", (heuristic & conf.gt(.60)).sum(),
                  "Filing-lifetime heuristic periods must keep confidence at or below 0.60.")
            undated_identity = identity["identity_quality_flags"].fillna("").str.split(",").map(
                lambda flags: "undated_last_ticker" in flags)
            issue("warning", "undated_identity_period", "identity", undated_identity.sum(),
                  "Undated last-ticker periods require abstention in scalar and bulk issuer resolution.")
            issue("error", "undated_identity_overconfidence", "identity", (undated_identity & conf.gt(.30)).sum(),
                  "Undated last-ticker periods must retain the 0.30 confidence cap.")
        source_count = identity["sources"].map(lambda v: len({s.strip() for s in _text(v).split(",") if s.strip()}))
        wrong_count = pd.to_numeric(identity["n_sources"], errors="coerce").ne(source_count)
        issue("error", "source_count_mismatch", "identity", wrong_count.sum(), "n_sources disagrees with distinct source names.")
        quarantined = tables.get("quarantined_source_claims")
        if quarantined is not None and "source" in quarantined:
            excluded = set(quarantined["source"].dropna().astype(str))
            inappropriate = identity["sources"].map(lambda text: bool(set(str(text).split(",")) & excluded))
            issue("error", "quarantined_source_in_identity", "identity", inappropriate.sum(),
                  "A quarantined directory cannot contribute to authoritative identity sources.")
        if "n_source_families" in identity:
            families = pd.to_numeric(identity["n_source_families"], errors="coerce")
            bad_family = families.isna() | families.lt(1) | families.gt(source_count) | families.mod(1).ne(0)
            issue("error", "invalid_source_family_count", "identity", bad_family.sum(),
                  "Publisher-family count must be an integer between one and n_sources.")
        open_end = identity["valid_to"].map(_text).eq("")
        wrong_active = identity["is_active"].astype(bool).ne(open_end)
        issue("error", "active_end_mismatch", "identity", wrong_active.sum(), "is_active must agree with an open valid_to.")
        future_start = identity["valid_from"].map(_text).gt(cutoff)
        issue("warning", "future_start", "identity", future_start.sum(), "Some periods begin after the audit date.")
        overlap_examples, overlaps = [], 0
        repeated = identity[identity["ticker"].duplicated(keep=False)]
        previous: list[tuple[str, str]] = []
        last_ticker = None
        ordered = repeated[["ticker", "valid_from", "valid_to", "issuer_id"]].sort_values(["ticker", "valid_from"])
        for ticker, raw_start, raw_end, owner in ordered.itertuples(index=False, name=None):
            if ticker != last_ticker:
                previous, last_ticker = [], ticker
            start = _text(raw_start)
            if not is_iso_date(start):
                continue
            previous = [(end, other) for end, other in previous if end >= start]
            for _, other in previous:
                if other != owner:
                    overlaps += 1
                    if len(overlap_examples) < 5:
                        overlap_examples.append({"ticker": str(ticker), "date": start,
                                                 "issuers": [str(other), str(owner)]})
            previous.append((_text(raw_end) or "9999-12-31", owner))
        issue("warning", "overlapping_issuers", "identity", overlaps,
              "Exact period spans overlap for different issuers; resolution must remain ambiguous.", overlap_examples)

        if valid_gaps is not None and not valid_gaps.empty:
            overlaps, examples = 0, []
            identity_tickers = identity["ticker"].map(_text)
            identity_ciks = identity["cik"].map(_text)
            for gap in valid_gaps.itertuples(index=False):
                candidates = identity.loc[identity_tickers.eq(gap.ticker) & identity_ciks.eq(_text(gap.cik))]
                for record in candidates.to_dict("records"):
                    start = _text(record["valid_from"])
                    end = _text(record["valid_to"]) or "9999-12-31"
                    possible_start = _text(record.get("valid_from_min")) or start
                    possible_end = _text(record.get("valid_to_max")) or end
                    exact = (is_iso_date(start) and is_iso_date(end)
                             and start <= gap.valid_through and end >= gap.valid_from)
                    possible = (is_iso_date(possible_start) and is_iso_date(possible_end)
                                and possible_start <= gap.valid_through and possible_end >= gap.valid_from)
                    if exact or possible:
                        overlaps += 1
                        if len(examples) < 5:
                            examples.append({"ticker": _text(gap.ticker), "cik": _text(gap.cik),
                                             "segment": _text(record["segment"]),
                                             "gap_from": gap.valid_from, "gap_through": gap.valid_through,
                                             "overlap_basis": [kind for kind, matched in
                                                               (("exact", exact), ("possible", possible)) if matched]})
            issue("error", "documented_symbol_gap_overlap", "identity", overlaps,
                  "An exact identity period or possible boundary window intersects a documented gap for that ticker and issuer.",
                  examples)

    if summary is not None:
        tickers("tickers", summary, ["ticker"], ["ticker"])
        dates("tickers", summary, ["first_seen", "last_seen"])
        issue("error", "duplicate_ticker_summary", "tickers", summary["ticker"].duplicated().sum(), "Summary must have one row per ticker.")
        if identity is not None:
            expected = identity.groupby("ticker").agg(n_segments=("issuer_id", "size"),
                                                       n_issuers=("issuer_id", "nunique"), is_active=("is_active", "any"))
            actual = summary.set_index("ticker")
            missing = sorted(set(expected.index) - set(actual.index))
            extra = sorted(set(actual.index) - set(expected.index))
            issue("error", "missing_ticker_summary", "tickers", len(missing), "Identity tickers are missing from summary.", missing)
            issue("error", "extra_ticker_summary", "tickers", len(extra), "Summary contains tickers absent from identity.", extra)
            if actual.index.is_unique:
                common = expected.index.intersection(actual.index)
                for column in ["n_segments", "n_issuers", "is_active"]:
                    mismatch = actual.loc[common, column].ne(expected.loc[common, column])
                    issue("error", "summary_count_mismatch", "tickers", mismatch.sum(),
                          f"{column} disagrees with final identity rows.", common[mismatch].tolist())

    if events is not None:
        dates("events", events, ["date"], ["date"])
        tickers("events", events, ["old_ticker", "new_ticker"])
        unconfirmed = events["event_type"].map(_text).str.endswith("_unconfirmed")
        issue("warning", "unconfirmed_events", "events", unconfirmed.sum(),
              "Events lack a verified effective date and must not pin identity boundaries.")
        duplicate = events.duplicated()
        issue("error", "duplicate_event", "events", duplicate.sum(), "Events contain completely duplicated records.")

    if evidence is not None:
        tickers("historical_evidence", evidence, ["ticker"], ["ticker"])
        dates("historical_evidence", evidence, ["first_date", "last_date"])
        order("historical_evidence", evidence, "first_date", "last_date")
        undated = evidence["first_date"].map(_text).eq("") & evidence["last_date"].map(_text).eq("")
        issue("warning", "undated_evidence", "historical_evidence", undated.sum(),
              "Undated inventory facts cannot establish a historical ticker lifetime.")
        if "date_quality" in evidence:
            invalid = evidence["date_quality"].map(_text).str.contains("invalid", case=False)
            issue("warning", "quarantined_evidence_dates", "historical_evidence", invalid.sum(),
                  "Invalid raw dates were preserved separately and excluded from date filtering.")
        if "effective_date_basis" in evidence:
            ambiguous_action = evidence["effective_date_basis"].map(_text).eq("quarantined_numeric_date_order")
            example_columns = [column for column in ("ticker", "document_id", "published_date", "announced_effective_date")
                               if column in evidence]
            issue("warning", "quarantined_numeric_action_dates", "historical_evidence", ambiguous_action.sum(),
                  "Publication claims are retained, but mixed numeric action-date order is unresolved; action dates must stay blank and original values remain in source quarantine.",
                  evidence.loc[ambiguous_action, example_columns].head(5).fillna("").to_dict("records"))
            action = evidence.get("announced_effective_date", pd.Series("", index=evidence.index)).map(_text)
            guessed_action = ambiguous_action & action.ne("")
            issue("error", "quarantined_action_date_present", "historical_evidence", guessed_action.sum(),
                  "A quarantined numeric action date was filled in; remove the guessed action date while preserving the publication observation and raw source.",
                  evidence.loc[guessed_action, example_columns].head(5).fillna("").to_dict("records"))
        chronology = {"claim_type", "published_date", "announced_effective_date"}
        if chronology <= set(evidence):
            published = evidence["published_date"].map(_text)
            action = evidence["announced_effective_date"].map(_text)
            prospective = evidence["claim_type"].map(_text).eq("prospective_nms_designation_claim")
            conflict = (prospective & published.map(is_iso_date).astype(bool)
                        & action.map(is_iso_date).astype(bool) & action.lt(published))
            issue("warning", "prospective_action_before_asserted_publication", "historical_evidence", conflict.sum(),
                  "A prospectively worded schedule precedes the publisher-asserted publication date; preserve both clocks without inferring execution or correcting the source.",
                  evidence.loc[conflict, ["ticker", "published_date", "announced_effective_date"]].to_dict("records"))

    coverage = []
    if identity is not None and not identity.empty:
        valid = identity["valid_from"].map(is_iso_date)
        first_year = int(identity.loc[valid, "valid_from"].str[:4].min()) if valid.any() else int(cutoff[:4])
        starts, ends = identity["valid_from"].map(_text), identity["valid_to"].map(_text)
        valid_ends = ends.map(is_iso_date)
        for year in range(first_year, int(cutoff[:4]) + 1):
            point = min(f"{year}-07-01", cutoff)
            mask = valid & starts.le(point) & (ends.eq("") | (valid_ends & ends.ge(point)))
            live = identity[mask]
            coverage.append({"date": point, "periods": int(mask.sum()), "tickers": int(live["ticker"].nunique()),
                             "with_cik": int(live["cik"].map(_text).ne("").sum())})

    source_counts: dict[str, dict[str, int]] = {}
    for name, frame in [("events", events), ("historical_evidence", evidence)]:
        if frame is not None:
            source_counts[name] = {str(k): int(v) for k, v in frame["source"].value_counts().items()}
    if identity is not None:
        names = identity["sources"].map(lambda v: sorted({s.strip() for s in _text(v).split(",") if s.strip()})).explode()
        source_counts["identity"] = {str(k): int(v) for k, v in names.dropna().value_counts().items()}
    return {"schema_version": 1, "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "as_of": cutoff, "passed": not any(x["severity"] == "error" for x in issues),
            "errors": sum(x["count"] for x in issues if x["severity"] == "error"),
            "warnings": sum(x["count"] for x in issues if x["severity"] == "warning"),
            "counts": {name: int(len(frame)) for name, frame in tables.items()},
            "issues": issues, "source_counts": source_counts, "identity_coverage": coverage,
            "interpretation": "Coverage counts describe stored evidence, not the complete US stock universe. Passing verifies internal consistency, not historical accuracy."}


def audit_release(directory: Path, *, as_of: str | None = None) -> dict:
    tables = {name: pd.read_parquet(directory / f"{name}.parquet")
              for name in TABLES + OPTIONAL_TABLES if (directory / f"{name}.parquet").exists()}
    return audit_tables(tables, as_of=as_of)


def markdown(report: dict) -> str:
    lines = ["# Release data quality", "", f"Generated: {report['generated_utc']}", "",
             f"Result: **{'PASS' if report['passed'] else 'FAIL'}**; {report['errors']:,} error occurrences, "
             f"{report['warnings']:,} warning occurrences.", "", report["interpretation"], "",
             "## Table sizes", "", "| Table | Rows |", "|---|---:|"]
    lines += [f"| {name} | {count:,} |" for name, count in report["counts"].items()]
    lines += ["", "## Checks requiring attention", "", "| Severity | Table | Check | Count | Meaning |",
              "|---|---|---|---:|---|"]
    lines += [f"| {x['severity']} | {x['table']} | {x['code']} | {x['count']:,} | {x['message']} |" for x in report["issues"]]
    if not report["issues"]:
        lines.append("| - | - | All invariants passed | 0 | - |")
    lines += ["", "## Source contribution", "", "Counts may overlap across sources and are not independent confirmations.", "",
              "| Table | Source | Rows |", "|---|---|---:|"]
    for table, sources in report["source_counts"].items():
        lines += [f"| {table} | {source} | {count:,} |" for source, count in sources.items()]
    lines += ["", "## Identity coverage", "", "A July 1 snapshot per year, capped at the audit date. These are stored period counts, not completeness estimates.", "",
              "| Date | Periods | Tickers | Periods with CIK |", "|---|---:|---:|---:|"]
    lines += [f"| {r['date']} | {r['periods']:,} | {r['tickers']:,} | {r['with_cik']:,} |" for r in report["identity_coverage"]]
    return "\n".join(lines) + "\n"


def write_report(report: dict, json_path: Path, markdown_path: Path | None = None) -> None:
    for path, content in [(json_path, json.dumps(report, indent=2, ensure_ascii=False) + "\n"),
                          (markdown_path, markdown(report))]:
        if path is None:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(content, encoding="utf-8")
        os.replace(temporary, path)
