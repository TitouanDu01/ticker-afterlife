"""The small collectors of the daily job: they must find the new files and never lose what is already read."""
import gzip
import io
import sys
import urllib.error
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "research" / "ticker_reuse")]

import collect_form_d as fd  # noqa: E402

FILING = {"accession": "", "cik": 1, "name": "ALPHA", "file_date": pd.Timestamp("2026-03-31"), "form": "D", "industry": "", "revenue_range": "",
          "amount_sold": 1.0, "offering_amount": 1.0, "state": "NY"}


def filings(names, day):
    d = pd.DataFrame([{**FILING, "accession": n, "file_date": pd.Timestamp(day)} for n in names])
    return d.assign(cik=d["cik"].astype("Int64"))


def test_form_d_files_are_found_in_the_new_folder_of_the_sec(tmp_path, monkeypatch):
    asked = []

    def urlopen(request, timeout):
        asked.append(request.full_url)
        if "/datastandardsinnovation/" in request.full_url and request.full_url.endswith("2026q2_d.zip"):
            return io.BytesIO(b"zip")
        raise urllib.error.HTTPError(request.full_url, 404, "not found", None, None)

    monkeypatch.setattr(fd, "RAW", tmp_path)
    monkeypatch.setattr(fd, "PAUSE", 0)
    monkeypatch.setattr(fd, "_headers", dict)
    monkeypatch.setattr(fd.urllib.request, "urlopen", urlopen)
    assert fd.fetch(2026, 2).read_bytes() == b"zip"
    assert fd.fetch(2026, 4) is None                     # a quarter that is nowhere: skipped, no error
    assert len(set(asked)) == len(asked)


def test_the_form_d_table_stays_the_same_when_nothing_is_new(tmp_path, monkeypatch):
    out, names = tmp_path / "form_d.parquet", [f"{i:04d}" for i in range(400)]
    saved = filings(names[::-1], "2026-03-31")
    saved.to_parquet(out, index=False)
    before = out.read_bytes()
    monkeypatch.setattr(fd, "RAW", tmp_path / "raw")
    monkeypatch.setattr(fd, "fetch", lambda y, q: tmp_path if (y, q) == (2026, 1) else None)
    monkeypatch.setattr(fd, "parse", lambda path: filings(names, "2026-03-31"))
    monkeypatch.setattr(sys, "argv", ["collect_form_d.py", "--new", "--out", str(out)])
    fd.main()
    assert out.read_bytes() == before


@pytest.fixture
def newcomers(tmp_path, monkeypatch):
    cn = pytest.importorskip("collect_newcomers")
    form = sorted(cn.PUBLIC_FORMS)[0]
    line = f"{form:<12}{'ALPHA CORP':<62}{'1234':<12}2026-12-30  edgar/a.txt"

    def get(url, headers):
        if "/2026/QTR4/" in url:
            return SimpleNamespace(content=gzip.compress(line.encode()))
        raise cn.http.FetchError(f"GET {url} failed: HTTP 403")

    known = tmp_path / "registrants.parquet"
    pd.DataFrame({"cik": ["1"]}).to_parquet(known)
    monkeypatch.setattr(cn, "KNOWN", known)
    monkeypatch.setattr(cn, "OUT", tmp_path / "newcomers.parquet")
    monkeypatch.setattr(cn.http, "get", get)
    monkeypatch.setattr(cn.config, "sec_user_agent", lambda: "test")
    pd.DataFrame({"cik": ["7"], "first_day": ["2026-12-01"], "name": ["OLDER"]}).to_parquet(cn.OUT, index=False)

    def on(day):
        monkeypatch.setattr(cn.pd.Timestamp, "today", classmethod(lambda cls: pd.Timestamp(day)), raising=False)
        cn.main()
        return pd.read_parquet(cn.OUT)["name"].tolist()

    return cn, on


def test_new_companies_of_december_are_saved_before_the_first_index_of_january(newcomers):
    _, on = newcomers
    assert on("2027-01-01") == ["OLDER", "ALPHA CORP"]


def test_a_refusal_later_in_the_quarter_is_an_error(newcomers):
    cn, on = newcomers
    with pytest.raises(cn.http.FetchError):
        on("2027-02-10")


def test_a_quarter_that_fails_is_asked_again_the_next_day(tmp_path, monkeypatch):
    """The next run starts at the last saved filing: Q3 must wait until Q2 is there."""
    out, broken = tmp_path / "form_d.parquet", {(2026, 2)}
    filings(["a"], "2026-03-31").to_parquet(out, index=False)
    monkeypatch.setattr(fd, "RAW", tmp_path / "raw")
    monkeypatch.setattr(fd, "quarters", lambda today: [(2026, 1), (2026, 2), (2026, 3)])
    monkeypatch.setattr(fd, "fetch", lambda y, q: None if (y, q) in broken else (y, q))
    monkeypatch.setattr(fd, "parse", lambda yq: filings([f"q{yq[1]}"], f"{yq[0]}-{3 * yq[1]:02d}-28"))
    monkeypatch.setattr(sys, "argv", ["collect_form_d.py", "--new", "--out", str(out)])
    fd.main()
    assert set(pd.read_parquet(out)["accession"]) == {"a", "q1"}
    broken.clear()
    fd.main()
    assert set(pd.read_parquet(out)["accession"]) == {"a", "q1", "q2", "q3"}
