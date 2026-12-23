"""resolve, history and audit on uncertain cases; folds of the name-matching test."""
import os
import json

import pandas as pd
import pytest

from ticker_afterlife import api, ml


def identity():
    return pd.DataFrame([
        {"ticker": "XYZ", "cik": "001", "issuer_id": "1", "issuer_name": "Alpha",
         "valid_from": "2000-01-01", "valid_to": "2010-12-31",
         "valid_from_min": "2000-01-01", "valid_to_max": "2011-12-31", "confidence": 0.9},
        {"ticker": "XYZ", "cik": "002", "issuer_id": "2", "issuer_name": "Beta",
         "valid_from": "2011-01-01", "valid_to": None,
         "valid_from_min": "2010-01-01", "valid_to_max": None, "confidence": 0.9},
    ])


def test_audit_and_resolve_agree_on_overlapping_exact_periods():
    ident = identity()
    ident.loc[1, "valid_from"] = "2010-01-01"
    frame = pd.DataFrame({"ticker": ["XYZ"], "date": ["2010-06-01"]})
    assert api.resolve("XYZ", frame.date[0], ident)["status"] == "uncertain"
    audited = api.audit(frame, identity=ident)
    assert audited.ta_status[0] == "uncertain"
    assert audited.ta_flag[0] == "uncertain_boundary"


def test_mixed_series_preserves_unknown_and_uncertain_row_flags():
    ident = identity()
    ident.loc[1, "valid_from"] = "2012-01-01"
    frame = pd.DataFrame({"ticker": ["XYZ"] * 4,
                          "date": ["2001-01-01", "2020-01-01", "2011-06-01", "1990-01-01"]})
    out = api.audit(frame, identity=ident)
    assert list(out.ta_flag) == ["mixed_issuers", "mixed_issuers", "uncertain_boundary", "unknown"]


def test_custom_identity_normalizes_timestamps_tickers_and_ciks():
    ident = identity().iloc[:1].copy()
    ident["ticker"] = "BRK-B"
    for col in ("valid_from", "valid_to", "valid_from_min", "valid_to_max"):
        ident[col] = pd.to_datetime(ident[col])
    assert api.resolve("BRK/B", "2001-01-01", ident)["cik"] == "1"
    assert len(api.issuer("0001", ident)) == 1


def test_missing_query_dates_are_rejected():
    with pytest.raises(ValueError, match="date"):
        api.resolve("XYZ", None, identity())
    with pytest.raises(ValueError, match="date"):
        api.audit(pd.DataFrame({"ticker": ["XYZ"], "date": [None]}), identity=identity())


def test_missing_tickers_do_not_turn_into_literal_nan_or_none_symbols():
    ident = identity().iloc[:1].copy()
    ident["ticker"] = "NAN"
    out = api.audit(pd.DataFrame({"ticker": [None, float("nan")],
                                  "date": ["2001-01-01"] * 2}), identity=ident)
    assert list(out.ta_status) == ["unknown", "unknown"]


def test_missing_uncertainty_end_does_not_reopen_a_closed_period():
    ident = identity().iloc[:1].copy()
    ident["valid_to_max"] = None
    assert api.resolve("XYZ", "2020-01-01", ident)["status"] == "unknown"


def test_optional_identity_quality_provenance_is_visible_without_changing_status():
    ident = identity().assign(identity_quality_flags="cik_lifetime_heuristic",
                              boundary_basis="observation_span", n_source_families=1,
                              cik_source="name_match", confidence=0.6)
    result = api.resolve("XYZ", "2001-01-01", ident)
    assert result["status"] == "ok" and result["identity_quality_flags"] == "cik_lifetime_heuristic"
    assert result["boundary_basis"] == "observation_span" and result["n_source_families"] == 1
    assert result["cik_source"] == "name_match"
    ident.loc[1, "valid_from"] = "2012-01-01"
    uncertain = api.resolve("XYZ", "2011-06-01", ident)
    assert all(c["identity_quality_flags"] == "cik_lifetime_heuristic" for c in uncertain["candidates"])
    out = api.audit(pd.DataFrame({"ticker": ["XYZ"], "date": ["2001-01-01"]}), identity=ident)
    assert out.ta_quality_flags[0] == "cik_lifetime_heuristic" and out.ta_confidence[0] == 0.6
    assert out.ta_status[0] == "ok"
    assert "identity_quality_flags" not in api.resolve("XYZ", "2001-01-01", identity())


@pytest.mark.parametrize("flags", ["undated_last_ticker", "name_based_cik,undated_last_ticker"])
def test_audit_cannot_treat_an_undated_last_ticker_as_a_safe_identity_join(flags):
    ident = identity().iloc[:1].assign(identity_quality_flags=flags, confidence=0.3)
    frame = pd.DataFrame({"ticker": ["XYZ", "xyz"], "date": ["2001-01-01"] * 2,
                          "cik": ["2", "1"]}, index=[8, 3])
    result = api.resolve("XYZ", frame.date.iloc[0], ident)
    assert result["status"] == "uncertain" and result["reason"] == "undated_last_ticker"
    out = api.audit(frame, cik_col="cik", identity=ident)
    assert out.index.tolist() == [8, 3]
    assert out.ta_status.tolist() == ["uncertain", "uncertain"]
    assert out.ta_flag.tolist() == ["uncertain_boundary", "uncertain_boundary"]
    assert out.ta_cik.isna().all()
    assert out.ta_issuers_in_series.tolist() == [0, 0]


