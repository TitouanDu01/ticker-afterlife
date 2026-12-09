"""Require an independent completed-candidate audit before local promotion."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "data/validation/continuation_round2_20261115"

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    codepath = STAGE / "executed_code_inputs_after_unit_amendment.json"
    if not codepath.exists():
        codepath = STAGE / "executed_code_inputs.json"
    code = json.loads(codepath.read_text(encoding="utf-8"))
    if sha(STAGE / "prepared.json") != code["prepared_sha256"]:
        raise RuntimeError("Reviewed preparation changed")
    for row in code["files"]:
        if sha(ROOT / row["path"]) != row["sha256"]:
            raise RuntimeError("Reconstruction code changed: " + row["path"])
    review = json.loads((STAGE / "independent_completed_candidate_review.json").read_text(encoding="utf-8"))
    if not review.get("passed") or not all(review["checks"].values()):
        raise RuntimeError("Completed candidate needs a passing independent review")
    if review["candidate_completed_sha256"] != sha(STAGE / "candidate_completed.json"):
        raise RuntimeError("Independent review refers to a different candidate")
    subprocess.run([sys.executable, "scripts/rebuild_round2_20261115.py", "promote"], cwd=ROOT, check=True)

if __name__ == "__main__":
    main()
