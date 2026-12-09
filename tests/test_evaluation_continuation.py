import json

import numpy as np
import pandas as pd
import pytest

from ticker_afterlife import ml


def dense_pairs(n=9):
    return pd.DataFrame([
        {"a": f"Issuer {a} Holdings", "b": f"Issuer {b} Corp", "cik_a": str(a + 1),
         "cik_b": str(b + 1), "label": int(a == b), "kind": "positive" if a == b else "negative"}
        for a in range(n) for b in range(n)
    ])


def test_all_pairs_scored_once_and_both_issuers_unseen():
    pairs = dense_pairs()
    counts = np.zeros(len(pairs), dtype=int)
    splits = list(ml.issuer_pair_folds(pairs, folds=3))
    assert len(splits) == 6
    for train, test in splits:
        train_entities = set(pairs.iloc[train].cik_a) | set(pairs.iloc[train].cik_b)
        test_entities = set(pairs.iloc[test].cik_a) | set(pairs.iloc[test].cik_b)
        assert train_entities.isdisjoint(test_entities)
        assert not set(train) & set(test)
        counts[test] += 1
    assert np.array_equal(counts, np.ones(len(pairs), dtype=int))


def test_full_coverage_preserves_pair_prevalence_and_reports_varying_training_sizes(monkeypatch):
    pairs = dense_pairs()
    # The split invariants and metric population are the subject of this test;
    # avoid training six large boosting models just to verify those properties.
    class SimpleModel:
        def __init__(self, **kwargs):
            pass
        def fit(self, x, y):
            return self
        def predict_proba(self, x):
            positive = np.full(len(x), .6)
            return np.column_stack((1 - positive, positive))
    monkeypatch.setattr(ml, "HistGradientBoostingClassifier", SimpleModel)
    monkeypatch.setattr(ml, "LogisticRegression", SimpleModel)
    table, kinds = ml.evaluate(pairs, folds=3)
    assert table.evaluated_pairs.eq(len(pairs)).all()
    assert table.evaluation_share.eq(1).all()
    assert kinds.n.sum() == len(pairs)
    diagnostics = table.attrs["validation"]
    assert diagnostics["scheme"] == "unordered_issuer_fold_pairs"
    assert diagnostics["all_pairs_scored_once"]
    assert diagnostics["input_positive_share"] == diagnostics["evaluation_positive_share"]
    assert diagnostics["validation_splits"] == 6
    assert len({split["train_pair_share"] for split in diagnostics["splits"]}) > 1
    assert {split["train_issuers"] for split in diagnostics["splits"]} == {3, 6}
    json.dumps(diagnostics)


def test_legacy_selection_is_explicit_and_full_split_is_deterministic():
    pairs = dense_pairs()
    legacy_tested = np.concatenate([te for _, te in ml.issuer_folds(pairs, folds=3)])
    assert len(legacy_tested) < len(pairs)
    assert pairs.iloc[legacy_tested].label.mean() > pairs.label.mean()
    first = list(ml.issuer_pair_folds(pairs, folds=3))
    again = list(ml.issuer_pair_folds(pairs, folds=3))
    assert len(first) == len(again)
    assert all(np.array_equal(a, b) and np.array_equal(c, d)
               for (a, c), (b, d) in zip(first, again))


def test_cik_aliases_cannot_cross_split_boundary():
    pairs = dense_pairs()
    pairs.loc[pairs.cik_a.eq("1"), "cik_a"] = "0000000001"
    pairs.loc[pairs.cik_b.eq("1"), "cik_b"] = "1.0"
    canonical = lambda values: {str(v).removesuffix(".0").lstrip("0") for v in values}
    for train, test in ml.issuer_pair_folds(pairs, folds=3):
        a = canonical(pairs.iloc[train].cik_a) | canonical(pairs.iloc[train].cik_b)
        b = canonical(pairs.iloc[test].cik_a) | canonical(pairs.iloc[test].cik_b)
        assert a.isdisjoint(b)


def test_full_pair_scheme_rejects_impossible_or_unknown_endpoint_splits():
    with pytest.raises(ValueError, match="at least 3"):
        list(ml.issuer_pair_folds(dense_pairs(), folds=2))
    pairs = dense_pairs()
    pairs.loc[0, "cik_a"] = ""
    with pytest.raises(ValueError, match="positive integer"):
        list(ml.issuer_pair_folds(pairs, folds=3))
    pairs.loc[0, "cik_a"] = None
    with pytest.raises(ValueError, match="non-missing"):
        list(ml.issuer_pair_folds(pairs, folds=3))
