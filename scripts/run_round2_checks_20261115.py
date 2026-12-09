"""Verify the promoted bounded release and replay saved research results."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "data/validation/continuation_round2_20261115"

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    if not (STAGE / "promoted.json").exists():
        raise RuntimeError("Promote the reviewed candidate first")
    if not (ROOT / "data/experiments/audit_priority_pilot_v3/completed.json").exists():
        raise RuntimeError("Finish the registered review-priority experiment first")
    run = STAGE / "checks" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run.mkdir(parents=True)
    files = json.loads((STAGE / "baseline_manifest.json").read_text(encoding="utf-8"))["files"]
    guarded = [r for r in files if r["path"].startswith("data/experiments/") or Path(r["path"]).name.startswith("name_model")]
    def guard():
        changed = [r["path"] for r in guarded if sha(ROOT / r["path"]) != r["sha256"]]
        if changed:
            raise RuntimeError("Consumed research changed: " + ", ".join(changed))
    guard()
    result = {"started_at_utc": datetime.now(timezone.utc).isoformat(), "steps": [],
        "earlier_experiment_files_guarded": len(guarded), "old_experiment_files_changed": 0,
        "operational_model_files_refitted": 0, "new_final_reviewer_predictions_during_checks": 0,
        "note": "Unit tests exercise synthetic fitting fixtures; release reporting/replay never refits consumed research."}
    steps = [
        ("security", ["scripts/build_security.py"]),
        ("universe", ["scripts/build_universe.py"]),
        ("quality", ["scripts/check_quality.py"]),
        ("delisting_boundary_diagnostic", ["scripts/evaluate_delistings.py"]),
        ("source_diagnostics", ["scripts/source_diagnostics.py"]),
        ("security_graph", ["scripts/plot_security_history.py"]),
        ("review_ML_saved_replay", ["scripts/evaluate_audit_priority_v3.py", "--phase", "replay"]),
        ("review_ML_report", ["scripts/report_audit_priority_v3.py"]),
        ("review_tradeoff_graph", ["scripts/plot_review_tradeoffs_20261115.py"]),
        ("primary_history_report", ["scripts/report_round2_20261115.py"]),
        ("tests", ["-m", "pytest", "-q", "--junitxml=" + str(run / "tests.xml")]),
        ("interval_probe", ["scripts/check_identity_gap_intervals.py", "--output", str(run / "gap_probe.json")]),
        ("wheel", ["scripts/check_wheel_portability.py", "--output", str(run / "wheel.json"), "--archive-dir", str(ROOT / "dist/primary-round2-20261115")]),
        ("research_journal", ["scripts/log_research.py", "verify"]),
    ]
    followup_path = ROOT / "data/validation/latest_venue_round2_20261115/followup_restatement.json"
    previous_path = STAGE / "latest_checks.json"
    if followup_path.exists() and previous_path.exists():
        previous = json.loads(previous_path.read_text(encoding="utf-8"))
        followup = json.loads(followup_path.read_text(encoding="utf-8"))
        if not previous.get("passed") or not followup["passed"] or followup["skipped_pairs"]:
            raise RuntimeError("Followup needs a passing prior pipeline and complete native-clock application")
        if followup["identity_nonvenue_projection_before_sha256"] != followup["identity_nonvenue_projection_after_sha256"]:
            raise RuntimeError("Venue followup changed other identity inputs")
        for name, expected in followup["other_derived_table_hashes"].items():
            if sha(ROOT / "data/release" / name) != expected:
                raise RuntimeError("Unrelated derived table changed: " + name)
        reused = {"security", "universe", "security_graph", "review_ML_report", "review_tradeoff_graph"}
        prior_steps = {row["name"]: row for row in previous["steps"]}
        if not reused <= set(prior_steps) or any(prior_steps[name]["exit_code"] for name in reused):
            raise RuntimeError("A required unchanged step has no prior passing receipt")
        result["reused_steps"] = [prior_steps[name] for name in sorted(reused)]
        result["reused_from_run"] = previous["run_directory"]
        result["venue_followup_receipt_sha256"] = sha(followup_path)
        result["reuse_reason"] = "Only exchange/exchange_group/scope changed; every other identity field and all other derived Parquet files are equal. Discovery inventory and curated security plots use no changed fields. Frozen ML saved artifacts and figures are unchanged. Quality, source diagnostics, all tests, ML replay, interval probe, wheel and current history report rerun."
        steps = [(name, args) for name, args in steps if name not in reused]
    for name, arguments in steps:
        print("Running " + name, flush=True)
        with (run / (name + ".log")).open("w", encoding="utf-8") as log:
            process = subprocess.run([sys.executable, "-u", *arguments], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        result["steps"].append({"name": name, "exit_code": process.returncode, "log": (run / (name + ".log")).relative_to(ROOT).as_posix()})
        (run / "manifest.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        if process.returncode:
            raise RuntimeError("Failed " + name + "; retained log: " + str(run / (name + ".log")))
        if name == "review_ML_report":
            folder = ROOT / "data/experiments/audit_priority_pilot_v3"
            addendum = (folder / "execution_recovery_addendum.md").read_text(encoding="utf-8")
            report = folder / "report.md"
            body = report.read_text(encoding="utf-8")
            if addendum not in body:
                report.write_text(body.rstrip() + "\n\n" + addendum.strip() + "\n", encoding="utf-8")
    guard()
    suites = list(ElementTree.parse(run / "tests.xml").getroot().iter("testsuite"))
    result.update(passed=True, finished_at_utc=datetime.now(timezone.utc).isoformat(),
        tests=sum(int(s.attrib.get("tests", 0)) for s in suites),
        test_failures=sum(int(s.attrib.get("failures", 0)) + int(s.attrib.get("errors", 0)) for s in suites),
        run_directory=run.relative_to(ROOT).as_posix())
    for p in [run / "manifest.json", STAGE / "latest_checks.json"]:
        p.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("All round-two release checks passed", flush=True)

if __name__ == "__main__":
    main()
