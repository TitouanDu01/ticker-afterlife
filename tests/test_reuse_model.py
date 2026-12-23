"""The mistakes already made once with the reuse model, kept as tests."""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "research" / "ticker_reuse"), str(ROOT / "scripts")]

import make_dataset as mk  # noqa: E402

WATCH = ROOT / "research" / "ticker_reuse" / "watch"
IDENTITY = ROOT / "data" / "release" / "identity.parquet"
WATCHLIST = ROOT / "site" / "watchlist.json"


def period(**kw):
    base = {"ticker": "ABCD", "issuer_id": "1", "issuer_name": "OLD CO", "exchange_group": "NYSE", "valid_from": "2010-01-04",
            "valid_to": "", "end_reason": "", "sec_type": "", "security_class": "common_stock", "segment": 1}
    return {**base, **kw}


def test_frozen_model_uses_no_leaking_variable():
    v2 = pytest.importorskip("models_v2")
    features = json.loads((WATCH / "prep.json").read_text(encoding="utf-8"))["features"]
    assert not set(features) & set(v2.LEAKING)
    assert not any("claim" in f for f in features)


def test_table_is_put_back_as_it_was_on_the_cutoff():
    d = pd.DataFrame([period(valid_to="2026-12-01", end_reason="delisted"), period(valid_from="2026-12-02"),
                      period(valid_to="2020-05-01", end_reason="delisted")])
    known = mk.as_known(d, "2026-11-14")
    assert known["valid_to"].tolist() == ["", "2020-05-01"]
    assert known["end_reason"].tolist() == ["", "delisted"]


def test_new_holder_starts_on_its_first_trade_not_on_the_quarterly_list():
    first = pd.Timestamp("2024-01-04")
    spells = [(pd.Timestamp("2015-01-02"), pd.Timestamp("2018-01-02")), (first, pd.Timestamp("2025-03-05"))]
    day = mk.start_of_trading(period(valid_from="2024-04-02"), pd.Timestamp("2018-01-03"), spells)
    assert day == first
    assert mk.start_of_trading(period(valid_from="2024-04-02"), pd.Timestamp("2018-01-03"), []) == pd.Timestamp("2024-04-02")


def listed(ticker, name, first, last, kind="ETF"):
    return {"ticker": ticker, "name": name, "exchange_group": "NYSE Arca", "sec_type": kind, "first_seen": first, "last_seen": last}


def test_holder_known_only_from_the_exchange_lists_is_added():
    d = pd.DataFrame([period(ticker="MLTI", issuer_name="MULTICARE COS INC", valid_to="2004-08-03")])
    lists = pd.DataFrame([listed("MLTI", "CREDIT SUISSE X LINKS MULTI ASSET ETN", "2015-10-02", "2016-10-03"),
                          listed("MLTI", "Credit Suisse X-Links Multi-Asset ETN", "2017-01-02", "2020-04-02"),
                          listed("NEWX", "SOMEONE ELSE FUND", "2012-01-03", "2013-04-02"),
                          listed("ZZZZ", "NEVER TRADED FUND", "2012-01-03", "2026-10-02")])
    traded = {"MLTI": [(pd.Timestamp("2015-09-30"), pd.Timestamp("2020-06-11"))],
              "NEWX": [(pd.Timestamp("2012-01-03"), pd.Timestamp("2013-04-02"))]}
    holders = mk.all_holders(d, lists, traded)
    extra = holders[holders["issuer_id"].str.startswith("LIST:")].set_index("ticker")
    assert extra.loc["MLTI", ["valid_from", "valid_to"]].tolist() == ["2015-10-02", "2020-06-11"]     # its last trade, ten weeks after the last list
    assert "NEWX" in extra.index            # unknown to the table: kept too, or the added rows would all be reused ones
    assert "ZZZZ" not in extra.index


def test_one_product_under_two_spellings_is_one_holder():
    a = period(issuer_id="LIST:a", issuer_name="MERR LYNCH NIKKEI 225 MITTS 06", valid_to="2006-07-03")
    assert mk.same_product(a, period(issuer_id="LIST:b", issuer_name="MERRILL LYNCH & CO NIKKEI NOTES", valid_from="2007-04-02"))
    assert not mk.same_product(a, period(issuer_id="9", issuer_name="NEWMARK KNIGHT INC", valid_from="2017-04-02"))


