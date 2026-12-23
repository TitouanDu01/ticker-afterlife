"""The status page and the README figures are generated: check the counts and the missing cases."""
import importlib.util
from pathlib import Path

import pandas as pd
import pytest

spec = importlib.util.spec_from_file_location("write_status", Path(__file__).resolve().parents[1] / "scripts" / "write_status.py")
ws = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ws)

PERIODS = pd.DataFrame({
    "taid": ["1", "2", "2", "3"], "ticker": ["S", "S", "SENT", "NA"], "is_active": [False, False, True, True],
    "valid_from": ["1984-01-01", "2021-06-30", "2025-01-01", "2022-07-12"], "n_sources": [1, 3, 3, 0],
    "ended_because": ["ended_reason_unknown", "ticker_change", "active", "active"]})
MODEL = {"auc": .7312, "auc_ci": [.71, .75], "ap": .0123, "top100": 2.9, "random_top100": .4, "n": 1000, "events": 4,
         "test_from": "2023-01", "test_until": "2026-08", "set": "static",
         "benchmarks": [{"name": "Shortest ticker first", "auc": .6, "ap": .006, "top100": 1.0}]}


def test_counts_follow_stocks_not_periods():
    rows = dict(ws.counts(PERIODS, 15131))
    assert rows["Stocks, dead or alive (one permanent ID each)"] == "3"
    assert rows["Stocks no longer listed"] == "1 (33%)"
    assert rows["Tickers held by at least two different stocks"] == "1"
    assert rows["Free tickers ranked by the model"] == "15,131"
    assert "Free tickers ranked by the model" not in dict(ws.counts(PERIODS, None))
    assert dict(ws.quality(PERIODS))["Ended periods without a known reason"] == "1 (50%)"


def test_model_table_has_the_model_the_benchmarks_and_random_order():
    text = "\n".join(ws.model_text(MODEL))
    assert "| **This model** | 0.73 (0.71 to 0.75) | 0.012 | 2.9 |" in text
    assert "| Shortest ticker first | 0.60 | 0.006 | 1.0 |" in text
    assert "| Random order | 0.50 | 0.004 | 0.4 |" in text
    assert "Test: 2023-01 to 2026-08. 1,000 rows, of which 4 were" in text


def test_missing_scores_leave_a_sentence_or_blanks():
    assert ws.model_text(None) == ws.model_text({"n": 3}) == [ws.NO_SCORES]
    for interval in ({}, {"auc_ci": None}, {"auc_ci": [None, None]}, {"auc_ci": [.71]}):
        text = "\n".join(ws.model_text({"auc": .73, **interval}))
        assert "| **This model** | 0.73 |  |  |" in text and "interval" not in text


def test_only_the_text_between_the_markers_changes():
    text = "before\n<!-- counts:start -->\nold\n<!-- counts:end -->\nafter\n"
    once = ws.fill(text, "counts", ["new"])
    assert once == "before\n<!-- counts:start -->\nnew\n<!-- counts:end -->\nafter\n"
    assert ws.fill(once, "counts", ["new"]) == once
    with pytest.raises(ValueError, match="model markers"):
        ws.fill(text, "model", ["new"])


def test_status_page_names_the_sources_that_failed():
    page = ws.status_page([("a", "1")], [("b", "2")], ["m"], {"updated_utc": "2026-12-23T12:00:00+00:00", "log": ["FAILED sec_forms: HTTP 403", "tiingo: 3"]}, "2026-12-21")
    assert "Most recent listing in the table: 2026-12-21. Sources last read on 2026-12-23. Not refreshed in that run: sec_forms." in page


@pytest.mark.parametrize("update", [{}, {"updated_utc": "2026-11-13T15:21:48+00:00", "log": ["FAILED sec_forms: HTTP 403"]}])
def test_status_page_leaves_out_a_reading_that_is_unknown_or_older_than_the_table(update):
    page = ws.status_page([("a", "1")], [("b", "2")], ["m"], update, "2026-12-21")
    assert "last read" not in page and "Not refreshed" not in page
