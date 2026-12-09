import copy
import json

import pandas as pd
import pytest

from ticker_afterlife import config, security


def test_security_layer_keeps_hertz_issuer_but_splits_cancelled_and_new_equity():
    before = security.assess_security("HTZGQ", "2021-04-01")
    after = security.assess_security("HTZ", "2021-12-01")
    assert before["status"] == after["status"] == "documented_episode"
    assert before["cik"] == after["cik"] == "1657853"
    assert before["security_line_id"] != after["security_line_id"]
    assert before["cusip"] == "42806J106"
    assert after["cusip"] == "42806J700"
    assert before["venue"] == "OTC" and after["venue"] == "NASDAQ"
    assert "local" in before["identifier_basis"]


def test_hertz_old_ticker_gap_is_explicitly_scoped_to_reviewed_issuer():
    result = security.assess_security("HTZ", "2021-04-01")
    assert result["status"] == "documented_symbol_gap"
    assert result["gap_scope"] == "reviewed_issuer_only_not_global_ticker_absence"
    assert result["alternative_episodes"][0]["ticker"] == "HTZGQ"
    assert security.assess_security("HTZ", "2021-04-01", cik="9999999")["status"] == "unknown"


def test_intraday_cancellation_is_never_reduced_to_all_day_trading_or_nontrading():
    result = security.assess_security("HTZGQ", "2021-06-30")
    assert result["status"] == "transition_day"
    deletion = next(e for e in result["events"] if e["event_type"] == "symbol_deletion")
    assert deletion["effective_time"] == "15:52:24"
    assert deletion["effective_timezone"] == "America/New_York"
    assert deletion["published_date"] == "2021-07-01"
    assert deletion["effective_date"] == "2021-06-30"
    cancellation = next(e for e in result["events"] if e["event_type"] == "security_cancellation")
    assert cancellation["effective_time"] == ""


def test_old_hertz_security_does_not_continue_into_reissued_equity():
    assert security.assess_security("HTZGQ", "2021-07-02")["status"] == "unknown"
    new = security.assess_security("HTZZ", "2021-07-02")
    assert new["status"] == "documented_episode"
    assert new["security_line_id"] == "local:1657853-common-issued-20210630"


def test_registration_is_distinct_from_first_trading_day():
    nov8 = security.assess_security("HTZ", "2021-11-08")
    assert nov8["status"] == "transition_day"
    assert {e["event_type"] for e in nov8["events"]} == {"registration"}
    nov9 = security.assess_security("HTZ", "2021-11-09")
    assert nov9["status"] == "transition_day"
    assert any(e["event_type"] == "trading_start" for e in nov9["events"])


def test_review_cutoff_does_not_become_future_delisting_or_continuity_claim():
    assert security.assess_security("HTZ", "2021-12-31")["status"] == "documented_episode"
    assert security.assess_security("HTZ", "2022-01-01")["status"] == "unknown"
    assert security.assess_security("HTZ", "2019-01-01")["status"] == "unknown"
    assert security.assess_security("UNREVIEWED", "2021-12-01")["status"] == "unknown"
    _, episodes = security.tables()
    assert "NOT delisting" in episodes.loc[episodes.episode_id.eq("HTZ-new-Nasdaq-reviewed"), "end_basis"].iloc[0]


def test_google_same_cik_and_ticker_switches_class_and_cusip():
    old = security.assess_security("GOOG", "2014-04-01")
    new = security.assess_security("GOOG", "2014-04-04")
    assert old["cik"] == new["cik"] == "1288776"
    assert old["security_class"] == "class_a_common_stock"
    assert new["security_class"] == "class_c_capital_stock"
    assert old["security_line_id"] != new["security_line_id"]
    assert old["cusip"] == "38259P508" and new["cusip"] == "38259P706"
    carried = security.assess_security("GOOGL", "2014-04-04")
    assert carried["security_line_id"] == old["security_line_id"]


def test_google_transition_day_lists_both_share_classes():
    result = security.assess_security("GOOG", "2014-04-03")
    assert result["status"] == "transition_day"
    assert {e["security_class"] for e in result["events"]} == {"class_a_common_stock", "class_c_capital_stock"}


