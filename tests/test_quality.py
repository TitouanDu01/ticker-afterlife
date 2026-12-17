import copy
import json

import pandas as pd
import pytest

from ticker_afterlife import quality


def release():
    return {
        "identity": pd.DataFrame([{"ticker": "ABC", "segment": 1, "issuer_id": "123", "cik": "123",
            "valid_from": "2020-01-01", "valid_to": None, "valid_from_min": "2019-12-01", "valid_to_max": None,
            "is_active": True, "sources": "sec_daily,nasdaq_daily", "n_sources": 2, "confidence": .8}]),
        "tickers": pd.DataFrame([{"ticker": "ABC", "n_segments": 1, "n_issuers": 1, "is_active": True}]),
        "events": pd.DataFrame([{"date": "2020-01-01", "event_type": "listing", "source": "test",
                                  "old_ticker": "", "new_ticker": "ABC"}]),
        "historical_evidence": pd.DataFrame([{"ticker": "ABC", "source": "test", "first_date": "", "last_date": ""}]),
    }


def codes(report):
    return {issue["code"] for issue in report["issues"]}


def test_valid_release_passes_with_undated_evidence_warning():
    tables = release()
    untouched = copy.deepcopy(tables)
    report = quality.audit_tables(tables, as_of="2026-11-12")
    assert report["passed"]
    assert codes(report) == {"undated_evidence"}
    assert report["identity_coverage"][-1]["tickers"] == 1
    for name in tables:
        pd.testing.assert_frame_equal(tables[name], untouched[name])
    json.dumps(report)


def test_prospective_source_chronology_is_visible_without_rewriting_printed_dates():
    tables = release()
    base = tables["historical_evidence"].iloc[0].to_dict()
    tables["historical_evidence"] = pd.DataFrame([
        base | {"claim_type": "prospective_nms_designation_claim", "published_date": "1987-12-30", "announced_effective_date": "1987-12-01"},
        base | {"claim_type": "reported_nms_designation_claim", "published_date": "1987-12-30", "announced_effective_date": "1987-12-01"},
        base | {"claim_type": "prospective_nms_designation_claim", "published_date": "1987-12-01", "announced_effective_date": "1987-12-30"},
    ])
    original = tables["historical_evidence"].copy(deep=True)
    report = quality.audit_tables(tables)
    assert report["passed"]
    flagged = [x for x in report["issues"] if x["code"] == "prospective_action_before_asserted_publication"]
    assert len(flagged) == 1 and flagged[0]["count"] == 1
    assert flagged[0]["examples"][0]["announced_effective_date"] == "1987-12-01"
    pd.testing.assert_frame_equal(original, tables["historical_evidence"])


def test_quarantined_numeric_action_dates_warn_without_invalidating_publication_evidence():
    tables = release()
    tables["historical_evidence"] = pd.DataFrame([
        {"ticker": f"T{letter}", "source": "nasd_nms_notice", "document_id": "nasd_96-21",
         "published_date": "1996-03-01", "first_date": "1996-03-01", "last_date": "1996-03-01",
         "date_quality": "valid", "effective_date_basis": "quarantined_numeric_date_order",
         "announced_effective_date": action}
        for letter, action in zip("ABCDEFG", ["", None, pd.NA, "", "", "", ""])
    ])
    original = tables["historical_evidence"].copy(deep=True)
    report = quality.audit_tables(tables)
    assert report["passed"] and report["errors"] == 0
    assert codes(report) == {"quarantined_numeric_action_dates"}
    flagged = report["issues"][0]
    assert flagged["severity"] == "warning" and flagged["count"] == 7
    assert len(flagged["examples"]) == 5
    assert flagged["examples"][0]["ticker"] == "TA"
    assert flagged["examples"][0]["document_id"] == "nasd_96-21"
    assert all(row["published_date"] == "1996-03-01" for row in flagged["examples"])
    pd.testing.assert_frame_equal(original, tables["historical_evidence"])