def test_audit_keeps_observed_last_ticker_dates_usable_alongside_an_undated_candidate():
    ident = identity().assign(identity_quality_flags=["undated_last_ticker", "last_ticker_observed_dates"],
                              confidence=0.3)
    frame = pd.DataFrame({"ticker": ["XYZ", "XYZ"], "date": ["2001-01-01", "2020-01-01"]})
    out = api.audit(frame, identity=ident)
    assert out.ta_status.tolist() == ["uncertain", "ok"]
    assert out.ta_flag.tolist() == ["uncertain_boundary", "ok"]
    assert pd.isna(out.ta_cik.iloc[0]) and out.ta_cik.iloc[1] == "2"
    assert [api.resolve("XYZ", day, ident)["status"] for day in frame.date] == out.ta_status.tolist()


def test_resolution_results_serialize_missing_end_dates_as_strict_json_null():
    ident = identity().iloc[1:].assign(identity_quality_flags=None)
    result = api.resolve("XYZ", "2020-01-01", ident)
    assert result["status"] == "ok" and result["valid_to"] is None
    assert result["identity_quality_flags"] is None
    json.dumps(result, allow_nan=False)
    uncertain = api.resolve("XYZ", "2020-01-01", ident.assign(confidence=float("nan")))
    assert uncertain["status"] == "uncertain"
    assert uncertain["candidates"][0]["valid_to"] is None
    assert uncertain["candidates"][0]["confidence"] is None
    json.dumps(uncertain, allow_nan=False)


def test_release_cache_refreshes_and_is_not_mutable_by_callers(tmp_path):
    path = tmp_path / "identity.parquet"
    ident = identity()
    ident.to_parquet(path)
    cached = api.load(str(path))
    cached.loc[0, "issuer_name"] = "accidental mutation"
    assert api.load(str(path)).issuer_name[0] == "Alpha"
    stamp = path.stat().st_mtime_ns
    ident.loc[0, "issuer_name"] = "Updated issuer"
    ident.to_parquet(path)
    os.utime(path, ns=(stamp + 1_000_000, stamp + 1_000_000))
    assert api.load(str(path)).issuer_name[0] == "Updated issuer"


def pair_fixture():
    rows = []
    for a in range(12):
        for b in range(12):
            rows.append({"a": f"Company {a}", "b": f"Company {b}",
                         "label": int(a == b), "kind": "positive" if a == b else "negative",
                         "cik_a": str(a + 1), "cik_b": str(b + 1), "group": str(a + 1)})
    return pd.DataFrame(rows)


def test_cv_excludes_both_name_endpoints_and_reports_omitted_pairs():
    pairs = pair_fixture()
    scored = set()
    for tr, te in ml.issuer_folds(pairs, folds=3):
        train_ciks = set(pairs.iloc[tr].cik_a) | set(pairs.iloc[tr].cik_b)
        test_ciks = set(pairs.iloc[te].cik_a) | set(pairs.iloc[te].cik_b)
        assert train_ciks.isdisjoint(test_ciks)
        scored.update(te)
    assert 0 < len(scored) < len(pairs)
    table, kinds = ml.evaluate(pairs, folds=3, full_pair_coverage=False)
    assert set(table.threshold) == {0.5, ml.MATCH_THRESHOLD}
    assert (table.evaluated_pairs == len(scored)).all()
    assert kinds.n.sum() == len(scored)


def test_legacy_left_only_groups_are_rejected_for_cv():
    with pytest.raises(ValueError, match="cik_a and cik_b"):
        list(ml.issuer_folds(pair_fixture().drop(columns=["cik_b"])))


def test_pair_generation_is_reproducible_and_keeps_both_issuer_ids():
    obs = pd.DataFrame({"ticker": ["ABC", "ABC", "DEF"], "cik": ["1", "2", "3"],
                        "name": ["Alpha Co", "Beta Co", "Alpha Holdings"]})
    names = pd.DataFrame({"cik": ["1", "2", "3"], "name": obs["name"], "from": "", "to": ""})
    a = ml.make_pairs({"2020-01-01": obs}, names, max_per_class=10)
    b = ml.make_pairs({"2020-01-01": obs}, names, max_per_class=10)
    pd.testing.assert_frame_equal(a, b)
    assert {"cik_a", "cik_b"} <= set(a)
    assert (a.loc[a.label == 1, "cik_a"].to_numpy() == a.loc[a.label == 1, "cik_b"].to_numpy()).all()
