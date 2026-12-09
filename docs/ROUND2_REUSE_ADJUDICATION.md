# Ticker reuse adjudication — 14 November 2026

This preserves the round-two investigation, including its unresolved GORO
contradiction. Later direct exchange evidence resolves the first-session
question in [the round-three adjudication](ROUND3_GORO_ADJUDICATION.md).

All 13 inspected `hard_same_ticker` rows resolve to eight corporate transactions, rather than 13 independent examples of unrelated ticker recycling. Primary documents establish that every old/new pair is a distinct predecessor/successor legal public issuer. Several preserve substantially the same operating business. A name model can therefore identify business similarity while giving the wrong answer to the narrower legal-issuer question.

**Role: post-hoc diagnostic only.** The existing out-of-fold outputs were inspected before this documentary review. These adjudications must not be used as training labels, tuning/threshold evidence, or an independent accuracy estimate. Reverse rows are duplicate transaction evidence. The packet freezes the inspected model-artifact hash; rebuilding the model does not turn these cases into an unseen benchmark.

## Legal and market clocks

The seven proposed corrections use the existing reference contract: corporate effectiveness at the end of the stated calendar day. This can identify a new legal issuer on a day when the old shares traded earlier. It does not assert that the new shares traded for that full day. Market dates below preserve prospective language; none is upgraded to an independently observed first session.

