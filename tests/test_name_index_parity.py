import random

from rapidfuzz import fuzz, process

from ticker_afterlife import build, matching


def reference_find(index, name, start, end, lifetimes, exclude=""):
    key = matching.normalize_name(name)
    if not key:
        return ""
    best = []
    for candidate, score, _ in process.extract(key, index.keys, scorer=fuzz.token_sort_ratio, score_cutoff=90, limit=25):
        for cik in index.by_name[candidate]:
            window = build._lifetime_window(cik, lifetimes)
            if cik == exclude or not window:
                continue
            if (candidate, cik) in index.fundlike and not build.FUND_WORDS.search(name):
                continue
            if start is None or (window[0] <= start and window[1] >= end):
                best.append((score, lifetimes[cik][0], cik))
    best = sorted(set(best), reverse=True)
    return "" if not best or (len(best) > 1 and best[1][:2] == best[0][:2]) else best[0][2]


def test_candidate_order_duplicates_cutoff_and_top25_match_old_scorer():
    names = {str(i + 1): [name] for i, name in enumerate(
        ["ALPHA BETA CORP", "BETA ALPHA LLC", "ALPHA BETA TRUST", "GAMMA DELTA INC"] +
        ["ALPHA BETA " + str(i) + "X" for i in range(40)])}
    index = build._NameIndex(names)
    life = {cik: ("2000-01-01", "2026-11-15") for cik in names}
    for query in ["BETA ALPHA", "ALPHA BETA TRUST", "GAMMA DELTA", "NO SUCH ENTITY", "INC"]:
        assert index.find(query, "2010-01-01", "2015-01-01", life) == reference_find(index, query, "2010-01-01", "2015-01-01", life)
        key = matching.normalize_name(query)
        if key:
            assert index._lexical_hits[key] == process.extract(key, index.keys, scorer=fuzz.token_sort_ratio, score_cutoff=90, limit=25)


def test_cached_lexical_hits_do_not_cache_fund_date_or_exclusion_decisions():
    index = build._NameIndex({"10": ["ALPHA BETA TRUST"], "20": ["ALPHA BETA CORP"]})
    life = {"10": ("2005-01-01", "2026-11-15"), "20": ("2000-01-01", "2010-12-31")}
    for name, start, end, excluded in [("ALPHA BETA", "2006-01-01", "2008-01-01", ""),
                                      ("ALPHA BETA TRUST", "2015-01-01", "2020-01-01", ""),
                                      ("ALPHA BETA TRUST", "2015-01-01", "2020-01-01", "10"),
                                      ("ALPHA BETA", None, None, "")]:
        assert index.find(name, start, end, life, excluded) == reference_find(index, name, start, end, life, excluded)


def test_ascii_score_equivalence_including_repeated_tokens_and_empty_values():
    rng = random.Random(20261115)
    alphabet = ["ALPHA", "BETA", "OMEGA", "RIVER", "METAL", "7X", "COAST"]
    for _ in range(300):
        a, b = (" ".join(rng.choices(alphabet, k=rng.randint(0, 8))) for _ in range(2))
        assert fuzz.token_sort_ratio(a, b) == fuzz.ratio(" ".join(sorted(a.split())), " ".join(sorted(b.split())))