@pytest.mark.parametrize("action", ["1996-02-07", "7/2/96", "unverified guess"])
def test_filling_a_quarantined_action_date_is_an_error_but_unflagged_dates_are_untouched(action):
    tables = release()
    base = {"ticker": "ABC", "source": "nasd_nms_notice", "document_id": "nasd_96-21",
            "published_date": "1996-03-01", "first_date": "1996-03-01", "last_date": "1996-03-01",
            "announced_effective_date": action}
    tables["historical_evidence"] = pd.DataFrame([
        base | {"effective_date_basis": "quarantined_numeric_date_order"},
        base | {"document_id": "other_notice", "effective_date_basis": "explicit_row_entry_date"},
    ])
    original = tables["historical_evidence"].copy(deep=True)
    report = quality.audit_tables(tables)
    assert not report["passed"] and report["errors"] == 1
    violation = next(issue for issue in report["issues"] if issue["code"] == "quarantined_action_date_present")
    assert violation["severity"] == "error" and violation["count"] == 1
    assert violation["examples"][0]["announced_effective_date"] == action
    assert violation["examples"][0]["document_id"] == "nasd_96-21"
    assert next(issue for issue in report["issues"] if issue["code"] == "quarantined_numeric_action_dates")["count"] == 1
    pd.testing.assert_frame_equal(original, tables["historical_evidence"])


def test_heuristic_periods_are_visible_and_cannot_be_overconfident():
    tables = release()
    tables["identity"]["identity_quality_flags"] = "cik_lifetime_heuristic"
    tables["identity"]["n_source_families"] = 2
    report = quality.audit_tables(tables)
    assert "filing_coverage_heuristic" in codes(report)
    assert "heuristic_overconfidence" in codes(report)
    assert not report["passed"]
    tables["identity"]["confidence"] = .60
    assert quality.audit_tables(tables)["passed"]


def test_undated_identity_periods_are_visible_and_confidence_capped():
    tables = release()
    tables["identity"]["identity_quality_flags"] = "undated_last_ticker,other_flag"
    report = quality.audit_tables(tables)
    assert not report["passed"]
    assert {"undated_identity_period", "undated_identity_overconfidence"} <= codes(report)
    tables["identity"]["confidence"] = .30
    assert quality.audit_tables(tables)["passed"]


def test_dates_require_exact_calendar_dates_and_nullable_end_is_allowed():
    assert quality.is_iso_date("2024-02-29")
    for value in ["2023-02-29", "2020-1-01", "http://www", "2020-01-01T00:00:00", " 2020-01-01", "", None]:
        assert not quality.is_iso_date(value)
    tables = release()
    tables["events"].loc[0, "date"] = "http://www"
    report = quality.audit_tables(tables)
    assert not report["passed"]
    assert "invalid_date" in codes(report)


def test_identity_invariants_and_final_summary_counts_are_checked():
    tables = release()
    tables["identity"].loc[0, "issuer_id"] = "NAME:ABC"
    tables["identity"].loc[0, "confidence"] = 1.1
    tables["identity"].loc[0, "n_sources"] = 3
    tables["identity"].loc[0, "valid_from_min"] = "2021-01-01"
    tables["tickers"].loc[0, "n_segments"] = 5
    report = quality.audit_tables(tables)
    assert not report["passed"]
    assert {"cik_issuer_mismatch", "invalid_confidence", "source_count_mismatch", "date_order", "summary_count_mismatch"} <= codes(report)


def test_overlapping_different_issuers_warn_without_pretending_resolution():
    tables = release()
    second = tables["identity"].iloc[0].copy()
    second["segment"], second["cik"], second["issuer_id"] = 2, "456", "456"
    tables["identity"] = pd.concat([tables["identity"], second.to_frame().T], ignore_index=True)
    tables["tickers"].loc[0, ["n_segments", "n_issuers"]] = [2, 2]
    report = quality.audit_tables(tables)
    assert report["passed"]
    assert "overlapping_issuers" in codes(report)


def test_missing_tables_are_errors_and_report_writes(tmp_path):
    report = quality.audit_tables({})
    assert not report["passed"] and report["errors"] == 4
    quality.write_report(report, tmp_path / "quality.json", tmp_path / "quality.md")
    assert json.loads((tmp_path / "quality.json").read_text())["passed"] is False
    assert "**FAIL**" in (tmp_path / "quality.md").read_text()


