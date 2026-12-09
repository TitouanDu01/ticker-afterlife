# SEC FTD and FINRA acquisition continuation

Research date: 12 November 2026. These records summarize research questions, actions, evidence and decisions. Production release data were not changed.

## 1. Can the official SEC FTD archive now be downloaded directly from this runtime?

Status: **blocked**

Action: Sent one bounded HTTPS GET to the verified October 2026 first-half ZIP with the configured SEC User-Agent; recorded only non-secret status metadata.

Observed result: ConnectionError; no official archive bytes downloaded.

Sources:
- https://www.sec.gov/files/data/fails-deliver-data/cnsfails202610a.zip

Evidence:
- data/raw/continuation/direct_attempts.json

Next step: Retry only when the network environment changes, or import a user-obtained official ZIP. Do not describe DNS failure as source nonexistence.

## 2. Can legacy FINRA effective dates be refreshed with one bounded direct request?

Status: **blocked**

Action: Sent one small POST requesting five records for 2026-11-10.

Observed result: ConnectionError; no live FINRA rows downloaded. Browser retrieval of API data/metadata also failed.

Sources:
- https://api.finra.org/data/group/otcMarket/name/otcDailyList
- https://api.finra.org/metadata/group/otcMarket/name/otcDailyList

Evidence:
- data/raw/continuation/direct_attempts.json

Next step: Treat the existing 34,430 announcement-only records as unconfirmed until effective dates are successfully reacquired.

## 3. Does FINRA's Public dataset designation mean anonymous API access?

Status: **verified**

Action: Compared official OTC Daily List dataset section with official API credential and OAuth documentation.

Observed result: The dataset lists Public/Firm/Organization API credential types, while the documentation states that API requests require a credential. Public is a credential tier; anonymous access must not be promised from that label. No authentication failure was observed locally because requests failed at connection level.

Sources:
- https://developer.finra.org/docs

Evidence:
- Official sections OTC Daily List (around line 2180), Creating an API Credential (around line 346), Authorization (around line 512).

Next step: Qualify no-key claims in project documentation. Keep official web/text archive availability distinct from supported API authentication; do not create accounts or accept terms automatically.

## 4. Can gaming-wall-street/cns-fails-sec supply a freely downloadable raw-data mirror?

Status: **rejected**

Action: Inspected repository tree and maintainer README/notebook.

Observed result: The repository provides downloader/sanitizer notebooks, not a committed full raw-data corpus. Its documented embedded-pipe description defects provide a concrete parser-quality lead. A broad mirror download was not available from its root tree.

Sources:
- https://github.com/gaming-wall-street/cns-fails-sec
- https://github.com/gaming-wall-street/cns-fails-sec/blob/main/README.md
- https://raw.githubusercontent.com/gaming-wall-street/cns-fails-sec/main/download-and-sanitize-cnsfails.ipynb

Evidence:
- Public README documents literal pipes in historical descriptions including BAM| ENTMT INC; no punctuation correction has been assumed in this project.

Next step: Use the defect pattern to improve parsing; do not claim that downloader code is an independently curated historical security master.

## 5. Can an approved text-fetch tool transfer exact binary/text bytes without relying on whitespace-normalized extraction?

Status: **verified**

Action: Fetched GitHub's documented blob API JSON through TinyFish; decoded the base64 payload offline and verified the Git blob SHA-1 framing.

Observed result: Downloaded an exact 3,686,910-byte SEC-attributed TXT fixture and matching 1,306,890-byte ZIP fixture from a pinned dinghino/stocks-historical-data commit. Exact mirror bytes verified; official SEC authenticity remains unverified.

Sources:
- https://api.github.com/repos/dinghino/stocks-historical-data/git/trees/master?recursive=1
- https://api.github.com/repos/dinghino/stocks-historical-data/git/blobs/d39de836370a2511d2b682c602637e907d29a05f
- https://api.github.com/repos/dinghino/stocks-historical-data/git/blobs/24b813a8edf07d3bc51d160a95842c859640b519

Evidence:
- data/raw/continuation/ftd_fixture_manifest.json
- data/raw/continuation/ftd_zip_fixture_manifest.json

Next step: Reuse this exact-byte transport only for public, attributed, bounded files; verify hashes and content semantics before ingestion.

## 6. Does a mirror fixture's April 2021 filename prove it contains April observations?

Status: **rejected**

Action: Inspected both ZIP member names and parsed settlement dates, and compared TXT versus ZIP payloads after newline normalization.

Observed result: Rejected the filename-based inference: cnsfails202104a.zip contains cnsfails202103a.txt; 58,538 valid observations cover 2021-03-01 through 2021-03-12 and 11,975 symbols, with two rejected rows. TXT and ZIP member match after CRLF normalization. The archive-period guard rejects an April claim. No production import.

Sources:
- https://github.com/dinghino/stocks-historical-data/blob/2554e1896b7446c2165fcefdc0c06e0584f57ea1/tests/mocks/source/cnsfails202104a.zip
- https://github.com/dinghino/stocks-historical-data/blob/2554e1896b7446c2165fcefdc0c06e0584f57ea1/tests/mocks/expected/cnsfails202104a.txt

