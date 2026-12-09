from ticker_afterlife.sec_additions import classify_security, parse_directory, validate_profile, verify_lead


def lead(ticker="BRK-B", cik="1067983", exchange="NYSE"):
    return {"ticker": ticker, "cik": cik, "name": "Berkshire Hathaway", "exchange": exchange,
            "observation_at_utc": "2026-11-15T02:04:29+00:00"}


def profile(ticker="BRK-B", cik=1067983, exchange="NYSE"):
    return {"cik": cik, "name": "BERKSHIRE HATHAWAY INC", "tickers": [ticker], "exchanges": [exchange]}


def test_native_cik_cannot_be_repaired_by_name():
    result = verify_lead(lead(), profile(cik=1), [], set())
    assert result["verification_status"] == "quarantined"
    assert result["reason"] == "native_CIK_mismatch_or_missing"


def test_existing_active_owner_conflict_is_quarantined():
    result = verify_lead(lead(), profile(), [], {"12345"})
    assert result["reason"] == "existing_active_canonical_CIK_conflict"


def test_former_name_does_not_create_current_ticker_association():
    doc = profile(ticker="OTHER")
    doc["formerNames"] = [{"name": "Berkshire Hathaway", "from": "2000-01-01"}]
    result = verify_lead(lead(), doc, [], set())
    assert result["reason"] == "ticker_not_in_current_native_profile"


def test_canonical_spelling_alias_preserves_native_cik():
    result = verify_lead(lead(), profile(ticker="BRK.B"), [], {"1067983"})
    assert result["ticker"] == "BRK.B"
    assert result["raw_ticker"] == "BRK-B"
    assert result["verification_status"] == "accepted_current_association"
    assert result["scope_status"] == "unknown_security_class"


def test_issuer_confirmation_does_not_certify_common_stock():
    result = verify_lead(lead(), profile(), [], set())
    assert result["sec_type"] == ""
    assert result["scope_status"] == "unknown_security_class"


def test_profile_parallel_arrays_must_align():
    doc = profile()
    doc["exchanges"] = []
    assert validate_profile(doc, "1067983") == "unaligned_native_ticker_exchange_arrays"


def test_native_null_exchange_is_unknown_not_a_malformed_issuer_profile():
    doc = profile()
    doc["exchanges"] = [None]
    assert validate_profile(doc, "1067983") is None
    result = verify_lead(lead(exchange=""), doc, [], set())
    assert result["verification_status"] == "accepted_current_association"
    assert result["native_exchange"] == ""


def test_null_native_venue_can_use_current_official_directory_confirmation():
    doc = profile()
    doc["exchanges"] = [None]
    directory = [{"exchange": "NYSE", "test_issue": "N", "sec_type": "CS",
                  "classification_basis": "rule_from_official_security_name",
                  "security_name": "Berkshire Common Stock", "directory_source": "otherlisted"}]
    result = verify_lead(lead(), doc, directory, set())
    assert result["verification_status"] == "accepted_current_association"
    assert result["native_exchange"] == ""
    assert result["resolved_exchange"] == "NYSE"


def test_preferred_and_fund_are_not_common_stock():
    assert classify_security("Bank Depositary Shares Each Representing Preferred Stock")[0] == "PFD"
    assert classify_security("Municipal Opportunity Fund Common Shares", "N")[0] == "FUND"
    assert classify_security("Fundamental Global Inc. Common Stock", "N")[0] == "CS"


def test_security_types_separate_warrant_right_unit_and_adr():
    for name, kind in [("Issuer Warrants", "WARRANT"), ("Issuer Rights", "RIGHT"),
                       ("Issuer Units", "UNIT"), ("Issuer American Depositary Shares", "ADRC")]:
        assert classify_security(name)[0] == kind
    assert classify_security("A common-looking name", "Y")[0] == "ETF"


def test_directory_retains_native_creation_line_without_invented_timezone():
    payload = b"Symbol|Security Name|Test Issue|ETF\nABC|ABC Common Stock|N|N\nFile Creation Time: 1114202616:00||||\n"
    rows, printed = parse_directory(payload, "nasdaqlisted")
    assert len(rows) == 1 and rows[0]["exchange"] == "NASDAQ"
    assert rows[0]["sec_type"] == "CS"
    assert printed.startswith("File Creation Time:")


def test_directory_venue_conflict_is_not_majority_voted_away():
    directory = [{"exchange": "NASDAQ", "test_issue": "N", "sec_type": "CS"}]
    result = verify_lead(lead(), profile(), directory, set())
    assert result["reason"] == "official_directory_exchange_conflict"


def test_profile_absence_is_a_failure_not_a_negative_company_label():
    result = verify_lead(lead(), None, [], set())
    assert result["verification_status"] == "quarantined"
    assert result["reason"] == "profile_unavailable_or_invalid_JSON"
