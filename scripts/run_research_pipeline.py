"""Rebuild and validate the cached research release, retaining every run log.

    python scripts/run_research_pipeline.py --phase all

Core and reports phases can also run separately. No source download or external
publication occurs. Failures stop subsequent steps and retain the failed log.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def fingerprint_inputs():
    paths = []
    for folder, patterns in [("runs", ["*.parquet"]), ("events", ["*.parquet"]),
                             ("reference", ["*.json", "*.csv"]), ("state", ["*.json"])]:
        for pattern in patterns:
            paths.extend((ROOT / "data" / folder).glob(pattern))
    paths = [p for p in paths if p != ROOT / "data/state/last_update.json"]
    # Several archived directories and supplemental evidence tables are stored
    # beside derived exports. They are inputs too; derived outputs are excluded.
    derived = {"identity", "tickers", "events", "historical_evidence", "universe", "nyse_nasdaq_stocks",
               "quarantined_source_claims", "vendor_cik_check", "security_events", "security_episodes",
               "symbol_gap_exclusions"}
    paths.extend(p for p in (ROOT / "data/release").glob("*.parquet")
                 if p.stem not in derived and not p.stem.startswith("name_model_"))
    tiingo = ROOT / "data/raw/tiingo_supported_tickers.parquet"
    if tiingo.exists():
        paths.append(tiingo)
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(set(paths))}


def mutable_cache():
    path = ROOT / "data/state/name_cik_cache.parquet"
    return {"path": path.relative_to(ROOT).as_posix(), "exists": path.exists(),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None,
            "observed_utc": now()}


def release_fingerprints():
    paths = list((ROOT / "data/release").glob("*.parquet")) + list((ROOT / "data/release").glob("*.json"))
    return {p.relative_to(ROOT).as_posix(): {"sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                                            "bytes": p.stat().st_size} for p in sorted(paths)}


def validation_code_fingerprints():
    # Publication-only renderers can regenerate figures from saved scores.
    # The code tested, scored and installed by this pipeline must stay fixed.
    paths = [p for folder in ("src", "scripts", "tests") for p in (ROOT / folder).rglob("*.py")
             if not (p.parent == ROOT / "scripts" and p.name.startswith("summarize"))]
    if (ROOT / "pyproject.toml").exists():
        paths.append(ROOT / "pyproject.toml")
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def refresh_status(core_finished):
    import pandas as pd
    release = ROOT / "data/release"
    path = ROOT / "data/state/last_update.json"
    status = json.loads(path.read_text(encoding="utf-8"))
    identity = pd.read_parquet(release / "identity.parquet")
    tickers = pd.read_parquet(release / "tickers.parquet")
    status.update(identity_rows=len(identity), tickers=len(tickers),
                  reused_tickers=int(tickers.reused.sum()), active_segments=int(identity.is_active.sum()),
                  events=len(pd.read_parquet(release / "events.parquet")), rebuilt_utc=core_finished)
    line = "Research pipeline rebuilt cached inputs and reran release checks; detailed logs are in data/validation."
    if line not in status["log"]:
        status["log"].append(line)
    write_json(path, status)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=["core", "reports", "all"], default="all")
    parser.add_argument("--research-round", type=int, choices=[3, 4, 5], default=3)
    parser.add_argument("--output-dir", type=Path, help="Default: data/validation/roundN")
    parser.add_argument("--list", action="store_true", help="List commands without running or creating files")
    args = parser.parse_args()
    output = (args.output_dir or ROOT / f"data/validation/round{args.research_round}").resolve()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    run_dir = output / "runs" / run_id
    core = [("core", ["scripts/build_release.py"])]
    reports = [(name, ["scripts/" + script]) for name, script in [
        ("security", "build_security.py"), ("universe", "build_universe.py"),
        ("quality", "check_quality.py"), ("raw_v2", "evaluate_ml_round2.py"),
        ("lexical_v3", "evaluate_ml_round3.py"), ("evaluation", "evaluate.py"),
        ("delisting_diagnostic", "evaluate_delistings.py"),
        ("source_diagnostics", "source_diagnostics.py"), ("security_graph", "plot_security_history.py")]]
    if args.research_round in {4, 5}:
        # Replay verified saved predictions only. A routine rebuild must never
        # retune on, decrypt or freshly evaluate the locked final cohort.
        reports.insert(5, ("unseen_companies", ["scripts/evaluate_ml_round4.py", "--phase", "replay"]))
        history_script = ("data/validation/round4/audit_published_historical.py" if args.research_round == 4
                          else "scripts/validate_round5_release.py")
        reports.insert(0, ("historical_preservation", [history_script, *([] if args.research_round == 4 else
                       ["--output", str(run_dir / "historical_preservation.json")])]))
        reports.insert(1, ("primary_source_validation", ["scripts/validate_round4_primary_cohort.py",
                          "--released-test", "data/experiments/round4_unseen/final_primary_adjudication.json",
                          "--output", str(run_dir / "primary_source_validation.json")]))
        evaluation_index = next(index for index, (name, _) in enumerate(reports) if name == "evaluation")
        reports.insert(evaluation_index, ("remediation", ["scripts/evaluate_ml_remediation_round4.py", "--phase", "replay"]))
        reports.insert(evaluation_index + 1, ("domain_shift", ["scripts/diagnose_round4_training_domain_shift.py"]))
        remediation_index = next(index for index, (name, _) in enumerate(reports) if name == "remediation")
        reports.insert(remediation_index, ("fresh_source_validation", ["scripts/prepare_fresh_unseen_round4.py",
                       "--released", "data/experiments/round4_remediation/fresh_released_adjudication.json",
                       "--output", str(run_dir / "fresh_source_validation.json")]))
    if args.research_round == 5:
        reports.insert(0, ("historical_raw_validation", ["scripts/validate_historical_collection.py",
            "--stage", "data/raw/continuation/2026-11-14-round5-historical",
            "--baseline", "data/raw/continuation/2026-11-14-round5-root/baseline/universe.parquet",
            "--prior-stage", "data/raw/continuation/2026-11-14-round2-historical",
            "--additional-prior-stage", "data/raw/continuation/2026-11-14-round3-historical",
            "--additional-prior-stage", "data/raw/continuation/2026-11-14-round4-historical",
            "--output", str(run_dir / "historical_raw_validation.json")]))
        evaluation_index = next(index for index, (name, _) in enumerate(reports) if name == "evaluation")
        reports[evaluation_index:evaluation_index] = [
            ("precision_cohort_validation", ["scripts/prepare_precision_cohorts_round5.py",
             "--released", "data/experiments/round5_precision/final_released_cohort.json",
             "--output", str(run_dir / "precision_cohort_validation.json")]),
            ("precision_recall", ["scripts/evaluate_ml_round5.py", "--phase", "replay"])]
    reports += [("tests", ["-m", "pytest", "-q", "--junitxml=" + str(run_dir / "pytest.xml")]),
                ("interval_probe", ["scripts/check_identity_gap_intervals.py", "--output", str(run_dir / "gap_probe.json")]),
                ("wheel", ["scripts/check_wheel_portability.py", "--output", str(run_dir / "wheel_portability.json"),
                          *(["--archive-dir", str(ROOT / "dist/deep-review-20261114-round5")] if args.research_round == 5 else [])]),
                ("status", ["scripts/write_status.py"])]
    steps = core if args.phase == "core" else reports if args.phase == "reports" else core + reports
    if args.list:
        for name, command in steps:
            print(name + ": " + " ".join(command))
        return
    for _, command in steps:
        if not command[0].startswith("-") and not (ROOT / command[0]).is_file():
            parser.error("Required script is absent: " + command[0])
    if args.research_round in {4, 5} and args.phase in {"reports", "all"}:
        completion = ROOT / "data/experiments/round4_unseen/final_unseal_completed.json"
        if not completion.exists():
            parser.error("Complete the once-only frozen-policy final test before round-four reports; replay never unseals a test")
        remediation = ROOT / "data/experiments/round4_remediation/final_unseal_completed.json"
        if not remediation.exists():
            parser.error("Complete the separate frozen-candidate fresh assessment before current round-four reports; replay never fits or unseals")
        if args.research_round == 5 and not (ROOT / "data/experiments/round5_precision/final_unseal_completed.json").exists():
            parser.error("Complete the once-only precision and recall assessment before round-five reports; replay never fits or unseals")
    core_finished = None
    core_completed = False
    cache_before_reports = None
    if args.phase == "reports":
        prior_path = output / "latest_core_run.json"
        if not prior_path.exists():
            parser.error("Run a successful core phase before the reports phase")
        prior = json.loads(prior_path.read_text(encoding="utf-8"))
        if not prior.get("passed"):
            parser.error("The core phase must pass before reports can run")
        if prior.get("research_round", 3) != args.research_round:
            parser.error("The core checkpoint belongs to a different research round")
        if fingerprint_inputs() != prior["core_input_hashes"]:
            parser.error("Reconstruction inputs changed since the core run; rebuild first")
        cache_before_reports = mutable_cache()
        if prior.get("schema_version", 1) >= 2:
            if cache_before_reports["sha256"] != prior["mutable_cache_after"]["sha256"]:
                parser.error("The mutable CIK cache changed after reconstruction; rebuild first")
        core_finished = next(s["finished_utc"] for s in prior["steps"] if s["name"] == "core")
    run_dir.mkdir(parents=True, exist_ok=True)
    manifest = {"schema_version": 2, "research_round": args.research_round,
                "started_utc": now(), "phase": args.phase, "run_dir": str(run_dir), "passed": False,
                "workspace_data_home": str(ROOT),
                "scope": "Cached input rebuild and diagnostics; no source acquisition or publication", "steps": []}
    if args.research_round == 5 and args.phase in {"reports", "all"}:
        manifest["validation_code_hashes"] = validation_code_fingerprints()
    if args.phase in {"core", "all"}:
        manifest["core_input_hashes"] = fingerprint_inputs()
        manifest["mutable_cache_before"] = mutable_cache()
    else:
        manifest["mutable_cache_before_reports"] = cache_before_reports
        manifest["core_checkpoint_schema"] = prior.get("schema_version", 1)
    target = run_dir / "manifest.json"
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1",
               TICKER_AFTERLIFE_PROGRESS="1", TICKER_AFTERLIFE_HOME=str(ROOT))
    try:
        for name, command in steps:
            if name == "status":
                refresh_status(core_finished)
            print("[pipeline] starting " + name, flush=True)
            step = {"name": name, "command": command, "started_utc": now()}
            manifest["steps"].append(step)
            write_json(target, manifest)
            with (run_dir / (name + ".log")).open("w", encoding="utf-8") as log:
                process = subprocess.Popen([sys.executable, *command], cwd=ROOT, env=env,
                                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                           text=True, encoding="utf-8", errors="replace")
                for line in process.stdout:
                    log.write(line)
                    log.flush()
                    print(line, end="", flush=True)
                step["exit_code"] = process.wait()
            step["finished_utc"] = now()
            if step["exit_code"]:
                raise RuntimeError(name + " failed; inspect " + str(run_dir / (name + ".log")))
            if name == "core":
                core_finished = step["finished_utc"]
                if fingerprint_inputs() != manifest["core_input_hashes"]:
                    raise RuntimeError("Source inputs changed during core reconstruction")
                manifest["mutable_cache_after"] = mutable_cache()
                cache_before_reports = manifest["mutable_cache_after"]
                core_completed = True
                # Save this checkpoint before later reports can fail. A retry
                # must not force another costly, already successful rebuild.
                checkpoint = dict(manifest, phase="core", passed=True, finished_utc=core_finished)
                write_json(output / "latest_core_run.json", checkpoint)
            write_json(target, manifest)
        if args.phase in {"reports", "all"}:
            if args.research_round == 5 and manifest["validation_code_hashes"] != validation_code_fingerprints():
                raise RuntimeError("Validation code changed during reports; rerun checks before publishing success")
            manifest["mutable_cache_after_reports"] = mutable_cache()
            if manifest["mutable_cache_after_reports"]["sha256"] != cache_before_reports["sha256"]:
                raise RuntimeError("The mutable CIK cache changed during reports")
            expected_inputs = manifest["core_input_hashes"] if args.phase == "all" else prior["core_input_hashes"]
            if fingerprint_inputs() != expected_inputs:
                raise RuntimeError("Source inputs changed during reports; rebuild before publishing success")
        manifest["release_artifact_hashes"] = release_fingerprints()
        manifest.update(passed=True, finished_utc=now())
        for name in ("pytest.xml", "gap_probe.json", "wheel_portability.json", "primary_source_validation.json", "fresh_source_validation.json",
                     "historical_preservation.json", "historical_raw_validation.json", "precision_cohort_validation.json"):
            if (run_dir / name).exists():
                shutil.copy2(run_dir / name, output / name)
    except Exception as exc:
        manifest.update(passed=False, finished_utc=now(), failure=str(exc))
        raise
    finally:
        write_json(target, manifest)
        write_json(output / ("latest_" + args.phase + "_run.json"), manifest)
        if args.phase == "all" and not core_completed:
            write_json(output / "latest_core_run.json", manifest)
    print("[pipeline] completed " + args.phase + "; logs: " + str(run_dir), flush=True)


if __name__ == "__main__":
    main()
