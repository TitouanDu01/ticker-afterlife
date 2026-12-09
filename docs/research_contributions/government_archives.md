# Government archive research: pre-2004 identities

Research date: 12 November 2026. Public research/decision summary; no hidden reasoning transcript. No production data, credentials, accounts or external messages were changed. This contribution records 20 experiments in `government_archives.json`.

## Most useful findings

| Lead | What is actually verified | What remains unresolved |
|---|---|---|
| SEC Institutional Investor Study I-1 summary | The SEC's 22 July 1971 notice explicitly attests stock names, CUSIPs and ticker symbols in a stock-month file. Historical order reference: NN-371-208. | No modern downloadable machine file, actual codebook, row count or exact I-1 observation interval was retrieved. NARA's wider study period must not be assigned to this particular tape. |
| NARA Corporation Index System (CIN), NAID 634590 | Official field description includes CIK, current/former/cross-reference names, status and SEC reporting file number. | Actual file inventory/codebook not obtained; no ticker field attested in inspected schema. Old start-file dates are not annual snapshots. |
| Pre-EDGAR News Digests | Directly accessible SEC PDFs include dated names, SEC file numbers and selected exchange actions, with year indexes back to 1956. | OCR quality, index-link errors and incomplete event coverage; ticker often absent. |
| SEC file-number bridge | Merck's historical 1-3305 entry has a plausible documentary bridge to later issuer CIK 64978 / file 001-03305. | Identifier reuse, reorganizations, OCR mistakes and historical suffix notation must be tested before automated linking. |
| NARA ORS / PSS | Official descriptions attest historical issuer/security observations and relevant dates. | No actual ticker/CUSIP data dictionary verified; AAD access failed in this tool session. |

## 1. Genuine ticker-bearing government dataset: I-1 summary tape

