from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from ticker_afterlife import research_contextual_v2 as v2


def registry(extra=()):
    names = [("1", "Alpha Holdings Inc"), ("2", "Alpha Mining Corp"),
             ("3", "Alpha Holdings Series B Inc"), *extra]
    aliases = pd.DataFrame([dict(cik=c, name=n, role="current", source_family="SEC", evidence="SEC/"+c)
                            for c, n in names])
    claims = pd.DataFrame([dict(ticker="ALPH", cik="1", start="2024-01-01", end="2024-01-01",
                               dates=["2024-01-01"], venue="XASE", clock="snapshot_points",
                               source_family="SEC", evidence="SEC/snapshot")])
    return v2.Registry(aliases, claims)


def query(**kw):
    return dict(query_id="q", group="g", split="test", ticker="ALPH", date="2020-04-01",
                name="ALPHA HOLDINGS, INC.", market="XASE", reference_cik="1", **kw)


def pairs(reg, q):
    rows = [dict(query_id=q["query_id"], group=q["group"], split=q["split"], candidate_group=c,
                 label=int(c == q["reference_cik"]), **reg.evidence_features(q, c))
            for c in reg.candidates(q, 10)]
    return v2.add_null_rows(pd.DataFrame([q]), pd.DataFrame(rows))


def test_full_name_preserves_legal_and_class_information():
    assert v2.full_name("Alpha Holdings, Inc.") == "ALPHA HOLDINGS INC"
    assert v2.full_name("Alpha Series A Inc") != v2.full_name("Alpha Series B Inc")
    assert v2.full_name("Alpha 12 Corp") != v2.full_name("Alpha 13 Corp")


def test_no_publisher_labels_in_blocking_or_features():
    reg = registry()
    q = query()
    changed = {**q, "reference_cik": "999", "label": 1}
    assert reg.candidates(q, 10) == reg.candidates(changed, 10)
    assert reg.evidence_features(q, "1") == reg.evidence_features(changed, "1")


def test_duplicate_aliases_cannot_starve_distinct_issuer_retrieval():
    many = [("1", "Alpha Holdings Inc " + str(i)) for i in range(120)]
    many += [(str(10+i), "Alpha Holdings Corp " + str(i)) for i in range(12)]
    reg = registry(many)
    assert len(reg._distinct("ALPHA HOLDINGS INC", reg._full, 10)) == 10


def test_exact_full_name_dominates_short_partial_name():
    q, reg = query(), registry()
    pp = pairs(reg, q)
    scores = v2.rule_scores(pp, "normalized_full")
    row = v2.rank(pd.DataFrame([q]), pp, scores).iloc[0]
    assert row.proposed_cik == "1"
    assert row.top1_agreement


def test_null_features_never_depend_on_reference_label():
    q, reg = query(), registry()
    pp = pairs(reg, q)
    changed = {**q, "reference_cik": "999"}
    other = pairs(reg, changed)
    assert pp.loc[pp.null_candidate, "features"].iloc[0] == other.loc[other.null_candidate, "features"].iloc[0]
    assert pp.loc[pp.null_candidate, "label"].iloc[0] == 0
    assert other.loc[other.null_candidate, "label"].iloc[0] == 1


def test_null_win_is_abstention_and_never_identity_correct():
    q, reg = query(), registry()
    pp = pairs(reg, q)
    scores = np.where(pp.null_candidate, .99, .5)
    ranked = v2.rank(pd.DataFrame([q]), pp, scores)
    result = v2.metrics(ranked, {"accept_none": True})
    assert result["correct_issuer_assignments"] == 0
    assert result["top1_source_agreement"] == 0
    assert result["unassigned"] == 1
    assert result["rejected_reference_available"] == 1
    assert ranked.proposed_cik.iloc[0] == ""


def test_unknown_rejection_is_separate_from_identity_count():
    q, reg = query(), registry()
    q["reference_cik"] = "999"
    pp = pairs(reg, q)
    ranked = v2.rank(pd.DataFrame([q]), pp, np.where(pp.null_candidate, .99, .5))
    result = v2.metrics(ranked, {"accept_none": True})
    assert result["correct_unknown_abstentions"] == 1
    assert result["correct_issuer_assignments"] == 0
    assert result["candidate_coverage"] == 0


def test_no_reference_candidate_injection():
    q, reg = query(), registry()
    q.update(ticker="ZZZZ", reference_cik="987654321")
    assert q["reference_cik"] not in reg.candidates(q, 30)


def test_empty_name_does_not_retrieve_every_empty_normalization():
    q, reg = query(), registry()
    q.update(ticker="ZZZZ", name="")
    assert reg.candidates(q, 10) == []


def test_finite_option_registry_is_enforced():
    with pytest.raises(ValueError, match="Unregistered"):
        registry().candidates(query(), 20)
    with pytest.raises(ValueError, match="Unregistered"):
        v2.fit(pd.DataFrame(), 5)


def test_source_rejection_remains_independent_catalogue_guard():
    reg = registry()
    aliases = reg.aliases.copy()
    aliases.loc[0, "source_family"] = "Massive"
    with pytest.raises(ValueError):
        v2.Registry(aliases, reg.claims)


def test_null_cannot_be_autoaccepted():
    q, reg = query(), registry()
    pp = pairs(reg, q)
    ranked = v2.rank(pd.DataFrame([q]), pp, np.where(pp.null_candidate, .999, .99))
    policy = {"accept_none": False, "min_score": 0., "min_margin": 0.}
    assert not v2.accepted_mask(ranked, policy).any()
