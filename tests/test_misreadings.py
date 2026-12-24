"""Old lists and scans have reading mistakes. One wrong letter must not cut the history of a stock.

Halliburton started in 1994 instead of 1980: a list of August 1994 prints HALIBURTON CO, and a scan
of its 1983 report was read "Symbol HAI".
"""
import pandas as pd

from ticker_afterlife import build

DAY = build._d


def period(first: str, issuer: str = "1") -> dict:
    return {"issuer": issuer, "lo": DAY(first), "lo_min": DAY(first), "hi": DAY("2020-01-01"),
            "sources": {"sec_daily"}, "inferred_days": 0}


def start_after(ticker: str, rows: list[tuple], names: list[str], first: str = "2003-10-02") -> str:
    seg = period(first)
    build.start_from_directory(ticker, [seg], {ticker: rows}, {"1": names})
    return build._iso(seg["lo"])


def listed(day: str, name: str) -> tuple:
    return (DAY(day), name, build.LIST_FLAG, "")


def test_one_wrong_letter_in_a_long_name_does_not_stop_the_search():
    rows = [listed("1980-01-31", "Halliburton Co"), listed("1994-08-25", "HALIBURTON CO"), listed("1994-08-28", "HALLIBURTON CO")]
    assert start_after("HAL", rows, ["HALLIBURTON CO"]) == "1980-01-31"


def test_a_misprinted_name_alone_never_moves_the_start():
    assert start_after("HAL", [listed("1994-08-25", "HALIBURTON CO")], ["HALLIBURTON CO"]) == "2003-10-02"


def test_one_letter_makes_another_company_when_the_name_is_short_or_common():
    for ticker, other, name in (("NOVN", "NOVAN INC", "NOVEN INC"), ("RATL", "NATIONAL SOFTWARE", "RATIONAL PARTS")):
        rows = [listed("1990-07-29", name), listed("1994-01-01", other), listed("1996-05-01", name)]
        assert start_after(ticker, rows, [name]) == "1996-05-01"


def test_two_wrong_letters_still_mean_another_company():
    rows = [listed("1990-07-29", "MARINERS INC"), listed("1994-01-01", "MARITIME INC"), listed("1996-05-01", "MARINERS INC")]
    assert start_after("MAR", rows, ["MARINERS INC"]) == "1996-05-01"


# --- a list of 1997 that lost its t and d ----------------------------------------------------------

DAMAGED = sorted(build.DAMAGED_LISTS)[0]


def lists_with(damaged: str, *others: tuple[str, str], ticker: str = "TICK") -> pd.DataFrame:
    rows = [("1997-02-21", damaged, DAMAGED)] + [(day, name, "list" + day) for day, name in others]
    return pd.DataFrame([{"item": item, "date": day, "ticker": ticker, "company": name, "exchange": "NASDAQ", "cik": ""} for day, name, item in rows])


def repaired(tmp_path, *rows) -> str:
    lists_with(*rows).to_parquet(tmp_path / build.LIST_FILE)
    return build.read_lists(tmp_path / build.LIST_FILE)["company"].iloc[0]


def test_a_name_without_t_and_d_is_replaced_by_the_name_of_another_list(tmp_path):
    for right, damaged in (("STARBUCKS CORP", "Sarbucks Corporaion"), ("GENTEX CORP", "Genex Corporaion"), ("DAKOTAH INC", "Dakoah, Incorporae"),
                           ("SONESTA INTL HOTELS CORP", "Sonesa Inernaional Hoels Corporaion"), ("City Holding Company", "Ciy Holing Company"),
                           ("RIGHT START INC", "Righ Sar, Inc. (The)")):
        assert repaired(tmp_path, damaged, ("1992-07-14", right)) == right


def test_the_nearest_list_gives_the_name(tmp_path):
    names = ("1990-07-29", "WORLD HEART INC"), ("1997-07-30", "World Heart Corporation"), ("2000-01-01", "WORLD HEART CORP NEW")
    assert repaired(tmp_path, "Worl Hear Corporaion", *names) == "World Heart Corporation"


def test_the_name_printed_most_often_wins(tmp_path):
    names = ("1996-05-01", "STERLING BANCSHARES INC"), ("1996-09-06", "STERLING BANCSHARES INC"), ("1997-02-24", "STERLING BANCSHARES CAPITAL TRUST I")
    assert repaired(tmp_path, "Serling Bancshares, Inc", *names) == "STERLING BANCSHARES INC"


