"""Attributed delisting references for diagnostics, never training or ingestion.

Quotelinks is a recent large-company secondary reference. Its dates are claimed
last trading days, not verified exchange-delisting effective dates. The optional
primary adjudication table preserves corrections separately from the raw source.
"""
from __future__ import annotations

import csv
import io
from datetime import date

import pandas as pd

from .. import matching, symbols

QUOTELINKS_CSV = "https://www.quotelinks.com/datasets/delisted-companies-1b.csv"
QUOTELINKS_REPORT = "https://www.quotelinks.com/delisted-stocks-report.html"
REQUIRED = {"symbol", "company", "exchange", "sector", "last_trade_date", "final_close_usd",
            "market_value_usd", "outcome", "buyer_or_partner", "payment", "terms", "deal_value",
            "quotelinks_url", "source_url"}


def _iso(value: str) -> bool:
    if not isinstance(value, str) or len(value) != 10:
        return False
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def parse_quotelinks(text: str, *, retrieved_at: str) -> pd.DataFrame:
    """Fail closed on malformed CSV; retain raw claims and their publisher URLs."""
    body = text.lstrip("\ufeff")
    if not body.strip() or body.lstrip().startswith(("<", "{", "[")):
        raise ValueError("Quotelinks reference is not CSV")
    try:
        rows = list(csv.reader(io.StringIO(body), strict=True))
        if not rows or len(rows[0]) != len(set(rows[0])):
            raise ValueError("Quotelinks columns are missing or duplicated")
        if any(len(row) != len(rows[0]) for row in rows[1:] if row):
            raise ValueError("Quotelinks reference has incomplete records")
        frame = pd.read_csv(io.StringIO(body), dtype=str, keep_default_na=False)
    except (csv.Error, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        raise ValueError("Quotelinks reference contains malformed CSV") from exc
    if not REQUIRED <= set(frame.columns) or frame.empty:
        raise ValueError("Quotelinks reference schema changed or contains no rows")
    frame["ticker"] = frame["symbol"].map(symbols.canonical)
    if frame["ticker"].eq("").any() or frame["company"].str.strip().eq("").any():
        raise ValueError("Quotelinks reference has invalid symbols or blank company names")
    if not frame["last_trade_date"].map(_iso).all():
        raise ValueError("Quotelinks reference contains invalid calendar dates")
    if frame["last_trade_date"].lt("2021-10-18").any():
        raise ValueError("Quotelinks row predates the publisher's stated universe")
    if frame.duplicated(["ticker", "last_trade_date"]).any():
        raise ValueError("Quotelinks reference duplicates ticker/date keys")
    frame["reference_file_url"] = QUOTELINKS_CSV
    frame["attribution_url"] = QUOTELINKS_REPORT
    frame["retrieved_at"] = retrieved_at
    frame["reference_role"] = "external_secondary_holdout_only"
    frame["reference_date_basis"] = "publisher_claimed_last_trading_day"
    return frame.reset_index(drop=True)


def _primary_last_trade(adjudications: pd.DataFrame | None) -> dict[str, dict]:
    if adjudications is None or adjudications.empty:
        return {}
    required = {"ticker", "date_kind", "date", "source_url", "source_type"}
    if not required <= set(adjudications):
        raise ValueError("Primary adjudication schema is incomplete")
    out = {}
    for r in adjudications.to_dict("records"):
        if r["date_kind"] != "last_trade_date":
            continue
        t = symbols.canonical(r["ticker"])
        if not t or not _iso(r["date"]) or r["source_type"] != "primary_exchange":
            raise ValueError("Last-trade adjudications require a valid primary-exchange fact")
        if t in out and out[t]["date"] != r["date"]:
            raise ValueError("Conflicting primary last-trade adjudications")
        out[t] = r
    return out


def evaluate_delistings(identity: pd.DataFrame, reference: pd.DataFrame,
                        adjudications: pd.DataFrame | None = None) -> pd.DataFrame:
    """Describe boundary agreement without equating unlike event dates.

    Name agreement is a weak matching diagnostic, not issuer ground truth. The
    model's valid_to can describe an observation endpoint, symbol change, exchange
    delisting or filing-based estimate. Calendar gaps are therefore descriptive;
    this function deliberately returns no overall accuracy score.
    """
    required = {"ticker", "issuer_id", "issuer_name", "valid_from", "valid_to"}
    if not required <= set(identity):
        raise ValueError("Identity table is missing boundary-diagnostic columns")
    if not {"ticker", "company", "last_trade_date", "source_url"} <= set(reference):
        raise ValueError("Reference table is missing fields")
    if "sources" in identity:
        source_names = {s.strip().lower() for value in identity["sources"].fillna("")
                        for s in str(value).split(",")}
        if any("quotelinks" in s for s in source_names):
            raise ValueError("Quotelinks is present in identity inputs; this is no longer a held-out comparison")
    ident = identity.copy()
    ident["ticker"] = ident["ticker"].map(symbols.canonical)
    # The release can hold tens of thousands of symbols, while this selected
    # holdout contains hundreds. Do not materialize a Python group per unrelated
    # symbol or copy its wide provenance/name columns into diagnostic records.
    wanted = set(reference["ticker"].map(symbols.canonical))
    columns = [c for c in ("ticker", "issuer_id", "issuer_name", "cik", "valid_from", "valid_to",
                           "valid_from_min", "valid_to_max", "end_reason") if c in ident]
    ident = ident.loc[ident["ticker"].isin(wanted), columns]
    groups = {t: g.to_dict("records") for t, g in ident.groupby("ticker", sort=False)}
    primary = _primary_last_trade(adjudications)
    results = []
    for ref in reference.to_dict("records"):
        ticker = symbols.canonical(ref["ticker"])
        original = str(ref["last_trade_date"])
        corrected = primary.get(ticker)
        day = corrected["date"] if corrected else original
        row = {"ticker": ticker, "reference_company": ref["company"],
               "publisher_last_trade_date": original, "comparison_date": day,
               "primary_last_trade_date": corrected["date"] if corrected else "",
               "reference_date_conflict": bool(corrected and corrected["date"] != original),
               "primary_source_url": corrected["source_url"] if corrected else "",
               "outcome_source_url": ref["source_url"],
               "reference_verification": "primary_last_trade_adjudicated" if corrected else "secondary_unadjudicated",
               "model_status_at_reference": "unknown_ticker", "model_cik": "", "model_issuer": "",
               "model_valid_from": "", "model_valid_to": "", "model_end_reason": "",
               "name_score": 0.0, "model_end_minus_reference_days": None,
               "boundary_relation": "not_comparable", "semantic_review_required": True}
        candidates = groups.get(ticker, [])
        if not candidates:
            results.append(row)
            continue
        named = []
        for candidate in candidates:
            score = matching.name_score(str(candidate["issuer_name"]), str(ref["company"]))
            if score >= matching.MATCH_THRESHOLD:
                start = str(candidate["valid_from"])
                end = str(candidate["valid_to"]) if pd.notna(candidate["valid_to"]) and candidate["valid_to"] else "9999-12-31"
                distance = (date.fromisoformat(start) - date.fromisoformat(day)).days if day < start else (
                    (date.fromisoformat(day) - date.fromisoformat(end)).days if day > end else 0)
                named.append((distance, -score, start, end, candidate))
        if not named:
            row["model_status_at_reference"] = "company_name_unresolved"
            results.append(row)
            continue
        named.sort(key=lambda x: (x[0], x[1], x[2]))
        distance, neg_score, start, end, candidate = named[0]
        exact = [x for x in named if x[2] <= day <= x[3]]
        owners = {str(x[4]["issuer_id"]) for x in exact}
        if len(owners) > 1:
            status = "ambiguous_identity"
        elif exact:
            status = "name_agrees_inside_period"
        else:
            lo = candidate.get("valid_from_min") or start
            hi = candidate.get("valid_to_max") or end
            lo = str(lo) if pd.notna(lo) else start
            hi = str(hi) if pd.notna(hi) else end
            status = "name_agrees_uncertain_boundary" if lo <= day <= hi else "name_agrees_outside_period"
        model_end = "" if end == "9999-12-31" else end
        gap = (date.fromisoformat(model_end) - date.fromisoformat(day)).days if model_end else None
        relation = ("model_period_open_after_reference" if not model_end else
                    "same_calendar_day_different_semantics_possible" if gap == 0 else
                    "model_end_before_reference" if gap < 0 else "model_end_after_reference")
        row.update(model_status_at_reference=status, model_cik=str(candidate.get("cik", "") or ""),
                   model_issuer=candidate["issuer_name"], model_valid_from=start, model_valid_to=model_end,
                   model_end_reason=str(candidate.get("end_reason", "") or ""), name_score=round(-neg_score, 4),
                   model_end_minus_reference_days=gap, boundary_relation=relation)
        results.append(row)
    return pd.DataFrame(results)
