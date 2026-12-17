"""Read-only validation of staged historical claims, raw rows and novelty.

Writes only the requested validation JSON. Never rebuilds or writes production
tables. Raw locator checks are independent of the source adapter's row parsing.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ticker_afterlife.sources.historical_documents import (  # noqa: E402
    FACT_COLUMNS, parse_canslim, parse_nasd_notice, evidence,
)


def signatures(frame, columns):
    return Counter(tuple(str(x) for x in row) for row in frame[columns].fillna("").itertuples(index=False, name=None))


def checked_file(stage, record, key):
    path = (stage / record[key]).resolve()
    if path.parent != stage.resolve():
        raise ValueError("Manifest file must remain inside the staged directory")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != record["sha256"] or len(raw) != record["bytes"]:
        raise ValueError(f"Manifest SHA/size mismatch: {path.name}")
    return raw


def reparse(stage, manifest):
    parts = []
    for record in manifest["raw_documents"]:
        raw = checked_file(stage, record, "raw_file")
        if record["raw_file"] == "canslim_19970407.html":
            frame = parse_canslim(raw, retrieved_at=record["retrieved_at"])
        elif record["raw_file"].startswith("nasd_"):
            try:
                frame = parse_nasd_notice(raw, source_url=record["source_url"], retrieved_at=record["retrieved_at"])
            except ValueError:
                # A separately recorded rejected document stays raw evidence.
                result = next((r for r in manifest["source_parse_results"]
                               if r["document_id"] == Path(record["raw_file"]).stem), None)
                if not result or result["parser_status"] != "rejected":
                    raise
                continue
        else:
            continue
        frame.attrs = {}
        parts.append(frame)
    if not parts:
        raise ValueError("No accepted fact documents in manifest")
    return pd.concat(parts, ignore_index=True)


def validate(stage, baseline, prior_stage=None, additional_prior_stages=()):
    from lxml import html
    manifest = json.loads((stage / "manifest.json").read_text(encoding="utf-8"))
    for record in manifest["outputs"]:
        checked_file(stage, record, "path")
    facts = pd.read_parquet(stage / "historical_document_facts.parquet")
    proposal = pd.read_parquet(stage / "proposed_historical_evidence.parquet")
    if signatures(reparse(stage, manifest), FACT_COLUMNS) != signatures(facts, FACT_COLUMNS):
        raise ValueError("Reparsed facts differ from frozen proposal")
    expected = evidence(facts)
    if signatures(expected, list(expected.columns)) != signatures(proposal, list(expected.columns)):
        raise ValueError("Evidence proposal differs from source facts")
    if not proposal.cik.eq("").all() or not proposal.cusip.eq("").all():
        raise ValueError("Historical source adapter may not infer permanent identifiers")
    if not proposal.first_date.eq(proposal.published_date).all() or not proposal.last_date.eq(proposal.published_date).all():
        raise ValueError("Document evidence endpoints must remain publication points")
    if {"event_type", "valid_from", "valid_to"} & set(proposal):
        raise ValueError("Document claims must not contain identity/event outputs")
    by_url = {r["source_url"]: r for r in manifest["raw_documents"]}
    locators, explicit_dates, schedules, quarantined_action_dates = 0, 0, 0, 0
    for url, group in facts.groupby("source_url", sort=False):
        doc = html.fromstring((stage / by_url[url]["raw_file"]).read_bytes())
        if group.source.iloc[0] == "canslim_inventory":
            lines = doc.xpath("//pre")[0].text_content().split("cut here", 1)[1].split("End of forwarded mail", 1)[0].splitlines()
            for row in group.itertuples(index=False):
                number = int(row.row_locator.rsplit(" ", 1)[1])
                line = lines[number - 1]
                if line[:8].strip() != row.raw_ticker or line[8:].strip() != row.name:
                    raise ValueError("Original fixed-width name/symbol mismatch")
                locators += 1
            continue
        main = doc.xpath("//main")[0]
        published = main.xpath(".//time/@datetime")[0][:10]
        tables = [t for t in main.xpath(".//table") if not t.xpath("ancestor::table")]
        entries_by_table = {}
        for row in group.itertuples(index=False):
            ti, ri = map(int, re.findall(r"\d+", row.row_locator))
            if ti not in entries_by_table:
                entries = [[" ".join(" ".join(c.itertext()).split()) for c in tr.xpath("./td|./th")]
                           for tr in tables[ti - 1].xpath(".//tr")]
                entries_by_table[ti] = [r for r in entries if any(r)]
            entries = entries_by_table[ti]
            headers, cells = [h.lower() for h in entries[0]], entries[ri - 1]
            si = next(i for i, h in enumerate(headers) if "symbol" in h)
            ni = (1 if headers == ["new/old symbol", "", "date of change"] else
                  next(i for i, h in enumerate(headers) if any(n in h for n in ("name", "company", "security"))))
            original_symbol = cells[si]
            if "new/old" in headers[si]:
                original_symbol = cells[si].split("/")[0 if row.transition_role == "incoming" else 1]
            if row.raw_ticker != original_symbol or row.name != cells[ni] or row.published_date != published:
                raise ValueError("Original notice cell/direction/publication mismatch")
            di = next((i for i, h in enumerate(headers) if "date" in h), None)
            if row.effective_date_basis == "quarantined_numeric_date_order":
                if di is None or not cells[di] or row.announced_effective_date:
                    raise ValueError("Quarantined action dates must remain blank with an original printed value")
                # Independently check the ambiguity from original column cells:
                # one interpretation is future despite a reported-past claim,
                # while the swapped numeric order would be before publication.
                ambiguous = False
                for original in entries[1:]:
                    if len(original) != len(headers):
                        continue
                    try:
                        month_first = datetime.strptime(original[di], "%m/%d/%y").date().isoformat()
                        day_first = datetime.strptime(original[di], "%d/%m/%y").date().isoformat()
                    except ValueError:
                        continue
                    if day_first <= published < month_first:
                        ambiguous = True
                if row.claim_type != "reported_nms_designation_claim" or not ambiguous:
                    raise ValueError("Printed source does not justify numeric action-date quarantine")
                quarantined_action_dates += 1
            elif di is not None and cells[di]:
                day = datetime.strptime(cells[di], "%m/%d/%y").date().isoformat()
                if day != row.announced_effective_date:
                    raise ValueError("Original numeric action date mismatch")
                explicit_dates += 1
            elif row.effective_date_basis == "explicit_announced_schedule":
                day = datetime.strptime(row.announced_effective_date, "%Y-%m-%d").date()
                if not re.search(rf"\b{day.strftime('%B')}\s+0?{day.day},?\s+{day.year}\b", row.context, re.I):
                    raise ValueError("Schedule not present in retained original context")
                schedules += 1
            locators += 1
    baseline_hash = hashlib.sha256(baseline.read_bytes()).hexdigest()
    known = set(pd.read_parquet(baseline, columns=["ticker"]).ticker)
    novel = sorted(set(facts.ticker) - known)
    if baseline_hash != manifest["novelty"]["baseline_sha256"] or novel != manifest["novelty"]["symbols"]:
        raise ValueError("Novelty does not reproduce against the recorded baseline")
    prior = None
    prior_stages = ([prior_stage] if prior_stage else []) + list(additional_prior_stages)
    if len({p.resolve() for p in prior_stages}) != len(prior_stages):
        raise ValueError("Do not count the same prior frozen cache twice")
    prior_details = []
    prior_document_ids = set()
    for previous in prior_stages:
        pm = json.loads((previous / "manifest.json").read_text(encoding="utf-8"))
        pf = pd.read_parquet(previous / "historical_document_facts.parquet")
        if signatures(reparse(previous, pm), FACT_COLUMNS) != signatures(pf, FACT_COLUMNS):
            raise ValueError("Parser extension changes prior frozen fact signatures")
        if set(facts.document_id) & set(pf.document_id):
            raise ValueError("Continuation repeats previously accepted claim documents")
        if prior_document_ids & set(pf.document_id):
            raise ValueError("Prior caches overlap accepted documents; use disjoint acquisition caches")
        prior_document_ids.update(pf.document_id)
        prior_details.append({"stage": str(previous), "unchanged_prior_fact_signatures": len(pf)})
    if prior_details:
        prior = {"unchanged_prior_fact_signatures": sum(p["unchanged_prior_fact_signatures"] for p in prior_details),
                 "repeated_claim_documents": 0}
        if len(prior_details) > 1:
            prior["stages"] = prior_details
    # These flag contradictions in the printed/CMS chronology without silently
    # rewriting publication metadata or upgrading schedules to actual execution.
    chronology = facts[facts.announced_effective_date.ne("") & (
        (facts.claim_type.eq("prospective_nms_designation_claim") & facts.announced_effective_date.lt(facts.published_date))
        | (facts.claim_type.isin(["reported_nms_designation_claim", "nms_designation_deletion_claim"])
           & facts.announced_effective_date.gt(facts.published_date)))]
    chronology_notes = (chronology.groupby(["document_id", "published_date", "announced_effective_date", "claim_type"])
                        .size().reset_index(name="claims").to_dict("records"))
    return {"validated_at_utc": datetime.now(timezone.utc).isoformat(), "status": "PASS",
            "scope": "read_only_source_and_staging_validation_not_historical_truth_or_identity_validation",
            "raw_hash_checks": len(manifest["raw_documents"]), "output_hash_checks": len(manifest["outputs"]),
            "accepted_claims": len(facts), "unique_symbols": facts.ticker.nunique(),
            "independent_raw_locator_checks": locators, "explicit_numeric_date_checks": explicit_dates,
            "explicit_schedule_context_checks": schedules, "net_new_symbols": len(novel),
            "quarantined_numeric_action_date_checks": quarantined_action_dates,
            "source_action_date_quarantine_flags": (facts[facts.effective_date_basis.eq("quarantined_numeric_date_order")]
                .groupby(["document_id", "published_date", "effective_date_basis"]).size().reset_index(name="claims").to_dict("records")),
            "baseline_unique_symbols": len(known), "baseline_sha256": baseline_hash,
            "prior_freeze": prior, "quarantine_entries": len(json.loads((stage / "parser_quarantine.json").read_text())),
            "source_chronology_flags": chronology_notes,
            "frozen_proposal_sha256": hashlib.sha256((stage / "proposed_historical_evidence.parquet").read_bytes()).hexdigest(),
            "limitations": "Publication-day claims only. No inferred CIK, actual listing lifetime or execution guarantee. NMS status differs from exchange listing. Multiple security types and one NASD publisher family; prior access/rights limitations remain."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--prior-stage", type=Path)
    parser.add_argument("--additional-prior-stage", type=Path, action="append", default=[])
    parser.add_argument("--output", type=Path,
                        help="Validation JSON destination; default STAGE/source_validation.json")
    args = parser.parse_args()
    result = validate(args.stage, args.baseline, args.prior_stage, args.additional_prior_stage)
    output = args.output or args.stage / "source_validation.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
