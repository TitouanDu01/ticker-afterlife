"""Apply independently documented, issuer-scoped ticker non-use intervals.

An issuer can survive while its ticker changes. These exclusions remove a
known false continuity in reconstructed periods; they do not establish global
ticker absence, identify another issuer, or change raw source observations.
"""
from __future__ import annotations

import json
from datetime import date, timedelta

import pandas as pd

from . import security


def _day(value: str) -> date:
    if not isinstance(value, str) or len(value) != 10:
        raise ValueError("identity gap dates require exact ISO calendar dates")
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("identity gap dates require exact ISO calendar dates")
    return parsed


def _metadata(row: dict, gap: dict, reference: dict) -> None:
    flags = set(filter(None, str(row.get("identity_quality_flags", "")).split(",")))
    flags.add("primary_verified_symbol_gap")
    row["identity_quality_flags"] = ",".join(sorted(flags))
    basis = row.get("boundary_basis", "")
    bases = set(filter(None, str(basis).split("|"))) if pd.notna(basis) else set()
    bases.add("primary_verified_symbol_gap")
    row["boundary_basis"] = "|".join(sorted(bases))
    existing = row.get("verified_symbol_gaps", "")
    facts = json.loads(existing) if isinstance(existing, str) and existing else []
    fact = {"ticker": gap["ticker"], "cik": gap["cik"], "valid_from": gap["valid_from"],
            "valid_through": gap["valid_through"], "scope": gap["scope"],
            "source_urls": [reference["sources"][key]["url"] for key in gap["source_ids"]]}
    if fact not in facts:
        facts.append(fact)
    row["verified_symbol_gaps"] = json.dumps(facts, sort_keys=True)


def apply_symbol_gaps(identity: pd.DataFrame, reference: dict, *, as_of: str) -> pd.DataFrame:
    """Clip exact and possible windows only for the documented ticker/CIK.

    Apply after name-derived CIK enrichment, before period summaries. A complete
    verified past gap can split an open period into two. It cannot manufacture a
    successor when no exact period extends beyond the gap. Future intervals are
    not applied to an earlier reconstruction. Input frames remain untouched.
    """
    cutoff = _day(as_of)
    ref = security.validate_reference(reference)
    required = {"ticker", "cik", "valid_from", "valid_to", "is_active"}
    if missing := required - set(identity):
        raise ValueError(f"identity gap input missing columns: {sorted(missing)}")
    result = identity.copy()
    if "verified_symbol_gaps" not in result:
        result["verified_symbol_gaps"] = ""
    for gap in sorted(ref.get("symbol_gaps", []), key=lambda g: (g["ticker"], g["cik"], g["valid_from"])):
        first, last = _day(gap["valid_from"]), _day(gap["valid_through"])
        if last > cutoff:
            continue
        ciks = result["cik"].fillna("").astype(str).str.strip().str.replace(r"\.0$", "", regex=True).str.lstrip("0")
        selected = result.ticker.eq(gap["ticker"]) & ciks.eq(gap["cik"].lstrip("0"))
        if not selected.any():
            continue
        clipped = []
        for original in result.loc[selected].to_dict("records"):
            lo = _day(original["valid_from"])
            raw_end = original["valid_to"]
            hi = _day(raw_end) if pd.notna(raw_end) and raw_end != "" else date.max
            raw_min, raw_max = original.get("valid_from_min"), original.get("valid_to_max")
            lo_min = _day(raw_min) if pd.notna(raw_min) and raw_min else lo
            hi_max = _day(raw_max) if pd.notna(raw_max) and raw_max else hi
            if hi < first:
                row = dict(original)
                if hi_max >= first:
                    row["valid_to_max"] = (first - timedelta(days=1)).isoformat()
                    _metadata(row, gap, ref)
                clipped.append(row)
            elif lo > last:
                row = dict(original)
                if lo_min <= last:
                    row["valid_from_min"] = (last + timedelta(days=1)).isoformat()
                    _metadata(row, gap, ref)
                clipped.append(row)
            else:
                if lo < first:
                    row = dict(original)
                    row["valid_to"] = row["valid_to_max"] = (first - timedelta(days=1)).isoformat()
                    row["is_active"], row["end_reason"] = False, "primary_verified_symbol_gap"
                    _metadata(row, gap, ref)
                    clipped.append(row)
                if hi > last and cutoff > last:
                    row = dict(original)
                    row["valid_from"] = row["valid_from_min"] = (last + timedelta(days=1)).isoformat()
                    _metadata(row, gap, ref)
                    clipped.append(row)
        result = pd.concat([result.loc[~selected], pd.DataFrame(clipped)], ignore_index=True)
    # Splitting a period creates another primary key; retain deterministic order
    # rather than duplicating the old (ticker, segment) key.
    if "segment" in result:
        result = result.sort_values(["ticker", "valid_from", "segment"], kind="stable").reset_index(drop=True)
        result["segment"] = result.groupby("ticker", sort=False).cumcount() + 1
    return result


def gap_table(reference: dict, *, as_of: str) -> pd.DataFrame:
    """Release the exact exclusions used by the identity reconstruction."""
    cutoff = _day(as_of)
    ref = security.validate_reference(reference)
    columns = ["ticker", "cik", "valid_from", "valid_through", "scope", "source_urls", "note", "reviewed_on"]
    rows = []
    for gap in ref.get("symbol_gaps", []):
        if _day(gap["valid_through"]) <= cutoff:
            rows.append({key: gap[key] for key in ("ticker", "cik", "valid_from", "valid_through", "scope", "note")} | {
                "source_urls": json.dumps([ref["sources"][key]["url"] for key in gap["source_ids"]]),
                "reviewed_on": ref["reviewed_on"],
            })
    return pd.DataFrame(rows, columns=columns)