def test_google_when_issued_line_is_not_regular_common_with_entitlement():
    when = security.assess_security("GOOAV", "2014-04-01")
    regular = security.assess_security("GOOG", "2014-04-01")
    assert when["security_class"] == "class_a_ex_distribution_when_issued"
    assert when["cusip"] == "38259P128"
    assert when["security_line_id"] != regular["security_line_id"]
    assert security.assess_security("GOOAV", "2014-04-03")["status"] == "transition_day"
    assert security.assess_security("GOOAV", "2014-04-04")["status"] == "unknown"


def test_publication_filter_does_not_backdate_finra_notice_or_future_endpoints():
    before = security.security_history("HTZGQ", as_known_on="2021-06-30")
    after = security.security_history("HTZGQ", as_known_on="2021-07-01")
    assert "symbol_deletion" not in set(before.event_type)
    assert "symbol_deletion" in set(after.event_type)
    assert "security_cancellation" not in set(after.event_type)
    assert security.assess_security("HTZGQ", "2021-06-30", as_known_on="2021-06-30")["status"] == "unknown"
    assert security.assess_security("HTZGQ", "2021-06-30", as_known_on="2021-07-01")["status"] == "transition_day"


def test_unknown_first_publication_is_excluded_instead_of_using_report_or_revision_date():
    assert security.security_history("GOOG", as_known_on="2026-11-14").empty
    assert security.assess_security("GOOG", "2014-04-04", as_known_on="2026-11-14")["status"] == "unknown"
    frame = security.security_history("HTZ", as_known_on="2026-11-14")
    assert "registration" not in set(frame.event_type)
    assert not frame.event_id.eq("HTZ-NYSE-delisting-20201110").any()


def test_underlying_hertz_date_is_october30_not_option_root_november2():
    frame = security.security_history("HTZ")
    record = frame.loc[frame.event_id.eq("HTZ-to-HTZGQ-20201030")].iloc[0]
    assert record.effective_date == "2020-10-30"
    assert not frame.ticker.isin(["HTZZ1", "1HTZ", "HTZ1"]).any()


def test_security_history_includes_issuance_and_cancellation_not_only_symbol_sentences():
    frame = security.security_history("HTZ")
    assert len(frame) == 10
    assert {"security_cancellation", "security_issuance"}.issubset(set(frame.event_type))
    # The forthcoming HTZZ -> HTZ relation cannot expand an earlier as-known
    # query to the new security line before the supporting memo is published.
    early = security.security_history("HTZ", as_known_on="2021-07-01")
    assert early.security_line_id.eq("local:1657853-common-before-20210630").all()


@pytest.mark.parametrize("bad", ["2021-2-3", "2021-02-30", "2021-01-01T12:00:00", None, pd.NaT])
def test_noncanonical_dates_are_rejected(bad):
    with pytest.raises(ValueError, match="ISO calendar"):
        security.assess_security("HTZ", bad)


def test_reference_rejects_overlap_within_same_local_security_and_venue():
    ref = security.load_reference()
    duplicate = copy.deepcopy(ref["episodes"][0])
    duplicate["episode_id"] = "overlap"
    ref["episodes"].append(duplicate)
    with pytest.raises(ValueError, match="overlap"):
        security.tables(ref)


def test_reference_rejects_invented_permanent_identifiers_or_unattributed_exact_times():
    ref = security.load_reference()
    ref["security_lines"][next(iter(ref["security_lines"]))]["identifier_basis"] = "permanent_market_identifier"
    with pytest.raises(ValueError, match="permanent"):
        security.validate_reference(ref)
    ref = security.load_reference()
    ref["events"][0]["effective_time"] = "16:00:00"
    with pytest.raises(ValueError, match="intraday"):
        security.validate_reference(ref)


def test_reference_rejects_backdated_episode_availability():
    ref = security.load_reference()
    ref["episodes"][1]["evidence_available_from"] = "2020-10-30"
    with pytest.raises(ValueError, match="availability"):
        security.tables(ref)


