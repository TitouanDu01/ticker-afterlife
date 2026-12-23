"""How a ticker is read inside a name, and what the model may know on a given day."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "research" / "ticker_reuse")]

mm = pytest.importorskip("matchmaker")


def read(ticker, name):
    letters, word = mm.encode(name)
    return tuple(int(v) for v in mm.align(np.array([ord(c) - 65 for c in ticker], dtype=np.int8), letters, word, mm.IS_VOWEL))


def test_letters_of_a_ticker_are_found_in_the_name():
    assert read("SVAC", "Spring Valley Acquisition Corp") == (4, 0, 0, 0, 0)        # first letter of each word
    assert read("BLDR", "Builders FirstSource, Inc.") == (1, 1, 2, 0, 0)          # BuiLDeRs: the next letters once the vowels are dropped
    assert read("ARKO", "ARKO Corp.") == (1, 3, 0, 0, 0)
    assert read("QQQ", "ARKO Corp.")[3] == -1


def spells(*rows):
    return pd.DataFrame([(t, pd.Timestamp(a), pd.Timestamp(b)) for t, a, b in rows], columns=["ticker", "a", "b"])


def newcomer(name="Alpha Beta Corp", day="2015-06-01"):
    return pd.DataFrame({"key": ["1"], "day": [pd.Timestamp(day)], "name": [name], "house_funds": [0.0]})


def test_a_ticker_set_free_later_does_not_change_what_was_known_that_day():
    today = spells(("ALPH", "2010-01-04", "2099-01-01"), ("ABC", "2012-01-04", "2099-01-01"))
    later = pd.concat([today, spells(("AB", "2015-09-01", "2099-01-01"))], ignore_index=True)
    known = ["ticker", *mm.PAIR_FEATURES]
    a, b = mm.pairs(newcomer(), today)[known], mm.pairs(newcomer(), later)[known]
    pd.testing.assert_frame_equal(a.reset_index(drop=True), b[b["ticker"].ne("AB")].reset_index(drop=True))


def test_a_ticker_taken_before_the_newcomer_is_not_proposed():
    x = mm.pairs(newcomer(), spells(("ALPH", "2010-01-04", "2014-01-02"), ("ABC", "2012-01-04", "2099-01-01")))
    assert x["ticker"].tolist() == ["ABC"]


def test_a_ticker_not_free_when_the_company_lists_is_not_a_choice():
    listed = pd.DataFrame({"key": ["1", "1"], "ticker": ["ALPH", "AB"], "start": pd.to_datetime(["2015-08-01"] * 2)})
    x = mm.pairs(newcomer(), spells(("ALPH", "2016-02-01", "2099-01-01"),        # its own ticker, given up later
                                    ("ABC", "2015-07-01", "2099-01-01"), ("AB", "2012-01-04", "2015-08-01"), ("ALP", "2012-01-04", "2015-07-15")))
    out = mm.add_outcome(x, listed).set_index("ticker")
    assert set(out.index) == {"ABC", "AB", "ALP"}
    assert out["taken"].to_dict() == {"ABC": False, "AB": True, "ALP": False}
    assert out["choice"].to_dict() == {"ABC": True, "AB": True, "ALP": False}    # somebody else took ALP in July


def test_a_company_counts_only_between_its_first_report_and_its_listing():
    rows = pd.DataFrame({"ticker": ["ABC"] * 3, "landmark_day": pd.to_datetime(["2015-05-01", "2015-07-01", "2015-09-01"])})
    scored = pd.DataFrame({"ticker": ["ABC"], "key": ["1"], "year": [2015], "a": [pd.Timestamp("2012-01-04")], "day": [pd.Timestamp("2015-06-01")], "listed": [pd.Timestamp("2015-08-01")], "p": [0.4]})
    out = mm.on_day(rows, scored, {2015: np.linspace(0, 1, mm.WAIT + 1)})
    assert out["match_1y"].round(3).tolist() == pytest.approx([0, 0.4, 0], abs=1e-3)


def test_models_learn_only_from_newcomers_whose_year_is_over(monkeypatch):
    seen = {}

    class Fake:
        def __init__(self, x):
            self.last = x["day"].max()

        def predict(self, m):
            return np.zeros(m.num_row())

    def fake_fit(x):
        seen[len(seen)] = x["day"].max()
        return Fake(x)

    monkeypatch.setattr(mm, "fit", fake_fit)
    days = pd.date_range("2004-01-05", "2010-12-31", freq="7D")
    x = pd.DataFrame({c: 0.0 for c in mm.PAIR_FEATURES}, index=range(len(days)))
    x = x.assign(day=days, ticker="ABC", key="1", listed=pd.NaT, taken=True, waited=30.0)
    mm.models_by_year(x)
    for i, year in enumerate(range(mm.FIRST_MODEL, mm.FIRST_MODEL + len(seen))):
        assert seen[i] + pd.Timedelta(days=mm.WAIT) < pd.Timestamp(f"{year}-01-01")


def test_daily_index_gives_the_first_public_report_of_each_company():
    cn = pytest.importorskip("collect_newcomers")
    form = sorted(cn.PUBLIC_FORMS)[0]
    text = "\n".join([f"{form:<12}{'ALPHA CORP':<62}{'1234':<12}2026-11-03  edgar/a.txt", f"{form:<12}{'ALPHA CORP':<62}{'1234':<12}2026-10-03  edgar/b.txt",
                      f"{'4':<12}{'SOMEONE':<62}{'99':<12}2026-10-03  edgar/c.txt"])
    d = cn.read_index(text)
    assert d.to_dict("records") == [{"cik": "1234", "first_day": "2026-10-03", "name": "ALPHA CORP"}]
    kept = cn.add(d.iloc[:0], {"1234"}, d, pd.Timestamp("2026-12-23"))
    assert kept.empty                      # already known before: not a newcomer


def test_a_ticker_counts_once_and_never_from_a_later_time_it_was_free():
    rows = pd.DataFrame({"ticker": ["GIF"], "landmark_day": [pd.Timestamp("2026-01-09")]})
    scored = pd.DataFrame({"ticker": "GIF", "key": "1", "year": 2026, "a": pd.to_datetime(["2008-04-02", "2026-06-09"]),
                           "day": pd.Timestamp("2025-10-31"), "listed": pd.NaT, "p": [0.2, 0.5]})
    out = mm.on_day(rows, scored, {2026: np.linspace(0, 1, mm.WAIT + 1)})
    assert out["match_1y"].tolist() == pytest.approx([0.2])
    assert out["match_n"].tolist() == pytest.approx([np.log1p(1)])


def held(*rows):
    names = ["ticker", "valid_from", "valid_to", "issuer_id", "issuer_name"]
    return pd.DataFrame(rows, columns=names).assign(exchange_group="NYSE")


def test_a_new_name_or_number_on_the_same_line_is_not_a_new_choice():
    mk = mm.mk
    d = held(("FFOG", "2023-11-06", "2024-07-01", "FIGI:1", "Franklin Focused Growth ETF"), ("FFOG", "2024-07-02", "", "CIK:9", "Franklin Focused Growth ETF"),
             ("ABC", "2010-01-04", "2012-01-04", "CIK:1", "Alpha"), ("ABC", "2015-01-05", "", "CIK:2", "Beta"))
    assert mk.goes_on_from(d, d).tolist() == [False, True, False, False]
    lines = d.to_dict("records")
    assert mk.first_period(lines[:2]) == 0 and mk.first_period(lines[2:]) == 1
    assert mk.prior_reuse_gaps(lines[:2]) == [] and len(mk.prior_reuse_gaps(lines[2:])) == 1
