"""Small HTTP helper: retries with backoff and a per-host minimum interval."""
from __future__ import annotations

import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse

import requests

_last_call: dict[str, float] = {}
# Minimum seconds between two calls to the same host (publisher rate limits).
MIN_INTERVAL = {
    "www.sec.gov": 0.15,          # SEC allows 10 requests/s
    "data.sec.gov": 0.15,
    "efts.sec.gov": 0.15,
    "api.massive.com": 12.5,      # free plan: 5 calls/min
    "web.archive.org": 30.0,      # bursts get HTTP 429 and an IP block for a while
    "api.finra.org": 0.5,
    "api.nasdaq.com": 1.0,
}
RETRY_STATUS = {429, 500, 502, 503, 504}


class FetchError(RuntimeError):
    pass


class NotFound(FetchError):
    """HTTP 404: the resource does not exist (holiday index, missing archive day)."""


class RateLimited(FetchError):
    """The publisher requested a long cooldown; retry on a later run."""


def _retry_after(value: str | None) -> float | None:
    if not value:
        return None
    try:
        return max(0.0, float(value))
    except ValueError:
        try:
            stamp = parsedate_to_datetime(value)
            if stamp.tzinfo is None:
                stamp = stamp.replace(tzinfo=timezone.utc)
            return max(0.0, (stamp - datetime.now(timezone.utc)).total_seconds())
        except (TypeError, ValueError, OverflowError):
            return None


def get(url: str, *, headers: dict | None = None, params: dict | None = None,
        method: str = "GET", json_body: dict | None = None, tries: int = 5,
        timeout: int = 60, ok_status: tuple[int, ...] = (200,)) -> requests.Response:
    if tries < 1:
        raise ValueError("tries must be at least 1")
    host = urlparse(url).hostname or ""
    if not host.endswith("sec.gov") and any("@" in str(v) for v in (headers or {}).values()):
        # The SEC asks for a contact e-mail in the User-Agent; no other host may receive it.
        raise ValueError(f"a contact e-mail header is reserved for sec.gov, not {host}")
    wait = MIN_INTERVAL.get(host, 0.2)
    last_error = ""
    for attempt in range(tries):
        elapsed = time.monotonic() - _last_call.get(host, 0.0)
        if elapsed < wait:
            time.sleep(wait - elapsed)
        _last_call[host] = time.monotonic()
        retry_after = None
        try:
            resp = requests.request(method, url, headers=headers, params=params,
                                    json=json_body, timeout=timeout)
        except requests.RequestException as exc:
            last_error = type(exc).__name__   # never repr(exc): it can hold the URL + apiKey
        else:
            if resp.status_code in ok_status:
                return resp
            last_error = f"HTTP {resp.status_code}"
            if resp.status_code == 404:
                raise NotFound(f"{method} {host}{urlparse(url).path}: HTTP 404")
            if resp.status_code not in RETRY_STATUS:
                break
            retry_after = _retry_after(resp.headers.get("Retry-After"))
        # Do not tie up an update for hours or retry before a long server cooldown.
        # A later scheduled run can recover this source while other sources proceed.
        if (host == "web.archive.org" and "429" in last_error) or (retry_after or 0) > 60:
            raise RateLimited(f"{method} {host}{urlparse(url).path}: cooldown requested; retry later")
        if attempt + 1 >= tries:
            break
        slow = host == "api.massive.com"
        backoff = min(60, 2 ** attempt * (30 if slow else 1))
        time.sleep(max(backoff, retry_after or 0))
    # Never echo request headers or params: they may hold keys or the SEC contact.
    raise FetchError(f"{method} {host}{urlparse(url).path} failed: {last_error}")
