import pandas as pd

from ticker_afterlife import build, events


def claim(reason="archived page cdx_stockanalysis", source="change_pages", kind="symbol_change"):
    return pd.DataFrame([{"date": "2007-08-17", "event_type": kind, "old_ticker": "CIPH",
                          "new_ticker": "AWH", "cik": "", "old_name": "", "new_name": "Aspira",
                          "form": "", "reason": reason, "source": source}])


def test_retrospective_claim_is_preserved_but_cannot_pin_a_trading_boundary():
    raw = claim()
    conformed = events.conform(raw, "change_pages")
    assert raw.iloc[0].event_type == "symbol_change"
    assert conformed.iloc[0].event_type == "symbol_change_unconfirmed"
    assert conformed.iloc[0].new_ticker == "AWH"
    by_ticker, _, _ = build._event_index(conformed)
    assert not by_ticker


def test_direct_archive_routes_are_not_silently_quarantined():
    for route in ["archived page cdx_nasdaq_com_markets", "archived page cdx_api_nasdaq", "archived page cdx_eoddata"]:
        conformed = events.conform(claim(route), "change_pages")
        assert conformed.iloc[0].event_type == "symbol_change"


def test_independent_primary_correction_is_a_distinct_usable_action():
    primary = claim("Issuer and DTCC effective-action evidence", "primary_historical_round2")
    primary.loc[0, ["date", "new_ticker"]] = ["2007-08-27", "VRML"]
    conformed = events.conform(primary, "primary_historical_round2")
    by_ticker, _, _ = build._event_index(conformed)
    assert by_ticker["CIPH"][0][2] == "VRML"
    assert by_ticker["VRML"][0][2] == "CIPH"


def test_policy_is_idempotent_and_does_not_trust_a_primary_word_in_raw_reason():
    one = events.conform(claim(), "change_pages")
    pd.testing.assert_frame_equal(one, events.conform(one, "change_pages"))
    assert one.iloc[0].event_type.endswith("_unconfirmed")
def test_exact_bounded_quarantine_does_not_block_other_eod_claims(tmp_path, monkeypatch):
    from ticker_afterlife import config, events
    import pandas as pd
    reference = tmp_path / "reference"
    reference.mkdir()
    monkeypatch.setattr(config, "DATA", tmp_path)
    row = {"source": "change_pages", "date": "2007-12-21", "old_ticker": "APAT", "new_ticker": "CLFD", "reason": "archived page cdx_eoddata", "event_type": "symbol_change"}
    pd.DataFrame([row]).to_csv(reference / "secondary_event_quarantine.csv", index=False)
    other = dict(row, date="2008-01-02")
    normalized = events.conform(pd.DataFrame([row, other]), "change_pages")
    assert normalized.event_type.tolist() == ["symbol_change_unconfirmed", "symbol_change"]
    assert events.conform(pd.DataFrame([row]), "primary_historical_round2").event_type.tolist() == ["symbol_change"]