def test_a_shortened_name_gets_the_full_words_back(tmp_path):
    """The other list prints "Hertz Tech Group": with this name the SEC number of the company is not found."""
    usual = [("1996-05-01", "INTERNATIONAL TECHNOLOGY CORP"), ("1996-05-01", "GROUP CORPORATE CO INC"), ("1996-05-01", "TECHNOLOGIES")]
    for damaged, short, full in (("Herz Technology Group, Inc", "Hertz Tech Group Inc", "Hertz Technology Group, Inc"),
                                 ("Access Soluions InernaionalInc", "ACCESS SOLUTIONS INTL INC", "Access Solutions International Inc"),
                                 ("TTI Team Telecom InernaionalL", "TTI Team Telecom Intl Ltd", "TTI Team Telecom International Ltd"),
                                 ("Heaway Corporae Resources, Inc", "Headway Corp Resources", "Headway Corporate Resources, Inc")):
        frame = pd.concat([lists_with(damaged, ("1998-04-14", short)), *(lists_with("X", row, ticker="ZZZ").iloc[1:] for row in usual)], ignore_index=True)
        frame.to_parquet(tmp_path / build.LIST_FILE)
        assert build.read_lists(tmp_path / build.LIST_FILE)["company"].iloc[0] == full


def test_the_name_of_the_other_list_stays_when_a_word_is_not_found_or_when_it_says_more(tmp_path):
    assert repaired(tmp_path, "Herz Technology Group, Inc", ("1998-04-14", "Hertz Tech Group Inc")) == "Hertz Tech Group Inc"      # no list prints TECHNOLOGY
    share = ("1998-04-14", "First South Africa Corp Cl A")
    for name in (share, ("1998-04-14", "First South Africa Corp")):
        assert repaired(tmp_path, "Firs Souh Africa Corp., L.co Firs Souh Africa Mgm", name) == name[1]


def test_the_name_of_another_company_on_the_ticker_is_not_taken(tmp_path):
    """The next owner is printed by more lists, or the older one has nearly the same name."""
    chartered, city = [(day, "HUDSON CHARTERED BANCORP INC") for day in ("1995-07-10", "1996-05-01")], [(f"200{n}-08-03", "Hudson City Bancorp, Inc") for n in range(4)]
    assert repaired(tmp_path, "Huson Chare Bancorp, Inc", *chartered, *city) == "HUDSON CHARTERED BANCORP INC"
    alabama, alliance = [(f"199{n}-01-01", "FIRST ALA BANCSHARES INC") for n in range(3, 6)], ("1996-05-01", "FIRST ALLIANCE BANCORP INC")
    assert repaired(tmp_path, "Firs AlliancePremier Bancshares Inc", *alabama, alliance) == "Firs AlliancePremier Bancshares Inc"


def test_an_abbreviated_or_misprinted_word_is_still_the_same_name(tmp_path):
    for damaged, other in (("Chicago Minaure Lamp, Inc", "CHICAGO MINIATURE LAMP INC"), ("William Greenberg Jr. Dessersan Cafes, Inc", "WILLIAM GREENBURG JR. DESSERTS & CAFES INC")):
        assert repaired(tmp_path, damaged, ("1996-05-01", other)) == other
    rows = pd.concat([lists_with("Fayee Couny Bancshares, Inc", ("1996-05-01", "FAYETTE CNTY BANCSHARES INC")), lists_with("X", ("1996-05-01", "ESSEX COUNTY GAS"), ticker="ZZZ").iloc[1:]], ignore_index=True)
    rows.to_parquet(tmp_path / build.LIST_FILE)
    assert build.read_lists(tmp_path / build.LIST_FILE)["company"].iloc[0] == "Fayette County Bancshares, Inc"


def test_the_letters_come_from_the_best_spelling_and_a_final_l_is_not_always_limited(tmp_path):
    names = ("1994-02-18", "QUAD CITY HLDGS INC"), ("1995-07-10", "QUAD CITY HLDGS INC"), ("1995-01-12", "QUAD CITY HOLDINGS INC"), ("1994-03-31", "QUAD CITY HOLDINGS INCD")
    assert repaired(tmp_path, "Qua Ciy Holings, Inc", *names) == "QUAD CITY HLDGS INC"       # and not "Quad City Holdings, Incd"
    names = ("1995-07-10", "GREAT CENT MINES N L"), ("1996-09-06", "GREAT CENT MINES N L"), ("1994-03-31", "GREAT CENTRAL MINES N L")
    assert repaired(tmp_path, "Grea Cenral Mines N.L", *names) == "Great Central Mines N.L"


