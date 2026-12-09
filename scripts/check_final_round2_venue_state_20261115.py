"""Integrator's final read-only comparison of the applied venue-clock followup."""
import hashlib
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "data/validation/latest_venue_round2_20261115"

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p): return json.loads(p.read_text(encoding="utf-8"))

def main():
    before = pd.read_parquet(STAGE / "before_followup/release/identity.parquet")
    after = pd.read_parquet(ROOT / "data/release/identity.parquet")
    allowed = ["exchange", "exchange_group", "scope"]
    pd.testing.assert_frame_equal(before.drop(columns=allowed), after.drop(columns=allowed))
    actual = after.exchange.ne(before.exchange)
    expected = {("HOFF", "1051431"), ("NVIV", "1292519")}
    assert set(after.loc[actual, ["ticker", "cik"]].itertuples(index=False, name=None)) == expected
    choices = {"AAII": ("1013243", "OTC", "2005-05-10"), "HOFF": ("1051431", "NASDAQ", "2006-07-20"),
        "MCEL": ("1114872", "OTC", "2008-07-24"), "NVIV": ("1292519", "NASDAQ", "2024-01-02"),
        "UCBH": ("1061580", "OTC", "2009-11-18"), "DMPI": ("1498382", "NASDAQ", "2020-07-02")}
    contract = load(STAGE / "venue_contract.json")
    for row in contract["decisions"]:
        assert (row["cik"], row["selected_exchange"], row["native_last_seen"]) == choices[row["ticker"]]
        own = after[(after.ticker == row["ticker"]) & (after.cik == row["cik"])]
        assert len(own) == 1 and own.iloc[0].exchange == row["selected_exchange"]
    followup = load(STAGE / "followup_restatement.json")
    assert followup["passed"] and not followup["skipped_pairs"] and all(followup["fingerprint_matches"].values())
    for rel, expected_hash in followup["after_hashes"].items():
        if rel.endswith("quality_report.json"):
            continue  # quality was rerun with a fresh audit timestamp
        assert sha(ROOT / "data" / rel) == expected_hash
    exported = pd.read_csv(ROOT / "data/release/identity.csv.gz", dtype=str, keep_default_na=False)
    assert exported.equals(after.fillna("").astype(str))
    core = pd.read_parquet(ROOT / "data/release/nyse_nasdaq_stocks.parquet")
    pd.testing.assert_frame_equal(core, after[after.scope.eq("nyse_nasdaq_stock")].reset_index(drop=True))
    quality = load(ROOT / "data/release/quality_report.json")
    assert quality["passed"] and quality["errors"] == 0
    checks = load(ROOT / "data/validation/continuation_round2_20261115/latest_checks.json")
    assert checks["passed"] and checks["tests"] == 702 and checks["test_failures"] == 0
    receipt = {"passed": True, "actor": "Root integrator post-apply read-only review",
        "separate_peer_native_clock_review": "data/validation/continuation_round2_20261115/exchange_only_readonly_evidence.json",
        "reviewed_pairs": 6, "actual_changed_exchange_rows": int(actual.sum()),
        "all_other_identity_columns_and_order_equal": True, "all_six_native_clock_choices_match": True,
        "CSV_and_stock_export_parity": True, "current_quality_errors": quality["errors"],
        "final_tests": checks["tests"], "followup_receipt_sha256": sha(STAGE / "followup_restatement.json"),
        "identity_sha256": sha(ROOT / "data/release/identity.parquet"), "new_ML_fits_or_predictions": 0}
    (STAGE / "final_root_review.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt))

if __name__ == "__main__": main()
