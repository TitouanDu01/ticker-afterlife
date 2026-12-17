import importlib.util
import sys
from pathlib import Path

import pandas as pd
import pytest

from ticker_afterlife.sources.fraser_quality import full_name_key, noise_reason


@pytest.mark.parametrize("name", [
    "Formerly the Bank Sc Quotation Section", "Formerly the Bank and Quotation Section",
    "Federal Reserve Bank of St. Louis", "Digitized for FRASER", "https fraser.stlouisfed.org",
    "New York Stock Exchange", "INDEX TO GENERAL QUOTATIONS", "For footnotes, see page",
    "Prices are as of Friday, November", "Opening or Opening or Closing or", "Aggregate",
    "October Jan", "November", "1st preferred", "Class B", "Certificates of deposit",
    "Without warrants", "1st mtge 3 s", "Common", "Corp", "In Since",
    "Allegheny Ludlum Steel Corp Anheuser Busch Inc",
])
def test_fraser_rejects_clear_repeated_noise(name):
    assert noise_reason(name)


@pytest.mark.parametrize("name", [
    "American Telephone & Telegraph Co", "New York Central Railroad Co", "First National Bank",
    "Federal Reserve Corporation", "May Department Stores Co", "Insurance Company of New York",
    "General Electric Company", "Ames Department Stores, Inc", "Lone Star Gas Corp",
    "American Bank and Trust Company", "United States Steel Corporation", "B. F. Goodrich Co., Inc.",
])
def test_fraser_preserves_plausible_whole_company_names(name):
    assert noise_reason(name) == ""


def test_fraser_full_name_key_does_not_drop_identity_words():
    assert full_name_key("A. B. & Co., Inc.") == "A B AND CO INC"
    assert full_name_key("American Widgets Inc") != full_name_key("Widgets Inc")
    assert full_name_key("New York Central Co") != full_name_key("York Central Co")
    assert full_name_key("Widgets Company") != full_name_key("Widgets Inc")


def builder():
    spec = importlib.util.spec_from_file_location("test_fraser_builder", Path(__file__).resolve().parents[1] / "scripts/build_fraser.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_fraser_streaming_counts_months_and_spelling_modes(tmp_path):
    build = builder()
    paths = []
    for number, month in enumerate(["195001", "195001", "195002", "195003"]):
        name = "American Widgets Co." if number else "American Widgets Co"
        frame = pd.DataFrame({"issue": [month + "XX"] * 3, "section": ["NYSE", "NYSE", "NYSE_BONDS"],
                              "name": [name, "Digitized for FRASER", "American Bond Co"]})
        path = tmp_path / f"{number}.parquet"
        frame.to_parquet(path)
        paths.append(path)
    rows, report = build.collect(paths, progress=False)
    assert len(rows) == 1
    assert rows.iloc[0]["n_issues"] == 3
    assert rows.iloc[0]["printed_name"] == "American Widgets Co."
    assert report["input_rows"] == 12
    assert report["accepted_candidate_rows"] == 4
    assert report["rejection_counts"] == {"publication_footer": 4, "bond_section": 4}


def test_fraser_full_name_candidates_remain_unconfirmed_and_ambiguous_keys_do_not_link():
    build = builder()
    spans = pd.DataFrame({"key": ["AMERICAN WIDGETS CO", "WIDGETS CO", "AMBIGUOUS CORP"], "section": ["NYSE"] * 3})
    refs = pd.DataFrame({"key": ["WIDGETS CO", "AMBIGUOUS CORP", "AMBIGUOUS CORP"],
                         "ref": ["sec"] * 3, "id": ["123", "456", "789"]})
    linked = build.link_candidates(spans, refs)
    assert linked["candidate_cik"].tolist() == ["", "123", ""]
    assert linked["cik"].eq("").all()
    assert linked["link_status"].tolist() == ["unlinked", "name_only_candidate", "unlinked"]
