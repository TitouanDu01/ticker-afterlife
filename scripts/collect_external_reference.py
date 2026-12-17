"""Collect bounded public SEC/OpenFIGI references outside production and ML inputs.

The collection is observation-time reference data, never historical identity truth.
Existing files are not overwritten; a repeated run reuses recorded responses.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife.config import sec_user_agent

STAGE = ROOT / "data/holdouts/external_security_masters/2026-11-15"
OUT = STAGE / "sec_openfigi_massive"
MAX_BYTES = 12 * 1024 * 1024


def stamp():
    return datetime.now(timezone.utc).isoformat()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def preserve():
    path = STAGE / "preservation_before.json"
    if not path.exists():
        files = sorted(p for folder in ("data/release", "data/experiments", "data/runs")
                       for p in (ROOT / folder).rglob("*") if p.is_file())
        dump(path, {str(p.relative_to(ROOT)).replace("\\", "/"): sha(p) for p in files})


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    preserve()
    manifest_path = OUT / "collection_manifest.json"
    records = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else []

    def fetch(name, url, kind, *, body=None, headers=None):
        target = OUT / name
        previous = next((r for r in records if r["path"] == name), None)
        if previous:
            if previous.get("sha256") and (not target.exists() or sha(target) != previous["sha256"]):
                raise RuntimeError("Recorded response bytes changed: " + name)
            return target if previous.get("http_status") == 200 else None
        if target.exists():
            raise FileExistsError(target)
        rec = {"path": name, "url": url, "requested_at_utc": stamp(), "kind": kind,
               "method": "POST" if body is not None else "GET", "used_for_training": False,
               "identity_truth": False}
        if body is not None:
            rec["request_body"] = body
        try:
            with requests.request(rec["method"], url, json=body, headers=headers,
                                  timeout=(12, 45), stream=True) as response:
                rec.update(http_status=response.status_code, final_url=response.url,
                           content_type=response.headers.get("Content-Type"),
                           http_last_modified=response.headers.get("Last-Modified"))
                chunks, size = [], 0
                for chunk in response.iter_content(65536):
                    size += len(chunk)
                    if size > MAX_BYTES:
                        raise ValueError("response exceeds bounded collection size")
                    chunks.append(chunk)
                target.write_bytes(b"".join(chunks))
                rec.update(bytes=target.stat().st_size, sha256=sha(target))
        except (requests.RequestException, ValueError) as exc:
            rec["error_type"] = type(exc).__name__
        rec["completed_at_utc"] = stamp()
        records.append(rec)
        dump(manifest_path, records)
        print(name, rec.get("http_status", rec.get("error_type")), rec.get("bytes", 0), flush=True)
        return target if rec.get("http_status") == 200 and "sha256" in rec else None

    docs = [
        ("openfigi_documentation.html", "https://www.openfigi.com/api/documentation"),
        ("openfigi_overview.html", "https://www.openfigi.com/about/overview"),
        ("openfigi_terms.html", "https://www.openfigi.com/docs/terms-of-service"),
        ("massive_all_tickers.html", "https://massive.com/docs/rest/stocks/tickers/all-tickers"),
        ("massive_ticker_overview.html", "https://massive.com/docs/rest/stocks/tickers/ticker-overview"),
        ("massive_security_master.html", "https://massive.com/knowledge-base/article/does-massive-have-a-downloadable-security-master"),
        ("sec_api_documentation.html", "https://www.sec.gov/search-filings/edgar-application-programming-interfaces"),
    ]
    for name, url in docs:
        fetch(name, url, "documentation", headers={"User-Agent": sec_user_agent()} if "sec.gov" in url else None)
        time.sleep(.3)
    fetch("massive_unauthenticated_response.json",
          "https://api.massive.com/v3/reference/tickers?market=stocks&limit=1",
          "unauthenticated_access_probe")
    for name in ("company_tickers.json", "company_tickers_exchange.json"):
        fetch(name, "https://www.sec.gov/files/" + name, "current_reference_snapshot",
              headers={"User-Agent": sec_user_agent()})
        time.sleep(.2)
    raw = OUT / "company_tickers_exchange.json"
    rec = next(r for r in records if r["path"] == raw.name)
    if rec.get("http_status") == 200:
        payload = json.loads(raw.read_text())
        sec = pd.DataFrame(payload["data"], columns=payload["fields"])
        sec["cik"] = sec["cik"].astype(str).str.lstrip("0")
        sec["observation_at_utc"] = rec["completed_at_utc"]
        clock = "current SEC response retrieval time; not historical validity or publication time"
        input_path = raw
    else:
        input_path = sorted((ROOT / "data/raw/snap/sec_daily").glob("*.parquet"))[-1]
        sec = pd.read_parquet(input_path).rename(columns={"name": "name"})
        sec["cik"] = sec["cik"].astype(str).str.lstrip("0")
        sec["observation_at_utc"] = input_path.stem
        clock = "existing source snapshot filename; no fresh SEC download claimed"
    sec.to_csv(OUT / "sec_listing_observations.csv", index=False)
    eligible = sec[sec["exchange"].isin(["Nasdaq", "NYSE"]) & sec["ticker"].str.fullmatch("[A-Z]{1,5}", na=False)].copy()
    eligible["selection_hash"] = eligible["ticker"].map(lambda x: hashlib.sha256(("external-reference-v1|" + x).encode()).hexdigest())
    sample = eligible.sort_values(["selection_hash", "cik"]).drop_duplicates("ticker").head(200)
    selection = OUT / "openfigi_selection.csv"
    if not selection.exists():
        sample.to_csv(selection, index=False)
    else:
        sample = pd.read_csv(selection, dtype=str, keep_default_na=False)
    protocol = {
        "created_at_utc": stamp(), "purpose": "bounded live current mapping reference, no model scoring",
        "selection": "200 lowest SHA256 external-reference-v1|ticker among SEC Nasdaq/NYSE 1-5 uppercase symbols",
        "input_path": str(input_path.relative_to(ROOT)).replace("\\", "/"),
        "input_sha256": sha(input_path), "selection_sha256": sha(selection), "clock": clock,
        "new_unseen_ML_companies_claimed": False, "sample_size": len(sample),
        "requested_exchCode": "US", "includeUnlistedEquities": True,
        "max_jobs_per_request": 10, "interval_seconds": 3, "no_api_key": True,
        "warning": "US exchange filter may return several listings or securities. No CIK is native to OpenFIGI; SEC associations remain query context, not verified matches."
    }
    if not (OUT / "protocol.json").exists():
        dump(OUT / "protocol.json", protocol)
    mappings, outcomes = [], []
    tickers = sample["ticker"].tolist()
    for offset in range(0, len(tickers), 10):
        batch = tickers[offset:offset + 10]
        jobs = [{"idType": "TICKER", "idValue": t, "exchCode": "US", "includeUnlistedEquities": True} for t in batch]
        path = fetch(f"openfigi_batch_{offset // 10:03d}.json", "https://api.openfigi.com/v3/mapping",
                     "live_current_mapping_response", body=jobs)
        if path:
            answers = json.loads(path.read_text())
            if not isinstance(answers, list) or len(answers) != len(jobs):
                raise ValueError("OpenFIGI response does not preserve job cardinality")
            for ticker, answer in zip(batch, answers):
                data = answer.get("data", [])
                outcomes.append({"query_ticker": ticker, "n_records": len(data),
                                 "error": answer.get("error", ""), "warning": answer.get("warning", ""),
                                 "source_file": path.name})
                for record in data:
                    mappings.append({"query_ticker": ticker, **record, "source_file": path.name})
        else:
            outcomes.extend({"query_ticker": t, "n_records": 0, "error": "transport_or_http_failure", "source_file": f"openfigi_batch_{offset // 10:03d}.json"} for t in batch)
        time.sleep(3)
    pd.DataFrame(mappings).to_csv(OUT / "openfigi_mapping_observations.csv", index=False)
    pd.DataFrame(outcomes).to_csv(OUT / "openfigi_query_outcomes.csv", index=False)
    identity = pd.read_parquet(ROOT / "data/release/identity.parquet", columns=["ticker", "cik", "figi"])
    canonical_tickers = set(identity.ticker.dropna())
    native_pairs = set(zip(identity.ticker, identity.cik.fillna("").astype(str).str.lstrip("0")))
    current_pairs = set(zip(sec.ticker, sec.cik))
    sec[~sec.ticker.isin(canonical_tickers)].to_csv(OUT / "sec_tickers_outside_canonical.csv", index=False)
    sec[[pair not in native_pairs for pair in zip(sec.ticker, sec.cik)]].to_csv(
        OUT / "sec_ticker_CIK_pairs_outside_canonical.csv", index=False)
    dump(OUT / "audit.json", {
        "created_at_utc": stamp(), "SEC_rows": len(sec), "SEC_unique_tickers": sec.ticker.nunique(),
        "SEC_unique_CIKs": sec.cik.nunique(), "SEC_clock": clock,
        "SEC_duplicate_ticker_CIK_rows": int(sec.duplicated(["ticker", "cik"]).sum()),
        "SEC_tickers_outside_canonical": len(set(sec.ticker) - canonical_tickers),
        "SEC_native_ticker_CIK_pairs_outside_all_canonical_periods": len(current_pairs - native_pairs),
        "OpenFIGI_queries": len(outcomes), "OpenFIGI_mapping_rows": len(mappings),
        "OpenFIGI_queries_with_results": sum(r["n_records"] > 0 for r in outcomes),
        "OpenFIGI_ambiguous_multiple_results": sum(r["n_records"] > 1 for r in outcomes),
        "OpenFIGI_distinct_FIGIs": len({r.get("figi") for r in mappings if r.get("figi")}),
        "OpenFIGI_native_CIK": False, "historical_intervals_collected": False,
        "note": "Pair absence from canonical is a coverage observation, not verified new history or error. Current symbol overlap is not temporal accuracy."
    })


if __name__ == "__main__":
    main()
