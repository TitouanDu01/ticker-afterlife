"""Synthetic-only checks for the user-facing CSV helper."""
from pathlib import Path
import importlib.util

import pandas as pd
import pytest

from ticker_afterlife import research_contextual as rc

spec = importlib.util.spec_from_file_location("contextual_csv_cli", Path(__file__).resolve().parents[1] / "scripts/audit_company_links.py")
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)


def context():
    alias = pd.DataFrame([{"cik": "1", "name": "Synthetic Alpha", "role": "current", "source_family": "SEC", "evidence": "synthetic/1"}])
    claims = pd.DataFrame(columns=["ticker", "cik", "start", "end", "venue", "clock", "source_family", "evidence", "dates"])
    model = {"features": rc.FEATURES, "mean": [0.]*len(rc.FEATURES), "scale": [1.]*len(rc.FEATURES),
             "coef": [0.]*len(rc.FEATURES), "intercept": 0.}
    return rc.Registry(alias, claims), model, {"accept_none": True}


def test_csv_annotates_real_input_fields_and_preserves_original():
    frame = pd.DataFrame([{"ticker": "ALPH", "date": "2020-01-01", "name": "Synthetic Alpha", "market": "Nasdaq", "price": "12.5"}])
    old = frame.copy()
    result = cli.audit(frame, *context())
    assert result.review_status.tolist() == ["REVIEW"]
    assert result.proposed_cik.tolist() == ["1"]
    assert result.candidate_kind.tolist() == ["registry_name_hypothesis"]
    assert result.price.tolist() == ["12.5"]
    pd.testing.assert_frame_equal(frame, old)


def test_csv_unassigned_is_kept_for_review():
    frame = pd.DataFrame([{"ticker": "ZZZ", "date": "2020-01-01", "name": "QZXQZXQZX", "market": "Nasdaq"}])
    result = cli.audit(frame, *context())
    assert len(result) == 1
    assert result.proposed_cik.iloc[0] == ""
    assert result.review_reason.iloc[0] == "no_independent_candidate"


def test_empty_and_invalid_csv_are_explicit():
    frame = pd.DataFrame(columns=["ticker", "date", "name", "market"])
    assert cli.audit(frame, *context()).empty
    with pytest.raises(ValueError, match="date"):
        cli.audit(pd.DataFrame([{"ticker": "A", "date": "broken", "name": "Alpha", "market": "Nasdaq"}]), *context())
    with pytest.raises(ValueError, match="columns"):
        cli.audit(pd.DataFrame([{"ticker": "A"}]), *context())


def test_input_cik_does_not_affect_proposal():
    frame = pd.DataFrame([{"ticker": "ALPH", "date": "2020-01-01", "name": "Synthetic Alpha", "market": "Nasdaq", "reference_cik": "999"}])
    first = cli.audit(frame, *context())
    frame.reference_cik = "1"
    second = cli.audit(frame, *context())
    assert first.proposed_cik.tolist() == second.proposed_cik.tolist()
    assert first.ranking_score.tolist() == second.ranking_score.tolist()