def test_optional_security_layer_is_audited_and_bad_bounds_fail_release():
    from ticker_afterlife import security
    tables = release()
    tables["security_events"], tables["security_episodes"] = security.tables()
    assert quality.audit_tables(tables)["passed"]
    tables["security_episodes"].loc[0, "valid_from"] = "2099-01-01"
    report = quality.audit_tables(tables)
    assert not report["passed"]
    assert "invalid_security_layer" in codes(report)


def test_partial_security_layer_cannot_silently_pass_release_gate():
    tables = release()
    tables["security_events"] = pd.DataFrame()
    report = quality.audit_tables(tables)
    assert not report["passed"]
    assert "incomplete_security_layer" in codes(report)


def test_evidence_bad_dates_do_not_escape_with_undated_evidence():
    tables = release()
    tables["historical_evidence"].loc[0, "last_date"] = "2020-13-01"
    report = quality.audit_tables(tables)
    assert not report["passed"] and "invalid_date" in codes(report)


def gap_table(**changes):
    row = {"ticker": "ABC", "cik": "123", "valid_from": "2019-01-01", "valid_through": "2019-01-31",
           "scope": "reviewed_issuer_only_not_global_ticker_absence",
           "source_urls": json.dumps(["https://www.sec.gov/Archives/edgar/data/123/notice.htm"]),
           "note": "A documented full-calendar gap for this issuer only.", "reviewed_on": "2026-11-14"}
    row.update(changes)
    return pd.DataFrame([row])


def test_optional_symbol_gap_table_is_independent_and_does_not_mutate_inputs():
    tables = release()
    tables["symbol_gap_exclusions"] = gap_table()
    untouched = copy.deepcopy(tables)
    report = quality.audit_tables(tables)
    assert report["passed"]
    assert "incomplete_security_layer" not in codes(report)
    assert report["counts"]["symbol_gap_exclusions"] == 1
    for name in tables:
        pd.testing.assert_frame_equal(tables[name], untouched[name])


def test_empty_optional_symbol_gap_table_with_schema_is_valid():
    tables = release()
    tables["symbol_gap_exclusions"] = gap_table().iloc[:0]
    assert quality.audit_tables(tables)["passed"]


def test_schema_valid_empty_release_passes_without_arrow_mask_type_errors():
    tables = {name: frame.iloc[:0].copy() for name, frame in release().items()}
    tables["symbol_gap_exclusions"] = gap_table().iloc[:0]
    snapshot = copy.deepcopy(tables)
    report = quality.audit_tables(tables)
    assert report["passed"]
    assert report["errors"] == report["warnings"] == 0
    assert report["identity_coverage"] == []
    assert not any(report["counts"].values())
    for name, frame in tables.items():
        pd.testing.assert_frame_equal(frame, snapshot[name])


def test_symbol_gap_missing_columns_is_an_audit_error():
    tables = release()
    tables["symbol_gap_exclusions"] = gap_table().drop(columns=["source_urls", "note"])
    report = quality.audit_tables(tables)
    assert not report["passed"]
    issue = next(i for i in report["issues"] if i["code"] == "missing_columns")
    assert issue["table"] == "symbol_gap_exclusions"
    assert issue["examples"] == ["note", "source_urls"]


@pytest.mark.parametrize("changes,expected_code", [
    ({"ticker": "abc"}, "noncanonical_ticker"),
    ({"ticker": " ABC "}, "noncanonical_ticker"),
    ({"ticker": ""}, "noncanonical_ticker"),
    ({"cik": ""}, "invalid_cik"),
    ({"cik": "12A"}, "invalid_cik"),
    ({"cik": "0"}, "invalid_cik"),
    ({"cik": "000123"}, "invalid_cik"),
    ({"valid_from": "2019-02-30"}, "invalid_date"),
    ({"valid_from": ""}, "missing_date"),
    ({"valid_from": "2019-02-01"}, "date_order"),
    ({"reviewed_on": "2019-01-15"}, "date_order"),
    ({"scope": "global_ticker_absence"}, "invalid_symbol_gap_scope"),
    ({"source_urls": "[]"}, "invalid_symbol_gap_sources"),
    ({"source_urls": "not JSON"}, "invalid_symbol_gap_sources"),
    ({"source_urls": '"https://www.sec.gov/notice.htm"'}, "invalid_symbol_gap_sources"),
    ({"source_urls": '["https://example.com/notice"]'}, "invalid_symbol_gap_sources"),
    ({"source_urls": '["http://www.sec.gov/notice"]'}, "invalid_symbol_gap_sources"),
    ({"source_urls": '["https://www.sec.gov/notice", null]'}, "invalid_symbol_gap_sources"),
    ({"source_urls": '["https://["]'}, "invalid_symbol_gap_sources"),
])
def test_invalid_symbol_gap_facts_fail_closed(changes, expected_code):
    tables = release()
    tables["symbol_gap_exclusions"] = gap_table(**changes)
    report = quality.audit_tables(tables)
    assert not report["passed"]
    assert expected_code in codes(report)


