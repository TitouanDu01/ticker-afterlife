import pandas as pd
import pytest

from ticker_afterlife.sources import holdouts as h


def csv_text(day="2024-03-14"):
    return ("symbol,company,exchange,sector,last_trade_date,final_close_usd,market_value_usd,outcome,buyer_or_partner,payment,terms,deal_value,quotelinks_url,source_url\n"
            f"SPLK,Splunk Inc,Nasdaq,Technology,{day},156,28000000000,Acquired,Cisco,,,,https://www.quotelinks.com/stocks/splk.html,https://example.test/article\n")


def identity():
    return pd.DataFrame([{"ticker": "SPLK", "issuer_id": "123", "cik": "123", "issuer_name": "Splunk Inc.",
                          "valid_from": "2012-01-01", "valid_to": "2024-03-28", "end_reason": "form_25", "sources": "sec_daily"}])


def test_parser_preserves_secondary_claim_and_attribution():
    f = h.parse_quotelinks(csv_text(), retrieved_at="2026-11-12")
    assert f.iloc[0].last_trade_date == "2024-03-14"
    assert f.iloc[0].reference_role == "external_secondary_holdout_only"
    assert f.iloc[0].source_url == "https://example.test/article"
    assert f.iloc[0].reference_file_url == h.QUOTELINKS_CSV


@pytest.mark.parametrize("text", ["<html>unavailable</html>", "{}", csv_text("2024-02-30"), csv_text().replace(",Cisco,,,,", ",Cisco,,,")])
def test_parser_rejects_errors_dates_and_incomplete_csv(text):
    with pytest.raises(ValueError):
        h.parse_quotelinks(text, retrieved_at="2026-11-12")


def test_primary_adjudication_is_separate_and_unlike_dates_do_not_score_accuracy():
    ref = h.parse_quotelinks(csv_text(), retrieved_at="2026-11-12")
    adj = pd.DataFrame([{"ticker": "SPLK", "date_kind": "last_trade_date", "date": "2024-03-15",
                         "source_url": "https://www.nasdaqtrader.com/TraderNews.aspx?id=ECA2024-132", "source_type": "primary_exchange"}])
    result = h.evaluate_delistings(identity(), ref, adj)
    r = result.iloc[0]
    assert ref.iloc[0].last_trade_date == "2024-03-14"
    assert r.publisher_last_trade_date == "2024-03-14"
    assert r.comparison_date == "2024-03-15" and r.reference_date_conflict
    assert r.model_end_minus_reference_days == 13
    assert r.semantic_review_required
    assert "accuracy" not in result.columns


def test_reference_source_used_in_build_is_rejected_as_leakage():
    frame = identity().assign(sources="sec_daily,quotelinks")
    with pytest.raises(ValueError, match="held-out"):
        h.evaluate_delistings(frame, h.parse_quotelinks(csv_text(), retrieved_at="2026-11-12"))


def test_missing_ticker_and_company_name_are_distinct_diagnostics():
    ref = h.parse_quotelinks(csv_text(), retrieved_at="2026-11-12")
    unknown = h.evaluate_delistings(identity().assign(ticker="OTHER"), ref).iloc[0]
    wrong = h.evaluate_delistings(identity().assign(issuer_name="Unrelated Oil Producer"), ref).iloc[0]
    assert unknown.model_status_at_reference == "unknown_ticker"
    assert wrong.model_status_at_reference == "company_name_unresolved"
