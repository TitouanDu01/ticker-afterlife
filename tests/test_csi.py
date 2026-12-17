import pytest
import importlib.util
from pathlib import Path
import pandas as pd

from ticker_afterlife.sources import csi


HEADER = "CsiNumber,Symbol,Name,LegacyExchange,IsActive,StartDate,EndDate,ConversionFactor,SwitchCfDate,PreSwitchCf,Exchange,ExchangeSymbol\n"


def parse(rows):
    return csi.parse_inventory(HEADER + rows, exchange="NYSE", retrieved_at="2026-11-12")


def test_inventory_keeps_vendor_ids_and_raw_coverage_without_identity_dates():
    f, q = parse('1006,SITC,Site Centers Corp,NYSE,1,1993-02-02,2026-11-11,2,,,NYSE,SITC\n')
    assert q.empty
    assert f.loc[0, "vendor_id"] == "CSI:1006"
    assert f.loc[0, "vendor_data_start_raw"] == "1993-02-02"
    assert f[["first_date", "last_date", "cik"]].eq("").all().all()
    assert f.loc[0, "vendor_status"] == "vendor_active_unconfirmed"


def test_chronologically_valid_but_extreme_date_stays_flagged_only():
    f, _ = parse('149646,AACT.UN,Ares Acquisition Corporation II,NYSE,0,1925-09-24,2025-09-23,2,,,,AACT.UN\n')
    assert f.loc[0, "ticker"] == "AACT.U"
    assert "extreme_vendor_start_requires_review" in f.loc[0, "vendor_date_quality_flags"]
    assert f.loc[0, "first_date"] == ""


def test_reused_symbol_preserves_two_vendor_records():
    f, _ = parse('1001,DPS,Dr Pepper,NYSE,0,1993-01-27,1995-06-06,2,,,,DPS\n15382,DPS,Dawson Production,NYSE,0,1996-03-21,1998-09-16,2,,,,DPS\n')
    assert f.ticker.nunique() == 1
    assert len(f) == 2
    assert f.vendor_id.nunique() == 2


def test_non_equity_foreign_current_scope_and_bad_symbols_quarantined():
    f, q = parse('1,ABC,Name,NYSE,0,2000-01-01,2001-01-01,2,,,London Stock Exchange,ABC\n'
                 '2,DEF,Name,NYSE,0,2000-01-01,2001-01-01,2,,,Mutual Fund,DEF\n'
                 '3,C+J,Preferred,NYSE,0,2000-01-01,2001-01-01,2,,,,C+J\n')
    assert f.empty
    assert len(q) == 3
    assert set(q.exclusion_reason) == {"non_us_or_non_equity_current_scope", "unusable_raw_symbol"}


@pytest.mark.parametrize("rows", ['1,ABC,Name,NYSE,2,2000-01-01,2001-01-01,2,,,,ABC\n',
                                   '1,ABC,Name,NASDAQ,0,2000-01-01,2001-01-01,2,,,,ABC\n',
                                   '1,ABC,Name,NYSE,0,2000-01-01\n'])
def test_failed_schema_status_or_scope_does_not_return_partial_data(rows):
    with pytest.raises(ValueError):
        parse(rows)


def test_invalid_raw_dates_cannot_pollute_safe_date_fields():
    f, _ = parse('1,ABC,Name,NYSE,0,not-a-date,http://www,2,,,,ABC\n')
    assert "invalid_vendor_date" in f.loc[0, "vendor_date_quality_flags"]
    assert f.loc[0, "first_date"] == f.loc[0, "last_date"] == ""


def test_missing_third_roster_cannot_replace_prior_evidence(tmp_path, monkeypatch):
    script = Path(__file__).resolve().parents[1] / "scripts" / "backfill_csi.py"
    spec = importlib.util.spec_from_file_location("backfill_csi_review", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for exchange in ("NYSE", "NASDAQ"):
        rows = [f"{1000+i},S{i:04d},Company {i},{exchange},0,2000-01-01,2001-01-01,2,,,,S{i:04d}" for i in range(500)]
        (tmp_path / f"{exchange.lower()}_extracted.csv").write_text(HEADER + "\n".join(rows), encoding="utf-8")
    target = tmp_path / "previous.parquet"
    pd.DataFrame({"prior": ["intact"]}).to_parquet(target, index=False)
    before = target.read_bytes()
    monkeypatch.setattr("sys.argv", [str(script), "--local-dir", str(tmp_path), "--output", str(target)])
    with pytest.raises(FileNotFoundError):
        module.main()
    assert target.read_bytes() == before
    assert not target.with_suffix(".manifest.json").exists()
