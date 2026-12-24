import pandas as pd


def test_ticker_fits_name_reads_letters_in_order_from_a_word_start():
    from ticker_afterlife import build
    assert build.ticker_fits_name("LIZC", "LIZ CLAIBORNE INC")
    assert build.ticker_fits_name("FUR", "FIRST UNION REAL ESTATE EQUITY & MORTGAGE INVESTMENTS")
    assert build.ticker_fits_name("DBD", "Diebold, Inc")
    assert not build.ticker_fits_name("ENGY", "GULFMARK INTERNATIONAL INC")
    assert not build.ticker_fits_name("ATK", "RESPONSE TECHNOLOGIES INC")


def _claims(rows):
    cols = ["source", "ticker", "cik", "figi", "key_name", "name", "exchange", "sec_type", "first_seen",
            "last_seen", "n_obs", "weight", "raw_claim_cik", "cik_check", "vendor_cik", "cik_lifetime_heuristic",
            "issuer", "start", "end"]
    return pd.DataFrame(rows, columns=cols)


def test_fiche_claims_add_only_companies_unknown_under_the_ticker(tmp_path):
    from ticker_afterlife import build
    known = _claims([["sec_daily", "DBD", "28823", "", "", "DIEBOLD INC", "NYSE", "", "1996-01-01", "2020-01-01",
                      5, 1.0, "28823", "", "", False, "28823", 0, 1]])
    fiche = pd.DataFrame([
        {"item": "a", "layout": "disclosure_header", "company": "DIEBOLD, INC", "form": "", "date": "1978-01-01",
         "ticker": "DBD", "exchange": "NYSE", "cik": "", "sentence": ""},          # known owner: start rule only
        {"item": "b", "layout": "qdata", "company": "LIZ CLAIBORNE INC", "form": "AR", "date": "1983-12-31",
         "ticker": "LIZC", "exchange": "NASDAQ", "cik": "", "sentence": "x"},      # unknown, ticker fits the name
        {"item": "c", "layout": "qdata", "company": "GULFMARK INTERNATIONAL INC", "form": "10Q", "date": "1992-06-30",
         "ticker": "ENGY", "exchange": "NASDAQ", "cik": "", "sentence": "x"},      # read once, does not fit
        {"item": "d", "layout": "qdata", "company": "XIOX CORP", "form": "10Q", "date": "1992-06-30",
         "ticker": "XIOX", "exchange": "", "cik": "", "sentence": "x"},            # no exchange named
    ])
    path = tmp_path / "fiche.parquet"
    fiche.to_parquet(path)
    out = build.fiche_claims(known, {"28823": ["DIEBOLD INC"]}, path, tmp_path / "none.parquet")
    assert out[["ticker", "name", "first_seen", "last_seen", "issuer"]].values.tolist() == \
        [["LIZC", "LIZ CLAIBORNE INC", "1983-01-01", "1983-12-31", "NAME:" + build.matching.normalize_name("LIZ CLAIBORNE INC")]]
    assert out["source"].unique().tolist() == ["sec_fiche"] and list(out.columns) == list(known.columns)


def test_fiche_claims_merge_spellings_of_one_company_and_accept_two_reports(tmp_path):
    from ticker_afterlife import build
    rows = [{"item": i, "layout": "qdata", "company": c, "form": "AR", "date": d, "ticker": "FAXM",
             "exchange": "NASDAQ", "cik": "", "sentence": "x"}
            for i, c, d in (("a", "HOTELECOPY INC", "1990-12-31"), ("b", "HOTELECOPY INC.", "1991-12-31"))]
    path = tmp_path / "fiche.parquet"
    pd.DataFrame(rows).to_parquet(path)
    out = build.fiche_claims(_claims([]), {}, path, tmp_path / "none.parquet")
    assert out["issuer"].nunique() == 1 and out["last_seen"].tolist() == ["1990-12-31", "1991-12-31"]


def test_start_rule_records_which_kind_of_sighting_moved_the_start():
    from ticker_afterlife import build
    day = build._d
    seg = {"issuer": "1", "lo": day("1996-01-01"), "lo_min": day("1996-01-01"), "hi": day("1999-01-01"),
           "sources": {"sec_daily"}, "inferred_days": 0}
    sightings = {"DBD": [(day("1978-01-01"), "DIEBOLD, INC", build.FICHE_FLAG),
                         (day("1988-12-31"), "Diebold Inc", build.DIRECTORY_FLAG)]}
    build.start_from_directory("DBD", [seg], sightings, {"1": ["DIEBOLD INC"]})
    assert build._iso(seg["lo"]) == "1978-01-01" and seg["directory_start"] == build.FICHE_FLAG


def test_same_company_ignores_edgar_state_tags_on_one_word_names():
    from ticker_afterlife import build
    assert build._same_company("REFLECTONE INC", ["REFLECTONE INC /FL/"])
    assert build._same_company("BLOUNT INC", ["BLOUNT INTERNATIONAL (NEW)"]) is False


def test_event_years_after_a_fiche_period_does_not_move_its_end():
    from ticker_afterlife import build
    day = build._d
    fiche = {"issuer": "NAME:OLD CO", "lo": day("1988-01-02"), "hi": day("1988-12-31"), "lo_min": day("1988-01-02"),
             "hi_max": day("2012-07-22"), "sources": {"sec_fiche"}, "conflict_days": 0, "inferred_days": 0}
    later = {"issuer": "9", "lo": day("2012-07-23"), "hi": day("2020-01-01"), "lo_min": day("2012-07-23"),
             "hi_max": day("2020-01-01"), "sources": {"sec_daily"}, "conflict_days": 0, "inferred_days": 0}
    events = ({"AAST": [(day("2012-07-20"), "deletion", "")]}, {}, {})
    build._pin_boundaries("AAST", [fiche, later], events, day("2026-11-13"), {})
    assert build._iso(fiche["hi"]) == "1988-12-31"
