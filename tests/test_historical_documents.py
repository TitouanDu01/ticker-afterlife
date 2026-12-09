"""Publication claims must not silently become security lifetimes."""
import hashlib
import importlib.util
from pathlib import Path

import pandas as pd
import pytest

from ticker_afterlife.sources.historical_documents import (
    MAIL_URL, discover_nms_notices, evidence, parse_canslim, parse_nasd_notice,
)

STAMP = "2026-11-14T13:00:00+00:00"
NOTICE = "https://www.finra.org/rules-guidance/notices/84-59"


def mailing_list(body="A       ASTRA AB SPON ADR A SH\nAA      ALUMINUM CO AMER COM\nZLC X   ZALE CORP WT A"):
    return ("<html><p><strong>Date:</strong> Mon, 7 Apr 1997 08:31:32 -0600</p>"
            "<pre>Subject: List of Stock Symbols/Company Names\n"
            "- ----------- cut here ---------------\n" + body +
            "\n- ---End of forwarded mail from owner</pre></html>").encode()


def notice(body, *, date="1984-11-07", number="84-59"):
    return (f'<html><main><p>Notice To Members {number}</p>'
            f'<time datetime="{date}T12:00:00Z">Publication day</time>'
            '<h1>National Market System</h1>' + body + '</main></html>').encode()


def test_mailed_inventory_has_publication_day_without_listing_or_exchange():
    raw = mailing_list()
    facts = parse_canslim(raw, retrieved_at=STAMP)
    assert list(facts.ticker) == ["A", "AA"]
    assert facts.raw_sha256.eq(hashlib.sha256(raw).hexdigest()).all()
    assert facts.published_date.eq("1997-04-07").all()
    assert facts.announced_effective_date.eq("").all()
    assert facts.exchange.eq("").all()
    assert facts.effective_date_basis.eq("unknown_underlying_inventory_date").all()
    assert facts.attrs["ambiguous_rows"] == [{"line": 4, "raw_text": "ZLC X   ZALE CORP WT A"}]
    output = evidence(facts)
    assert output.cik.eq("").all()
    assert output.first_date.eq(output.last_date).all()
    assert output.date_basis.str.contains("not_ticker_validity").all()
    assert "event_type" not in output


def test_raw_security_descriptions_are_not_assumed_common_stock():
    facts = parse_canslim(mailing_list("QWRTW   EXAMPLE WARRANTS\nFUND    EXAMPLE CLOSED END FUND"), retrieved_at=STAMP)
    assert facts.name.tolist() == ["EXAMPLE WARRANTS", "EXAMPLE CLOSED END FUND"]
    assert "security_type" not in facts


def test_class_codes_in_fixed_symbol_field_cannot_invent_bare_tickers():
    facts = parse_canslim(mailing_list("AA      ALUMINUM CO AMER COM\nBRK  A  BERKSHIRE HATHAWAY CL A\nBF   B  BROWN FORMAN CL B"), retrieved_at=STAMP)
    assert facts.ticker.tolist() == ["AA"]
    assert len(facts.attrs["ambiguous_rows"]) == 2


def test_nms_schedule_and_deletion_are_separate_from_publication():
    body = '''<p>The issues scheduled to join NASDAQ/NMS on Tuesday, November 20, 1984 are:</p>
        <table><tr><th>Symbol</th><th>Company Name</th><th>Location</th></tr>
        <tr><td>AQTN</td><td>Aequitron Medical, Inc.</td><td>Minnesota</td></tr></table>
        <p>NASDAQ/NMS Deletions</p>
        <table><tr><th>Symbol</th><th>Security Name</th><th>Date</th></tr>
        <tr><td>AIGR</td><td>American International Group</td><td>10/11/84</td></tr></table>'''
    facts = parse_nasd_notice(notice(body), source_url=NOTICE, retrieved_at=STAMP)
    assert facts.published_date.tolist() == ["1984-11-07", "1984-11-07"]
    assert facts.announced_effective_date.tolist() == ["1984-11-20", "1984-10-11"]
    assert facts.claim_type.tolist() == ["prospective_nms_designation_claim", "nms_designation_deletion_claim"]
    assert facts.effective_date_basis.tolist() == ["explicit_announced_schedule", "explicit_row_status_date"]
    assert "delisting" not in set(facts.claim_type)


