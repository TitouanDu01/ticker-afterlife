import json
import importlib.util
from pathlib import Path

import pandas as pd

from ticker_afterlife import api, historical, inventory, quality


def test_zero_confidence_is_uncertain_in_both_public_interfaces():
    identity = pd.DataFrame([{"ticker": "ABC", "cik": "123", "issuer_id": "123", "issuer_name": "ABC Inc",
        "valid_from": "2020-01-01", "valid_to": None, "valid_from_min": "2020-01-01", "valid_to_max": None,
        "confidence": 0.0}])
    answer = api.resolve("ABC", "2021-01-01", identity)
    assert answer["status"] == "uncertain"
    assert answer["reason"] == "zero_or_missing_confidence"
    assert answer["candidates"][0]["confidence"] == 0.0
    audited = api.audit(pd.DataFrame([{"ticker": "ABC", "date": "2021-01-01"}]), identity=identity)
    assert audited.loc[0, "ta_status"] == "uncertain"


def test_quality_gate_rejects_quarantined_source_votes():
    identity = pd.DataFrame([{"ticker": "ABC", "segment": 1, "cik": "123", "issuer_id": "123", "issuer_name": "ABC Inc",
        "valid_from": "2020-01-01", "valid_to": None, "valid_from_min": "2020-01-01", "valid_to_max": None,
        "confidence": .8, "is_active": True, "sources": "wb_sec_company_tickers", "n_sources": 1}])
    report = quality.audit_tables({"identity": identity, "quarantined_source_claims": pd.DataFrame({"source": ["wb_sec_company_tickers"]})})
    assert any(item["code"] == "quarantined_source_in_identity" for item in report["issues"])


def test_quarantined_directories_are_not_used_to_make_ml_labels(monkeypatch, tmp_path):
    source = Path(__file__).resolve().parents[1] / "scripts" / "evaluate.py"
    spec = importlib.util.spec_from_file_location("evaluate_source_policy_regression", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module.config, "RAW", tmp_path)
    monkeypatch.setattr(module.build, "source_assessments", lambda: {"wb_sec_company_tickers": {"status": "quarantined"}})
    called = []
    def load(source):
        called.append(source)
        return pd.DataFrame(columns=["ticker", "cik", "first_seen", "last_seen"])
    monkeypatch.setattr(module, "load_runs", load)
    assert module.confirmed_massive_snaps() == {}
    assert "sec_daily" in called
    assert "wb_sec_company_tickers" not in called


def test_quarantined_observation_dates_do_not_extend_identity_evidence(monkeypatch, tmp_path):
    from ticker_afterlife import build
    monkeypatch.setattr(build, "source_assessments", lambda: {"wb_sec_company_tickers": {"status": "quarantined"}})
    pd.DataFrame({"ticker": ["ABC"], "last_seen": ["2022-01-01"]}).to_parquet(tmp_path / "wb_sec_company_tickers.parquet")
    pd.DataFrame({"ticker": ["ABC"], "last_seen": ["2020-01-01"]}).to_parquet(tmp_path / "massive_hist.parquet")
    observations = inventory.load_observations(tmp_path)
    assert observations.last_seen.tolist() == ["2020-01-01"]


def test_csi_inactive_inventory_stays_unconfirmed_and_has_its_own_family():
    ident = pd.DataFrame(columns=["ticker", "issuer_id", "valid_from", "is_active", "sources"])
    evidence = pd.DataFrame([{"ticker": "OLD", "source": "csi_inventory", "first_date": "", "last_date": "",
                              "vendor_status": "vendor_inactive_unconfirmed", "name": "Old Company"}])
    row = inventory.build_universe(ident, evidence).iloc[0]
    assert row["vendor_inactive_unconfirmed"]
    assert not row["vendor_delisted_unconfirmed"]
    assert not row["has_resolved_identity"]
    assert row["source_families"] == "csi"
    assert inventory.source_family("rr_symbols") == "nasdaq"


def test_quarantined_source_retains_claim_without_confirming_cik(monkeypatch, tmp_path):
    for name in ("OUT", "RAW", "RUNS", "STATE"):
        path = tmp_path / name
        path.mkdir()
        monkeypatch.setattr(historical.config, name, path)
    p = historical.config.STATE / "source_assessments.json"
    p.write_text(json.dumps({"schema_version": 1, "sources": {"wb_sec_company_tickers": {
        "status": "quarantined", "reason": "Verified stale mapping", "assessed_date": "2026-11-12"}}}))
    pd.DataFrame([{"ticker": "GOOG", "cik": "1288776", "name": "Google Inc.",
                   "first_seen": "2017-08-28", "last_seen": "2018-05-04"}]).to_parquet(
                       historical.config.RUNS / "wb_sec_company_tickers.parquet", index=False)
    row = historical.build_evidence().iloc[0]
    assert row["cik"] == ""
    assert row["claimed_cik"] == "1288776"
    assert row["evidence_kind"] == "disputed_archived_directory_claim"
    assert "not issuer validity" in row["date_basis"]
