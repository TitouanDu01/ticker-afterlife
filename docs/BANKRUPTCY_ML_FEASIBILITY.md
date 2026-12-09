# Bankruptcy prediction: public-data feasibility audit

Audit date: 15 November 2026. **No bankruptcy model has been fitted or evaluated.**

A genuine bankruptcy exercise is possible without WRDS, but requires a separate predictor-collection step. The strongest verified starting point is the authors' public ECL metadata. Ticker Afterlife can connect this information to historical issuer identities through CIKs. It does not currently contain the dated financial ratios or disclosure text needed to forecast bankruptcy.

## What was actually obtained

The [ECL author repository](https://github.com/henriarnoUG/ECL) links to a publicly downloadable [ECL.csv](https://cloud.ilabt.imec.be/index.php/s/TFGZgF3EyS4jsz2). The downloaded file is 26,692,348 bytes; SHA-256 `bde2184a88e3130e1dec7e06b2e04072c23adced0ef36f323e3bdd600a5d1608`. It is staged at `data/raw/feasibility/2026-11-15-ecl-author/ECL.csv`, outside the canonical release.

| Actual downloaded metadata | Audit result |
| --- | ---: |
| All filing records / distinct CIKs | 170,139 / 18,582 |
| Eligible records (`qualified=Yes`) / CIKs | 84,652 / 9,143 |
| Eligible positive filings / positive CIKs | 662 / 628 |
| Author full training records / positives | 66,363 / 540 |
| Author test records / positives | 18,289 / 122 |

The file includes CIK, company name, filing date, report period, exact bankruptcy dates, accession-bearing text filename, eligibility and label. It has **no disclosure text or numerical financial predictors**. The full multimodal replication needs Compustat; a new text-only or SEC-accounting extension would avoid that dependency. The public text-corpus share advertises a 13.84 GB ZIP; only its share page was inspected, and the ZIP was not downloaded.

The [ECL paper](https://aclanthology.org/2023.finnlp-2.2/) describes a publication-date-based one-year target. The supplied eligible labels match an inclusive 0–365-day event window. Five positives occur on the same day as the filing; an early-warning study must exclude these or verify intraday ordering. The supplied training flag combines the paper's training and validation periods. Also, 3,024 CIKs appear in both author training and test data: the published split assesses future filings, not entirely unseen companies.

Eligibility matters. Official [BRD protocols](https://lopucki.law.ufl.edu/documentation/BRD_protocols.pdf) cover large public debtor groups with at least $100 million of assets in 1980 dollars, through December 2022. The [January 2024 arXiv version, Section 2.2](https://arxiv.org/html/2401.12652v1#S2.SS2), also states $100 million. The earlier [November 2023 ACL PDF, printed page 13](https://aclanthology.org/2023.finnlp-2.2.pdf#page=3), visually prints $1 million. This is a source-version discrepancy; the current arXiv account agrees with the primary BRD definition. Preserve and audit the supplied eligibility flag rather than inferring coverage of small firms from the earlier figure. `can_label=True` is insufficient because it is true for every row in this CSV.

No explicit metadata reuse license was found in the ECL repository, README or public-share page. Public access is verified; unrestricted redistribution is not. Keep the raw metadata outside the public project release while clarifying those terms. A paper's license does not automatically license its underlying dataset.

## A tempting dataset that does not solve this task

The [American bankruptcy author dataset](https://github.com/sowide/bankruptcy_dataset), accompanying [Lombardo et al. (2022)](https://www.mdpi.com/1999-5903/14/8/244), was also downloaded and audited. Its 78,682 rows contain 8,971 anonymous company IDs, although the README describes 8,262 companies. All observations for a company repeat its eventual `alive` or `failed` status: 609 failed firms produce 5,220 failed firm-years, sometimes spanning 19 years. There are no petition dates, filing-publication dates or CIKs. The authors prohibit release of non-anonymous identities under their upstream license.

Consequently, this file cannot directly support an issuer-linked, next-12-month claim. Treating the last observed year as bankruptcy would create an unverified proxy. Its repository supplies a CC BY 4.0 license, but that does not resolve the missing event dates or authorize reconstructing restricted identities.

## A useful future pilot

The question should be: **Can a public annual report identify a company that will enter Chapter 7 or 11 during the following 12 months?** The practical output is an interpretable risk watchlist, with alert reasons and false alerts visible.

1. Retrieve a bounded sample of exact historical 10-K filings by CIK and accession, then verify publication dates and text extraction. Use Item 7 text; optionally add book accounting ratios from the original filed SEC XBRL statements. Current restated company facts are not automatically information available at the prediction date.
2. Define a strict 1–365-day target, the first petition versus repeat cases, and the debtor-group scope before modelling. Exclude records outside independently justified label coverage. Do not use company IDs, event dates, qualification flags, future ticker changes or later filings as predictors.
3. Compare a regularized text model with prevalence and simple disclosure-keyword baselines. Add an accounting-only model only after acquiring dated figures. Explicit statements about impending bankruptcy are legitimate public information, but their predictive value should be separated from longer-lead warnings.
4. Freeze chronological development and test periods with a one-year label-maturity embargo, and reserve a separate CIK-disjoint test for new companies. Group aliases and related issuers; prevent duplicate filings from crossing splits.
5. Report precision–recall, average precision, calibration, recall at a fixed review budget and warning lead time, with uncertainty clustered by issuer. Do not promise better performance or rely on raw accuracy in a rare-event dataset.

[Shumway (2001)](https://doi.org/10.1086/209665) motivates modelling repeated observations with a discrete-time hazard. [Campbell, Hilscher and Szilagyi (2008)](https://doi.org/10.1111/j.1540-6261.2008.01416.x) combine accounting and market information in a dynamic logit; their KRIS/Compustat/CRSP replication requires data unavailable here. The [2022 text benchmark](https://aclanthology.org/2022.finnlp-1.25/) supplies a closer no-price methodological starting point.

For new labels beyond 2022, [SEC Form 8-K Item 1.03](https://www.sec.gov/about/form8-k.pdf) requires careful legal-event review: the item also covers receiverships, parent proceedings and plan confirmations. Its presence alone is not an initial bankruptcy label.

This remains a separate prospective extension. The current deliverable should retain the concrete ticker-reuse experiment. Bankruptcy metadata cannot establish stock returns, trading profitability or a completed predictive result.

Detailed source, checksum and label evidence: `docs/research_contributions/bankruptcy_open_data_audit_20261115.json`.