def test_name_changes_keep_new_old_roles_without_inventing_identity():
    body = '''<p>NASDAQ/NMS Symbol AND/OR Name Changes</p>
        <table><tr><th>New/Old Symbol</th><th>New/Old Security Name</th><th>Date of Change</th></tr>
        <tr><td>CNSL/CNSL</td><td>Consul Restaurant/Consul Corporation</td><td>10/8/84</td></tr>
        <tr><td>NEW/OLD</td><td>Example New/Example Old</td><td>10/9/84</td></tr></table>'''
    facts = parse_nasd_notice(notice(body), source_url=NOTICE, retrieved_at=STAMP)
    assert facts.ticker.tolist() == ["CNSL", "CNSL", "NEW", "OLD"]
    assert facts.related_ticker.tolist() == ["CNSL", "CNSL", "OLD", "NEW"]
    assert facts.transition_role.tolist() == ["incoming", "outgoing", "incoming", "outgoing"]
    assert facts.name.iloc[0] == "Consul Restaurant/Consul Corporation"
    assert "cik" not in facts


def test_index_discovers_actual_nms_equity_links_only():
    raw = b'''<table>
      <tr><td><a href="/rules-guidance/notices/84-59">84-59</a></td><td>NMS grows to 1,142 securities</td></tr>
      <tr><td><a href="/rules-guidance/notices/96-79">96-79</a></td><td>FIPS bond symbol changes</td></tr>
      <tr><td><a href="https://evil.example/rules-guidance/notices/84-49">84-49</a></td><td>NMS securities additions</td></tr>
    </table>'''
    assert discover_nms_notices(raw, index_url="https://www.finra.org/rules-guidance/notices") == [
        {"source_url": NOTICE, "index_url": "https://www.finra.org/rules-guidance/notices", "index_description": "84-59 NMS grows to 1,142 securities"}
    ]


@pytest.mark.parametrize("url", ["https://evil.example/rules-guidance/notices/84-59", NOTICE + "?x=1", NOTICE.replace("https:", "http:")])
def test_notice_rejects_unattributed_urls(url):
    with pytest.raises(ValueError, match="canonical FINRA"):
        parse_nasd_notice(notice(""), source_url=url, retrieved_at=STAMP)


def test_date_and_source_scopes_fail_closed():
    with pytest.raises(ValueError, match="inconsistent"):
        parse_nasd_notice(notice("", date="1985-11-07"), source_url=NOTICE, retrieved_at=STAMP)
    with pytest.raises(ValueError, match="scoped"):
        parse_canslim(mailing_list(), source_url=MAIL_URL + "?x=1", retrieved_at=STAMP)
    with pytest.raises(ValueError, match="timezone"):
        parse_canslim(mailing_list(), retrieved_at="2026-11-14T13:00:00")


def test_fixed_income_table_cannot_pass_as_equity():
    body = '''<table><tr><th>Symbol</th><th>Company Name</th><th>Coupon</th><th>Maturity</th></tr>
        <tr><td>BOND</td><td>Bond example</td><td>8%</td><td>1990</td></tr></table>'''
    with pytest.raises(ValueError, match="No supported equity"):
        parse_nasd_notice(notice(body), source_url=NOTICE, retrieved_at=STAMP)


def test_reported_joined_pending_and_security_header_are_not_lost_or_confused():
    body = '''<p>As of November 13, 1984, the following issues joined the Nasdaq National Market:</p>
        <table><tr><th>Symbol</th><th>Company</th><th>Entry Date</th></tr>
        <tr><td>EXBT</td><td>Exabyte Corporation</td><td>11/2/84</td></tr></table>
        <p>Nasdaq National Market Pending Additions</p><p>The following issues have filed for inclusion on effectiveness of registration statements. Their inclusion may commence prior to the next phase-in.</p>
        <table><tr><th>Symbol</th><th>Company</th></tr><tr><td>HNSI</td><td>Home Nutritional Services</td></tr></table>
        <p>Nasdaq National Market Deletions</p>
        <table><tr><th>Symbol</th><th>Security</th><th>Date</th></tr><tr><td>RDGC</td><td>Reading Company</td><td>10/16/84</td></tr></table>'''
    facts = parse_nasd_notice(notice(body), source_url=NOTICE, retrieved_at=STAMP)
    assert facts.claim_type.tolist() == ["reported_nms_designation_claim", "pending_nms_designation_claim", "nms_designation_deletion_claim"]
    assert facts.announced_effective_date.tolist() == ["1984-11-02", "", "1984-10-16"]
    assert facts.effective_date_basis.tolist() == ["explicit_row_entry_date", "not_resolved", "explicit_row_status_date"]


