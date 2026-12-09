import importlib.util
import json
from pathlib import Path
from urllib.parse import urlencode
from uuid import uuid4

import pandas as pd
import pytest

from ticker_afterlife.sources import nyse_actions as nyse


def record(**changes):
    return {"action_date": "2026-07-20", "action_status": "Effective before the Open", "action_type": "New Listing",
            "issue_symbol": "GORO", "issuer_name": "Goldgroup Mining Inc.",
            "updated_at": "2026-07-17T16:55:44.826871-04:00", "market_event": str(uuid4()), **changes}


def parse(rows, **changes):
    payload = {"count": len(rows), "next": None, "previous": None, "results": rows, **changes}
    return nyse.parse_page(json.dumps(payload).encode(), start="2026-07-01", end="2026-07-31", page=1,
                           retrieved_at="2026-11-14T15:00:00+00:00")


def collector():
    path = Path(__file__).resolve().parents[1] / "scripts/collect_nyse_actions.py"
    spec = importlib.util.spec_from_file_location("collect_nyse_actions", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_null_out_of_query_invalid_days_and_spaced_symbols_are_quarantined():
    rows = [record(), record(action_date=None, issue_symbol="MYND"), record(action_date="2020-11-09"),
            record(action_date="2026-07-40"), record(action_date=20260720),
            *[record(issue_symbol=symbol) for symbol in ("PSA PRU", "VII WS", "RVTY 26", "BRK-B")]]
    accepted, rejected, info = parse(rows)
    assert accepted.ticker.tolist() == ["GORO"]
    assert rejected.reason.value_counts().to_dict() == {"ambiguous_or_noncanonical_symbol": 4,
                                                       "invalid_action_date": 2, "missing_action_date": 1,
                                                       "out_of_query_action_date": 1}
    assert info["server_count"] == 9 and info["accepted_rows"] == 1
    assert info["query_completeness"] == "not_established"
    assert "MYND" in rejected.raw_record.str.cat()


def test_native_semantics_stay_evidence_only_and_update_is_never_publication():
    accepted, _, _ = parse([record()])
    evidence = nyse.evidence(accepted)
    assert evidence.action_status.iloc[0] == "Effective before the Open"
    assert evidence.updated_at.iloc[0] == "2026-07-17T16:55:44.826871-04:00"
    assert evidence.published_date.eq("").all() and evidence.cik.eq("").all()
    assert evidence.first_date.eq("2026-07-20").all() and evidence.last_date.eq("2026-07-20").all()
    assert evidence.date_basis.eq("exchange_asserted_market_action_date_not_actual_execution").all()
    assert evidence.source.eq("nyse_corpax").all()
    assert not any(name in evidence for name in ("issuer_id", "vote", "valid_from", "valid_to", "label"))
    assert evidence.raw_sha256.str.len().eq(64).all()


@pytest.mark.parametrize("change", [{"results": {}}, {"count": True}, {"count": -1}, {"count": 0}, {"previous": 42}])
def test_malformed_page_schema_fails_closed(change):
    with pytest.raises(ValueError):
        parse([record()], **change)


def test_malformed_row_types_and_identifiers_remain_in_quarantine():
    accepted, rejected, _ = parse([record(issuer_name={}), record(updated_at="2026-07-17"),
                                   record(market_event="not-a-uuid"), {"issue_symbol": "FAKE"}])
    assert accepted.empty and len(rejected) == 4


def test_pagination_cannot_change_endpoint_dates_sequence_or_page_size():
    good = nyse.page_url("2026-07-01", "2026-07-31", 2)
    parse([record()], next=good)
    parse([record()], next=good.replace("www.nyse.com/api/nyseservice/v1/corpax/", "api.nyse.com/corpax/").replace("&page=", "&&page="))
    for link in [good.replace("www.nyse.com", "untrusted.example"), good.replace("page=2", "page=3"),
                 good.replace("page_size=100", "page_size=1000"), good.replace("2026-07-01", "2000-01-01")]:
        with pytest.raises(ValueError, match="Pagination"):
            parse([record()], next=link)
    with pytest.raises(ValueError):
        nyse.page_url("2026-07-01", "2026-07-31", 6)


class Response:
    def __init__(self, status=200):
        self.status_code = status
        self.headers = {"Content-Type": "application/json"}
    def __enter__(self):
        return self
    def __exit__(self, *args):
        pass
    def iter_content(self, size):
        yield b'{"count":0,"next":null,"previous":null,"results":[]}'


class Session:
    def __init__(self, status=200):
        self.calls, self.status = [], status
    def get(self, url, **kwargs):
        assert kwargs["allow_redirects"] is False
        self.calls.append(url)
        return Response(self.status)


def test_verified_cache_is_offline_and_tampering_never_triggers_redownload(tmp_path):
    module = collector()
    session = Session()
    cache = module.Cache(tmp_path, session=session)
    raw, _ = cache.obtain(*nyse.RANGES[0], 1)
    offline = module.Cache(tmp_path, offline=True, session=session)
    assert offline.obtain(*nyse.RANGES[0], 1)[0] == raw
    assert len(session.calls) == 1
    raw_path = next(p for p in tmp_path.glob("corpax_*.json") if not p.name.endswith("acquisition.json"))
    raw_path.write_bytes(b"tampered")
    with pytest.raises(ValueError, match="mismatch"):
        module.Cache(tmp_path, session=session).obtain(*nyse.RANGES[0], 1)
    assert len(session.calls) == 1


def test_spacing_nine_request_cap_and_persistent_block(tmp_path):
    module = collector()
    clock = [0.]
    waits = []
    def sleep(seconds):
        waits.append(seconds)
        clock[0] += seconds
    session = Session()
    cache = module.Cache(tmp_path / "budget", session=session, clock=lambda: clock[0], sleep=sleep)
    for start, end in nyse.RANGES:
        for page in range(1, 4):
            cache.obtain(start, end, page)
    assert len(session.calls) == 9 and waits == [5.] * 8
    assert cache.obtain("2026-08-01", "2026-08-31", 1) is None
    assert cache.obtain(*nyse.RANGES[1], 4) is None  # continuation never resets the request budget
    assert len(session.calls) == 9
    blocked_session = Session(429)
    blocked_stage = tmp_path / "blocked"
    blocked = module.Cache(blocked_stage, session=blocked_session)
    assert blocked.obtain(*nyse.RANGES[0], 1) is None
    assert blocked.obtain(*nyse.RANGES[1], 1) is None
    assert len(blocked_session.calls) == 1
    assert module.Cache(blocked_stage, session=blocked_session).obtain(*nyse.RANGES[2], 1) is None
    assert len(blocked_session.calls) == 1


def test_invalid_collection_limits_fail_before_network(tmp_path, monkeypatch):
    module = collector()
    monkeypatch.setattr(module.requests, "Session", lambda: pytest.fail("Network initialization must not occur"))
    with pytest.raises(SystemExit):
        module.main(["--max-pages", "6", "--stage", str(tmp_path)])


def test_explicit_continuation_pages_keep_the_same_strict_date_and_symbol_policy():
    for page in [4, 5]:
        raw = json.dumps({"count": 410, "next": None, "previous": None,
                          "results": [record(), record(action_date=None)]}).encode()
        accepted, rejected, info = nyse.parse_page(raw, start="2026-07-01", end="2026-07-31", page=page,
                                                  retrieved_at="2026-11-14T15:40:00+00:00")
        assert len(accepted) == len(rejected) == 1
        assert accepted.source_url.iloc[0] == nyse.page_url("2026-07-01", "2026-07-31", page)
        assert info["query_completeness"] == "not_established"
