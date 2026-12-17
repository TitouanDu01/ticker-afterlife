import numpy as np
import pandas as pd
import pytest

from ticker_afterlife import ml, selective


def predictions():
    return pd.DataFrame({"label": [1, 0, 1, 0], "kind": ["positive", "random", "positive", "hard_same_ticker"],
                         "pair_position": [0, 1, 2, 3], "validation_split": [1, 2, 1, 3],
                         "p_logistic": [.9, .1, .55, .95], "p_boosting": [.8, .2, .45, .99]})


def test_selective_error_includes_confident_errors_and_zero_coverage_is_undefined():
    curves = selective.risk_coverage(predictions(), margins=(0, .4, .49))
    overall = curves[(curves.kind == "all") & (curves.model == "logistic")].set_index("margin")
    assert overall.loc[0, "coverage"] == 1
    assert overall.loc[0, "accepted_error"] == .25
    assert overall.loc[.4, "accepted_pairs"] == 3
    assert overall.loc[.4, "errors"] == 1
    assert overall.loc[.4, "accepted_error"] == pytest.approx(1 / 3)
    assert overall.loc[.4, "positive_coverage"] == .5
    assert overall.loc[.4, "negative_coverage"] == 1
    assert overall.loc[.49, "accepted_pairs"] == 0
    assert np.isnan(overall.loc[.49, "accepted_error"])
    # Reducing coverage need not reduce error when confidently wrong.
    assert overall.loc[.4, "accepted_error"] > overall.loc[0, "accepted_error"]
    hard = curves[(curves.kind == "hard_same_ticker") & (curves.model == "logistic")]
    assert hard.positive_coverage.isna().all()


def test_review_priority_does_not_use_labels():
    original = predictions()
    queue = selective.review_queue(original)
    altered = original.assign(label=1 - original.label)
    again = selective.review_queue(altered)
    assert queue.pair_position.tolist() == again.pair_position.tolist()
    assert queue.iloc[0].kind == "hard_same_ticker"
    assert queue.iloc[1].model_disagreement
    pd.testing.assert_frame_equal(original, predictions())


@pytest.mark.parametrize("change,match", [
    ({"p_logistic": [np.nan, .1, .2, .3]}, "finite"),
    ({"p_boosting": [1.1, .1, .2, .3]}, "finite"),
    ({"pair_position": [0, 0, 2, 3]}, "exactly once"),
    ({"validation_split": [-1, 1, 1, 1]}, "held-out"),
])
def test_rejects_scores_without_valid_heldout_provenance(change, match):
    with pytest.raises(ValueError, match=match):
        selective.risk_coverage(predictions().assign(**change))


def test_fixed_margins_are_required():
    for margins in ((.5,), (-.1,), (.1, .1), (float("nan"),)):
        with pytest.raises(ValueError, match="distinct finite"):
            selective.risk_coverage(predictions(), margins=margins)


def test_oof_predictions_preserve_full_pair_positions_and_split_assignment(monkeypatch):
    pairs = pd.DataFrame([
        {"a": f"Company {a}", "b": f"Company {b}", "cik_a": str(a + 1), "cik_b": str(b + 1),
         "label": int(a == b), "kind": "positive" if a == b else "negative"}
        for a in range(9) for b in range(9)
    ], index=range(100, 181))

    class ConstantModel:
        def __init__(self, **kwargs):
            pass
        def fit(self, x, y):
            return self
        def predict_proba(self, x):
            return np.tile([.4, .6], (len(x), 1))

    monkeypatch.setattr(ml, "LogisticRegression", ConstantModel)
    monkeypatch.setattr(ml, "HistGradientBoostingClassifier", ConstantModel)
    table, _ = ml.evaluate(pairs, folds=3)
    heldout = table.attrs["predictions"]
    assert heldout.pair_position.tolist() == list(range(81))
    for number, (_, test) in enumerate(ml.issuer_pair_folds(pairs, folds=3), 1):
        assert heldout.iloc[test].validation_split.eq(number).all()
    assert heldout.label.tolist() == pairs.label.tolist()
    assert selective.risk_coverage(heldout).query("kind == 'all'").pairs.eq(81).all()