def test_short_table_schedule_reuses_only_unique_explicit_matching_day():
    body = '''<p>An additional two securities will join on Tuesday, June 19, 1984.</p>
        <p>The securities scheduled to join NMS on Tuesday, June 19, are:</p>
        <table><tr><th>Symbol</th><th>Company</th></tr><tr><td>AAME</td><td>Atlantic American Corporation</td></tr></table>'''
    facts = parse_nasd_notice(notice(body), source_url=NOTICE, retrieved_at=STAMP)
    assert facts.announced_effective_date.tolist() == ["1984-06-19"]
    assert "June 19, 1984" in facts.context.iloc[0]
    unmatched = body.replace("scheduled to join NMS on Tuesday, June 19", "scheduled to join NMS on Tuesday, July 3")
    facts = parse_nasd_notice(notice(unmatched), source_url=NOTICE, retrieved_at=STAMP)
    assert facts.announced_effective_date.tolist() == [""]


def test_blank_name_header_needs_explicit_change_heading_and_wrapped_pair_is_quarantined():
    body = '''<p>Nasdaq National Market Symbol and/or Name Changes</p>
        <p>The following changes occurred since October 23, 1984.</p>
        <table><tr><th>New/Old Symbol</th><th></th><th>Date of Change</th></tr>
        <tr><td>INTK/ENTC</td><td>INOTEK Technologies Corp./Entronics Corp.</td><td>11/1/84</td></tr>
        <tr><td>TELU/FARA</td><td>Total-Tel USA Communications, Inc./Faradyne</td><td></td></tr>
        <tr><td></td><td>Electronics Corp.</td><td>11/7/84</td></tr></table>'''
    facts = parse_nasd_notice(notice(body), source_url=NOTICE, retrieved_at=STAMP)
    assert facts.ticker.tolist() == ["INTK", "ENTC"]
    assert facts.announced_effective_date.eq("1984-11-01").all()
    assert len(facts.attrs["context_qualified_blank_headers"]) == 1
    reasons = [x["reason"] for x in facts.attrs["skipped_rows_or_tables"]]
    assert reasons == ["wrapped_change_row_requires_review", "ambiguous_new_old_symbols"]
    unsafe = body.replace("Nasdaq National Market Symbol and/or Name Changes", "Nasdaq National Market unrelated table")
    with pytest.raises(ValueError, match="No supported equity"):
        parse_nasd_notice(notice(unsafe), source_url=NOTICE, retrieved_at=STAMP)


def test_joining_schedule_and_issues_listed_entry_wording_preserve_three_clocks():
    body = '''<p>Additional securities will join the NASDAQ National Market System on November 13, 1984.</p>
        <p>The securities joining NASDAQ/NMS on Tuesday, November 13, are:</p>
        <table><tr><th>Symbol</th><th>Company</th></tr><tr><td>NEW</td><td>New Example</td></tr></table>
        <p>As of November 5, 1984, the following issues listed on the Nasdaq National Market:</p>
        <table><tr><th>Symbol</th><th>Company</th><th>Entry Date</th></tr>
        <tr><td>OLD</td><td>Old Example</td><td>11/1/84</td></tr></table>'''
    facts = parse_nasd_notice(notice(body), source_url=NOTICE, retrieved_at=STAMP)
    assert facts.claim_type.tolist() == ["prospective_nms_designation_claim", "reported_nms_designation_claim"]
    assert facts.announced_effective_date.tolist() == ["1984-11-13", "1984-11-01"]
    assert facts.published_date.eq("1984-11-07").all()


