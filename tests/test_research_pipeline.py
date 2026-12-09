import importlib.util
import json
from pathlib import Path
import sys

import pytest


@pytest.fixture
def pipeline(tmp_path, monkeypatch):
    script = Path(__file__).resolve().parents[1] / "scripts/run_research_pipeline.py"
    spec = importlib.util.spec_from_file_location("pipeline_review", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "ROOT", tmp_path)
    folder = tmp_path / "scripts"
    folder.mkdir()
    names = ["build_release", "build_security", "build_universe", "check_quality", "evaluate_ml_round2",
             "evaluate_ml_round3", "evaluate", "evaluate_delistings", "source_diagnostics",
             "plot_security_history", "check_identity_gap_intervals", "check_wheel_portability", "write_status", "validate_round4_primary_cohort", "evaluate_ml_remediation_round4", "diagnose_round4_training_domain_shift", "prepare_fresh_unseen_round4", "evaluate_ml_round4", "evaluate_ml_round5", "validate_round5_release", "prepare_precision_cohorts_round5", "validate_historical_collection"]
    for name in names:
        code = "import os; print(os.environ['TICKER_AFTERLIFE_HOME'])\n"
        if name == "check_quality":
            code += "raise SystemExit(9)\n"
        (folder / (name + ".py")).write_text(code, encoding="utf-8")
    historical_audit = tmp_path / "data/validation/round4/audit_published_historical.py"
    historical_audit.parent.mkdir(parents=True)
    historical_audit.write_text("print('isolated historical audit')\n", encoding="utf-8")
    monkeypatch.setenv("TICKER_AFTERLIFE_HOME", str(tmp_path / "unrelated"))
    return module, tmp_path / "validation"


def fail_reports(pipeline, monkeypatch, phase):
    module, output = pipeline
    monkeypatch.setattr(sys, "argv", ["pipeline", "--phase", phase, "--output-dir", str(output)])
    with pytest.raises(RuntimeError, match="quality failed"):
        module.main()
    return output


def test_failed_reports_preserve_successful_core_and_stop_later_steps(pipeline, monkeypatch):
    output = fail_reports(pipeline, monkeypatch, "all")
    core = json.loads((output / "latest_core_run.json").read_text())
    whole = json.loads((output / "latest_all_run.json").read_text())
    assert core["passed"] and not whole["passed"]
    assert [s["name"] for s in core["steps"]] == ["core"]
    assert [s["name"] for s in whole["steps"]] == ["core", "security", "universe", "quality"]
    logs = Path(whole["run_dir"])
    assert (logs / "quality.log").exists() and not (logs / "raw_v2.log").exists()
    assert str(pipeline[0].ROOT) in (logs / "core.log").read_text()
    assert not (pipeline[0].ROOT / "unrelated").exists()


def test_reports_retry_reuses_core_checkpoint_without_rebuilding(pipeline, monkeypatch):
    output = fail_reports(pipeline, monkeypatch, "all")
    original = (output / "latest_core_run.json").read_bytes()
    fail_reports(pipeline, monkeypatch, "reports")
    retried = json.loads((output / "latest_reports_run.json").read_text())
    assert [s["name"] for s in retried["steps"]] == ["security", "universe", "quality"]
    assert (output / "latest_core_run.json").read_bytes() == original


def test_changed_mutable_cache_rejects_reports_before_any_subprocess(pipeline, monkeypatch, capsys):
    module, output = pipeline
    fail_reports(pipeline, monkeypatch, "all")
    state = module.ROOT / "data/state"
    state.mkdir(parents=True)
    (state / "name_cik_cache.parquet").write_bytes(b"changed derived cache")
    before = set((output / "runs").iterdir())
    monkeypatch.setattr(sys, "argv", ["pipeline", "--phase", "reports", "--output-dir", str(output)])
    with pytest.raises(SystemExit) as exc:
        module.main()
    assert exc.value.code == 2
    assert "mutable CIK cache changed" in capsys.readouterr().err
    assert set((output / "runs").iterdir()) == before


