"""Validate the frozen, post-hoc issuer-succession evidence packet.

This research packet is intentionally outside ML ingestion and reference loaders.
It is not a holdout, label-generation pipeline, or model-performance test.
"""

from __future__ import annotations

import argparse
import csv
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
PACKET_DIR = ROOT / "data/reference/proposals/2026-11-14_round2_reuse"
ROLE = "posthoc_diagnostic_not_training_or_independent_holdout"


def validate_packet(*, check_raw: bool = True) -> dict:
    packet = json.loads((PACKET_DIR / "adjudication_packet.json").read_text(encoding="utf-8"))
    assert packet["role"] == ROLE
    assert packet["case_count"] == len(packet["cases"]) == 8
    assert packet["row_count"] == len(packet["rows"]) == 13
    assert re.fullmatch(r"[0-9a-f]{64}", packet["frozen_oof_sha256"])
    # The live model output may have been rebuilt. Validate the frozen provenance
    # without requiring it to equal a subsequent, legitimately different model.
    cases = {c["case_id"]: c for c in packet["cases"]}
    assert len(cases) == 8
    assert len({tuple(sorted((c["old_cik"], c["new_cik"]))) for c in cases.values()}) == 8
    assert len({r["pair_position"] for r in packet["rows"]}) == 13
    for record in [*cases.values(), *packet["rows"]]:
        assert record["role"] == ROLE
        assert record["training_eligible"] is False
        assert record["independent_holdout_eligible"] is False
        assert record["adjudicated_legal_issuer_match"] == 0
    sources = {s["source_id"]: s for s in packet["sources"]}
    assert len(sources) == len(packet["sources"]) == 40
    assert len({s["source_url"] for s in sources.values()}) == 40
    cutoff = date.fromisoformat(packet["adjudicated_as_of"])
    for source in sources.values():
        parsed = urlparse(source["source_url"])
        assert parsed.scheme == "https"
        assert parsed.hostname in {"www.sec.gov", "data.sec.gov", "www.uraniumroyalty.com"}
        assert re.fullmatch(r"[0-9a-f]{64}", source["sha256"])
        assert source["retrieval_date"] == "2026-11-14"
        for field in ("filing_date", "report_date", "source_date"):
            if source.get(field):
                assert date.fromisoformat(source[field]) <= cutoff
        if check_raw:
            path = (ROOT / source["raw_path"]).resolve()
            assert path.is_relative_to(ROOT / "data/raw/continuation/2026-11-14-round2-reuse")
            body = path.read_bytes()
            assert len(body) == source["bytes"], source["source_id"]
            assert hashlib.sha256(body).hexdigest() == source["sha256"], source["source_id"]
    assert sum(s["bytes"] for s in sources.values()) == packet["source_bytes"]
    for case in cases.values():
        assert case["old_cik"] != case["new_cik"]
        assert date.fromisoformat(case["corporate_effective_date"]) <= cutoff
        for prefix, key in (("primary", "primary_source_id"), ("predecessor", "predecessor_source_id")):
            assert case[prefix + "_url"] == sources[case[key]]["source_url"]
            assert case[prefix + "_sha256"] == sources[case[key]]["sha256"]
        assert len(case["legal_excerpt"].split()) <= 25
        if check_raw:
            from lxml import html

            body = (ROOT / sources[case["primary_source_id"]]["raw_path"]).read_bytes()
            text = re.sub(r"\s+", " ", html.fromstring(body).text_content()).strip()
            assert case["legal_excerpt"] in text
    for row in packet["rows"]:
        case = cases[row["case_id"]]
        assert {row["cik_a"], row["cik_b"]} == {case["old_cik"], case["new_cik"]}
    # No disputed market-start date is converted into a precise symbol gap.
    goro = next(c for c in cases.values() if c["ticker"] == "GORO")
    assert goro["announced_market_date"] is None
    assert goro["proposal"] is False
    assert goro["market_date_status"] == "conflicting_primary_sources_do_not_pin_or_create_gap"
    with (PACKET_DIR / "verified_issuer_transitions_proposed.csv").open(newline="", encoding="utf-8") as f:
        proposals = list(csv.DictReader(f))
    assert len(proposals) == 7
    assert {r["ticker"] for r in proposals} == {c["ticker"] for c in cases.values() if c["proposal"]}
    for record in proposals:
        case = next(c for c in cases.values() if c["ticker"] == record["ticker"])
        assert record["effective_date"] == case["corporate_effective_date"]
        assert record["date_basis"] == "corporate_effective_date_end_of_day_not_trading_start"
        for field, cik in (("source_url", record["new_cik"]), ("old_source_url", record["old_cik"])):
            url = urlparse(record[field])
            assert url.scheme == "https" and url.hostname == "www.sec.gov"
            assert url.path.startswith(f"/Archives/edgar/data/{cik}/")
    sys.path.insert(0, str(ROOT / "src"))
    from ticker_afterlife.build import verified_issuer_transitions

    assert len(verified_issuer_transitions(PACKET_DIR / "verified_issuer_transitions_proposed.csv")) == 7
    return {"status": "validated", "posthoc_rows": 13, "unique_legal_pairs": 8,
            "proposed_legal_transitions": 7, "primary_documents": 24,
            "submissions_snapshots": 16, "cached_bytes": packet["source_bytes"],
            "raw_hashes_checked": check_raw, "training_eligible": False,
            "independent_holdout_eligible": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-raw", action="store_true", help="Check packet structure without cached source bytes")
    args = parser.parse_args()
    print(json.dumps(validate_packet(check_raw=not args.skip_raw), indent=2))