def test_release_gate_rejects_forged_source_dates_and_source_hosts():
    events, episodes = security.tables()
    bad = events.copy()
    bad.loc[0, "effective_date"] = "2014-02-30"
    with pytest.raises(ValueError, match="ISO calendar"):
        security.validate_tables(bad, episodes)
    bad = events.copy()
    bad.loc[0, "source_url"] = "https://example.org/pretend-primary"
    with pytest.raises(ValueError, match="source URLs"):
        security.validate_tables(bad, episodes)


def test_release_gate_rejects_conflicting_cik_for_same_local_line():
    events, episodes = security.tables()
    events.loc[0, "cik"] = "9999999"
    with pytest.raises(ValueError, match="conflicting issuer"):
        security.validate_tables(events, episodes)


def test_build_exports_separate_tables_without_writing_identity(tmp_path):
    sentinel = tmp_path / "identity.parquet"
    sentinel.write_bytes(b"existing issuer file must remain intact")
    reference = security.load_reference()
    counts = security.write_tables(tmp_path)
    assert counts["security_events"] == len(reference["events"])
    assert counts["security_episodes"] == len(reference["episodes"])
    assert counts["security_lines"] == len(reference["security_lines"])
    assert sentinel.read_bytes() == b"existing issuer file must remain intact"
    events = pd.read_parquet(tmp_path / "security_events.parquet")
    episodes = pd.read_parquet(tmp_path / "security_episodes.parquet")
    assert set(events.event_id) == {row["event_id"] for row in reference["events"]}
    assert set(episodes.episode_id) == {row["episode_id"] for row in reference["episodes"]}
    security.validate_tables(events, episodes)
    assert security.load_reference(tmp_path / security.REFERENCE_NAME) == security.load_reference()


def test_release_reference_restores_all_security_apis_without_a_checkout_reference(tmp_path, monkeypatch):
    ref = security.load_reference()
    data = tmp_path / "data"
    output = data / "release"
    security.write_tables(output, reference=ref)
    monkeypatch.setattr(config, "DATA", data)
    monkeypatch.setattr(config, "OUT", output)
    assert not (data / "reference").exists()
    assert security.load_reference() == ref
    assert security.assess_security("HTZ", "2021-04-01", cik=1657853)["status"] == "documented_symbol_gap"
    assert not security.security_history("GOOG").empty
    audited = security.audit_security(pd.DataFrame({"ticker": ["GOOG", "GOOG"],
        "date": ["2014-04-01", "2014-04-04"]}))
    assert audited.ta_security_flag.eq("mixed_security_lines").all()


def test_canonical_reference_wins_and_invalid_canonical_never_falls_back(tmp_path, monkeypatch):
    ref = security.load_reference()
    data = tmp_path / "data"
    output = data / "release"
    security.write_tables(output, reference=ref)
    canonical = data / "reference" / security.REFERENCE_NAME
    canonical.parent.mkdir()
    newer = copy.deepcopy(ref)
    newer["coverage_note"] = "newer code-versioned reviewed input"
    canonical.write_text(json.dumps(newer), encoding="utf-8")
    monkeypatch.setattr(config, "DATA", data)
    monkeypatch.setattr(config, "OUT", output)
    assert security.load_reference()["coverage_note"] == newer["coverage_note"]
    newer["reference_role"] = "pretend_independent_benchmark"
    canonical.write_text(json.dumps(newer), encoding="utf-8")
    with pytest.raises(ValueError, match="non-independent"):
        security.load_reference()


def test_release_fallback_rejects_invalid_reference_and_explains_missing_asset(tmp_path, monkeypatch):
    ref = security.load_reference()
    data = tmp_path / "data"
    output = data / "release"
    monkeypatch.setattr(config, "DATA", data)
    monkeypatch.setattr(config, "OUT", output)
    with pytest.raises(FileNotFoundError, match="Restore security_lifecycle.json"):
        security.load_reference()
    output.mkdir(parents=True)
    ref["schema_version"] = 999
    (output / security.REFERENCE_NAME).write_text(json.dumps(ref), encoding="utf-8")
    with pytest.raises(ValueError, match="schema"):
        security.load_reference()


