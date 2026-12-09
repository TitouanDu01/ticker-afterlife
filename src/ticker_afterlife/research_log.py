"""Append-only public research notes with verifiable links between entries.

The journal stores questions, experiments, evidence and decision summaries.
It is not a transcript of private deliberation or a proof of source accuracy.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

STATUSES = {"verified", "implemented", "blocked", "rejected", "open", "partial", "corrected",
            "failed", "planned", "superseded"}
ORIGINS = {"live", "retrospective"}
REQUIRED = ("question", "action", "outcome", "status")
SECRET_KEYS = {"apikey", "api_key", "token", "access_token", "client_secret", "password", "secret", "authorization"}


def _digest(entry: dict) -> str:
    body = {k: v for k, v in entry.items() if k != "entry_hash"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def read_entries(path: Path) -> list[dict]:
    if not path.exists():
        return []
    entries, previous = [], "0" * 64
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            raise ValueError(f"Blank journal record at line {number}")
        entry = json.loads(line)
        if entry.get("previous_hash") != previous or entry.get("entry_hash") != _digest(entry):
            raise ValueError(f"Journal hash chain failed at line {number}")
        if entry.get("id") != f"R{number:06d}":
            raise ValueError(f"Journal entry sequence failed at line {number}")
        entries.append(entry)
        previous = entry["entry_hash"]
    return entries


def _normalize(raw: dict) -> dict:
    entry = dict(raw)
    for field in REQUIRED:
        if not isinstance(entry.get(field), str) or not entry[field].strip():
            raise ValueError(f"Journal requires nonempty {field}")
    if entry["status"] not in STATUSES:
        raise ValueError("Unknown research status")
    entry.setdefault("actor", "unspecified")
    entry.setdefault("category", "research")
    entry.setdefault("record_origin", "live")
    if entry["record_origin"] == "direct":
        entry["record_origin"] = "live"
    if entry["record_origin"] not in ORIGINS:
        raise ValueError("record_origin must be live or retrospective")
    entry.setdefault("event_date", datetime.now(timezone.utc).date().isoformat())
    datetime.strptime(entry["event_date"], "%Y-%m-%d")
    for field in ("source_urls", "artifacts", "tags"):
        entry.setdefault(field, [])
        if not isinstance(entry[field], list) or any(not isinstance(x, str) for x in entry[field]):
            raise ValueError(f"{field} must be a list of strings")
    for url in entry["source_urls"]:
        parts = urlsplit(url)
        if parts.scheme not in {"http", "https"} or not parts.netloc:
            raise ValueError("Research sources must have HTTP(S) URLs")
        if parts.username or parts.password or any(k.lower() in SECRET_KEYS for k, _ in parse_qsl(parts.query)):
            raise ValueError("Do not put credential-bearing URLs in the research journal")
    entry.setdefault("evidence", "")
    entry.setdefault("next_step", "")
    entry.setdefault("limitations", "")
    for field in ("id", "previous_hash", "entry_hash", "recorded_at_utc"):
        entry.pop(field, None)
    return entry


@contextmanager
def _lock(path: Path):
    lock = path.with_suffix(path.suffix + ".lock")
    deadline = time.monotonic() + 10
    while True:
        try:
            descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            if time.monotonic() >= deadline:
                raise RuntimeError("Research journal is locked by another writer") from None
            time.sleep(.05)
    try:
        os.close(descriptor)
        yield
    finally:
        lock.unlink(missing_ok=True)


def append_entries(path: Path, raw_entries: list[dict]) -> list[dict]:
    """Validate an entire batch before appending; existing records never rewritten."""
    normalized = [_normalize(entry) for entry in raw_entries]
    path.parent.mkdir(parents=True, exist_ok=True)
    with _lock(path):
        previous_entries = read_entries(path)
        previous = previous_entries[-1]["entry_hash"] if previous_entries else "0" * 64
        added = []
        for offset, entry in enumerate(normalized, len(previous_entries) + 1):
            entry["id"] = f"R{offset:06d}"
            entry["recorded_at_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            entry["previous_hash"] = previous
            entry["entry_hash"] = _digest(entry)
            previous = entry["entry_hash"]
            added.append(entry)
        if added:
            payload = "".join(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n" for entry in added)
            with path.open("a", encoding="utf-8", newline="\n") as target:
                target.write(payload)
                target.flush()
                os.fsync(target.fileno())
    return added


def render(entries: list[dict]) -> str:
    lines = ["# Research journal", "", "Generated from `docs/research_log.jsonl`. Append corrections instead of rewriting old entries.", "",
             "This records public research questions, experiments, evidence, decisions and next steps. "
             "Retrospective entries are reconstructed from saved reports, not verbatim or precisely timed transcripts. "
             "Hash links detect accidental edits; they do not verify the truth of source claims.", "",
             "## Research index", "", "| Entry | Date | Status | Question |", "|---|---|---|---|"]
    for entry in entries:
        question = entry["question"].replace("|", "/").replace("\n", " ")
        lines.append(f"| {entry['id']} | {entry['event_date']} | {entry['status']} | {question} |")
    lines += ["", "## Blocked paths and rejected inferences", "",
              "These outcomes describe a specific attempt or inference, not proof that a source can never work.", "",
              "| Entry | Status | Question | Next experiment |", "|---|---|---|---|"]
    for entry in entries:
        if entry["status"] in {"blocked", "rejected", "failed"}:
            question = entry["question"].replace("|", "/").replace("\n", " ")
            next_step = str(entry.get("next_step", "")).replace("|", "/").replace("\n", " ")
            lines.append(f"| {entry['id']} | {entry['status']} | {question} | {next_step} |")
    lines += ["", "## Ideas and open experiments", "",
              "Current priorities: [OPEN_QUESTIONS.md](OPEN_QUESTIONS.md). "
              "Candidate advances and failure criteria: [IDEAS.md](IDEAS.md). "
              "Narrative outline: [PROJECT_STORY_NOTES.md](PROJECT_STORY_NOTES.md)."]
    for entry in entries:
        lines += ["", f"## {entry['id']}: {entry['question']}", "",
                  f"**{entry['status']}** · {entry['event_date']} · {entry['actor']} · {entry['record_origin']}", "",
                  f"Action: {entry['action']}", "", f"Outcome: {entry['outcome']}"]
        for label, key in [("Evidence", "evidence"), ("Limitations", "limitations"), ("Next step", "next_step")]:
            if entry.get(key):
                value = entry[key]
                if not isinstance(value, str):
                    value = json.dumps(value, ensure_ascii=False)
                lines += ["", f"{label}: {value}"]
        if entry["source_urls"]:
            lines += ["", "Sources:", "", *[f"- <{url}>" for url in entry["source_urls"]]]
        if entry["artifacts"]:
            lines += ["", "Artifacts: " + ", ".join(f"`{name}`" for name in entry["artifacts"])]
        if entry.get("supersedes"):
            lines += ["", f"Corrects/supersedes: {entry['supersedes']}"]
    return "\n".join(lines) + "\n"
