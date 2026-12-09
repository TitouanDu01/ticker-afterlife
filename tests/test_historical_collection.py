"""Collection boundaries, evidence-only scope and failed-attempt preservation."""
import hashlib
import importlib.util
import json
from pathlib import Path

import pandas as pd
import pytest


def collector():
    spec = importlib.util.spec_from_file_location("historical_collection_test", Path(__file__).parents[1] / "scripts" / "collect_historical_documents.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def cached_notice(stage, number="90-88"):
    # Synthetic fixture; it does not assert this real-world notice's contents.
    raw = (f'<html><main><p>Notice To Members {number}</p>'
           '<time datetime="1990-12-01T12:00:00Z">Publication</time>'
           '<p>As of November 13, 1990, these issues joined the Nasdaq National Market:</p>'
           '<table><tr><th>Symbol</th><th>Company</th><th>Entry Date</th></tr>'
           '<tr><td>NEW</td><td>Synthetic Example Corporation</td><td>11/2/90</td></tr>'
           '</table></main></html>').encode()
    filename = f"nasd_{number}.html"
    (stage / filename).write_bytes(raw)
    (stage / (filename + ".acquisition.json")).write_text(json.dumps({
        "source_url": "https://www.finra.org/rules-guidance/notices/" + number,
        "retrieved_at": "2026-11-14T13:00:00+00:00", "http_status": 200,
        "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw), "raw_file": filename,
    }))


def test_offline_notice_only_run_excludes_old_documents_and_inventory(tmp_path):
    stage = tmp_path / "stage"
    stage.mkdir()
    cached_notice(stage)
    # A corrupt prior document must not even be parsed after explicit exclusion.
    (stage / "nasd_84-59.html").write_bytes(b"not a valid source")
    baseline = tmp_path / "baseline.parquet"
    pd.DataFrame({"ticker": ["OLD"]}).to_parquet(baseline, index=False)
    manifest = collector().main(["--offline", "--skip-mail", "--notice", "90-88",
        "--notice", "84-59", "--exclude-notice", "84-59", "--stage", str(stage), "--baseline", str(baseline)])
    assert manifest["accepted_claims"] == 1
    assert manifest["claims_by_source"] == {"nasd_nms_notice": 1}
    assert manifest["novelty"]["symbols"] == ["NEW"]
    assert manifest["bounded_notice_urls"] == ["https://www.finra.org/rules-guidance/notices/90-88"]
    assert manifest["mail_inventory_skipped"]
    output = pd.read_parquet(stage / "proposed_historical_evidence.parquet")
    assert output.cik.eq("").all()
    assert output.first_date.tolist() == ["1990-12-01"]
    assert output.announced_effective_date.tolist() == ["1990-11-02"]


def test_empty_offline_attempt_retains_dispositions_without_replacing_evidence(tmp_path):
    original = b"existing reviewed output is preserved"
    (tmp_path / "proposed_historical_evidence.parquet").write_bytes(original)
    with pytest.raises(SystemExit, match="No accepted"):
        collector().main(["--offline", "--skip-mail", "--notice", "90-88", "--stage", str(tmp_path)])
    attempt = json.loads((tmp_path / "collection_attempt.json").read_text())
    assert attempt["status"] == "no_accepted_claims"
    assert attempt["request_log"][0]["outcome"] == "offline_cache_missing_or_unverified"
    assert (tmp_path / "proposed_historical_evidence.parquet").read_bytes() == original


def test_first_rate_limit_stops_host_without_requesting_inventory_or_next_notice(tmp_path, monkeypatch):
    module = collector()
    requested = []

    class Response:
        status_code = 429
        headers = {"Retry-After": "120"}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

    class Session:
        headers = {}

        def get(self, url, **kwargs):
            requested.append(url)
            return Response()

    monkeypatch.setattr(module.requests, "Session", Session)
    monkeypatch.setattr(module.time, "sleep", lambda seconds: None)
    with pytest.raises(SystemExit, match="No accepted"):
        module.main(["--skip-mail", "--notice", "90-88", "--notice", "91-87", "--stage", str(tmp_path)])
    assert requested == ["https://www.finra.org/rules-guidance/notices/90-88"]
    attempt = json.loads((tmp_path / "collection_attempt.json").read_text())
    assert attempt["request_log"][0]["http_status"] == 429
    assert attempt["request_log"][0]["retry_after"] == "120"
    assert attempt["request_log"][1]["outcome"] == "skipped_after_host_block"
    assert not (tmp_path / "proposed_historical_evidence.parquet").exists()


def test_tampered_offline_cache_is_rejected_and_not_recast_as_new_evidence(tmp_path):
    cached_notice(tmp_path)
    with (tmp_path / "nasd_90-88.html").open("ab") as stream:
        stream.write(b"tampered")
    with pytest.raises(SystemExit, match="No accepted"):
        collector().main(["--offline", "--skip-mail", "--notice", "90-88", "--stage", str(tmp_path)])
    attempt = json.loads((tmp_path / "collection_attempt.json").read_text())
    assert [row["outcome"] for row in attempt["request_log"]] == ["cache_metadata_mismatch", "offline_cache_missing_or_unverified"]
    assert not (tmp_path / "proposed_historical_evidence.parquet").exists()


def test_independent_validator_reproduces_cells_novelty_and_source_reparse(tmp_path):
    stage = tmp_path / "stage"
    stage.mkdir()
    cached_notice(stage)
    baseline = tmp_path / "baseline.parquet"
    pd.DataFrame({"ticker": ["OLD"]}).to_parquet(baseline, index=False)
    collector().main(["--offline", "--skip-mail", "--notice", "90-88", "--stage", str(stage), "--baseline", str(baseline)])
    spec = importlib.util.spec_from_file_location("historical_validator_test", Path(__file__).parents[1] / "scripts" / "validate_historical_collection.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = module.validate(stage, baseline)
    assert result["status"] == "PASS"
    assert result["independent_raw_locator_checks"] == 1
    assert result["explicit_numeric_date_checks"] == 1
    assert result["net_new_symbols"] == 1
    # Even refreshing the output SHA cannot hide facts altered after parsing.
    path = stage / "historical_document_facts.parquet"
    altered = pd.read_parquet(path)
    altered.loc[0, "name"] = "Altered issuer name"
    altered.to_parquet(path, index=False)
    manifest = json.loads((stage / "manifest.json").read_text())
    for record in manifest["outputs"]:
        if record["path"] == path.name:
            record.update(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), bytes=path.stat().st_size)
    (stage / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="Reparsed facts differ"):
        module.validate(stage, baseline)


def test_validator_preserves_multiple_disjoint_prior_caches_without_double_counting(tmp_path):
    baseline = tmp_path / "baseline.parquet"
    pd.DataFrame({"ticker": ["OLD"]}).to_parquet(baseline, index=False)
    stages = []
    for number in ["90-87", "90-88", "90-89"]:
        stage = tmp_path / number
        stage.mkdir()
        cached_notice(stage, number)
        collector().main(["--offline", "--skip-mail", "--notice", number, "--stage", str(stage), "--baseline", str(baseline)])
        stages.append(stage)
    spec = importlib.util.spec_from_file_location("multiple_prior_validator_test", Path(__file__).parents[1] / "scripts" / "validate_historical_collection.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = module.validate(stages[2], baseline, stages[0], [stages[1]])
    assert result["prior_freeze"]["unchanged_prior_fact_signatures"] == 2
    assert len(result["prior_freeze"]["stages"]) == 2
    with pytest.raises(ValueError, match="same prior frozen cache twice"):
        module.validate(stages[2], baseline, stages[0], [stages[0]])
    with pytest.raises(ValueError, match="repeats previously accepted"):
        module.validate(stages[2], baseline, stages[2])


def test_validator_flags_past_schedule_without_rewriting_printed_clocks(tmp_path):
    stage = tmp_path / "stage"
    stage.mkdir()
    cached_notice(stage)
    path = stage / "nasd_90-88.html"
    raw = path.read_bytes().replace(b"these issues joined", b"these issues are scheduled to join")
    path.write_bytes(raw)
    meta_path = stage / "nasd_90-88.html.acquisition.json"
    metadata = json.loads(meta_path.read_text())
    metadata.update(sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw))
    meta_path.write_text(json.dumps(metadata))
    baseline = tmp_path / "baseline.parquet"
    pd.DataFrame({"ticker": ["OLD"]}).to_parquet(baseline, index=False)
    collector().main(["--offline", "--skip-mail", "--notice", "90-88", "--stage", str(stage), "--baseline", str(baseline)])
    spec = importlib.util.spec_from_file_location("chronology_validator_test", Path(__file__).parents[1] / "scripts" / "validate_historical_collection.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = module.validate(stage, baseline)
    assert result["source_chronology_flags"] == [{"document_id": "nasd_90-88", "published_date": "1990-12-01",
        "announced_effective_date": "1990-11-02", "claim_type": "prospective_nms_designation_claim", "claims": 1}]
    proposal = pd.read_parquet(stage / "proposed_historical_evidence.parquet")
    assert proposal.first_date.tolist() == ["1990-12-01"]
    assert proposal.announced_effective_date.tolist() == ["1990-11-02"]
