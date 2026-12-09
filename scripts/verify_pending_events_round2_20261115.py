"""Bounded, reproducible audit of the fixed 158 pending secondary events.

Only writes its new validation stage; never ingests events or touches ML artifacts.
Primary adjudications are separately recorded and never inferred from current CIKs.
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import shutil
import ssl
import sys
import urllib.error
import urllib.request
import zipfile
import zlib
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "data/validation/pending_events_round2_20261115"
INPUT = ROOT / "data/validation/continuation_round2_20261115/pending_events_at_start.csv"
BASE = ROOT / "data/validation/continuation_round2_20261115/baseline"
COLS = ["date", "event_type", "old_ticker", "new_ticker", "cik", "old_name", "new_name", "form", "reason", "source"]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def event_key(row) -> tuple[str, str, str]:
    return tuple(str(row[k]) for k in ["date", "old_ticker", "new_ticker"])


def suffix_risk(old: str, new: str) -> str:
    if len(old) > 4 and old[:-1] == new and old[-1] in "DEQ":
        return "temporary_or_status_suffix_removed"
    if len(new) > 4 and new[:-1] == old and new[-1] in "DEQ":
        return "temporary_or_status_suffix_added"
    if old.endswith("WV") or new.endswith("WV"):
        return "possible_when_issued_or_other_class_verify"
    return "not_determined"


def parse_finra_member(raw: bytes) -> pd.DataFrame:
    """Read original effective/list dates without using the ingestion parser."""
    text = raw.decode("latin-1")
    rows = [s for s in text.splitlines() if s.count("|") >= 6]
    if not rows:
        return pd.DataFrame()
    f = pd.read_csv(io.StringIO("\n".join(rows)), sep="|", dtype=str, keep_default_na=False, on_bad_lines="skip")
    cols = {c.replace(" ", "").lower(): c for c in f.columns}
    if not {"oldsymbol", "newsymbol"}.issubset(cols):
        return pd.DataFrame()
    def get(*keys):
        return next((f[cols[k]] for k in keys if k in cols), pd.Series("", index=f.index))
    effraw = get("effdate", "effectivedate")
    eff = pd.to_datetime(effraw, format="%m/%d/%Y", errors="coerce")
    eff = eff.fillna(pd.to_datetime(effraw, format="%d-%b-%y", errors="coerce"))
    return pd.DataFrame({"date": eff.dt.strftime("%Y-%m-%d").fillna(""),
                         "old_ticker": get("oldsymbol").str.strip(), "new_ticker": get("newsymbol").str.strip(),
                         "old_name": get("oldname", "oldcompanyname"), "new_name": get("newname", "newcompanyname"),
                         "raw_effective_date": effraw, "raw_list_date": get("dailylistdate"),
                         "raw_type": get("type"), "raw_comments": get("comments")})


def prepare() -> None:
    STAGE.mkdir(parents=True, exist_ok=True)
    pending = pd.read_csv(INPUT, dtype=str, keep_default_na=False).reindex(columns=COLS).fillna("")
    if len(pending) != 158:
        raise ValueError("The registered fixed cohort must contain exactly158 rows")
    pending.insert(0, "pending_id", ["PE-" + hashlib.sha256("|".join(r).encode()).hexdigest()[:16]
                                     for r in pending[COLS].itertuples(index=False, name=None)])
    copy = STAGE / "pending_events_frozen.csv"
    if copy.exists() and copy.read_bytes() != INPUT.read_bytes():
        raise ValueError("Frozen input changed")
    if not copy.exists():
        shutil.copy2(INPUT, copy)
    frames = []
    source_hashes = []
    for p in sorted((BASE / "data/events").glob("*.parquet")):
        f = pd.read_parquet(p).reindex(columns=COLS).fillna("").astype(str)
        f["source"] = p.stem
        frames.append(f)
        source_hashes.append({"path": str(p.relative_to(ROOT)), "sha256": sha(p), "rows": len(f)})
    raw_baseline = pd.concat(frames, ignore_index=True)
    release_events = BASE / "data/release/events.parquet"
    baseline = pd.read_parquet(release_events).reindex(columns=COLS).fillna("").astype(str)
    key_map = {}
    for r in baseline.to_dict("records"):
        key_map.setdefault(event_key(r), []).append(r)
    cache_matches = []
    capture_urls = {}
    for kind in ["cdx_stockanalysis", "cdx_eoddata"]:
        cdx_path = ROOT / "data/raw/change_pages" / (kind + ".txt")
        if cdx_path.exists():
            for line in cdx_path.read_text(encoding="utf-8").splitlines():
                parts = line.split()
                if len(parts) >= 2:
                    ts, original = parts[:2]
                    capture_urls[f"{kind}_{ts}_{zlib.crc32(original.encode()):08x}.parquet"] = {
                        "original_url": original, "archived_capture_url": f"https://web.archive.org/web/{ts}id_/{original}",
                        "cdx_index_path": str(cdx_path.relative_to(ROOT)), "cdx_index_sha256": sha(cdx_path)}
    for p in sorted((ROOT / "data/raw/change_pages/rows").glob("*.parquet")):
        if not (p.name.startswith("cdx_stockanalysis_") or p.name.startswith("cdx_eoddata_")):
            continue
        f = pd.read_parquet(p).fillna("").astype(str)
        if not {"date", "old_ticker", "new_ticker"}.issubset(f.columns):
            continue
        pending_keys = {event_key(r): r["pending_id"] for r in pending.to_dict("records")}
        hits = f[[event_key(r) in pending_keys for r in f.to_dict("records")]]
        if hits.empty:
            continue
        for r in hits.to_dict("records"):
            cache_matches.append({"pending_id": pending_keys[event_key(r)], "parsed_cache": str(p.relative_to(ROOT)),
                                  "parsed_cache_sha256": sha(p), "capture_timestamp": re.search(r"_(\d{14})_", p.name).group(1),
                                  **capture_urls.get(p.name, {}),
                                  "raw_parsed_fields": r})
    primary = []
    archive_manifest = []
    rawdir = STAGE / "primary_local_finra"
    rawdir.mkdir(exist_ok=True)
    # Only the2011 archive can cover this fixed cohort; preserve exact raw members.
    p = ROOT / "data/raw/finra_archive/Daily_List_2011.zip"
    if p.exists():
        archive_manifest.append({"path": str(p.relative_to(ROOT)), "sha256": sha(p), "bytes": p.stat().st_size,
                                 "publisher_url": "https://otce.finra.org/otce/assets/archives/otcDailyList/Daily_List_2011.zip",
                                 "access": "existing_local_publisher_archive_not_freshly_authenticated"})
        keys = {event_key(r): r["pending_id"] for r in pending.to_dict("records")}
        with zipfile.ZipFile(p) as z:
            for name in z.namelist():
                if not name.lower().endswith(".txt"):
                    continue
                raw = z.read(name)
                f = parse_finra_member(raw)
                if f.empty:
                    continue
                hits = [r for r in f.to_dict("records") if event_key(r) in keys]
                if not hits:
                    continue
                out = rawdir / Path(name).name
                out.write_bytes(raw)
                for r in hits:
                    primary.append({"pending_id": keys[event_key(r)], "archive": str(p.relative_to(ROOT)),
                                    "member": name, "saved_member": str(out.relative_to(ROOT)),
                                    "member_sha256": sha(out), "raw_fields": r})
    prim_ids = {r["pending_id"] for r in primary}
    rows = []
    for r in pending.to_dict("records"):
        matches = key_map.get(event_key(r), [])
        r.update({"baseline_exact_triple_matches": len(matches),
                  "baseline_exact_sources": "|".join(sorted({m["source"] for m in matches})),
                  "baseline_exact_event_types": "|".join(sorted({m["event_type"] for m in matches})),
                  "status": "local_primary_exact_pending_origin_authentication" if r["pending_id"] in prim_ids else "secondary_only_unresolved",
                  "scope_risk": suffix_risk(r["old_ticker"], r["new_ticker"]),
                  "native_cik_verified": "", "primary_decision_id": "",
                  "disposition": "retain_outside_canonical_pending_primary_review"})
        rows.append(r)
    pd.DataFrame(rows).to_csv(STAGE / "event_registry.csv", index=False)
    (STAGE / "secondary_cache_matches.json").write_text(json.dumps(cache_matches, indent=2), encoding="utf-8")
    (STAGE / "finra_original_member_matches.json").write_text(json.dumps(primary, indent=2), encoding="utf-8")
    protocol = {"created_at_utc": utc(), "input": str(INPUT.relative_to(ROOT)), "input_sha256": sha(INPUT),
                "fixed_pending_rows": len(pending), "model_score_files_read": 0,
                "selection_rule": "All158 structurally audited; primary case selection based on ticker-chain, date, class/status risks and primary-source availability, never ML outcomes.",
                "preselected_cases": ["CIPH", "ABER", "NRLS", "NEOI", "HAQ", "BIOM", "FACT", "MVSI", "METH", "BHFWV", "VIXH", "BOTA", "APAT", "LRW", "ACP", "SBEI", "ARC"],
                "baseline_source_store_files": source_hashes,
                "consumed_release_events": {"path": str(release_events.relative_to(ROOT)), "sha256": sha(release_events), "rows": len(baseline)},
                "raw_source_store_rows": len(raw_baseline), "existing_primary_archive": archive_manifest,
                "cache_scope": "Parsed secondary caches observed now for origin tracing; capture time is not publication/effective date and originalHTML was not retained by the old parser.",
                "primary_acceptance": "Explicit issuer/security/date/action required; proposed schedules are observations; CIK only from native filer or direct explicit metadata. Never infer an immutable security ID from CIK.",
                "counts": {"exact_baseline_triple_rows": sum(bool(r["baseline_exact_triple_matches"]) for r in rows),
                           "local_finra_exact_rows": len(prim_ids), "secondary_cache_receipts": len(cache_matches)}}
    (STAGE / "protocol_and_inputs.json").write_text(json.dumps(protocol, indent=2), encoding="utf-8")
    print(json.dumps({"rows": len(rows), **protocol["counts"]}))


PUBLIC_SOURCES = [
    ("nasdaq_bhfwv_20170711", "https://www.nasdaqtrader.com/TraderNews.aspx?id=ETA2017-155", "native_exchange_prospective_notice"),
    ("nasdaq_bhf_20170804", "https://ir.nasdaq.com/static-files/8db5b5bd-7c6e-43ed-857d-d7bf672944f5", "native_exchange_prospective_press_release"),
    ("neuralstem_20070827_exchange_syndicated", "https://www.biospace.com/amex-lists-the-common-stock-of-neuralstem-inc", "exchange_authored_release_syndicated_copy"),
    ("methode_2008_sec_annual", "https://www.sec.gov/Archives/edgar/data/65270/000095013408012861/c32687e10vk.htm", "native_sec_issuer_annual"),
    ("firsttrust_2017_sec_nq", "https://www.sec.gov/Archives/edgar/data/1329377/000144554617005277/etf1_nq.htm", "native_sec_fund_filing"),
    ("brighthouse_2018_issuer_proxy", "https://investor.brighthousefinancial.com/static-files/01608082-3bdc-4837-b519-e623c405fa52", "issuer_hosted_native_filing_copy"),
    ("brighthouse_2017q3_issuer_release", "https://investor.brighthousefinancial.com/node/11086/pdf", "issuer_hosted_press_release"),
    ("nyse_20170818_DWPP", "https://www.nyse.com/publicdocs/nyse/markets/nyse-arca/rule-interpretations/2017/RB-17-107.pdf", "native_exchange_information_bulletin"),
    ("dtcc_20070809_legacy", "https://www.dtcc.com/Globals/PDFs/2007/August/09/OTC151", "market_infrastructure_action_notice"),
    ("dtcc_20070827_legacy", "https://www.dtcc.com/Globals/PDFs/2007/August/27/OTC163", "market_infrastructure_action_notice"),
    ("dtcc_20070809_OTC151", "https://www.dtcc.com/-/media/Files/pdf/2007/8/9/OTC151.pdf", "market_infrastructure_action_notice"),
    ("dtcc_20070827_OTC163", "https://www.dtcc.com/-/media/Files/pdf/2007/8/27/OTC163.pdf", "market_infrastructure_action_notice"),
    ("dtcc_20080102_OTC001", "https://www.dtcc.com/Globals/PDFs/2008/January/02/OTC001", "market_infrastructure_action_notice"),
    ("finra_2011_native_archive", "https://otce.finra.org/otce/assets/archives/otcDailyList/Daily_List_2011.zip", "native_regulator_archive"),
    ("finra_20160418", "https://otce.finra.org/otce/assets/archives/otcDailyList/DL_04182016.txt", "native_regulator_daily_list"),
    ("finra_20160419", "https://otce.finra.org/otce/assets/archives/otcDailyList/DL_04192016.txt", "native_regulator_daily_list"),
    ("finra_20160421", "https://otce.finra.org/otce/assets/archives/otcDailyList/DL_04212016.txt", "native_regulator_daily_list"),
    ("finra_20170807", "https://otce.finra.org/otce/assets/archives/otcDailyList/DL_08072017.txt", "native_regulator_daily_list"),
    ("trueblue_20071219_8k", "https://investor.trueblue.com/sec-filings/all-sec-filings/content/0001104659-07-089827/0001104659-07-089827.pdf", "issuer_hosted_native_filing_copy"),
    ("clearfield_2008_10k", "https://ir.seeclearfield.com/sec-filings/all-sec-filings/content/0001157523-08-010045/0001157523-08-010045.pdf", "issuer_hosted_native_filing_copy"),
    ("clearfield_20080102_release", "https://d1io3yog0oux5.cloudfront.net/_72fd045321350d587884d1342217c123/seeclearfield/news/2008-01-02_APA_Enterprises_APA_Cables_Networks_Announce_50.pdf", "issuer_hosted_press_release"),
    ("aber_20071119_sec_release", "https://www.sec.gov/Archives/edgar/data/841071/000120445907001792/hwd111907exh1.htm", "native_sec_issuer_exhibit"),
    ("aber_2013_sec_annual", "https://www.sec.gov/Archives/edgar/data/841071/000106299313002153/exhibit99-5.htm", "native_sec_issuer_annual"),
    ("neostem_20070809_sec_release", "https://www.sec.gov/Archives/edgar/data/320017/000115752307008134/a5468409ex99_1.txt", "native_sec_issuer_exhibit"),
    ("ciphergen_20070813_sec_release", "https://www.sec.gov/Archives/edgar/data/926617/000114420407042588/v084534_ex99-1.htm", "native_sec_issuer_exhibit"),
    ("stockanalysis_2007_current", "https://stockanalysis.com/actions/changes/2007/", "secondary_current_provider_not_primary"),
    ("stockanalysis_2007_archived", "https://web.archive.org/web/20211027173033id_/https://stockanalysis.com/actions/changes/2007/", "secondary_archive_not_primary"),
]
for _day in ["04112016", "04122016", "04132016", "04142016", "04152016", "04202016", "08042017", "08092017", "08112017", "08172017"]:
    PUBLIC_SOURCES.append(("finra_DL_" + _day, "https://otce.finra.org/otce/assets/archives/otcDailyList/DL_" + _day + ".txt", "native_regulator_daily_list"))


def collect() -> None:
    """TLS-verified bounded public downloads. Failures retained without bypass."""
    folder = STAGE / "public_sources"
    folder.mkdir(parents=True, exist_ok=True)
    manifest_path = STAGE / "public_source_manifest.json"
    receipts = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else []
    done = {r["source_id"] for r in receipts}
    for source_id, url, authority in PUBLIC_SOURCES:
        if source_id in done:
            continue
        ctx = ssl.create_default_context()
        receipt = {"source_id": source_id, "url": url, "authority": authority, "retrieved_at_utc": utc(),
                   "tls_hostname_check": ctx.check_hostname, "tls_verify_mode": ctx.verify_mode.name,
                   "license": "Public access does not establish unrestricted redistribution; preserve source attribution.",
                   "publication_clock": "Must be established from document content; retrieval is not publication."}
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; AcademicEvidenceAudit/1.0)"})
            with urllib.request.urlopen(req, context=ctx, timeout=35) as response:
                raw = response.read(5_000_001)
                if len(raw) > 5_000_000:
                    raise ValueError("Bounded5MB download limit exceeded")
                receipt.update(http_status=response.status, final_url=response.url, content_type=response.headers.get("Content-Type", ""))
            extension = ".pdf" if raw.startswith(b"%PDF") else ".zip" if raw.startswith(b"PK") else ".html" if b"<html" in raw[:2000].lower() else ".txt"
            out = folder / (source_id + extension)
            out.write_bytes(raw)
            receipt.update(status="downloaded", path=str(out.relative_to(ROOT)), bytes=len(raw), sha256=sha(out))
        except Exception as exc:
            receipt.update(status="failed", error_type=type(exc).__name__, error=str(exc), http_status=getattr(exc, "code", None))
        receipts.append(receipt)
        manifest_path.write_text(json.dumps(receipts, indent=2), encoding="utf-8")
        print(source_id, receipt["status"], receipt.get("http_status"), flush=True)


def eligible_exact_action(action: dict) -> bool:
    """Gate a local primary action; lookup matches/schedules cannot pass."""
    try:
        datetime.strptime(action.get("date", ""), "%Y-%m-%d")
    except ValueError:
        return False
    return (action.get("evidence_kind") == "exact_primary_action" and
            action.get("date_basis") in {"native_effective_date", "retrospective_issuer_effective_date"} and
            bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", action.get("date", ""))) and
            bool(action.get("source_url")) and bool(action.get("source_sha256")) and
            action.get("source_hash_kind") == "downloaded_document_bytes" and
            action.get("event_type") == "symbol_change" and
            action.get("old_ticker") != action.get("new_ticker") and
            bool(action.get("old_ticker")) and bool(action.get("new_ticker")))


def finalize() -> None:
    registry = pd.read_csv(STAGE / "event_registry.csv", dtype=str, keep_default_na=False)
    receipts = json.loads((STAGE / "public_source_manifest.json").read_text(encoding="utf-8"))
    downloaded = {r["source_id"]: r for r in receipts if r["status"] == "downloaded"}
    primary = []
    pairs = set(map(tuple, registry[["old_ticker", "new_ticker"]].values))
    for source_id, receipt in downloaded.items():
        if not source_id.startswith("finra"):
            continue
        p = ROOT / receipt["path"]
        members = []
        if p.suffix == ".zip":
            with zipfile.ZipFile(p) as z:
                members = [(n, z.read(n)) for n in z.namelist() if n.lower().endswith(".txt")]
        elif p.suffix == ".txt":
            members = [("", p.read_bytes())]
        for member, raw in members:
            f = parse_finra_member(raw)
            for r in f.to_dict("records"):
                if (r["old_ticker"], r["new_ticker"]) in pairs:
                    primary.append({**r, "source_url": receipt["url"], "source_path": receipt["path"],
                                    "source_sha256": receipt["sha256"], "source_hash_kind": "downloaded_document_bytes",
                                    "archive_member": member, "member_sha256": hashlib.sha256(raw).hexdigest(),
                                    "evidence_kind": "exact_primary_action", "date_basis": "native_effective_date",
                                    "source_id": source_id})
    (STAGE / "native_finra_pair_observations.json").write_text(json.dumps(primary, indent=2), encoding="utf-8")
    manual = [
      {"old_ticker": "APAT", "new_ticker": "CLFD", "date": "2008-01-02", "cik": "796505", "old_name": "APA Enterprises, Inc.", "new_name": "Clearfield, Inc.", "source_id": "clearfield_2008_10k", "native_filer_binding_url": "https://www.sec.gov/Archives/edgar/data/796505/000115752309008672/a6123837.htm", "evidence_kind": "exact_primary_action", "date_basis": "retrospective_issuer_effective_date", "summary": "Issuer annual report dates parent/subsidiary consolidation and NASDAQ APAT-to-CLFD change January 2, 2008; pending December 21, 2007 rejected."},
      {"old_ticker": "LRW", "new_ticker": "TBI", "date": "2007-12-18", "cik": "768899", "old_name": "Labor Ready, Inc.", "new_name": "TrueBlue, Inc.", "source_id": "trueblue_20071219_8k", "native_filer_binding_url": "https://www.sec.gov/Archives/edgar/data/768899/000110465907089827/a07-31642_18k.htm", "evidence_kind": "exact_primary_action", "date_basis": "retrospective_issuer_effective_date", "summary": "Issuer 8K reports effective December 18 name/ticker change; pending October 4, 2007 rejected. Board adoption October 2 is another clock."},
    ]
    actions = []
    observations = []
    byold = {r["old_ticker"]: r for r in manual}
    for r in registry.to_dict("records"):
        r["scope_risk"] = suffix_risk(r["old_ticker"], r["new_ticker"])
        if r["reason"] == "archived page cdx_stockanalysis":
            r["status"] = "secondary_provider_action_unconfirmed"
            r["disposition"] = "quarantine_boundary_use_preserve_discovery"
        else:
            r["status"] = "secondary_only_unresolved"
        matches = [x for x in primary if x["old_ticker"] == r["old_ticker"] and x["new_ticker"] == r["new_ticker"]]
        exact = [x for x in matches if x["date"] == r["date"]]
        selected = exact[:1] or (matches[:1] if len({x["date"] for x in matches}) == 1 else [])
        if selected:
            a = selected[0]
            action = {c: a.get(c, "") for c in COLS}
            action.update(event_type="symbol_change", source="primary_historical_round2",
                          cik="", form="FINRA OTC Daily List",
                          reason=a["raw_comments"] + "; native_effective_date=" + a["raw_effective_date"] + "; native_list_date=" + a["raw_list_date"])
            action.update({k: a[k] for k in ["source_url", "source_path", "source_sha256", "source_hash_kind", "archive_member", "member_sha256", "evidence_kind", "date_basis"]})
            action["pending_id"] = r["pending_id"]
            action["action_class"] = "issuer_status_or_symbol_change_not_proof_of_issuer_reassignment"
            actions.append(action)
            r["status"] = "primary_exact_redundant" if exact else "secondary_date_contradicted_primary_corrected"
            r["disposition"] = "primary_action_redundancy_check_no_extra_independent_vote"
            r["primary_decision_id"] = "FINRA-" + r["pending_id"]
            r["primary_effective_date"] = a["date"]
        if r["old_ticker"] in byold:
            a = byold[r["old_ticker"]]
            receipt = downloaded[a["source_id"]]
            action = {c: a.get(c, "") for c in COLS}
            action.update(event_type="symbol_change", source="primary_historical_round2", form="issuer_filing",
                          reason=a["summary"], pending_id=r["pending_id"],
                          source_url=receipt["url"], source_path=receipt["path"], source_sha256=receipt["sha256"],
                          source_hash_kind="downloaded_document_bytes", evidence_kind=a["evidence_kind"], date_basis=a["date_basis"],
                          native_filer_binding_url=a["native_filer_binding_url"],
                          action_class="same_filer_symbol_and_name_change", archive_member="", member_sha256="")
            actions.append(action)
            r.update(status="secondary_date_contradicted_primary_corrected", disposition="use_separate_primary_corrected_action", primary_effective_date=a["date"], primary_decision_id="ISSUER-" + r["pending_id"], native_cik_verified=a["cik"])
        observations.append(r)
    if not all(eligible_exact_action(a) for a in actions):
        raise ValueError("A proposed action failed the primary evidence gate")
    transfer = pd.DataFrame(actions)
    release = pd.read_parquet(BASE / "data/release/events.parquet").fillna("")
    consumed_keys = set(map(tuple, release[["date", "old_ticker", "new_ticker"]].astype(str).values))
    transfer["already_in_consumed_release_exact_triple"] = [event_key(a) in consumed_keys for a in actions]
    transfer.to_csv(STAGE / "accepted_primary_event_transfer.csv", index=False)
    browser_path = STAGE / "primary_browsed_adjudications.json"
    if browser_path.exists():
        browser = json.loads(browser_path.read_text(encoding="utf-8"))["decisions"]
        byold_browser = {a["old_ticker"]: a for a in browser}
        for r in observations:
            a = byold_browser.get(r["old_ticker"])
            if a:
                r.update(status=a["status"], primary_decision_id="BROWSER-" + r["pending_id"],
                         disposition=a["transfer_eligibility"], native_cik_verified=a["native_filer_cik"],
                         browser_primary_urls="|".join(a["primary_urls"]))
    # Mechanical discrepancies are review flags, not legal-identity verdicts:
    # repeated symbols can legitimately belong to another security or issuer.
    symbol_changes = release[release.event_type.eq("symbol_change")]
    pair_dates = symbol_changes.groupby(["old_ticker", "new_ticker"])["date"].agg(lambda x: sorted(set(x))).to_dict()
    old_date_news = symbol_changes.groupby(["old_ticker", "date"])["new_ticker"].agg(lambda x: sorted(set(x))).to_dict()
    for r in observations:
        other_dates = [d for d in pair_dates.get((r["old_ticker"], r["new_ticker"]), []) if d != r["date"]]
        other_news = [n for n in old_date_news.get((r["old_ticker"], r["date"]), []) if n != r["new_ticker"]]
        r["baseline_same_pair_other_dates"] = "|".join(other_dates)
        r["baseline_same_old_date_other_new_symbols"] = "|".join(other_news)
        r["mechanical_discrepancy_is_not_legal_conflict_verdict"] = "true"
        r["pending_calendar_date_valid"] = str(bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["date"])))
    pd.DataFrame(observations).to_csv(STAGE / "event_registry.csv", index=False)
    constraints = [dict(ticker=a["new_ticker"], cik=a["cik"], start_date=a["date"], kind="explicit_symbol_transition_lower_bound", scope="named_filer_common_stock_only", pending_id=a["pending_id"], source_url=a["source_url"], source_sha256=a["source_sha256"])
                   for a in actions if a["cik"]]
    (STAGE / "narrow_history_constraints.json").write_text(json.dumps(constraints, indent=2), encoding="utf-8")
    raw = pd.read_parquet(BASE / "data/events/change_pages.parquet").fillna("")
    predicate = lambda f: f["source"].eq("change_pages") & f["reason"].eq("archived page cdx_stockanalysis") & f["event_type"].eq("symbol_change")
    policy = {"status": "proposed_not_applied_by_worker", "source_predicate": {"source": "change_pages", "reason": "archived page cdx_stockanalysis", "event_type": "symbol_change"},
              "proposed_type": "symbol_change_unconfirmed", "why": "Source literally supplies retrospective/latest-linked symbols and disputed dates. Evidence remains useful as a discovery lead but has no independently verified effective-action clock by default.",
              "not_a_claim_every_row_is_false": True, "excluded_routes": ["archived page cdx_api_nasdaq", "archived page cdx_nasdaq_com_markets", "archived page cdx_eoddata", "eoddata live page"],
              "raw_scope_rows": int(predicate(raw).sum()), "consumed_release_scope_rows": int(predicate(release).sum()), "fixed_pending_scope_rows": 100,
              "independent_routes_may_share_upstream": True, "reinstatement": "Separate exact primary event with native effective date and security scope. A matching currentCIK or SECsearch hit is insufficient.",
              "code_sha256": sha(Path(__file__)), "snapshot_sha256": sha(INPUT)}
    (STAGE / "source_policy_proposal.json").write_text(json.dumps(policy, indent=2), encoding="utf-8")
    # Recover literal provider fields from the newly retrieved archivedHTML.
    literal = {}
    saved = downloaded.get("stockanalysis_2007_archived")
    if saved:
        html = (ROOT / saved["path"]).read_text(encoding="utf-8").replace('\\"', '"')
        pattern = re.compile(r'"date":"([A-Z][a-z]{2} \d{1,2}, \d{4})","oldsymbol":"([^"]*)","newsymbol":"([^"]*)","name":"([^"]*)"')
        parsed = []
        for d, old, new, name in pattern.findall(html):
            parsed.append({"date": datetime.strptime(d, "%b %d, %Y").date().isoformat(),
                           "old_ticker": old.split("/")[-1].lstrip("$!"), "new_ticker": new.split("/")[-1].lstrip("$!"),
                           "literal_newsymbol": new, "literal_name": name})
        keys = {event_key(r) for r in parsed}
        pending_sa = registry[registry.reason.eq("archived page cdx_stockanalysis")]
        literal = {"source_path": saved["path"], "source_sha256": saved["sha256"], "archive_timestamp": "20211027173033",
                   "asserted_action_year": 2007, "capture_not_publication_or_effective_date": True,
                   "pending_rows": len(pending_sa), "pending_triples_reproduced_from_literal_provider_json": sum(event_key(r) in keys for r in pending_sa.to_dict("records")),
                   "CIPH_literal": [r for r in parsed if r["old_ticker"] == "CIPH"],
                   "parser_conclusion": "The parser copies the literal newsymbol field and strips link markers. It did not invent AWH by following an href. Rendered historical page also displays AWH. The provider field and action clock require adjudication."}
        (STAGE / "literal_secondary_claim_audit.json").write_text(json.dumps(literal, indent=2), encoding="utf-8")
    summary = {"recorded_at_utc": utc(), "pending_rows": len(registry), "registry_status_counts": pd.DataFrame(observations).status.value_counts().to_dict(),
               "accepted_primary_transfer_rows": len(transfer), "native_finra_transfer_rows": sum(a["form"] == "FINRA OTC Daily List" for a in actions),
               "issuer_filing_transfer_rows": sum(a["form"] == "issuer_filing" for a in actions), "history_constraints": len(constraints),
               "transfer_exact_actions_already_in_consumed_release": int(transfer.already_in_consumed_release_exact_triple.sum()),
               "pending_literal_secondary_reproduced": literal.get("pending_triples_reproduced_from_literal_provider_json"),
               "primary_download_successes": len(downloaded), "failed_downloads": len(receipts) - len(downloaded),
               "canonical_writes": 0, "model_fits_or_scores": 0}
    (STAGE / "audit_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--collect" in sys.argv:
        collect()
    elif "--finalize" in sys.argv:
        finalize()
    else:
        prepare()
