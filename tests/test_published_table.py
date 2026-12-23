"""Someone who only installs the package has no data/release: the API reads the published table."""
import re
from pathlib import Path

import pandas as pd
import pytest

from ticker_afterlife import api, config

ROOT = Path(__file__).resolve().parents[1]
COLUMNS = ["ticker", "cik", "issuer_id", "issuer_name", "valid_from", "valid_to", "is_active", "confidence"]


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    """A workspace without data/release, as after a fresh install."""
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(config, "OUT", tmp_path / "data" / "release")
    api._download_published.cache_clear()
    yield tmp_path
    api._download_published.cache_clear()


def published(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([["S", "319256", "319256", "SEARS ROEBUCK CO", "1984-01-01", "2005-03-24", False, .6],
                  ["S", "1583708", "1583708", "SentinelOne, Inc.", "2021-06-30", "", True, .9],
                  ["NA", "1872302", "1872302", "Nano Labs Ltd", "2022-07-12", "", True, .9]],
                 columns=COLUMNS).to_csv(path, index=False)
    return path


def test_falls_back_to_the_table_published_with_the_site(workspace):
    published(workspace / "site" / "files" / "stock_periods.csv.gz")
    answer = api.resolve("S", "2004-06-01")
    assert (answer["status"], answer["issuer_name"], answer["cik"]) == ("ok", "SEARS ROEBUCK CO", "319256")
    assert api.resolve("S", "2024-06-03")["valid_to"] is None
    assert api.resolve("S", "2010-06-01")["status"] == "unknown"
    assert api.history("S")["issuer_name"].tolist() == ["SEARS ROEBUCK CO", "SentinelOne, Inc."]
    assert api.issuer(1583708)["ticker"].tolist() == ["S"]


def test_ticker_na_is_not_read_as_a_missing_value(workspace):
    published(workspace / "site" / "files" / "stock_periods.csv.gz")
    assert api.resolve("NA", "2024-06-03")["issuer_name"] == "Nano Labs Ltd"


def test_audit_works_on_the_published_table(workspace):
    published(workspace / "site" / "files" / "stock_periods.csv.gz")
    prices = pd.DataFrame({"ticker": ["S", "S", "NA"], "date": ["2004-06-01", "2024-06-03", "2024-06-03"]})
    audited = api.audit(prices)
    assert audited["ta_flag"].tolist() == ["mixed_issuers", "mixed_issuers", "ok"]
    assert api.audit_report(audited)["ticker"].tolist() == ["S"]


def test_downloads_the_table_when_there_is_no_site_folder(workspace, monkeypatch):
    monkeypatch.setattr(api, "PUBLISHED_URL", published(workspace / "elsewhere" / "stock_periods.csv.gz").as_uri())
    assert api.resolve("S", "2004-06-01")["issuer_name"] == "SEARS ROEBUCK CO"


def test_says_which_file_is_missing_when_the_download_fails(workspace, monkeypatch):
    monkeypatch.setattr(api, "PUBLISHED_URL", (workspace / "nothing.csv.gz").as_uri())
    with pytest.raises(FileNotFoundError, match="no local identity table"):
        api.load()


def test_a_local_release_is_preferred_and_an_explicit_path_is_never_replaced(workspace):
    source = published(workspace / "site" / "files" / "stock_periods.csv.gz")
    config.OUT.mkdir(parents=True)
    pd.read_csv(source, dtype={"cik": str}).assign(issuer_name="LOCAL BUILD").to_parquet(config.OUT / "identity.parquet")
    assert api.resolve("S", "2004-06-01")["issuer_name"] == "LOCAL BUILD"
    with pytest.raises(FileNotFoundError):
        api.load(str(workspace / "typo.parquet"))


def test_known_cases_are_right_in_the_published_table():
    """Famous ticker/date pairs, checked against the file people download."""
    table = api._read_csv(ROOT / "site" / "files" / "stock_periods.csv.gz")
    wrong = []
    for case in pd.read_csv(ROOT / "tests" / "known_cases.csv").itertuples(index=False):
        answer = api.resolve(case.ticker, case.date, table)
        if answer["status"] != "ok" or not re.search(case.expected_name_regex, answer["issuer_name"].upper()):
            wrong.append((case.ticker, case.date, answer.get("issuer_name", answer["status"])))
    assert wrong == []
