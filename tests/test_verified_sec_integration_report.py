import importlib.util
from pathlib import Path

import pandas as pd
import pytest

MODULE = Path(__file__).resolve().parents[1] / "scripts/report_verified_sec_integration_20261115.py"
spec = importlib.util.spec_from_file_location("verified_sec_report", MODULE)
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)


def test_unpromoted_release_cannot_write_final_report_or_figure(tmp_path):
    with pytest.raises(RuntimeError, match="No promoted.json"):
        report.main(tmp_path)
    assert not (tmp_path / report.REPORT_REL).exists()
    assert not (tmp_path / report.FIGURE_REL).exists()


def test_date_correction_replaces_temporal_key_but_retains_anchor():
    before = pd.DataFrame([dict(ticker="FB", segment=1, issuer_id="CIK:1", valid_from="2012-05-17",
                                valid_to="", is_active=True, sources="sec", n_sources=1, n_source_families=1)])
    after = before.copy()
    after.loc[0, "valid_from"] = "2012-05-18"
    after = pd.concat([after, pd.DataFrame([dict(ticker="QUIT", segment=1, issuer_id="CIK:2", valid_from="2026-11-10",
                        valid_to="", is_active=True, sources="sec,sec_primary", n_sources=2, n_source_families=1)])], ignore_index=True)
    result = report.identity_diff(before, after)
    assert result["anchor_keys_retained"] == 1
    assert result["anchor_keys_added"] == 1
    assert result["anchor_keys_removed"] == 0
    assert result["period_keys_removed"] == 1
    assert result["period_keys_added"] == 2
    assert result["matched_anchors_with_temporal_changes"] == 1


def test_point_graph_rejects_continuous_source_window():
    current = pd.DataFrame([dict(ticker="QUIT", first_seen="2026-11-15", last_seen="2026-11-15", n_obs=1, date_basis="current")])
    primary = pd.DataFrame([dict(ticker="QUIT", first_seen="2026-11-10", last_seen="2026-11-15", n_obs=2, date_basis="cover")])
    with pytest.raises(ValueError, match="continuous interval"):
        report.graph_observations(current, primary)


def test_graph_distinguishes_current_statement_and_cover_points():
    current = pd.DataFrame([dict(ticker="CRMN", first_seen="2026-11-15", last_seen="2026-11-15", n_obs=1, date_basis="current")])
    primary = pd.DataFrame([dict(ticker="CRMN", first_seen="2026-11-12", last_seen="2026-11-12", n_obs=1, date_basis="filing_day_ticker_statement")])
    result = report.graph_observations(current, primary)
    assert [row["kind"] for row in result] == ["current", "issuer_statement"]
    assert [row["date"] for row in result] == ["2026-11-15", "2026-11-12"]
