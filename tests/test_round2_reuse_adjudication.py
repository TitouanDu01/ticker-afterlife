"""Research safeguards: the inspected cohort is not model validation data."""

import importlib.util
from pathlib import Path


def test_staged_reuse_packet_preserves_scope_dates_and_contrary_evidence():
    root = Path(__file__).resolve().parents[1]
    path = root / "scripts/validate_round2_reuse_adjudication.py"
    spec = importlib.util.spec_from_file_location("validate_reuse_packet", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # Cached raw documents are optional in a source-only checkout. The separate
    # research command additionally verifies every local source byte and excerpt.
    result = module.validate_packet(check_raw=False)
    assert result["posthoc_rows"] == 13
    assert result["unique_legal_pairs"] == 8
    assert result["proposed_legal_transitions"] == 7
    assert result["training_eligible"] is False
    assert result["independent_holdout_eligible"] is False
