"""A discovery universe containing every observed or evidenced ticker.

This is a symbol inventory, not a delisted-stock ground-truth table. An identity
row means the resolver contains a period, not that its issuer attribution is
verified. Evidence date envelopes combine different kinds of dated facts and
must never be interpreted as listing/delisting dates or continuous lifetimes.
"""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

from . import config, symbols
from .quality import is_iso_date

COLUMNS = [
    "ticker", "has_resolved_identity", "has_current_identity", "has_historical_evidence",
    "vendor_delisted_unconfirmed", "vendor_inactive_unconfirmed", "n_identity_periods", "n_identity_issuers", "n_evidence_rows",
    "n_sources", "n_source_families", "sources", "source_families", "identity_sources", "evidence_sources",
    "evidence_kinds", "identity_first_date", "identity_last_observed_date", "evidence_first_date",
    "evidence_last_date", "example_name", "example_name_source",
]


def _text(value) -> str:
    return "" if pd.isna(value) else str(value).strip()


def source_family(source: str) -> str:
    """Collapse known mirrors/endpoints to their originating data family."""
    if source.startswith(("sec_", "wb_sec_", "quarantined_wb_sec_")) or source == "edgar_fts":
        return "sec"
    if source.startswith("massive_"):
        return "massive"
    if source.startswith(("nasdaq_", "wb_nasdaq_")):
        return "nasdaq"
    if source.startswith("kibot"):
        return "kibot"
    if source.startswith("csi"):
        return "csi"
    if source.startswith("occ_"):
        return "occ"
    if source.startswith("alphavantage"):
        return "alphavantage"
    return {"rr_symbols": "nasdaq", "cmu_2008": "cmu", "ritter_ipo": "ritter",
            "ritter_ipos": "ritter", "wrds_sp500": "wrds", "fja_sp500": "github_fja05680",
            "nyse_corpax": "nyse", "nasd_nms_notice": "finra"}.get(source, source)


def _dates(values) -> list[str]:
    return sorted({_text(value) for value in values if is_iso_date(value)})


