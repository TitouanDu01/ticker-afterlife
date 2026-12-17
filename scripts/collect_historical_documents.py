"""Bounded, evidence-only collection of scoped public historical documents.

No production release/state is written. A cache hit must have matching SHA and
acquisition metadata. FINRA blocking responses stop further requests to FINRA;
there is no retry or challenge bypass. Requests and raw bytes remain auditable.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urljoin, urlparse

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ticker_afterlife.sources.historical_documents import (  # noqa: E402
    MAIL_URL, NOTICE_BASE, discover_nms_notices, evidence, parse_canslim, parse_nasd_notice,
)

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STAGE = ROOT / "data/raw/continuation/2026-11-14-round2-historical"


def next_index_page(raw, *, index_url, year_value, seen):
    """Follow only an actual same-filter FINRA pagination link, never guess one."""
    from lxml import html
    current = int(parse_qs(urlparse(index_url).query).get("page", ["0"])[0])
    candidates = []
    for href in html.fromstring(raw).xpath("//a[contains(@href,'page=')]/@href"):
        url = urljoin(index_url, href)
        parsed = urlparse(url)
        query = parse_qs(parsed.query)
        if (parsed.scheme != "https" or parsed.hostname != "www.finra.org"
                or parsed.path != "/rules-guidance/notices" or parsed.fragment
                or parsed.username or parsed.password or url in seen
                or set(query) != {"combine_1", "items_per_page", "page"}
                or query["combine_1"] != [str(year_value)] or query["items_per_page"] != ["100"]
                or len(query["page"]) != 1 or not query["page"][0].isdigit()):
            continue
        page = int(query["page"][0])
        if page > current:
            candidates.append((page, url))
    return min(candidates)[1] if candidates else None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, default=DEFAULT_STAGE)
    parser.add_argument("--offline", action="store_true", help="Use only verified cached bytes")
    parser.add_argument("--skip-mail", action="store_true", help="Collect only new notice claims; do not repeat the old mailing inventory")
    parser.add_argument("--notice", action="append", default=[], help="Known canonical notice ID, e.g. 84-59")
    parser.add_argument("--exclude-notice", action="append", default=[], help="Already collected or reviewed non-data notice ID to exclude")
    parser.add_argument("--year", action="append", type=int, default=[], help="Discover NMS candidates from the actual FINRA index (1982-1996)")
    parser.add_argument("--max-notices", type=int, default=20)
    parser.add_argument("--max-index-pages", type=int, default=1,
                        help="Bound actual linked index pages per year (default1, maximum3)")
    parser.add_argument("--baseline", type=Path, default=ROOT / "data/release/universe.parquet")
    args = parser.parse_args(argv)
    if not 1 <= args.max_notices <= 30:
        parser.error("--max-notices must be 1 through 30")
    if not 1 <= args.max_index_pages <= 3:
        parser.error("--max-index-pages must be 1 through 3")
    if any(not 1982 <= y <= 1996 for y in args.year):
        parser.error("--year must be 1982 through 1996")
    if any(not re.fullmatch(r"(?:8[2-9]|9[0-6])-\d{1,3}", n) for n in args.notice + args.exclude_notice):
        parser.error("Use a scoped notice identifier from 82-xx through 96-xx")
    stage = args.stage.resolve()
    stage.mkdir(parents=True, exist_ok=True)
    run_stamp = datetime.now(timezone.utc).isoformat()
    if (stage / "manifest.json").exists():
        # Failed requests and partial runs are research evidence too.
        old = json.loads((stage / "manifest.json").read_text(encoding="utf-8"))
        old_stamp = re.sub(r"[^0-9A-Za-z]", "", old["collected_at"])
        archive = stage / ("collection_run_" + old_stamp + ".json")
        if not archive.exists():
            archive.write_text(json.dumps(old, indent=2) + "\n", encoding="utf-8")
    session = requests.Session()
    session.headers["User-Agent"] = "TickerAfterlifeHistoricalResearch/0.1"
    blocked_hosts, request_log, raw_entries = set(), [], []
    last_finra_request = 0.0
    downloaded = 0

    def obtain(url, filename):
        nonlocal last_finra_request, downloaded
        from urllib.parse import urlparse
        host = urlparse(url).hostname
        raw_path = stage / filename
        meta_path = stage / (filename + ".acquisition.json")
        if raw_path.exists() and meta_path.exists():
            raw = raw_path.read_bytes()
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if (meta.get("source_url") == url and meta.get("http_status") == 200
                    and meta.get("sha256") == hashlib.sha256(raw).hexdigest()):
                raw_entries.append(meta)
                return raw, meta["retrieved_at"]
            request_log.append({"source_url": url, "outcome": "cache_metadata_mismatch", "raw_file": filename})
        if args.offline:
            request_log.append({"source_url": url, "outcome": "offline_cache_missing_or_unverified"})
            return None
        if host in blocked_hosts:
            request_log.append({"source_url": url, "outcome": "skipped_after_host_block"})
            return None
        if host == "www.finra.org":
            pause = 30 - (time.monotonic() - last_finra_request)
            if pause > 0:
                time.sleep(pause)
            last_finra_request = time.monotonic()
        stamp = datetime.now(timezone.utc).isoformat()
        try:
            with session.get(url, timeout=(15, 45), stream=True) as response:
                status = response.status_code
                if status != 200:
                    request_log.append({"source_url": url, "retrieved_at": stamp, "http_status": status,
                                        "retry_after": response.headers.get("Retry-After", ""), "outcome": "http_failure"})
                    if status in {403, 429}:
                        blocked_hosts.add(host)
                    return None
                chunks, length = [], 0
                for chunk in response.iter_content(65536):
                    length += len(chunk)
                    if length > 4 * 1024 * 1024 or downloaded + length > 40 * 1024 * 1024:
                        raise ValueError("bounded download budget exceeded")
                    chunks.append(chunk)
                raw = b"".join(chunks)
                content_type = response.headers.get("Content-Type", "")
        except (requests.RequestException, ValueError) as exc:
            request_log.append({"source_url": url, "retrieved_at": stamp, "outcome": "request_failed", "error_type": type(exc).__name__})
            return None
        # Do not overwrite known evidence with a 200 bot challenge page.
        if b"Just a moment" in raw or b"cf-chl-" in raw:
            blocked_hosts.add(host)
            request_log.append({"source_url": url, "retrieved_at": stamp, "http_status": status, "outcome": "challenge_page_rejected"})
            return None
        meta = {"source_url": url, "retrieved_at": stamp, "http_status": 200,
                "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
                "content_type": content_type, "raw_file": filename}
        raw_path.write_bytes(raw)
        meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        raw_entries.append(meta)
        downloaded += len(raw)
        print(f"Cached {filename}: {len(raw):,} bytes", flush=True)
        return raw, stamp

    sources, quarantined, frames = [], [], []
    item = None if args.skip_mail else obtain(MAIL_URL, "canslim_19970407.html")
    if item:
        raw, stamp = item
        try:
            frame = parse_canslim(raw, retrieved_at=stamp)
            quarantined.extend({"document_id": "canslim_19970407", "reason": "ambiguous_symbol_layout", **row} for row in frame.attrs.get("ambiguous_rows", []))
            frames.append(frame)
            sources.append({"document_id": "canslim_19970407", "accepted_claims": len(frame), "symbols": frame.ticker.nunique(), "parser_status": "accepted"})
        except ValueError as exc:
            sources.append({"document_id": "canslim_19970407", "parser_status": "rejected", "reason": str(exc)})

    notice_urls = [NOTICE_BASE + n for n in args.notice]
    candidates = []
    if args.year:
        index_url = "https://www.finra.org/rules-guidance/notices"
        index = obtain(index_url, "finra_notices_index.html")
        if index:
            from lxml import html
            form = html.fromstring(index[0])
            options = form.xpath("//select[@name='combine_1']/option")
            year_values = {int(o.text_content().strip()): o.get("value") for o in options if o.text_content().strip().isdigit()}
            for year in sorted(set(args.year)):
                if year not in year_values:
                    sources.append({"document_id": f"finra_index_{year}", "parser_status": "year_not_in_verified_form_options"})
                    continue
                url = index_url + "?" + urlencode({"combine_1": year_values[year], "items_per_page": 100})
                seen_pages = set()
                for page_number in range(args.max_index_pages):
                    filename = (f"finra_notices_{year}.html" if page_number == 0
                                else f"finra_notices_{year}_p{page_number + 1}.html")
                    index_item = obtain(url, filename)
                    if not index_item:
                        break
                    seen_pages.add(url)
                    found = discover_nms_notices(index_item[0], index_url=url)
                    candidates.extend(found)
                    index_tree = html.fromstring(index_item[0])
                    sources.append({"document_id": f"finra_index_{year}" + (f"_p{page_number + 1}" if page_number else ""),
                                    "parser_status": "bounded_first_page_discovery" if args.max_index_pages == 1 else "bounded_linked_page_discovery",
                                    "index_url": url,
                                    "table_rows_seen": len(index_tree.xpath("//table//tr")),
                                    "candidates": len(found),
                                    "completeness": "Bounded actual index links only; items_per_page may be ignored by publisher. No full-year completeness claim."})
                    following = next_index_page(index_item[0], index_url=url, year_value=year_values[year], seen=seen_pages)
                    if not following:
                        break
                    url = following
    # Interleave years so a bounded run does not silently mean one early year.
    by_year = {}
    for row in candidates:
        year = row["source_url"].rsplit("/", 1)[-1][:2]
        by_year.setdefault(year, []).append(row["source_url"])
    while any(by_year.values()):
        for year in sorted(by_year):
            if by_year[year]:
                notice_urls.append(by_year[year].pop(0))
    excluded_urls = {NOTICE_BASE + n for n in args.exclude_notice}
    notice_urls = [u for u in dict.fromkeys(notice_urls) if u not in excluded_urls][:args.max_notices]
    for url in notice_urls:
        number = url.rsplit("/", 1)[-1]
        item = obtain(url, "nasd_" + number + ".html")
        if not item:
            continue
        raw, stamp = item
        try:
            frame = parse_nasd_notice(raw, source_url=url, retrieved_at=stamp)
            quarantined.extend({"document_id": "nasd_" + number, **row} for row in frame.attrs.get("skipped_rows_or_tables", []))
            frames.append(frame)
            sources.append({"document_id": "nasd_" + number, "accepted_claims": len(frame), "symbols": frame.ticker.nunique(), "parser_status": "accepted",
                            "context_qualified_blank_headers": frame.attrs.get("context_qualified_blank_headers", [])})
        except ValueError as exc:
            sources.append({"document_id": "nasd_" + number, "parser_status": "rejected", "reason": str(exc)})
    (stage / "notice_candidates.json").write_text(json.dumps(candidates, indent=2) + "\n", encoding="utf-8")
    if not frames:
        (stage / "collection_attempt.json").write_text(json.dumps({
            "collected_at": run_stamp, "scope": "evidence_proposals_only_no_production_mutation",
            "status": "no_accepted_claims", "raw_documents": raw_entries,
            "request_log": request_log, "source_parse_results": sources,
            "bounded_notice_urls": notice_urls, "excluded_notice_ids": args.exclude_notice,
            "mail_inventory_skipped": args.skip_mail,
        }, indent=2) + "\n", encoding="utf-8")
        raise SystemExit("No accepted historical document claims; existing production files were untouched")
    # attrs contain per-document diagnostics; do not merge them implicitly.
    for frame in frames:
        frame.attrs = {}
    facts = pd.concat(frames, ignore_index=True)
    output = evidence(facts)
    facts.to_parquet(stage / "historical_document_facts.parquet", index=False)
    output.to_parquet(stage / "proposed_historical_evidence.parquet", index=False)
    pd.DataFrame(quarantined).to_json(stage / "parser_quarantine.json", orient="records", indent=2)
    novelty = {}
    if args.baseline.exists():
        baseline = pd.read_parquet(args.baseline, columns=["ticker"])
        known = set(baseline.ticker.dropna())
        new_symbols = sorted(set(facts.ticker) - known)
        novelty = {"baseline_path": str(args.baseline.relative_to(ROOT)) if args.baseline.is_relative_to(ROOT) else str(args.baseline),
                   "baseline_sha256": hashlib.sha256(args.baseline.read_bytes()).hexdigest(),
                   "baseline_unique_symbols": len(known), "net_new_symbols": len(new_symbols), "symbols": new_symbols}
    manifest = {"collected_at": run_stamp, "scope": "evidence_proposals_only_no_production_mutation",
                "index_page_limit_per_year": args.max_index_pages,
                "network_request_upper_bound": int(not args.skip_mail) + int(bool(args.year)) + len(set(args.year)) * args.max_index_pages + args.max_notices,
                "download_byte_limit": 40 * 1024 * 1024,
                "mail_inventory_skipped": args.skip_mail, "excluded_notice_ids": args.exclude_notice,
                "raw_documents": raw_entries, "source_parse_results": sources,
                "request_log": request_log, "candidate_notices_discovered": len(candidates),
                "bounded_notice_urls": notice_urls, "downloaded_this_run_bytes": downloaded,
                "accepted_claims": len(facts), "unique_symbols": facts.ticker.nunique(),
                "publication_date_min": facts.published_date.min(), "publication_date_max": facts.published_date.max(),
                "claims_by_source": facts.source.value_counts().to_dict(),
                "claims_by_type": facts.claim_type.value_counts().to_dict(),
                "date_facts": {"distinct_publication_days": facts.published_date.nunique(),
                               "distinct_ticker_publication_day_pairs": len(facts[["ticker", "published_date"]].drop_duplicates()),
                               "with_separate_action_date": int(facts.announced_effective_date.ne("").sum()),
                               "unresolved_underlying_inventory_dates": int(facts.effective_date_basis.eq("unknown_underlying_inventory_date").sum())},
                "quarantined_rows_or_tables": len(quarantined), "novelty": novelty,
                "meaning": "Dates represent publisher-asserted publication days; underlying inventory may be stale. NMS status is not exchange listing/delisting. Announced dates do not independently verify execution. No CIK or security lifetime is inferred.",
                "rights": "Publicly accessible historical pages; no affirmative redistribution license verified. Preserve attribution, original terms and internal raw audit copies. Do not describe as CC0 or imply publisher endorsement."}
    for filename in ("historical_document_facts.parquet", "proposed_historical_evidence.parquet", "parser_quarantine.json"):
        manifest.setdefault("outputs", []).append({"path": filename, "sha256": hashlib.sha256((stage / filename).read_bytes()).hexdigest(), "bytes": (stage / filename).stat().st_size})
    (stage / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: manifest[k] for k in ("accepted_claims", "unique_symbols", "publication_date_min", "publication_date_max", "claims_by_source", "quarantined_rows_or_tables")}, indent=2))
    print(f"Net new symbols versus baseline: {novelty.get('net_new_symbols', 'not checked')}")
    return manifest


if __name__ == "__main__":
    main()