def test_samples_do_not_overlap_in_time():
    mu = pytest.importorskip("models_unicorn")
    start = pd.date_range("2018-01-05", "2026-08-01", freq="17D")
    d = pd.DataFrame({"landmark_day": start, "window_end": start + pd.Timedelta(days=91)})
    fit, val, train, test = mu.samples(d)
    assert d.loc[fit, "window_end"].max() < d.loc[val, "landmark_day"].min()
    assert d.loc[train, "window_end"].max() < d.loc[test, "landmark_day"].min()
    assert not np.any(train & test)


def test_every_variable_has_a_reason_in_words():
    mu = pytest.importorskip("models_unicorn")
    import experiments as ex
    import reasons
    known = {c for cols in reasons.GROUPS.values() for c in cols}
    for cols in [*mu.SETS.values(), *ex.SETS.values()]:
        assert set(cols) <= known


@pytest.mark.skipif(not IDENTITY.exists() or "CI" in os.environ, reason="the daily job tests the list of last Monday against the tables of today")
def test_no_ticker_of_the_list_is_in_use():
    listed = {r["t"] for r in json.loads(WATCHLIST.read_text(encoding="utf-8"))["rows"]}
    d = pd.read_parquet(IDENTITY, columns=["ticker", "valid_to"])
    assert not listed & set(d.loc[d["valid_to"].fillna("").eq(""), "ticker"])


def test_company_already_on_an_exchange_is_not_shown_as_private():
    watch = pytest.importorskip("build_watchlist")
    d = pd.DataFrame([period(issuer_name="HeartFlow, Inc."), period(issuer_name="GONE CORP", valid_to="2020-01-02")])
    names = pd.DataFrame([{"name": "Burford Capital Limited - Ordinary Shares", "last_seen": "2026-12-22"},
                          {"name": "Left Long Ago Inc - Common Stock", "last_seen": "2026-06-01"}])
    listed_today = watch.listed_names(d, names)
    assert {watch.clean_name("HEARTFLOW INC"), watch.clean_name("Burford Capital Ltd")} <= listed_today
    assert watch.clean_name("Gone Corp") not in listed_today and watch.clean_name("Left Long Ago") not in listed_today


def test_file_of_free_tickers_has_every_ticker_most_likely_first(tmp_path, monkeypatch):
    watch = pytest.importorskip("build_watchlist")
    monkeypatch.setattr(watch, "OUT_FREE", tmp_path / "free.json")
    still = pd.DataFrame([{"ticker": "AAA", "holder_name": "Alpha", "release_day": pd.Timestamp("2010-01-04"), "p3m": .001},
                          {"ticker": "BBB", "holder_name": "Beta", "release_day": pd.Timestamp("2012-01-04"), "p3m": .02}])
    watch.write_free(still, "2026-12-22")
    saved = json.loads((tmp_path / "free.json").read_text(encoding="utf-8"))
    assert saved == {"until": "2026-12-22", "rows": [["BBB", "Beta", "2012-01-04", .02], ["AAA", "Alpha", "2010-01-04", .001]]}


def test_ticker_traded_again_after_its_release_is_not_free():
    watch = pytest.importorskip("build_watchlist")
    run = {"venue": "listed", "first_date": "2020-01-02", "n_days": 30}
    runs = pd.DataFrame([{**run, "ticker": "RITER", "last_date": "2026-12-01"}, {**run, "ticker": "OLDER", "last_date": "2026-09-01"},
                         {**run, "ticker": "LEFTT", "last_date": "2026-11-20"}, {**run, "ticker": "MARKT", "last_date": "2026-12-22"}])
    assert watch.seen_again(runs, {"RITER": "2026-10-01", "OLDER": "2026-08-01", "LEFTT": "2026-11-20"}) == {"RITER"}


def test_ticker_whose_units_already_trade_is_not_free():
    d = pd.DataFrame([period(ticker="HCIIU", security_class="unit", valid_from="2021-01-26"), period(ticker="AII.U", security_class="unit", valid_from="2007-08-01", valid_to="2008-02-25"),
                      period(ticker="BLUEU", security_class="common_stock", valid_from="2015-01-02")])
    days = pd.Series(pd.to_datetime(["2021-01-20", "2021-02-20", "2008-01-10", "2008-03-01", "2016-01-04"]))
    assert mk.units_trade(pd.Series(["HCII", "HCII", "AII", "AII", "BLUE"]), days, d).tolist() == [False, True, True, False, False]


