"""Explicit start-date evidence, separate from company IPO/name metadata.

An observation-only floor limits the reconstructed coverage; it does not assert
that the security first traded that day. A primary first-trading-day record can
correct an IPO pricing-date proxy for one explicitly identified ticker/issuer.
"""
from __future__ import annotations

from datetime import date
from urllib.parse import urlparse

import pandas as pd

from . import config, symbols

REFERENCE = "ticker_start_constraints.csv"
REQUIRED = {"ticker", "cik", "date", "constraint_kind", "source_url", "evidence"}
KINDS = {"current_observation_only", "primary_filing_observation_start", "primary_first_trading_day",
         "primary_symbol_transition"}
SEC_HOSTS = {"www.sec.gov", "data.sec.gov"}
# These two actual issuer-hosted filing copies were independently downloaded
# for the bounded LRW/TBI and APAT/CLFD action audit. Other constraint kinds
# retain the native SEC-only policy.
TRANSITION_ISSUER_HOSTS = {"investor.trueblue.com", "ir.seeclearfield.com"}


def validate(frame: pd.DataFrame) -> pd.DataFrame:
    if not REQUIRED <= set(frame):
        raise ValueError("Ticker start constraints have an incomplete schema")
    out = frame.fillna("").astype(str).copy()
    if out.duplicated(["ticker", "cik"]).any():
        raise ValueError("Conflicting or duplicate ticker/issuer start constraints")
    for r in out.to_dict("records"):
        if not r["ticker"] or symbols.canonical(r["ticker"]) != r["ticker"]:
            raise ValueError("Start constraints require canonical symbols")
        if not r["cik"].isdigit() or r["cik"].startswith("0"):
            raise ValueError("Start constraints require explicit positive native CIKs")
        if r["constraint_kind"] not in KINDS or not r["evidence"].strip():
            raise ValueError("Start constraints need a supported kind and evidence")
        try:
            if date.fromisoformat(r["date"]).isoformat() != r["date"]:
                raise ValueError()
        except ValueError as exc:
            raise ValueError("Start constraints need ISO calendar dates") from exc
        parsed = urlparse(r["source_url"])
        allowed_hosts = SEC_HOSTS | (TRANSITION_ISSUER_HOSTS if r["constraint_kind"] == "primary_symbol_transition" else set())
        if parsed.scheme != "https" or parsed.hostname not in allowed_hosts:
            raise ValueError("Start evidence needs native SEC or an explicitly allowed transition issuer host")
    return out


def load() -> dict[str, list[dict]]:
    path = config.DATA / "reference" / REFERENCE
    if not path.exists():
        return {}
    frame = validate(pd.read_csv(path, dtype=str, keep_default_na=False))
    return {ticker: group.to_dict("records") for ticker, group in frame.groupby("ticker")}


def apply(ticker: str, segments: list[dict], ticker_claims: pd.DataFrame,
          reference: dict[str, list[dict]]) -> None:
    for record in reference.get(ticker, []):
        issuer = record["cik"]
        owned = [s for s in segments if s["issuer"] == issuer]
        if not owned:
            continue
        segment = owned[0]
        target = date.fromisoformat(record["date"]).toordinal()
        if target > segment["hi"]:
            raise ValueError("Start constraint is beyond the observed segment end")
        kind = record["constraint_kind"]
        if kind in {"current_observation_only", "primary_filing_observation_start"}:
            prior = ticker_claims[ticker_claims["issuer"].eq(issuer)]
            if "source" in prior:
                prior = prior[~prior.source.eq("openfigi_last")]
            # New dated evidence can supersede this coverage-only floor. A current
            # observation never erases an actual earlier same-owner source claim.
            if not prior.empty and int(prior["start"].min()) < target:
                continue
            target = max(target, segment["lo"])
        elif kind == "primary_symbol_transition":
            # A documented transition rules out an earlier assignment of this
            # symbol to this filer, even if retrospective metadata claims it.
            # It is a strict lower bound, not permission to fill an otherwise
            # unobserved history backward from a much later first observation.
            target = max(target, segment["lo"])
        elif abs(segment["lo"] - target) > 400:
            raise ValueError("Primary first-trading correction is outside the bounded window")
        shift = target - segment["lo"]
        segment["lo"] = segment["lo_min"] = target
        segment["inferred_days"] = max(0, segment.get("inferred_days", 0) - shift)
        segment.pop("ipo_start", None)
        segment.pop("directory_start", None)
        segment.update(start_date_basis=kind, start_reference_date=record["date"],
                       start_source_url=record["source_url"])


def metadata(segment: dict) -> dict:
    return {key: segment.get(key, "") for key in
            ("start_date_basis", "start_reference_date", "start_source_url")}
