"""Evidence gates must not convert discovery/lookup/schedules into exact actions."""
import importlib.util
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts/verify_pending_events_round2_20261115.py"
spec = importlib.util.spec_from_file_location("pending_round2", MODULE_PATH)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def valid_action():
    return dict(evidence_kind="exact_primary_action", date_basis="native_effective_date", date="2016-04-15",
                source_url="https://otce.finra.org/source", source_sha256="a" * 64,
                source_hash_kind="downloaded_document_bytes", event_type="symbol_change", old_ticker="HECC", new_ticker="HECCQ")


def test_exact_native_action_passes():
    assert audit.eligible_exact_action(valid_action())


def test_lookup_source_and_prospective_schedule_cannot_pass():
    for field, value in [("evidence_kind", "cik_search_hit"), ("date_basis", "announcement_date"),
                         ("date_basis", "anticipated_trading_date"), ("source_hash_kind", "curated_excerpt_not_native_bytes"),
                         ("source_sha256", "")]:
        action = valid_action()
        action[field] = value
        assert not audit.eligible_exact_action(action)


def test_invalid_calendar_date_cannot_be_promoted():
    action = valid_action()
    action["date"] = "2016-02-30"
    assert not audit.eligible_exact_action(action)


def test_finra_parser_keeps_effective_and_announcement_distinct():
    raw = b"Daily List Date|Type|New Symbol|Old Symbol|New Company Name|Old Company Name|Effective Date|Comments\n14-APR-2016 16:19:09|Symbol Change|HECCQ|HECC|Hydrocarb|Hydrocarb|15-APR-16|Bankruptcy Filed\n"
    r = audit.parse_finra_member(raw).iloc[0]
    assert r.date == "2016-04-15"
    assert r.raw_list_date.startswith("14-APR-2016")
    assert r.raw_comments == "Bankruptcy Filed"


def test_suffix_flag_is_only_review_risk_not_issuer_reassignment_label():
    assert audit.suffix_risk("HECC", "HECCQ") == "temporary_or_status_suffix_added"
    assert audit.suffix_risk("BHFWV", "BHF") == "possible_when_issued_or_other_class_verify"
    assert audit.suffix_risk("CIPH", "AWH") == "not_determined"
