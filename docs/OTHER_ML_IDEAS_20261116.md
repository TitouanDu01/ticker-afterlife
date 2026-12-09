# Other small ML tasks for Ticker Afterlife

Literature and feasibility review, 16 November 2026. No new model was trained,
dataset payload downloaded or evaluation run for these ideas. The previous
[name/graph pilot](GRAPH_ML_PILOT_20261116.md) remains a failed experiment;
its test cases are consumed.

## Recommended order

| Priority | Task | Useful output | Small model | Data work still needed |
|---|---|---|---|---|
| 1 | Read corporate-action evidence | Event-type tags and supporting text to enrich the evidence inventory | Word/character TF-IDF with logistic regression or linear SVM | Public English event annotations exist; separately label a small untouched US-notice transfer sample |
| 2 | Find ticker-bearing rows in old scans | More auditable historical ticker candidates, fewer uppercase-header false positives | Row classifier or token CRF | Manually label stock-table rows against page images; historical NER benchmarks do not contain ticker truth |
| 3 | Disambiguate ticker mentions using surrounding text | Identify the intended company/market, or abstain | TF-IDF/SVM with company-context features | Label permitted ambiguous contexts; original cashtag study's open training data/code were not verified |
| 4 | Learn which dated source claims are stale | Review or quarantine priority for conflicting ticker/issuer assertions | Small logit/tree with temporal/provenance features | Fresh primary-adjudicated claim labels and genuine source clocks; current resolver agreement is not ground truth |

**First choice: corporate-action text classification.** It has the clearest
published English annotation resources and a direct role in this project's
collection pipeline. A learned event classifier is a meaningful ML component
even if the permanent-identity decisions remain evidence-reviewed. No
performance is promised before a properly separated test.

## 1. Corporate-action reader

The task is to classify what a passage reports, rather than infer issuer
equivalence from two names. Start with a narrow supported target such as
acquisition-related or split-related evidence versus other passages. With
enough labels, use multiple event categories. Passages may contain several
events; preserve multilabel annotations instead of choosing one arbitrarily.

### Particularly useful papers

