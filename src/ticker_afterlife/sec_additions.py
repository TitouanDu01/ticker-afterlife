"""Native current SEC confirmations; no historical ticker inference or ingestion."""
from __future__ import annotations

import csv
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import re

import pandas as pd

from .symbols import canonical

EXCHANGES = {"Q": "NASDAQ", "N": "NYSE", "A": "NYSE American", "P": "NYSE Arca", "Z": "Cboe BZX", "V": "IEX"}


def clean_cik(value) -> str:
    text = re.sub(r"\.0$", "", str(value or "").strip()).lstrip("0")
    return text if re.fullmatch(r"[1-9]\d*", text) else ""


def venue(value: str) -> str:
    text = str(value or "").strip()
    return {"NASDAQ": "NASDAQ", "NYSE": "NYSE", "OTC": "OTC", "TXSE": "TXSE"}.get(text.upper(), text)


def classify_security(name: str, etf: str = "") -> tuple[str, str]:
    """Transparent hints from the official directory, not independent adjudication."""
    if etf == "Y":
        return "ETF", "official_directory_ETF_flag"
    # A unit can contain warrants or rights; those component descriptions do
    # not turn the separately listed unit into a warrant or right.
    if re.search(r"\bunits?\s*,?\s*each\s+consisting\b", name, re.I):
        return "UNIT", "rule_from_explicit_unit_composition"
    tests = [("PFD", r"\b(?:preferred|preference)\b"),
             ("ADRC", r"\bamerican depositary (?:shares|receipts)\b"),
             ("PFD", r"\bdepositary shares\b"),
             ("WARRANT", r"\bwarrants?\b"), ("RIGHT", r"\brights?\b"),
             ("UNIT", r"\bunits?\b"), ("NOTE", r"\b(?:notes?|bonds?|debentures?)\b"),
             ("FUND", r"\bfund\b"),
             ("CS", r"\b(?:common stock|common shares|ordinary shares|ordinary share|capital stock)\b")]
    for kind, pattern in tests:
        if re.search(pattern, name, re.I):
            return kind, "rule_from_official_security_name"
    return "", "unknown_security_class"


def parse_directory(payload: bytes, source: str) -> tuple[list[dict], str]:
    text = payload.decode("utf-8-sig", errors="replace")
    creation = next((line for line in text.splitlines() if line.startswith("File Creation Time")), "")
    lines = [line for line in text.splitlines() if line and not line.startswith("File Creation Time")]
    reader = csv.DictReader(io.StringIO("\n".join(lines)), delimiter="|")
    if not reader.fieldnames or "Security Name" not in reader.fieldnames:
        raise ValueError("Official directory schema missing")
    symbol_column = next((column for column in ["Symbol", "ACT Symbol", "NASDAQ Symbol"] if column in reader.fieldnames), None)
    if not symbol_column:
        raise ValueError("Official directory symbol column missing")
    rows = []
    for raw in reader:
        ticker = canonical(raw.get(symbol_column, ""))
        if not ticker:
            continue
        sec_type, basis = classify_security(raw.get("Security Name", ""), raw.get("ETF", ""))
        exchange = "NASDAQ" if source == "nasdaqlisted" else EXCHANGES.get(raw.get("Exchange", ""), raw.get("Exchange", ""))
        rows.append({"ticker": ticker, "raw_ticker": raw.get(symbol_column, ""),
                     "security_name": raw.get("Security Name", ""), "exchange": exchange,
                     "sec_type": sec_type, "classification_basis": basis,
                     "native_ETF": raw.get("ETF", ""), "test_issue": raw.get("Test Issue", ""),
                     "financial_status": raw.get("Financial Status", ""), "directory_source": source})
    return rows, creation


def validate_profile(doc: dict, expected_cik: str) -> str | None:
    if not isinstance(doc, dict) or clean_cik(doc.get("cik")) != clean_cik(expected_cik):
        return "native_CIK_mismatch_or_missing"
    if not str(doc.get("name", "")).strip():
        return "native_name_missing"
    tickers, exchanges = doc.get("tickers"), doc.get("exchanges")
    if not isinstance(tickers, list) or not isinstance(exchanges, list) or len(tickers) != len(exchanges):
        return "unaligned_native_ticker_exchange_arrays"
    if any(not isinstance(value, str) for value in tickers) or any(value is not None and not isinstance(value, str) for value in exchanges):
        return "invalid_native_ticker_exchange_values"
    return None


