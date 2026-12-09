# Notes for writing the project story

This is a factual narrative outline, not a claim that the research followed a
perfect linear plan. The structured journal records the supporting questions,
experiments, setbacks and corrections. Earlier work is explicitly reconstructed
from saved artifacts. Use current status reports for the latest dataset counts.

## 1. The original question

We began with a practical problem: a ticker is a reusable label. How can a
financial dataset know which company or security stood behind that label on a
particular date, including names that later disappeared?

The initial goal of finding one complete free ticker history evolved into an
evidence-backed reconstruction. We learned to separate an issuer, a security, a
trading symbol and an exchange listing.

## 2. A running program was not enough

The original 35 tests passed, while a full-data audit found 1,126 invariant error
occurrences and stale documentation. CIK-filled records could still carry a
provisional name identifier; event dates included malformed text; source aliases
created duplicates. This motivated release-wide checks, regression cases and a
publication gate.

## 3. More rows did not necessarily mean more knowledge

Kibot contributed tens of thousands of attributed records, but overlapping
rosters were not new companies, archive start dates were not IPO dates, and many
names were blank. CSI later supplied much broader active/inactive inventories,
including a current acquisition-company symbol attached to a 1925 series start.
That was evidence of vendor-series semantics, not a century-old ticker.

The solution was to preserve vendor claims and identifiers while keeping those
dates out of exact ownership boundaries. Ambiguous symbols were quarantined.

## 4. Government provenance did not guarantee temporal correctness

We initially restored seven archived SEC directory snapshots. Later checks
against actual corporate filings showed Google and Hertz mappings that were
stale relative to reorganizations. Passing internal invariants had not detected
this semantic error. The source was quarantined for identity voting, rather than
quietly erased from the research history.

The CIK lifetime screen had a similar limitation: first public filing minus
90 days is not legal company birth. Verified transition dates and explicit
provenance are needed, with both sides of an inferred boundary marked uncertain.

## 5. Even a reference dataset needed checking

The Quotelinks delisting CSV was useful as an external secondary reference, but
Nasdaq's primary SPLK notice gave a different last-trading date. Last trade,
merger closing, suspension and legal delisting were distinct events. We retained
raw claims and separate primary adjudications rather than treating a reference
file as infallible ground truth.

An AATC primary announcement also showed why a company could leave Nasdaq and
continue OTC trading under the same symbol. A ticker-level dead/alive boolean
was too coarse.

## 6. Fixing one validation error revealed another

The name-matching model initially leaked a negative pair's second issuer across
training/test folds. Excluding both issuers fixed that leak but omitted many
negative pairs, changing the scored class prevalence. A complete 81-pair fixture
made the bias visible: the old scheme scored 27 pairs with a much higher positive
rate, while the new fold-pair scheme scored all 81 exactly once.

This is a methodological correction using established ideas, not a claim to have
invented unseen-entity cross-validation.

## 7. Collection failures became evidence too

Direct SEC/FINRA downloads failed in the environment. A later exact GitHub blob
transfer succeeded, but an April-labelled FTD fixture contained March data. Hash
verification proved faithful retrieval of the mirror, not official authenticity
or correctness of the filename. The contradictory fixture stayed outside the
production release.

The first full FRASER aggregation also exhausted memory and accepted recurring
publication text as company names. Streaming processing and conservative filters
fixed the engineering problem; the remaining OCR stayed archival name evidence
with candidate identifier links, not confirmed ticker histories.

## 8. A deeper archival lead remains open

The 1971 SEC News Digest explicitly describes an Institutional Investor Study
summary tape with company names, ticker symbols and CUSIPs for an older period.
NARA describes the related 1964-1970 study holdings. This is a real archival lead,
but a current readable file and codebook have not been obtained.

Disposal records also mention damaged, duplicate and undocumented study tapes,
with some preservation copying. They establish neither guaranteed availability
nor total loss. The next experiment is to locate retained readable copies and
their documentation, not to announce a completed free CRSP replacement.

## 9. What the project can responsibly claim

It aggregates attributed evidence, documents uncertainty and makes failures
auditable. Tests and invariant gates establish specified properties; independent
primary adjudication is still necessary for historical truth. The strongest
contribution may be the dataset, its explicit semantics and its reproducible
evaluation rather than a novel matching algorithm.

## 10. Continuing with Claude

`AGENTS.md` and `CLAUDE.md` direct future assistants to the same structured log,
question register and ideas list. Meaningful actions and corrections are appended;
old entries remain visible. This supports continuity when Claude actually has
repository access. It does not claim an unrelated chat automatically sees files.

## 11. A measured second continuation

The next question was whether uncertain same-ticker examples were unrelated
companies, reorganizations, or bad source claims. Thirteen rows reduced to eight
legal-issuer transactions. Primary filings support seven legal-date corrections;
GORO retains a real listing contradiction. Legal effect, expected trading and
snapshot observation are separate clocks, rather than competing guesses for one
date. A documented Hertz ticker gap now constrains the main resolver too.

