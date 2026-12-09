# Research ideas and experiments

These are candidate advances, not established claims of being first, unique or
groundbreaking. Prior art exists for temporal entity resolution, evidence graphs,
dyadic cold-start validation, active learning and selective prediction. The
contribution must be established by a useful dataset and measured experiments.

| Idea | What it could add | Small decisive experiment | Failure criterion |
|---|---|---|---|
| Evidence-backed historical security graph | Bounded issuer/security/ticker/venue layer implemented for Hertz and Google, including publication filtering | Extend beyond 15 events, 9 episodes and 5 curated local lines; AATC remains a follow-up | Requires guessed identifiers or forces contradictory facts into one timeline |
| Source freshness diagnostics | Detect an archived document whose mapping is stale relative to verified events | Compare directory claims around known reorganizations and measure source-specific lag/error distributions | Source labels merely reproduce the adjudication cases used for training |
| A pre-EDGAR reporting-file-number bridge | Connect old SEC document names to later CIK anchors without fuzzy names alone | Validate Merck plus a small independent set, preserving number type, suffix, dates and reorganization | File numbers are ambiguous/reused or missing in enough cases to make joins unsafe |
| A genuinely historical government ticker anchor | Recover the IIS I-1 stock identity table documented in 1971 | Obtain a readable machine file/codebook and verify actual ticker/name/CUSIP records from the 1960s | Only descriptions survive, or readable files cannot be obtained under feasible terms |
| Error-aware resolver that can abstain | Bulk/scalar uncertainty parity fixed; fixed-margin held-out curves and a review queue implemented | Compare truly calibrated coverage/error on primary-adjudicated unseen issuers and later dates; present class coverage and hard cases separately | Improvement disappears after removing label leakage or weak-label bias |
| Full-pair unseen-issuer benchmark | Evaluate every name pair while excluding both endpoint issuers from training | Use unordered issuer-fold-pair holdouts, assert exact coverage and report varying train sizes | Any issuer leak, duplicated/omitted test pair, or unreproduced metric |
| Identity corruption challenge for financial ML | Test whether ticker-link errors change a financial risk model's conclusions | Prospective design: next-window high-volatility classification with fixed logit/forest, identical reference labels/test rows, chronological splits and availability accounting. Local OHLCV is absent; stable security-ID/delisted price coverage is a feasibility gate | Fabricated cross-gap returns, changed labels/samples, survivorship/hindsight, or assuming corrected data must improve predictive scores |
| An acquisition value-of-information score | Empirical source/publisher support counts and unresolved dated-CUSIP review priorities implemented | Measure actual corrected cases per acquisition cost; current count-based priorities are not expected-benefit estimates | Overlapping rosters are counted as independent companies or source truth |
| Corporate-action document mining | Extract explicit equity transitions from OCC/Nasdaq notices with correction handling | Start from two OCC memos and three exchange notices; test option-only and revised notices as negatives | Option roots or announcement dates are confused with underlying equity/effective dates |
| Venue-scoped retirement status | Distinguish exchange delisting, OTC continuation, deregistration, data coverage ending and share cancellation | Verify AATC and HTZ and compare status answers by venue/security/date | A single ticker-level dead/alive flag silently conflates separate facts |
| Source genealogy and dependence auditing | Identify mirrored/reused upstream observations before computing agreement | Track RR/Nasdaq, SEC mirrors and reused GitHub holdouts; compare apparent versus independent support | Source-count boosts survive known duplication or unknown dependence is called independence |
| Contextual issuer assignment for a financial CSV | Rank independent SEC issuer hypotheses using ticker/date/name/venue, then flag review | Measured fixed pilot:238/293 source agreements versus233/293 registered fuzzy rule; both audit queues find20/20 source disagreements. All55remaining ML disagreements lack the reference candidate. [Report](CONTEXTUAL_ISSUER_ML_PILOT.md) | Source agreement becomes legal/security truth, all-query misses disappear, baseline weakness is hidden, name-only hypotheses are auto-cleared, or the consumed final selects a revised rule/model |
| A transparent scientific project history | Let a reader reproduce what worked, what failed and why conclusions changed | Use the shared journal to reconstruct the stale-SEC discovery and the two-stage ML evaluation correction | Failed paths are omitted, timestamps invented, or later conclusions overwrite earlier claims |
| Predict a symbol's observed second life | A real time-to-first-return ML exercise using native-CIK quarterly rosters | Measured fixed competing-risk logit:later/group-disjoint test 49 events;AP.03665,ROC.5198,7 of 49 events in 189 priority episodes. Better than historical rules but weak; [report](TICKER_REASSIGNMENT_ML_PILOT.md) | Calling vendor assignment legal reuse, treating same-CIK return as independent censoring, concealing182non-event priority cases, or tuning on this final |
| Bankruptcy early warning from public10-K disclosures | Financial next-year target with independent dated event metadata, without WRDS | ECL author metadata obtained/audited; collect original publication-dated text/SEC figures and freeze new coverage/CIK/time controls. [Feasibility](BANKRUPTCY_ML_FEASIBILITY.md) | Eventual-status labels masquerade as12month events, filing-day bankruptcy becomes a useful advance warning, ineligible small firms become verified negatives, or metadata-only files are called trained predictors |
| Raw-information representation ablation | Measured improvement from 17 retained name features on identical issuer-disjoint weak-label pairs | Logistic F1 0.93719→0.94655; boosting 0.94330→0.96027 on 20,591 primary pairs; exclude all inspected cases from every fit | Improvement disappears on new primary-adjudicated families, or scores are presented as calibrated legal probabilities |
| Three-clock corporate-action challenge | Contrast legal effect, announced trading and later observation/publication | Seven primary legal handoffs now correct snapshot dates; GORO preserves a genuine primary conflict | A claimed execution date comes only from announcement wording or a later snapshot |
| Historical notice evidence mining | A bounded six-notice parser yields NMS-status and explicit name/symbol roles without guessed CIKs | Expand verified notices with fixed-width and routing-table negatives; count actual new symbols against a frozen baseline | NMS deletion becomes exchange delisting or ambiguous class fields silently become bare tickers |
| Evidence chains for contradictory primary filings | GORO's named exchange action pair, signed registration certificate and actual executions resolve its first session | Preserve all contrary statements and distinguish July 17 legal/approval from July 20 trading | Registration alone becomes a trading date, or symbol-only volume is treated as an issuer identifier |
| Stateless lexical feature ablation | One registered 10-feature block improves primary F1/errors for both learners on the same 20,591 pairs | Retain boosting AP decline, diagnostic worsening and class-specific rejection coverage; export a portable strict logistic predictor | Adaptive benchmark reuse is presented as an independent accuracy estimate or negative metrics disappear |
| Reproducible bounded exchange archive |367 accepted NYSE claims after 58 additions; round four also adds 1,319 NASD claims with no guessed CIKs | Verify null-date leakage, complex-symbol quarantine, all five bounded 2020 response pages and prior row hashes | Server counts/terminal pages become claims of complete historical market coverage |
| Frozen-model unseen-company challenge | Round-four protocol excludes original benchmark CIKs and known alias/family components, with separate primary and weak cohorts | Freeze one development-only agreement-margin policy before once-only locked scoring; report unconditional errors plus unresolved cases and both class coverages | Test results drive a new threshold, rejected cases are counted as correct, or a small selected cohort is called population accuracy |
| Development-only historical-domain adaptation | One fixed 38-feature logistic refit reduces fresh weak errors 160→125 and F1 .350→.654 | Use only 444 earlier development pairs; freeze candidate before 433-pair fresh assessment excluding every prior case/component/alias | False positives 3→43 or precision .935→.733 are hidden, the old failed test is overwritten, or weak labels are presented as legal truth |

