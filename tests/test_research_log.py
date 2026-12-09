import json

import pytest

from ticker_afterlife import research_log as log


def entry(**kwargs):
    return {"question": "Does this file contain equity tickers?", "action": "Inspected source schema",
            "outcome": "Contains company names only", "status": "rejected", **kwargs}


def test_append_preserves_existing_bytes_and_verifies_chain(tmp_path):
    path = tmp_path / "research.jsonl"
    first = log.append_entries(path, [entry(record_origin="retrospective")])
    original = path.read_bytes()
    log.append_entries(path, [entry(status="open", outcome="A new source remains untested")])
    assert path.read_bytes().startswith(original)
    rows = log.read_entries(path)
    assert len(rows) == 2 and rows[1]["previous_hash"] == first[0]["entry_hash"]
    assert rows[1]["id"] == "R000002"
    assert "retrospective" in log.render(rows)


def test_tampering_is_detected_before_any_further_append(tmp_path):
    path = tmp_path / "research.jsonl"
    log.append_entries(path, [entry()])
    path.write_text(path.read_text().replace("company names only", "all stock tickers"))
    with pytest.raises(ValueError, match="hash chain"):
        log.append_entries(path, [entry()])


@pytest.mark.parametrize("url", ["https://example.com/?apikey=private", "https://user:password@example.com/x"])
def test_credential_urls_rejected_and_batch_is_not_partially_written(tmp_path, url):
    path = tmp_path / "research.jsonl"
    with pytest.raises(ValueError, match="credential"):
        log.append_entries(path, [entry(), entry(source_urls=[url])])
    assert not path.exists()


def test_invalid_status_rejected(tmp_path):
    with pytest.raises(ValueError, match="status"):
        log.append_entries(tmp_path / "research.jsonl", [entry(status="probably groundbreaking")])
