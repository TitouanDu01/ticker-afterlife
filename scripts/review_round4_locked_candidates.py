"""Adjudicator-only score-blind source review; never import from model scoring.

This prints locked candidate identities. Developers must not execute or read its
outputs until the locked cohort has been released after candidate-policy freeze.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from lxml import html

import collect_round4_primary_sources as collect

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "data/experiments/round4_unseen/primary_cohort"
SPLIT = "locked_test"
STOPS = {"THE", "INC", "INCORPORATED", "CORP", "CORPORATION", "CO", "COMPANY",
         "LLC", "LTD", "LIMITED", "PLC", "HOLDINGS", "HOLDING", "GROUP"}


def first_token(name):
    return next((x for x in re.findall(r"[A-Z0-9]+", name.upper()) if x not in STOPS), "")


def visible(body):
    doc = html.fromstring(body)
    for node in doc.xpath('//*[contains(name(),":header") or contains(name(),":hidden") or name()="style" or name()="script"]'):
        if node.getparent() is not None:
            node.getparent().remove(node)
    return re.sub(r"\s+", " ", " ".join(doc.itertext())).strip()


def inspect_company(row):
    cik = str(row["cik"])
    profile, profile_receipt = collect.submissions(cik, SPLIT)
    result = dict(row, profile_receipt=profile_receipt)
    if not profile:
        result["failure"] = "profile_unavailable"
        return result
    result["registry_name"] = profile["name"]
    result["registry_ein"] = profile.get("ein", "")
    result["registry_former_names"] = profile.get("formerNames", [])
    recent = profile["filings"]["recent"]
    annual = [i for i, form in enumerate(recent["form"])
              if re.sub("[^A-Z0-9]", "", form).startswith(("10K", "20F")) and not form.endswith("/A")]
    if not annual:
        result["failure"] = "no_annual_in_submission_index"
        return result
    # Source-search efficiency rule, independent of model behavior: use the
    # earliest available annual first, then latest if it cannot establish scope.
    result["annual_sources"] = []
    for index in dict.fromkeys([annual[-1], annual[0]]):
        receipt = collect.filing(cik, recent["accessionNumber"][index], recent["primaryDocument"][index],
                                 SPLIT, limit=2 * 1024 * 1024)
        report = dict(receipt=receipt, form=recent["form"][index], filing_date=recent["filingDate"][index],
                      report_date=recent["reportDate"][index])
        result["annual_sources"].append(report)
        if receipt["status"] != "downloaded":
            continue
        body = (ROOT / receipt["raw_path"]).read_bytes()
        text = visible(body)
        (ROOT / receipt["raw_path"]).with_suffix(".normalized.txt").write_text(text, encoding="utf-8")
        patterns = [r"common.{0,170}(?:Nasdaq|New York Stock Exchange|NYSE)",
                    r"(?:Nasdaq|New York Stock Exchange).{0,170}common",
                    r"(?:stock|shares).{0,150}(?:traded|listed|quoted).{0,90}(?:Nasdaq|New York Stock Exchange|NYSE)"]
        witnesses = []
        for pattern in patterns:
            for match in list(re.finditer(pattern, text, re.I))[:3]:
                witnesses.append(text[max(0, match.start()-45):match.end()+130])
        report["listing_review_contexts"] = witnesses
        report["cover_excerpt_for_review"] = text[:4500]
        report["cover_eins"] = list(dict.fromkeys(re.findall(r"\b\d{2}-\d{7}\b", text[:9000])))
        report["family_review_contexts"] = []
        for pattern in [r"(?:wholly[- ]owned|majority[- ]owned) subsidiary of", r"parent company",
                        r"(?:controlled|acquired) by", r"controlling stockholder"]:
            for match in list(re.finditer(pattern, text, re.I))[:3]:
                report["family_review_contexts"].append(text[max(0, match.start()-150):match.end()+300])
        # This is a review queue, not automated adjudication. Only a human may
        # accept explicit issuer common-stock listing/trading evidence.
        if witnesses:
            break
    return result


def planned_pairs(plan_path):
    """Read an explicitly supplied, previously registered adjudication plan.

    Selection identities are held in the sealed research packet rather than
    embedded in this reusable source-review helper.
    """
    plans = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    if not isinstance(plans, list):
        raise ValueError("Expected registered plan list")
    for plan in plans:
        for key in ["anchor", "partner"]:
            if plan[key]["split"] != SPLIT:
                raise ValueError("Plan endpoint partition mismatch")
    return plans


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    plans = planned_pairs(args.plan)
    destination = args.output
    completed = json.loads(destination.read_text()) if destination.exists() else []
    done = {row["cik"] for row in completed}
    for plan in plans:
        for row in [plan["anchor"], plan["partner"]]:
            if row["cik"] in done:
                continue
            result = inspect_company(row)
            completed.append(result)
            done.add(row["cik"])
            destination.write_text(json.dumps(completed, indent=2) + "\n", encoding="utf-8")
            print("SOURCE_REVIEW", row["cik"], row["name"], "stratum", plan["stratum"], flush=True)
            for report in result.get("annual_sources", []):
                print("RECEIPT", report["receipt"]["status"], report.get("listing_review_contexts", [])[:2], flush=True)

