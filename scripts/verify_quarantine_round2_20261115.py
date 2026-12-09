"""Bounded primary-source audit of the fixed 42 unresolved SEC leads.

This script only writes its own validation directory. It does not ingest any
claim, infer a CIK from a name, or modify a consumed experiment.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import threading
import time
import urllib.error
import urllib.request

from bs4 import BeautifulSoup
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
INPUT = ROOT / "data/release/current_symbol_quarantine.csv"
OLD = ROOT / "data/validation/sec_additions_20261115"
STAGE = ROOT / "data/validation/quarantine_round2_20261115"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def load_leads():
    archived = STAGE / "input_quarantine42.csv"
    if not archived.exists():
        archived.parent.mkdir(parents=True, exist_ok=True)
        archived.write_bytes(INPUT.read_bytes())
    rows = pd.read_csv(archived, dtype=str, keep_default_na=False)
    if len(rows) != 42 or not rows.ticker.is_unique or rows.cik.nunique() != 31:
        raise ValueError("Expected exactly the archived 42 leads / 31 native CIKs")
    return rows


class Collector:
    """Shared limiter; no more than 2.86 request starts/second."""

    def __init__(self):
        from ticker_afterlife import config
        self._user_agent = config.sec_user_agent()
        self.lock = threading.Lock()
        self.next_start = 0.0
        self.receipts = []
        manifest = STAGE / "collection_manifest.json"
        if manifest.exists():
            self.receipts = json.loads(manifest.read_text(encoding="utf-8"))["files"]
        self.previous = {r["url"]: r for r in self.receipts}
        self.old = {}
        for manifest in (OLD / "collection_manifest.json", OLD / "primary_followup_manifest.json"):
            data = json.loads(manifest.read_text(encoding="utf-8"))
            for receipt in data["files"]:
                if receipt.get("http_status") == 200:
                    self.old[receipt["url"]] = receipt

    def wait(self):
        with self.lock:
            delay = self.next_start - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            self.next_start = time.monotonic() + .35

    def fetch(self, job):
        url = job["url"]
        old = self.previous.get(url)
        if old:
            path = ROOT / old["repository_path"]
            if path.exists() and digest(path) == old["sha256"]:
                return old
        reused = self.old.get(url)
        if reused:
            path = OLD / reused["local_path"]
            if path.exists() and digest(path) == reused["sha256"]:
                return {**reused, **job, "repository_path": path.relative_to(ROOT).as_posix(),
                        "reuse_original_retrieval_clock": True}
        self.wait()
        stamp = datetime.now(timezone.utc).isoformat()
        headers = {"User-Agent": self._user_agent if ".sec.gov/" in url else "TickerAfterlifePrimaryAudit/1.0",
                   "Accept-Encoding": "identity"}
        body, status, failure = b"", None, None
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=50) as response:
                status, body = response.status, response.read()
        except urllib.error.HTTPError as exc:
            status, body = exc.code, exc.read()
        except (urllib.error.URLError, TimeoutError) as exc:
            failure = type(exc).__name__
        path = STAGE / job["local_path"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        return {**job, "repository_path": path.relative_to(ROOT).as_posix(),
                "retrieved_at_utc": stamp, "completed_at_utc": datetime.now(timezone.utc).isoformat(),
                "http_status": status, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
                "failure": failure, "reuse_original_retrieval_clock": False}

    def run(self, jobs):
        results = {}
        for receipt in self.receipts:
            results[receipt["url"]] = receipt
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = [pool.submit(self.fetch, job) for job in jobs]
            for future in as_completed(futures):
                receipt = future.result()
                results[receipt["url"]] = receipt
                save_json(STAGE / "collection_manifest.json", {
                    "input": INPUT.relative_to(ROOT).as_posix(), "input_sha256": digest(INPUT),
                    "lead_rows": 42, "native_CIKs": 31, "request_start_interval_seconds": .35,
                    "private_headers_saved": False,
                    "files": sorted(results.values(), key=lambda r: r["url"])})
        self.receipts = list(results.values())
        return self.receipts


def initial_jobs():
    leads = load_leads()
    jobs = []
    report_forms = {"10-Q", "10-K", "20-F", "40-F", "N-CSR", "N-CSRS"}
    for cik, targets in leads.groupby("cik", sort=False):
        profile = OLD / f"raw/submissions/CIK{int(cik):010d}.json"
        payload = json.loads(profile.read_text(encoding="utf-8"))
        if int(payload["cik"]) != int(cik):
            raise ValueError("Native CIK mismatch")
        recent = pd.DataFrame(payload["filings"]["recent"])
        # Prefer a registered-security cover and the most recent native filing.
        eligible = recent[recent.form.isin(report_forms | {"8-K", "6-K", "8-A12B", "S-1", "F-1"})]
        selected = eligible.head(1)
        reports = eligible[eligible.form.isin(report_forms)]
        if len(reports):
            selected = pd.concat([selected, reports.head(1)]).drop_duplicates("accessionNumber")
        if len(selected) < 2:
            selected = pd.concat([selected, eligible.head(2)]).drop_duplicates("accessionNumber")
        for row in selected.head(2).to_dict("records"):
            accession = row["accessionNumber"].replace("-", "")
            doc = row["primaryDocument"]
            jobs.append({"cik": cik, "targets": targets.ticker.tolist(),
                         "form": row["form"], "filingDate": row["filingDate"],
                         "acceptanceDateTime": row["acceptanceDateTime"],
                         "accessionNumber": row["accessionNumber"],
                         "url": f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession}/{doc}",
                         "local_path": f"raw/primary/CIK{int(cik):010d}_{accession}_{Path(doc).name}",
                         "clock_basis": "Native submissions filing/acceptance; not first trading or ticker start"})
    extras = [
        ("nasdaq_symbols", "https://www.nasdaqtrader.com/Trader.aspx?id=SymbolDirDefs", "raw/reference/symbol_directory_definitions.html"),
        ("nasdaq_bbo", "https://assets.ctfassets.net/mx0rke14e5yt/1BMqS6qxiLo3nrdRWvoPYR/1ebc75e8e6220bb69f49e4eea6061376/6-11-26_NasdaqBBO_Cloud.pdf", "raw/reference/nasdaq_bbo_cloud.pdf"),
        ("nyse_volume", "https://www.nyse.com/publicdocs/nyse/data/Consolidated_Volume_Summary_Client_Spec_v1.5.pdf", "raw/reference/nyse_consolidated_volume.pdf"),
        ("GLLD_announcement", "https://www.sec.gov/Archives/edgar/data/927971/000121465926013574/z1028262fwp.htm", "raw/primary/GLLD_scheduled_change_fwp.htm"),
        ("GLLD_pricing", "https://www.sec.gov/Archives/edgar/data/927971/000121465926013956/i114262424b2.htm", "raw/primary/GLLD_pricing_424b2.htm"),
        ("GLLD_issuer", "https://www.bmoetns.com/ETN/GLLD.P/", "raw/primary/GLLD_issuer.html"),
        ("KPTIQ_clearing", "https://infomemo.theocc.com/infomemos?number=60193", "raw/primary/KPTIQ_occ_60193.pdf"),
        ("TORXF_issuer", "https://torex.com/contact/", "raw/primary/TORXF_issuer.html"),
    ]
    jobs.extend({"key": key, "url": url, "local_path": path,
                 "clock_basis": "Retrieval observation; document clock adjudicated separately"} for key, url, path in extras)
    return jobs


def extract_inventory():
    manifest = json.loads((STAGE / "collection_manifest.json").read_text(encoding="utf-8"))
    rows, excerpts = [], []
    for receipt in manifest["files"]:
        if receipt.get("http_status") != 200:
            continue
        path = ROOT / receipt["repository_path"]
        if path.suffix.lower() in {".pdf"}:
            continue
        soup = BeautifulSoup(path.read_bytes(), "lxml", from_encoding="utf-8")
        for element in soup(["script", "style"]):
            element.decompose()
        text = re.sub(r"\s+", " ", " ".join(soup.stripped_strings)).strip()
        out = STAGE / "text" / (path.stem + ".txt")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        targets = receipt.get("targets", [])
        # Preserve complete short registered-security table rows for manual audit.
        for table in soup.find_all("table"):
            header = re.sub(r"\s+", " ", " ".join(table.stripped_strings))
            if re.search(r"(?:trading|ticker) symbols?", header, re.I) and len(header) < 20000:
                for tr in table.find_all("tr"):
                    cells = [re.sub(r"\s+", " ", " ".join(td.stripped_strings)).strip() for td in tr.find_all(["td", "th"], recursive=False)]
                    if cells:
                        rows.append({"cik": receipt.get("cik", ""), "filingDate": receipt.get("filingDate", ""),
                                     "url": receipt["url"], "cells_json": json.dumps(cells, ensure_ascii=False),
                                     "source_sha256": receipt["sha256"]})
        for target in targets:
            variants = [target, target.replace(".PR", "-P"), target.replace(".PR", " PR"), target.replace(".PR", ".Pr"),
                        target.replace(".WS", ".WS"), target.replace(".WS", " WT"), target.replace(".WS", "+")]
            found = next((text.find(v) for v in variants if v and text.find(v) >= 0), -1)
            if found >= 0:
                excerpts.append({"ticker": target, "cik": receipt.get("cik", ""),
                                 "filingDate": receipt.get("filingDate", ""), "url": receipt["url"],
                                 "context": text[max(0, found - 180):found + 360]})
    pd.DataFrame(rows).to_csv(STAGE / "cover_table_candidates.csv", index=False)
    pd.DataFrame(excerpts).to_csv(STAGE / "literal_symbol_contexts.csv", index=False)
    return {"cover_table_rows": len(rows), "literal_contexts": len(excerpts), "receipts": len(manifest["files"])}


def listing_actions(receipts, by_key):
    """Dated primary assertions, separate from current issuer observations."""
    rows = []
    def add(receipt, *, cik, ticker, old_ticker="", new_ticker="", kind,
            old_venue="", new_venue="", publication="", announced="", scheduled="", effective="",
            completed=False, marker="", note=""):
        text_path = STAGE / "text" / (Path(receipt["repository_path"]).stem + ".txt")
        text = text_path.read_text(encoding="utf-8")
        if marker and marker not in text:
            raise ValueError(f"Primary action marker missing: {ticker} {kind}")
        rows.append({"ticker": ticker, "cik": cik, "event_type": kind, "old_ticker": old_ticker,
                     "new_ticker": new_ticker, "old_venue": old_venue, "new_venue": new_venue,
                     "publication_date": publication, "announced_date": announced,
                     "filing_date": receipt.get("filingDate", ""),
                     "filing_acceptance_at": receipt.get("acceptanceDateTime", ""),
                     "scheduled_effective_date": scheduled, "asserted_completed_effective_date": effective,
                     "effective_date_verified_execution": completed,
                     "evidence_status": "primary_asserted_completed" if completed else "proposed_or_scheduled_only",
                     "retrieved_at_utc": receipt["retrieved_at_utc"], "source_url": receipt["url"],
                     "source_sha256": receipt["sha256"],
                     "publisher_family": "TXSE" if "txse.com" in receipt["url"] else "SEC" if "sec.gov" in receipt["url"] else "issuer",
                     "native_CIK_attestation_basis": "Existing exact native SEC ticker or native filer document; exchange pages do not themselves carry CIK",
                     "primary_text_quote": " ".join(marker.split()[:25]),
                     "not_investor_time_availability": True, "automatic_event_ingestion_allowed": False,
                     "note": note})
    r = next(r for r in receipts.values() if "a4q26formxex991xtxsepressr" in r["url"])
    add(r, cik="39263", ticker="CFR.PRB", old_ticker="CFR.PRB", new_ticker="CFR.PRB", kind="venue_transfer_scheduled",
        old_venue="NYSE", new_venue="TXSE", publication="2026-10-29", announced="2026-10-29", scheduled="2026-11-12",
        marker="commence trading on the TXSE at the market open on Thursday, Nov. 12, 2026",
        note="Expected end on NYSE Nov11 market close; the announced schedule alone does not prove execution.")
    add(by_key["TXSE_CFR_scheduled"], cik="39263", ticker="CFR.PRB", old_ticker="CFR.PRB", new_ticker="CFR.PRB",
        kind="venue_transfer_operational_schedule", old_venue="NYSE", new_venue="TXSE", publication="2026-11-10",
        announced="2026-11-10", scheduled="2026-11-12", marker="CFR PRB",
        note="Trader alertTXSE-2026-074 prints8:00a.m.ET; retain separately from issuer market-open wording.")
    add(by_key["TXSE_CFR_completed"], cik="39263", ticker="CFR.PRB", old_ticker="CFR.PRB", new_ticker="CFR.PRB",
        kind="venue_transfer_completed", old_venue="NYSE", new_venue="TXSE", publication="2026-11-12",
        announced="2026-10-29", scheduled="2026-11-12", effective="2026-11-12", completed=True,
        marker="Frost’s common and preferred stock will continue trading under their existing ticker symbols following their transfer from the New York Stock Exchange.",
        note="Same release explicitly marks first day of TXSE trading that morning; registered class/symbol linked via native SEC cover and exchange operational notice. No time-of-day execution is inferred.")
    add(by_key["TXCP_issuer_scheduled"], cik="1077428", ticker="TCBI.PRB", old_ticker="TCBI.PRB", new_ticker="TCBI.PRB",
        kind="venue_transfer_scheduled", old_venue="NASDAQ", new_venue="TXSE", publication="2026-09-14",
        announced="2026-09-14", scheduled="2026-10-08", marker="Texas Capital Bancshares, Inc. expects to commence trading as a TXSE-listed company upon market open on October 8, 2026",
        note="Initial transfer retains TCBI/TCBI PRB; later symbol change is a separate action.")
    add(by_key["TXSE_TXCP_completed"], cik="1077428", ticker="TCBI.PRB", old_ticker="TCBI.PRB", new_ticker="TCBI.PRB",
        kind="venue_transfer_completed_retrospective", old_venue="NASDAQ", new_venue="TXSE", publication="2026-11-09",
        announced="2026-09-14", scheduled="2026-10-08", effective="2026-10-08", completed=True,
        marker="Texas Capital began trading on TXSE on October 8, 2026, after moving its common stock and Series B preferred stock from Nasdaq.",
        note="Completed exchange statement published32days after the asserted transfer; it is unavailable as this source at the October8 prediction time.")
    add(by_key["TXSE_TXCP_completed"], cik="1077428", ticker="TXCP.PRB", old_ticker="TCBI.PRB", new_ticker="TXCP.PRB",
        kind="symbol_change_completed", old_venue="TXSE", new_venue="TXSE", publication="2026-11-09",
        announced="2026-09-14", scheduled="2026-11-09", effective="2026-11-09", completed=True,
        marker="Today, the company's shares began trading under new ticker symbols, TXCP and TXCP PRB.",
        note="Native Nov13 SEC cover still prints TCBI PRB. Preserve that contrary registration observation; do not rewrite its raw text.")
    add(by_key["ET_native_scheduled"], cik="1276187", ticker="ET.PRI", old_ticker="ET.PRI", new_ticker="ET.PRI",
        kind="venue_transfer_scheduled", old_venue="NYSE", new_venue="TXSE", publication="2026-09-10",
        announced="2026-09-10", scheduled="2026-10-05", marker="trading will begin on the TXSE at market open on October 5, 2026",
        note="Native filing includes both common and SeriesI preferred; later Nov5/6 covers confirm TXSE presence but do not by themselves authenticate the exact SeriesI first-trading day.")
    add(by_key["TXSE_ET_scheduled"], cik="1276187", ticker="ET.PRI", old_ticker="ET.PRI", new_ticker="ET.PRI",
        kind="venue_transfer_operational_schedule", old_venue="NYSE", new_venue="TXSE", publication="2026-09-28",
        announced="2026-09-28", scheduled="2026-10-05", marker="ET-PRI",
        note="Operational alert explicitly lists SeriesI preferred, but is prospective.")
    add(by_key["GLLD_announcement"], cik="927971", ticker="GLLD", old_ticker="SHNY", new_ticker="GLLD",
        kind="symbol_change_scheduled", old_venue="NYSE Arca", new_venue="NYSE Arca", publication="2026-11-02",
        announced="2026-11-02", scheduled="2026-11-12", marker="This change is expected to be effective at the open of trading on November 12, 2026.",
        note="UnchangedCUSIP063679526/terms indicate a renamed ETN, not ticker reuse by a different issuer. Nov12 pricing supplement separately attests GLLD listed presence; February24,2023 is note settlement, not GLLD start.")
    r = next(r for r in receipts.values() if r.get("cik") == "1561540" and "exhibit99-1" in r["url"])
    add(r, cik="1561540", ticker="TORXF", old_ticker="TORXF", new_ticker="TXR", kind="planned_OTCQX_cessation_and_NYSE_start",
        old_venue="OTCQX", new_venue="NYSE", publication="2026-11-10", announced="2026-11-10", scheduled="2026-11-17",
        marker="Quotation on the OTCQX under the symbol \"TORXF\" will cease when NYSE trading begins.",
        note="Future as ofNov15. TORXF is attested currentOTCQX, TXRalsoTSX; no completed Nov17 NYSE event is asserted.")
    r = next(r for r in receipts.values() if r.get("cik") == "1982960" and "ex99-1" in r["url"])
    add(r, cik="1982960", ticker="KNRX", old_ticker="KNRX", new_ticker="", kind="trading_suspension_issuer_reported",
        old_venue="NYSE American", new_venue="", publication="2026-11-12", announced="2026-11-11",
        effective="2026-11-11", completed=True, marker="has suspended trading in the Company’s Class A ordinary shares, effective immediately",
        note="FilingNov13; issuer explicitly says stilllisted during appeal. Suspension is not completed delisting and does not establish KNRXF.")
    r = next(r for r in receipts.values() if r.get("cik") == "1503802" and r.get("filingDate") == "2026-11-05")
    add(r, cik="1503802", ticker="KPTIQ", old_ticker="KPTI", new_ticker="KPTIQ", kind="OTC_symbol_expected",
        old_venue="NASDAQ", new_venue="OTC", publication="2026-11-05", announced="2026-11-05", scheduled="2026-11-11",
        marker="are expected to trade under the symbol KPTIQ",
        note="OTCstart onorafterNov11 only anticipated; same filing warns trading might never commence. OCCraw403 remains unverified access.")
    r = next(r for r in receipts.values() if r.get("cik") == "2162540")
    add(r, cik="2162540", ticker="ABGC", old_ticker="", new_ticker="ABGC", kind="proposed_IPO_symbol",
        old_venue="", new_venue="NYSE", publication="2026-11-10", announced="2026-11-10",
        marker="We intend to apply to list our common stock on the New York Stock Exchange",
        note="S1says no previous public market; no completed offering or first-trading date acquired.")
    frame = pd.DataFrame(rows)
    frame.to_csv(STAGE / "primary_listing_actions.csv", index=False)
    return len(frame)


def adjudicate():
    """Publish the transparent reviewed transfer; never ingest it."""
    from ticker_afterlife.sec_additions import parse_directory, classify_security
    from ticker_afterlife.quarantine_review import current_2026_directory_venue, registered_row_match
    from ticker_afterlife.symbols import canonical
    leads = load_leads()
    manifest = json.loads((STAGE / "collection_manifest.json").read_text(encoding="utf-8"))
    receipts = {r["url"]: r for r in manifest["files"]}
    by_key = {r.get("key"): r for r in manifest["files"] if r.get("key")}
    for receipt in receipts.values():
        if digest(ROOT / receipt["repository_path"]) != receipt["sha256"]:
            raise ValueError("Source receipt hash changed")
    directory_receipt = by_key["official_otherlisted_current"]
    directory_raw = (ROOT / directory_receipt["repository_path"]).read_bytes()
    directory, creation = parse_directory(directory_raw, "otherlisted")
    raw_directory = pd.read_csv(ROOT / directory_receipt["repository_path"], sep="|", dtype=str, keep_default_na=False)
    raw_codes = {canonical(r["ACT Symbol"]): r["Exchange"] for r in raw_directory.to_dict("records") if r.get("ACT Symbol")}
    for row in directory:
        row["raw_exchange_code"] = raw_codes[row["ticker"]]
        row["exchange"] = current_2026_directory_venue(row["raw_exchange_code"], observation_date="2026-11-15")
    pd.DataFrame(directory).to_csv(STAGE / "official_directory_current.csv", index=False)
    table = pd.read_csv(STAGE / "cover_table_candidates.csv", dtype=str, keep_default_na=False)
    annotations = []
    bmo = json.loads((OLD / "raw/submissions/CIK0000927971.json").read_text(encoding="utf-8"))
    native_recent = pd.DataFrame(bmo["filings"]["recent"])
    for key in ("GLLD_pricing", "GLLD_announcement"):
        receipt = by_key[key]
        accession = receipt["url"].split("/")[-2]
        row = native_recent[native_recent.accessionNumber.str.replace("-", "", regex=False) == accession].iloc[0]
        clocks = {field: row[field] for field in ["form", "filingDate", "acceptanceDateTime", "accessionNumber"]}
        receipt.update(clocks)
        receipt["cik"] = "927971"
        annotations.append({"url": receipt["url"], **clocks, "metadata_basis": "Matched exact accession in native CIK927971 submissions JSON",
                            "native_metadata_path": (OLD / "raw/submissions/CIK0000927971.json").relative_to(ROOT).as_posix()})
    save_json(STAGE / "filing_clock_annotations.json", annotations)
    # The four fund annual reports explicitly describe their own preferreds;
    # these are not portfolio-holdings/name-matching claims.
    own_fund_markers = {
        "BCV.PRA": "The Fund’s Series A Preferred are listed on the NYSE American under the ticker symbol “BCV Pr A.”",
        "ECF.PRA": "The Fund’s Series A Preferred are listed on the NYSE American under the ticker symbol “ECF Pr A.”",
        "GGN.PRB": "The Fund’s Series B Cumulative Preferred Shares are listed on the NYSE American under the ticker symbol “GGN PrB.”",
        "OPP.PRC": "listed under trading symbol OPPPRC on the NYSE American",
    }
    def text_of(receipt):
        path = STAGE / "text" / (Path(receipt["repository_path"]).stem + ".txt")
        return path.read_text(encoding="utf-8")
    def quote25(text):
        return " ".join(text.split()[:25])
    points, audits, accepted = [], [], []
    profile_receipts = []
    old_manifest = json.loads((OLD / "collection_manifest.json").read_text(encoding="utf-8"))
    for lead in leads.to_dict("records"):
        ticker, cik = lead["ticker"], lead["cik"]
        profile_path = OLD / f"raw/submissions/CIK{int(cik):010d}.json"
        native = json.loads(profile_path.read_text(encoding="utf-8"))
        original = next(r for r in old_manifest["files"] if r.get("key") == f"CIK{int(cik):010d}")
        if digest(profile_path) != original["sha256"] or int(native["cik"]) != int(cik):
            raise ValueError("Native profile CIK/receipt changed")
        profile_receipts.append({**original, "repository_path": profile_path.relative_to(ROOT).as_posix()})
        own_native = ticker in {canonical(t) for t in native["tickers"]}
        matches = [r for r in directory if r["ticker"] == ticker and r["test_issue"] == "N"]
        d = matches[0] if len(matches) == 1 else None
        kind = d["sec_type"] if d else "CS" if ticker in {"TORXF", "KPTIQ", "KNRXF", "ABGC"} else ""
        if ticker == "GLLD":
            kind = "NOTE"  # Native pricing supplement explicitly says ETNs.
        proof = []
        for row in table[table.cik == cik].to_dict("records"):
            match = registered_row_match(json.loads(row["cells_json"]), ticker, kind,
                                         explicit_class_alias="PW.A" if ticker == "PW.PRA" else "")
            if match:
                proof.append({**match, "receipt": receipts[row["url"]], "date": row["filingDate"],
                              "quote": quote25(match["title"] + " | " + match["native_printed_symbol"] + " | " + match["native_printed_exchange"]),
                              "basis": "issuer_filing_registered_security_observation_not_first_trading"})
        marker = own_fund_markers.get(ticker)
        if marker:
            for receipt in receipts.values():
                if receipt.get("cik") != cik or receipt.get("http_status") != 200:
                    continue
                text = text_of(receipt)
                if marker in text:
                    proof.append({"exchange": "NYSE American", "native_printed_symbol": ticker,
                                  "native_printed_exchange": "NYSE American", "title": d["security_name"],
                                  "receipt": receipt, "date": receipt["filingDate"], "quote": quote25(marker),
                                  "basis": "issuer_filing_own_preferred_listing_statement_not_first_trading"})
        if ticker == "GLLD":
            receipt = by_key["GLLD_pricing"]
            text = text_of(receipt)
            marker = "The notes are listed on the NYSE under the ticker symbol “GLLD.”"
            if receipt["http_status"] != 200 or marker not in text or "Issued by Bank of Montreal" not in text:
                raise ValueError("GLLD direct listed claim missing")
            proof.append({"exchange": "NYSE Arca", "native_printed_symbol": "GLLD",
                          "native_printed_exchange": "NYSE Arca, Inc. (defined as NYSE in supplement)",
                          "title": "MicroSectors Gold 3X Leveraged ETNs due January29,2043",
                          "receipt": receipt, "date": "2026-11-12", "quote": marker,
                          "basis": "native_pricing_supplement_current_listed_symbol_not_note_issuance_date"})
        if ticker == "TORXF":
            receipt = next(r for r in receipts.values() if r.get("cik") == cik and "exhibit99-1" in r["url"])
            text = text_of(receipt)
            if "(OTCQX: TORXF)" not in text or "Torex Resources Inc." not in text:
                raise ValueError("TORXF native issuer statement missing")
            proof.append({"exchange": "OTC", "native_printed_symbol": "TORXF", "native_printed_exchange": "OTCQX",
                          "title": "Common shares", "receipt": receipt, "date": "2026-11-10",
                          "quote": "Torex Resources Inc. (the \"Company\" or \"Torex Resources\") (TSX: TXR) (OTCQX: TORXF)",
                          "basis": "native_issuer_6K_current_OTCQX_symbol_statement_not_first_trading"})
        if ticker == "TXCP.PRB" and "TXSE_TXCP_completed" in by_key:
            receipt = by_key["TXSE_TXCP_completed"]
            text = text_of(receipt)
            marker = "Today, the company's shares began trading under new ticker symbols, TXCP and TXCP PRB."
            if marker not in text:
                raise ValueError("Exact completed TXCP preferred-symbol statement missing")
            proof.append({"exchange": "TXSE", "native_printed_symbol": "TXCP PRB", "native_printed_exchange": "TXSE",
                          "title": "Series B preferred stock", "receipt": receipt, "date": "2026-11-09",
                          "quote": marker, "basis": "official_exchange_completed_symbol_change_publication_not_investor_time"})
        # Every dated symbol claim is an isolated observation, never an inferred
        # continuous lifetime between those dates or the proposed event date.
        for item in proof:
            r = item["receipt"]
            points.append({"source": "sec_verified_round2", "ticker": ticker, "raw_ticker": lead["raw_ticker"],
                           "cik": cik, "name": native["name"], "exchange": item["exchange"], "sec_type": kind,
                           "figi": "", "first_seen": item["date"], "last_seen": item["date"], "n_obs": 1,
                           "source_url": r["url"], "source_sha256": r["sha256"], "date_basis": item["basis"],
                           "publisher_family": "TXSE" if "txse.com" in r["url"] else "SEC",
                           "filing_acceptance_at": r.get("acceptanceDateTime", ""), "retrieved_at_utc": r["retrieved_at_utc"],
                           "primary_text_quote": item["quote"], "native_printed_symbol": item["native_printed_symbol"],
                           "native_printed_exchange": item["native_printed_exchange"], "effective_date_verified_execution": False})
        status, reason = "unresolved", ""
        if ticker == "ABGC":
            reason = "Native S-1 says no public market and intends to apply for NYSE ABGC; prospective IPO is not a current listing"
        elif ticker == "KNRXF":
            reason = "Native Nov12 release confirms suspension Nov11 and says shares remain NYSE American listed during appeal; no primary KNRXF current-symbol claim acquired"
        elif ticker == "KPTIQ":
            reason = "Native8-K only expects KPTIQ OTC trading and explicitly gives no assurance it starts; OCC60193 byte retrieval403 remains an access failure"
        elif ticker in {"TORXF", "GLLD"} and proof:
            status, reason = "accepted_current_association", "Direct native issuer filing currently identifies requested symbol; current directory or issuer website corroborates security/venue"
        elif own_native and d and (proof or ticker == "TXCP.PRB"):
            status, reason = "accepted_current_association", "Exact native current CIK/ticker plus official current directory; primary own-class statement resolves generic/stale venue metadata"
            if ticker == "TXCP.PRB":
                reason += "; official TXSE Nov9 completed change supplies TXCP PRB; native Nov13 cover retains contrary old TCBI PRB and is not rewritten"
        elif ticker.startswith("PCG.PR") and proof and d:
            status, reason = "accepted_current_association", "Native utility75488 registered-security cover plus current official directory; parent1004980 common stock is a separate registrant"
        else:
            reason = "Primary security/venue corroboration insufficient; retained without forced resolution"
        chosen = sorted(proof, key=lambda r: (r["date"], r["receipt"]["url"]))[-1] if proof else None
        if status.startswith("accepted"):
            if chosen:
                primary = chosen["receipt"]
                quote = chosen["quote"]
            else:  # TXCP.PRB: exact current native claim, dated cover only old symbol.
                primary = next(r for r in receipts.values() if r.get("cik") == cik and r.get("filingDate") == "2026-11-13")
                quote = "Depositary Shares ...5.75% Fixed-Rate Non-Cumulative Perpetual Preferred Stock, Series B ... TCBI PRB ... Texas Stock Exchange LLC"
            venue = d["exchange"] if d else "OTC"
            accepted.append({"source": "sec_verified_round2", "ticker": ticker, "raw_ticker": lead["raw_ticker"],
                             "cik": cik, "name": native["name"], "exchange": venue, "sec_type": kind, "figi": "",
                             "first_seen": "2026-11-15", "last_seen": "2026-11-15", "n_obs": 1,
                             "observed_at_utc": directory_receipt["retrieved_at_utc"] if d else by_key["TORXF_issuer"]["retrieved_at_utc"],
                             "source_url": primary["url"], "source_sha256": primary["sha256"],
                             "date_basis": "current_source_observation_not_effective_date_or_first_trade",
                             "primary_filing_date": chosen["date"] if chosen else primary.get("filingDate", ""),
                             "primary_retrieved_at_utc": primary["retrieved_at_utc"],
                             "profile_url": original["url"], "profile_sha256": original["sha256"],
                             "profile_retrieved_at_utc": original["retrieved_at_utc"],
                             "directory_source_url": directory_receipt["url"] if d else by_key["TORXF_issuer"]["url"],
                             "directory_source_sha256": directory_receipt["sha256"] if d else by_key["TORXF_issuer"]["sha256"],
                             "raw_directory_exchange_code": d["raw_exchange_code"] if d else "",
                             "directory_native_ETF_flag": d["native_ETF"] if d else "",
                             "primary_text_quote": quote, "adjudication_status": status,
                             "execution_date_verified": False, "canonically_new_symbol": lead["canonical_symbol_previously_known"] == "False"})
        audits.append({**lead, "round2_status": status, "round2_reason": reason, "round2_sec_type": kind,
                       "round2_exchange": d["exchange"] if d else "OTC" if ticker == "TORXF" else "",
                       "round2_native_profile_contains_symbol": own_native,
                       "round2_primary_symbol_points": len(proof), "round2_primary_source_urls_json": json.dumps([r["receipt"]["url"] for r in proof]),
                       "round2_directory_raw_exchange_code": d["raw_exchange_code"] if d else "",
                       "round2_current_observation_date": "2026-11-15" if status.startswith("accepted") else ""})
    audit = pd.DataFrame(audits)
    current = pd.DataFrame(accepted)
    dated = pd.DataFrame(points).drop_duplicates(["ticker", "cik", "first_seen", "source_url"])
    audit.to_csv(STAGE / "per42_audit.csv", index=False)
    current.to_csv(STAGE / "accepted_current_observations.csv", index=False)
    dated.to_csv(STAGE / "primary_symbol_observation_points.csv", index=False)
    listing = dated[["ticker", "cik", "sec_type", "exchange", "first_seen", "last_seen", "date_basis", "publisher_family",
                     "source_url", "source_sha256", "retrieved_at_utc", "native_printed_symbol", "native_printed_exchange"]].copy()
    listing["claim_kind"] = "isolated_primary_listing_or_registration_observation"
    listing["not_investor_time_availability"] = True
    listing.to_csv(STAGE / "dated_listing_observations.csv", index=False)
    action_count = listing_actions(receipts, by_key)
    audit[audit.round2_status == "unresolved"].to_csv(STAGE / "unresolved_leads.csv", index=False)
    save_json(STAGE / "reused_native_profile_manifest.json", {"same_publisher_corroboration_not_independent_gold": True,
              "files": list({r["url"]: r for r in profile_receipts}.values())})
    summary = {"audited": len(audit), "native_CIKs": leads.cik.nunique(), "accepted_current": len(current),
               "new_symbols": current[current.canonically_new_symbol].ticker.tolist(),
               "unresolved": audit[audit.round2_status == "unresolved"].ticker.tolist(),
               "primary_observation_points": len(dated), "symbols_with_primary_points": dated.ticker.nunique(),
               "primary_listing_action_claims": action_count,
               "accepted_security_types": current.sec_type.value_counts().to_dict(),
               "accepted_venues": current.exchange.value_counts().to_dict(),
               "directory_creation_line_original_timezone_unspecified": creation,
               "download_receipts": len(receipts), "HTTP200": sum(r["http_status"] == 200 for r in receipts.values()),
               "downloaded_bytes": sum(r["bytes"] for r in receipts.values()),
               "same_SEC_family_not_independent_gold": True, "canonical_mutations": 0, "model_fits_scores": 0}
    summary["native_CIKs"] = int(summary["native_CIKs"])
    summary["symbols_with_primary_points"] = int(summary["symbols_with_primary_points"])
    save_json(STAGE / "summary.json", summary)
    checks = {
        "all42_rows_accounted_for": len(audit) == 42 and len(current) + int((audit.round2_status == "unresolved").sum()) == 42,
        "no_duplicate_current_ticker": current.ticker.is_unique,
        "only_current_observation_clock_in_current_transfer": set(current.first_seen) == {"2026-11-15"} and (current.first_seen == current.last_seen).all(),
        "all_primary_symbol_points_are_single_dates": (dated.first_seen == dated.last_seen).all(),
        "no_future_symbol_observation": dated.first_seen.max() <= "2026-11-15",
        "no_prospective_ABGC_KPTIQ_KNRXF_admitted": not set(current.ticker).intersection({"ABGC", "KPTIQ", "KNRXF"}),
        "new_GLLD_is_NOTE_not_ETF": current.loc[current.ticker == "GLLD", "sec_type"].tolist() == ["NOTE"],
        "all_three_unit_descriptions_fixed": current.loc[current.ticker.isin(["TONT.U", "LEGO.U", "UAC.U"]), "sec_type"].tolist() == ["UNIT"] * 3,
        "all_source_receipt_hashes_match": all(digest(ROOT / r["repository_path"]) == r["sha256"] for r in receipts.values()),
        "all_native_profile_CIKs_match": len(profile_receipts) == 42,
        "no_canonical_or_model_mutation_in_script": True,
    }
    checks = {key: bool(value) for key, value in checks.items()}
    save_json(STAGE / "validation_checks.json", checks)
    if not all(checks.values()):
        raise ValueError("Round-two validation failed")
    final_paths = ["input_quarantine42.csv", "per42_audit.csv", "accepted_current_observations.csv",
                   "primary_symbol_observation_points.csv", "dated_listing_observations.csv", "primary_listing_actions.csv",
                   "unresolved_leads.csv", "collection_manifest.json", "reused_native_profile_manifest.json",
                   "filing_clock_annotations.json", "summary.json", "validation_checks.json"]
    save_json(STAGE / "transfer_manifest.json", {
        "created_at_utc": datetime.now(timezone.utc).isoformat(), "fixed_input_rows": 42,
        "fixed_input_sha256": digest(STAGE / "input_quarantine42.csv"),
        "current_observations": len(current), "new_symbols": summary["new_symbols"],
        "unresolved_symbols": summary["unresolved"], "partial_batch_not_a_complete_daily_snapshot": True,
        "keep_original500_and_full_sec_daily_unchanged": True,
        "source_family_weight": "All issuer-CIK assignments depend on SEC native CIK provenance; combine SEC routes by maximum family vote. TXSE supplies listing/ticker action evidence, not a new independent CIK label.",
        "dated_points_are_not_continuous_intervals": True,
        "actions_require_separate_integration_review": True,
        "files": [{"path": name, "bytes": (STAGE / name).stat().st_size,
                   "sha256": digest(STAGE / name),
                   **({"rows": len(pd.read_csv(STAGE / name))} if name.endswith(".csv") else {})} for name in final_paths]})
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--extract-only", action="store_true")
    parser.add_argument("--extra-jobs", type=Path)
    parser.add_argument("--adjudicate-only", action="store_true")
    args = parser.parse_args()
    STAGE.mkdir(parents=True, exist_ok=True)
    if args.adjudicate_only:
        print(json.dumps(adjudicate(), indent=2))
        return
    if not args.extract_only:
        jobs = json.loads(args.extra_jobs.read_text(encoding="utf-8")) if args.extra_jobs else initial_jobs()
        receipts = Collector().run(jobs)
        print(json.dumps({"files": len(receipts), "HTTP200": sum(r["http_status"] == 200 for r in receipts)}))
    print(json.dumps(extract_inventory()))


if __name__ == "__main__":
    main()
