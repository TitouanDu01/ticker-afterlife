# Other ticker/text ML ideas: primary-literature review

Reviewed 16 November 2026. No data was trained, no model scored, no production
data changed and no central journal entries were appended by this worker.

The previous name/graph experiment is consumed. The options below change the
prediction task; they do not retune that final test.

## 1. Contextual ticker-mention disambiguation

**Most directly ticker-specific paper:** Lewis Evans, Majdi Owda, Keeley
Crockett and Ana Fernandez Vilas (2019), *A methodology for the resolution of
cashtag collisions on Twitter – A natural language processing & data fusion
approach*, Expert Systems with Applications **127**, 353–369.

Primary [author university record](https://www.aaup.edu/about-university/faculty-members/majdi-owda/publications/methodology-resolution-cashtag-collisions)
and [publisher article](https://www.sciencedirect.com/science/article/pii/S0957417419301812).
The indexed [university PDF](https://e-space.mmu.ac.uk/622767/8/1-s2.0-S0957417419301812-main.pdf)
redirected to an inaccessible handle in this session; the publisher returned
403. The institutional abstract and bibliographic fields were verified. This
is not a claim that a complete full-text replication was reviewed.

The paper addresses identical cashtags referring to companies on different
exchanges. It compares supervised classifiers using count-vector text with
classifiers augmented by company-specific contextual corpora, evaluated on
London Stock Exchange examples. It supplies a direct precedent for learning
from the surrounding message rather than comparing company-name strings alone.
Original training data and author implementation were not verified as openly
available in this bounded search.

**Small adaptation:** Given an uppercase token/cashtag in a dated financial
document and a short candidate list, predict the intended candidate or abstain.
A smaller first version predicts whether a token is a genuine ticker mention
or ordinary/administrative text. Use a fixed TF–IDF + logistic regression or
linear SVM, with the nearby words and explicitly available venue cues. The
token itself and dictionary membership form a strong simple rule baseline.

**Data work:** Manually label a modest new set of ambiguous contexts from
permitted public notices/filings. The paper's Twitter experiment is not a
ready-made public US historical ticker dataset. An ordinary word versus ticker
task and a cross-exchange company identity task require different labels; do
not silently combine their accuracy. If a date-resolved candidate is missing,
it stays a retrieval failure rather than being inserted using the answer.

**Evaluation:** Freeze complete document/issuer families and publication periods
before fitting; keep duplicate templates together. Report mention precision,
recall, candidate coverage and abstentions on every test query. For candidate
identity prediction, report exact dated-issuer assignment separately. This
could add a useful `extract_mentions(text, date)` feature to the package.

## 2. Recover ticker candidates from noisy historical OCR

**Methodological precedent:** Maud Ehrmann, Matteo Romanello, Sven
Najem-Meyer, Antoine Doucet and Simon Clematide (2022), *Extended Overview of
HIPE-2022: Named Entity Recognition and Linking in Multilingual Historical
Documents*, CLEF2022 working notes.

Free [primary full paper](https://ceur-ws.org/Vol-3180/paper-83.pdf),
[official task](https://hipe-eval.github.io/HIPE-2022/),
[data](https://github.com/hipe-eval/HIPE-2022-data), and
[evaluation toolkit](https://github.com/hipe-eval/HIPE-2022-eval).

HIPE studies entity recognition/linking in noisy historical documents and
transfer across eras, languages and document types. It releases benchmark
data and evaluation resources. Its neural baseline fine-tunes XLM-R. The
benchmark's general entity tags are **not stock ticker labels**, and its
historical newspapers are not a verified securities master.

**Small adaptation:** Train a row/token classifier for the actual scanned stock
tables: `ticker-bearing row`, `company-only row`, `header/footnote/other`.
Inputs can include character n-grams, token shape, nearby words, price-column
patterns and page coordinates when retained. Start with char/word TF–IDF plus
logistic regression, or a small CRF for token spans. This is an adaptation of
the historical information-extraction problem, not a reproduction of HIPE's
transformer benchmark.

**Data work:** Annotate new scan rows against the original page image. Existing
regex outputs are proposals, not gold labels. Include misleading uppercase
headers, options, warrants and broken OCR as negatives. New ticker evidence
should remain provenance-backed and separate from issuer identity promotion.

**Evaluation:** Hold out whole pages/publications/years, not random adjacent
rows. Compare with the current parser/uppercase regex at the same candidate
scope. Report exact extraction F1, false ticker claims per page and genuine
new symbols recovered. A ticker-like token is not proof of a US common stock,
its issuer or its legal/trading lifetime. This task directly supports extending
the historical evidence collection.

## 3. Extract company mentions before identity resolution

**Reusable public dataset:** Agam Shah, Abhinav Gullapalli, Ruchit Vithani,
Michael Galarnyk and Sudheer Chava, *FiNER-ORD: Financial Named Entity
Recognition Open Research Dataset*, arXiv:2302.11157v2, **6 September2024**
(first version22February2023). No peer-reviewed acceptance was verified.

Primary [paper](https://arxiv.org/abs/2302.11157),
[full v2 text](https://arxiv.org/html/2302.11157v2), and
[author code/data links](https://github.com/gtfintechlab/FiNER-ORD).

The author release contains201 manually annotated English financial-news
articles:135train,24validation and42test. Tags cover person, location,
organization and outside tokens, with entity-boundary markers. The current
paper benchmarks pretrained language models and LLMs. Its code/dataset release
is described as CC BY-NC4.0; the paper itself has its own licence.

**Small adaptation:** Compare a dictionary name finder with a CRF or a small
token-window classifier for organization spans. Then propose the extracted
mentions to the existing dated resolver. Keep extraction accuracy and correct
issuer assignment as separate measures. This is an accessible financial-NLP
component with an actual labelled corpus, but its news-to-old-notice transfer
must be measured on a separately annotated local sample.

The release does **not** label stock tickers, CIKs, historical ticker ownership
or company equivalence. A model identifying an ORG span has not resolved its
legal identity. Preserve the author split and use a fresh held-out local
publication set for the historical-domain claim; no performance is promised.

## A tempting dataset that does not solve ticker identity

Tang et al., [*FinEntity: Entity-level Sentiment Classification for Financial
Texts*, EMNLP2023](https://aclanthology.org/2023.emnlp-main.956/), has public
[code/data](https://github.com/yixuantt/FinEntity). The final dataset has979
paragraphs and2,131 sentiment-labelled entities, after filtering an initial
4,000-sequence annotation pool. Its labels are entity spans plus positive,
neutral or negative sentiment, not ticker/CIK or historical ownership labels.
It could support an optional entity-sentiment feature, but it should not be
advertised as ready ticker-disambiguation ground truth.

## Relative fit

| Option | Main benefit | First small model | Main missing ingredient |
|---|---|---|---|
| Contextual ticker disambiguation | Directly addresses ambiguous symbol mentions | TF–IDF + logit/SVM | Newly labelled permitted ambiguous contexts; original Twitter corpus not verified open |
| Historical OCR row/token recognition | Can recover additional old ticker evidence | Character/word logit or CRF | Manually checked scan rows and genuinely new held-out publications |
| Financial company-mention extraction | Existing public annotated financial corpus | Dictionary versus CRF/token classifier | Local historical-domain labels and a separate dated-identity evaluation |

None is a demonstrated improvement yet. The first is the closest ticker-specific
academic precedent; the second contributes most directly to the project's old
source-collection problem; the third has the clearest ready public training
corpus but a less direct permanent-identifier contribution.