def test_batch_security_audit_catches_same_cik_class_change_and_preserves_original_data():
    data = pd.DataFrame({"symbol": ["GOOG", "GOOG", "GOOG", "HTZ", "UNREVIEWED"],
                         "day": ["2014-04-01", "2014-04-03", "2014-04-04", "2021-04-01", "2021-12-01"],
                         "cik": [1288776] * 3 + [1657853, 999999], "price": [100, 51, 52, 3, 20]},
                        index=[8, 2, 8, 1, 1])
    before = data.copy(deep=True)
    result = security.audit_security(data, ticker_col="symbol", date_col="day", cik_col="cik")
    pd.testing.assert_frame_equal(data, before)
    pd.testing.assert_frame_equal(result[data.columns], before)
    assert list(result.ta_security_flag) == ["mixed_security_lines", "transition_day", "mixed_security_lines",
                                             "symbol_gap", "unknown_security"]
    assert list(result.ta_security_lines_in_series) == [2, 2, 2, 0, 0]
    assert result.iloc[0].ta_security_cik == result.iloc[2].ta_security_cik == "1288776"
    assert result.iloc[0].ta_security_line_id != result.iloc[2].ta_security_line_id


def test_batch_cache_only_evaluates_each_unique_query_once(monkeypatch):
    original, calls = security._assess_prepared, []
    def counted(*args):
        calls.append(args[:3])
        return original(*args)
    monkeypatch.setattr(security, "_assess_prepared", counted)
    frame = pd.DataFrame({"ticker": ["GOOG", "goog", "GOOG", "GOOG"],
                          "date": ["2014-04-01"] * 3 + ["2014-04-04"]})
    result = security.audit_security(frame)
    assert len(calls) == 2
    assert len(result) == 4
    assert result.ta_security_flag.eq("mixed_security_lines").all()


def test_batch_cik_scope_and_unknown_publication_filter_remain_conservative():
    frame = pd.DataFrame({"ticker": ["GOOG", "GOOG"], "date": ["2014-04-04"] * 2,
                          "cik": ["0001288776", "9999999"]})
    result = security.audit_security(frame, cik_col="cik")
    assert list(result.ta_security_flag) == ["ok", "unknown_security"]
    historical = security.audit_security(frame, cik_col="cik", as_known_on="2026-11-14")
    assert historical.ta_security_flag.eq("unknown_security").all()
    assert historical.ta_security_lines_in_series.eq(0).all()


def test_batch_settlement_dates_remain_observations_not_inferred_trading_violations():
    # Official FTD observations can retain predecessor tickers/CUSIPs after a
    # trading-symbol change or cancellation. This audit attaches date context;
    # it must not convert a settlement record into an unlawful-trading claim.
    frame = pd.DataFrame({"ticker": ["HTZ", "HTZGQ", "GOOG", "GOOG"],
                          "date": ["2020-11-02", "2021-07-01", "2014-04-03", "2014-04-04"],
                          "cusip": ["42806J106", "42806J106", "38259P508", "38259P706"],
                          "date_basis": ["settlement_date"] * 4})
    result = security.audit_security(frame)
    pd.testing.assert_frame_equal(result[frame.columns], frame)
    assert list(result.ta_security_flag) == ["symbol_gap", "unknown_security", "transition_day", "ok"]
    assert not result.ta_security_flag.str.contains("illegal|violation|wrong_trade").any()


def test_batch_empty_input_is_supported_and_reserved_columns_are_not_overwritten():
    empty = pd.DataFrame(columns=["ticker", "date"])
    result = security.audit_security(empty)
    assert result.empty and "ta_security_flag" in result
    existing = pd.DataFrame({"ticker": ["HTZ"], "date": ["2021-12-01"], "ta_security_flag": ["original"]})
    with pytest.raises(ValueError, match="already exist"):
        security.audit_security(existing)
    assert existing.ta_security_flag.iloc[0] == "original"


@pytest.mark.parametrize("bad_date", [None, pd.NaT, "not a date"])
def test_batch_rejects_missing_and_invalid_dates(bad_date):
    with pytest.raises(ValueError, match="non-missing"):
        security.audit_security(pd.DataFrame({"ticker": ["HTZ"], "date": [bad_date]}))