def test_documented_gap_crossing_exact_identity_is_an_error_counted_once():
    tables = release()
    tables["symbol_gap_exclusions"] = gap_table(valid_from="2020-02-01", valid_through="2020-02-29")
    report = quality.audit_tables(tables)
    assert not report["passed"]
    issue = next(i for i in report["issues"] if i["code"] == "documented_symbol_gap_overlap")
    assert issue["count"] == 1  # Both exact and possible spans cross the same gap.
    assert issue["examples"][0]["overlap_basis"] == ["exact", "possible"]


def test_gap_exclusions_are_exactly_scoped_to_both_ticker_and_cik():
    tables = release()
    tables["symbol_gap_exclusions"] = pd.concat([
        gap_table(cik="456", valid_from="2020-02-01", valid_through="2020-02-29"),
        gap_table(ticker="DEF", valid_from="2020-02-01", valid_through="2020-02-29"),
    ], ignore_index=True)
    assert quality.audit_tables(tables)["passed"]


def test_gap_crossing_only_earliest_possible_start_is_an_error():
    tables = release()
    tables["symbol_gap_exclusions"] = gap_table(valid_from="2019-12-15", valid_through="2019-12-20")
    report = quality.audit_tables(tables)
    assert not report["passed"]
    issue = next(i for i in report["issues"] if i["code"] == "documented_symbol_gap_overlap")
    assert issue["examples"][0]["overlap_basis"] == ["possible"]


def test_gap_crossing_only_latest_possible_end_is_an_error():
    tables = release()
    tables["identity"].loc[0, ["valid_to", "valid_to_max", "is_active"]] = ["2020-02-01", "2020-03-01", False]
    tables["tickers"].loc[0, "is_active"] = False
    tables["symbol_gap_exclusions"] = gap_table(valid_from="2020-02-15", valid_through="2020-02-20")
    report = quality.audit_tables(tables)
    assert not report["passed"]
    issue = next(i for i in report["issues"] if i["code"] == "documented_symbol_gap_overlap")
    assert issue["examples"][0]["overlap_basis"] == ["possible"]


def test_gap_boundaries_are_inclusive_and_absent_uncertainty_columns_fall_back():
    tables = release()
    tables["identity"] = tables["identity"].drop(columns=["valid_from_min", "valid_to_max"])
    tables["symbol_gap_exclusions"] = gap_table(valid_from="2019-12-31", valid_through="2020-01-01")
    report = quality.audit_tables(tables)
    assert "documented_symbol_gap_overlap" in codes(report)
    tables["symbol_gap_exclusions"] = gap_table(valid_from="2019-12-01", valid_through="2019-12-31")
    assert quality.audit_tables(tables)["passed"]


def test_release_loader_loads_and_audits_independent_symbol_gap_table(tmp_path):
    tables = release()
    tables["symbol_gap_exclusions"] = gap_table(valid_from="2020-02-01", valid_through="2020-02-29")
    for name, table in tables.items():
        table.to_parquet(tmp_path / f"{name}.parquet", index=False)
    report = quality.audit_release(tmp_path)
    assert report["counts"]["symbol_gap_exclusions"] == 1
    assert not report["passed"]
    assert "documented_symbol_gap_overlap" in codes(report)
    assert "incomplete_security_layer" not in codes(report)
