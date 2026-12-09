# Academic methods for a small ML component in Ticker Afterlife

Reviewed 16 November 2026. This is a literature review and prospective experiment
design, not a newly trained model or evidence of improved performance.

## Recommendation

Use **supervised financial entity matching** as the project's main ML task:
given a historical source record and a candidate issuer, estimate whether the
records refer to the same legal registrant. Ground the small classifier in FASD
and similarity encoding. For an optional additional experiment, borrow
GraLMatch's observation that a few false links can corrupt whole groups.

The repository already implements logistic regression, gradient boosting,
name-comparison features, issuer-disjoint evaluation and several later matching
and review-priority experiments. Their existence should be explained clearly to
the teacher. Another name classifier is not automatically a new contribution.
The latest experiments include failed acceptance criteria and weak-label
limitations; they must remain visible. See [results](RESULTS.md),
[ideas](IDEAS.md) and [open questions](OPEN_QUESTIONS.md).

## Three especially relevant papers

| Paper | Verified publication | What can be reused | Fit for this project |
|---|---|---|---|
| Irene Rodriguez-Lujan and Ramon Huerta, *An Algorithm for Matching Heterogeneous Financial Databases: A Case Study for COMPUSTAT/CRSP and I/B/E/S Databases* | Applied Economics and Finance 3(1), 161–172, February **2016**; DOI 10.11114/aef.v3i1.1164 | Learn a combination of attribute/string distances and a match threshold from labelled company links; consider temporal overlap | Closest financial motivation for a small, interpretable matching model. A logistic-regression adaptation is inspired by FASD, not an exact reproduction of its learned distance/genetic optimization |
| Pantelis Karapanagiotis and Marius Liebald, *Entity Matching with Similarity Encoding: A Supervised Learning Recommendation Framework for Linking (Big) Data* | SAFE Working Paper **398**, August **2023** | Encode comparisons with edit/string distances rather than relying entirely on word meanings; learn a matching function | Particularly relevant to dirty historical company names and OCR. Its paper model is neural; a logit on comparison features is a deliberately smaller adaptation |
| Fernando De Meer Pardo et al., *GraLMatch: Matching Groups of Entities with Graphs and Language Models* | Peer-reviewed **EDBT 2025**, pp. 1–12; DOI 10.48786/edbt.2025.01 | Examine errors after transitive grouping, and use graph properties to find/remove dangerous false links | Most interesting optional extension: evaluate false merges of company or security groups, beyond pair-level F1 |

### FASD: direct financial precedent

