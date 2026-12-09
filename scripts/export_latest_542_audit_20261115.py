"""Combine preserved audit layers into one current542-row review table."""
import hashlib
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def csv(p): return pd.read_csv(p, dtype=str, keep_default_na=False)

def main():
    paths = [ROOT / "data/validation/sec_additions_20261115/per542_audit.csv", ROOT / "data/release/verified_current_observations.csv", ROOT / "data/release/current_symbol_quarantine.csv"]
    original, current, unresolved = map(csv, paths)
    if len(original) != 542 or len(current) != 539 or len(unresolved) != 3 or not current.raw_ticker.is_unique:
        raise RuntimeError("Unexpected fixed-batch counts")
    accepted = current.set_index("raw_ticker").to_dict("index")
    pending = unresolved.set_index("raw_ticker").to_dict("index")
    if set(accepted) & set(pending) or set(accepted) | set(pending) != set(original.raw_ticker):
        raise RuntimeError("Audit partition is not exact")
    original = original.rename(columns={"verification_status": "original_review_status", "reason": "original_reason", "sec_type": "original_sec_type"})
    rows = []
    for row in original.to_dict("records"):
        key = row["raw_ticker"]
        if key in accepted:
            record = accepted[key]
            latest = {"latest_review_status": "accepted_current_association", "latest_reason": "Current source association supported; no claim of complete historical security lifetime",
                "latest_cik": record["cik"], "latest_sec_type": record["sec_type"], "latest_exchange": record["exchange"],
                "association_observation_date": record["first_seen"], "association_support_url": record["source_url"],
                "association_support_sha256": record["source_sha256"], "latest_date_basis": record.get("date_basis", ""),
                "full_historical_lifetime_verified": False}
        else:
            record = pending[key]
            latest = {"latest_review_status": "unresolved", "latest_reason": record["round2_reason"],
                "latest_cik": record["cik"], "latest_sec_type": "", "latest_exchange": "",
                "association_observation_date": "", "association_support_url": "", "association_support_sha256": "",
                "latest_date_basis": "Unverified symbol claim; profile presence does not establish trading", "full_historical_lifetime_verified": False}
        rows.append({**row, **latest})
    output = ROOT / "data/release/current_symbol_audit_542.csv"
    frame = pd.DataFrame(rows)
    frame.to_csv(output, index=False)
    receipt = {"input_hashes": {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}, "rows": len(frame),
        "status_counts": frame.latest_review_status.value_counts().to_dict(), "output_sha256": sha(output),
        "original_audit_layers_modified": False, "note": "Current issuer associations, with539accepted/3unresolved; not542new companies or542complete historical lifetimes."}
    (ROOT / "data/validation/continuation_round2_20261115/latest542_audit_export.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt))

if __name__ == "__main__": main()