def test_a_legal_word_glued_to_the_name_is_not_a_part_of_it(tmp_path):
    assert repaired(tmp_path, "Consoliae Nevaa GolfielsCorporaion", ("1996-05-01", "Consolidated Nevada Goldfields Corp"),
                    ("1998-04-14", "Consolidated Nevada Group")) == "Consolidated Nevada Goldfields Corp"


def test_the_address_of_the_company_is_not_a_part_of_its_name(tmp_path):
    rows = ("2000-10-11", "Tramford International, Ltd. c/o Jing Tai Industrial Inv"), ("2002-02-04", "Tramford International Limited"), ("2002-08-02", "Tramford International Limited")
    assert repaired(tmp_path, "Tramfor Inernaional, L. co Jing Tai Inusrial Inv", *rows) == "Tramford International Limited"


def test_a_damaged_row_without_a_date_stays_as_read(tmp_path):
    lists_with("Sarbucks Corporaion", ("1992-07-14", "STARBUCKS CORP")).assign(date=["", "1992-07-14"]).to_parquet(tmp_path / build.LIST_FILE)
    assert build.read_lists(tmp_path / build.LIST_FILE)["company"].tolist() == ["Sarbucks Corporaion", "STARBUCKS CORP"]


def test_a_damaged_name_stays_as_read_when_no_other_list_has_this_company(tmp_path):
    assert repaired(tmp_path, "Oher Inusries, Inc", ("1990-07-29", "HEARTSTREAM INC")) == "Oher Inusries, Inc"
    rows = [listed("1990-07-29", "HEARTSTREAM INC"), listed("1997-02-21", "Oher Inusries, Inc")]
    assert start_after("TICK", rows, ["HEARTSTREAM INC"]) == "2003-10-02"


def test_only_the_damaged_names_of_the_damaged_list_are_changed(tmp_path):
    frame = pd.concat([lists_with("Sarbucks Corporaion", ("1997-01-01", "STARBUCKS CORP"), ("1992-07-14", "SARBUCKS CORP"), ticker="SBUX"),
                       lists_with("Object Design, Inc", ("1996-10-01", "OBJECT DESIGN INC"), ticker="ODIS")], ignore_index=True)
    frame.to_parquet(tmp_path / build.LIST_FILE)
    out = build.read_lists(tmp_path / build.LIST_FILE)
    assert out["company"].tolist() == ["STARBUCKS CORP", "STARBUCKS CORP", "SARBUCKS CORP", "Object Design, Inc", "OBJECT DESIGN INC"]
    assert out.drop(columns="company").equals(frame.drop(columns="company"))


def test_the_repaired_name_is_used_for_the_starts_and_for_the_claims(tmp_path):
    lists_with("Worl Hear Corporaion", ("1996-12-12", "WORLD HEART CORP"), ("1998-04-14", "WORLD HEART CORP"), ticker="WHRTF").to_parquet(tmp_path / build.LIST_FILE)
    rows = build.directory_sightings(tmp_path / "none.parquet", tmp_path / "none2.parquet")["WHRTF"]
    assert {row[1] for row in rows} == {"WORLD HEART CORP"} and start_after("WHRTF", rows, ["WORLD HEART CORP"]) == "1996-12-12"
    out = build.fiche_claims(pd.DataFrame(columns=CLAIM_COLUMNS), {}, tmp_path / "none", tmp_path / build.LIST_FILE)
    assert out[["name", "first_seen", "last_seen"]].values.tolist() == [["WORLD HEART CORP", "1996-12-12", "1998-04-14"]]


# --- the tolerance is for the search of a start only ----------------------------------------------

CLAIM_COLUMNS = ["source", "ticker", "cik", "figi", "key_name", "name", "exchange", "sec_type", "first_seen", "last_seen", "n_obs",
                 "weight", "raw_claim_cik", "cik_check", "vendor_cik", "cik_lifetime_heuristic", "issuer", "start", "end"]


def test_two_companies_one_letter_apart_keep_their_own_claims(tmp_path):
    known = pd.DataFrame([dict.fromkeys(CLAIM_COLUMNS, "") | {"ticker": "MPLX", "issuer": "1", "cik": "1", "name": "MEDIAPLEX INC",
                                                              "start": DAY("2000-01-03"), "end": DAY("2001-10-21")}])
    pd.DataFrame(printed("MPLX", "MEDIPLEX GROUP INC", "1990-12-31", "1994-12-26")).to_parquet(tmp_path / build.LIST_FILE)
    out = build.fiche_claims(known, {}, tmp_path / "none", tmp_path / build.LIST_FILE)
    assert out[["name", "first_seen", "last_seen"]].values.tolist() == [["MEDIPLEX GROUP INC", "1990-12-31", "1994-12-26"]]