def test_unseen_research_rerun_is_replay_only_and_listing_has_no_side_effects(pipeline, monkeypatch, capsys):
    module, output = pipeline
    monkeypatch.setattr(sys, "argv", ["pipeline", "--research-round", "4", "--phase", "reports",
                                     "--output-dir", str(output), "--list"])
    module.main()
    command_list = capsys.readouterr().out
    assert "evaluate_ml_round4.py --phase replay" in command_list
    assert "evaluate_ml_remediation_round4.py --phase replay" in command_list
    assert "--phase final" not in command_list and "--phase develop" not in command_list
    assert not output.exists()


def test_unseen_report_pipeline_cannot_publish_development_only_as_final(pipeline, monkeypatch, capsys):
    module, output = pipeline
    (module.ROOT / "scripts/evaluate_ml_round4.py").write_text("print('must not run')\n")
    monkeypatch.setattr(sys, "argv", ["pipeline", "--research-round", "4", "--phase", "reports", "--output-dir", str(output)])
    with pytest.raises(SystemExit) as exc:
        module.main()
    assert exc.value.code == 2
    assert "once-only frozen-policy final test" in capsys.readouterr().err
    assert not output.exists()


def test_reports_reject_a_checkpoint_from_another_research_round(pipeline, monkeypatch, capsys):
    module, output = pipeline
    fail_reports(pipeline, monkeypatch, "all")
    (module.ROOT / "scripts/evaluate_ml_round4.py").write_text("print('must not run')\n")
    completed = module.ROOT / "data/experiments/round4_unseen/final_unseal_completed.json"
    completed.parent.mkdir(parents=True)
    completed.write_text("{}")
    remediation = module.ROOT / "data/experiments/round4_remediation/final_unseal_completed.json"
    remediation.parent.mkdir(parents=True)
    remediation.write_text("{}")
    before = set((output / "runs").iterdir())
    monkeypatch.setattr(sys, "argv", ["pipeline", "--research-round", "4", "--phase", "reports", "--output-dir", str(output)])
    with pytest.raises(SystemExit) as exc:
        module.main()
    assert exc.value.code == 2
    assert "different research round" in capsys.readouterr().err
    assert set((output / "runs").iterdir()) == before


def test_remediation_report_requires_a_completed_fresh_assessment(pipeline, monkeypatch, capsys):
    module, output = pipeline
    (module.ROOT / "scripts/evaluate_ml_round4.py").write_text("print('must not run')\n")
    completed = module.ROOT / "data/experiments/round4_unseen/final_unseal_completed.json"
    completed.parent.mkdir(parents=True)
    completed.write_text("{}")
    monkeypatch.setattr(sys, "argv", ["pipeline", "--research-round", "4", "--phase", "reports", "--output-dir", str(output)])
    with pytest.raises(SystemExit) as exc:
        module.main()
    assert exc.value.code == 2
    assert "separate frozen-candidate fresh assessment" in capsys.readouterr().err
    assert not output.exists()


def test_output_copy_failure_is_never_recorded_as_a_success(pipeline, monkeypatch):
    module, output = pipeline

    class SuccessfulProcess:
        stdout = ()

        def wait(self):
            return 0

    def fake_process(command, **kwargs):
        for arg in command:
            if arg.startswith("--junitxml="):
                Path(arg.split("=", 1)[1]).write_text("<testsuites/>")
        return SuccessfulProcess()

    def fail_copy(*args, **kwargs):
        raise OSError("simulated output copy failure")

    monkeypatch.setattr(module.subprocess, "Popen", fake_process)
    monkeypatch.setattr(module, "refresh_status", lambda *_: None)
    monkeypatch.setattr(module.shutil, "copy2", fail_copy)
    monkeypatch.setattr(sys, "argv", ["pipeline", "--phase", "all", "--output-dir", str(output)])
    with pytest.raises(OSError, match="simulated output copy failure"):
        module.main()
    failed = json.loads((output / "latest_all_run.json").read_text())
    assert failed["passed"] is False and "simulated output copy failure" in failed["failure"]
    assert json.loads((output / "latest_core_run.json").read_text())["passed"] is True


