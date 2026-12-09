import copy

import pytest

from ticker_afterlife import security


def test_nyse_primary_sources_keep_shortdata_host_scope():
    assert security._url("https://www.nyse.com/api/nyseservice/v1/corpax/?page=1")
    assert security._url("https://ftp.nyse.com/ShortData/Amexshvol/Amexshvol2026/file.txt")
    for url in ["http://ftp.nyse.com/ShortData/file.txt", "https://ftp.nyse.com/unreviewed/file.txt",
                "https://ftp.nyse.com.evil.test/ShortData/file.txt", "https://user@ftp.nyse.com/ShortData/file.txt"]:
        assert not security._url(url)


def test_share_conversion_is_an_explicit_supported_event_not_a_cancellation():
    reference = copy.deepcopy(security.load_reference())
    event = reference["events"][0]
    event["event_type"] = "security_conversion"
    assert security.validate_reference(reference) is reference
    reference["events"][0]["event_type"] = "invented_conversion"
    with pytest.raises(ValueError, match="unsupported security event type"):
        security.validate_reference(reference)


def test_goro_registration_conversion_and_first_exchange_session_are_distinct():
    reference = security.load_reference()
    events = {e["event_id"]: e for e in reference["events"]}
    conversion = events["GORO-old-public-equity-conversion-20260717"]
    trading = events["GORO-new-trading-start-20260720"]
    assert conversion["event_type"] == "security_conversion" and conversion["effective_date"] == "2026-07-17"
    assert trading["effective_date"] == "2026-07-20" and trading["effective_time"] == ""
    assert "not_exact_first_print" in trading["time_basis"]
    before = security.assess_security("GORO", "2026-07-16", cik="1160791")
    after = security.assess_security("GORO", "2026-07-21", cik="1515964")
    assert before["status"] == after["status"] == "documented_episode"
    assert before["security_line_id"] != after["security_line_id"]
    assert before["cusip"] == after["cusip"] == ""  # no trade-level CUSIP in venue files
    transition = security.assess_security("GORO", "2026-07-20", cik="1515964")
    assert transition["status"] == "transition_day"
    assert any(e["event_type"] == "trading_start" for e in transition["events"])
    assert security.assess_security("GORO", "2026-07-18")["status"] == "unknown"


def test_api_update_timestamp_never_becomes_original_publication_date():
    reference = security.load_reference()
    source = reference["sources"]["goro_nyse_corpax_20260720"]
    assert source["published_date"] == ""
    history = security.security_history("GORO", as_known_on="2026-07-20")
    assert "GORO-new-trading-start-20260720" not in set(history.event_id)
