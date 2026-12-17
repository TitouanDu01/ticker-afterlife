import pandas as pd

from ticker_afterlife import inventory


def identities():
    return pd.DataFrame([{"ticker": "BRK-B", "issuer_id": "123", "issuer_name": "Berkshire", "valid_from": "2004-01-01",
                          "valid_to": None, "is_active": True, "sources": "sec_daily,wb_sec_company_tickers"}])


def facts():
    return pd.DataFrame([{"ticker": "BRK.B", "source": "ritter_ipo", "first_date": "1996-05-09", "last_date": "",
                           "evidence_kind": "ipo", "name": "Berkshire", "vendor_status": ""},
                         {"ticker": "DEAD", "source": "kibot_inventory", "first_date": "", "last_date": "",
                           "evidence_kind": "undated_vendor_inventory", "name": "Old Company", "vendor_status": "vendor_delisted_unconfirmed"}])


def test_inventory_unions_canonical_tickers_without_promoting_weak_evidence():
    result = inventory.build_universe(identities(), facts()).set_index("ticker")
    assert set(result.index) == {"BRK.B", "DEAD"}
    assert result.loc["BRK.B", "n_sources"] == 3
    assert result.loc["BRK.B", "n_source_families"] == 2
    assert result.loc["BRK.B", "has_resolved_identity"]
    assert result.loc["BRK.B", "has_current_identity"]
    assert not result.loc["DEAD", "has_resolved_identity"]
    assert not result.loc["DEAD", "has_current_identity"]
    assert result.loc["DEAD", "vendor_delisted_unconfirmed"]
    assert result.loc["DEAD", "identity_first_date"] == ""
    assert result.loc["DEAD", "evidence_first_date"] == ""


def test_observation_date_comes_from_runs_never_from_identity_end_or_vendor_start():
    ident = identities()
    ident.loc[0, "valid_to"] = "2020-12-31"
    ident.loc[0, "is_active"] = False
    ev = facts()
    ev.loc[0, "last_date"] = "http://www"
    obs = pd.DataFrame({"ticker": ["BRK.B", "BRK-B"], "last_seen": ["2020-12-01", "2020-12-15"]})
    row = inventory.build_universe(ident, ev, obs).set_index("ticker").loc["BRK.B"]
    assert row["identity_last_observed_date"] == "2020-12-15"
    assert row["evidence_first_date"] == row["evidence_last_date"] == "1996-05-09"
    assert inventory.build_universe(ident, ev).iloc[0]["identity_last_observed_date"] == ""


def test_inventory_exports_parquet_and_gzip_with_matching_rows(tmp_path):
    result = inventory.build_universe(identities(), facts())
    inventory.write_universe(result, tmp_path)
    assert pd.read_parquet(tmp_path / "universe.parquet")["ticker"].tolist() == ["BRK.B", "DEAD"]
    assert pd.read_csv(tmp_path / "universe.csv.gz")["ticker"].tolist() == ["BRK.B", "DEAD"]