def no_lists(monkeypatch, *entries):
    monkeypatch.setattr(mk, "traded_runs", lambda day: {})
    monkeypatch.setattr(mk, "exchange_lists", lambda: pd.DataFrame(entries, columns=["ticker", "name", "exchange_group", "sec_type", "first_seen", "last_seen"]))


def test_ticker_still_in_the_exchange_lists_is_not_given_up(monkeypatch):
    note = period(ticker="KCC", issuer_name="CORTS TRUST", valid_from="2003-10-02", valid_to="2004-12-07")
    entry = listed("KCC", "STRUCTRED PRODS 8.20% (CORTS)", "2003-10-02", "2008-04-02")
    held = mk.all_holders(pd.DataFrame([note]), pd.DataFrame([entry, listed("ZZ", "LAST LIST", "2026-10-02", "2026-10-02")]), {})
    assert held.set_index("ticker").loc["KCC", "valid_to"] == "2008-04-02"
    no_lists(monkeypatch, entry)
    d = pd.DataFrame([note, period(ticker="KCC", issuer_id="2", issuer_name="Unlike it", valid_from="2005-02-01", valid_to="2008-04-02")]).assign(cik="")
    assert mk.releases(d)["release_day"].tolist() == ["2008-04-02"]       # nothing on 7 December 2004


def test_old_list_that_keeps_a_dead_ticker_does_not_extend_it():
    dead = period(ticker="OLD", issuer_name="OLD CO", valid_from="2010-01-04", valid_to="2012-08-01")
    entry = listed("OLD", "OLD CO", "2010-01-04", "2014-10-02")
    end = lambda spells: mk.all_holders(pd.DataFrame([dead]), pd.DataFrame([entry, listed("ZZ", "LAST LIST", "2026-10-02", "2026-10-02")]), spells).set_index("ticker").loc["OLD", "valid_to"]
    assert end({}) == "2012-08-01"
    assert end({"OLD": [(pd.Timestamp("2010-01-04"), pd.Timestamp("2014-09-30"))]}) == "2014-10-02"


def test_product_first_seen_in_the_first_full_arca_list_has_no_known_start(monkeypatch):
    no_lists(monkeypatch)
    old = period(ticker="FBT", valid_from="2006-07-03", valid_to="2008-10-02")
    seen = period(ticker="FBT", issuer_id="2", issuer_name="Unlike it", valid_from=mk.FIRST_ARCA_LIST, exchange_group="NYSE Arca", relation_to_previous="")
    assert mk.start_unknown(seen) and not mk.start_unknown({**seen, "exchange_group": "NASDAQ"})
    assert mk.start_unknown({**seen, "exchange_group": "NASDAQ", "exchanges": "NYSE Arca>NASDAQ"})
    later = [{**old, "ticker": "KEPT"}, {**seen, "ticker": "KEPT", "valid_from": "2009-10-02"}]
    assert mk.releases(pd.DataFrame([old, seen, *later]).assign(cik=""))["ticker"].tolist() == ["KEPT"]


def test_series_b_of_the_same_notes_is_not_a_new_holder():
    a, b = "iPath Bloomberg Coffee Subindex Total Return ETN", "iPath Series B Bloomberg Coffee Subindex Total ReturnSM ETN"
    assert mk.same_notes(a, b) and not mk.same_notes(a, "Procure Coffee ETF")


def test_first_concept_filed_that_day_is_used_not_the_first_one_ever(monkeypatch):
    add = pytest.importorskip("add_features")
    facts = {"revenue": [[("2019-05-16", "2019-03-31", 9.0)], [("2016-08-01", "2016-06-30", 5.0)]]}
    monkeypatch.setattr(add, "load_xbrl", lambda ciks: {"1": facts})
    r = pd.DataFrame({"holder_cik": ["1", "1"], "release_day": ["2016-11-30", "2020-01-02"]})
    assert add.size_features(r)["revenue"].tolist() == [5.0, 9.0]