The round-five finite precision/recall experiment is now measured, not merely
proposed: more training and three fixed learners could not meet the validation
constraint. Its prescribed fallback reduces fresh false matches 40→27 but loses
four true positives (recall .50→.48). This supports collecting primary contextual
evidence and realistic controls as a future experiment, rather than claiming
that a higher F1 solves the false-match problem. Any future source/time test
must be frozen separately; these final companies cannot select it.

An original aggregation, careful uncertainty semantics and a reproducible public
benchmark can be valuable even when its underlying algorithms are established.
The journal should state exactly which part is implemented, measured, merely
proposed, or blocked by access.

The 14 November continuation also compares primary security episodes with official
SEC FTD observations. Old symbols can persist in settlement obligations after a
trading change or share cancellation. The scientific contribution is preserving
these different meanings and making the discrepancy reproducible, rather than
forcing sources to agree or treating every discrepancy as a source error.

The15November positioning review confirms existing historical symbology infrastructure, including free QuantConnect cloud access. A candidate contribution must be measured evidence transparency, portable permitted outputs or audit usefulness, rather than being the first free mapping system. Those advantages remain hypotheses until directly compared.

The actual external collection makes a source-clock comparison feasible: separate current aliases, first observation dates, provider segment endpoints and primary exchange action dates. Adanos lifecycle tables are useful infrastructure but mostly document 2026 observations. LEAN's 20501231 sentinel and endpoint-oriented map rows provide concrete format edge cases. A future ML candidate-expansion experiment needs fresh registered cases and independent labels; existing SEC-derived sources cannot become independent votes or be backdated into earlier years.

