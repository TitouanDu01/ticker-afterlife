"""Validate the staged GORO primary adjudication without ingesting ML labels."""

from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
PROPOSAL = ROOT / "data/reference/proposals/2026-11-14_round3_goro"
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife import build, security


def validate(*, check_raw: bool = True) -> dict:
    packet = json.loads((PROPOSAL / "adjudication_packet.json").read_text(encoding="utf-8"))
    assert packet["role"] == "posthoc_primary_adjudication_not_training_or_independent_holdout"
    assert packet["training_eligible"] is packet["independent_holdout_eligible"] is False
    assert packet["legal_effective_date"] == "2026-07-17"
    assert packet["market_effective_date"] == "2026-07-20"
    assert packet["exact_first_print_time"] is None
    sources = {source["source_id"]: source for source in packet["sources"]}
    assert len(sources) == len(packet["sources"]) == 27
    if check_raw:
        for source in sources.values():
            path = (ROOT / source["raw_path"]).resolve()
            assert path.is_relative_to(ROOT / "data/raw/continuation")
            body = path.read_bytes()
            assert len(body) == source["bytes"], source["source_id"]
            assert hashlib.sha256(body).hexdigest() == source["sha256"], source["source_id"]
    actions = packet["named_exchange_actions"]
    assert {(row["issuer_name"], row["action_type"], row["action_date"], row["action_status"])
            for row in actions} == {
        ("Goldgroup Mining Inc.", "New Listing", "2026-07-20", "Effective before the Open"),
        ("Gold Resource Corporation", "Suspend", "2026-07-20", "Effective before the Open"),
    }
    assert packet["query_scope"]["returned_rows"] == 24
    assert packet["query_scope"]["dated_in_requested_window"] == 23
    assert len(packet["query_scope"]["undated_or_out_of_requested_window"]) == 1
    if check_raw:
        raw_actions = json.loads((ROOT / sources["nyse_corpax_20260717_20260722"]["raw_path"]).read_text())
        for action in actions:
            assert {key: action[key] for key in raw_actions["results"][0]} in raw_actions["results"]
    totals = {"20260716": "7145270", "20260717": "13149746", "20260720": "572162", "20260721": "396350"}
    assert len(packet["execution_rows"]) == 4
    for row in packet["execution_rows"]:
        assert row["Symbol"] == "GORO" and row["Market"] == "A"
        assert row["Total Volume"] == totals[row["Date"]]
        if check_raw:
            table = pd.read_csv(ROOT / sources[row["source_id"]]["raw_path"], sep="|", dtype=str)
            match = table[table.Date.eq(row["Date"]) & table.Symbol.eq("GORO")]
            assert len(match) == 1
            assert all(match.iloc[0][key] == row[key] for key in table.columns)
    transitions = build.verified_issuer_transitions(PROPOSAL / "verified_issuer_transitions_proposed.csv")
    assert len(transitions) == 1 and transitions.iloc[0].effective_date == "2026-07-17"
    ref = json.loads((PROPOSAL / "security_lifecycle_round3.json").read_text(encoding="utf-8"))
    baseline = json.loads((ROOT / "data/raw/continuation/2026-11-14-round3-root/baseline/security_lifecycle.json")
                          .read_text(encoding="utf-8"))
    assert ref["events"][:len(baseline["events"])] == baseline["events"]
    assert ref["episodes"][:len(baseline["episodes"])] == baseline["episodes"]
    assert ref["symbol_gaps"] == baseline["symbol_gaps"]
    assert all(ref["sources"][key] == value for key, value in baseline["sources"].items())
    assert all(ref["security_lines"][key] == value for key, value in baseline["security_lines"].items())
    security.validate_reference(ref)
    events, episodes = security.tables(ref)
    assert (len(events), len(episodes), len(ref["security_lines"])) == (20, 11, 7)
    conversion = next(row for row in ref["events"] if row["event_id"] == "GORO-old-public-equity-conversion-20260717")
    assert conversion["event_type"] == "security_conversion" and conversion["effective_time"] == ""
    for key, source in ref["sources"].items():
        if key == "goro_nyse_corpax_20260720" or key.startswith("goro_nyse_amex_volume_"):
            assert source["published_date"] == ""
    expected = {"2026-07-16": "documented_episode", "2026-07-17": "transition_day",
                "2026-07-18": "unknown", "2026-07-19": "unknown", "2026-07-20": "transition_day",
                "2026-07-21": "documented_episode", "2026-07-22": "unknown"}
    actual = {day: security.assess_security("GORO", day, reference=ref)["status"] for day in expected}
    assert actual == expected
    assert security.assess_security("GORO", "2026-07-16", reference=ref)["cik"] == "1160791"
    assert security.assess_security("GORO", "2026-07-21", reference=ref)["cik"] == "1515964"
    # Source update/execution clocks do not become historical availability.
    assert security.assess_security("GORO", "2026-07-21", reference=ref, as_known_on="2026-07-21")["status"] == "unknown"
    return {"status": "validated", "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
            "raw_hashes_checked": check_raw, "source_records": 27, "new_cached_bytes": packet["new_cached_bytes"],
            "named_exchange_actions": 2, "execution_days": 4, "proposed_events": len(events),
            "proposed_episodes": len(episodes), "proposed_local_lines": 7,
            "security_api_probes": actual, "historical_availability_abstention": True,
            "training_eligible": False, "independent_holdout_eligible": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-raw", action="store_true")
    arguments = parser.parse_args()
    report = validate(check_raw=not arguments.skip_raw)
    (PROPOSAL / "validation.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
