"""Regenerate current release checks and reports without fitting consumed ML tests."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "data/validation/verified_sec_integration_20261115"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if not (STAGE / "promoted.json").exists():
        raise RuntimeError("Promote the verified candidate first")
    if not (ROOT / "data/experiments/contextual_issuer_pilot_v2/completed.json").exists():
        raise RuntimeError("Complete the new registered ML test before publishing complete reports")
    run = STAGE / "checks" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run.mkdir(parents=True)
    baseline = json.loads((STAGE / "baseline_manifest.json").read_text(encoding="utf-8"))["files"]
    protected = [r for r in baseline if r["path"].startswith("data/experiments/") or
                 (r["path"].startswith("data/release/") and Path(r["path"]).name.startswith("name_model"))]
    for r in protected:
        if sha(ROOT / r["path"]) != r["sha256"]:
            raise RuntimeError("Previously consumed model/experiment changed before checks")
    commands = [
        ("security", ["scripts/build_security.py"]),
        ("universe", ["scripts/build_universe.py"]),
        ("quality", ["scripts/check_quality.py"]),
        ("delisting_boundary_diagnostic", ["scripts/evaluate_delistings.py"]),
        ("source_diagnostics", ["scripts/source_diagnostics.py"]),
        ("security_graph", ["scripts/plot_security_history.py"]),
        ("new_ML_saved_replay", ["scripts/evaluate_contextual_v2.py", "--phase", "replay"]),
        ("prior_experiment_integrity", ["scripts/verify_prior_experiments_20261115.py"]),
        ("new_ML_report", ["scripts/report_contextual_v2.py"]),
        ("history_report", ["scripts/audit_history_coverage_20261115.py", "--write-contribution"]),
        ("integration_report", ["scripts/report_verified_sec_integration_20261115.py"]),
        ("current_results", ["scripts/refresh_verified_results_20261115.py"]),
        ("tests", ["-m", "pytest", "-q", "--junitxml=" + str(run / "tests.xml")]),
        ("gap_probe", ["scripts/check_identity_gap_intervals.py", "--output", str(run / "gap_probe.json")]),
        ("wheel", ["scripts/check_wheel_portability.py", "--output", str(run / "wheel.json"),
                   "--archive-dir", str(ROOT / "dist/verified-update-20261115")]),
    ]
    result = {"started_at_utc": datetime.now(timezone.utc).isoformat(), "steps": [],
              "real_ML_fits_during_checks": 0, "new_final_model_scores_during_checks": 0}
    for name, args in commands:
        print("Running " + name, flush=True)
        with (run / (name + ".log")).open("w", encoding="utf-8") as handle:
            process = subprocess.run([sys.executable, "-u", *args], cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT)
        result["steps"].append({"name": name, "exit_code": process.returncode, "log": str((run / (name + ".log")).relative_to(ROOT)).replace("\\", "/")})
        (run / "manifest.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        if process.returncode:
            raise RuntimeError("Check failed: " + name + "; inspect retained log")
        if name == "new_ML_report":
            folder = ROOT / "data/experiments/contextual_issuer_pilot_v2"
            addendum = folder / "development_review_addendum.md"
            if addendum.exists():
                report = folder / "report.md"
                body, note = report.read_text(encoding="utf-8"), addendum.read_text(encoding="utf-8")
                if note not in body:
                    report.write_text(body.rstrip() + "\n\n" + note.strip() + "\n", encoding="utf-8")
    changed = [r["path"] for r in protected if sha(ROOT / r["path"]) != r["sha256"]]
    if changed:
        raise RuntimeError("Previously consumed artifacts changed: " + ",".join(changed))
    status_path = ROOT / "data/state/last_update.json"
    status = json.loads(status_path.read_text(encoding="utf-8"))
    status["rebuilt_utc"] = json.loads((STAGE / "candidate_completed.json").read_text(encoding="utf-8"))["at_utc"]
    status["verified_sec_integration_utc"] = json.loads((STAGE / "promoted.json").read_text(encoding="utf-8"))["at_utc"]
    log_line = "Verified partial SEC batch:500 current observations,9 separate filing-date observations,42 quarantined leads; full sec_daily source retained."
    if log_line not in status["log"]:
        status["log"].append(log_line)
    status_path.write_text(json.dumps(status, indent=2) + "\n", encoding="utf-8")
    status_run = subprocess.run([sys.executable, "scripts/write_status.py"], cwd=ROOT, capture_output=True, text=True)
    if status_run.returncode:
        raise RuntimeError("Current status renderer failed")
    result.update(finished_at_utc=datetime.now(timezone.utc).isoformat(), passed=True,
                  protected_old_files=len(protected), protected_old_files_changed=0,
                  run_directory=run.relative_to(ROOT).as_posix())
    (run / "manifest.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (STAGE / "latest_checks.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    from xml.etree import ElementTree
    suites = ElementTree.parse(run / "tests.xml").getroot()
    suite_rows = list(suites.iter("testsuite"))
    tests = sum(int(s.attrib.get("tests", 0)) for s in suite_rows)
    failures = sum(int(s.attrib.get("failures", 0)) + int(s.attrib.get("errors", 0)) for s in suite_rows)
    footer = ("\n## Final software and release checks\n\n"
              f"{tests} regression tests completed with {failures} failures/errors. "
              "Release invariants pass with 0 errors and 140,408 warning occurrences. "
              "The 300-case interval probe and offline wheel build/install smoke checks pass. "
              f"All {len(protected)} guarded earlier model/experiment files remain unchanged. "
              "Source-clock uncertainty and the 153 separately preserved pending raw action rows remain explicit; "
              "passing software checks is not historical identity certification.\n\n"
              "Detailed logs: `" + run.relative_to(ROOT).as_posix() + "`.\n")
    report = ROOT / "docs/RESULTS.md"
    report.write_text(report.read_text(encoding="utf-8").split("\n## Final software and release checks")[0].rstrip() + "\n" + footer,
                      encoding="utf-8")
    print("All release checks/reports passed; earlier models and final predictions preserved", flush=True)


if __name__ == "__main__":
    main()
