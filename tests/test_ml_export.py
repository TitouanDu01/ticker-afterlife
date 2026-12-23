"""The table people download: one row per stock and ticker."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build_ml_export import best_name, cut_overlaps, join_seams, periods_table, shown_name  # noqa: E402


def rows(*periods):
    columns = ["ticker", "cik", "issuer_name", "valid_from", "valid_to"]
    d = pd.DataFrame(periods, columns=columns)
    return d.assign(taid="TA0000001", line_seq=range(1, len(d) + 1), prev_ticker_same_stock="", start_date_basis="", n_sources=1,
                    is_active=d["valid_to"].eq(""), end_reason="", next_ticker="", exchange_group="NASDAQ")


def test_two_sources_that_meet_give_one_period():
    d = join_seams(rows(["UNT", "798949", "UNIT CORP", "1990-01-02", "2003-10-01"], ["UNT", "", "UNIT Corporation", "2003-10-02", "2020-05-22"]))
    assert d[["valid_from", "valid_to", "line_seq"]].values.tolist() == [["1990-01-02", "2020-05-22", 1]]


def test_google_is_not_called_alphabet_before_2015():
    d = join_seams(rows(["GOOG", "1288776", "Google Inc.", "2004-08-19", "2015-10-01"], ["GOOG", "1652044", "Alphabet Inc.", "2015-10-02", ""]))
    assert d["issuer_name"].tolist() == ["Google Inc.", "Alphabet Inc."]


def test_reason_when_the_same_ticker_goes_on(monkeypatch):
    import build_ml_export
    monkeypatch.setattr(build_ml_export, "KEEP", ["taid", "line_seq", "ended_because"])
    d = periods_table(rows(["AA", "1", "A", "2000-01-03", "2005-01-03"], ["AA", "2", "B", "2005-01-04", "2010-01-04"], ["AA", "2", "B", "2012-01-04", ""]))
    assert d["ended_because"].tolist() == ["new_sec_number", "listing_gap_same_ticker", "active"]


def test_name_with_a_lost_letter_is_not_shown():
    assert "\ufffd" not in shown_name("Caf\ufffd Corp")


def test_nothing_is_joined_over_another_holder():
    d = rows(["MSPG", "1", "EARTHLINK", "1999-01-01", "1999-04-08"], ["MSPG", "2", "MINDSPRING", "1999-04-09", "1999-04-09"],
             ["MSPG", "1", "EARTHLINK", "1999-04-10", "2000-12-31"])
    d["taid"] = ["TA0000001", "TA0000002", "TA0000001"]
    assert len(join_seams(d)) == 3


def test_exchanges_of_joined_rows_are_kept_in_order():
    d = rows(["WMT", "1", "WALMART", "1972-08-25", "2003-10-01"], ["WMT", "1", "WALMART", "2003-10-02", ""])
    d["exchanges"], d["exchanges_since"] = ["NYSE", "NYSE>NASDAQ"], ["1972-08-25", "2003-10-02>2026-01-02"]
    out = join_seams(d).iloc[0]
    assert (out["exchanges"], out["exchanges_since"]) == ("NYSE>NASDAQ", "1972-08-25>2026-01-02")


def test_old_ticker_stops_before_the_new_one_starts():
    d = rows(["FON", "1", "SPRINT", "2003-10-02", "2005-08-15"], ["S", "1", "SPRINT", "2005-08-15", "2020-03-31"])
    assert cut_overlaps(d)["valid_to"].tolist() == ["2005-08-14", "2020-03-31"]


def test_unreadable_name_is_replaced_by_another_name_seen():
    assert best_name("V", "V | Group V Inc") == "Group V Inc"
    assert best_name("Legend Biotech Corp", "") == "Legend Biotech Corp"
    assert best_name("Legend {A - always included}", "") == ""
