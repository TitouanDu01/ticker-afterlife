# Other small ML ideas: corporate-event text rather than company-name matching

Reviewed 16 November 2026. No model was fitted, no dataset downloaded for
training, no frozen experiment reopened, and no production identity changed.

## Best recommendation

Build a **corporate-action evidence classifier**. Given a sentence or short
paragraph from an exchange notice, SEC filing or issuer announcement, identify
whether it contains a ticker/name change, merger, delisting or another event.
Retain the evidence span and route the result to review. A separate status
label can distinguish an announced plan from a statement of completion.

This uses surrounding event language rather than trying another name-only
match. It also adds a useful data-collection component to Ticker Afterlife.
Existing raw notices and primary-source receipts are starting documents, not
an independently labelled training set. The project still needs a small new
annotation exercise or a declared public-dataset reproduction.

## Three verified papers

| Paper | Primary evidence | Useful part | Important mismatch |
|---|---|---|---|
| Sawada et al., **JaCorpTrack: Corporate History Event Extraction for Tracking Organizational Changes**, EMNLP Industry2025, pp.2607–2623, DOI10.18653/v1/2025.emnlp-industry.177 | [ACL](https://aclanthology.org/2025.emnlp-industry.177/), [PDF](https://aclanthology.org/2025.emnlp-industry.177.pdf), [authors' repository](https://github.com/naist-nlp/JaCorpTrack) | Five organizational-change types, with company roles before/after the event and a corresponding date; 210 Japanese corporate histories | Japanese corporate-history text, not ready US ticker-change labels. A small English sentence classifier is an adaptation, not a reproduction of full event-table filling |
| Zhou, Ma and Liu, **Trade the Event: Corporate Events Detection for News-Based Event-Driven Trading**, Findings ACL2021, pp.2114–2124, DOI10.18653/v1/2021.findings-acl.186 | [ACL](https://aclanthology.org/2021.findings-acl.186/), [PDF](https://aclanthology.org/2021.findings-acl.186.pdf), [authors' repository](https://github.com/Zhihan1996/TradeTheEvent) | English event-detection labels; 9,721 articles, eleven types, including acquisitions and forward/reverse stock splits, with no-event articles | Does not supply ticker-change or delisting classes. Article labels describe announcements; automatically recognized tickers are not historical security-identity ground truth |
| Jacobs and Hoste, **SENTiVENT: enabling supervised information extraction of company-specific events in economic and financial news**, Language Resources and Evaluation56,225–257,2022 (online8October2021), DOI10.1007/s10579-021-09562-4 | [Publisher](https://link.springer.com/article/10.1007/s10579-021-09562-4), [author dataset](https://huggingface.co/datasets/GillesJacobs/sentivent), [project](https://jacobsgill.es/sentivent-project) | Human English event annotations with roles, negation and modality; current release preserves 288 documents with228/30/30 train/dev/test membership | Broad economic news, not a complete corporate-action/ticker schema. Textual factuality is not proof that a legal or exchange action actually executed |

### Data/code reuse checks

- JaCorpTrack's repository exposes brat annotations, metadata and source code.
  Its README states PDL1.0 for the dataset under EDINET terms; preserve the
  source citations and inspect the scope before redistribution. An MIT/Apache
  code licence was not established by this bounded review.
- TradeTheEvent's repository advertises its original implementation and EDT
  data. The inspected root listing did not show a licence, and a direct data
  subdirectory request was blocked. Actual download and reuse terms remain
  verification steps. Its original evaluation split is random80/20, not a
  ready issuer-disjoint temporal benchmark.
- The author-hosted SENTiVENT card and licence are currently readable. Its
  original annotation/content materials have CC BY4.0 terms and software is
  Apache2.0; the licence explicitly excludes third-party news rights. A general
  corpus licence must not be presented as ownership of every news article.

## Small implementation that fits the teacher's request

1. **Choose one narrow target.** Start with identity-relevant event versus
   other text, or a few event classes plus OTHER. Do not train five rare
   fine-grained classes unless the usable labels support them. Multi-event
   passages require multiple labels or a declared narrow passage-selection
   rule, not arbitrary single labels.
2. **Inputs and labels.** For a project-specific pilot, annotate a modest
   frozen set of English notice/filing context windows, with source URL,
   document ID, issuer, supporting span, event type and ambiguity status.
   Keyword retrieval can find candidates, but include randomly sampled and
   difficult negative passages. Parser-produced labels are weak supervision,
   not independent test truth.
3. **Model.** TF–IDF word/character n-grams plus logistic regression or a linear
   SVM; choose vectorizer and model on development only. This is real learned
   classification, small enough for a laptop. Compare it with a keyword/regex
   rule and majority baseline. FinBERT sentiment is not an event classifier.
4. **Split.** Deduplicate mirrored/revised announcements and put an entire
   event/document and issuer family into one partition. Keep later unseen
   issuers or a separately reserved publisher for the final. A public
   SENTiVENT reproduction can preserve its published splits, but must not call
   them newly verified issuer-disjoint temporal splits.
5. **Evaluate.** Report per-class precision/recall, macroF1, rare-class counts,
   evidence-retrieval recall and review precision at a fixed budget. Keep
   unknown labels, extraction failures and the full input denominator.
   Dates and before/after names need their own extraction evaluation.

The expected gain is better document triage or richer auditable event claims,
not automatic legal/security identity changes. Do not promise good results
before a fresh held-out run.

## A second interesting task using the same text

Classify **statement status**: proposed/pending, asserted completed, cancelled,
negated or unclear. SENTiVENT's modality/negation annotation design is useful
prior art. Begin with a binary narrow version if labels are scarce. The hard
negatives are phrases like approval conditional on shareholder vote, trading
scheduled for next week, a previously announced transaction, or cancellation.

This directly addresses the project's existing source-clock problems. Still,
an announcement claiming completion is not independent confirmation of a first
trade, share cancellation or legal effective date. Preserve legal, trading,
publication and retrieval clocks as separate fields.

## Leads not promoted to ready recommendations

- Dolphin et al., **Grounded Event Extraction from SEC8-K Filings with a
  Fine-Grained Taxonomy** (July2026 preprint),
  [primary SSRN abstract](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7087858),
  [arXiv](https://arxiv.org/abs/2607.08346), is directly relevant to evidence-
  grounded event tags. Its abstract describes a two-stage LLM system and119
  types. The arXiv routes were blocked here, no peer-reviewed venue was
  verified, and its linked Massive API dataset's unauthenticated accessibility
  was not established. It is a methodological lead, not a free ready corpus.
- Doc2EDAG (EMNLP2019) is genuine financial event-extraction prior art, but its
  Chinese announcements and different event schema make it less convenient
  than the English resources for this small US-focused addition.
- Trading-profit claims from event-detection papers are unnecessary here.
  The project's proposed outcome is extraction quality, not a backtest without
  independently linked delisted-stock prices.
