# Difficulties log: what went wrong, what we learned

A plain record of the problems met while building Ticker Afterlife, how each was handled, and
what it taught. Newest first. The hash-chained technical record stays in
`docs/research_log.jsonl` / `docs/RESEARCH_JOURNAL.md`; this file is the readable story.

## 2026-12-10: course rules, leakage found and removed

- **Course material downloaded** (Brightspace 400181, 14 files) into `../course_materials/`
  (kept out of the public repo). Chrome blocked the scripted downloads after the first one and
  a local receiver timed out; navigating the tab to each file's API download link worked.
  The specs give the deadline as **25 December 2026** (not the 31st as noted earlier).
- **Audit of the v2 models against sessions 3 and 7.** Two violations: (1) the "best" model
  was picked on the test years; (2) training labels used reuses that happened after the
  training period (a 2014 release reused in 2018 trained a model tested from 2016). Fixed in
  `models_v3.py`: landmark at release + 30 days, labels purged at each sample end, train /
  validation (last 3 training years) / test, tuning and variable groups chosen on validation
  only, preprocessing (winsorising 1/99 %, scaling) fitted on the fitting rows only, fixed
  benchmarks, sub-period results, trial count. Checklist in `docs/COURSE_RULES.md`.
- **Leakage found with the new FINRA trading variables.** First v3 run: test C 0.83 (v2: 0.72).
  Too good. Cause: "days between the last listed trade and the release" encodes how the period
  end was dated, and the dating source depends on the future: periods ended by the vendor's
  "delisted" flag are almost never reused (10,003 rows, 0 % within a year), because the vendor
  keeps one record per symbol and a reused symbol's old record is overwritten. The database is
  built after the fact; a variable describing the record, not the company, can carry the
  answer. Removed `days_since_listed` and `listed_days_365`; kept `otc_after_release` (the old
  company keeps trading its symbol on the OTC market: 6.7 % reused vs 10.4 %, a real mechanism).
- **The vendor "delisted" end reason is hindsight.** Only the *last* holder of a symbol gets it;
  2004-2026: 4 reuses in 12,191 such periods vs 2,040 in 4,173 "unknown" ones. On its own it
  would score C 0.82-0.91. Never used as a variable; warning added to `docs/ML_DATA.md` for
  users of `ended_because`.
- **Honest v3 results (results_v3.json, 58 configurations tried on validation).** Test A (train
  2004-15, 685 test reuses): XGBoost-Cox, C 0.686, Uno 0.687, 1-year AUC 0.69. Test B (train
  2011-18, 401 test reuses): penalised Cox, C 0.713, Uno 0.691, 1-year AUC 0.75. Benchmarks:
  symbol length only 0.59, placebo 0.48-0.50. Validation chose only the symbol traits and the
  ticker's own history; size, fame, climate, profile and trading did not help on validation.
  The v2 figure (0.72) was a little flattering: future reuses in training labels and a model
  picked on the test years. Validation C (0.84 in A) sits far above test C: the validation
  years have at most 3 years of follow-up and the best of 58 tries is optimistic (course,
  session 7). Sub-periods stable (0.65-0.77). Top risk decile: 2.1-2.5 % reused within a year
  vs ~0.3 % in the bottom half.
- **Prices before the release (Alpaca, owner's OK on 2026-12-10).** 10,387 releases since 2016,
  ~1 hour at 180 requests/min; 98 % priced, market value (price x filed shares) 51 %. Two traps:
  without `asof` Alpaca returns the symbol's *current* company (ADPT gave Adaptive
  Biotechnologies' bars for Adeptus Health's 2017 release); split-adjusted prices use later
  splits (ACET 19.68 -> 965). Fixed with asof = release day, raw prices, bars cut at the release,
  windows containing a split dropped. Leak check: no price variable proxies the dating source
  (AUC <= 0.60 against the vendor "delisted" flag). Raw bars and the derived table stay out of git.
- **Result with prices: no gain.** On validation the price group never helped (design C:
  0.776 -> 0.759 when added), so it was not selected. New design C (train 2016-20, test 2021+,
  238 test reuses): XGBoost-Cox C 0.750, Uno 0.763, 1-year AUC 0.79; there symbol length alone
  scores 0.47 (the length effect flips after 2020, when 4-letter SPAC-era symbols were taken).
  90 configurations tried in total across the three designs. What decides reuse is the symbol
  and its own history, not how big or how liquid the old company was.
