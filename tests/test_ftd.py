import io
import zipfile

import pandas as pd
import pytest

from ticker_afterlife.sources import ftd


HEADER = "SETTLEMENT DATE|CUSIP|SYMBOL|QUANTITY (FAILS)|DESCRIPTION|PRICE\n"


def zipped(**members):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        for name, value in members.items():
            archive.writestr(name, value)
    return buf.getvalue()


def test_ftd_dates_identifiers_and_rejected_rows():
    text = HEADER + ("20040202|001234567|BRK-B|12|OLD NAME|.\n"
                     "20040230|001234567|A|12|IMPOSSIBLE DATE|1.0\n"
                     "20040203|001234567|A|0|ZERO|1.0\n"
                     "20040203|1|A|1|BAD CUSIP|1.0\n"
                     "bad footer\n")
    rows = ftd.parse_text(text, source_url="https://www.sec.gov/example.zip", retrieved_at="2026-11-12")
    assert rows["date"].tolist() == ["2004-02-02"]
    assert rows["cusip"].tolist() == ["001234567"]
    assert rows["ticker"].tolist() == ["BRK.B"]
    assert rows.attrs["rejected_rows"] == 4


def test_ftd_zip_parses_every_text_member_and_deduplicates():
    a = HEADER + "20040202|001234567|A|12|OLD NAME|.\n"
    b = HEADER + "20040203|001234567|A|17|OLD NAME|2.0|\n"
    rows = ftd.parse_zip(zipped(**{"folder/a.txt": a, "b.TXT": a + b, "README.md": "ignore"}),
                         source_url="https://www.sec.gov/fails2004q1.zip", retrieved_at="2026-11-12")
    assert len(rows) == 2
    assert set(rows["source_member"]) == {"folder/a.txt", "b.TXT"}
    assert set(rows["date"]) == {"2004-02-02", "2004-02-03"}


def test_ftd_sparse_dates_are_not_listing_or_delisting_and_cusips_do_not_merge():
    text = HEADER + ("20040202|001234567|S|12|OLD NAME|.\n"
                     "20040220|001234567|S|12|OLD NAME|.\n"
                     "20040223|901234567|S|12|NEW NAME|.\n")
    result = ftd.evidence(ftd.parse_text(text, source_url="archive.zip", retrieved_at="2026-11-12"))
    assert len(result) == 2
    assert set(result["evidence_kind"]) == {"sparse_observation_span"}
    assert result.iloc[0]["n_observations"] == 2
    assert result.iloc[0]["first_date"] == "2004-02-02"
    assert result.iloc[0]["last_date"] == "2004-02-20"
    assert result["cik"].eq("").all()
    assert result["note"].str.contains("Absence is not a delisting", regex=False).all()


def test_ftd_archive_discovery_enforces_sec_origin_and_year_range():
    html = ("<a href='/files/data/fails-deliver-data/cnsfails202610a.zip'>a</a>"
            "<a href='/foia/docs/failsdata/cnsfails2004q1.zip'>b</a>"
            "<a href='https://evil.example/cnsfails202610a.zip'>c</a>"
            "<a href='/other2026.zip'>d</a>"
            "<a href='/files/data/fails-deliver-data/cnsfails202510b.zip'>e</a>")
    assert ftd.archive_links(html, start_year=2026, end_year=2026) == [
        "https://www.sec.gov/files/data/fails-deliver-data/cnsfails202610a.zip"]
    assert len(ftd.archive_links(html, start_year=2004, end_year=2026)) == 3


def test_ftd_empty_or_oversized_archive_is_rejected(monkeypatch):
    with pytest.raises(ValueError, match="no text"):
        ftd.parse_zip(zipped(**{"readme.md": "data elsewhere"}))
    with pytest.raises(ValueError, match="no valid"):
        ftd.parse_zip(zipped(**{"empty.txt": HEADER}))
    monkeypatch.setattr(ftd, "MAX_MEMBER_BYTES", 1)
    with pytest.raises(ValueError, match="size limit"):
        ftd.parse_zip(zipped(**{"data.txt": HEADER}))