def verify_lead(lead: dict, doc: dict | None, directory_rows: list[dict], active_ciks: set[str]) -> dict:
    ticker, cik = canonical(lead["ticker"]), clean_cik(lead["cik"])
    result = {"raw_ticker": lead["ticker"], "ticker": ticker, "cik": cik,
              "feed_name": lead["name"], "feed_exchange": lead["exchange"],
              "feed_observation_at_utc": lead["observation_at_utc"],
              "verification_status": "quarantined", "reason": "", "sec_type": "",
              "classification_basis": "unknown_security_class", "directory_exchange": "",
              "directory_security_name": "", "directory_sources": "", "scope_status": "unknown"}
    result["official_directory_matches"] = len(directory_rows)
    if doc is None:
        result["reason"] = "profile_unavailable_or_invalid_JSON"
        return result
    result["native_tickers_json"] = json.dumps(doc.get("tickers", []))
    result["native_exchanges_json"] = json.dumps(doc.get("exchanges", []))
    result["native_profile_CIK"] = clean_cik(doc.get("cik"))
    invalid = validate_profile(doc, cik)
    if invalid:
        result["reason"] = invalid
        return result
    result["native_profile_name"] = doc["name"]
    pairs = [(canonical(t), venue(x)) for t, x in zip(doc["tickers"], doc["exchanges"])]
    own = [(t, x) for t, x in pairs if t == ticker]
    if not own:
        result["reason"] = "ticker_not_in_current_native_profile"
        return result
    feed_venue = venue(lead["exchange"])
    known_native_venues = {x for _, x in own if x}
    if feed_venue and known_native_venues and feed_venue not in known_native_venues:
        result["reason"] = "current_native_exchange_disagrees_with_feed"
        return result
    if active_ciks and cik not in active_ciks:
        result["reason"] = "existing_active_canonical_CIK_conflict"
        return result
    result["native_exchange"] = next((x for _, x in own if x == feed_venue), own[0][1])
    non_test = [row for row in directory_rows if row.get("test_issue") != "Y"]
    compatible = [row for row in non_test if not feed_venue or row["exchange"] == feed_venue]
    if directory_rows and not non_test:
        result["reason"] = "official_directory_test_issue"
        return result
    if non_test and not compatible:
        result["reason"] = "official_directory_exchange_conflict"
        return result
    if feed_venue and not known_native_venues and not compatible:
        result["reason"] = "native_venue_unknown_and_directory_unconfirmed"
        return result
    kinds = {row["sec_type"] for row in compatible if row["sec_type"]}
    if len(kinds) > 1:
        result["reason"] = "official_directory_security_class_conflict"
        return result
    if compatible:
        row = compatible[0]
        result.update({"sec_type": next(iter(kinds), ""), "classification_basis": row["classification_basis"],
                       "directory_exchange": row["exchange"], "directory_security_name": row["security_name"],
                       "directory_sources": "|".join(sorted({item["directory_source"] for item in compatible}))})
    result["resolved_exchange"] = result["native_exchange"] or (compatible[0]["exchange"] if compatible else "")
    result["verification_status"] = "accepted_current_association"
    result["reason"] = "native_SEC_profile_confirms_current_ticker_CIK"
    result["scope_status"] = ("NYSE_Nasdaq_stock_name_hint" if result["sec_type"] in {"CS", "ADRC"}
                              and result["resolved_exchange"] in {"NYSE", "NASDAQ"} else
                              "known_other_security" if result["sec_type"] else "unknown_security_class")
    return result


