# Difficulties log: what went wrong, what we learned

A plain record of the problems met while building Ticker Afterlife, how each was handled, and
what it taught. Newest first. The hash-chained technical record stays in
`docs/research_log.jsonl` / `docs/RESEARCH_JOURNAL.md`; this file is the readable story.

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