- **Demand for the symbol (2026-12-11), SEC only.** (1) Full-text search for "symbol XXXX" in
  S-1/F-1/424B/S-4 filings since 2001, all 16,451 released symbols: 39,340 claims by 8,158
  companies, ~45 min at 7 requests/s with 6 threads (one HTTP 500 stopped the first run; failed
  symbols are now logged and retried). (2) Companies whose first listed-company filing (S-1, 10-K,
  20-F, 8-A...) fell in the year before the landmark and whose name or initials fit the symbol;
  96,704 such companies from the 1-million-row submissions bulk file. The first try counted
  every registrant (people, Form D private funds) and was redone with listed-company forms only.
  Variables: name fits (word, initials), claim by another company in the first 30 days, number
  of other companies that had claimed the symbol before the release. No leak (AUC <= 0.53
  against the vendor flag). Raw signal exists (1-year reuse 4-5 % when a new company fits the
  name vs 1.5 %), but the 30-day claim is rare (133 releases) and mostly merger documents
  quoting the old symbol: claimed symbols are reused, but a median 5.8 years later.
- **Result: demand not selected.** Adding the group lowered validation C in all three designs
  (A 0.836 -> 0.836 at best, B 0.727 -> 0.715, C 0.743 -> 0.734), so it stays out. The rerun
  also shows tuning noise: design C test C moved 0.750 -> 0.757 (Uno 0.793) only because the
  random XGBoost search picked other settings. Report differences under ~0.01 as noise.
- **Re-predicting over time (models_dynamic.py, 2026-12-11).** The static model predicts once,
  at release + 30 days. New design: one row per still-free symbol and landmark, target "reused
  before the next landmark", using only filings dated on or before the landmark. Fit on windows
  ending before 2013, validate 2013-15, refit on windows ending before 2016, test 2016+.
  - First try, yearly landmarks with a 12-month target: little gain (test AUC 0.682 -> 0.697).
    Reason found by measuring timing: the filing that names the symbol comes a median 16 days
    before the reuse (quartiles 5-84 days), so it nearly always fell between two yearly rows.
    39 % of reuses since 2002 have such a filing; when one appears on a free symbol, 39 % are
    reused within a year (base 1.4 %).
  - Second try, quarterly landmarks with a 3-month target (606,800 rows): chosen on validation
    (+claims, XGBoost). Test 2016+ (424,522 rows, 1,636 reuses, base rate 0.4 %): AUC 0.711 ->
    0.759, average precision 0.010 -> 0.067; precision of the 100 top-ranked rows 1 % -> 41 %,
    500 top rows 2 % -> 30 %. The gain holds at every age of the symbol (0-1 y to 10+ y).
  - Leak checks: the vendor "delisted" share is the same with or without a recent claim
    (74 %); a row exists only while the symbol is still free, so a prospectus filed on or after
    the first trading day can never describe its own row.
  - Limit: 61 % of reuses have no such filing (ETFs use N-1A, which was not searched; OTC
    uplistings and ticker changes of companies already listed file no IPO prospectus). This
    is early warning (weeks ahead), not a long-range forecast.
- **More filing types (2026-12-11).** Two more SEC full-text searches to cover the 61 % of reuses with no IPO filing:
  - 8-K and Form 10 with the phrase "symbol XX" (ticker changes, spin-offs): 2,639 filings, 484 symbols. Covers only
    2 % of reuses within a year before.
  - Fund filings (485APOS, 485BPOS, 497K), bare ticker, 3+ letters (ETFs never write "symbol XX"): 727,801 filings.
    Covers 57 % of reuses, but it is noisy: a recent fund filing flags 19 % of test rows and only 0.9 % of them are
    reused in 3 months (8-K flag: 5.1 %; IPO flag: 8.2 %). Common words and old fund share classes match too.
  - Together the three kinds cover 77 % of reuses (IPO alone 34 %).
  - Model: the +8k+fund set was **not chosen** on validation (best AP 0.081 vs 0.086 for IPO claims only). On test it
    has a higher AUC (0.784 vs 0.759) but lower AP (0.062 vs 0.067) and top-100 precision (0.35 vs 0.41). I kept the
    IPO-only model; the test numbers are reported, not used to choose.
  - Leak check: vendor-delisted share 0.69-0.83 with or without a recent claim (overall 0.74), so no hindsight signal.
  - Reflection: coverage is not the same as signal. A precise source for ETFs would need the fund name and launch
    date (e.g. N-1A plus exchange listing notices), not a bare ticker search.
