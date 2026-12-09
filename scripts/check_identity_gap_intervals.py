"""Replay the deterministic 300-case synthetic issuer-gap interval review.

This checks implementation properties, not the historical truth or completeness
of the curated reference. It does not edit implementation, reference or ML data.
The seed, ranges, three gaps and assertions reproduce the original review probe.
"""

from __future__ import annotations

import argparse
import copy
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import random
import sys

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife import identity_gaps, security

SEED = 101
TRIALS = 300
ORIGIN = date(2016, 1, 1)
CUTOFF = "2026-11-14"
GAPS = [(250, 299), (1000, 1040), (1800, 1830)]


def check_intervals() -> dict:
    reference = security.load_reference()
    synthetic_reference = copy.deepcopy(reference)
    template = reference["symbol_gaps"][0]
    synthetic_reference["symbol_gaps"] = [
        dict(template,
             valid_from=(ORIGIN + timedelta(days=first)).isoformat(),
             valid_through=(ORIGIN + timedelta(days=last)).isoformat())
        for first, last in GAPS
    ]
    base = dict(ticker="HTZ", segment=1, cik="1657853", issuer_id="1657853", issuer_name="Hertz",
                valid_from="2016-06-30", valid_to=None, valid_from_min="2016-06-29", valid_to_max=None,
                is_active=True, confidence=.8, sources="test", identity_quality_flags="",
                boundary_basis="observation_bounds")
    rng = random.Random(SEED)
    generated_bounds = []
    for _ in range(TRIALS):
        lo = rng.randrange(0, 2400)
        hi = rng.randrange(lo, 2600)
        lo_min = rng.randrange(0, lo + 1)
        hi_max = rng.randrange(hi, 2800)
        generated_bounds.append([lo_min, lo, hi, hi_max])
        row = dict(base,
                   valid_from=(ORIGIN + timedelta(days=lo)).isoformat(),
                   valid_to=(ORIGIN + timedelta(days=hi)).isoformat(),
                   valid_from_min=(ORIGIN + timedelta(days=lo_min)).isoformat(),
                   valid_to_max=(ORIGIN + timedelta(days=hi_max)).isoformat(), is_active=False)
        original = pd.DataFrame([row])
        snapshot = original.copy(deep=True)
        reference_snapshot = copy.deepcopy(synthetic_reference)
        result = identity_gaps.apply_symbol_gaps(original, synthetic_reference, as_of=CUTOFF)
        pd.testing.assert_frame_equal(original, snapshot)
        assert synthetic_reference == reference_snapshot
        again = identity_gaps.apply_symbol_gaps(result, synthetic_reference, as_of=CUTOFF)
        pd.testing.assert_frame_equal(result, again)
        assert not result.duplicated(["ticker", "segment"]).any()
        for record in result.to_dict("records"):
            first = (date.fromisoformat(record["valid_from"]) - ORIGIN).days
            last = (date.fromisoformat(record["valid_to"]) - ORIGIN).days
            earliest = (date.fromisoformat(record["valid_from_min"]) - ORIGIN).days
            latest = (date.fromisoformat(record["valid_to_max"]) - ORIGIN).days
            assert lo <= first <= last <= hi
            assert lo_min <= earliest <= first
            assert last <= latest <= hi_max
            assert all(latest < gap_first or earliest > gap_last for gap_first, gap_last in GAPS)
    return {
        "status": "passed", "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
        "role": "synthetic_implementation_review_not_historical_validation",
        "script": "scripts/check_identity_gap_intervals.py",
        "trials": TRIALS, "random_seed": SEED, "origin": ORIGIN.isoformat(), "cutoff": CUTOFF,
        "gap_day_offsets_inclusive": GAPS,
        "sampling_ranges": {"lo": "randrange(0, 2400)", "hi": "randrange(lo, 2600)",
                            "lo_min": "randrange(0, lo + 1)", "hi_max": "randrange(hi, 2800)"},
        "generated_bounds_sha256": hashlib.sha256(json.dumps(generated_bounds).encode()).hexdigest(),
        "properties": {"exact_bounds_inside_original_exact_period": True,
                       "possible_bounds_inside_original_possible_window": True,
                       "exact_and_possible_spans_exclude_all_gaps": True,
                       "unique_ticker_segment_keys": True, "idempotent_reapplication": True,
                       "identity_input_unchanged": True, "reference_input_unchanged": True},
        "environment": {"python": sys.version.split()[0], "pandas": pd.__version__},
        "implementation_sha256": hashlib.sha256(Path(identity_gaps.__file__).read_bytes()).hexdigest(),
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "limitations": ["Synthetic finite periods and three disjoint gaps; this is not external historical validation.",
                        "Subset and exclusion assertions do not establish complete preservation of every possible ownership date.",
                        "This standalone probe does not expand the regression test suite or alter project data inputs."],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        default=ROOT / "data/validation/identity_gap_interval_probe_20261114.json")
    arguments = parser.parse_args()
    report = check_intervals()
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
