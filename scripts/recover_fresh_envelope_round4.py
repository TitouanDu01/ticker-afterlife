"""Repair a lost key response, proving the original plaintext bytes unchanged.

No model, outcome, web call, sampling rule or cohort input is changed. The
original payload's sole unrecorded field is its creation timestamp. Rebuild the
deterministic rows, recover that timestamp by exact original SHA256 comparison
near the ciphertext write time, and re-encrypt the identical original bytes.
This is an authorized pre-registration transport repair, never a new test.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import threading

from cryptography.fernet import Fernet

import prepare_fresh_unseen_round4 as fresh


def recover() -> dict:
    base = fresh.STAGE
    manifest_path = base / "fresh_cohort_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if "envelope_recovery" in manifest:
        raise ValueError("Envelope recovery already completed; refuse another attempt")
    fresh.validate()
    original_manifest_sha = fresh.sha(manifest_path)
    cipher_path = base / "fresh_locked_test.fernet"
    original_cipher_sha = fresh.sha(cipher_path)
    original_mtime_us = cipher_path.stat().st_mtime_ns // 1000
    pool, blocked, aliases, info = fresh.exclusions()
    frame, _ = fresh.select_rows(pool, blocked, aliases)
    counts = fresh.validate_rows(frame, pool, blocked, aliases)
    if counts != manifest["counts"]:
        raise ValueError("Deterministic cohort counts differ; no resealing permitted")
    marker = "UNRECORDED_ORIGINAL_CREATION_TIMESTAMP"
    payload = {"created_at_utc": marker, "rows": frame.to_dict("records"),
               "role": "Fresh metadata-weak test, never training/tuning", "counts": counts,
               "source_scope": "Frozen cached SEC current/former names, historical-stock candidate screening only",
               "protocol_sha256": fresh.sha(base / "fresh_protocol.json")}
    template = (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    prefix, suffix = template.split(marker.encode("ascii"))
    prefix_hash = hashlib.sha256(prefix)
    target = manifest["locked_plaintext_sha256"]
    found, stop = [], threading.Event()
    epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)

    def search(offsets):
        for offset in offsets:
            if stop.is_set():
                return
            date = (epoch + timedelta(microseconds=original_mtime_us - offset)).isoformat()
            candidate = prefix_hash.copy()
            candidate.update(date.encode("ascii"))
            candidate.update(suffix)
            if candidate.hexdigest() == target:
                found.append(date)
                stop.set()
                return

    # Serialization/encryption precedes the NTFS file timestamp. Search only
    # this small pre-write clock window, never names, labels, parameters or
    # model results. An exact original digest match is mandatory.
    with ThreadPoolExecutor(max_workers=4) as executor:
        list(executor.map(search, [range(i, 250000, 4) for i in range(4)]))
    if not found:
        raise ValueError("Original timestamp not recovered within250ms; refuse nonidentical plaintext")
    plaintext = prefix + found[0].encode("ascii") + suffix
    if hashlib.sha256(plaintext).hexdigest() != target:
        raise ValueError("Original plaintext byte identity was not proved")

    archive = base / "failed_key_capture_envelope"
    archive.mkdir(exist_ok=False)
    for name in ["fresh_cohort_manifest.json"] + list(manifest["files"]):
        shutil.copy2(base / name, archive / name)
    key = Fernet.generate_key()
    cipher = Fernet(key).encrypt(plaintext)
    if Fernet(key).decrypt(cipher) != plaintext:
        raise ValueError("Replacement envelope failed local round trip")
    # Root explicitly approved a private controlled artifact after the lost
    # background response. Its path/bytes are never published in the audit.
    vault = Path(os.environ["TEMP"]) / "ticker_afterlife_adjudicator_remediation"
    vault.mkdir(exist_ok=True)
    key_path = vault / (hashlib.sha256(cipher).hexdigest() + ".key")
    if key_path.exists():
        raise ValueError("Refuse to overwrite a retained envelope key")
    key_path.write_bytes(key)
    cipher_path.write_bytes(cipher)
    record = {"recovered_at_utc": fresh.now(), "reason": "Background execution returned before completion; orchestration did not retain the session's key-bearing response.",
              "root_approval": "Explicit pre-registration/fit/score recovery authorization in current session.",
              "failed_manifest_sha256": original_manifest_sha,
              "failed_cipher_sha256": original_cipher_sha,
              "replacement_cipher_sha256": hashlib.sha256(cipher).hexdigest(),
              "unchanged_plaintext_sha256": target, "original_payload_created_at_utc": found[0],
              "plaintext_byte_identity_proved": True, "source_script_selection_hashes_unchanged": True,
              "fresh_model_calls_before_recovery": 0, "fresh_rows_shared_before_recovery": False,
              "sampling_rule_changed": False, "assessment_count": 0,
              "preserved_failed_envelope": archive.relative_to(fresh.ROOT).as_posix(),
              "key_retention": "Private controlled artifact; path/bytes withheld until separate root hash-bound final authorization."}
    fresh.write(base / "envelope_recovery.json", record)
    manifest["files"]["fresh_locked_test.fernet"] = fresh.sha(cipher_path)
    manifest["files"]["envelope_recovery.json"] = fresh.sha(base / "envelope_recovery.json")
    manifest["file_bytes"]["fresh_locked_test.fernet"] = cipher_path.stat().st_size
    manifest["file_bytes"]["envelope_recovery.json"] = (base / "envelope_recovery.json").stat().st_size
    manifest["locked_encrypted_sha256"] = fresh.sha(cipher_path)
    manifest["fresh_locked_test_sha256"] = fresh.sha(cipher_path)
    manifest["envelope_recovery"] = record
    manifest["usable_envelope_frozen_at_utc"] = fresh.now()
    script = Path(__file__).resolve()
    manifest["inputs"][script.relative_to(fresh.ROOT).as_posix()] = fresh.sha(script)
    fresh.write(manifest_path, manifest)
    validation = fresh.validate()
    fresh.write(base / "fresh_source_validation.json", validation)
    return {"retained_key_artifact": str(key_path), "manifest_sha256": fresh.sha(manifest_path),
            "protocol_sha256": manifest["protocol_sha256"], "counts": counts,
            "unchanged_plaintext_sha256": target, "recovery": record, "validation": validation}


if __name__ == "__main__":
    print(json.dumps(recover()))
