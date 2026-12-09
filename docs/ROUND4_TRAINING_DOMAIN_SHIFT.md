# Exploratory name-overlap shift: old benchmark versus known development

Generated: 2026-11-14T20:10:39+00:00. Exploratory diagnosis after the first test; this is not independent performance evidence.

The label-positive median core-token Jaccard is **1.00 in the old benchmark versus 0.00 in known development**. No-overlap positives are **142/8,135 (1.75%) versus 127/200 (63.50%)**. This quantifies different retained wording; it does not prove why a classifier failed or imply every old positive was cosmetic.

![Class-specific core-token overlap distributions](figures/round4_training_domain_shift.png)

| sample           | class                |   pairs |   mean Jaccard |   median Jaccard | zero overlap   | same token set   |   empty-core pairs |
|:-----------------|:---------------------|--------:|---------------:|-----------------:|:---------------|:-----------------|-------------------:|
| old_benchmark    | 1: same-filer/source |    8135 |         0.8945 |                1 | 1.75%          | 82.53%           |                  2 |
| old_benchmark    | 0: distinct-filer    |   12469 |         0.1254 |                0 | 59.19%         | 1.51%            |                  4 |
| weak_development | 1: same-filer/source |     200 |         0.2055 |                0 | 63.50%         | 10.50%           |                  0 |
| weak_development | 0: distinct-filer    |     244 |         0.0544 |                0 | 81.56%         | 0.00%            |                  0 |

Both samples use the unchanged `matching.normalize_name`: uppercase, replace punctuation and `&`, remove its existing security/legal/jurisdiction noise terms, collapse spaces. Each name becomes a set of retained tokens. Jaccard is intersection size divided by union size; an empty union contributes zero evidence and is counted separately. Curves are empirical cumulative distributions within each label, with equal weight per pair. No model, feature matrix, predictions, vocabulary fitting or threshold selection is involved.

The entire requested old snapshot contains 20,604 pairs, including 13 diagnostic negatives excluded from every model fit; 20,591 were fit-eligible. The known development input contains 444 pairs. Pair creation differs:

| sample           | pair kind                  |   pairs |
|:-----------------|:---------------------------|--------:|
| old_benchmark    | positive                   |    8135 |
| old_benchmark    | random                     |    7500 |
| old_benchmark    | near_same_first_word       |    4956 |
| old_benchmark    | hard_same_ticker           |      13 |
| weak_development | same_cik_former_name       |     200 |
| weak_development | hash_random_distinct_filer |     200 |
| weak_development | near_first_core_token      |      44 |

Old positives were constructed from cross-source same-CIK names intended to be contemporaneous; that is not primary proof of synchronized or legally equivalent descriptions. New weak positives associate SEC current/former filer names. Negative near-name sampling also has a different share. These label and sampling differences prevent causal attribution from this single comparison. Pairs may share issuers, so row counts are not independent-company sample sizes.

The following are the first two existing label-positive pairs with Jaccard below one in each frozen row order. They demonstrate that old positives were not uniformly identical after normalization; they are illustrations, not representative samples or independently verified legal renames.

| dataset          | a                                                                                                                            | b                               |   label |   core_token_jaccard |
|:-----------------|:-----------------------------------------------------------------------------------------------------------------------------|:--------------------------------|--------:|---------------------:|
| old_benchmark    | AT&T Inc. Depositary Shares, each representing a 1/1,000th interest in a share of 5.000% Perpetual Preferred Stock, Series A | AT&T INC.                       |       1 |               0.4286 |
| old_benchmark    | Hancock Whitney Corporation 6.25% Subordinated Notes due 2060                                                                | HANCOCK WHITNEY CORP            |       1 |               0.4    |
| weak_development | Envision Healthcare Corp                                                                                                     | Emergency Medical Services CORP |       1 |               0      |
| weak_development | REUNITED HOLDINGS INC                                                                                                        | VICTORIA CREATIONS INC          |       1 |               0      |

The old illustrations retain preferred-share or debt-security wording. Such text can reduce overlap without a change of business name; the statistic does not distinguish this from a substantive rename.

Overlap one means the same retained token set, which can still hide substantive differences removed by the heuristic normalizer. Low overlap does not prove a legal rename or distinct ownership. This diagnosis was performed after the first test, accesses no fresh/private holdout, and supplies neither an independent accuracy result nor a new criterion for the fixed candidate. The candidate, model features and tuning remain unchanged.

Reproduce only this bounded comparison:

```text
python scripts/diagnose_round4_training_domain_shift.py
```

[Exact input hashes, class counts and formula](../data/validation/round4/training_domain_shift.json).