def test_note_last_seen_before_the_hole_of_2008_is_not_given_up(monkeypatch):
    no_lists(monkeypatch)
    note = period(ticker="AWO", issuer_name="MORGAN STANLEY", exchange_group="NYSE American", valid_from="2006-01-03", valid_to=mk.LAST_AMEX_LIST)
    assert mk.end_unknown(note) and not mk.end_unknown({**note, "exchange_group": "NASDAQ"})
    kept = {**note, "ticker": "KEPT", "exchange_group": "NASDAQ"}
    assert mk.releases(pd.DataFrame([note, kept]).assign(cik=""))["ticker"].tolist() == ["KEPT"]


def test_form_d_windows_end_with_the_file():
    pf = pytest.importorskip("private_fit")
    d = pd.DataFrame({"cik": [1, 2], "name": ["Abcde Labs", "Abcde Foods"], "file_date": pd.to_datetime(["2025-06-01", "2026-03-31"]), "amount_sold": [1.0, 2.0], "industry": ["", ""]})
    ix = pf.index(pf.prepare(d))
    days = np.array(["2026-03-31", "2026-12-23"], dtype="datetime64[ns]")
    new_1y = pf.features_at(ix, "ABC", days, None)[:, pf.FEATURES.index("pf_new_1y")]
    assert new_1y.tolist() == [2.0, 2.0]


LAST_LIST = listed("ZZ", "LAST LIST", "2026-10-02", "2026-10-02")


def holders_of(ticker, known, entries, spells=None, days=None):
    out = mk.all_holders(pd.DataFrame(known), pd.DataFrame([*entries, LAST_LIST]), {ticker: spells or []}, {ticker: days or []})
    return out[out["ticker"].eq(ticker)].sort_values("valid_from").to_dict("records")


def test_merged_company_under_a_new_name_is_not_a_reuse(monkeypatch):
    no_lists(monkeypatch)
    pair = [period(ticker="MT", issuer_id="LIST:MITTAL", issuer_name="MITTAL STEEL", valid_from="2005-01-03", valid_to="2007-07-02"),
            period(ticker="MT", issuer_id="2", issuer_name="ArcelorMittal", valid_from="2008-01-02", valid_to="", relation_to_previous="")]
    assert mk.releases(pd.DataFrame(pair + [period(ticker="KEPT", valid_to="2010-01-04")]).assign(cik=""))["ticker"].tolist() == ["KEPT"]


def test_holder_starts_with_the_lists_when_its_source_is_late():
    fund = period(ticker="PILL", issuer_name="Direxion Daily Pharmaceutical Bull 3X ETF", valid_from="2017-11-15", valid_to="")
    entry = listed("PILL", "Direxion Daily Pharmaceutical Bull 2X Shares", "2015-10-02", "2016-10-03")
    traded = [(pd.Timestamp("2015-09-23"), pd.Timestamp("2026-10-02"))]
    assert holders_of("PILL", [fund], [entry], traded)[0]["valid_from"] == "2015-10-02"
    assert holders_of("PILL", [fund], [entry])[0]["valid_from"] == "2017-11-15"        # never traded: the list proves nothing
    other = period(ticker="PILL", issuer_id="9", issuer_name="Somebody Else", valid_from="2016-12-01", valid_to="2017-05-01")
    assert holders_of("PILL", [fund, other], [entry], traded)[-1]["valid_from"] == "2017-11-15"


def test_corrected_end_is_the_last_trade_after_the_last_list():
    old = period(ticker="HYL", issuer_name="Hylton", valid_from="2008-01-02", valid_to="2012-01-03")
    entry = listed("HYL", "Hylton Notes", "2009-10-02", "2014-10-02")
    traded = [(pd.Timestamp("2009-10-02"), pd.Timestamp("2014-12-18"))]
    assert holders_of("HYL", [old], [entry], traded)[0]["valid_to"] == "2014-12-18"
    late = {**entry, "last_seen": "2026-08-20"}
    assert holders_of("HYL", [old], [late], [(pd.Timestamp("2009-10-02"), pd.Timestamp(mk.LAST_DAY))])[0]["valid_to"] == ""      # still trading


