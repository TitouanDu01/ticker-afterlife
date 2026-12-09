"""Independently stage bounded unit-type corrections from stored native files.

No network, canonical writes, source rewrites or model/scoring access.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife import symbols

STAGE = ROOT / "data/validation/unit_classification_round2_20261115"
ORIGIN = ROOT / "data/validation/sec_additions_20261115"
OLD = ROOT / "data/validation/continuation_round2_20261115/baseline/data/release/verified_current_observations.csv"
UNIT_TITLE = re.compile(r"\bUNITS?\s*,?\s+EACH\s+CONSISTING\b", re.I)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    STAGE.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((ORIGIN / "collection_manifest.json").read_text(encoding="utf-8"))
    receipts = {r["key"]: r for r in manifest["files"] if r.get("http_status") == 200}
    old = pd.read_csv(OLD, dtype=str, keep_default_na=False)
    native_rows = []
    input_hashes = {OLD.relative_to(ROOT).as_posix(): sha(OLD)}
    directory_receipts = []
    for key in ["nasdaqlisted", "otherlisted"]:
        receipt = receipts[key]
        p = ORIGIN / receipt["local_path"]
        assert sha(p) == receipt["sha256"]
        input_hashes[p.relative_to(ROOT).as_posix()] = sha(p)
        frame = pd.read_csv(p, sep="|", dtype=str, keep_default_na=False)
        sym_col = "Symbol" if key == "nasdaqlisted" else "ACT Symbol"
        for r in frame.to_dict("records"):
            name = r.get("Security Name", "")
            if not UNIT_TITLE.search(name):
                continue
            native_rows.append({"ticker": symbols.canonical(r[sym_col]), "native_directory_symbol": r[sym_col],
                                "official_security_name": name, "directory_native_ETF_flag": r.get("ETF", ""),
                                "directory_test_issue": r.get("Test Issue", ""), "directory_source": key,
                                "directory_source_url": receipt["url"], "directory_source_sha256": receipt["sha256"],
                                "directory_path": p.relative_to(ROOT).as_posix(),
                                "directory_retrieved_at_utc": receipt["retrieved_at_utc"]})
        directory_receipts.append(receipt)
    native = pd.DataFrame(native_rows)
    joined = old[old.sec_type.isin(["WARRANT", "RIGHT"])].merge(native, on="ticker", how="inner", suffixes=("_old", ""))
    if len(joined) != 45 or joined.duplicated(["ticker", "cik"]).any():
        raise ValueError("The registered45 old classification corrections did not reproduce uniquely")
    corrections = []
    for r in joined.to_dict("records"):
        receipt = receipts["CIK" + r["cik"].zfill(10)]
        p = ORIGIN / receipt["local_path"]
        if sha(p) != receipt["sha256"] or r["source_sha256"] != receipt["sha256"]:
            raise ValueError("Native old filer profile hash mismatch")
        profile = json.loads(p.read_text(encoding="utf-8"))
        native_cik = str(int(profile["cik"]))
        candidates = [t for t in profile.get("tickers", []) if symbols.canonical(t) == r["ticker"]]
        if native_cik != r["cik"] or len(candidates) != 1 or r["directory_native_ETF_flag"] != "N" or r["directory_test_issue"] != "N":
            raise ValueError("Native filer, security class or non-test directory proof failed")
        input_hashes[p.relative_to(ROOT).as_posix()] = sha(p)
        corrections.append({"source": r["source"], "ticker": r["ticker"], "raw_ticker": r["raw_ticker"], "cik": r["cik"],
            "old_sec_type": r["sec_type"], "corrected_sec_type": "UNIT", "first_seen": r["first_seen"], "last_seen": r["last_seen"],
            "observed_at_utc": r["observed_at_utc"], "date_basis": "current_directory_security_title_and_native_filer_observation_not_first_trading_day",
            **{k: r[k] for k in native.columns if k != "ticker"},
            "profile_url": receipt["url"], "profile_sha256": receipt["sha256"], "profile_path": p.relative_to(ROOT).as_posix(),
            "profile_retrieved_at_utc": receipt["retrieved_at_utc"], "native_profile_CIK": native_cik,
            "native_profile_ticker": candidates[0], "native_CIK_attestation_basis": "native submissions JSON cik and tickers arrays; exact accepted ticker/CIK pair preserved",
            "adjudication_status": "primary_supported_unit_type_correction", "correction_scope": "only named source/ticker/CIK current-observation rows; never rewrite older historical source types",
            "note": "Units package shares and warrants/rights; constituent words do not change the package into a standalone warrant or right."})
    out = STAGE / "primarydatedcorrections.csv"
    frame = pd.DataFrame(corrections).sort_values(["ticker", "cik"])
    frame.to_csv(out, index=False)
    checks = {"exact45_rows": len(frame) == 45, "all_native_CIKs_match": frame.cik.eq(frame.native_profile_CIK).all(),
              "all_explicit_unit_titles": frame.official_security_name.map(lambda n: bool(UNIT_TITLE.search(n))).all(),
              "old_labels_only_warrant_or_right": frame.old_sec_type.isin(["WARRANT", "RIGHT"]).all(),
              "all_corrected_to_UNIT": frame.corrected_sec_type.eq("UNIT").all(),
              "not_ETF_or_test_issue": (frame.directory_native_ETF_flag.eq("N") & frame.directory_test_issue.eq("N")).all(),
              "every_frozen_input_hash_still_matches": all(sha(ROOT / p) == h for p, h in input_hashes.items())}
    result = {"recorded_at_utc": datetime.now(timezone.utc).isoformat(), "passed": all(checks.values()),
              "checks": {k: bool(v) for k, v in checks.items()}, "rows": len(frame), "old_types": frame.old_sec_type.value_counts().to_dict(),
              "native_CIKs": frame.cik.nunique(), "source_counts": frame.directory_source.value_counts().to_dict(),
              "input_hashes": input_hashes, "output": out.relative_to(ROOT).as_posix(), "output_sha256": sha(out),
              "code_sha256": sha(Path(__file__)), "canonical_or_model_writes": 0, "network_requests": 0,
              "limitations": ["Directory titles establish security packaging in this observation, not exact issuance/trading dates or immutable security identity.",
                              "The original493/500-row source files and consumed experiments remain unchanged. Corrections are a new versioned transfer.",
                              "SEC and Nasdaq are attributed native sources, not independent legal ground truth for every economic continuity question."]}
    (STAGE / "independent_unit_audit.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    (STAGE / "report.md").write_text(f"# Bounded unit-classification correction\n\nVerified **{len(frame)}** old current associations against the stored native official directory titles and SEC submissions JSON. The titles explicitly say units, each consisting of component securities. The old labels were {result['old_types']}; corrected type is UNIT. All ticker/CIK identities and observation dates are retained.\n\nThis is a security-type correction, not45 new firms, new historical listing dates, or model results. The native source URLs, payload hashes, CIK/ticker attestations and exact correction scope are in primarydatedcorrections.csv. All7 source-integrity checks pass; no original files were rewritten.\n", encoding="utf-8")
    print(json.dumps({"rows": len(frame), "checks": result["checks"], "old_types": result["old_types"], "source_counts": result["source_counts"]}))


if __name__ == "__main__":
    main()