Evidence:
- data/raw/continuation/ftd_fixture_validation.json
- data/raw/continuation/cnsfails202104a_mirror_fixture.zip
- data/raw/continuation/cnsfails202104a_mirror_fixture.txt

Next step: Keep this sample as a quarantine/canary fixture; do not attribute the repository's outer-label error to SEC without independent source verification.

## 7. Could valid FTD identity observations be lost because descriptions contain literal pipes?

Status: **verified**

Action: Added conservative recovery using the first four structural fields and final numeric/missing price, retaining the interior raw pipe text; ambiguous extra fields remain rejected.

Observed result: Implemented row-level parse_quality and recovered-description counts; no guessed exclamation marks or corrected company names. Added regression tests.

Sources:
- https://github.com/gaming-wall-street/cns-fails-sec/blob/main/README.md

Evidence:
- src/ticker_afterlife/sources/ftd.py
- scripts/backfill_ftd.py
- tests/test_ftd.py

Next step: Track recovered rows separately when real archives are collected and manually review rare formats. Keep original archive bytes.

## 8. Do date checks recognize the actual legacy SEC quarterly archive spelling?

Status: **verified**

Action: Compared the maintainer's source paths and official archive index with archive_period regex; added optional underscore recognition.

Observed result: Fixed cnsp_sec_fails_2004q1.zip and legacy monthly underscore names so out-of-period rows cannot bypass date validation. Ten FTD tests pass after all changes.

Sources:
- https://www.sec.gov/data-research/sec-markets-data/fails-deliver-data
- https://raw.githubusercontent.com/gaming-wall-street/cns-fails-sec/main/download-and-sanitize-cnsfails.ipynb

Evidence:
- src/ticker_afterlife/sources/ftd.py
- tests/test_ftd.py

Next step: Use actual index-discovered archive URLs; do not construct all historical paths from one prefix.

## 9. Is there a currently available attributed bulk FTD mirror beyond small GitHub fixtures?

Status: **open**

Action: Verified XOOMAR's Hugging Face dataset card and fetched repository tree metadata; attempted only the first 100 dataset-server rows.

Observed result: Metadata confirms a 1,492,753,771-byte CSV and an SEC-origin/public-domain attribution claim. Card coverage is 2010-01-04 to 2026-10-14. The bounded 100-row API returned HTTP 502, so no row sample or bulk data was collected. Metadata does not prove completeness or primary authenticity.

Sources:
- https://huggingface.co/datasets/XOOMAR/sec-fails-to-deliver/blob/main/README.md
- https://huggingface.co/api/datasets/XOOMAR/sec-fails-to-deliver/tree/main
- https://datasets-server.huggingface.co/rows?dataset=XOOMAR%2Fsec-fails-to-deliver&config=default&split=train&offset=0&length=100

Evidence:
- data/raw/continuation/hf_ftd_metadata.json

Next step: Investigate supported chunked/Parquet access and validate a bounded sample against official raw archives before any bulk merge. Do not download 1.49GB merely to claim more data.

## 10. Does datamule provide a usable older 2004+ FTD mirror?

Status: **open**

Action: Found the publisher's older PyPI documentation advertising a 1.3GB FTD dataset since 2004 and inspected its current public repository.

Observed result: Promising older bulk-data claim, but no current exact downloadable dataset URL/hash or bounded row sample verified in this task. Not counted as acquired data.

Sources:
- https://pypi.org/project/datamule/0.339/
- https://github.com/john-friedman/datamule-python

Evidence:
- Older maintainer package documentation says download_dataset(dataset='ftd') and warns bulk datasets may become stale.

Next step: Locate current maintainer dataset manifest and licensing/provenance, then inspect a small file; avoid assuming a two-year-old package description is an available current dataset.

## New research ideas

- Build a canary suite from real mirror defects: filename/month mismatch, newline-only transformations, literal delimiter descriptions and incomplete API responses. A source is usable only if it passes semantic checks as well as hash checks.
- Keep an exact-byte transport manifest separate from source-authenticity claims. A Git blob hash proves which mirror file was retrieved; it does not prove the mirror matches the original SEC file.
- Compare mirror versions against official archives and record changes rather than silently replacing history.
- Explore bounded Hugging Face/Parquet metadata queries to obtain historical ticker/CUSIP discovery facts without loading 1.49GB into memory; this remains an unimplemented idea.

## Actual acquisition totals

- One TXT fixture: 3,686,910 bytes, exact Git blob SHA-1 verified.
- One ZIP fixture: 1,306,890 bytes, exact Git blob SHA-1 verified; its member has 3,628,369 bytes.
- TXT and ZIP member agree after newline normalization; therefore these are two encodings of the same observations, not two independent datasets.
- 58,538 valid QA observations, 11,975 distinct symbols, 2021-03-01 to 2021-03-12; two rejected lines.
- Zero new primary SEC/FINRA live rows and zero production imports.

## Implementation validation

`python -m pytest -q tests/test_ftd.py`: 10 passed. `python -m compileall -q src/ticker_afterlife/sources/ftd.py scripts/backfill_ftd.py`: passed.

