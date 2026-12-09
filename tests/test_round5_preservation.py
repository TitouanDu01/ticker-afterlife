import importlib.util
from pathlib import Path

import pandas as pd
import pytest


@pytest.fixture
def verifier():
    path = Path(__file__).resolve().parents[1] / "scripts/validate_round5_release.py"
    spec = importlib.util.spec_from_file_location("round5_preservation", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_preservation_keeps_duplicate_multiplicity(verifier):
    previous = pd.DataFrame({"ticker": ["A", "A"], "published_date": ["1995-01-01"]*2})
    with pytest.raises(ValueError, match="multiplicity"):
        verifier.contains_exact(previous, previous.iloc[:1])
    assert verifier.contains_exact(previous, pd.concat([previous, previous]))["missing_rows"] == 0


def test_preservation_does_not_normalize_factual_dates(verifier):
    previous = pd.DataFrame({"ticker": ["A"], "published_date": ["1995-01-01"]})
    changed = previous.assign(published_date="1995-01-02")
    with pytest.raises(ValueError):
        verifier.contains_exact(previous, changed, numeric_metadata=True)


def test_numeric_metadata_normalization_is_explicit_and_narrow(verifier):
    previous = pd.DataFrame({"ticker": ["A"], "page": [1], "n_observations": [2]})
    represented = pd.DataFrame({"ticker": ["A"], "page": [1.0], "n_observations": [2.0]})
    with pytest.raises(ValueError):
        verifier.contains_exact(previous, represented)
    assert verifier.contains_exact(previous, represented, numeric_metadata=True)["rows"] == 1