def test_interim_commenced_trading_claim_is_reported_and_may_commence_stays_pending():
    body = '''<p>NASDAQ/NMS Interim Additions</p>
        <p>The following issues have been declared effective and commenced trading in NASDAQ/NMS since October 1, 1984:</p>
        <table><tr><th>Symbol</th><th>Security</th><th>Date of Entry</th></tr>
        <tr><td>DONE</td><td>Completed Example</td><td>10/2/84</td></tr></table>
        <p>NASDAQ/NMS Interim Additions</p>
        <table><tr><th>Symbol</th><th>Security</th><th>Date of Entity</th></tr>
        <tr><td>PAST</td><td>Interim Example</td><td>10/3/84</td></tr></table>
        <p>NASDAQ/NMS Pending Additions</p>
        <p>The following issues have filed for inclusion. Their inclusion may commence prior to the next phase-in.</p>
        <table><tr><th>Symbol</th><th>Company</th></tr><tr><td>WAIT</td><td>Pending Example</td></tr></table>'''
    facts = parse_nasd_notice(notice(body), source_url=NOTICE, retrieved_at=STAMP)
    assert facts.claim_type.tolist() == ["reported_nms_designation_claim", "reported_nms_designation_claim", "pending_nms_designation_claim"]
    assert facts.announced_effective_date.tolist() == ["1984-10-02", "1984-10-03", ""]
    assert facts.effective_date_basis.iloc[1] == "explicit_row_status_date"


def test_mandatory_will_enter_wording_keeps_its_explicit_schedule():
    body = '''<p>The following securities will enter NASDAQ/NMS under mandatory Tier 1 criteria on November 11, 1984:</p>
        <table><tr><th>Symbol</th><th>Company</th></tr>
        <tr><td>NEW</td><td>Mandatory Example</td></tr></table>'''
    facts = parse_nasd_notice(notice(body), source_url=NOTICE, retrieved_at=STAMP)
    assert facts.claim_type.tolist() == ["prospective_nms_designation_claim"]
    assert facts.announced_effective_date.tolist() == ["1984-11-11"]
    assert facts.published_date.tolist() == ["1984-11-07"]


def test_released_document_evidence_does_not_change_votes_events_or_ml_labels(tmp_path, monkeypatch):
    """Exercise the actual release readers with a conflicting historical name."""
    from ticker_afterlife import build, config, events, historical, ml, observed
    from ticker_afterlife.runs import RUN_COLS

    for attr, folder in [("DATA", tmp_path), ("OUT", tmp_path / "release"),
                         ("RAW", tmp_path / "raw"), ("RUNS", tmp_path / "runs"),
                         ("STATE", tmp_path / "state"), ("EVENTS", tmp_path / "events")]:
        folder.mkdir(parents=True, exist_ok=True)
        monkeypatch.setattr(config, attr, folder)
    current = {"source": "sec_daily", "ticker": "A", "cik": "111", "figi": "",
               "name": "CURRENT ISSUER CORP", "key_name": "", "exchange": "NYSE", "sec_type": "CS",
               "first_seen": "2026-11-14", "last_seen": "2026-11-14", "n_obs": 1}
    pd.DataFrame([current], columns=RUN_COLS).to_parquet(config.RUNS / "sec_daily.parquet", index=False)
    pd.DataFrame([{"cik": "111", "name": "CURRENT ISSUER CORP", "first_filing": "2020-01-01", "last_filing": "2026-11-14"}]).to_parquet(config.OUT / "sec_issuers.parquet", index=False)
    pd.DataFrame(columns=["cik", "name", "from", "to"]).to_parquet(config.OUT / "sec_name_history.parquet", index=False)
    snapshot_dir = config.RAW / "massive_hist"
    snapshot_dir.mkdir()
    pd.DataFrame([{"ticker": "A", "name": "CURRENT ISSUER CORP", "cik": "111",
                   "primary_exchange": "XNYS", "type": "CS", "composite_figi": ""}]).to_parquet(snapshot_dir / "2026-11-14.parquet", index=False)
    # Use the same SEC-corroborated snapshot loader as the ML report, with no
    # monkeypatched label-generation or file-reading functions.
    spec = importlib.util.spec_from_file_location("historical_doc_evaluation_test", Path(__file__).parents[1] / "scripts" / "evaluate.py")
    evaluation = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(evaluation)
    before_claims = build.load_claims(seen={})
    before_votes = build._vote(before_claims)
    before_pairs = ml.make_pairs(evaluation.confirmed_massive_snaps(), evaluation.sec_name_table(), max_per_class=4)
    historical_claims = evidence(parse_canslim(mailing_list("A       CONFLICTING HISTORICAL INVENTORY NAME"), retrieved_at=STAMP))
    historical_claims.to_parquet(config.OUT / "historical_document_evidence.parquet", index=False)
    loaded = historical.build_evidence()
    assert loaded.source.tolist() == ["canslim_inventory"]
    assert loaded.name.tolist() == ["CONFLICTING HISTORICAL INVENTORY NAME"]
    assert loaded.cik.eq("").all()
    assert loaded.first_date.eq("1997-04-07").all()
    after_claims = build.load_claims(seen={})
    pd.testing.assert_frame_equal(after_claims, before_claims)
    assert build._vote(after_claims) == before_votes
    after_pairs = ml.make_pairs(evaluation.confirmed_massive_snaps(), evaluation.sec_name_table(), max_per_class=4)
    pd.testing.assert_frame_equal(after_pairs, before_pairs)
    assert events.load_all().empty
    assert observed.load() == {}


