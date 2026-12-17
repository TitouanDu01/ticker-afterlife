import pandas as pd
import pytest

from ticker_afterlife.sources import occ


SIVB = """#52179
Date: March 27, 2023
Option Symbol: SIVB
New Symbol: SIVBQ
SVB Financial Group (SIVB) will change its trading symbol to SIVBQ effective March 28, 2023.
Underlying
Security: SIVB changes to SIVBQ
CUSIP: 78486Q101
"""


def test_explicit_underlying_transition_preserves_dates_identifiers_and_provenance():
    facts = occ.parse_memo(SIVB, source_url=occ.memo_url(52179), retrieved_at="2026-11-12")
    row = facts.iloc[0]
    assert (row.old_ticker, row.new_ticker, row.effective_date, row.published_date) == (
        "SIVB", "SIVBQ", "2023-03-28", "2023-03-27")
    assert row.cusip == "78486Q101" and len(row.text_sha256) == 64
    events = occ.transition_events(facts)
    assert events.iloc[0].date == "2023-03-28" and events.iloc[0].cik == ""
    assert "published_date=2023-03-27" in events.iloc[0].reason
    evidence = occ.transition_evidence(facts)
    assert set(evidence.ticker) == {"SIVB", "SIVBQ"}
    assert set(evidence.evidence_kind) == {"symbol_change_document"}
    assert evidence.cik.eq("").all() and set(evidence.transition_role) == {"incoming_symbol", "outgoing_symbol"}


def test_option_roots_alone_are_not_equity_symbols():
    text = "#52179\nDate: March 27, 2023\nOption Symbol: GOOG1\nNew Symbol: GOOGL2\nDate: 03/28/2023"
    with pytest.raises(ValueError, match="explicit underlying"):
        occ.parse_memo(text, source_url=occ.memo_url(52179))


@pytest.mark.parametrize("edit", [
    lambda s: s.replace("#52179", "#52180"),
    lambda s: s.replace("March 28, 2023", "February 30, 2023"),
    lambda s: s.replace("Security: SIVB changes to SIVBQ", "Security: SIVB changes to OTHER"),
    lambda s: s + "\nCORRECTION to previous memo", 
    lambda s: s + "\nOther Company (ABC) will change its trading symbol to XYZ effective March 28, 2023.",
])
def test_ambiguous_or_contradictory_memos_fail_closed(edit):
    with pytest.raises(ValueError):
        occ.parse_memo(edit(SIVB), source_url=occ.memo_url(52179))


@pytest.mark.parametrize("url", ["http://infomemo.theocc.com/infomemos?number=52179",
    "https://evil.example/infomemos?number=52179", "https://infomemo.theocc.com/infomemos?number=52179&apikey=secret",
    "https://infomemo.theocc.com/infomemos?number=52179&number=52180"])
def test_untrusted_or_credential_bearing_source_urls_fail(url):
    with pytest.raises(ValueError):
        occ.parse_memo(SIVB, source_url=url)


def test_bed_bath_issuer_name_ampersand_and_leading_zero_cusip_are_preserved():
    text = """#52354
Date: May 02, 2023
Bed Bath & Beyond Inc. (BBBY) will change its trading symbol to BBBYQ effective May 3, 2023.
CUSIP: 075896100
"""
    row = occ.parse_memo(text, source_url=occ.memo_url(52354)).iloc[0]
    assert row.issuer_name == "Bed Bath & Beyond Inc."
    assert row.cusip == "075896100" and row.effective_date == "2023-05-03"


def test_non_pdf_bytes_cannot_be_parsed_as_a_memo():
    with pytest.raises(ValueError, match="PDF response"):
        occ.pdf_text(b'<html>access denied</html>')


def test_underlying_date_wins_when_option_root_effective_date_differs():
    # Based on operational distinction in OCC memo47774, not a universal rule
    # that option changes and stock changes occur together.
    text = """#47774
DATE: OCTOBER 30, 2020
OPTION SYMBOLS: HTZ becomes HTZGQ
DATE: 11/2/2020
The Options Clearing Corporation (OCC) has been informed that Hertz Global Holdings, Inc. (HTZ) will
change its trading symbol to HTZGQ, effective October 30, 2020.
Underlying
Security: HTZ changes to HTZGQ
CUSIP: 42806J106
"""
    row = occ.parse_memo(text, source_url=occ.memo_url(47774)).iloc[0]
    assert row.effective_date == "2020-10-30"
    assert row.published_date == "2020-10-30"
    assert row.issuer_name == "Hertz Global Holdings, Inc."
