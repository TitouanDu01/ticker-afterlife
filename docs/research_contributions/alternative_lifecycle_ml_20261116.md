# Other ML ideas: source reliability and stock lifecycle

Research date: 16 November 2026. No model was trained, new cohort scored or
canonical record changed. This review is separate from the consumed ticker
reassignment and name/graph experiments.

## Best additional idea from this search

**Learn when a ticker-source claim is stale or unreliable.** The practical
question is whether a dated source claim such as `(ticker, CIK, observation)`
should be trusted, quarantined or sent for review. This changes the ML target
from similarity between two names to the validity of a documented source claim.

The repository already has publisher-family provenance, uncertainty flags,
source-clock diagnostics and a count-based review queue in
`src/ticker_afterlife/source_diagnostics.py`. The ideas register already proposes
source freshness diagnostics. A learned source-claim validity experiment has
not been established by the failed name-pair/graph pilot. It is an adaptation
of established research, not a claim to have invented truth discovery.

### Two strong primary papers

1. **Xin Luna Dong, Laure Berti-Equille and Divesh Srivastava (2009), “Truth
   Discovery and Copying Detection in a Dynamic World,” VLDB.**
   [Free publisher PDF](https://www.vldb.org/pvldb/vol2/vldb09-335.pdf).
   The paper explicitly treats changing facts, outdated information and dependent
   sources. It models source coverage, exactness and freshness; a hidden Markov
   model detects copying and a Bayesian model estimates truth histories. The
   real-data example concerns restaurants rather than equities. This directly
   motivates treating ten mirrored ticker lists differently from ten independent
   publishers. Full-system replication is more complex than the small exercise
   requested.

2. **Yaliang Li, Qi Li, Jing Gao, Lu Su, Bo Zhao, Wei Fan and Jiawei Han (2015),
   “On the Discovery of Evolving Truth,” KDD, DOI
   [10.1145/2783258.2783277](https://doi.org/10.1145/2783258.2783277).**
   [Free author-hosted PDF](https://engineering.purdue.edu/~lusu/papers/KDD2015Yaliang.pdf).
   This learns evolving source reliability and object values incrementally.
   Its applications include a stock-record task with 1,000 stocks and 55 sources,
   collected during July 2011. That task uses a continuous market attribute,
   not historical ticker identity. A categorical ticker-claim classifier would
   therefore be an adaptation, not a reproduction or transfer of published
   accuracy. A verified reusable author implementation was not established in
   this bounded search.

### A small, testable adaptation

- **Target:** a source's dated ticker/issuer assertion is independently supported,
  contradicted, or unresolved. Unresolved cases must not become negative labels.
- **Small method:** logistic regression or a shallow tree. Inputs can include
  source/publisher family, genuine observation/publication age with missingness,
  native versus name-derived identifier, source disagreement and independent
  publisher support available at the query date. The feature set must exclude
  the adjudication outcome, resolver quality decision and future corrections.
- **Labels:** newly adjudicated primary filings and executed exchange actions.
  Resolve legal effect versus first trading versus publication before labelling.
  Agreement with the existing resolver, a current SEC alias or the majority
  of copied sources is not independent truth.
- **Baselines:** current deterministic source rules, a fixed freshness heuristic
  and publisher-family majority. Keep dependent routes in one publisher bucket.
- **Evaluation:** reserve entire issuer/event families and a later time cohort;
  separately test transfer to a held-out source family if enough sources exist.
  Report precision/recall, coverage, false rejections and errors found at an
  equal review budget. A raw “99% accurate” result on mostly good claims would
  be uninformative.
- **Feasibility gate:** existing primary cases are few and inspected. Collect a
  bounded fresh set of independently dated claims before fitting. If reliable
  clocks or both label classes are insufficient, report a descriptive source-lag
  audit. Do not fill a missing publication date with retrieval time or treat
  a settlement observation as continued trading.

Priority: **medium**, strong fit to the data project and academically defensible,
but label work is the main cost. It should follow a feasibility audit rather
than a promise of good results.

## Direct delisting prediction: relevant paper, costly data

**David Neuhausler, Jungyeon Yoon, Richard A. Levine and Juanjuan Fan (2025),
“Prediction of Delisting Using a Machine Learning Ensemble,” International
Journal of Statistics and Probability 14(3), DOI
[10.5539/ijsp.v14n3p58](https://doi.org/10.5539/ijsp.v14n3p58).**
[Primary publisher abstract](https://ccsenet.org/journal/index.php/ijsp/article/view/0/52132).

The abstract studies quarterly ratios and economic indices for 8,870 US-listed
firms over 1970–2022, comparing logit, random forest, boosting, SVM, neural and
ensemble models. The PDF link exists but the reader rejected its malformed
`application/pdf'` content type. A primary
[SDSU research profile](https://library.sdsu.edu/news/2024/s3-library-awards)
quotes the project's use of subscription WRDS company/market/delisting data and
Bloomberg access. No freely redistributable replication dataset was verified.

This is relevant literature, but it does **not** establish an easy free
delisting-prediction project. Delisting can mean acquisition, exchange transfer,
voluntary exit or failure. A missing ticker in a source is not the event label.
A simple prospective SEC-accounting alternative would need genuinely dated
filings and independently classified exchange exits before training.

The JFE paper **Azevedo et al. (2024), “The timing of voluntary delisting,”**
[DOI](https://doi.org/10.1016/j.jfineco.2024.103832), supports distinguishing exit
causes, but is an economic structural/empirical study rather than a small ML
replication. Its Compustat/CRSP/Datastream inputs do not solve the public-label
gap. The university PDF route encountered an anti-bot block.

Priority: **low for the immediate small addition**, despite the direct ticker
lifecycle relevance.

## Bankruptcy: already a project idea, not a new discovery

The existing [bankruptcy feasibility audit](../BANKRUPTCY_ML_FEASIBILITY.md)
already establishes accessible ECL metadata and its missing predictor/label
limitations. No bankruptcy model is currently established by that audit.

A newly located **2026 arXiv preprint** by Zhen Zhang et al., “Bankruptcy
Prediction from 10-K Narratives: Evidence from Interpretable Text Scores and
Accounting Baselines,” [arXiv:2606.05623](https://arxiv.org/abs/2606.05623),
describes a distress dictionary score and SEC-accounting baselines with a
post-filing one-year outcome. The search service exposed the primary arXiv
abstract, but direct abstract/HTML requests were subsequently disabled. The
search-indexed author repository
`BillZhenZhang/10k-bankruptcy-prediction-open-access` returned 404 on direct
inspection. Full-text experimental design and usable code were not verified.
Keep it as an **unreviewed supporting lead**, not an implementation-ready paper
or a guarantee of open data. Its quoted metrics must not become a project
performance forecast.

Priority: **medium if the user chooses a separate financial prediction project**;
more predictor collection than source-quality or document-classification tasks.

## Research limits

No primary public US dataset of independently classified voluntary/involuntary
historical exits was verified in this bounded search. Public paper access does
not imply public data access. Blocked/404 retrievals describe this session's
access outcomes, not proof that a resource cannot exist elsewhere.