Historical acquisition added 9,995 claims from six NASD notices and a 1997
inventory, yielding 298 symbols absent from a frozen discovery baseline. An
independent raw-cell review reproduced the claims and rejected ambiguous spaced
class fields. Those claims add evidence without becoming guessed CIKs or labels.

For the ML experiment, one feature extension preserves information removed by
name normalization. The same folds and fixed thresholds compare both versions
on 20,591 primary weak-label pairs, with all inspected cases excluded from every
fit. Boosting F1 improves from 0.94330 to 0.96027; errors fall from 932 to 647.
There are still 124 new errors, and no claim of independent legal accuracy.
The comparison, counterexamples, primary documents and remaining conflict make
the project explainable without pretending that every new source is true or
that a high name score establishes a corporate history.

## 12. The unresolved case gets the right primary evidence

The next continuation located the exchange's signed July 17 Goldgroup
certificate, two separately named July 20 GORO actions, and actual July 20 venue
executions. Together they resolve the successor first session while preserving
the filing that says it would not list immediately. The answer is July 17 for
legal effect at day end and July 20 for the first exchange session. A source's
authority alone cannot collapse registration, execution and publication clocks.

Nineteen more accepted NASD notices and a bounded NYSE sample add 1,661 primary
claims and 215 symbols. A June 2009 API query returns only an unrelated undated
row; that is a collector limitation to disclose, not proof that no actions
occurred. Every prior evidence row survives the integration audit.

One fixed lexical representation then improves the same primary weak-label
benchmark: logistic errors 884→776 and boosting 647→608. Boosting AP declines
and diagnostic errors rise 3→4. The class presentation can show a measured gain,
new errors and a documentary resolution together, without claiming a perfect
model or a newly independent test set.

## 13. A new-company test changes the conclusion

Twenty additional NASD notices and two further bounded NYSE response pages add
1,377 primary claims and 209 new discovery symbols. The existing evidence
survives field-level preservation checks. Two scheduled NASD claims conflict
with the publisher's stated publication date; both clocks are preserved and
flagged instead of guessed into agreement.

The old benchmark was too familiar to establish generalization. New filer/alias
components were separated before scoring, and primary stock/name evidence was
checked independently. Family tracing then revealed how many apparently new
historical firms were linked to old benchmark groups. After 191 raw sources and
196 receipts, strict development had just seven units, so the proposed
abstention experiment was declared infeasible without searching thresholds.

The untouched first test exposed a substantive failure: lexical_v3 made 159
errors on 429 weak pairs and nine on ten small primary pairs. A documented
Sequoia Systems / Texas Micro name history illustrates why spelling alone
cannot establish filer identity. An exploratory old-versus-development
comparison found zero shared core tokens in 1.75% versus 63.50% of positive pairs.
Sampling recipes differ, and this is not proof of causation or that every old
positive was merely cosmetic.

## 14. Adaptation works, with a visible cost

One separate candidate kept the same 38 features and fixed 0.5 threshold, fitting
only 444 weak-development pairs. Another worker froze 433 entirely fresh weak
pairs before candidate scoring, excluding all earlier evaluation components and
aliases plus the whole primary reservation. A failed encryption-key capture was
preserved and recovered with exact original plaintext parity before registration
or fitting; no case was resampled or evaluated during recovery.

The fixed candidate reduces errors to 125 versus 148 raw and 160 lexical. F1
improves .350→.654 and recall .215→.590, but false matches increase 3→43 and
precision falls .935→.733. The registered research criterion passes, while the
financial-data implication is clear: recovering more old names can also join
unrelated firms. The original failure, new improvement, uncertainty and cost
belong in the same presentation. This remains weak-label research with a
distinct portable artifact, rather than a replacement for primary identity facts.

## 15. More data makes the constraint visible

The next study targets the cost directly. It freezes 600 new training units,
200 validation units and 200 fresh test units, excluding prior cases and known
aliases. Together with 444 legacy development pairs, training reaches 1,761
pairs. Logistic regression, gradient boosting and extra trees use the same
38 features and a finite, validation-only threshold family.

None of the 273 operating points reaches the fixed recall floor while reducing
validation false matches. The predefined LR/0.5 fallback is assessed once:
false matches fall 40→27 and precision rises .714→.780, but recall slips .50→.48.
The joint criterion fails. Smaller error counts and higher F1 are retained, but
do not justify replacing the model or rewriting the requirements after seeing
the test. This is a useful scientific finding about a limited name-only method.

Source work also finds that one official 1996 notice mixes numeric date order
in an additions column. Raw dates and publication evidence survive, while
ambiguous action dates are quarantined instead of flipped to fit a timeline.
Government/exchange hosting establishes attribution, not date consistency.
