from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from ticker_afterlife import ml, research_lexical
from ticker_afterlife import research_audit_priority_v3 as review


def frozen_models():
    raw_names, lexical_names = ml.feature_names("raw_v2"), research_lexical.feature_names()
    def params(names):
        return dict(features=names, mean=[0.] * len(names), scale=[1.] * len(names),
                    coef=[0.] * len(names), intercept=0., threshold=.5)
    return ({**params(raw_names), "schema_version": 2, "feature_set": "raw_v2"},
            {**params(lexical_names), "schema_version": 1, "feature_set": "lexical_v3"})


def catalog():
    aliases = pd.DataFrame([dict(cik=str(i), name=n, role="current", evidence=f"SEC/{i}", source_family="SEC")
                            for i, n in [(1, "Alpha Manufacturing Inc"), (2, "Alpha Energy Corp"), (3, "Other Holdings Inc")]])
    claims = pd.DataFrame([dict(ticker="ALPH", cik="1", start="2019-01-01", end="2021-01-01", dates=["2019-01-01", "2021-01-01"],
                               clock="snapshot_points", source_family="SEC", evidence="SEC/points")])
    return review.Catalog(aliases, claims, *frozen_models())


def query(**changes):
    return {"ticker": "ALPH", "name": "ALPHA MANUFACTURING INC.", "date": "2020-01-01", **changes}


def frame(n=25, unassigned=0):
    data = pd.DataFrame(dict(query_hash=[f"q{i:03}" for i in range(n)], group=[f"g{i}" for i in range(n)],
                             assigned=[i >= unassigned for i in range(n)], source_error=[pd.NA if i < unassigned else int(i % 3 == 0) for i in range(n)],
                             reference_in_candidates=[True] * n, features=[[0.] * len(review.FEATURES) for _ in range(n)]))
    data["source_error"] = data.source_error.astype("Int64")
    return data


def test_native_reference_never_changes_link_or_risk_features():
    c = catalog()
    a = c.link(query(reference_cik="1", source_error=0))
    b = c.link(query(reference_cik="999", source_error=1))
    assert a == b
    assert a["proposed_cik"] == "1"


def test_linker_uses_full_name_equality_without_oracle_injection():
    c = catalog()
    result = c.link(query(name="ALPHA ENERGY CORP", reference_cik="999"))
    assert result["proposed_cik"] == "2"
    assert "999" not in result["candidate_ciks"]


def test_actual_points_do_not_turn_into_continuous_validity():
    result = catalog().link(query())
    assert result["features"][review.FEATURES.index("log_ticker_gap_years")] > 0
    assert result["features"][review.FEATURES.index("soft_reportyear_overlap")] == 0


def test_missing_candidates_stay_unassigned():
    result = catalog().link(query(ticker="ZZZZ", name=""))
    assert not result["assigned"]
    assert result["proposed_cik"] == ""
    assert result["candidate_count"] == 0
    assert len(result["features"]) == len(review.FEATURES)


def test_wrong_publisher_cannot_supply_candidate_evidence():
    c = catalog(); aliases = c.aliases.copy(); aliases.loc[0, "source_family"] = "Massive"
    with pytest.raises(ValueError, match="independent SEC"):
        review.Catalog(aliases, pd.DataFrame(columns=["source_family"]), *frozen_models())


def test_mandatory_unassigned_consume_identical_slots_and_no_error_credit():
    d = frame(30, unassigned=3)
    a = review.queue(d, np.arange(30))
    b = review.queue(d, -np.arange(30))
    assert a.iloc[:3].query_hash.tolist() == b.iloc[:3].query_hash.tolist() == ["q000", "q001", "q002"]
    m = review.metrics(d, np.arange(30))
    assert m["review_budget"] == 20
    assert m["mandatory_review_slots"] == 3
    assert m["assigned_review_slots"] == 17
    assert m["source_mismatches_found"] == int(a.loc[a.assigned, "source_error"].sum())


def test_more_than_budget_unassigned_does_not_manufacture_success():
    d = frame(30, unassigned=22)
    result = review.metrics(d, np.arange(30))
    assert result["mandatory_review_slots"] == 20
    assert result["source_mismatches_found"] == 0
    assert result["assigned_review_slots"] == 0


def test_score_ties_use_hash_not_source_error_labels():
    d = frame().iloc[::-1].reset_index(drop=True)
    a = review.queue(d, np.ones(len(d)))
    d.loc[d.assigned, "source_error"] = 1 - d.loc[d.assigned, "source_error"]
    b = review.queue(d, np.ones(len(d)))
    assert a.query_hash.tolist() == b.query_hash.tolist()
    assert a.query_hash.tolist() == sorted(a.query_hash)


def test_gold_availability_is_not_a_reviewer_input():
    forbidden = ["reference_cik", "source_error", "reference_in_candidates", "collision_risk_score", "reused"]
    assert not set(forbidden) & set(review.FEATURES)
    d = frame(); before = review.matrix(d).copy()
    d["reference_in_candidates"] = False; d["source_error"] = 1
    assert np.array_equal(before, review.matrix(d))


def test_finite_review_options_are_enforced_without_fitting():
    with pytest.raises(ValueError, match="Unregistered"):
        review.fit(frame(), "unplanned_forest")
    with pytest.raises(ValueError, match="Unregistered"):
        review.baseline_scores(frame(), "use_reference_CIK")


def test_portable_tree_evaluation_does_not_require_model_refitting():
    d = frame(2); d.at[0, "features"] = [-1.] + [0.] * (len(review.FEATURES)-1)
    d.at[1, "features"] = [1.] + [0.] * (len(review.FEATURES)-1)
    model = dict(features=review.FEATURES, kind="tree", classes=[0, 1], children_left=[1, -1, -1],
                 children_right=[2, -1, -1], feature=[0, -2, -2], threshold=[0., -2., -2.], value=[[1, 1], [9, 1], [2, 8]])
    assert review.predict(model, d) == pytest.approx([.1, .8])


def test_no_error_population_has_no_invented_average_precision():
    d = frame(); d["source_error"] = 0
    result = review.metrics(d, np.arange(len(d)))
    assert result["source_mismatches_found"] == 0
    assert result["average_precision_assigned"] is None