def test_ftd_empty_evidence_retains_schema():
    assert ftd.evidence(pd.DataFrame()).columns.tolist() == ftd.EVIDENCE_COLS


def test_ftd_archive_dates_must_match_stated_month_and_quarter():
    assert ftd.archive_period("https://www.sec.gov/cnsfails202602b.zip") == ("2026-02-15", "2026-02-28")
    assert ftd.archive_period("https://www.sec.gov/cnsfails2004q1.zip") == ("2004-01-01", "2004-03-31")
    content = zipped(**{"data.txt": HEADER + "20040202|001234567|A|12|OLD NAME|.\n"})
    with pytest.raises(ValueError, match="outside"):
        ftd.parse_zip(content, source_url="https://www.sec.gov/cnsfails202610a.zip")


def test_ftd_legacy_underscore_archive_names_enforce_real_quarter_bounds():
    source = "https://www.sec.gov/files/data/fails-deliver-data/cnsp_sec_fails_2004q1.zip"
    assert ftd.archive_period(source) == ("2004-01-01", "2004-03-31")
    assert ftd.archive_period("https://www.sec.gov/cnsp_sec_fails_200408.zip") == ("2004-08-01", "2004-08-31")
    content = zipped(**{"data.txt": HEADER + "20040401|001234567|A|12|OLD NAME|.\n"})
    with pytest.raises(ValueError, match="outside"):
        ftd.parse_zip(content, source_url=source)


def test_ftd_recovers_embedded_description_delimiters_without_guessing_punctuation():
    raw = HEADER + ("20040802|001234567|BAMM|20|BAM| ENTMT INC|1.25\n"
                    "20040802|901234567|BRVO|21|BRAVO| FOODS| INTERNATIONAL CP|.\n")
    frame = ftd.parse_text(raw)
    assert frame["name"].tolist() == ["BAM| ENTMT INC", "BRAVO| FOODS| INTERNATIONAL CP"]
    assert frame["parse_quality"].eq("description_delimiter_recovered").all()
    assert frame.attrs["recovered_description_rows"] == 2
    assert frame.attrs["rejected_rows"] == 0
    assert "!" not in " ".join(frame["name"])


def test_ftd_does_not_recover_ambiguous_extra_fields_and_records_zip_recovery_count():
    bad = HEADER + "20040802|001234567|A|20|NAME|MIDDLE|NOT_A_PRICE\n"
    assert ftd.parse_text(bad).empty
    good = HEADER + "20040802|001234567|A|20|NAME|WITH PIPE|1.2|\n"
    frame = ftd.parse_zip(zipped(**{"data.txt": good}), source_url="https://www.sec.gov/cnsp_sec_fails_2004q3.zip")
    assert frame.attrs["recovered_description_rows"] == 1
    assert frame.iloc[0]["name"] == "NAME|WITH PIPE"


def test_ftd_second_half_accepts_observed_day15_boundary_without_accepting_wrong_half_or_month():
    # Real SEC ZIPs cnsfails202010b, cnsfails202106b and cnsfails202609b
    # begin on the 15th. Their exact row dates must survive this guard.
    content = zipped(**{"data.txt": HEADER + "20210615|001234567|A|12|ISSUER|.\n"})
    rows = ftd.parse_zip(content, source_url="https://www.sec.gov/cnsfails202106b.zip")
    assert rows["date"].tolist() == ["2021-06-15"]
    too_early = zipped(**{"data.txt": HEADER + "20210614|001234567|A|12|ISSUER|.\n"})
    with pytest.raises(ValueError, match="outside"):
        ftd.parse_zip(too_early, source_url="https://www.sec.gov/cnsfails202106b.zip")
    wrong_month = zipped(**{"data.txt": HEADER + "20210701|001234567|A|12|ISSUER|.\n"})
    with pytest.raises(ValueError, match="outside"):
        ftd.parse_zip(wrong_month, source_url="https://www.sec.gov/cnsfails202106b.zip")
