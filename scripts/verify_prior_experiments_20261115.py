"""Verify consumed experiments against preserved outputs and archived old inputs.

An authorized release update changes source tables. It does not permit changing
the earlier frozen experiments or refitting/rescoring their consumed finals.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "data/validation/verified_sec_integration_20261115"
BASE = STAGE / "baseline"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    errors, studies = [], []
    for study in ("contextual_issuer_pilot_v1", "reassignment_pilot_v1"):
        path = ROOT / "data/experiments" / study / "freeze.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        current, archived = 0, []
        for section in ("sources", "inputs", "code", "artifacts", "preserved", "preserved_prior_release"):
            for rel, expected in data.get(section, {}).items():
                if not isinstance(expected, str) or len(expected) != 64:
                    continue
                target = ROOT / rel
                if target.is_file() and sha(target) == expected:
                    current += 1
                elif rel.startswith("data/") and (BASE / rel).is_file() and sha(BASE / rel) == expected:
                    archived.append({"section": section, "original_path": rel, "archived_path": (BASE / rel).relative_to(ROOT).as_posix()})
                else:
                    errors.append({"study": study, "section": section, "path": rel})
        studies.append({"study": study, "freeze_sha256": sha(path), "matching_current_files": current,
                        "old_input_files_verified_in_baseline": archived})
    baseline = json.loads((STAGE / "baseline_manifest.json").read_text(encoding="utf-8"))["files"]
    protected = [r for r in baseline if r["path"].startswith("data/experiments/") or
                 (r["path"].startswith("data/release/") and Path(r["path"]).name.startswith("name_model"))]
    changed = [r["path"] for r in protected if not (ROOT / r["path"]).exists() or sha(ROOT / r["path"]) != r["sha256"]]
    errors.extend({"protected_changed": p} for p in changed)
    result = {"recorded_at_utc": datetime.now(timezone.utc).isoformat(), "status": "PASS" if not errors else "FAIL",
              "protected_model_experiment_files": len(protected), "changed": changed, "studies": studies,
              "errors": errors, "model_fits": 0, "new_model_scores": 0,
              "scope": "Byte verification of all old models/finals; old source inputs may resolve to the explicit preintegration archive, never silently to updated metadata"}
    (STAGE / "prior_experiment_integrity.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "protected_files": len(protected), "errors": errors}))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
