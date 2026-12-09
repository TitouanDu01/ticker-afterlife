import pytest

from ticker_afterlife.sec_additions import classify_security
from ticker_afterlife.quarantine_review import current_2026_directory_venue, registered_row_match


def test_unit_composition_does_not_classify_component_warrant_or_right():
    for name in ["Issuer Units, each consisting of one ordinary share and one-third of one redeemable warrant",
                 "Units each consisting of one share and one right"]:
        assert classify_security(name)[0] == "UNIT"
    assert classify_security("Issuer Warrants to purchase one ordinary share")[0] == "WARRANT"


def test_scoped_symbol_alias_requires_registered_class():
    result = registered_row_match(["Common Stock Purchase Warrants", "UACW", "NYSE American LLC"], "UAC.WS", "WARRANT")
    assert result["exchange"] == "NYSE American"
    assert registered_row_match(["Common Stock", "UACW", "NYSE American LLC"], "UAC.WS", "WARRANT") is None


def test_preferred_alias_and_whitespace_are_scoped_to_table():
    result = registered_row_match(["Preferred Shares", "GLU Pr B", "NYSE American"], "GLU.PRB", "PFD")
    assert result["native_printed_symbol"] == "GLU Pr B"
    assert registered_row_match(["Common Stock", "GLU Pr B", "NYSE American"], "GLU.PRB", "PFD") is None


def test_whole_symbol_not_substring_or_combined_cell():
    assert registered_row_match(["Warrants", "ABC BESSWS", "NYSE American"], "BESS.WS", "WARRANT") is None


def test_current_f_code_is_txse_not_nyse_texas_and_not_historical():
    assert current_2026_directory_venue("F", observation_date="2026-11-15") == "TXSE"
    assert current_2026_directory_venue("M", observation_date="2026-11-15") == "NYSE Texas"
    with pytest.raises(ValueError):
        current_2026_directory_venue("F", observation_date="2007-11-15")


def test_unit_registered_row_keeps_its_own_type():
    assert registered_row_match(["Units, each consisting of one share and one warrant", "TONT U", "NYSE American"], "TONT.U", "UNIT")
    assert registered_row_match(["Warrants", "TONT U", "NYSE American"], "TONT.U", "UNIT") is None