The new source-association study improves proposal counts modestly on a fresh XASE test but fails the separate audit-priority objective:61/65 versus59/65 source agreements, yet0/20 versus4/20 source mismatches found in the fixed review queues. A future policy should register human-review yield as its selection objective on fresh independently adjudicated cases, rather than treating assignment confidence as a reliable error detector. Its two abstentions include one correct rejection and one lost correct link; both must remain in the explanation. All rows remain REVIEW under the registered threshold criterion.

The 542-lead verification demonstrates a concrete data-quality lesson:530 were spelling differences, seven new symbols required native filings/current directories to overcome stale profile tickers, and42 remain unresolved. A useful demonstration can show one such source-clock conflict plus Facebook's17May pricing versus18May first-trading correction, without claiming a measured financial return or complete historical coverage.

## 16 November 2026 - paper-grounded small ML component

[Literature review and bounded design](ACADEMIC_ML_RECOMMENDATIONS_20261116.md):
FASD (2016) and similarity encoding (SAFE398, 2023) give direct academic
grounding for the existing supervised company matcher. This is existing prior
art, not a new experiment or a claim of novelty.

GraLMatch (EDBT2025) motivates a prospective check of false transitive group
merges: keep the small pair classifier fixed and compare rule/ML proposals with
and without a graph review flag, on fresh primary-adjudicated issuer groups.
Graph cleanup itself is heuristic. Repeated historical observations violate the
paper's one-record-per-source group-size assumption; acquisition/succession
edges are not same-issuer edges. Report candidate misses, lost true links,
accepted coverage and errors found at an equal review budget. If fresh group
labels are insufficient, retain a descriptive bridge-edge audit. No model was
trained and no canonical records changed in this literature review.

### Measured follow-up: graph pilot failed its joint criterion

The user authorized the experiment after the literature review. The
[fresh SEC name-family pilot](GRAPH_ML_PILOT_20261116.md) reused the frozen
11-feature logistic matcher and 0.80 rule without refitting: 815 nodes,
766 CIKs, 331,705 pairs and 57 weak positives. Logistic precision is 1.05%
versus rule 2.93%, with only two extra true direct matches (21 versus 19).
Graph review at a common 20-edge budget reduces wrong implied pairs, but on
the ML graph also loses three correct implied pairs; its joint criterion
therefore fails. Every queue finds 20 source-disagreeing edges, so review
yield does not improve. Retain the rule-side topology benefit as a bounded
mechanics observation; do not adopt automatic graph deletion or claim legal
identity accuracy from these source labels. This cohort is now consumed.

### Other ML targets after the failed name/graph pilot

The [alternative academic shortlist](OTHER_ML_IDEAS_20261116.md) recommends a
small **corporate-action evidence classifier** first: TF-IDF/logit or SVM,
public English event annotations, strong keyword baseline and a separately
labelled untouched US-notice transfer sample. SENTiVENT2022 and
TradeTheEvent2021 provide relevant English event corpora; JaCorpTrack2025
provides a closely matched organizational-history schema but Japanese data.
No ready ticker-change/delisting labels or legal-date truth are implied.

Other proposed targets are historical OCR ticker-bearing rows (HIPE2022
methodology, new scan labels required), contextual ticker/cashtag ambiguity
(Evans etal2019, original open data not verified), and dated source-claim
staleness (Dong etal2009/Li etal2015, new primary labels and clocks required).
These are literature-backed proposals, not fitted models or promised accuracy
gains. Their labels and future finals must remain separate from the consumed
name/reassignment/graph experiments.