def test_thin_note_keeps_its_ticker_when_the_list_writes_its_name_differently():
    first = listed("CSCR", "CREDIT SUISSE X-LINKS DUE 6/15/2033", "2015-07-02", "2016-10-03")
    second = listed("CSCR", "Commodity Rotation ETNs due June 2033", "2017-01-02", "2017-04-03")
    days = [(pd.Timestamp("2015-07-10"), pd.Timestamp("2015-07-14"), 3), (pd.Timestamp("2016-02-01"), pd.Timestamp("2016-02-02"), 2)]
    held = holders_of("CSCR", [period(ticker="AAA")], [first, second], days=days)
    assert [(h["valid_from"], h["valid_to"]) for h in held] == [("2015-07-02", "2017-04-03")]
    assert holders_of("CSCR", [period(ticker="AAA")], [first, second], days=days[:1]) == []      # 3 days: maybe a typing error


def test_size_uses_the_concept_filed_last(monkeypatch):
    af = pytest.importorskip("add_features")
    old, new = [("2016-02-01", "2015-12-31", 5.0)], [("2024-08-01", "2024-06-30", 700.0), ("2025-08-01", "2025-06-30", 900.0)]
    monkeypatch.setattr(af, "load_xbrl", lambda ciks: {"1": {name: [old, new] for name in af.CONCEPTS}})
    r = pd.DataFrame({"holder_cik": ["1", "1"], "release_day": ["2025-01-10", "2017-01-10"]})
    assert af.size_features(r)["revenue"].tolist() == [700.0, 5.0]


def test_product_whose_trades_reach_the_next_list_keeps_its_ticker():
    first, second = listed("SGAR", "BARCLAYS PURE BETA SUGAR", "2011-07-04", "2016-10-03"), listed("SGAR", "iPath Sugar ETN", "2017-01-02", "2018-04-02")
    traded = [(pd.Timestamp("2013-02-06"), pd.Timestamp("2017-01-11")), (pd.Timestamp("2017-03-07"), pd.Timestamp("2018-04-06"))]
    held = holders_of("SGAR", [period(ticker="AAA")], [first, second], traded)
    assert [(h["valid_from"], h["valid_to"]) for h in held] == [("2011-07-04", "2018-04-06")]


def test_scoreboard_is_empty_when_no_ticker_was_taken():
    watch = pytest.importorskip("build_watchlist")
    free = pd.DataFrame({"ticker": ["ABCD"], "holder_name": ["OLD CO"]})
    taken = free.iloc[:0].assign(on="", by="", by_kind="")
    assert watch.scoreboard(taken, free, [], {}, None) == []


def test_a_ticker_whose_later_user_is_gone_is_free_again():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    bw = pytest.importorskip("build_watchlist")
    free = pd.DataFrame({"ticker": ["OLD", "OTC", "NEW"], "release_day": "2010-01-04", "holder_name": "Alpha"})
    identity = pd.DataFrame([("OLD", "2015-01-05", "2016-01-04", "OTC"), ("OTC", "2015-01-05", "", "OTC"), ("NEW", "2026-11-20", "2026-12-01", "NYSE")],
                            columns=["ticker", "valid_from", "valid_to", "exchange_group"])
    runs = pd.DataFrame({"ticker": ["ZZZ"], "venue": "listed", "n_days": 100, "first_date": "2020-01-02", "last_date": "2026-12-22"})
    names = pd.DataFrame({"ticker": ["ZZZ"], "last_seen": "2026-12-22", "name": "Zed", "sec_type": "CS"})
    still, taken = bw.split(free, identity, runs, names, "2026-11-14")
    assert still["ticker"].tolist() == ["OLD"] and taken.empty


def test_a_row_is_left_out_when_the_ticker_trades_again_and_nobody_knows_who(monkeypatch):
    md = pytest.importorskip("models_dynamic")
    day = pd.Timestamp
    monkeypatch.setattr(md, "traded_runs", lambda _: {"RIVR": [(day("2017-10-18"), day("2017-11-08"))]})
    rows = pd.DataFrame({"ticker": ["RIVR", "RIVR", "ABC"], "landmark_day": pd.to_datetime(["2017-09-27", "2016-09-27", "2017-09-27"]), "y": [0, 0, 0]})
    rows["window_end"] = rows["landmark_day"] + pd.Timedelta(days=91)
    assert md.unknown_answer(rows).tolist() == [True, False, False]
