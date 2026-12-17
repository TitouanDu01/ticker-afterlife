import pandas as pd
import pytest

from ticker_afterlife.sources import supplemental as s


def test_kibot_filters_assets_keeps_provenance_and_does_not_create_dates():
    raw = ('Symbol\tDescription\tInstrumentType\tSize(MB)\tStartDate\n'
           'ABC\t"Old Inc"\tStocks\t2\t1/2/1998\n'
           'SPY\t"ETF"\tETFs\t2\t1/2/1998\n'
           'EURUSD\t"FX"\tForex\t2\t1/2/1998\n'
           'ESZ24\t"Future"\tFutures\t2\t1/2/1998\n')
    f = s.parse_kibot(raw, universe="delisted", retrieved_at="2026-11-12")
    assert list(f.ticker) == ["ABC", "SPY"]
    assert set(f.vendor_status) == {"vendor_delisted_unconfirmed"}
    assert set(f.vendor_data_start) == {"1998-01-02"}
    e = s.inventory_evidence(f)
    assert e[["first_date", "last_date", "cik"]].eq("").all().all()
    assert e.source_url.str.contains("alldelisted.txt", regex=False).all()


def test_kibot_extracted_text_preserves_quoted_name():
    raw = ('Symbol Description InstrumentType Size(MB) StartDate\n'
           'ABC "A \\"Quoted\\" Company" Stocks 1.5 10/2/2014\n')
    f = s.parse_kibot(raw, universe="all", retrieved_at="2026-11-12")
    assert len(f) == 1
    assert f.iloc[0].vendor_data_start == "2014-10-02"
    assert "Company" in f.iloc[0]["name"]


def test_kibot_fails_closed_on_truncation_or_bad_date():
    with pytest.raises(ValueError):
        s.parse_kibot("<html>temporarily unavailable</html>", universe="all", retrieved_at="2026-11-12")
    with pytest.raises(ValueError):
        s.parse_kibot('Symbol Description InstrumentType Size(MB) StartDate\nABC "Name" Stocks 1 2/30/2000',
                      universe="all", retrieved_at="2026-11-12")
    with pytest.raises(ValueError):
        s.parse_kibot('Symbol Description InstrumentType Size(MB) StartDate\nABC incomplete',
                      universe="all", retrieved_at="2026-11-12")