| Ticker | Old → new CIK | Verified legal date | Announced market date | Documentary conclusion |
| --- | --- | --- | --- | --- |
| CBAT | 1117171 → 2086841 | 2026-06-23 | 2026-06-25 | Nevada CBAK merged into a distinct Cayman survivor; the operating business continued. [Successor filing](https://www.sec.gov/Archives/edgar/data/2086841/000121390026071131/ea0295552-8k12b_cbak.htm); [predecessor filing](https://www.sec.gov/Archives/edgar/data/1117171/000121390026071130/ea0295553-8k_cbak.htm). |
| DMRC | 1438231 → 2119322 | 2026-05-15 | 2026-05-19 | Old Digimarc became a subsidiary of the new public parent and then converted to an LLC. [Successor filing](https://www.sec.gov/Archives/edgar/data/2119322/000143774926017527/desp20260512_8k12b.htm); [predecessor filing](https://www.sec.gov/Archives/edgar/data/1438231/000143774926017528/dmrc20260427c_8k.htm). |
| NVRI | 45876 → 2104052 | 2026-06-01 | 2026-06-02 | Old Enviri merged into Enviri LLC; a separately incorporated New Enviri was spun off before the Clean Earth sale. [Successor filing](https://www.sec.gov/Archives/edgar/data/2104052/000119312526251752/d258410d8k.htm); [predecessor filing](https://www.sec.gov/Archives/edgar/data/45876/000119312526251741/d129138d8k.htm). |
| XOM | 34088 → 2115436 | 2026-07-01 | 2026-07-02 | A distinct Texas parent succeeded the New Jersey registrant; shareholders received new-parent shares. [Successor filing](https://www.sec.gov/Archives/edgar/data/2115436/000119312526291990/d71068d8k12b.htm); [predecessor filing](https://www.sec.gov/Archives/edgar/data/34088/000119312526291986/d70995d8k.htm). |
| UROY | 1711570 → 2143673 | 2026-07-27 | 2026-07-28 | A newly formed Delaware parent combined Canadian URC and the acquired Sweetwater interests. [Successor filing](https://www.sec.gov/Archives/edgar/data/2143673/000149315226034947/form8-k12b.htm); [predecessor filing](https://www.sec.gov/Archives/edgar/data/1711570/000149315226034770/form6-k.htm). |
| XPRO | 1575828 → 2126198 | 2026-07-13 | 2026-07-14 | The Dutch registrant merged through Luxembourg into a distinct Cayman survivor. [Successor filing](https://www.sec.gov/Archives/edgar/data/2126198/000110465926083106/tm2620278d1_8k12b.htm); [predecessor filing](https://www.sec.gov/Archives/edgar/data/1575828/000110465926086299/tm2621153d3_s8pos.htm). |
| REAX | 1862461 → 2136387 | 2026-08-24 | 2026-08-25 | A new ultimate parent acquired both Real and REMAX; this is a business combination with a successor registrant. [Successor filing](https://www.sec.gov/Archives/edgar/data/2136387/000110465926100334/tm2623736d2_8k12b.htm); [predecessor filing](https://www.sec.gov/Archives/edgar/data/1862461/000110465926100333/tm2623609d5_6k.htm). |
| GORO | 1160791 → 1515964 | 2026-07-17 | Disputed; no automatic pin | Gold Resource survived the July 17 merger as a subsidiary of Goldgroup; the two registrants are distinct legal entities. [Successor filing](https://www.sec.gov/Archives/edgar/data/1515964/000110465926085075/tm2620533d1_8k12b.htm); [predecessor filing](https://www.sec.gov/Archives/edgar/data/1160791/000110465926084745/tm2620533d2_8k.htm). |

CBAT trading is only expected **on or about** June 25. DMRC separates the May 15 reorganization from its May 19 Nasdaq name/CUSIP change (25382K100). NVRI separates completion on June 1, the June 2 07:30 Eastern name change, and the announced June 2 regular-way session. UROY’s July 27 completed arrangement differs from earlier projected closing dates. XPRO’s predecessor-CIK July 23 amendment retrospectively confirms completion on July 13. REAX completed its arrangement/merger steps after market close August 24; the new-parent substitution was announced for August 25.

XOM supplies an especially clear security distinction: the NYSE notice identifies old CUSIP 30231G102 and new CUSIP 30233Q108. It confirms July 1 substitution, while the July 13 removal is administrative removal of the old security only. The notice was filed July 2. These are three separate date meanings. [NYSE notice](https://www.sec.gov/Archives/edgar/data/876661/000087666126000593/ruleprovisionnotice.htm).

## GORO remains a real source conflict

The July 17 merger and 0.3619 Goldgroup shares per former Gold Resource share are verified. The NYSE notice independently confirms suspension of old GORO on July 20 and administrative removal July 31; it does not establish when the new Goldgroup shares actually began trading. [NYSE notice](https://www.sec.gov/Archives/edgar/data/1143313/000114331326000042/ruleprovisionnotice.htm).

The new issuer’s succession filing, filed July 20, expressly says Goldgroup did not meet the initial NYSE American listing requirements and would not commence trading immediately after the merger as planned. Yet issuer releases dated July 20 and July 23 already display NYSE GORO. A formal notice signed August 13, filed August 20, retrospectively asserts that Goldgroup became dual-listed effective July 20. The packet retains all of these statements. [Succession filing](https://www.sec.gov/Archives/edgar/data/1515964/000110465926085075/tm2620533d1_8k12b.htm), [July 20 release](https://www.sec.gov/Archives/edgar/data/1515964/000110465926088122/tm2621587d1_ex99-1.htm), [July 23 release](https://www.sec.gov/Archives/edgar/data/1515964/000110465926088122/tm2621587d1_ex99-2.htm), [status notice](https://www.sec.gov/Archives/edgar/data/1515964/000110465926098876/goro-20260819xex99d2.htm).

At the inspected baseline, the identity release still assigned old CIK 1160791 through July 24 (possible end July 26) and new CIK 1515964 from July 27 (possible start July 25), both at confidence 1.0. Those snapshot boundaries remain unverified and conflicted with the primary timeline. A resolver response of `ok` is not documentary adjudication, and this review does not claim that the GORO runtime boundary has been fixed.

Consequently, there is no defensible full-calendar nonuse interval to add from this research. Neither a July 17 continuous ticker handoff nor a later-start gap should be manufactured from the corporate date, delayed snapshot, or contradictory releases. A dated exchange listing bulletin, correction of the disputed filing, or independently authenticated first-trading record is still needed. GORO is deliberately absent from the production proposal.

## Evidence packet and validation

The packet contains 24 primary documents (including filed covers, successor/predecessor filings, exchange notices and issuer releases) plus 16 SEC submissions snapshots: 2,244,943 cached bytes in total. Every raw source has a SHA-256 digest, local path, URL and acquisition date. Filing, report-header and document dates remain separate where available. Short normalized excerpts anchor the legal decisions. No raw source or release table was overwritten.

- `data/reference/proposals/2026-11-14_round2_reuse/adjudication_packet.json`: eight transaction records, 13 frozen diagnostic rows, 40 source records and explicit uncertainties.
- `data/reference/proposals/2026-11-14_round2_reuse/posthoc_case_rows.csv`: row-level documentary decisions, original model outputs and prohibited-training flags.
- `data/reference/proposals/2026-11-14_round2_reuse/verified_issuer_transitions_proposed.csv`: seven proposed corporate-date corrections, with exact old/new CIK SEC URLs accepted by the existing loader.
- `data/raw/continuation/2026-11-14-round2-reuse/`: cached primary files, text extractions and manifests.

Validation completed: `python scripts/validate_round2_reuse_adjudication.py` verified all 40 byte lengths and SHA-256 hashes, the eight source excerpts, case/row grouping, date separation, prohibited-training flags, GORO quarantine, and compatibility of all seven proposed rows with the production reference loader. `python -m pytest tests/test_round2_reuse_adjudication.py -q` passed (1 test). The structural regression does not require raw caches in a source-only checkout; the standalone validation additionally checks every cached byte.

## Safe integration

1. Review and merge only the seven exact ticker/CIK corporate-date rows into the canonical transition reference. Keep their explicit legal end-of-day date basis. The row proposal itself has no effect on the current release.
2. Rebuild issuer identities and run existing resolver/transition regression tests. Preserve an explanation that a corporate date is not automatically a first trading day.
3. Keep the adjudication packet and its row-level labels outside all ML training and threshold selection. Describe the cohort as eight inspected transaction groups, never a new independent test set.
4. Keep GORO out of transition pins and symbol-gap corrections until the primary listing contradiction is resolved. Retain the contrary evidence and the open question in the shared research record.
