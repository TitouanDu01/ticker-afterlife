# Continued evaluation audit — 12 November 2026

These are public research records and concise decision summaries. Implemented
results, source-backed limitations and untested ideas are kept separate.

## A second problem appeared after fixing leakage

The first audit correctly stopped either endpoint CIK from crossing into the
training set. A follow-up question exposed another problem: within-fold-only
scoring keeps every same-issuer positive while dropping many cross-fold
negatives. The lack of issuer leakage did not make the scored population
representative of the supplied pairs.

The reproducible nine-issuer fixture contains 81 directed pairs and nine
positives. Legacy scoring evaluates 27 pairs, including all nine positives:
positive prevalence increases from 11.11% to 33.33%. The saved fixture result is
`evaluation_experiment.json`.

## Implemented correction

Default `ml.evaluate()` now uses unordered issuer-fold-pair holdouts. Test pairs
are partitioned by the two endpoint fold numbers. Training excludes both folds,
and each supplied pair is scored once. The fixture evaluates all 81 pairs in
six splits; five issuer folds require at most 15 nonempty model fits.

The previous helper remains available through explicit
`full_pair_coverage=False` for reproducing the earlier selected-population result.
Canonical CIK spelling prevents padded/numeric aliases from leaking across the
split. Runtime checks reject missing identifiers, impossible training labels,
endpoint leakage, repeated scoring or incomplete default coverage.

`scripts/evaluate.py` writes `name_model_validation.json` with the split scheme,
seed, per-split pair and issuer counts, training fractions, input/scored class
prevalence and coverage. It does not claim that all training splits are equally
large: same-fold pairs withhold one fold and cross-fold pairs withhold two.
Comparisons are valid only when all models use the same recorded splits. A
matched-training-budget sensitivity experiment remains useful future work.

Validation performed by this continuation: **16 targeted tests passed**, including
five new regressions, and compilation passed. No production training or release
artifacts were changed by this agent; the parent will run the real evaluation.

## Prior art and the scope of a contribution

- [Li et al., Linking Temporal Records, VLDB 2011](https://www.vldb.org/pvldb/vol4/p956-li.pdf)
  studies temporal value changes and time-aware global linking. Temporal linkage
  itself is established research, so that broad novelty claim was rejected.
- [Hu, Wang and Christen, 2018](https://arxiv.org/abs/1806.07524) describes a
  temporal author-profile benchmark. It supports investing in temporal ground
  truth rather than treating a list of names as an evaluated temporal dataset.
- [Pahikkala et al., 2014/2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4364066/)
  distinguishes pairwise prediction with one or both unseen endpoints. The
  cold-start exclusion principle is prior art, not a new algorithm here.
- [RLScore author documentation](https://staff.cs.utu.fi/~aatapa/software/RLScore/tutorial_kronecker.html)
  explicitly distinguishes pairwise generalization settings, including neither
  endpoint appearing in training, and connects these to homogeneous networks.
- [Binette et al., 2024](https://arxiv.org/abs/2404.05622) proposes entity-centered
  labeling and evaluation; [ER-Evaluation](https://joss.theoj.org/papers/10.21105/joss.05619)
  supplies reusable evaluation software. These are useful design references,
  not evidence that our current weak labels are representative.

The [SEC definition of CIK](https://www.sec.gov/submit-filings/filer-support-resources/how-do-i-guides/understand-utilize-edgar-cik-cik-confirmation-code-ccc)
identifies a permanent filer account, including paper filers. It does not make
the CIK a permanent share-class identifier or define legal issuer lifetime from
the first and last observed electronic filing.

## Candidate advances requiring experiments

| Idea | Concrete experiment | Evidence needed before claiming an advance |
|---|---|---|
| Counterfactual ticker-join benchmark | Compare ticker-only and date-aware joins on verified recycled tickers and stable controls; count false joins, artificial returns and contaminated labels | Independent transition labels, permitted prices, predefined outcomes and frozen holdout |
| Two-clock availability benchmark | Resolve historical queries under both an effective-date cutoff and a known-at cutoff | Trustworthy publication/retrieval times; unknown availability must remain unknown |
| Corporate-family holdout | Compare CIK-disjoint and independently verified reorganization/family-disjoint validation | A family map not derived from the same name similarity being evaluated |
| Review-budget frontier | Choose disagreement cases for human review and measure validated error reduction at fixed review budgets | Independent labels, randomized or prespecified selection baseline, held-out outcome assessment |

These ideas are hypotheses, not implemented results or certified original
contributions. The strongest defensible project story is the development of
financial-domain evidence, source semantics and falsifiable validation—not a
claim to have invented record linkage or reconstructed an exhaustive free CRSP.
