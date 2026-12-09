"""Empirical overlapping source coverage and a count-based review queue.

These are attribution diagnostics, not leave-one-source-out reconstruction:
removing a source can change votes, dates and issuer assignments. A sole-source
period is not proof that its identity or boundaries are right. Publisher buckets
collapse known mirrors, but do not establish independence between buckets.
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

import pandas as pd

from . import symbols
from .quality import is_iso_date


_CUSIP = re.compile(r"[A-Z0-9*@#]{9}\Z")
_KNOWN = {
    "edgar_fts": "sec", "tenk_item5": "sec", "regsho": "nasdaq",
    "rr_symbols": "nasdaq", "cmu_2008": "cmu", "ritter_ipo": "ritter",
    "ritter_ipos": "ritter", "wrds_sp500": "wrds", "fja_sp500": "github_fja05680",
    "finra_daily_list": "finra", "finra_short_volume": "finra", "tiingo": "tiingo",
    "wikidata": "wikidata", "alpaca_actions": "alpaca", "change_pages": "change_pages",
    "nasd_nms_notice": "finra",
    "nyse_corpax": "nyse",
}
_PREFIXES = (("sec_", "sec"), ("wb_sec_", "sec"), ("quarantined_wb_sec_", "sec"),
             ("nasdaq_", "nasdaq"), ("wb_nasdaq_", "nasdaq"), ("massive_", "massive"),
             ("openfigi_", "openfigi"), ("kibot", "kibot"), ("csi", "csi"),
             ("occ_", "occ"), ("alphavantage", "alphavantage"))
_NUMERIC = (
    "identity_periods", "identity_tickers", "identity_ticker_issuer_pairs",
    "exclusive_identity_periods", "exclusive_cik_identity_periods", "identity_undated_periods",
    "historical_evidence_rows", "dated_evidence_rows", "undated_evidence_rows",
    "invalid_date_evidence_rows", "invalid_canonical_date_evidence_rows", "quarantined_date_evidence_rows",
    "cusip_format_evidence_rows", "dated_cusip_evidence_rows",
    "evidence_only_tickers", "evidence_only_dated_tickers", "evidence_only_cusip_tickers",
    "evidence_only_dated_cusip_tickers", "events", "calendar_dated_events",
    "unconfirmed_events", "coarse_or_price_coverage_events",
)
_SET_FIELDS = ("identity_tickers", "identity_ticker_issuer_pairs", "evidence_only_tickers",
               "evidence_only_dated_tickers", "evidence_only_cusip_tickers",
               "evidence_only_dated_cusip_tickers")


def _text(value) -> str:
    return "" if pd.isna(value) else str(value).strip()


@lru_cache(maxsize=256)
def publisher_family(source: str) -> tuple[str, bool]:
    """Known publisher bucket, or an explicitly unmapped source bucket.

    This diagnostic uses publisher genealogy rather than the voting weights'
    source-family policy. In particular SEC fiche/10-K material is SEC and the
    Nasdaq-published Reg SHO lists are Nasdaq. No voting settings are changed.
    """
    if source in _KNOWN:
        return _KNOWN[source], True
    for prefix, family in _PREFIXES:
        if source.startswith(prefix):
            return family, True
    return f"unmapped:{source}", False


def diagnose_sources(identity: pd.DataFrame, evidence: pd.DataFrame, events: pd.DataFrame,
                     universe: pd.DataFrame | None = None) -> dict:
    """Count current attributed support without ingesting or relinking any data.

    Evidence-only tickers are recomputed from these inputs, rather than trusting
    a possibly older universe export. Dated means an ISO calendar endpoint is
    present; it does not mean a precise first/last trading date. CUSIP counts
    test spelling only, not a checksum, ownership or legal security identity.
    """
    required = (("identity", identity, {"ticker", "issuer_id", "sources"}),
                ("historical_evidence", evidence, {"ticker", "source", "first_date", "last_date"}),
                ("events", events, {"source", "date", "event_type"}))
    for label, frame, fields in required:
        if missing := fields - set(frame):
            raise ValueError(f"{label} is missing columns: {', '.join(sorted(missing))}")
    canonical = lru_cache(maxsize=None)(symbols.canonical)
    calendar_date = lru_cache(maxsize=None)(is_iso_date)
    identity_tickers = {canonical(_text(t)) for t in identity.ticker if canonical(_text(t))}
    evidence_tickers = {canonical(_text(t)) for t in evidence.ticker if canonical(_text(t))}
    evidence_only = evidence_tickers - identity_tickers
    sources: dict[str, dict] = {}
    families: dict[str, dict] = {}
    family_map: dict[str, dict] = {}

    def entry(name: str, level: str) -> dict:
        store = sources if level == "source" else families
        if name not in store:
            rec = {key: (set() if key in _SET_FIELDS else 0) for key in _NUMERIC}
            rec.update(name=name, level=level)
            store[name] = rec
        return store[name]

    def named(source: str) -> tuple[dict, dict]:
        family, known = publisher_family(source)
        family_map[source] = {"family": family, "mapping_status": "known_publisher_bucket" if known else "unmapped"}
        return entry(source, "source"), entry(family, "publisher_family")

    cols = ["ticker", "issuer_id", "sources", "cik", "identity_quality_flags"]
    for ticker, issuer, raw_sources, cik, flags in identity.reindex(columns=cols).itertuples(index=False, name=None):
        ticker, issuer = canonical(_text(ticker)), _text(issuer)
        names = {_text(s) for s in _text(raw_sources).split(",") if _text(s)}
        buckets = {publisher_family(s)[0] for s in names}
        records = [named(s)[0] for s in sorted(names)]
        records += [entry(f, "publisher_family") for f in sorted(buckets)]
        for rec in records:
            rec["identity_periods"] += 1
            if ticker:
                rec["identity_tickers"].add(ticker)
                if issuer:
                    rec["identity_ticker_issuer_pairs"].add((ticker, issuer))
            exclusive = len(names) == 1 if rec["level"] == "source" else len(buckets) == 1
            rec["exclusive_identity_periods"] += int(exclusive)
            rec["exclusive_cik_identity_periods"] += int(exclusive and bool(_text(cik)))
            rec["identity_undated_periods"] += int("undated_last_ticker" in _text(flags).split(","))

    cols = ["ticker", "source", "first_date", "last_date", "cusip", "date_quality", "raw_first_date", "raw_last_date"]
    for ticker, source, first, last, cusip, quality, raw_first, raw_last in evidence.reindex(columns=cols).itertuples(index=False, name=None):
        source, ticker = _text(source), canonical(_text(ticker))
        if not source:
            continue
        dates = [_text(first), _text(last)]
        dated = any(calendar_date(d) for d in dates)
        invalid = any(d and not calendar_date(d) for d in dates)
        raw_dates = [_text(raw_first), _text(raw_last)]
        raw_invalid = any(d and not calendar_date(d) for d in raw_dates)
        raw_inverted = all(calendar_date(d) for d in raw_dates) and raw_dates[0] > raw_dates[1]
        quarantined = "quarantin" in _text(quality).lower() or raw_invalid or raw_inverted
        has_cusip = bool(_CUSIP.fullmatch(_text(cusip).upper()))
        for rec in named(source):
            rec["historical_evidence_rows"] += 1
            rec["dated_evidence_rows"] += int(dated)
            rec["undated_evidence_rows"] += int(not dated)
            rec["invalid_date_evidence_rows"] += int(invalid or quarantined)
            rec["invalid_canonical_date_evidence_rows"] += int(invalid)
            rec["quarantined_date_evidence_rows"] += int(quarantined)
            rec["cusip_format_evidence_rows"] += int(has_cusip)
            rec["dated_cusip_evidence_rows"] += int(dated and has_cusip)
            if ticker in evidence_only:
                rec["evidence_only_tickers"].add(ticker)
                if dated:
                    rec["evidence_only_dated_tickers"].add(ticker)
                if has_cusip:
                    rec["evidence_only_cusip_tickers"].add(ticker)
                if dated and has_cusip:
                    rec["evidence_only_dated_cusip_tickers"].add(ticker)

    for source, day, kind in events[["source", "date", "event_type"]].itertuples(index=False, name=None):
        source, kind = _text(source), _text(kind)
        if not source:
            continue
        for rec in named(source):
            rec["events"] += 1
            rec["calendar_dated_events"] += int(calendar_date(_text(day)))
            rec["unconfirmed_events"] += int(kind.endswith("_unconfirmed"))
            rec["coarse_or_price_coverage_events"] += int("coarse" in kind or kind.startswith("price_coverage"))

    def render(store: dict) -> list[dict]:
        rows = []
        for name in sorted(store):
            row = dict(store[name])
            for key in _SET_FIELDS:
                row[key] = len(row[key])
            if row["level"] == "source":
                row.update(source_family=family_map[name]["family"],
                           family_mapping_status=family_map[name]["mapping_status"])
            else:
                row.update(source_family=name, family_mapping_status=("unmapped" if name.startswith("unmapped:")
                                                                      else "known_publisher_bucket"))
            rows.append(row)
        return rows

    source_rows, family_rows = render(sources), render(families)
    priorities = []
    for row in source_rows:
        if not (row["evidence_only_tickers"] or row["unconfirmed_events"]):
            continue
        reason = ("quarantined_claim_validation" if row["name"].startswith("quarantined_") else
                  "dated_CUSIP_link_review" if row["evidence_only_dated_cusip_tickers"] else
                  "dated_evidence_link_review" if row["evidence_only_dated_tickers"] else
                  "undated_inventory_link_review" if row["evidence_only_tickers"] else "effective_date_recovery")
        priorities.append({key: row[key] for key in ("name", "source_family", "evidence_only_tickers",
                           "evidence_only_dated_tickers", "evidence_only_dated_cusip_tickers", "unconfirmed_events")}
                          | {"review_action": reason})
    sort_keys = ("evidence_only_dated_cusip_tickers", "evidence_only_dated_tickers",
                 "evidence_only_tickers", "unconfirmed_events")
    priorities.sort(key=lambda r: tuple(-r[k] for k in sort_keys) + (r["name"],))
    priorities = [{"rank": i, **row} for i, row in enumerate(priorities, 1)]
    warnings = []
    if universe is not None and {"ticker", "has_resolved_identity"} <= set(universe):
        exported = {canonical(_text(t)) for t in universe.loc[universe.has_resolved_identity.eq(True), "ticker"]}
        if exported != identity_tickers:
            warnings.append({"code": "universe_identity_inventory_stale", "identity_tickers": len(identity_tickers),
                             "universe_identity_tickers": len(exported),
                             "missing_identity_tickers_in_universe": len(identity_tickers - exported),
                             "extra_identity_tickers_in_universe": len(exported - identity_tickers)})
    return {
        "schema_version": 1, "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "summary": {"identity_periods": len(identity), "identity_tickers": len(identity_tickers),
                    "historical_evidence_rows": len(evidence), "evidence_tickers": len(evidence_tickers),
                    "evidence_only_tickers": len(evidence_only), "events": len(events),
                    "named_sources": len(source_rows), "publisher_buckets": len(family_rows)},
        "sources": source_rows, "families": family_rows, "family_mapping": family_map,
        "acquisition_priorities": priorities, "warnings": warnings,
        "interpretation": [
            "Period and ticker/issuer-pair counts are not company counts. Source totals overlap.",
            "Exclusive support describes released attribution, not the result of rebuilding without a source.",
            "Publisher grouping collapses known variants; unknown genealogy remains unmapped and no independence is asserted.",
            "Evidence-only means no identity-table period, not proof that the security or issuer is unknown elsewhere.",
            "Dated means a valid calendar endpoint; price coverage, IPO, index membership and ticker use remain different facts.",
            "CUSIP format is a potential security-link lead, not a validated identifier or company-level key.",
            "The review queue sorts existing unresolved dated-CUSIP, dated, total-symbol and unconfirmed-event counts in that order. It predicts no acquisition benefit or correctness.",
            "Quarantined source claims can appear in evidence diagnostics; their counts do not authorize ingestion or restore trust.",
        ],
    }


def write_diagnostics(report: dict, directory: Path) -> None:
    """Write compact source/family metrics; leave all source tables unchanged."""
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / "source_diagnostics.json"
    temporary = target.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(temporary, target)
    target = directory / "source_diagnostics.csv"
    temporary = target.with_suffix(".csv.tmp")
    columns = ["level", "name", "source_family", "family_mapping_status", *_NUMERIC]
    pd.DataFrame(report["sources"] + report["families"], columns=columns).to_csv(temporary, index=False)
    os.replace(temporary, target)