[Official SEC announcement, 22 July 1971, PDF page 1](https://www.sec.gov/news/digest/1971/dig072271.pdf) describes the public Institutional Investor Study I-1 summary file. It identifies individual stocks by CUSIP, name and ticker, with transactions aggregated by stock-month and institution type. The release protected respondent identities.

The historical reference is **NN-371-208, I-1 Summary Tape**, on nine-track, 800 BPI IBM EBCDIC tape. The announcement's $60 copying price is from 1971 and must not be described as a current price or current access condition.

[NARA's official SEC electronic-records guide](https://www.archives.gov/research/electronic-records/sec.html) identifies the broader IIS series as [NAID 619529](https://catalog.archives.gov/id/619529). It reports 76 data files and study material from the 1960s. Unlike several other series, the guide does not provide an Online Access: Download label for IIS. This research did not obtain the actual I-1 machine file. A scanned report/questionnaire is not a substitute for the summary tape or its codebook.

**Next decisive experiment:** obtain the retained I-1 summary file or stock-identification table, its layout and its current digital-object inventory. Then decode the verified encoding, inspect actual dated records, and assess which observed stock universe it represents. Do not claim a free complete 1960s master until these tests succeed.

**Important counterevidence found on follow-up:** the official [NARA internal-disposal schedule N2-266-93-001](https://www.archives.gov/files/records-mgmt/rcs/schedules/independent-agencies/rg-0266/n2-266-93-001_sf115.pdf) describes a 1992 preservation/reappraisal exercise and disposal of selected IIS tapes for data errors, inadequate documentation, incompleteness or duplication. The worksheet includes I-1-related file labels and the original Final Master. It also says some material was extracted/preservation-copied or retained as another record copy. Therefore neither 'all I-1 data are lost' nor 'the 1971 tape is readily available' is justified. The retained readable copy and its valid codebook must be identified. This is an important logged setback, not a reason to conceal the lead.

## 2. CIN: strong issuer anchor, not an attested ticker master

The [NARA CIN description](https://www.archives.gov/research/electronic-records/sec.html) points to [NAID 634590](https://catalog.archives.gov/id/634590). The [official historical retention schedule](https://www.archives.gov/files/records-mgmt/rcs/schedules/independent-agencies/rg-0266/n1-266-94-001_sf115.pdf), PDF pages 4–5, describes CIK, issuer status, current/former/cross-reference names, reporting file number, SIC and administrative filing fields. The inspected field description does not list a ticker.

The old schedule discusses preservation of a December 1993 snapshot and disposal authority for earlier releases. It is superseded and **does not prove that earlier versions were actually destroyed**. It does show why a field beginning in the 1960s cannot be advertised as annual point-in-time files beginning then. Inspect the actual preserved releases.

Catalog retrieval returned a JavaScript shell; TinyFish returned `empty_content`. No machine-file URL or genuine CIN data dictionary was retrieved.

## 3. Access dead ends and their precise meaning

- The old NARA Catalog API v1 query failed. [Official NARA documentation](https://www.archives.gov/research/catalog/ngc-preview) says v1 retired in September 2023.
- [Current API setup](https://www.archives.gov/research/catalog/help/api-getting-started) requires an API key supplied by NARA engineers. No key was requested or obtained, and no access controls were bypassed.
- The [AAD ORS series page](https://aad.archives.gov/aad/series-description.jsp?s=625) returned HTTP 403 in this session. That does not establish global unavailability.
- The [bulk-download index](https://www.archives.gov/research/catalog/catalog-bulk-downloads) did not list a ready SEC/CIN/IIS package among inspected public packages. It is a selected index, not proof that no other package exists.
- A [309-page SEC-authored IIS report copy](https://www.sechistorical.org/collection/papers/1970/1971_0310_SECInstitutionalInvestor_20.pdf) initially yielded OCR text, but follow-up find requests returned 404. Its inspected material was questionnaire documentation, not verified I-1 summary tape rows.
- [Library of Congress guidance](https://guides.loc.gov/corporate-annual-reports) distinguishes digitized inventories from largely undigitized microfiche reports. A public index must not be counted as a free digital full-text archive.
- General RG 266 collection descriptions and shelf extent prove physical holdings, not a downloadable CSV.

## 4. Concrete pre-EDGAR documentary examples

### Exchange-specific delisting in 1970

[SEC News Digest, 10 August 1970, PDF page 3](https://www.sec.gov/news/digest/1970/dig081070.pdf) reports Release **34-8952**: **Health Industries, Inc.**, formerly **Kennebec Consolidated Mining Company**, could withdraw its common stock from the **Salt Lake Stock Exchange**, effective at the opening on **13 August 1970**.

This yields issuer name, former name, security class, exchange, publication date, effective date and release number. It supplies **no verified ticker**. It does not prove the company stopped OTC trading or disappeared.

### Candidate SEC file-number bridge: Merck

The [29 October 1969 Digest, PDF pages 3–4](https://www.sec.gov/news/digest/1969/dig102969.pdf) includes Merck & Co. in its recent 8-K table with historical file notation `1-3305-2`. A [2006 EDGAR filing index](https://www.sec.gov/Archives/edgar/data/64978/000120919106053951/0001209191-06-053951-index.htm) directly links Merck issuer **CIK 64978** with **file 001-03305**. A [2001 filing cover](https://www.sec.gov/Archives/edgar/data/64978/000095012301507511/y54197e8-k.htm) also prints `1-3305`.

This is a promising bridge requiring qualification. The old trailing `-2` notation must be interpreted from contemporary instructions; OCR must not strip arbitrary suffixes. File numbers, issuer CIKs and legal companies must not be assumed permanently one-to-one. The project currently omits file-number fields from `sec_issuers.parquet`; retaining per-filing file numbers with their dates and provenance could improve historical linkage.

## 5. Other official datasets, cautiously classified

| Series | Official scope | Safe project use |
|---|---|---|
| ORS, NAID 572696 | Insider transaction/holding reports, 1978–2001; issuer/security names and dates | Sparse attributed observations after dictionary/sample validation; no universe from absence |
| PSS, NAID 567822 | Form 144 proposed-sale records, 1972–2000, with gaps | Proposed-sale/name/exchange evidence, never executed trades or continuous listing claims |
| ROS, NAID 597825 | Offering registrations, 1970–1988 | Registration evidence; registration is not an exchange IPO or ticker lifetime |
| IVT, NAID 614738 | Investment-company registration records | Fund-name/registration context; distinguish funds and complexes from listed securities |
| EDGAR transfer, NAID 12082151 | Early electronic records, 1992–1996 | Potential gap-filling accession evidence after file inventory comparison; no demonstrated 1960s ticker coverage |

## 6. Research ideas worth testing

1. **Time-qualified SEC identifier bridge:** connect old Digest names/file numbers to CIN/EDGAR file numbers and CIKs, using explicit date compatibility and conflict checks rather than fuzzy name matching alone.
2. **Archival evidence graph:** distinguish issuer, security, exchange registration, file number, CUSIP, ticker occurrence and source document as separate nodes/claims. Preserve contradictory edges.
3. **Historical reconstruction benchmark:** manually verify a small set of old name changes, delistings and reorganization events with page-level evidence before scaling OCR.
4. **Coverage audit using official aggregates:** the 1970 SEC annual report distinguishes stock issues, issuers and exchange removals. Compare reconstructed event totals with those aggregates while respecting their counting units.
5. **Name-only event layer:** accept well-supported old events without inventing a ticker or forcing them into the identity resolver. Later sources can link them explicitly.

These are candidate advances, not claims of first-ever novelty or solved completeness.

## Highest-priority next actions

- Obtain the actual IIS I-1 summary file/codebook and CIN digital file inventory through a valid access route.
- Pilot 10–20 SEC Digest documents spanning decades, retaining document-internal dates, pages and exact field provenance.
- Preserve SEC per-filing file numbers during existing bulk-submissions parsing.
- Validate suffix semantics and temporal collisions before creating automatic CIK links.
- Keep all not-downloaded and not-verified statuses visible in the central journal.