Primary [publisher page](https://redfame.com/journal/index.php/aef/article/view/1164)
and [free publisher PDF](https://redfame.com/journal/index.php/aef/article/download/1164/1331).

FASD includes schema matching with Kullback–Leibler divergence and entity
matching with a learned company distance. It combines string/numeric comparisons
and optimizes parameters against F-score. The original study reports F-score
above 0.94 using 100 manually labelled company links. This is a result on its own
financial datasets, not a performance or annotation-budget promise for this
project. The journal article is from 2016; earlier working-paper and acceptance
dates must not be presented as the journal publication year.

Our public-source application can reuse the method's principles. Reproducing its
original CRSP/Compustat–I/B/E/S benchmark would require appropriate data access.

### Similarity encoding: useful for historical archives

Primary [SAFE publication page](https://safe-frankfurt.de/publications/working-papers/details/publicationname/entity-matching-with-similarity-encoding-a-supervised-learning-recommendation-framework-for-linking-big-data.html)
and [free working paper](https://www.econstor.eu/bitstream/10419/274537/1/185636643X.pdf).

The institutional abstract, bibliographic metadata and author-linked software
were checked. The EconStor PDF request encountered an anti-bot page and the
SSRN route was blocked, so this review does not claim a complete reading of
that paper's full experimental section. The public PDF link may work in an
ordinary browser.

The authors combine similarity encoding with a neural matcher and demonstrate
an application to historical financial firm records. Character/edit distances
can be useful when spelling damage and rare proper names make semantic matching
difficult. This motivates a comparison representation, not an assumption that
each historical name variant belongs to the same legal issuer.

Author-linked NeerMatch implementations exist in
[Python](https://github.com/pi-kappa-devel/py-neer-match) and
[R](https://github.com/pi-kappa-devel/r-neer-match). MIT licensing was observed
on the repositories. The current software has evolved beyond the 2023 paper;
pin a version and inspect dependencies before adopting it. Full neural package
integration is optional. The small classifier can use the project's existing
comparison features, or R's `glm(..., family = binomial())` for a teaching
notebook, with a clearly stated adaptation.

### GraLMatch: the useful additional question

Primary [conference paper](https://openproceedings.org/2025/conf/edbt/paper-10.pdf),
[EDBT proceedings](https://www.openproceedings.org/html/pages/2025_edbt.html)
and [authors' code](https://github.com/FernandoDeMeer/GraLMatch).

The paper explicitly studies company and financial-security records from
different providers, including asynchronous updates after real events. A false
pairwise match can connect otherwise separate components, creating many implied
false matches. Its learned pair matcher uses DistilBERT; its graph cleanup uses
minimum edge cuts and edge betweenness. **The cleanup is a graph heuristic, not
another learned model.**

Real vendor data in the paper cannot be openly redistributed; the paper also
constructs synthetic company/security benchmarks. Synthetic perturbations are
useful software controls, not independent evidence of historical US identity
accuracy. A root repository licence was not visible in the inspected listing;
public code availability alone should not be described as an established
permissive licence. An independently written small diagnostic can follow the
paper's cited method without importing its code.

## A bounded experiment the teacher can assess

Suggested title: **Learning historical company matches and measuring the cost
of false identity links.**

1. **Define the target.** Start with same-legal-registrant matching at a stated
   date. A different share class can share an issuer; a merger can connect
   predecessor and successor without making them the same registrant. Keep
   issuer, security and succession relations separate.
2. **Reuse the existing classifier.** Compare the registered fuzzy-name rule
   against one fixed logistic regression using name/token/edit similarities,
   digit differences and legal-form markers. Add dated context only where its
   provenance and availability are independently supported. Do not use a CIK
   equality feature to predict a label created from the same CIK equality.
3. **Keep the data work small and honest.** Select a feasible budget of newly
   adjudicated pairs with primary evidence, including hard same-ticker negatives
   and real name-change positives. Existing source-derived CIK labels remain
   weak labels. Reuse inspected cases for illustration or development only;
   freeze genuinely unseen issuer families for a final test. If too few usable
   independent cases exist, report a descriptive pilot and the attrition.
4. **Optional graph arm.** Make source records nodes and predicted same-issuer
   matches edges. With the classifier fixed, compare its unmodified output with
   one development-specified graph review flag for potentially damaging bridge
   edges. Keep the canonical database unchanged. Historical records can have
   many observations per provider, so the paper's component-size thresholds
   cannot simply be copied. A true historical rename may also be a bridge.
5. **Evaluate the actual use.** Report candidate recall before classification,
   pair precision/recall, false matches, abstention coverage and wrong cross-
   issuer implied links. For the optional review arm, compare errors found at
   the same review budget with simple name-confidence and graph-only baselines.
   For any accepted-link comparison, also report matched coverage or the full
   coverage/error tradeoff; rejecting most links is not a free improvement.
   Count unassigned queries and missed candidates. Measure loss of true links
   as well as false-link reductions. A flag alone does not repair a group.
6. **Freeze the comparison.** Keep both endpoint issuer families disjoint from
   training, account for known successor-family relations, fix the baseline,
   thresholds and graph scope before opening a fresh test, and retain the same
   test queries for every method. For a point-in-time claim, also enforce source
   publication/availability dates and graph construction without future records.
   Otherwise call the study retrospective reconstruction.

The graph arm is a proposed extension, not an established improvement. The
current repository does not need another broad model search to demonstrate
that machine learning is part of the project. A clear baseline, a paper-linked
method and an honest held-out result are a stronger academic deliverable than
an unsupported high accuracy claim.

## Other directions reviewed

- [Li et al., *Deep Entity Matching with Pre-Trained Language Models*, PVLDB
  14(1), 50–60 (2020)](https://vldb.org/pvldb/vol14/p50-li.pdf), known as Ditto,
  is a credible transformer alternative. It is heavier than necessary for the
  small addition requested; it is not the first implementation choice here.
- Active learning and review prioritization have relevant literature, but the
  project already contains bounded review experiments. A literature citation
  does not establish an annotation-efficiency gain over its tested baselines.
- Stock-return prediction introduces a separate data problem: properly linked
  delisted-security prices and point-in-time coverage. It is unnecessary for
  demonstrating ML within this security-master project.

## Claims this review does not establish

No new model was fitted, no benchmark was reopened, no production identity was
changed, and no course acceptance or improvement in accuracy is guaranteed.
These papers establish relevant prior art. A contribution would be the public
historical evidence, reproducible adaptation and measured results, rather than
claiming that ML-based financial entity resolution is new.