def stage_audit(root: Path, stage: Path, source: Path) -> dict:
    manifest = json.loads((stage / "collection_manifest.json").read_text(encoding="utf-8"))
    if hashlib.sha256(source.read_bytes()).hexdigest() != manifest["source_sha256"]:
        raise ValueError("Fixed input SHA changed")
    leads = pd.read_csv(source, dtype=str, keep_default_na=False)
    if len(leads) != 542:
        raise ValueError("Fixed input must contain542 rows")
    receipts = {row["key"]: row for row in manifest["files"]}
    directory, directory_audit = [], []
    for key in ["nasdaqlisted", "otherlisted"]:
        receipt = receipts.get(key, {})
        status = {"source": key, "http_status": receipt.get("http_status"), "parsed_rows": 0}
        if receipt.get("http_status") == 200:
            path = stage / receipt["local_path"]
            if hashlib.sha256(path.read_bytes()).hexdigest() != receipt["sha256"]:
                raise ValueError("Directory source SHA mismatch")
            try:
                rows, creation = parse_directory(path.read_bytes(), key)
                if len(rows) < 500:
                    raise ValueError("Suspiciously short directory")
                directory.extend(rows)
                status.update({"parsed_rows": len(rows), "printed_creation_line": creation})
            except ValueError as exc:
                status["failure"] = str(exc)
        directory_audit.append(status)
    by_symbol = {}
    for row in directory:
        by_symbol.setdefault(row["ticker"], []).append(row)
    identity_path = root / "data/release/identity.parquet"
    identity_sha = hashlib.sha256(identity_path.read_bytes()).hexdigest()
    identity = pd.read_parquet(identity_path, columns=["ticker", "cik", "is_active"])
    active = identity.loc[identity.is_active & identity.cik.ne("")].groupby("ticker").cik.agg(set).to_dict()
    known_symbols = set(identity.ticker)
    known_pairs = set(identity[["ticker", "cik"]].itertuples(index=False, name=None))
    documents, profile_errors = {}, {}
    for cik in leads.cik.unique():
        key = f"CIK{int(cik):010d}"
        receipt = receipts.get(key, {})
        if receipt.get("http_status") != 200:
            profile_errors[cik] = "HTTP_or_network_failure"
            continue
        path = stage / receipt["local_path"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != receipt["sha256"]:
            raise ValueError("Profile source SHA mismatch")
        try:
            documents[cik] = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, UnicodeError):
            profile_errors[cik] = "invalid_JSON"
    rows, profiles, former_names = [], [], []
    for lead in leads.to_dict("records"):
        cik, ticker = clean_cik(lead["cik"]), canonical(lead["ticker"])
        result = verify_lead(lead, documents.get(cik), by_symbol.get(ticker, []), active.get(ticker, set()))
        receipt = receipts.get(f"CIK{int(cik):010d}", {})
        result.update({"profile_url": receipt.get("url", ""), "profile_sha256": receipt.get("sha256", ""),
                       "profile_retrieved_at_utc": receipt.get("retrieved_at_utc", ""),
                       "profile_http_status": receipt.get("http_status"),
                       "canonical_symbol_previously_known": ticker in known_symbols,
                       "canonical_ticker_CIK_previously_known": (ticker, cik) in known_pairs})
        if cik in profile_errors:
            result["reason"] = profile_errors[cik]
        rows.append(result)
    audits = pd.DataFrame(rows).fillna("")
    accepted = audits.loc[audits.verification_status.eq("accepted_current_association")].copy()
    for cik, doc in documents.items():
        if validate_profile(doc, cik):
            continue
        receipt = receipts[f"CIK{int(cik):010d}"]
        recent = doc.get("filings", {}).get("recent", {})
        dates = [date for date in recent.get("filingDate", []) if date]
        ranges = doc.get("filings", {}).get("files", [])
        dates += [item["filingFrom"] for item in ranges if item.get("filingFrom")]
        dates += [item["filingTo"] for item in ranges if item.get("filingTo")]
        profiles.append({"cik": cik, "name": doc["name"], "tickers_json": json.dumps(doc["tickers"]),
                         "exchanges_json": json.dumps(doc["exchanges"]), "sic": str(doc.get("sic", "")),
                         "entity_type": doc.get("entityType", ""), "state": doc.get("stateOfIncorporation", ""),
                         "first_covered_filing_date": min(dates) if dates else "",
                         "last_covered_filing_date": max(dates) if dates else "",
                         "filing_date_scope": "recent_payload_and_archived_file_index_coverage_not_listing_lifetime",
                         "forms_json": json.dumps(sorted(set(recent.get("form", [])))),
                         "source_url": receipt["url"], "retrieved_at_utc": receipt["retrieved_at_utc"],
                         "sha256": receipt["sha256"]})
        for name in doc.get("formerNames", []) or []:
            if isinstance(name, dict) and name.get("name"):
                former_names.append({"cik": cik, "name": name["name"], "from": name.get("from", ""),
                                     "to": name.get("to", ""), "source_url": receipt["url"],
                                     "retrieved_at_utc": receipt["retrieved_at_utc"],
                                     "date_basis": "native_former_name_interval_not_ticker_validity"})
    observations = []
    for row in accepted.to_dict("records"):
        day = row["profile_retrieved_at_utc"][:10]
        observations.append({"source": "sec_verified_additions_20261115", "ticker": row["ticker"],
                             "raw_ticker": row["raw_ticker"], "cik": row["cik"], "name": row["native_profile_name"],
                             "exchange": row["resolved_exchange"], "sec_type": row["sec_type"], "figi": "",
                             "first_seen": day, "last_seen": day, "n_obs": 1,
                             "observed_at_utc": row["profile_retrieved_at_utc"],
                             "date_basis": "current_retrieval_observation_only_not_exchange_effective",
                             "source_url": row["profile_url"], "source_sha256": row["profile_sha256"],
                             "classification_basis": row["classification_basis"]})
    outputs = {"per542_audit.csv": audits, "accepted_current_observations.csv": pd.DataFrame(observations),
               "quarantined_leads.csv": audits.loc[~audits.verification_status.eq("accepted_current_association")],
               "verified_issuer_profiles.csv": pd.DataFrame(profiles), "native_former_names.csv": pd.DataFrame(former_names),
               "genuine_new_symbol_matrix.csv": audits.loc[~audits.canonical_symbol_previously_known],
               "official_directory_observations.csv": pd.DataFrame(directory)}
    for filename, frame in outputs.items():
        frame.to_csv(stage / filename, index=False)
    assert hashlib.sha256(identity_path.read_bytes()).hexdigest() == identity_sha
    summary = {"input_rows": len(audits), "native_profile_requests": int(leads.cik.nunique()),
               "valid_native_profiles": len(profiles), "native_former_names": len(former_names),
               "accepted_current_associations": len(accepted), "quarantined": len(audits) - len(accepted),
               "reasons": audits.reason.value_counts().to_dict(), "security_type_hints": accepted.sec_type.value_counts().to_dict(),
               "scope_status": accepted.scope_status.value_counts().to_dict(),
               "existing_canonical_symbols_after_normalization": int(audits.canonical_symbol_previously_known.sum()),
               "genuinely_new_canonical_symbols": int((~audits.canonical_symbol_previously_known).sum()),
               "accepted_genuinely_new_symbols": int((~accepted.canonical_symbol_previously_known).sum()),
               "directory_audit": directory_audit, "local_identity_sha256": identity_sha, "local_identity_unchanged": True,
               "current_clock_only": True, "same_SEC_publisher_not_independent_gold": True,
               "model_fits": 0, "canonical_data_writes": 0}
    (stage / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    transfer = {"created_at_utc": datetime.now(timezone.utc).isoformat(), "source_input_sha256": manifest["source_sha256"],
                "partial_lead_batch_not_a_complete_daily_snapshot": True, "original_10404_feed_remains_reserved": True,
                "files": [{"path": filename, "bytes": (stage / filename).stat().st_size,
                           "sha256": hashlib.sha256((stage / filename).read_bytes()).hexdigest(), "rows": len(frame)}
                          for filename, frame in outputs.items()], "accepted_source_receipt_keys": sorted({f"CIK{int(cik):010d}" for cik in accepted.cik}),
                "limitations": ["Native SEC confirmation is same-publisher agreement, not independent legal/security gold.",
                                "Every ticker claim is current-only. Former names/filing coverage do not backdate ticker ownership.",
                                "Directory has no CIK; printed-name classification is a disclosed rule, not authoritative common-stock certification.",
                                "Missing directory coverage leaves security class unresolved; accepted issuer associations do not imply in-scope common stocks."]}
    (stage / "transfer_manifest.json").write_text(json.dumps(transfer, indent=2) + "\n", encoding="utf-8")
    return summary
