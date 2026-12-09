import io
import json
import runpy
import sys
import zipfile
from pathlib import Path

import pandas as pd

import pytest

from ticker_afterlife.sources import ftd_collection


HEADER = "SETTLEMENT DATE|CUSIP|SYMBOL|QUANTITY (FAILS)|DESCRIPTION|PRICE\n"


def archive(text):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as target:
        target.writestr("observations.txt", HEADER + text)
    return stream.getvalue()


def test_collection_selection_uses_official_origin_and_advertised_dates():
    urls = [f"https://www.sec.gov/files/cnsfails2026{month:02}a.zip" for month in range(1, 11)]
    urls += ["https://www.sec.gov/files/cnsp_sec_fails_2004q2.zip",
             "https://other.example/cnsp_sec_fails_2004q2.zip", urls[0]]
    assert ftd_collection.select_archives(urls, start_year=2004, end_year=2004,
                                         recent_year=2026, recent_limit=2) == [
        "https://www.sec.gov/files/cnsp_sec_fails_2004q2.zip",
        "https://www.sec.gov/files/cnsfails202609a.zip",
        "https://www.sec.gov/files/cnsfails202610a.zip"]
    with pytest.raises(ValueError):
        ftd_collection.select_archives(urls, start_year=2006, end_year=2004)


def test_period_mismatch_preserves_diagnostic_but_returns_no_ingestible_rows():
    raw = archive("20040331|001234567|A|12|OLD CO|.\n20040401|001234567|A|15|OLD CO|.\n")
    frame, record = ftd_collection.inspect_archive(raw, source_url="https://www.sec.gov/cnsp_sec_fails_2004q1.zip",
                                                   retrieved_at="2026-11-14T00:00:00Z")
    assert frame is None
    assert record["disposition"] == "quarantined"
    assert record["diagnostic_valid_rows"] == 2
    assert record["out_of_period_rows"] == 1
    assert record["diagnostic_first_date"] == "2004-03-31"
    assert record["diagnostic_last_date"] == "2004-04-01"
    assert record["raw_outside_date_counts"] == {"2004-04-01": 1}
    assert record["raw_members"][0]["last_raw_date_line"][0] == "2004-04-01"
    assert len(record["sha256"]) == 64


def test_explicit_test_securities_are_preserved_in_observations_and_excluded_from_evidence():
    raw = archive("20100104|00006K018|TESTA|1500|CLOSEOUT TEST C#1|11\n"
                  "20100104|001234567|ABCD|12|A REAL ISSUER|.\n"
                  "20100107|001234567|ABCD|17|A REAL ISSUER|.\n")
    frame, record = ftd_collection.inspect_archive(raw, source_url="https://www.sec.gov/cnsfails201001a.zip",
                                                   retrieved_at="2026-11-14T00:00:00Z")
    assert len(frame) == 3
    assert record["explicit_test_rows_excluded_from_evidence"] == 1
    evidence = ftd_collection.compact_evidence(frame)
    assert evidence["ticker"].tolist() == ["ABCD"]
    assert evidence.iloc[0]["n_observations"] == 2
    assert evidence.iloc[0]["first_date"] == "2010-01-04"
    assert evidence.iloc[0]["last_date"] == "2010-01-07"
    assert evidence.iloc[0]["evidence_kind"] == "sparse_observation_span"
    assert evidence.iloc[0]["cik"] == ""
    assert evidence.iloc[0]["cusip"] == "001234567"
    assert evidence.iloc[0]["source_authority"] == "official_sec_download"
    assert "not trading dates" in evidence.iloc[0]["date_basis"]
    assert "persist after share cancellation" in evidence.iloc[0]["note"]


def test_malformed_archive_is_not_published_as_empty_success():
    frame, record = ftd_collection.inspect_archive(archive("broken footer\n"),
                                                   source_url="https://www.sec.gov/cnsfails201001a.zip",
                                                   retrieved_at="2026-11-14T00:00:00Z")
    assert frame is None
    assert record["disposition"] == "quarantined"
    assert "no valid observations" in record["validation_error"]


def test_offline_collection_retains_quarantine_and_writes_only_staged_valid_evidence(tmp_path, monkeypatch):
    from ticker_afterlife import config

    accepted = "cnsp_sec_fails_2004q2.zip"
    disputed = "cnsp_sec_fails_2004q1.zip"
    folder = tmp_path / "staging"
    folder.mkdir()
    (folder / "index.html").write_text("".join(
        f'<a href="https://www.sec.gov/files/{name}">file</a>' for name in [accepted, disputed]), encoding="utf-8")
    (folder / accepted).write_bytes(archive("20040402|001234567|REAL|12|REAL ISSUER|.\n"))
    (folder / disputed).write_bytes(archive("20040401|001234567|REAL|15|REAL ISSUER|.\n"))
    release = tmp_path / "release"
    release.mkdir()
    marker = release / "identity.parquet"
    marker.write_bytes(b"existing release must remain unchanged")
    monkeypatch.setattr(config, "OUT", release)
    monkeypatch.setattr(sys, "argv", ["collect_ftd_evidence.py", "--offline", "--folder", str(folder),
                                     "--start-year", "2004", "--end-year", "2004"])
    script = Path(__file__).resolve().parents[1] / "scripts" / "collect_ftd_evidence.py"
    runpy.run_path(str(script), run_name="__main__")
    summary = json.loads((folder / "collection_manifest.json").read_text(encoding="utf-8"))
    assert summary["accepted_archives"] == 1
    assert summary["quarantined_archives"] == 1
    assert summary["downloaded_bytes_this_run"] == 0
    assert (folder / disputed).exists()
    assert not (folder / f"{disputed}.observations.parquet").exists()
    proposal = pd.read_parquet(folder / "ftd_evidence_proposal.parquet")
    assert proposal["first_date"].tolist() == ["2004-04-02"]
    assert marker.read_bytes() == b"existing release must remain unchanged"
    assert sorted(p.name for p in release.iterdir()) == ["identity.parquet"]
    combine = script.with_name("summarize_ftd_collection.py")
    monkeypatch.setattr(sys, "argv", [str(combine), "--folder", str(folder)])
    runpy.run_path(str(combine), run_name="__main__")
    combined = pd.read_parquet(folder / "ftd_evidence_combined.parquet")
    assert combined["ticker"].tolist() == ["REAL"]
    assert "not trading dates" in combined.iloc[0]["date_basis"]
    monkeypatch.setattr(sys, "argv", [str(combine), "--folder", str(folder), "--publish-ftd-evidence"])
    runpy.run_path(str(combine), run_name="__main__")
    first_publish = (release / "ftd_evidence.parquet").read_bytes()
    assert len(pd.read_parquet(release / "ftd_evidence.parquet")) == 1
    runpy.run_path(str(combine), run_name="__main__")
    assert len(pd.read_parquet(release / "ftd_evidence.parquet")) == 1
    assert json.loads((release / "ftd_import_manifest.json").read_text())["added_rows"] == 0
    assert marker.read_bytes() == b"existing release must remain unchanged"
    (folder / accepted).write_bytes((folder / accepted).read_bytes() + b"tampered")
    with pytest.raises(ValueError, match="raw ZIP hash mismatch"):
        runpy.run_path(str(combine), run_name="__main__")
    assert (release / "ftd_evidence.parquet").read_bytes() == first_publish