def test_source_mutation_during_reports_blocks_success(pipeline, monkeypatch):
    module, output = pipeline

    class SuccessfulProcess:
        stdout = ()

        def wait(self):
            return 0

    def fake_process(command, **kwargs):
        if "scripts/evaluate.py" in command:
            changed = module.ROOT / "data/events/change_pages.parquet"
            changed.parent.mkdir(parents=True)
            changed.write_bytes(b"concurrent source refresh")
        return SuccessfulProcess()

    monkeypatch.setattr(module.subprocess, "Popen", fake_process)
    monkeypatch.setattr(module, "refresh_status", lambda *_: None)
    monkeypatch.setattr(sys, "argv", ["pipeline", "--phase", "all", "--output-dir", str(output)])
    with pytest.raises(RuntimeError, match="Source inputs changed during reports"):
        module.main()
    failed = json.loads((output / "latest_all_run.json").read_text())
    assert failed["passed"] is False and "Source inputs changed during reports" in failed["failure"]
    assert json.loads((output / "latest_core_run.json").read_text())["passed"] is True


def test_round5_listing_replays_both_previous_studies_and_new_frozen_assessment(pipeline, monkeypatch, capsys):
    module, output = pipeline
    monkeypatch.setattr(sys, "argv", ["pipeline", "--research-round", "5", "--phase", "reports", "--list"])
    module.main()
    commands = capsys.readouterr().out
    for script in ("evaluate_ml_round4.py", "evaluate_ml_remediation_round4.py", "evaluate_ml_round5.py"):
        assert script + " --phase replay" in commands
    assert "validate_round5_release.py" in commands
    assert "prepare_precision_cohorts_round5.py --released" in commands
    assert "audit_published_historical.py" not in commands
    assert "--phase final" not in commands and "--phase develop" not in commands
    assert not output.exists()


def test_round5_requires_completed_precision_assessment_before_reports(pipeline, monkeypatch, capsys):
    module, output = pipeline
    for study in ("round4_unseen", "round4_remediation"):
        path = module.ROOT / "data/experiments" / study / "final_unseal_completed.json"
        path.parent.mkdir(parents=True)
        path.write_text("{}")
    monkeypatch.setattr(sys, "argv", ["pipeline", "--research-round", "5", "--phase", "reports", "--output-dir", str(output)])
    with pytest.raises(SystemExit) as exc:
        module.main()
    assert exc.value.code == 2
    assert "once-only precision and recall assessment" in capsys.readouterr().err
    assert not output.exists()


def test_round5_code_mutation_during_reports_cannot_publish_test_success(pipeline, monkeypatch):
    module, output = pipeline
    for study in ("round4_unseen", "round4_remediation", "round5_precision"):
        path = module.ROOT / "data/experiments" / study / "final_unseal_completed.json"
        path.parent.mkdir(parents=True)
        path.write_text("{}")

    class SuccessfulProcess:
        stdout = ()

        def wait(self):
            return 0

    def fake_process(command, **kwargs):
        if "scripts/evaluate.py" in command:
            (module.ROOT / "scripts/build_security.py").write_text("print('changed after check')\n")
        return SuccessfulProcess()

    monkeypatch.setattr(module.subprocess, "Popen", fake_process)
    monkeypatch.setattr(module, "refresh_status", lambda *_: None)
    monkeypatch.setattr(sys, "argv", ["pipeline", "--research-round", "5", "--phase", "all", "--output-dir", str(output)])
    with pytest.raises(RuntimeError, match="Validation code changed during reports"):
        module.main()
    assert json.loads((output / "latest_all_run.json").read_text())["passed"] is False
    assert json.loads((output / "latest_core_run.json").read_text())["passed"] is True
