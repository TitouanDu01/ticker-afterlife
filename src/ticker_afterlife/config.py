"""Paths and settings shared by every module.

Secrets never live in code. The SEC User-Agent comes from the environment
variable SEC_USER_AGENT (GitHub Actions secret) or, locally, from the
git-ignored file config.local.json at the project root.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

def _workspace_root(package_file: Path, *, home_setting: str | None, user_home: Path) -> Path:
    """Use an explicit workspace, the actual checkout, or a writable user home.

    TICKER_AFTERLIFE_HOME names the workspace root containing ``data/`` and
    optional ``config.local.json``. An installed wheel must never interpret
    its site-packages ancestors as that workspace.
    """
    if home_setting and home_setting.strip():
        return Path(home_setting).expanduser().resolve()
    package_file = package_file.resolve()
    checkout = package_file.parents[2]
    if ((checkout / "pyproject.toml").is_file()
            and (checkout / "src" / "ticker_afterlife" / "config.py").resolve() == package_file):
        return checkout
    return user_home / ".ticker_afterlife"


ROOT = _workspace_root(Path(__file__), home_setting=os.environ.get("TICKER_AFTERLIFE_HOME"), user_home=Path.home())
DATA = ROOT / "data"
RAW = DATA / "raw"            # downloaded snapshots, git-ignored (backfill cache)
RUNS = DATA / "runs"          # one parquet per source: compressed observation runs
EVENTS = DATA / "events"      # dated events (symbol changes, delistings, ...)
OUT = DATA / "release"        # the published identity database
STATE = DATA / "state"        # snapshot dates per source, last update info

for _p in (RAW, RUNS, EVENTS, OUT, STATE):
    _p.mkdir(parents=True, exist_ok=True)


def _local_config() -> dict:
    path = ROOT / "config.local.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def sec_user_agent() -> str:
    """User-Agent required by sec.gov ("Name email"). Fails loudly if missing."""
    value = os.environ.get("SEC_USER_AGENT") or _local_config().get("sec_user_agent")
    if not value or "@" not in value:
        raise RuntimeError(
            "SEC_USER_AGENT is missing. Set the environment variable (GitHub secret) "
            "or add {\"sec_user_agent\": \"Name email\"} to config.local.json."
        )
    return value


def massive_key() -> str | None:
    """Optional key for Massive (ex-Polygon). Sources using it are skipped without it."""
    return os.environ.get("MASSIVE_API_KEY") or _local_config().get("massive_api_key")


BROWSER_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def write_parquet_atomic(frame, path: Path) -> None:
    """Write next to the target then swap, so readers never see a half-written file."""
    import time
    tmp = path.with_suffix(path.suffix + ".tmp")
    frame.to_parquet(tmp, index=False, compression="zstd")
    for attempt in range(10):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:          # Windows: file briefly locked by a reader / OneDrive
            time.sleep(0.5 * (attempt + 1))
    raise PermissionError(f"could not replace {path}")