def build_universe(identity: pd.DataFrame, evidence: pd.DataFrame,
                   observations: pd.DataFrame | None = None) -> pd.DataFrame:
    """One canonical ticker per row, retaining evidence strength and provenance.

    ``identity_last_observed_date`` comes exclusively from source observation
    ``last_seen`` dates. It stays blank if observations are unavailable; a
    pinned ``valid_to`` is never substituted for a source observation.
    ``has_current_identity`` uses the release's is_active flag, so it describes
    release state rather than making a fresh claim about today's exchange list.
    """
    required = {"identity": (identity, {"ticker", "issuer_id", "valid_from", "is_active", "sources"}),
                "evidence": (evidence, {"ticker", "source", "first_date", "last_date"})}
    for label, (frame, fields) in required.items():
        missing = fields - set(frame.columns)
        if missing:
            raise ValueError(f"{label} is missing columns: {', '.join(sorted(missing))}")
    ident, facts = identity.copy(), evidence.copy()
    for frame in (ident, facts):
        frame["ticker"] = frame["ticker"].map(symbols.canonical)
    ident = ident.loc[ident["ticker"].ne("")]
    facts = facts.loc[facts["ticker"].ne("")]

    records: dict[str, dict] = {}

    def record(ticker):
        if ticker not in records:
            records[ticker] = {"ticker": ticker, "identity_rows": [], "evidence_rows": [],
                               "identity_sources": set(), "evidence_sources": set(), "evidence_kinds": set(),
                               "observed_dates": [], "vendor_delisted_unconfirmed": False,
                               "vendor_inactive_unconfirmed": False}
        return records[ticker]

    for row in ident.to_dict("records"):
        rec = record(row["ticker"])
        rec["identity_rows"].append(row)
        rec["identity_sources"].update(s.strip() for s in _text(row["sources"]).split(",") if s.strip())
    for row in facts.to_dict("records"):
        rec = record(row["ticker"])
        rec["evidence_rows"].append(row)
        source = _text(row["source"])
        if source:
            rec["evidence_sources"].add(source)
        kind = _text(row.get("evidence_kind", ""))
        if kind:
            rec["evidence_kinds"].add(kind)
        if source.startswith("kibot") and (_text(row.get("vendor_status", "")) == "vendor_delisted_unconfirmed"
                or "vendor_delisted_unconfirmed" in _text(row.get("note", ""))):
            rec["vendor_delisted_unconfirmed"] = True
        if source.startswith("csi") and _text(row.get("vendor_status", "")) == "vendor_inactive_unconfirmed":
            rec["vendor_inactive_unconfirmed"] = True

    if observations is not None:
        if not {"ticker", "last_seen"} <= set(observations.columns):
            raise ValueError("observations must include ticker and last_seen")
        for raw_ticker, last_seen in observations[["ticker", "last_seen"]].itertuples(index=False, name=None):
            ticker = symbols.canonical(raw_ticker)
            if ticker in records and records[ticker]["identity_rows"] and is_iso_date(last_seen):
                records[ticker]["observed_dates"].append(_text(last_seen))

    rows = []
    for ticker, rec in records.items():
        ids, ev = rec["identity_rows"], rec["evidence_rows"]
        identity_sources, evidence_sources = rec["identity_sources"], rec["evidence_sources"]
        sources = identity_sources | evidence_sources
        families = {source_family(s) for s in sources}
        identity_dates = _dates(row["valid_from"] for row in ids)
        evidence_dates = _dates(row[key] for row in ev for key in ("first_date", "last_date"))
        # One bounded example keeps the inventory practical without pretending
        # that a recycled ticker has one eternal company name.
        named_ids = sorted((row for row in ids if _text(row.get("issuer_name", ""))),
                           key=lambda row: _text(row["valid_from"]), reverse=True)
        named_ev = sorted((row for row in ev if _text(row.get("name", ""))),
                          key=lambda row: (_text(row["last_date"]), _text(row["first_date"])), reverse=True)
        if named_ids:
            name, name_source = _text(named_ids[0]["issuer_name"]), "identity"
        elif named_ev:
            name, name_source = _text(named_ev[0]["name"]), _text(named_ev[0]["source"])
        else:
            name = name_source = ""
        rows.append({"ticker": ticker, "has_resolved_identity": bool(ids),
                     "has_current_identity": any(bool(row["is_active"]) for row in ids),
                     "has_historical_evidence": bool(ev),
                     "vendor_delisted_unconfirmed": rec["vendor_delisted_unconfirmed"],
                     "vendor_inactive_unconfirmed": rec["vendor_inactive_unconfirmed"],
                     "n_identity_periods": len(ids),
                     "n_identity_issuers": len({_text(row["issuer_id"]) for row in ids if _text(row["issuer_id"])}),
                     "n_evidence_rows": len(ev), "n_sources": len(sources), "n_source_families": len(families),
                     "sources": ",".join(sorted(sources)), "source_families": ",".join(sorted(families)),
                     "identity_sources": ",".join(sorted(identity_sources)), "evidence_sources": ",".join(sorted(evidence_sources)),
                     "evidence_kinds": ",".join(sorted(rec["evidence_kinds"])),
                     "identity_first_date": identity_dates[0] if identity_dates else "",
                     "identity_last_observed_date": max(rec["observed_dates"], default=""),
                     "evidence_first_date": evidence_dates[0] if evidence_dates else "",
                     "evidence_last_date": evidence_dates[-1] if evidence_dates else "",
                     "example_name": name[:240], "example_name_source": name_source})
    return pd.DataFrame(rows, columns=COLUMNS).sort_values("ticker").reset_index(drop=True)


def load_observations(directory: Path) -> pd.DataFrame:
    """Read just ticker/observation endpoints, without changing stored runs."""
    import pyarrow.parquet as pq
    from .build import source_assessments

    assessments = source_assessments()
    parts = []
    for path in sorted(directory.glob("*.parquet")):
        if assessments.get(path.stem, {}).get("status") == "quarantined":
            continue
        if {"ticker", "last_seen"} <= set(pq.read_schema(path).names):
            parts.append(pd.read_parquet(path, columns=["ticker", "last_seen"]))
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["ticker", "last_seen"])


def write_universe(frame: pd.DataFrame, directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    config.write_parquet_atomic(frame, directory / "universe.parquet")
    csv_path = directory / "universe.csv.gz"
    temporary = csv_path.with_suffix(".gz.tmp")
    frame.to_csv(temporary, index=False, compression="gzip")
    os.replace(temporary, csv_path)