def test_the_older_company_one_letter_apart_does_not_move_the_start():
    rows = [listed("1990-12-31", "MEDIPLEX GROUP INC"), listed("1994-12-26", "MEDIPLEX GROUP INC")]
    assert start_after("MPLX", rows, ["MEDIAPLEX INC"], first="2000-01-03") == "2000-01-03"


# --- a ticker misread on a scan -------------------------------------------------------------------

def scan(ticker: str, company: str, day: str, exchange: str = "NYSE", cik: str = "") -> dict:
    return {"item": "micro", "layout": "qdata", "company": company, "form": "AR", "date": day, "ticker": ticker,
            "exchange": exchange, "cik": cik, "sentence": "x"}


def printed(ticker: str, company: str, *days: str) -> list[dict]:
    return [{"item": "list" + d, "date": d, "ticker": ticker, "company": company, "exchange": "NYSE", "cik": ""} for d in days]


def corrected(scans: list[dict], lists: list[dict]) -> list[str]:
    return build.correct_misread_tickers(pd.DataFrame(scans), pd.DataFrame(lists))["ticker"].tolist()


def test_a_misread_ticker_takes_the_ticker_of_the_lists_before_and_after():
    lists = printed("HAL", "Halliburton Co", "1980-01-31", "1988-10-19")
    assert corrected([scan("HAI", "HALLIBURTON CO", "1983-12-31")], lists) == ["HAL"]


def test_the_ticker_of_a_scan_is_kept_without_a_list_on_both_sides():
    after = printed("HAL", "Halliburton Co", "1988-10-19", "1990-07-29")
    assert corrected([scan("HAI", "HALLIBURTON CO", "1983-12-31")], after) == ["HAI"]


def test_the_ticker_of_a_scan_is_kept_when_a_list_prints_it_or_the_letters_do_not_look_alike():
    lists = printed("HAL", "Halliburton Co", "1980-01-31", "1988-10-19") + printed("HAI", "HALLIBURTON CO", "1984-01-01")
    assert corrected([scan("HAI", "HALLIBURTON CO", "1983-12-31")], lists) == ["HAI"]
    lists = printed("HAL", "Halliburton Co", "1980-01-31", "1988-10-19")
    assert corrected([scan("HAX", "HALLIBURTON CO", "1983-12-31"), scan("HAI", "HAMPTON INDUSTRIES", "1983-12-31")], lists) == ["HAX", "HAI"]


def test_the_misread_ticker_makes_no_stock_and_helps_the_right_one(tmp_path):
    fiche = tmp_path / build.FICHE_FILE
    pd.DataFrame([scan("HAI", "HALLIBURTON CO", "1983-12-31", cik="45012")]).to_parquet(fiche)
    pd.DataFrame(printed("HAL", "HALLIBURTON CO", "1980-01-31", "1988-10-19")).to_parquet(tmp_path / build.LIST_FILE)
    sightings = build.directory_sightings(tmp_path / build.DIRECTORY_FILE, fiche)
    assert set(sightings) == {"HAL"} and len(sightings["HAL"]) == 3
    out = build.fiche_claims(pd.DataFrame(columns=CLAIM_COLUMNS), {}, fiche, tmp_path / build.LIST_FILE)
    assert out["ticker"].unique().tolist() == ["HAL"]


def test_a_corrected_scan_does_not_cut_the_years_of_the_lists(tmp_path):
    """Budget Rent a Car: the lists print BDGT from 1988 to 1996, a scan of 1988 was read BDCT."""
    fiche = tmp_path / build.FICHE_FILE
    pd.DataFrame([scan("BDCT", "BUDGET RENT A CAR CORP =", "1988-12-31", "OTC"), scan("OLDC", "OLD COMPANY INC", "1985-12-31")]).to_parquet(fiche)
    pd.DataFrame(printed("BDGT", "BUDGET RENT A CAR CORP", "1988-10-19", "1989-07-01", "1996-05-01")).to_parquet(tmp_path / build.LIST_FILE)
    out = build.fiche_claims(pd.DataFrame(columns=CLAIM_COLUMNS), {}, fiche, tmp_path / build.LIST_FILE)
    assert out[["ticker", "source", "first_seen", "last_seen"]].values.tolist() == [
        ["OLDC", build.FICHE_SOURCE, "1985-01-01", "1985-12-31"], ["BDGT", build.LIST_SOURCE, "1988-10-19", "1996-05-01"]]