- **Zhihan Zhou, Liqian Ma and Han Liu (2021), _Trade the Event: Corporate
  Events Detection for News-Based Event-Driven Trading_, Findings of ACL,
  pp. 2114–2124.** [Paper](https://aclanthology.org/2021.findings-acl.186/),
  [PDF](https://aclanthology.org/2021.findings-acl.186.pdf),
  [authors' repository](https://github.com/Zhihan1996/TradeTheEvent).
  Its EDT corpus has 9,721 English articles and eleven event types, including
  acquisitions, stock splits and reverse stock splits. It does not supply
  ready ticker-change or delisting classes. Repository data are advertised;
  the direct data-folder access and redistribution terms were not fully
  established here. Its neural model and trading experiment need not be
  reproduced for our smaller extraction task.
- **Gilles Jacobs and Veronique Hoste (2022; online 2021), _SENTiVENT: enabling
  supervised information extraction of company-specific events in economic
  and financial news_, Language Resources and Evaluation 56, 225–257.**
  [Paper](https://link.springer.com/article/10.1007/s10579-021-09562-4),
  [current author dataset](https://huggingface.co/datasets/GillesJacobs/sentivent).
  It provides human English event annotations with triggers, arguments,
  negation and modality. The current release documents 288 articles and
  published train/development/test membership. It is useful for an initial
  benchmark; performance on that news corpus is not US-notice performance.
  Annotation/software terms do not transfer ownership of third-party news.
- **Yuya Sawada et al. (2025), _JaCorpTrack: Corporate History Event
  Extraction for Tracking Organizational Changes_, EMNLP Industry.**
  [Paper](https://aclanthology.org/2025.emnlp-industry.177/),
  [code/data](https://github.com/naist-nlp/JaCorpTrack).
  This is especially close to our company-history objective: five
  organizational event types, names before/after a change, and an event date.
  Its corpus is Japanese. Borrow its schema and evaluation questions; it is
  not ready English training data. Organizational splits and share-count
  stock splits are different events.

### Small decisive experiment

Use one English corpus with its actual supported labels; inspect its payload
and terms before choosing the exact class subset. Compare a fixed keyword
rule, majority/no-event baseline, and one TF-IDF/logit or SVM pipeline. Learn
the vocabulary on training only. Use development data for the finite model
choice, then evaluate once on an untouched test. Preserve published splits
for an exact benchmark and state what separation they provide; a separate
company/event/publisher holdout is needed for the project's transfer claim.

For transfer, annotate genuinely new local notice passages with document ID,
issuer/event family, event class, supporting span and uncertain cases. Include
hard and randomly sampled negatives, not only keyword-retrieved positives.
Deduplicate mirrors and revised announcements across partitions. Report
per-class precision/recall, macro-F1 and minority support, alongside extraction
failures and candidate-retrieval recall.

The output should be a proposed evidence record with its source and supporting
sentence. Extracting old/new names, dates and legal versus trading clock roles
requires its own checked labels and evaluation. The event tag alone must not
create a verified identity boundary.

### Optional second target: statement status

SENTiVENT's negation and certainty attributes support a factuality-related
exercise. A project-specific classifier could distinguish proposed/pending,
asserted completed, negated/cancelled and unclear statements. Those categories
require new annotations; the existing certainty labels do not directly mean
legal completion. The original paper notes limitations in modality agreement,
so minority-label quality needs checking before fitting. An asserted completion
still does not establish first trading or legal effect.

## 2. Recover ticker evidence from historical scans

**Maud Ehrmann, Matteo Romanello, Sven Najem-Meyer, Antoine Doucet and Simon
Clematide (2022), _Extended Overview of HIPE-2022: Named Entity Recognition and
Linking in Multilingual Historical Documents_, CLEF working notes.**
[Free paper](https://ceur-ws.org/Vol-3180/paper-83.pdf),
[official task](https://hipe-eval.github.io/HIPE-2022/),
[benchmark](https://github.com/hipe-eval/HIPE-2022-data).

HIPE addresses noisy historical text and transfer across publications, eras
and languages. It is methodological precedent, not a labelled historical
stock-ticker database.

Our small adaptation would classify rows as ticker-bearing, company-only or
header/footnote/other, or use a CRF to locate ticker spans. Inputs could include
character n-grams, token shape, neighbouring text, price-column structure and
page coordinates when available. Labels must be manually checked against the
original scan; current parser outputs are proposals rather than gold truth.

Hold out complete pages/publications/years. Compare the model with the existing
uppercase/parser rules. Measure exact extraction F1, false ticker claims per
page and verified additional symbols recovered. Keep options, preferreds and
warrants explicit; detecting a ticker does not identify its legal issuer or
establish a continuous listing interval.

This option contributes directly to expanding old source coverage. Annotation
work is larger than starting with a published English event corpus.

## 3. Resolve ambiguous ticker mentions in context

**Lewis Evans, Majdi Owda, Keeley Crockett and Ana Fernandez Vilas (2019),
_A methodology for the resolution of cashtag collisions on Twitter – A natural
language processing & data fusion approach_, Expert Systems with Applications
127, 353–369, DOI 10.1016/j.eswa.2019.03.019.**
[Publisher](https://www.sciencedirect.com/science/article/pii/S0957417419301812),
[author university record](https://www.aaup.edu/about-university/faculty-members/majdi-owda/publications/methodology-resolution-cashtag-collisions).

This is a directly ticker-specific ML paper: a cashtag may refer to listings
on different markets. The authors combine text count vectors with company
context and classify whether the message belongs to the target exchange.
This is a text-context task, distinct from our failed name-only pair scorer.

Adapt it to permitted news/notice contexts with a named target market or dated
issuer candidate, plus a NONE/AMBIGUOUS option. Start with TF-IDF/SVM or logit.
Company context and candidate identities must be available at the document
date for a point-in-time claim; otherwise call the test retrospective.

The original Twitter data and reusable author code were not verified open;
publisher/PDF access was blocked in this session. Do not assume free current
social-media API access. A small new manually labelled corpus is required.
Hold out whole stories and target issuers/ticker families, and count candidate
misses and abstentions. Report mention detection separately from exact dated
issuer assignment. The original London-market application is not measured
US historical performance.

## 4. Predict whether a dated source claim is stale

**Xin Luna Dong, Laure Berti-Equille and Divesh Srivastava (2009), _Truth
Discovery and Copying Detection in a Dynamic World_, VLDB.**
[Free publisher PDF](https://www.vldb.org/pvldb/vol2/vldb09-335.pdf).
It models changing values and source coverage, exactness, freshness and copying
with probabilistic methods. The key lesson for ticker evidence is that mirrors
are not independent confirmation.

**Yaliang Li et al. (2015), _On the Discovery of Evolving Truth_, KDD,
DOI 10.1145/2783258.2783277.**
[Free author PDF](https://engineering.purdue.edu/~lusu/papers/KDD2015Yaliang.pdf).
It estimates changing source reliability incrementally. Its stock experiment
concerns continuous market attributes, not ticker ownership.

A small adaptation would predict supported, contradicted or unresolved dated
claims using genuine source age, missing-date indicators, identifier origin,
independent-publisher support and disagreement. Compare one logit/tree with
the current deterministic provenance/freshness rules. Unknown claims do not
become negatives. Features must exclude resolver outcomes and future fixes.

The main barrier is new primary-adjudicated claim labels and reliable clocks.
Reserve whole issuer/event families and later dates; add source-family transfer
only if enough independent publishers exist. Measure false rejection, coverage
and errors found at a fixed review budget. Our earlier review-priority failures
do not establish that this target will work. A descriptive lag audit is the
fallback if the label gate fails. This is a strong core-project fit but the
highest effort among these four options.

## Alternatives with greater prerequisites

- **Financial organization-mention extraction:** the author-linked
  [FiNER-ORD](https://github.com/gtfintechlab/FiNER-ORD) corpus and
  [2024 paper version](https://arxiv.org/html/2302.11157v2) offer a public
  201-article English NER benchmark. Its tags identify people, locations and
  organizations, not tickers, CIKs or historical ownership. It can support a
  small CRF extraction module, followed by a separately evaluated resolver.
- **Delisting prediction:** a directly relevant 2025 ensemble paper exists,
  but the verified author project used subscription WRDS/Bloomberg inputs.
  This is not an established easy free replication. See the
  [lifecycle/source review](research_contributions/alternative_lifecycle_ml_20261116.md).
- **Bankruptcy warning:** already documented in the
  [feasibility audit](BANKRUPTCY_ML_FEASIBILITY.md). Accessible metadata do not
  provide all dated predictors; no new trained model is established here.
- **Ticker second-life prediction:** already measured and weak in the
  [reassignment pilot](TICKER_REASSIGNMENT_ML_PILOT.md); it is not a new idea.

The practical first deliverable is one small event-classification notebook or
research script, its human-labelled benchmark, keyword comparison, per-class
results and a new US-notice transfer sample. It can be implemented in Python
or R. The four options above are proposed adaptations of established research,
not new fitted results, novelty claims or guarantees of better accuracy.