def test_notice_number_check_accepts_publisher_heading_case_but_not_numeric_prefix():
    body='''<p>The following issues joined the Nasdaq National Market.</p>
        <table><tr><th>Symbol</th><th>Company</th><th>Entry Date</th></tr>
        <tr><td>ABCD</td><td>Example Company</td><td>10/1/84</td></tr></table>'''
    lower=notice(body).replace(b'Notice To Members',b'Notice to Members')
    facts=parse_nasd_notice(lower,source_url=NOTICE,retrieved_at=STAMP)
    assert facts.document_id.tolist()==['nasd_84-59']
    wrong=notice(body,number='84-590')
    with pytest.raises(ValueError,match='Notice number differs'):
        parse_nasd_notice(wrong,source_url=NOTICE,retrieved_at=STAMP)


def test_malformed_printed_action_dates_and_displaced_descriptors_are_quarantined():
    body='''<p>The following issues joined the Nasdaq National Market.</p>
        <table><tr><th>Symbol</th><th>Company</th><th>Entry Date</th></tr>
        <tr><td>GOOD</td><td>Valid Example</td><td>10/1/84</td></tr>
        <tr><td>BAD</td><td>Broken Date Example</td><td>2/1496</td></tr></table>
        <p>Nasdaq National Market Symbol and Name Changes</p>
        <table><tr><th>New/Old Symbol</th><th>New/Old Security</th><th>Date of Change</th></tr>
        <tr><td>NEW/OLD</td><td>Wrapped descriptor</td><td>ADR)/</td></tr></table>'''
    facts=parse_nasd_notice(notice(body),source_url=NOTICE,retrieved_at=STAMP)
    assert facts.ticker.tolist()==['GOOD']
    skipped=facts.attrs['skipped_rows_or_tables']
    assert [r['reason'] for r in skipped]==['unparsed_action_date','unparsed_action_date']
    assert [r['raw_date'] for r in skipped]==['2/1496','ADR)/']


def test_mixed_numeric_order_quarantines_whole_reported_column_not_publication_claims():
    body='''<p>As of February 22, 1984, the following issues joined the Nasdaq National Market.</p>
        <table><tr><th>Symbol</th><th>Company</th><th>Entry Date</th></tr>
        <tr><td>JAN</td><td>January Example</td><td>1/22/84</td></tr>
        <tr><td>AMB</td><td>Ambiguous Example</td><td>7/2/84</td></tr>
        <tr><td>FEB</td><td>February Example</td><td>2/14/84</td></tr></table>
        <p>Nasdaq National Market Deletions</p>
        <table><tr><th>Symbol</th><th>Security</th><th>Date</th></tr>
        <tr><td>DEL</td><td>Deleted Example</td><td>2/15/84</td></tr></table>'''
    facts=parse_nasd_notice(notice(body,date='1984-03-01'),source_url=NOTICE,retrieved_at=STAMP)
    assert facts.ticker.tolist()==['JAN','AMB','FEB','DEL']
    assert facts.announced_effective_date.tolist()==['','','','1984-02-15']
    assert facts.effective_date_basis.tolist()[:3]==['quarantined_numeric_date_order']*3
    assert facts.claim_type.iloc[:3].eq('reported_nms_designation_claim').all()
    assert facts.published_date.eq('1984-03-01').all()
    skipped=facts.attrs['skipped_rows_or_tables']
    assert [r['raw_date'] for r in skipped]==['1/22/84','7/2/84','2/14/84']
    assert all(r['retained_publication_claim'] for r in skipped)
