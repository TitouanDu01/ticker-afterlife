# GORO: the successor first session is now adjudicated

Research date: 14 November 2026. Scope: Q023, the Gold Resource → Goldgroup transition. This is a post-hoc documentary diagnosis of an already inspected case. It is excluded from ML training, tuning and independent holdout claims.

## Result and direct evidence

**Goldgroup Mining Inc. began its NYSE American GORO listing/trading session on 20 July 2026.** The exchange's own dated corporate-action records explicitly distinguish the two issuers:

| Action date | Timing status | Action | Issuer | Exchange event ID |
|---|---|---|---|---|
| 2026-07-20 | Effective before the Open | New Listing | Goldgroup Mining Inc. | `60a2f58c-f96d-4074-bee1-2c5539b35c89` |
| 2026-07-20 | Effective before the Open | Suspend | Gold Resource Corporation | `c7efe0f0-fe13-41cf-9839-1b240ca5d3d6` |

[Official NYSE corporate-action response](https://www.nyse.com/api/nyseservice/v1/corpax/?action_date__gte=2026-07-17&action_date__lte=2026-07-22&page=1&page_size=100). Both records carry `updated_at=2026-07-17T16:55:44.826871-04:00`; that is a source-update clock, not a verified first-publication time.

The actual NYSE American execution file independently records GORO trading on July 20: **572,162 venue shares**, including a short-volume field of 114,360 and a short-exempt field of 60,675. The short field includes relevant short-exempt executions; these are not additive independent totals. Market `A` means NYSE American and total volume means all order executions on that venue. This is execution-day evidence, separate from the project's FTD settlement-day observations. [Official execution file](https://ftp.nyse.com/ShortData/Amexshvol/Amexshvol2026/Amexshvol202607/Amexshvol20260720.txt), [official field specification](https://www.nyse.com/publicdocs/nyse/data/Daily_Short_Volume_Client_Spec_v1.4.pdf).

The volume file has no company name, CIK or CUSIP. Attribution therefore comes from the **named exchange event pair**, reinforced by the signed July 17 NYSE American certificate filed under **Goldgroup CIK 1515964** and Goldgroup's Form 8-A registering its common shares on NYSE American. The certificate approves listing/registration; it is not itself a first-trade record. The combination establishes the July 20 first session without turning registration into trading or a symbol-only row into an independent issuer identifier. [Exchange certificate](https://www.sec.gov/Archives/edgar/data/1515964/000114331326000040/GORO.pdf), [issuer Form 8-A](https://www.sec.gov/Archives/edgar/data/1515964/000110465926084673/tm2620533d9_8a12b.htm). Exact first-print time remains unknown.

## The contradictory filing is preserved

The succession filing, filed July 20 and accepted at the displayed time 16:15:59, says Goldgroup did not meet initial listing requirements and would not list immediately. That statement is contradicted by the exchange's signed July 17 approval, its named July 20 effective new-listing record and actual July 20 execution evidence. The original filing is retained unchanged, along with contemporaneous releases and the later August 13 status notice (filed August 20) asserting listing effective July 20. No explanation or issuer correction of the erroneous paragraph was found in this bounded review. [Contrary succession filing](https://www.sec.gov/Archives/edgar/data/1515964/000110465926085075/tm2620533d1_8k12b.htm), [later status notice](https://www.sec.gov/Archives/edgar/data/1515964/000110465926098876/goro-20260819xex99d2.htm).

This resolves the first-session question that remained open in round2. It does not claim that the reason for the filing error is known. The existing high-confidence snapshot handoff on July 27 was not the answer.

## Separate clocks and security identities

| Date | Meaning and supported fact |
|---|---|
| June 30 | Old Gold Resource common-stock CUSIP 38068T105 in a delayed beneficial-ownership filing made July 28; not a July 28 trading observation |
| July 10 | Goldgroup completed its 1-for-4 share consolidation; post-consolidation common-share CUSIP 38141A602 / ISIN CA38141A6025 |
| July 16 | Bounded old-GORO execution session: NYSE American volume 7,145,270 |
| July 17 | Old-GORO execution session: NYSE American volume 13,149,746; exchange separately certified Goldgroup listing/registration |
| July 17 after market close | Merger effective; each old Gold Resource share converted to 0.3619 Goldgroup shares; Gold Resource survived as a subsidiary |
| July 20 before the open | Named old-issuer suspension and new Goldgroup listing; first successor session independently corroborated by venue executions |
| July 21 | Bounded successor execution session: NYSE American volume 396,350 |
| July 31 opening of business | Administrative removal of old Gold Resource securities; not an extension of their trading |

The old CUSIP is explicitly class-mapped as of June 30, while the new CUSIP comes from the completed July 10 consolidation disclosure. Their delayed filing dates remain separate. [Old class disclosure](https://www.sec.gov/Archives/edgar/data/1160791/000201238326002510/primary_doc.xml), [consolidation release](https://www.sec.gov/Archives/edgar/data/1515964/000110465926085075/tm2620533d1_ex99-93.htm), [completed material-change report](https://www.sec.gov/Archives/edgar/data/1515964/000110465926085075/tm2620533d1_ex99-94.htm). The merger, exchange ratio, suspension and administrative-removal distinctions are independently documented by the exchange Form 25 and old issuer filing. [Exchange Form 25](https://www.sec.gov/Archives/edgar/data/1143313/000114331326000042/ruleprovisionnotice.htm), [old issuer filing](https://www.sec.gov/Archives/edgar/data/1160791/000110465926084745/tm2620533d2_8k.htm).

No execution-level CUSIP matching is claimed. The proposed security reference retains dated class-level CUSIPs in its local-line metadata, while the two daily episode CUSIP fields remain blank. The July 17 after-close event uses `security_conversion`, not an assertion that Gold Resource was dissolved or its shares were explicitly described as cancelled.

## Staged implementation, with no clock overloading

`verified_issuer_transitions_proposed.csv` proposes **July 17** under the existing `corporate_effective_date_end_of_day_not_trading_start` contract. This corrects the legal-issuer boundary; it must not be described as a July 17 successor trading start.

`security_lifecycle_round3.json` preserves all original facts and adds two local share lines, five clock-specific events and two single-session episodes. The proposed totals are 20 events, 11 episodes and7 local lines. July 17 is conservatively a conversion/registration transition day, July 20 a suspension/trading-start transition day, and July 16/July 21 are bounded old/new documented sessions. July 18–19 and dates outside these reviewed security episodes remain unknown. No weekend nonuse interval, global ticker gap, indefinite current episode or future ticker retirement is invented.

Execution dates, the API's update timestamp and retrieval dates are not promoted to publication dates. Publication remains unknown for the new API and daily execution sources. SEC filing dates are used only where verified in metadata. Accordingly, a historical-availability query cannot use those unknown-publication execution facts merely because their effective dates are old.

## Acquisition and reproducibility

The packet links 27 hash-verified source files: 19 newly acquired files totaling 1,903,865 bytes, plus 8 retained round2 files. This includes filing metadata, format documentation and technical endpoint provenance; these are not 27 independent confirmations. The complete succession filing index lists 398 documents including 94 EX-99 entries; this review inspected the index and selectively acquired the relevant consolidation exhibits rather than claiming every attachment was read.

The public endpoint was discovered from the live NYSE corporate-action page and its published browser component. Its date-filtered response returns 24 rows, but only 23 have dates in the requested window; an undated MYND row is retained as a source anomaly and excluded from this case. Only the two explicitly dated named GORO events adjudicate the handoff. The Canadian July 22 symbol-change lead is a separate venue clock and is not used to date the U.S. first session.

Reproduce the offline check with `python scripts/validate_round3_goro.py`. It validates all 27 source sizes/hashes, the two named exchange actions, four execution rows, the legal CSV loader contract, preservation of original security facts and expected retrospective/availability API answers. The staged packet and full security proposal passed this validation. Canonical references and release tables are integrated separately by the root task.

Artifacts are in `data/reference/proposals/2026-11-14_round3_goro/`; raw sources and technical provenance are in `data/raw/continuation/2026-11-14-round3-goro/`. The earlier unresolved conclusion remains in the journal as the record of what was known before these new primary sources were obtained.