- **Limit noted:** the chosen Cox penalty (100) sits on the edge of the grid (the course says the
  pick should not be on the border); not re-run, to avoid more searching on the same validation.
- **Label cleaning:** 47 of 2,465 "reuses" (1.9 %) were the same security relabelled (listed trading never
  stopped: KCG, FMC Technologies -> TechnipFMC, Avago -> Broadcom, fund sponsor renames). They
  are dropped as releases (`traded_through`).

## 2026-12-08/09: ML variables, permanent ID, site, GitHub

- **Final v2 scores (research/ticker_reuse/results_v2.json).** Test A (train 2004-15, test
  2016+, 713 test reuses): C-index Cox 0.714, forest 0.711, boosting 0.720 (base forest alone
  0.722), length only 0.593, placebo 0.504. AUC "reused within 1 year": 0.71 (base) -> 0.75
  (Cox, all variables). Test B (train 2011-18, test 2019+, size known): forest 0.726, Cox 0.720,
  boosting 0.714; 1-year AUC up to 0.758. Permutation importance (drop in C when a group is
  shuffled): base 0.11-0.16, ticker history 0.01-0.03, size 0.011 (test B only), market climate
  0.03 in A but -0.006 in B, fame ~0. Top decile of predicted risk: 2.5 % reused within a year vs
  0.1-0.4 % in the bottom deciles.
  **Reflection:** the extra variables improve the 1-year question a little but not the overall
  ranking: the C-index ceiling is about 0.72-0.73. What makes a ticker come back is mostly the
  symbol itself (a real word, short) and the hot-IPO climate, not the size or fame of the old
  company. That is a finding, not a failure; it is reported as such.
- **Prospectuses 1996-2004 first gave almost nothing** (+175 periods, +45 tickers): fed as
  "symbol lists", their exact EDGAR CIK was thrown away (the list reader blanks the cik column)
  and the company name had to be matched again. Fix: a proper claim source `prospectus_424b`
  (ticker + filer CIK + filing day, weight 0.6, weak owner like 10-K mentions). Check on
  2003-11..2004-12 where owners are known: 94 % same CIK; most of the rest are the same group
  under another CIK (parent/subsidiary), ~3 % truly wrong (a spin-off's prospectus quoting the
  parent's symbol, a foreign company's home symbol).
- **Prospectus result after two rebuilds:** first rebuild dropped prospectus-only periods out of
  scope (no security type); prospectuses now count as issuer-stated (common stock), like 10-Ks.
  NYSE+NASDAQ stock periods 30,985 -> 31,480, tickers 25,451 -> 25,736, periods starting before
  2003-10 20,877 -> 21,251; 3,549 periods now confirmed by a prospectus (e.g. TWTR = Tweeter from
  1998-07-15). Tests 775 pass, quality 0 errors, gold 18/18.
- **Repo made public by the owner's choice.** Consequence: the full state (CUSIPs, vendor rows)
  is only stored encrypted (`bootstrap/`, `state.tar.gz.enc`, key in a secret); raw files, third-
  party snapshots and vendor price panels stay out of git. Tests still pass without them (775).
- **GitHub repo created Public** although the plan said private (vendor terms, CUSIPs in the
  state file): nothing pushed until the user changes the visibility. Chrome clicks froze the
  GitHub page twice; form filling worked, the user clicked the last buttons.

- **Price data gone.** The Alpaca daily panel used by the delisting pilot had been deleted
  from the disk (the minute archive folder is empty), so there is no stock price for dead
  stocks. Free sources (Yahoo, Stooq) drop dead stocks. Workaround: company size from the
  SEC bulk file `companyfacts.zip` (public float, shares, assets, revenue, net income, cash),
  and float / shares as a *lower bound* of the price. Real prices need the Alpaca key (2016+),
  which needs the user's OK.
- **Size data starts in 2011.** XBRL facts exist for ~0 % of releases before 2009 and ~60 %
  after 2012. With the usual split (train 2004-2015), the size variables are empty for most
  of the training set. Reflection: a variable that only exists late can hurt a time split;
  hence a second test (train 2011-2018, test 2019+).
