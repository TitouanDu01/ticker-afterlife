"""Build and smoke-test a wheel offline, outside the source checkout.

    python scripts/check_wheel_portability.py

Requires installed build dependencies and pandas/pyarrow. It installs only the
built wheel into a task-specific temporary target, never the active environment.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]


def run(args: list[str], *, cwd: Path, env: dict) -> subprocess.CompletedProcess:
    result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(f"Portability command failed ({result.returncode}):\n" + (result.stdout + result.stderr)[-5000:])
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "validation" / "wheel_portability_smoke_20261114.json")
    parser.add_argument("--archive-dir", type=Path, help="Keep a verified wheel under its SHA256 prefix")
    args = parser.parse_args()
    check_root = Path(tempfile.mkdtemp(prefix="ticker_afterlife_wheel_"))
    wheels, installed, outside = check_root / "wheels", check_root / "installed", check_root / "outside"
    outside.mkdir()
    env = dict(os.environ)
    env.update(PIP_NO_INDEX="1", PIP_DISABLE_PIP_VERSION_CHECK="1")
    run([sys.executable, "-m", "pip", "wheel", ".", "--no-deps", "--no-build-isolation",
         "--wheel-dir", str(wheels)], cwd=ROOT, env=env)
    wheel = next(wheels.glob("ticker_afterlife-*.whl"))
    sources = {p.relative_to(ROOT / "src").as_posix(): p for p in (ROOT / "src/ticker_afterlife").rglob("*.py")}
    with zipfile.ZipFile(wheel) as archive:
        packaged = {name for name in archive.namelist() if name.startswith("ticker_afterlife/") and name.endswith(".py")}
        if packaged != set(sources) or any(archive.read(name) != path.read_bytes() for name, path in sources.items()):
            raise ValueError("Built wheel source bytes differ from the current package")
        if any(name.endswith(".key") or "/private/" in name or name.startswith("data/") for name in archive.namelist()):
            raise ValueError("Wheel unexpectedly contains private keys or workspace data")
    run([sys.executable, "-m", "pip", "install", "--no-deps", "--no-compile", "--target",
         str(installed), str(wheel)], cwd=outside, env=env)
    chosen = check_root / "chosen_home"
    release = chosen / "data" / "release"
    release.mkdir(parents=True)
    pd.DataFrame([{"ticker": "SMOKE", "cik": "123", "issuer_id": "123", "issuer_name": "Isolated Wheel Test",
                   "valid_from": "2020-01-01", "valid_to": None, "confidence": 0.9}]).to_parquet(
                       release / "identity.parquet", index=False)
    # Simulate restoring the versioned reference release asset, without giving
    # the installed package access to a checkout-style data/reference folder.
    reference_bytes = (ROOT / "data" / "reference" / "security_lifecycle.json").read_bytes()
    (release / "security_lifecycle.json").write_bytes(reference_bytes)
    smoke_env = dict(env)
    smoke_env.update(PYTHONPATH=str(installed), TICKER_AFTERLIFE_HOME=str(chosen))
    code = ("import json;import pandas as pd;import ticker_afterlife as ta;from ticker_afterlife import config;"
            "security=ta.assess_security('HTZ','2021-04-01',cik=1657853);"
            "history=ta.security_history('GOOG');"
            "goro=ta.assess_security('GORO','2026-07-21',cik=1515964);"
            "audited=ta.audit_security(pd.DataFrame({'ticker':['GOOG','GOOG'],'date':['2014-04-01','2014-04-04']}));"
            "print(json.dumps({'package':ta.__file__,'root':str(config.ROOT),"
            "'result':ta.resolve('SMOKE','2021-01-01'),'security_status':security['status'],"
            "'security_history_rows':len(history),'security_audit_flags':audited.ta_security_flag.tolist(),"
            "'goro_status':goro['status'],'goro_cik':goro.get('cik')},allow_nan=False))")
    explicit = json.loads(run([sys.executable, "-c", code], cwd=outside, env=smoke_env).stdout)
    if not Path(explicit["package"]).is_relative_to(installed) or Path(explicit["root"]) != chosen:
        raise AssertionError("Smoke test imported a checkout or selected the wrong explicit workspace")
    if explicit["result"]["status"] != "ok" or explicit["result"]["cik"] != "123":
        raise AssertionError("Installed wheel did not resolve the isolated fixture")
    if explicit["result"]["valid_to"] is not None:
        raise AssertionError("An open end must serialize to JSON null")
    if (explicit["security_status"] != "documented_symbol_gap" or explicit["security_history_rows"] == 0
            or explicit["security_audit_flags"] != ["mixed_security_lines"] * 2):
        raise AssertionError("Installed security APIs did not consume the restored release reference")
    if (chosen / "data" / "reference").exists():
        raise AssertionError("Security smoke accidentally relied on a checkout-style reference")
    if explicit["goro_status"] != "documented_episode" or explicit["goro_cik"] != "1515964":
        raise AssertionError("Installed wheel lost the reviewed GORO successor episode")
    research_smoke = {"available": False}
    research_path = ROOT / "data/release/name_model_lexical_v3.json"
    if research_path.exists():
        shutil.copy2(research_path, release / research_path.name)
        predict_code = ("import json;from ticker_afterlife import config,research_lexical as lexical;"
                        "model=json.loads((config.OUT/'name_model_lexical_v3.json').read_text());"
                        "pairs=[('Acme Corporation','Acme Corp'),('Gold Resource Corporation','Goldgroup Mining Inc.')];"
                        "print(json.dumps({'module':lexical.__file__,'scores':[lexical.predict(model,a,b) for a,b in pairs]},allow_nan=False))")
        installed_scores = json.loads(run([sys.executable, "-c", predict_code], cwd=outside, env=smoke_env).stdout)
        source_env = dict(smoke_env, PYTHONPATH=str(ROOT / "src"))
        source_scores = json.loads(run([sys.executable, "-c", predict_code], cwd=outside, env=source_env).stdout)
        if (not Path(installed_scores["module"]).is_relative_to(installed)
                or any(abs(a - b) > 1e-12 for a, b in zip(installed_scores["scores"], source_scores["scores"]))):
            raise AssertionError("Portable lexical research predictions differ from checkout predictions")
        research_smoke = {"available": True, "model_sha256": hashlib.sha256(research_path.read_bytes()).hexdigest(),
                          "installed_scores": installed_scores, "source_scores": source_scores,
                          "score_parity": True, "restored_from_release_asset": True}
    unseen_smoke = {"available": False}
    unseen_stage = ROOT / "data/experiments/round4_unseen"
    completion = unseen_stage / "final_unseal_completed.json"
    if completion.exists():
        # Exercise the new inference helper only on synthetic names. Real test
        # rows are never rescored by packaging or routine report regeneration.
        decision_path = unseen_stage / "chosen_policy_decision.json"
        decision = json.loads(decision_path.read_text(encoding="utf-8"))
        decision_sha = hashlib.sha256(decision_path.read_bytes()).hexdigest()
        if json.loads(completion.read_text(encoding="utf-8"))["decision_sha256"] != decision_sha:
            raise ValueError("Completed research evaluation does not match its frozen policy")
        model_folder = release / "frozen_unseen_models"
        model_folder.mkdir()
        for name, expected in decision["frozen_model_hashes"].items():
            frozen = unseen_stage / "pool_historical_stock/frozen_models" / name
            if hashlib.sha256(frozen.read_bytes()).hexdigest() != expected:
                raise ValueError("Frozen research model changed before wheel verification")
            shutil.copy2(frozen, model_folder / name)
        (release / "unseen_inference_inputs.json").write_text(json.dumps({
            "policy": decision["chosen_policy"], "hashes": decision["frozen_model_hashes"]}), encoding="utf-8")
        unseen_code = ("import json;from ticker_afterlife import config,research_unseen as unseen;"
                       "inputs=json.loads((config.OUT/'unseen_inference_inputs.json').read_text());"
                       "models=unseen.load_models(config.OUT/'frozen_unseen_models',inputs['hashes']);"
                       "pairs=[('Acme Corporation','Acme Corp'),('Cedar Industries','Birch Software')];"
                       "print(json.dumps({'module':unseen.__file__,'results':[unseen.predict(models,inputs['policy'],a,b) for a,b in pairs]},allow_nan=False))")
        installed_unseen = json.loads(run([sys.executable, "-c", unseen_code], cwd=outside, env=smoke_env).stdout)
        source_unseen = json.loads(run([sys.executable, "-c", unseen_code], cwd=outside,
                                       env=dict(smoke_env, PYTHONPATH=str(ROOT / "src"))).stdout)
        if not Path(installed_unseen["module"]).is_relative_to(installed):
            raise AssertionError("Unseen inference smoke imported the source checkout")
        for actual, expected in zip(installed_unseen["results"], source_unseen["results"], strict=True):
            for key in expected:
                if key in {"raw_v2_score", "lexical_v3_score"}:
                    if abs(actual[key] - expected[key]) > 1e-12:
                        raise AssertionError("Installed frozen-model scores differ from checkout")
                elif actual[key] != expected[key]:
                    raise AssertionError("Installed research policy decision differs from checkout")
        unseen_smoke = {"available": True, "decision_sha256": decision_sha,
                        "frozen_model_hashes": decision["frozen_model_hashes"],
                        "synthetic_names_only": True, "installed": installed_unseen,
                        "source": source_unseen, "score_and_decision_parity": True,
                        "production_identity_rules_changed": False}
    remediation_smoke = {"available": False}
    remediation_stage = ROOT / "data/experiments/round4_remediation"
    remediation_completion = remediation_stage / "final_unseal_completed.json"
    if remediation_completion.exists():
        completed = json.loads(remediation_completion.read_text(encoding="utf-8"))
        candidate_path = remediation_stage / "name_model_lexical_v3_weakdev_v1.json"
        candidate_hash = hashlib.sha256(candidate_path.read_bytes()).hexdigest()
        if candidate_hash != completed["model_sha256"]:
            raise ValueError("Fresh-assessment model changed before wheel verification")
        shutil.copy2(candidate_path, release / candidate_path.name)
        remediation_code = ("import json;from ticker_afterlife import config,research_remediation as rem;"
                            "model=json.loads((config.OUT/'name_model_lexical_v3_weakdev_v1.json').read_text());"
                            "rem.validate_model(model);"
                            "pairs=[('Acme Corporation','Acme Corp'),('Cedar Industries','Birch Software')];"
                            "print(json.dumps({'module':rem.__file__,'scores':[rem.predict(model,a,b) for a,b in pairs]},allow_nan=False))")
        installed_rem = json.loads(run([sys.executable, "-c", remediation_code], cwd=outside, env=smoke_env).stdout)
        source_rem = json.loads(run([sys.executable, "-c", remediation_code], cwd=outside,
                                   env=dict(smoke_env, PYTHONPATH=str(ROOT / "src"))).stdout)
        if (not Path(installed_rem["module"]).is_relative_to(installed)
                or any(abs(a-b) > 1e-12 for a, b in zip(installed_rem["scores"], source_rem["scores"], strict=True))):
            raise AssertionError("Installed development-only candidate differs from checkout")
        remediation_smoke = {"available": True, "model_sha256": candidate_hash,
                             "synthetic_names_only": True, "score_parity": True,
                             "installed": installed_rem, "source": source_rem,
                             "actual_fresh_test_rows_rescored": False}
    precision_smoke = {"available": False}
    precision_stage = ROOT / "data/experiments/round5_precision"
    precision_completion = precision_stage / "final_unseal_completed.json"
    if precision_completion.exists():
        completed = json.loads(precision_completion.read_text(encoding="utf-8"))
        candidate_path = precision_stage / "chosen_model.json"
        candidate_hash = hashlib.sha256(candidate_path.read_bytes()).hexdigest()
        if candidate_hash != completed["model_sha256"]:
            raise ValueError("Precision assessment model changed before wheel verification")
        shutil.copy2(candidate_path, release / "name_model_precision_round5.json")
        precision_code = ("import json;from ticker_afterlife import config,research_precision as precision;"
                          "model=json.loads((config.OUT/'name_model_precision_round5.json').read_text());"
                          "precision.validate_model(model);"
                          "pairs=[('Acme Corporation','Acme Corp'),('Cedar Industries','Birch Software'),"
                          "('Copper Holdings','Copper Technologies')];"
                          "print(json.dumps({'module':precision.__file__,'results':[precision.decide(model,a,b) for a,b in pairs]},allow_nan=False))")
        installed_precision = json.loads(run([sys.executable, "-c", precision_code], cwd=outside, env=smoke_env).stdout)
        source_precision = json.loads(run([sys.executable, "-c", precision_code], cwd=outside,
                                          env=dict(smoke_env, PYTHONPATH=str(ROOT / "src"))).stdout)
        if not Path(installed_precision["module"]).is_relative_to(installed):
            raise AssertionError("Precision inference smoke imported the source checkout")
        for actual, expected in zip(installed_precision["results"], source_precision["results"], strict=True):
            if set(actual) != set(expected):
                raise AssertionError("Installed precision decision schema differs")
            for key, value in expected.items():
                if key == "score":
                    if abs(actual[key] - value) > 1e-12:
                        raise AssertionError("Installed precision score differs")
                elif actual[key] != value:
                    raise AssertionError("Installed precision decision differs")
        precision_smoke = {"available": True, "model_sha256": candidate_hash,
                           "synthetic_names_only": True, "score_and_decision_parity": True,
                           "installed": installed_precision, "source": source_precision,
                           "actual_fresh_test_rows_rescored": False}
    default_env = dict(smoke_env)
    default_env.pop("TICKER_AFTERLIFE_HOME")
    # Isolate the test user's directory without repurposing the process HOME
    # environment or touching the real user's data directory.
    code = ("import json;from pathlib import Path;from unittest.mock import patch;"
            f"fake_home=Path({str(check_root / 'user')!r});"
            "scope=patch('pathlib.Path.home',return_value=fake_home);scope.start();"
            "from ticker_afterlife import config;scope.stop();"
            "print(json.dumps({'root':str(config.ROOT)}))")
    default = json.loads(run([sys.executable, "-c", code], cwd=outside, env=default_env).stdout)
    if Path(default["root"]) != check_root / "user" / ".ticker_afterlife":
        raise AssertionError("Wheel did not select the user data home")
    if (installed / "data").exists() or (check_root / "data").exists():
        raise AssertionError("Import created data in installation ancestors")
    report = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "wheel": wheel.name, "wheel_sha256": hashlib.sha256(wheel.read_bytes()).hexdigest(),
        "wheel_build_exit": 0, "wheel_install_exit": 0,
        "explicit_workspace_test": explicit, "default_user_home_test": default,
        "security_reference_sha256": hashlib.sha256(reference_bytes).hexdigest(),
        "security_reference_restored_from_release_asset": True,
        "lexical_research_model_smoke": research_smoke,
        "unseen_research_policy_smoke": unseen_smoke,
        "remediation_research_model_smoke": remediation_smoke,
        "precision_research_model_smoke": precision_smoke,
        "outside_checkout": True, "installation_directory_data_created": False,
        "network_index_disabled": True, "task_temp_directory": str(check_root),
        "package_source_byte_parity": True, "package_python_files_checked": len(sources),
        "package_source_hashes": {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in sources.items()},
    }
    if args.archive_dir:
        destination = args.archive_dir.resolve() / report["wheel_sha256"][:12] / wheel.name
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists() and hashlib.sha256(destination.read_bytes()).hexdigest() != report["wheel_sha256"]:
            raise ValueError("Existing archive does not match its wheel hash")
        shutil.copy2(wheel, destination)
        if hashlib.sha256(destination.read_bytes()).hexdigest() != report["wheel_sha256"]:
            raise ValueError("Archived wheel changed while copying")
        report["archived_wheel"] = str(destination)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