def test_a_corrected_scan_adds_its_year_to_the_scans_read_right(tmp_path):
    """Belcor: BLCR on the scan of 1988, read BICR on the one of 1992."""
    fiche = tmp_path / build.FICHE_FILE
    pd.DataFrame([{**scan("BLCR", "BELCOR INC", "1988-12-31"), "item": "a"}, {**scan("BICR", "BELCOR INC", "1992-10-31"), "item": "b"}]).to_parquet(fiche)
    pd.DataFrame(printed("BLCR", "BELCOR INC", "1985-12-31", "1993-05-22")).to_parquet(tmp_path / build.LIST_FILE)
    out = build.fiche_claims(pd.DataFrame(columns=CLAIM_COLUMNS), {}, fiche, tmp_path / build.LIST_FILE)
    assert out[["ticker", "last_seen"]].values.tolist() == [["BLCR", "1988-12-31"], ["BLCR", "1992-10-31"]]


def test_a_corrected_scan_makes_no_owner_together_with_one_weak_scan(tmp_path):
    """IPL Systems: one scan read IPLSA, another JPLSA. One scan is not enough for this ticker, so the lists give its years."""
    fiche = tmp_path / build.FICHE_FILE
    pd.DataFrame([{**scan("IPLSA", "IPL SYSTEMS INC", "1988-12-31"), "item": "a"}, {**scan("JPLSA", "IPL SYSTEMS INC", "1990-12-31"), "item": "b"}]).to_parquet(fiche)
    pd.DataFrame(printed("IPLSA", "IPL SYSTEMS INC", "1988-10-19", "1989-07-01", "1996-05-01")).to_parquet(tmp_path / build.LIST_FILE)
    assert build.read_fiche(fiche)["ticker"].tolist() == ["IPLSA", "IPLSA"]
    out = build.fiche_claims(pd.DataFrame(columns=CLAIM_COLUMNS), {}, fiche, tmp_path / build.LIST_FILE)
    assert out[["ticker", "source", "first_seen", "last_seen"]].values.tolist() == [["IPLSA", build.LIST_SOURCE, "1988-10-19", "1996-05-01"]]


def test_common_words_are_not_enough_to_correct_a_ticker():
    lists = printed("FINC", "First Jersey Natl", "1987-01-01") + printed("FINC", "First National Bank Canton PA", "1994-08-28")
    assert corrected([scan("FTNC", "FIRST NATIONAL CORP (OH)", "1988-12-31")], lists) == ["FTNC"]


def test_a_nasd_notice_with_the_ticker_as_read_keeps_it(tmp_path):
    fiche = tmp_path / build.FICHE_FILE
    pd.DataFrame([scan("HAI", "HALLIBURTON CO", "1983-12-31")]).to_parquet(fiche)
    pd.DataFrame(printed("HAL", "HALLIBURTON CO", "1980-01-31", "1988-10-19")).to_parquet(tmp_path / build.LIST_FILE)
    assert build.read_fiche(fiche)["ticker"].tolist() == ["HAL"]
    pd.DataFrame(printed("HAI", "Halliburton Company", "1985-04-24")).to_parquet(tmp_path / build.NASD_FILE)
    assert build.read_fiche(fiche)["ticker"].tolist() == ["HAI"]


def test_a_list_without_a_date_proves_nothing_and_empty_lists_change_nothing(tmp_path):
    lists = printed("HAL", "Halliburton Co", "", "1988-10-19")
    assert corrected([scan("HAI", "HALLIBURTON CO", "1983-12-31")], lists) == ["HAI"]
    empty = pd.DataFrame(columns=["date", "ticker", "company"])
    assert build.correct_misread_tickers(pd.DataFrame([scan("HAI", "HALLIBURTON CO", "1983-12-31")]), empty)["ticker"].tolist() == ["HAI"]
    pd.DataFrame([scan("HAI", "HALLIBURTON CO", "1983-12-31")]).to_parquet(tmp_path / build.FICHE_FILE)
    assert build.read_fiche(tmp_path / build.FICHE_FILE)["ticker"].tolist() == ["HAI"]


def test_a_nasd_notice_is_no_proof_for_another_ticker(tmp_path):
    fiche = tmp_path / build.FICHE_FILE
    pd.DataFrame([scan("HAI", "HALLIBURTON CO", "1983-12-31")]).to_parquet(fiche)
    pd.DataFrame(printed("HAL", "HALLIBURTON CO", "1988-10-19")).to_parquet(tmp_path / build.LIST_FILE)
    pd.DataFrame(printed("HAL", "HALLIBURTON CO", "1981-04-24")).to_parquet(tmp_path / build.NASD_FILE)
    assert build.read_fiche(fiche)["ticker"].tolist() == ["HAI"]