- **More variables did not help at first.** Random survival forest on the 2016+ test:
  C 0.722 with the 15 base variables, 0.706-0.716 when history, symbol, climate, fame and
  profile groups were added. Reflection: the forest picks among sqrt(p) variables per split,
  so many weak variables dilute the strong ones (word frequency, length, holder type). The
  honest conclusion may be that reuse depends mostly on the symbol itself.
- **Look-ahead traps avoided.** "Company still files after the release" would tell the model
  it was a rename: it is future information, so it is not used. Every XBRL fact must be
  *filed* on or before the release day; index membership must have started before it.
- **sksurv forest in low-memory mode** cannot give survival curves (no Brier score); the full
  mode would need ~15 GB. Kept low memory, Brier score only for Cox and boosting.
- **Slow runs.** Each forest fit took minutes with 4 cores; runs were stopped when the
  session ended. Now 12 cores, 300 trees, and the scripts resume or restart cleanly.
- **Permanent ID design.** The project had deliberately *non-permanent* labels (Codex's
  security.py). For ML a PERMNO-like ID is needed. Choices: one TAID per stock line; ticker
  changes keep it (FB -> META); a holding-company reorganization keeps it (Google -> Alphabet);
  two share classes are two stocks; a registry file in git keeps numbers stable across
  rebuilds. First version split GOOG into Google and Alphabet: fixed by merging successor
  lines. Navient Holdings 2026 fell out of scope (no security type): successors now inherit
  the class of the period before.
- **Prospectus collection stopped twice** (exit code 4, then session end) with no traceback.
  It caches each quarter, so it restarts where it stopped. A few filings fail to download
  (logged as `skip`).
- **GitHub.** No `gh` CLI, no git identity, and the user was not signed in: the repository
  cannot be created without the user. Secrets (SEC user agent, Massive key) must be typed by
  the user, never by the assistant. Two files are too big for GitHub (56 MB FINRA state, and
  validation copies): excluded from git, they travel in the release tarball.
- **Site downloads.** A claude.ai page cannot start downloads by itself: the site uses the
  `downloads` capability there and a normal file link elsewhere, plus a Copy button.

## 2026-11-16: choosing the ML project and the presentation

- Three pilots compared: ticker reuse (C 0.72), delisting (AUC 0.72 but the price panel lacked
  stocks dead after 2021), ticker change (AUC 0.58-0.67, weak). Reuse chosen: original and works.
- False reuses: fund sponsor renames, LP -> Inc conversions, ETNs moved to the bank's CIK in
  May 2026. Fixed with continuity rules (hand-over <= 30 days, <= 180 days with the same first
  word or fund -> fund).
- Wikidata (for a "fame" variable) was rate-limited; dropped on the user's request. Fame now
  comes from index membership (S&P 500, Nasdaq-100, Dow).
- Disk C: full (460 MB free): page images from OCR work deleted.
- Slides: the user rejected a mouse-reactive HTML deck (must end as PDF/PPT) and a 12-input
  version ("previous was better"). Lesson: keep the user's own text and style, change little.

## 2026-11-12 to 11-15: building the database

- Vendor CIKs are often wrong on old dead tickers (Warwick Valley Tel -> Verizon's CIK): every
  vendor (CIK, name) pair is checked against SEC names.
- Holding-company reorganizations give the same company a new CIK (XOM 2026, NAVI, DIS):
  marked `successor`, not a new company.
- Massive's history ends look like delistings for ~4,800 live tickers; Form 25 can be for a
  bond, not the stock; one-day full-text-search rows; ETF FIGI flips (304 fake issuer changes).
  Each became a rule and a test.
- Wayback and archive.org block bursts (429/503): slow single-worker downloads, caches,
  resumable scripts.
- Codex edited the same folder at the same time, without git: 79 audit findings fixed on
  2026-11-15; it had sent the user's SEC e-mail to nyse.com, so http.get now refuses e-mail
  headers outside sec.gov.
- Licensed sources (Capital IQ, Orbis, Bloomberg, FactSet, Finaeon) forbid bots: never
  automated, never redistributed.
- Before 1993 almost nothing is free: built from NASDAQ fact books (OCR), SEC microfiche,
  shareware symbol lists, NYSE fact books, Forbes lists, NASD notices. Coverage is still thin
  before ~1985.
