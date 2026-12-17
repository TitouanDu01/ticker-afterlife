import pandas as pd

from ticker_afterlife.build import usable_fiche_rows, directory_sightings


def test_fiscal_header_cannot_become_an_issuer_or_sighting(tmp_path):
    frame = pd.DataFrame([
        {"date": "1978-03-31", "ticker": "S", "company": "Fiscal Year Ends: 3/31 Sic Wo: 652", "exchange": "NYSE"},
        {"date": "1978-12-31", "ticker": "SPD", "company": "Fiscal Year Ends: 6/30 SIC Wo: 309", "exchange": "NYSE American"},
        {"date": "1978-12-31", "ticker": "NOTE", "company": "FiscalNote Holdings Inc.", "exchange": "NYSE"},
    ])
    assert usable_fiche_rows(frame).ticker.tolist() == ["NOTE"]
    assert len(frame) == 3  # evidence is retained, not rewritten
    fiche = tmp_path / "fiche.parquet"
    frame.to_parquet(fiche, index=False)
    sightings = directory_sightings(tmp_path / "absent.parquet", fiche)
    assert set(sightings) == {"NOTE"}
