# Research journal

Generated from `docs/research_log.jsonl`. Append corrections instead of rewriting old entries.

This records public research questions, experiments, evidence, decisions and next steps. Retrospective entries are reconstructed from saved reports, not verbatim or precisely timed transcripts. Hash links detect accidental edits; they do not verify the truth of source claims.

## Research index

| Entry | Date | Status | Question |
|---|---|---|---|
| R000001 | 2026-11-12 | verified | What is the project actually trying to reconstruct? |
| R000002 | 2026-11-12 | corrected | Did the starting reports accurately describe the current dataset? |
| R000003 | 2026-11-12 | verified | Can passing unit tests conceal substantial real-data inconsistencies? |
| R000004 | 2026-11-12 | implemented | Are name-filled CIKs reflected in issuer IDs and ticker summaries? |
| R000005 | 2026-11-12 | implemented | Do event handlers close the correct historical periods? |
| R000006 | 2026-11-12 | corrected | Can vendor price history start/end dates be used as listing and delisting dates? |
| R000007 | 2026-11-12 | corrected | Are FINRA calendarDay and effective date interchangeable? |
| R000008 | 2026-11-12 | implemented | Do multiple mirrored files represent independent confirmations? |
| R000009 | 2026-11-12 | implemented | Does the API handle ambiguity and updated release files consistently? |
| R000010 | 2026-11-12 | corrected | Was the original name-model cross-validation free of identity leakage? |
| R000011 | 2026-11-12 | open | Did the leakage fix leave another evaluation problem? |
| R000012 | 2026-11-12 | verified | Is there a new freely downloadable delisted-symbol inventory? |
| R000013 | 2026-11-12 | verified | Does a vendor-delisted flag necessarily contradict a current symbol? |
| R000014 | 2026-11-12 | blocked | Can this environment download all public URLs directly? |
| R000015 | 2026-11-12 | corrected | Does a new free Massive key reproduce the entire cached 2003+ reference history? |
| R000016 | 2026-11-12 | partial | Could Alpha Vantage supply active and delisted listings? |
| R000017 | 2026-11-12 | partial | Can SEC fails-to-deliver files add ticker/name/CUSIP evidence? |
| R000018 | 2026-11-12 | rejected | Should another delisted-equity repository be merged into the build? |
| R000019 | 2026-11-12 | rejected | Does a repository advertising 36,000 delisted symbols provide that dataset freely? |
| R000020 | 2026-11-12 | rejected | Are 1970s-1990s symbols in the Berkeley Options Database equity tickers? |
| R000021 | 2026-11-12 | corrected | Can repeated FRASER OCR text be treated as company listings? |
| R000022 | 2026-11-12 | failed | Will the first full-archive implementation fit in available memory? |
| R000023 | 2026-11-12 | corrected | Is ticker normalization idempotent? |
| R000024 | 2026-11-12 | verified | What did the first complete rebuilt release actually contain? |
| R000025 | 2026-11-12 | verified | Do 18 passing gold cases establish database accuracy? |
| R000026 | 2026-11-12 | corrected | Can first and last EDGAR filings define legal CIK lifetime? |
| R000027 | 2026-11-12 | implemented | Should seven cached 2017-2018 SEC snapshots be restored as authoritative history? |
| R000028 | 2026-11-12 | implemented | Can project progress be narrated without inventing a neat success story? |
| R000029 | 2026-11-12 | verified | Do US government archives hold pre-EDGAR electronic issuer/security records? |
| R000030 | 2026-11-12 | verified | Does the Corporation Index System provide ticker history? |
| R000031 | 2026-11-12 | verified | Do CIN start-file dates imply continuous annual snapshots since the1960s? |
| R000032 | 2026-11-12 | blocked | Can CIN machine files and codebooks be downloaded immediately from the catalog? |
| R000033 | 2026-11-12 | blocked | Can the legacy NARA Catalog API retrieve those assets without setup? |
| R000034 | 2026-11-12 | verified | Can ORS insider-transaction records supply old issuer observations? |
| R000035 | 2026-11-12 | blocked | Can AAD's ORS search provide a live sample without the catalog API? |
| R000036 | 2026-11-12 | verified | Can Proposed Sale of Securities records establish old market participation? |
| R000037 | 2026-11-12 | verified | Does a genuine government dataset explicitly identify stocks by ticker before1970? |
| R000038 | 2026-11-12 | open | Is the I-1 summary tape already a verified freely downloadable bulk file today? |
| R000039 | 2026-11-12 | blocked | Can the scanned Institutional Investor Study report substitute for the tape? |
| R000040 | 2026-11-12 | verified | Do pre-EDGAR SEC News Digests contain useful dated evidence? |
| R000041 | 2026-11-12 | verified | Can the project verify an actual1970 exchange delisting rather than merely infer an end date? |
| R000042 | 2026-11-12 | verified | Can old SEC file numbers bridge issuer names to modern CIKs? |
| R000043 | 2026-11-12 | rejected | Can SEC annual reports act as a free complete old ticker master? |
| R000044 | 2026-11-12 | verified | Does Library of Congress digitization provide all older SEC filings as free PDFs? |
| R000045 | 2026-11-12 | open | Can the old RG266 guide be treated as a downloadable stock database? |
| R000046 | 2026-11-12 | rejected | Does NARA's bulk-download page already expose SEC/CIN/IIS packages? |
| R000047 | 2026-11-12 | open | Could the pre-modern EDGAR transfer help recover early electronic filings? |
| R000048 | 2026-11-12 | verified | Does the 1971 public I-1 ticker-bearing release establish that readable machine data survives today? |
| R000049 | 2026-11-12 | blocked | Can the official SEC FTD archive now be downloaded directly from this runtime? |
| R000050 | 2026-11-12 | blocked | Can legacy FINRA effective dates be refreshed with one bounded direct request? |
| R000051 | 2026-11-12 | verified | Does FINRA's Public dataset designation mean anonymous API access? |
| R000052 | 2026-11-12 | rejected | Can gaming-wall-street/cns-fails-sec supply a freely downloadable raw-data mirror? |
| R000053 | 2026-11-12 | verified | Can an approved text-fetch tool transfer exact binary/text bytes without relying on whitespace-normalized extraction? |
| R000054 | 2026-11-12 | rejected | Does a mirror fixture's April 2021 filename prove it contains April observations? |
| R000055 | 2026-11-12 | verified | Could valid FTD identity observations be lost because descriptions contain literal pipes? |
| R000056 | 2026-11-12 | verified | Do date checks recognize the actual legacy SEC quarterly archive spelling? |
| R000057 | 2026-11-12 | open | Is there a currently available attributed bulk FTD mirror beyond small GitHub fixtures? |
| R000058 | 2026-11-12 | open | Does datamule provide a usable older 2004+ FTD mirror? |
| R000059 | 2026-11-12 | verified | Did removing issuer leakage also remove evaluation bias? |
| R000060 | 2026-11-12 | verified | Can every labeled pair be evaluated while both endpoint issuers remain unseen during training? |
| R000061 | 2026-11-12 | verified | Could padded or numeric CIK spellings silently defeat issuer separation? |
| R000062 | 2026-11-12 | verified | Does complete scoring establish production precision or prove correct ticker histories? |
| R000063 | 2026-11-12 | rejected | Can temporal entity resolution or cold-start pairwise validation be presented as a new algorithm? |
| R000064 | 2026-11-12 | open | Would measuring damage from naive ticker joins make the project more useful than another name-matching score? |
| R000065 | 2026-11-12 | open | Could a two-clock benchmark distinguish historical truth from what was knowable at the time? |
| R000066 | 2026-11-12 | open | Should future validation hold out corporate families as well as filer CIKs? |
| R000067 | 2026-11-12 | verified | Does the CSI stock master contain accessible retired-symbol metadata, despite a premium delisted-price service? |
| R000068 | 2026-11-12 | verified | Can the complete public NYSE, Nasdaq+OTC and AMEX metadata rosters be collected without a paid account? |
| R000069 | 2026-11-12 | rejected | Can CSI StartDate and EndDate be interpreted as dates when the attached ticker belonged to the attached company? |
| R000070 | 2026-11-12 | verified | Are valid ISO date strings necessarily historically plausible? |
| R000071 | 2026-11-12 | verified | Can vendor-local IDs help preserve ticker reuse without pretending they are CIKs or globally permanent security identifiers? |
| R000072 | 2026-11-12 | verified | How much safe inventory evidence does this source add, and which rows require review? |
| R000073 | 2026-11-12 | open | Does public metadata access establish permission to redistribute the complete vendor roster? |
| R000074 | 2026-11-12 | corrected | Can a governmental archived mapping still assign the wrong issuer? |
| R000075 | 2026-11-12 | implemented | Can quarantining a source in the identity build leave contamination elsewhere? |
| R000076 | 2026-11-12 | implemented | Can verified corporate facts replace synthetic filing-window boundaries for specific CIK pairs? |
| R000077 | 2026-11-12 | corrected | Does a synthetic transition affect only the inferred predecessor span? |
| R000078 | 2026-11-12 | implemented | Should a unique but zero-confidence candidate be returned as ordinary ok? |
| R000079 | 2026-11-12 | verified | Did the new collection add genuinely new symbols or mostly overlapping records? |
| R000080 | 2026-11-12 | implemented | Can an options-operational document supply valid stock-symbol evidence? |
| R000081 | 2026-11-12 | verified | Does the complete real name-model evaluation preserve the supplied class prevalence? |
| R000082 | 2026-11-12 | open | Does good aggregate F1 settle the difficult reused-ticker problem? |
| R000083 | 2026-11-12 | open | Do the 18 broad name-regex smoke cases validate historical share classes? |
| R000084 | 2026-11-12 | verified | What did the continued release validate, and what warnings remain? |
| R000085 | 2026-11-12 | implemented | How will a later Claude session preserve the same project history? |
| R000086 | 2026-11-12 | planned | Which proposed advances are supported, and which are only ideas? |
| R000087 | 2026-11-12 | verified | Can primary exchange documentation prove ticker continuity differs from security continuity within the same issuer? |
| R000088 | 2026-11-12 | verified | Is the Quotelinks delisting CSV actually retrievable despite the generic web tool rejecting its content type? |
| R000089 | 2026-11-12 | verified | Can the secondary CSV be treated as exact last-trading-day ground truth? |
| R000090 | 2026-11-12 | verified | Do other primary notices corroborate the CSV, and can primary adjudications remain held out? |
| R000091 | 2026-11-12 | verified | Does withholding a source automatically make its evaluation independent and representative? |
| R000092 | 2026-11-12 | corrected | Can an archived government ticker directory be treated as authoritative point-in-time issuer truth? |
| R000093 | 2026-11-12 | implemented | Did flagging only one side of a filing-history split protect Disney's reconstructed ownership date? |
| R000094 | 2026-11-12 | implemented | Can documented issuer transitions be corrected without globally guessing links between similar names? |
| R000095 | 2026-11-12 | rejected | Should a verified corporate transition automatically fill GOOGL's unobserved 2015-2017 interval? |
| R000096 | 2026-11-12 | verified | Do 200 vendor-delisted/current-identity overlaps prove contradictory data? |
| R000097 | 2026-11-12 | open | Does a continuing CIK imply a continuing security through bankruptcy? |
| R000098 | 2026-11-12 | implemented | Can OCC memos supply equity transitions without importing option roots? |
| R000099 | 2026-11-12 | verified | Can the option-heading date substitute for the underlying stock date, and are there other operational date sources? |
| R000100 | 2026-11-14 | implemented | Do scalar resolution and dataset auditing preserve the same uncertainty for undated last-ticker evidence? |
| R000101 | 2026-11-14 | verified | Does an exact candidate currently overlap another issuer's possible-date window in the released table, requiring a broader change to scalar resolution? |
| R000102 | 2026-11-14 | implemented | Do public resolution dictionaries serialize open-ended and uncertain periods as strict JSON? |
| R000103 | 2026-11-14 | implemented | Which sources add attributed periods and unresolved identifier leads rather than duplicating headline counts? |
| R000104 | 2026-11-14 | implemented | Can an installed wheel resolve a user-supplied database outside the editable checkout without creating data in installation directories? |
| R000105 | 2026-11-14 | verified | Can official SEC FTD archives now be retrieved as attributed sparse evidence? |
| R000106 | 2026-11-14 | corrected | Must an official second-half FTD file start on calendar day 16? |
| R000107 | 2026-11-14 | verified | Does the official 2004Q1 archive disagree with a calendar-quarter envelope after independent raw inspection? |
| R000108 | 2026-11-14 | verified | Can FTD CUSIP observations pin ticker switches or share cancellation dates? |
| R000109 | 2026-11-14 | partial | Can the 1.49GB SEC-attributed Hugging Face mirror be inspected with a bounded request? |
| R000110 | 2026-11-14 | verified | Can ticker/CIK continuity conceal a canceled security or a different share class? |
| R000111 | 2026-11-14 | implemented | Can a bounded security layer answer questions an issuer-only resolver cannot without fabricating a complete security master? |
| R000112 | 2026-11-14 | implemented | Can a batch audit flag same-ticker security changes while preserving settlement-date observations and original data? |
| R000113 | 2026-11-14 | verified | Did an inaccessible November 11 daily index leave later SEC Form 25/15 events permanently missing? |
| R000114 | 2026-11-14 | implemented | Does allowing abstention make difficult ticker-reuse matching reliable? |
| R000115 | 2026-11-14 | corrected | Are newly collected symbols being confused with stale-export corrections or new companies? |
| R000116 | 2026-11-14 | verified | Which academic foundations are documented, and which full papers were actually acquired? |
| R000117 | 2026-11-14 | verified | Does a same-CIK join still mix different documented share classes? |
| R000118 | 2026-11-14 | implemented | Can wheel users restore the released security data and call the public security APIs without a source checkout? |
| R000119 | 2026-11-14 | verified | Do the exported abstention diagnostics and security figure values match their stated weak-label and settlement semantics? |
| R000120 | 2026-11-14 | verified | Did the complete reconstruction, current exports, actual APIs and package agree after integration? |
| R000121 | 2026-11-14 | verified | Do the 13 hard same-ticker ML cases represent unrelated ticker reuse, legal continuity or corporate successors, and can their boundaries be corrected from primary sources? |
| R000122 | 2026-11-14 | implemented | Will an optional issuer-scoped symbol-gap exclusion table independently prevent exact identity spans and possible boundary windows from crossing a documented nonuse interval? |
| R000123 | 2026-11-14 | implemented | Can genuinely additional pre-EDGAR and 1990s ticker documents expand discovery without fabricating identity lifetimes? |
| R000124 | 2026-11-14 | corrected | Does whitespace parsing invent bare ticker claims from printed class and warrant suffixes? |
| R000125 | 2026-11-14 | partial | Can all historical NASD notices be considered collected after first-page discovery and intermittent host errors? |
| R000126 | 2026-11-14 | rejected | Are NASD FIPS symbol-change notices usable as historical equity identity evidence? |
| R000127 | 2026-11-14 | verified | Does retaining original numeric, legal-form, class and suffix information improve issuer-disjoint name matching without memorizing issuer identifiers? |
| R000128 | 2026-11-14 | verified | Does legacy name normalization hide useful original digit information, and are form/class disagreements equivalent to identity labels? |
| R000129 | 2026-11-14 | verified | How does the predeclared representation behave on the original 13 uncertain same-ticker cases without using them for training or tuning? |
| R000130 | 2026-11-14 | implemented | Can the improved portable model be shared reproducibly while retaining the original resolver and saved-model compatibility? |
| R000131 | 2026-11-14 | implemented | Can report readers distinguish the improved paired research model from the original benchmark and its different training rule? |
| R000132 | 2026-11-14 | verified | Could malformed portable models or stale experiment caches silently produce plausible-looking predictions or reports? |
| R000133 | 2026-11-14 | corrected | Does the new issuer-scoped symbol-gap integration preserve query bounds under splitting, empty frames, multiple gaps, repeated application and earlier reconstruction cutoffs? |
| R000134 | 2026-11-14 | verified | Does frozen historical integration preserve every accepted source claim and reproduce novelty against the integrator's saved baseline? |
| R000135 | 2026-11-14 | implemented | Can documented issuer-scoped ticker non-use prevent the core resolver from falsely bridging a surviving issuer through a ticker change? |
| R000136 | 2026-11-14 | verified | Can another reviewer rerun the exact deterministic 300-case multi-gap interval probe on the final implementation? |
| R000137 | 2026-11-14 | verified | Do the deeply reviewed historical documents, legal handoffs and ML extension survive a complete rebuilt release and report rerun? |
| R000138 | 2026-11-14 | verified | Can a bounded expansion of primary historical NASD notices add dated discovery facts beyond the previous six notices? |
| R000139 | 2026-11-14 | corrected | Do new historical notice layouts require evidence-aware parser corrections without changing prior frozen facts? |
| R000140 | 2026-11-14 | implemented | Can collection and validation preserve failed attempts, exclude prior documents and reproduce novelty safely? |
| R000141 | 2026-11-14 | verified | Does one generic character/token multiset and initialism representation block improve the raw_v2 name matcher under the same bounded evaluation? |
| R000142 | 2026-11-14 | verified | Which negative results and tradeoffs remain after the primary F1/error improvement? |
| R000143 | 2026-11-14 | verified | Can the new representation and portable predictor be reproduced without breaking the earlier experiment or allowing diagnostic leakage? |
| R000144 | 2026-11-14 | partial | Which primary academic sources support the chosen comparison ideas, and were full papers actually retained? |
| R000145 | 2026-11-14 | verified | Q023: Can independent primary exchange facts resolve the contradictory GORO successor first-session statements? |
| R000146 | 2026-11-14 | verified | Can the official NYSE CorpAx service add primary exchange-action evidence without inventing historical execution dates, identifiers or complete history? |
| R000147 | 2026-11-14 | verified | Will strict parsing and bounded collection fail safely on actual NYSE pagination, corrupt cache data and ambiguous action records? |
| R000148 | 2026-11-14 | verified | Does the frozen NASD/NYSE integration preserve prior evidence and all provenance while respecting action/publication clocks and bounded query limits? |
| R000149 | 2026-11-14 | implemented | Can the newly resolved GORO clocks and two primary source batches be integrated with a reproducible complete rerun? |
| R000150 | 2026-11-14 | corrected | Which public entry points did the installed-wheel smoke actually exercise? |
| R000151 | 2026-11-14 | verified | Does the completed third continuation resolve GORO and deliver expanded primary evidence, improved ML and fully rerun artifacts? |
| R000152 | 2026-11-14 | verified | Can twenty additional primary NASD notices extend the historical evidence without repeating prior documents or contaminating the unseen ML test? |
| R000153 | 2026-11-14 | corrected | Do older interim and mandatory NMS tables require additional source-semantic handling? |
| R000154 | 2026-11-14 | verified | Does an official archived publication date guarantee internally consistent historical chronology? |
| R000155 | 2026-11-14 | implemented | Can the existing frozen models be tested on genuinely new stock-company issuers rather than new folds of the inspected benchmark? |
| R000156 | 2026-11-14 | implemented | Can one development-selected abstention policy improve decision quality without hidden test tuning or trivial rejection of positives? |
| R000157 | 2026-11-14 | verified | Does the fourth frozen historical-source integration preserve all prior claims, original source clocks and exact novelty without reading the unseen ML holdout? |
| R000158 | 2026-11-14 | verified | Can the unrequested pages of the bounded2020 NYSE query add authenticated primary claims without replacing prior evidence or asserting complete market history? |
| R000159 | 2026-11-14 | implemented | Can the new primary history be rebuilt without changing issuer semantics or losing the former evidence? |
| R000160 | 2026-11-14 | implemented | Can routine regeneration accidentally retune a final test or mark an incomplete report run successful? |
| R000161 | 2026-11-14 | verified | Which academic results support the new evaluation without overstating replication or guarantees? |
| R000162 | 2026-11-14 | verified | Can later acquisitions invalidate apparently unseen historical stock-company cases? |
| R000163 | 2026-11-14 | verified | Does the actual published round-four historical evidence preserve all frozen prior facts and integrated primary claims after the second core completion? |
| R000164 | 2026-11-14 | verified | Can a new primary-adjudicated historical-company name cohort pass both old-CIK/alias and known-family guards without selecting cases from model errors? |
| R000165 | 2026-11-14 | partial | Can a bounded, score-blind development-only primary SEC review supply legally supported unseen-company cases while enforcing the frozen corporate-family exclusions? |
| R000166 | 2026-11-14 | verified | Did the authorized released primary test preserve its source audit, and which documented renames illustrate remaining model errors? |
| R000167 | 2026-11-14 | planned | Can development-only adaptation improve the historical filer-name task after the first untouched test exposed domain shift? |
| R000168 | 2026-11-14 | verified | Do the two original name models and one development-only abstention proposal hold up on companies excluded from the original training CIKs, known families and cached aliases? |
| R000169 | 2026-11-14 | verified | How does retained name-token overlap differ between the old frozen benchmark and the already known weak-development pairs? |
| R000170 | 2026-11-14 | verified | Can one fixed remediation fit on prior weak development labels be assessed on an untouched set of historical-company metadata associations? |
| R000171 | 2026-11-14 | verified | Did the single authorized fresh remediation assessment preserve its unseen-component/source constraints and fixed candidate? |
| R000172 | 2026-11-14 | verified | Can one fixed development-only adaptation reduce errors on a completely fresh, disjoint historical-company weak-label sample after the first unseen study failed? |
| R000173 | 2026-11-14 | verified | Do the final reports describe the same unchanged source version as the rebuilt release? |
| R000174 | 2026-11-14 | verified | Can a reader reproduce both the first failure and the later measured improvement without losing the tradeoffs? |
| R000175 | 2026-11-14 | corrected | Do every report link and archived reproduction script refer to a real final artifact? |
| R000176 | 2026-11-14 | planned | Can false matches be reduced without losing the round-four recall improvement on companies excluded from all previous evaluations? |
| R000177 | 2026-11-14 | verified | Can a bounded new 1995–1996 primary NASD batch improve historical evidence without duplicate prior claims, guessed dates or identity labels? |
| R000178 | 2026-11-14 | corrected | Can round-five generic cohort validation mistake repeated group IDs across roles or overwrite partial frozen protocol bytes? |
| R000179 | 2026-11-14 | verified | Can a larger precision-focused experiment obtain new training, threshold-selection validation and locked assessment companies without reusing any earlier case or alias group? |
| R000180 | 2026-11-14 | verified | Does the authorized round-five descriptive assessment preserve the simultaneously frozen train/validation/locked data and complete known-alias exclusions? |
| R000181 | 2026-11-14 | verified | Can the round-five publication/reconstruction checks misstate or incompletely verify their data and results? |
| R000182 | 2026-11-14 | verified | Were the independent round-five publication and verification findings addressed before final reporting? |
| R000183 | 2026-11-14 | rejected | Can a small predeclared larger-data learner family reduce false matches without losing adapted-model recall on newly unseen company-name pairs? |
| R000184 | 2026-11-14 | implemented | Can release quality retain publication evidence while making numeric action-date quarantine visible and rejecting silent date guesses? |
| R000185 | 2026-11-14 | partial | Can source expansion and the new precision-recall experiment be integrated into a reproducible release while preserving the failed joint objective? |
| R000186 | 2026-11-14 | implemented | How can a short class presentation explain the project's practical use, difficulty and ML exercise while answering the professor's scope and distribution questions? |
| R000187 | 2026-11-15 | implemented | How can the revised class deck make usefulness and difficulty more concrete, while providing an exact three-minute English speech and PowerPoint export access? |
| R000188 | 2026-11-15 | planned | Which ML exercise would demonstrate a concrete financial use for Ticker Afterlife rather than merely fit another name classifier? |
| R000189 | 2026-11-15 | planned | Which useful ML task should the class project pursue after the user confirmed no WRDS/CRSP access? |
| R000190 | 2026-11-15 | partial | Can Ticker Afterlife support a genuine prospective bankruptcy ML exercise without WRDS/CRSP access? |
| R000191 | 2026-11-15 | verified | Does the new reassignment pilot construct first-return labels, risk intervals and disjoint temporal cohorts correctly from raw vendor snapshots? |
| R000192 | 2026-11-15 | implemented | Can ML predict whether and when an absent ticker is reassigned, or whether its issuer will go bankrupt, without WRDS? |
| R000193 | 2026-11-15 | implemented | How can a three-minute class presentation explain Ticker Afterlife through the story of a youngML researcher discovering stock-identity errors? |
| R000194 | 2026-11-15 | verified | Which native or derived issuer labels and candidate catalogues can support a publisher-heldout contextual issuer-assignment ML exercise without hidden Massive contamination? |
| R000195 | 2026-11-15 | verified | Can independently sourced candidate histories support a fresh contextual issuer-assignment benchmark with the whole Massive publisher withheld? |
| R000196 | 2026-11-15 | verified | Does the contextual issuer pilot preserve its pre-fit cache correction, source-independent candidates, unseen target-family partitions and native evidence features without label leakage? |
| R000197 | 2026-11-15 | implemented | Can the earlier contextual issuer-ranking idea improve historical financial-CSV checks compared with deterministic matching? |
| R000198 | 2026-11-15 | verified | Is Ticker Afterlife genuinely interesting and new, or do equivalent core capabilities already exist? |
| R000199 | 2026-11-15 | verified | Which complete public Adanos reference tables are actually available, and do they provide historical identities rather than only current aliases? |
| R000200 | 2026-11-15 | verified | Which QuantConnect historical symbology resources can actually be obtained publicly without purchase or an account? |
| R000201 | 2026-11-15 | verified | Which additional security-master comparators actually provide public downloadable data or only documentation/demos, and what are their access, provenance and reuse limits? |
| R000202 | 2026-11-15 | implemented | Can the available existing security-master data actually be collected and compared, rather than merely linked? |
| R000203 | 2026-11-15 | verified | Which of 542 raw SEC symbol leads can be verified as current issuer observations, and which are spelling variants, stale references, prospective listings or unresolved securities? |
| R000204 | 2026-11-15 | partial | Can broader independent SEC names and distinct-issuer retrieval improve source-heldout issuer matching on genuinely untouched target companies? |
| R000205 | 2026-11-15 | verified | Does the separately registered V2 XASE source-association experiment preserve native labels, unseen target families, gold-independent blocking and isolated train/development/test preparation? |
| R000206 | 2026-11-15 | implemented | Does a fixed contextual issuer ranker with distinct-issuer retrieval and explicit unknown abstention outperform a stronger normalized-name rule on untouched XASE target families? |
| R000207 | 2026-11-15 | verified | Do saved V2 final outputs support the reported source-agreement, abstention, review and uncertainty results without rescoring or retuning? |
| R000208 | 2026-11-15 | verified | Does the post-launch helper patch excluding undated OpenFIGI claims change the current candidate coverage-floor outcome? |
| R000209 | 2026-11-15 | verified | Quelle part de la base décrit une référence actuelle, des observations historiques ou des bornes reconstruites, et quelles dates peuvent être trompeuses ? |
| R000210 | 2026-11-15 | verified | What actually changed in the promoted canonical release after the verified SEC intake, and how can the evidence be graphed without inflating company counts or inventing trading history? |
| R000211 | 2026-11-15 | verified | Can the candidate remain scientifically coherent after a concurrent153row external event append without repeating the full issuer reconstruction? |
| R000212 | 2026-11-15 | implemented | Can the 542 raw-symbol leads be verified and integrated while preserving historical uncertainty and consumed ML tests? |
| R000213 | 2026-11-15 | verified | Can further live workspace updates be preserved without confusing them with the completed fixed release? |
| R000214 | 2026-11-15 | verified | Which of the exact158 pending historical secondary actions have primary support, and can their effective dates safely constrain identity history? |
| R000215 | 2026-11-15 | verified | Can the42 remaining SEC symbol leads be resolved with primary issuer/security/venue evidence without turning scheduled actions or current metadata into historical trading truth? |
| R000216 | 2026-11-15 | implemented | How can primary additions and secondary-source corrections be integrated without backdating identities, counting repeated publishers as independent, or modifying consumed ML tests? |
| R000217 | 2026-11-15 | verified | Can the isolated round-two integration preserve immutable inputs and consumed experiments while admitting only bounded primary observations and verified action dates? |
| R000218 | 2026-11-15 | verified | Are45 old current security types wrong because component warrants/rights were mistaken for the unit package? |
| R000219 | 2026-11-15 | implemented | Can a dedicated supervised reviewer improve source-disagreement discovery at a fixed record-check budget on untouched historical target families? |
| R000220 | 2026-11-15 | verified | Does the new source-review prioritization study isolate target families and reference labels, and can its final result be reproduced from saved scores and original query records without new inference? |
| R000221 | 2026-11-15 | verified | Why did six unrelated ticker/CIK scope classifications change during reconstruction despite unchanged source facts, and can venue metadata be stabilized without changing ownership timelines? |
| R000222 | 2026-11-15 | verified | Can all42 remaining symbol leads and158 pending events be audited and the historical release corrected while a fresh ML reviewer improves early error discovery without reusing prior finals? |
| R000223 | 2026-11-15 | verified | Did further feed arrivals appear after the immutable158-event audit and final release checks? |
| R000224 | 2026-11-16 | verified | Which published financial-database matching paper directly grounds the project's small supervised matching component? |
| R000225 | 2026-11-16 | verified | Does similarity encoding offer a reusable approach to noisy historical financial company names, with available R or Python software? |
| R000226 | 2026-11-16 | planned | What is the smallest defensible paper-guided ML story given the experiments already completed? |
| R000227 | 2026-11-16 | partial | Which access failures and newer-paper leads remain unresolved after this literature search? |
| R000228 | 2026-11-16 | verified | Is there a directly relevant academic paper for a small ML extension beyond another name-similarity classifier? |
| R000229 | 2026-11-16 | verified | Which accessible papers supply a credible small classical model and an optional modern entity-matching comparator? |
| R000230 | 2026-11-16 | rejected | Can an existing public matching benchmark serve as independently verified financial-history labels? |
| R000231 | 2026-11-16 | planned | How can the teacher-facing ML extension be evaluated without repeating the project's consumed lexical benchmarks? |
| R000232 | 2026-11-16 | verified | Which small academic ML addition is appropriate for Ticker Afterlife given its existing experiments? |
| R000233 | 2026-11-16 | planned | How could a future GraLMatch-inspired experiment stay small and avoid overstating improvement? |
| R000234 | 2026-11-16 | verified | Can a fresh real-record cohort support the proposed small-ML and graph experiment without reusing prior experiment endpoints? |
| R000235 | 2026-11-16 | implemented | Can the prospective graph inputs be made reproducible while preserving prior models, experiments and unavailable source clocks? |
| R000236 | 2026-11-16 | verified | Can the proposed graph experiment reuse GraLMatch's source-count group-size rule on historical ticker observations? |
| R000237 | 2026-11-16 | verified | Do the existing primary pair labels already permit a fresh independent legal-issuer graph accuracy claim? |
| R000238 | 2026-11-16 | planned | Which small comparison can distinguish useful graph review from trivial rejection or oracle-assisted improvement? |
| R000239 | 2026-11-16 | planned | Is the integrator's concrete new all-pairs SEC-name graph pilot an honest test of the proposed small ML extension? |
| R000240 | 2026-11-16 | verified | Does the concrete graph evaluator enforce label-blind ranking, equal budgets and scoreless replay before its real-data execution? |
| R000241 | 2026-11-16 | implemented | Can a small label-blind graph diagnostic quantify the potential damage of accepted matching edges without imposing one record per source? |
| R000242 | 2026-11-16 | verified | Do graph closure metrics reveal false splits and unknown-label attrition as carefully as false merges? |
| R000243 | 2026-11-16 | implemented | Can the proposed small learned matcher and GraLMatch-inspired graph review be tried on genuinely unused local records? |
| R000244 | 2026-11-16 | failed | Did the existing small ML matcher and graph review produce good results on the fresh SEC-name cohort? |
| R000245 | 2026-11-16 | verified | Do the graph pilot's calculations reproduce and preserve prior work? |
| R000246 | 2026-11-16 | verified | Do the graph pilot's saved direct, closure and review metrics reproduce independently without another model execution? |
| R000247 | 2026-11-16 | failed | Did the existing small learned matcher improve the new all-pairs SEC-name grouping result? |
| R000248 | 2026-11-16 | failed | Did bridge-confidence review meet the preregistered joint improvement criterion without losing more true implied links? |
| R000249 | 2026-11-16 | verified | Did the completed graph experiment pass full regression checks while preserving the negative scientific result? |
| R000250 | 2026-11-16 | verified | Is there academic prior art for learning organizational-change evidence rather than matching company names? |
| R000251 | 2026-11-16 | verified | Are there human-labelled English financial-event resources for a small classifier? |
| R000252 | 2026-11-16 | planned | Which corporate-event ML directions remain only proposed or blocked? |
| R000253 | 2026-11-16 | verified | Is there an academic ML task directly about ticker ambiguity that differs from the failed company-name pair matcher? |
| R000254 | 2026-11-16 | planned | Can historical OCR entity-recognition research ground a useful small model for collecting older ticker evidence? |
| R000255 | 2026-11-16 | verified | Do FiNER-ORD or FinEntity provide ready public historical ticker/CIK identity labels? |
| R000256 | 2026-11-16 | verified | Is learned temporal source reliability a different small ML task from the failed ticker name-matching experiment? |
| R000257 | 2026-11-16 | partial | Does a direct US delisting-ML paper supply an easy free lifecycle prediction dataset? |
| R000258 | 2026-11-16 | partial | Does a newly located2026bankruptcy preprint remove the project's existing predictor-collection barrier? |
| R000259 | 2026-11-16 | verified | Which other academically grounded small ML tasks fit Ticker Afterlife after the failed name/graph experiment? |
| R000260 | 2026-11-16 | planned | What would make the recommended event-reader experiment small, useful and honestly evaluated? |
| R000261 | 2026-11-17 | verified | Do the current local slides and speech match the project's current evidence and completed experiments? |
| R000262 | 2026-11-17 | verified | Which dated ticker examples and ML findings can be presented without overstating historical accuracy? |
| R000263 | 2026-11-17 | verified | Does the old speech fit the requested under-four-minute delivery? |
| R000264 | 2026-11-17 | verified | Do the revised revision-four slides, speech and PowerPoint exports resolve the factual and timing issues? |
| R000265 | 2026-11-17 | implemented | Can the presentation explain the identity problem, actual deliverable and measured ML result in under four minutes without overstating scope or performance? |
| R000266 | 2026-11-17 | corrected | Were the current slides and spoken text accurate, synchronized and short enough for a four-minute presentation? |
| R000267 | 2026-11-17 | verified | Do the saved deck, editable PowerPoint, PDF and speech retain the same checked content without layout errors? |
| R000268 | 2026-11-17 | blocked | Could additional standalone persistent export copies be saved after the existing native deck was updated? |

## Blocked paths and rejected inferences

These outcomes describe a specific attempt or inference, not proof that a source can never work.

| Entry | Status | Question | Next experiment |
|---|---|---|---|
| R000014 | blocked | Can this environment download all public URLs directly? |  |
| R000018 | rejected | Should another delisted-equity repository be merged into the build? |  |
| R000019 | rejected | Does a repository advertising 36,000 delisted symbols provide that dataset freely? |  |
| R000020 | rejected | Are 1970s-1990s symbols in the Berkeley Options Database equity tickers? |  |
| R000022 | failed | Will the first full-archive implementation fit in available memory? |  |
| R000032 | blocked | Can CIN machine files and codebooks be downloaded immediately from the catalog? | Use a normal catalog session or an authorized NARA API key to enumerate child files and digital-object URLs. |
| R000033 | blocked | Can the legacy NARA Catalog API retrieve those assets without setup? | If authorized later, use v2 read-only metadata search with a supplied key; distinguish metadata availability from data files. |
| R000035 | blocked | Can AAD's ORS search provide a live sample without the catalog API? | Retry from a supported ordinary browsing context or obtain catalog downloads; do not invent file/table IDs. |
| R000039 | blocked | Can the scanned Institutional Investor Study report substitute for the tape? | Obtain a stable government-hosted report/codebook copy and verify that it describes the exact I-1 summary release. |
| R000043 | rejected | Can SEC annual reports act as a free complete old ticker master? | Use aggregate counts to audit event-reconstruction coverage; search appendices selectively rather than treating the whole publication series as a bulk master. |
| R000046 | rejected | Does NARA's bulk-download page already expose SEC/CIN/IIS packages? | Use a supplied API key or explicitly authorized archive request for targeted file-unit metadata. |
| R000049 | blocked | Can the official SEC FTD archive now be downloaded directly from this runtime? | Retry only when the network environment changes, or import a user-obtained official ZIP. Do not describe DNS failure as source nonexistence. |
| R000050 | blocked | Can legacy FINRA effective dates be refreshed with one bounded direct request? | Treat the existing 34,430 announcement-only records as unconfirmed until effective dates are successfully reacquired. |
| R000052 | rejected | Can gaming-wall-street/cns-fails-sec supply a freely downloadable raw-data mirror? | Use the defect pattern to improve parsing; do not claim that downloader code is an independently curated historical security master. |
| R000054 | rejected | Does a mirror fixture's April 2021 filename prove it contains April observations? | Keep this sample as a quarantine/canary fixture; do not attribute the repository's outer-label error to SEC without independent source verification. |
| R000063 | rejected | Can temporal entity resolution or cold-start pairwise validation be presented as a new algorithm? | Describe any proposed advance as an application or research hypothesis until a focused prior-art search and independent experiments support a narrower novelty claim. |
| R000069 | rejected | Can CSI StartDate and EndDate be interpreted as dates when the attached ticker belonged to the attached company? | Recover actual rename boundaries from independently dated actions rather than coverage metadata. |
| R000095 | rejected | Should a verified corporate transition automatically fill GOOGL's unobserved 2015-2017 interval? | Collect dated class/ticker cover-page observations for the missing interval. |
| R000126 | rejected | Are NASD FIPS symbol-change notices usable as historical equity identity evidence? | Keep instrument-class screening ahead of ticker canonicalization when expanding the notice corpus. |
| R000183 | rejected | Can a small predeclared larger-data learner family reduce false matches without losing adapted-model recall on newly unseen company-name pairs? | Stop model/threshold search. Integrator reports the failed joint objective, observed reduction in false matches with recall loss, full validation frontier and all previous outcomes; routine regeneration uses saved-only replay. Stronger claims require a separately designed untouched primary-adjudicated cohort and genuinely additional information, not another threshold selected from this test. |
| R000230 | rejected | Can an existing public matching benchmark serve as independently verified financial-history labels? | Use such benchmarks only as external software demonstrations; collect independent primary-source identity/effective-date evidence for project validation. |
| R000244 | failed | Did the existing small ML matcher and graph review produce good results on the fresh SEC-name cohort? | Keep the negative result in the academic project; retain the rule-side graph effect as a bounded diagnostic. Any future adoption requires a separately designed test with new primary group labels and controlled candidate scope. |
| R000247 | failed | Did the existing small learned matcher improve the new all-pairs SEC-name grouping result? | Keep existing production data unchanged and preserve this negative out-of-cohort result. |
| R000248 | failed | Did bridge-confidence review meet the preregistered joint improvement criterion without losing more true implied links? | Describe the graph idea as useful impact diagnostics with mixed/negative overall results; primary group adjudication remains necessary before adoption. |
| R000268 | blocked | Could additional standalone persistent export copies be saved after the existing native deck was updated? | Use the updated existing saved deck and its notes as the persistent presentation; provide the checked local download exports without claiming an extra upload. |

## Ideas and open experiments

Current priorities: [OPEN_QUESTIONS.md](OPEN_QUESTIONS.md). Candidate advances and failure criteria: [IDEAS.md](IDEAS.md). Narrative outline: [PROJECT_STORY_NOTES.md](PROJECT_STORY_NOTES.md).

## R000001: What is the project actually trying to reconstruct?

**verified** · 2026-11-12 · Codex / prior audit · retrospective

Action: Defined ticker-by-issuer periods and a weaker historical evidence layer.

Outcome: A ticker is a reusable label. The target is attributed historical identity, with uncertainty; a complete free CRSP replacement has not been demonstrated.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: Issuer, security and exchange identity are different.

Artifacts: `README.md`, `docs/METHOD.md`

## R000002: Did the starting reports accurately describe the current dataset?

**corrected** · 2026-11-12 · Codex / prior audit · retrospective

Action: Compared Parquet tables with the published status document.

Outcome: The actual baseline had 41,469 identity periods, 34,895 identity tickers, 274,270 events and 74,091 evidence rows. STATUS.md still reported much smaller earlier counts.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Artifacts: `data/state/audit_baseline_20261112.json`, `docs/AUDIT.md`

## R000003: Can passing unit tests conceal substantial real-data inconsistencies?

**verified** · 2026-11-12 · Codex / prior audit · retrospective

Action: Ran the starting tests and a new full-release invariant audit.

Outcome: All 35 starting tests passed, but the real-data audit found 1,126 invariant error occurrences, including 490 CIK/issuer mismatches, 498 duplicate events, malformed dates and symbol spelling errors.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: Error occurrences are not counts of independently wrong companies.

Artifacts: `docs/AUDIT.md`, `src/ticker_afterlife/quality.py`

## R000004: Are name-filled CIKs reflected in issuer IDs and ticker summaries?

**implemented** · 2026-11-12 · Codex / prior audit · retrospective

Action: Reviewed name enrichment and summary calculation order.

Outcome: Found 490 rows with CIK populated but issuer_id still NAME:/FIGI:. Updated IDs and recomputed summary/confidence after enrichment.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Artifacts: `src/ticker_afterlife/build.py`, `tests/test_identity_review.py`

## R000005: Do event handlers close the correct historical periods?

**implemented** · 2026-11-12 · Codex / prior audit · retrospective

Action: Tested recent activity, matured delistings, pending effective dates and coarse dates.

Outcome: Fixed ignored matured events and fabricated present-day closure of future events; coarse dates no longer become exact pins.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: Exchange delisting still needs venue-scoped interpretation.

Artifacts: `src/ticker_afterlife/build.py`, `tests/test_build.py`

## R000006: Can vendor price history start/end dates be used as listing and delisting dates?

**corrected** · 2026-11-12 · Codex / prior audit · retrospective

Action: Reviewed Tiingo date semantics and event usage.

Outcome: No. Retyped price coverage facts and excluded them from exact boundary pinning.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: A missing price series is not proof that trading ceased.

Sources:

- <https://apimedia.tiingo.com/docs/tiingo/daily/supported_tickers.zip>

Artifacts: `src/ticker_afterlife/sources/extra.py`, `data/release/tiingo_coverage.parquet`

## R000007: Are FINRA calendarDay and effective date interchangeable?

**corrected** · 2026-11-12 · Codex / prior audit · retrospective

Action: Checked FINRA documentation and source normalization.

Outcome: They are different. Added effective-date parsing, provenance, pagination, correction replay and explicit query checkpoints; 34,430 legacy records remained unconfirmed until refetched.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: No effective date can be recovered from the old stored announcement date alone.

Sources:

- <https://developer.finra.org/docs>

Artifacts: `src/ticker_afterlife/sources/finra.py`, `scripts/backfill_events.py`

## R000008: Do multiple mirrored files represent independent confirmations?

**implemented** · 2026-11-12 · Codex / prior audit · retrospective

Action: Reviewed SEC archives, Massive daily/history and Nasdaq/RR provenance.

Outcome: No. Collapsed known mirrors into publisher families for voting/confidence while retaining file-origin source counts.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: Different vendors can still share upstream data; observation count is not an independent sample count.

Artifacts: `src/ticker_afterlife/build.py`

## R000009: Does the API handle ambiguity and updated release files consistently?

**implemented** · 2026-11-12 · Codex / prior audit · retrospective

Action: Compared resolve with audit and exercised release cache replacement.

Outcome: Corrected overlap uncertainty, stale cache behavior, date/CIK normalization and visible quality flags.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: One reconstructed candidate is not a guarantee of historical truth.

Artifacts: `src/ticker_afterlife/api.py`, `tests/test_api_review.py`

## R000010: Was the original name-model cross-validation free of identity leakage?

**corrected** · 2026-11-12 · Codex / prior audit · retrospective

Action: Examined both names in negative pairs and threshold selection.

Outcome: No. Second-endpoint issuers crossed training/test folds. Added both-endpoint exclusion and fixed preselected thresholds.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: Weak labels can still be wrong when different CIKs are reorganizations of one business.

Artifacts: `src/ticker_afterlife/ml.py`, `docs/RESULTS.md`

## R000011: Did the leakage fix leave another evaluation problem?

**open** · 2026-11-12 · Codex / prior audit · retrospective

Action: Examined which pairs received held-out predictions.

Outcome: Yes. All same-issuer positives were eligible, but most cross-fold negatives were omitted. Only 54.39% of real pairs were scored, with shifted class prevalence.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: Subset precision is not deployment or population precision.

Artifacts: `docs/RESULTS.md`, `docs/AUDIT.md`

## R000012: Is there a new freely downloadable delisted-symbol inventory?

**verified** · 2026-11-12 · Codex / prior audit · retrospective

Action: Retrieved Kibot combined and vendor-delisted instrument rosters through web text extraction.

Outcome: Collected 40,368 equity/ETF records across overlapping rosters, 26,210 canonical symbols, and 13,784 vendor-delisted records; excluded futures, FX and indexes.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: Whitespace-normalized extraction is not a byte-identical publisher download; archive starts are not listing dates.

Sources:

- <https://www.kibot.com/files/2/all.txt>
- <https://www.kibot.com/files/2/alldelisted.txt>

Artifacts: `data/release/supplemental_inventory.parquet`, `data/release/supplemental_manifest.json`

## R000013: Does a vendor-delisted flag necessarily contradict a current symbol?

**verified** · 2026-11-12 · Codex / prior audit · retrospective

Action: Compared Kibot flags with identity periods.

Outcome: Found 200 overlapping current symbols and 11,279 blank names in inventory records. Did not overwrite status automatically.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: Ticker reuse, different security lines or continued OTC trading can explain the overlap.

Artifacts: `docs/AUDIT.md`, `data/release/universe.parquet`

## R000014: Can this environment download all public URLs directly?

**blocked** · 2026-11-12 · Codex / prior audit · retrospective

Action: Tried bounded Python HTTPS requests and a browser fallback.

Outcome: Direct requests failed DNS/ConnectionError for several hosts; some TinyFish text extraction worked. A CSI browser fallback stalled and returned an error without a file.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: This is an environment/access failure, not evidence the underlying data does not exist.

Sources:

- <https://apps.csidata.com/factsheets.php?format=csv&type=stock>
- <https://www.kibot.com/files/2/alldelisted.txt>

Artifacts: `docs/SOURCE_REVIEW.md`

## R000015: Does a new free Massive key reproduce the entire cached 2003+ reference history?

**corrected** · 2026-11-12 · Codex / prior audit · retrospective

Action: Checked the current official endpoint entitlement table.

Outcome: No. The All Tickers documentation listed two years for free Basic, with deeper reference history on eligible paid plans. Corrected the earlier free-backfill promise.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: History entitlement varies by endpoint and can change; no purchase made.

Sources:

- <https://massive.com/docs/rest/stocks/tickers/all-tickers>

Artifacts: `README.md`, `docs/SOURCE_REVIEW.md`

## R000016: Could Alpha Vantage supply active and delisted listings?

**partial** · 2026-11-12 · Codex / prior audit · retrospective

Action: Verified LISTING_STATUS documentation, tried the public demo response and implemented an optional collector.

Outcome: Endpoint was verified; demo returned no usable bulk CSV. Added a tested personal-key collector, with no live rows collected in the prior audit.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: Collector readiness is not actual data acquisition; no issuer identifier supplied.

Sources:

- <https://www.alphavantage.co/documentation/#listing-status>

Artifacts: `src/ticker_afterlife/sources/alphavantage.py`, `scripts/backfill_alphavantage.py`

## R000017: Can SEC fails-to-deliver files add ticker/name/CUSIP evidence?

**partial** · 2026-11-12 · Codex / prior audit · retrospective

Action: Verified SEC archives from February 2004 and implemented ZIP/text parsers with validation.

Outcome: A high-value dated observation source was verified and the collector tested, but direct SEC downloads were blocked during the first audit.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: Sparse settlement observations do not prove continuous identity or delisting; publication is delayed.

Sources:

- <https://www.sec.gov/data-research/sec-markets-data/fails-deliver-data>

Artifacts: `src/ticker_afterlife/sources/ftd.py`, `scripts/backfill_ftd.py`

## R000018: Should another delisted-equity repository be merged into the build?

**rejected** · 2026-11-12 · Codex / prior audit · retrospective

Action: Checked YLiu95/delisted-equity-data provenance.

Outcome: Much of the US subset derives from royelee, already used for evaluation. Rejected ingestion to avoid contaminating the holdout.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: Repository existence and headline counts do not establish independent new evidence.

Sources:

- <https://github.com/YLiu95/delisted-equity-data>

Artifacts: `docs/SOURCE_REVIEW.md`

## R000019: Does a repository advertising 36,000 delisted symbols provide that dataset freely?

**rejected** · 2026-11-12 · Codex / prior audit · retrospective

Action: Checked BlackFalconData's repository contents.

Outcome: It advertised a separate service rather than providing a verified free bulk file. Did not treat the headline as acquired data.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: This rejects the observed repository as a bulk-data source, not all services by that publisher.

Sources:

- <https://github.com/BlackFalconData-org/delisted-stocks-list>

Artifacts: `docs/SOURCE_REVIEW.md`

## R000020: Are 1970s-1990s symbols in the Berkeley Options Database equity tickers?

**rejected** · 2026-11-12 · Codex / prior audit · retrospective

Action: Checked actual examples and field definitions in the guide.

Outcome: Examples such as Cisco CYQ and Intel INQ are option roots; dates describe option listings. Rejected automatic equity ingestion.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: Names can be archival clues but option roots are not stock ticker identities.

Sources:

- <https://web.mit.edu/junpan/Public/bod-guide.pdf>

Artifacts: `docs/SOURCE_REVIEW.md`

## R000021: Can repeated FRASER OCR text be treated as company listings?

**corrected** · 2026-11-12 · Codex / prior audit · retrospective

Action: Inspected archived price-table text and first-pass aggregation.

Outcome: No. Recurring headings and publication footers passed naive recurrence filters. Added conservative noise filtering, full-name keys and candidate-only identifier links.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: Accepted OCR is still unverified archival name evidence; it supplies no automatic ticker mapping.

Artifacts: `src/ticker_afterlife/sources/fraser_quality.py`, `scripts/build_fraser.py`

## R000022: Will the first full-archive implementation fit in available memory?

**failed** · 2026-11-12 · Codex / prior audit · retrospective

Action: Ran FRASER concatenation alongside identity reconstruction and inspected failures.

Outcome: The naive approach exhausted memory. Replaced the OCR aggregation with streaming counters and batched Arrow-backed finalizer assignments.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: Failure was implementation/resource-related, not a source absence.

Artifacts: `scripts/build_fraser.py`, `src/ticker_afterlife/build.py`

## R000023: Is ticker normalization idempotent?

**corrected** · 2026-11-12 · Codex / prior audit · retrospective

Action: Ran the release gate after normalization and examined two remaining failures.

Outcome: IMH preferred symbols changed spelling only on a second normalization pass. Collapsing separators before suffix interpretation corrected the bug.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Artifacts: `src/ticker_afterlife/symbols.py`, `tests/test_source_review.py`

## R000024: What did the first complete rebuilt release actually contain?

**verified** · 2026-11-12 · Codex / prior audit · retrospective

Action: Rebuilt stored observations, exported the union inventory and ran tests/invariants.

Outcome: Prior audit finished with 43,187 periods, 35,592 identity tickers, 114,450 evidence rows, 273,705 events and 64,531 discovery symbols. All 168 tests passed and the invariant gate had zero errors.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: These are the prior audit's results, not automatically current after continuation.

Artifacts: `docs/STATUS.md`, `docs/DATA_QUALITY.md`, `docs/AUDIT.md`

## R000025: Do 18 passing gold cases establish database accuracy?

**verified** · 2026-11-12 · Codex / prior audit · retrospective

Action: Compared smoke tests, outside reference agreement and heuristic flags.

Outcome: No. The 18 cases are small familiar examples; reference agreement is not population truth. Disclosed 164 filing-heuristic periods and thousands of undated/unconfirmed facts.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: Passing internal invariants cannot rule out semantically stale source mappings.

Artifacts: `docs/RESULTS.md`, `docs/AUDIT.md`

## R000026: Can first and last EDGAR filings define legal CIK lifetime?

**corrected** · 2026-11-12 · Codex / prior audit · retrospective

Action: Compared the relinking screen with SEC CIK documentation.

Outcome: No. CIKs are permanent/non-expiring and paper filings exist. Marked affected periods as heuristic with confidence capped at 0.60, while noting the rule still needs verified transition evidence.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: The initial flagging covered some inferred spans but requires checking both sides of a synthetic boundary.

Sources:

- <https://www.sec.gov/submit-filings/filer-support-resources/how-do-i-guides/understand-utilize-edgar-cik-cik-confirmation-code-ccc>

Artifacts: `src/ticker_afterlife/build.py`, `docs/AUDIT.md`

## R000027: Should seven cached 2017-2018 SEC snapshots be restored as authoritative history?

**implemented** · 2026-11-12 · Codex / prior audit · retrospective

Action: Recompiled the existing cached archive snapshots into issuer claims.

Outcome: The prior audit restored these snapshots and increased coverage. This was a provisional source-trust decision, not independently verified temporal accuracy.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: Continuation subsequently found stale Google/Hertz mappings; preserve this decision so its correction remains visible.

Artifacts: `data/runs/wb_sec_company_tickers.parquet`, `docs/AUDIT.md`

## R000028: Can project progress be narrated without inventing a neat success story?

**implemented** · 2026-11-12 · Codex / prior audit · retrospective

Action: User requested a shared record of questions, dead ends, ideas and advances, including Claude.

Outcome: Created append-only structured research records, a rendered journal, and shared AGENTS.md/CLAUDE.md instructions. Prior events are explicitly retrospective.

Evidence: Reconstructed from saved AUDIT.md, SOURCE_REVIEW.md, RESULTS.md, STATUS.md and prior tool outcomes.

Limitations: Repository instructions support Claude collaboration but do not prove another Claude session has read them.

Artifacts: `src/ticker_afterlife/research_log.py`, `scripts/log_research.py`, `AGENTS.md`, `CLAUDE.md`

## R000029: Do US government archives hold pre-EDGAR electronic issuer/security records?

**verified** · 2026-11-12 · Codex government archive research · live

Action: Opened the official NARA SEC electronic-records guide and checked listed series and coverage.

Outcome: Verified CIN, ORS, PSS, ROS, IVT and Institutional Investor Study holdings. Their existence does not establish ticker fields, annual universes or actual successful downloads.

Evidence: NARA guide lists CIN NAID634590; ORS572696; PSS567822; ROS597825; IIS619529; IVT614738.

Next step: Obtain actual file inventory, codebook and a sample before writing any ingestion parser.

Sources:

- <https://www.archives.gov/research/electronic-records/sec.html>

Artifacts: `docs/research_contributions/government_archives.json`

## R000030: Does the Corporation Index System provide ticker history?

**verified** · 2026-11-12 · Codex government archive research · live

Action: Read the official CIN field description in NARA disposition schedule N1-266-94-001, PDF pages4–5.

Outcome: CIK, company status, current/former/cross-reference names, SEC reporting file number, SIC, filing requirements and start-file date are explicitly described. No ticker field is listed in the inspected description.

Evidence: CIN is an issuer/name/file-number anchor candidate, not an attested equity ticker master.

Next step: Inspect a true CIN data dictionary and example record; keep status and dates as administrative facts.

Sources:

- <https://www.archives.gov/files/records-mgmt/rcs/schedules/independent-agencies/rg-0266/n1-266-94-001_sf115.pdf>

Artifacts: `docs/research_contributions/government_archives.json`

## R000031: Do CIN start-file dates imply continuous annual snapshots since the1960s?

**verified** · 2026-11-12 · Codex government archive research · live

Action: Compared current NARA guide with historical retention instructions.

Outcome: No. Old start dates are fields within preserved records. The old schedule describes a permanent December8 1993 release and permits disposal of earlier releases. It is superseded; this is not proof that earlier versions were actually destroyed.

Evidence: Temporal coverage of fields must be distinguished from snapshot coverage and survival of versions.

Next step: Request the actual retained-release inventory before claiming1966–1994 annual coverage.

Sources:

- <https://www.archives.gov/research/electronic-records/sec.html>
- <https://www.archives.gov/files/records-mgmt/rcs/schedules/independent-agencies/rg-0266/n1-266-94-001_sf115.pdf>
- <https://www.archives.gov/files/records-mgmt/rcs/schedules/independent-agencies/rg-0266/n1-266-96-002_sf115.pdf>

Artifacts: `docs/research_contributions/government_archives.json`

## R000032: Can CIN machine files and codebooks be downloaded immediately from the catalog?

**blocked** · 2026-11-12 · Codex government archive research · live

Action: Opened catalog NAID634590 and its Download/search-within link; retried with JavaScript-capable TinyFish extraction.

Outcome: Catalog pages exposed only a JavaScript shell; TinyFish returned empty_content. No machine-data file or data dictionary was downloaded.

Evidence: The official guide's Download label is verified, but actual asset access was not completed in this environment.

Next step: Use a normal catalog session or an authorized NARA API key to enumerate child files and digital-object URLs.

Sources:

- <https://catalog.archives.gov/id/634590>
- <https://catalog.archives.gov/search-within/634590?levelOfDescription=fileUnit&sort=naId:asc>

Artifacts: `docs/research_contributions/government_archives.json`

## R000033: Can the legacy NARA Catalog API retrieve those assets without setup?

**blocked** · 2026-11-12 · Codex government archive research · live

Action: Tested the older v1 record query and read official current API setup/enhancement pages.

Outcome: Legacy APIv1 was retired inSeptember2023. Current v2 documentation requires a key issued by NARA Catalog engineers. No key was requested, account created or access control bypassed.

Evidence: Do not implement an unauthenticated v1 collector on the assumption that historical tutorials remain current.

Next step: If authorized later, use v2 read-only metadata search with a supplied key; distinguish metadata availability from data files.

Sources:

- <https://catalog.archives.gov/api/v1/?naIds=634590>
- <https://www.archives.gov/research/catalog/help/api-getting-started>
- <https://www.archives.gov/research/catalog/ngc-preview>

Artifacts: `docs/research_contributions/government_archives.json`

## R000034: Can ORS insider-transaction records supply old issuer observations?

**verified** · 2026-11-12 · Codex government archive research · live

Action: Checked NARA's guide, the historical ORS schedule description and the Library of Congress research guide.

Outcome: Verified issuer/security names, transaction/report dates, holdings and reporting-person information; records span1978–2001 in multiple files. A CUSIP or ticker field was not verified from the actual dictionary.

Evidence: Useful dated issuer/security observations if retrieved. Insider-trading presence is not a full listing universe and absence is not a delisting.

Next step: Inspect ORS codebooks and the semantics of issuer number, amendments and duplicate transactions.

Sources:

- <https://www.archives.gov/research/electronic-records/sec.html>
- <https://www.archives.gov/files/records-mgmt/rcs/schedules/independent-agencies/rg-0266/n1-266-94-001_sf115.pdf>
- <https://guides.loc.gov/historical-company-research/public>

Artifacts: `docs/research_contributions/government_archives.json`

## R000035: Can AAD's ORS search provide a live sample without the catalog API?

**blocked** · 2026-11-12 · Codex government archive research · live

Action: Followed the Library of Congress link to the AAD series description.

Outcome: AAD series625 returned HTTP403 through the research tool. No rows were retrieved.

Evidence: Blocked access is a session/tool result, not evidence that ORS is unavailable or paywalled everywhere.

Next step: Retry from a supported ordinary browsing context or obtain catalog downloads; do not invent file/table IDs.

Sources:

- <https://aad.archives.gov/aad/series-description.jsp?s=625>

Artifacts: `docs/research_contributions/government_archives.json`

## R000036: Can Proposed Sale of Securities records establish old market participation?

**verified** · 2026-11-12 · Codex government archive research · live

Action: Checked official PSS series coverage and field descriptions.

Outcome: Verified Form144-derived issuer/security names, proposed-sale dates, exchange codes and withdrawn-filing indicators, with coverage1972–2000 and gaps. Proposed sales are not proof of execution or listing continuity.

Evidence: NAID567822 is a sparse attributed-evidence lead; ticker field and actual record layouts remain unverified.

Next step: Find the PSS codebook and an actual data file before ingestion.

Sources:

- <https://www.archives.gov/research/electronic-records/sec.html>
- <https://www.archives.gov/files/records-mgmt/rcs/schedules/independent-agencies/rg-0266/n1-266-94-001_sf115.pdf>

Artifacts: `docs/research_contributions/government_archives.json`

## R000037: Does a genuine government dataset explicitly identify stocks by ticker before1970?

**verified** · 2026-11-12 · Codex government archive research · live

Action: Opened the official SEC News Digest of22July1971, first PDF page.

Outcome: Yes: the public Institutional Investor Study I-1 summary tape is explicitly organized by stock, with CUSIP, stock name and ticker symbol, plus stock-month/respondent-type trading summaries.

Evidence: Historical order reference NN-371-208, I-1 Summary Tape. The announcement describes9-track800BPI IBM EBCDIC tape. The1971$60 price is historical and is not a current access quote.

Next step: Locate the modern copy and its actual I-1 summary codebook; exact stock-month coverage and universe completeness still need verification.

Sources:

- <https://www.sec.gov/news/digest/1971/dig072271.pdf>

Artifacts: `docs/research_contributions/government_archives.json`

## R000038: Is the I-1 summary tape already a verified freely downloadable bulk file today?

**open** · 2026-11-12 · Codex government archive research · live

Action: Checked NARA IIS seriesNAID619529, catalog page, official bulk-download index and exact tape-title searches.

Outcome: No modern asset was retrieved or verified. NARA's guide lists76 IIS data files and study-era coverage but does not show the same Online Access:Download label as CIN/ORS. The broad IIS1964–1970 description must not be assigned automatically to this specific I-1 file.

Evidence: A real ticker-bearing government dataset is attested, but machine-file availability, exact layout, row count and current access remain unresolved.

Next step: Ask NARA for the retained I-1 summary file/stock-identification table and codebook underNAID619529/NN-371-208 only if the user authorizes contact.

Sources:

- <https://catalog.archives.gov/id/619529>
- <https://www.archives.gov/research/electronic-records/sec.html>
- <https://www.archives.gov/research/catalog/catalog-bulk-downloads>

Artifacts: `docs/research_contributions/government_archives.json`

## R000039: Can the scanned Institutional Investor Study report substitute for the tape?

**blocked** · 2026-11-12 · Codex government archive research · live

Action: Opened a309-page SEC report copy hosted by the SEC Historical Society and then searched its text.

Outcome: Initial retrieval exposed form instructions and CUSIP field descriptions; subsequent find calls returned404. This is documentation, not demonstrated I-1 summary machine data. No row inventory was collected.

Evidence: Do not confuse a primary-authored report scan with the underlying dataset; do not infer tape offsets from another questionnaire's record layout.

Next step: Obtain a stable government-hosted report/codebook copy and verify that it describes the exact I-1 summary release.

Sources:

- <https://www.sechistorical.org/collection/papers/1970/1971_0310_SECInstitutionalInvestor_20.pdf>

Artifacts: `docs/research_contributions/government_archives.json`

## R000040: Do pre-EDGAR SEC News Digests contain useful dated evidence?

**verified** · 2026-11-12 · Codex government archive research · live

Action: Opened the archive index and actual1969/1970 PDF issues.

Outcome: Verified public year indexes1956–2013 and issuer names, SEC file numbers, filings, suspensions and delisting notices in inspected documents. There is no verified complete ticker column.

Evidence: The1969 index contains mislabeled/duplicate links, so document-internal dates must be checked against URL/index labels.

Next step: Pilot a small manifest-based OCR/text extractor with document/date verification and page-level evidence, not a guessed daily URL calendar.

Sources:

- <https://www.sec.gov/news/digest.shtml>
- <https://www.sec.gov/news/digest/digarchives/digarch1969.shtml>
- <https://www.sec.gov/news/digest/1969/dig102969.pdf>

Artifacts: `docs/research_contributions/government_archives.json`

## R000041: Can the project verify an actual1970 exchange delisting rather than merely infer an end date?

**verified** · 2026-11-12 · Codex government archive research · live

Action: Read page3 of the official10August1970 News Digest.

Outcome: Verified Health Industries Inc., formerly Kennebec Consolidated Mining Company: common stock withdrawn from Salt Lake Stock Exchange effective opening13August1970, Release34-8952. The notice gives no ticker.

Evidence: This is an exchange-specific name-level delisting event. It does not establish the issuer stopped OTC trading or a ticker-to-CIK mapping.

Next step: Store as unlinked archival event evidence with explicit exchange, security class, publication/effective dates and no invented ticker.

Sources:

- <https://www.sec.gov/news/digest/1970/dig081070.pdf>

Artifacts: `docs/research_contributions/government_archives.json`

## R000042: Can old SEC file numbers bridge issuer names to modern CIKs?

**verified** · 2026-11-12 · Codex government archive research · live

Action: Compared Merck's file-number entry in the29October1969 Digest with an official2006 EDGAR filing index and2001 filing cover.

Outcome: The1969 OCR has Merck&Co and1-3305-2; the modern EDGAR index identifies issuerCIK64978 with FileNo001-03305. This is a verified documentary candidate bridge, not an automatic permanence rule.

Evidence: Current project sec_issuers.parquet has no file-number column. The old trailing-2 notation, OCR errors, multiple registrations, successor issuers and number reuse require verification.

Next step: Retain historical filing fileNumber metadata with CIK/date/source, normalize cautiously and require compatible full names and dates before accepting a link.

Sources:

- <https://www.sec.gov/news/digest/1969/dig102969.pdf>
- <https://www.sec.gov/Archives/edgar/data/64978/000120919106053951/0001209191-06-053951-index.htm>
- <https://www.sec.gov/Archives/edgar/data/64978/000095012301507511/y54197e8-k.htm>

Artifacts: `docs/research_contributions/government_archives.json`

## R000043: Can SEC annual reports act as a free complete old ticker master?

**rejected** · 2026-11-12 · Codex government archive research · live

Action: Inspected search excerpts from official1965 and1970 annual reports.

Outcome: Inspected passages list exchanges, aggregate delisting counts and selected named cases. They are useful contextual/coverage evidence but are not a demonstrated ticker-by-issuer master.

Evidence: 1970 report distinguishes57stock issues,53issuers and62exchange removals—proof that counting delisting events as distinct companies is wrong.

Next step: Use aggregate counts to audit event-reconstruction coverage; search appendices selectively rather than treating the whole publication series as a bulk master.

Sources:

- <https://www.sec.gov/files/1965.pdf>
- <https://www.sec.gov/files/1970.pdf>

Artifacts: `docs/research_contributions/government_archives.json`

## R000044: Does Library of Congress digitization provide all older SEC filings as free PDFs?

**verified** · 2026-11-12 · Codex government archive research · live

Action: Read the official historical-company and corporate-annual-report collection guides.

Outcome: The SEC filing index is digitized, but the microfiche report sets themselves are not digitized and are not complete. On-site subscription sources and paid duplication are separate access routes.

Evidence: A digitized inventory is not a digitized full-text filing archive.

Next step: Use the public index as a coverage/issuer-name discovery source; obtain scans only for high-value unresolved cases through authorized access.

Sources:

- <https://guides.loc.gov/historical-company-research/public>
- <https://guides.loc.gov/corporate-annual-reports>

Artifacts: `docs/research_contributions/government_archives.json`

## R000045: Can the old RG266 guide be treated as a downloadable stock database?

**open** · 2026-11-12 · Codex government archive research · live

Action: Read the official record-group overview.

Outcome: It describes large textual holdings of registration/correspondence files and older machine-readable studies. This proves archival holdings, not a ready CSV or complete online digitization.

Evidence: The overview is based on a1995guide and explicitly describes physical textual records; collection extent is not row count or download coverage.

Next step: Find specific series/file units and access restrictions; prioritize CIN/IIS codebooks before broad physical-archive extraction.

Sources:

- <https://www.archives.gov/research/guide-fed-records/groups/266.html>

Artifacts: `docs/research_contributions/government_archives.json`

## R000046: Does NARA's bulk-download page already expose SEC/CIN/IIS packages?

**rejected** · 2026-11-12 · Codex government archive research · live

Action: Read the current official bulk-download index.

Outcome: The inspected index lists selected requested packages for other subjects, not SEC/CIN/IIS. No ready SEC package was found there; that is not proof none exists elsewhere.

Evidence: Catalog bulk exports are request-generated public packages, not a universal complete record-group dump.

Next step: Use a supplied API key or explicitly authorized archive request for targeted file-unit metadata.

Sources:

- <https://www.archives.gov/research/catalog/catalog-bulk-downloads>

Artifacts: `docs/research_contributions/government_archives.json`

## R000047: Could the pre-modern EDGAR transfer help recover early electronic filings?

**open** · 2026-11-12 · Codex government archive research · live

Action: Checked NARA's SEC guide and historical EDGAR retention schedule.

Outcome: Verified a1992–1996EDGAR seriesNAID12082151 and permanent public-data retention instructions. Actual filenames, digital availability and incremental coverage versus sec.gov were not verified.

Evidence: Potential gap-filling archive, not proof of a1960s ticker source.

Next step: Compare a small verified file inventory against existing EDGAR accession coverage before downloading any large package.

Sources:

- <https://www.archives.gov/research/electronic-records/sec.html>
- <https://catalog.archives.gov/id/12082151>
- <https://www.archives.gov/files/records-mgmt/rcs/schedules/independent-agencies/rg-0266/n1-266-96-002_sf115.pdf>

Artifacts: `docs/research_contributions/government_archives.json`

## R000048: Does the 1971 public I-1 ticker-bearing release establish that readable machine data survives today?

**verified** · 2026-11-12 · Codex government archive research · live

Action: Found and read the official NARA internal-disposal schedule N2-266-93-001 and its1992 worksheet; checked the listed file labels.

Outcome: No. NARA documented disposal of damaged, undocumented, incomplete or duplicate IIS tapes after a preservation review. The worksheet includes I-1-related labels and the original Final Master. Some records were extracted/preservation-copied or retained in another version, so this is not proof that all I-1 data were lost.

Evidence: Historical existence, public-release status and series preservation do not guarantee that a specific readable release/codebook survives. Current NARA series619529 still exists; the actual retained file inventory is decisive.

Next step: Ask for the retained I-1 summary/stock-identification record copy and valid documentation, not merely the disposed tape volume; keep recovery status unresolved until actual records are inspected.

Sources:

- <https://www.archives.gov/files/records-mgmt/rcs/schedules/independent-agencies/rg-0266/n2-266-93-001_sf115.pdf>

Artifacts: `docs/research_contributions/government_archives.json`

## R000049: Can the official SEC FTD archive now be downloaded directly from this runtime?

**blocked** · 2026-11-12 · Codex source acquisition · live

Action: Sent one bounded HTTPS GET to the verified October 2026 first-half ZIP with the configured SEC User-Agent; recorded only non-secret status metadata.

Outcome: ConnectionError; no official archive bytes downloaded.

Evidence: ["data/raw/continuation/direct_attempts.json"]

Next step: Retry only when the network environment changes, or import a user-obtained official ZIP. Do not describe DNS failure as source nonexistence.

Sources:

- <https://www.sec.gov/files/data/fails-deliver-data/cnsfails202610a.zip>

Artifacts: `docs/research_contributions/source_acquisition.json`

## R000050: Can legacy FINRA effective dates be refreshed with one bounded direct request?

**blocked** · 2026-11-12 · Codex source acquisition · live

Action: Sent one small POST requesting five records for 2026-11-10.

Outcome: ConnectionError; no live FINRA rows downloaded. Browser retrieval of API data/metadata also failed.

Evidence: ["data/raw/continuation/direct_attempts.json"]

Next step: Treat the existing 34,430 announcement-only records as unconfirmed until effective dates are successfully reacquired.

Sources:

- <https://api.finra.org/data/group/otcMarket/name/otcDailyList>
- <https://api.finra.org/metadata/group/otcMarket/name/otcDailyList>

Artifacts: `docs/research_contributions/source_acquisition.json`

## R000051: Does FINRA's Public dataset designation mean anonymous API access?

**verified** · 2026-11-12 · Codex source acquisition · live

Action: Compared official OTC Daily List dataset section with official API credential and OAuth documentation.

Outcome: The dataset lists Public/Firm/Organization API credential types, while the documentation states that API requests require a credential. Public is a credential tier; anonymous access must not be promised from that label. No authentication failure was observed locally because requests failed at connection level.

Evidence: ["Official sections OTC Daily List (around line 2180), Creating an API Credential (around line 346), Authorization (around line 512)."]

Next step: Qualify no-key claims in project documentation. Keep official web/text archive availability distinct from supported API authentication; do not create accounts or accept terms automatically.

Sources:

- <https://developer.finra.org/docs>

Artifacts: `docs/research_contributions/source_acquisition.json`

## R000052: Can gaming-wall-street/cns-fails-sec supply a freely downloadable raw-data mirror?

**rejected** · 2026-11-12 · Codex source acquisition · live

Action: Inspected repository tree and maintainer README/notebook.

Outcome: The repository provides downloader/sanitizer notebooks, not a committed full raw-data corpus. Its documented embedded-pipe description defects provide a concrete parser-quality lead. A broad mirror download was not available from its root tree.

Evidence: ["Public README documents literal pipes in historical descriptions including BAM| ENTMT INC; no punctuation correction has been assumed in this project."]

Next step: Use the defect pattern to improve parsing; do not claim that downloader code is an independently curated historical security master.

Sources:

- <https://github.com/gaming-wall-street/cns-fails-sec>
- <https://github.com/gaming-wall-street/cns-fails-sec/blob/main/README.md>
- <https://raw.githubusercontent.com/gaming-wall-street/cns-fails-sec/main/download-and-sanitize-cnsfails.ipynb>

Artifacts: `docs/research_contributions/source_acquisition.json`

## R000053: Can an approved text-fetch tool transfer exact binary/text bytes without relying on whitespace-normalized extraction?

**verified** · 2026-11-12 · Codex source acquisition · live

Action: Fetched GitHub's documented blob API JSON through TinyFish; decoded the base64 payload offline and verified the Git blob SHA-1 framing.

Outcome: Downloaded an exact 3,686,910-byte SEC-attributed TXT fixture and matching 1,306,890-byte ZIP fixture from a pinned dinghino/stocks-historical-data commit. Exact mirror bytes verified; official SEC authenticity remains unverified.

Evidence: ["data/raw/continuation/ftd_fixture_manifest.json", "data/raw/continuation/ftd_zip_fixture_manifest.json"]

Next step: Reuse this exact-byte transport only for public, attributed, bounded files; verify hashes and content semantics before ingestion.

Sources:

- <https://api.github.com/repos/dinghino/stocks-historical-data/git/trees/master?recursive=1>
- <https://api.github.com/repos/dinghino/stocks-historical-data/git/blobs/d39de836370a2511d2b682c602637e907d29a05f>
- <https://api.github.com/repos/dinghino/stocks-historical-data/git/blobs/24b813a8edf07d3bc51d160a95842c859640b519>

Artifacts: `docs/research_contributions/source_acquisition.json`

## R000054: Does a mirror fixture's April 2021 filename prove it contains April observations?

**rejected** · 2026-11-12 · Codex source acquisition · live

Action: Inspected both ZIP member names and parsed settlement dates, and compared TXT versus ZIP payloads after newline normalization.

Outcome: Rejected the filename-based inference: cnsfails202104a.zip contains cnsfails202103a.txt; 58,538 valid observations cover 2021-03-01 through 2021-03-12 and 11,975 symbols, with two rejected rows. TXT and ZIP member match after CRLF normalization. The archive-period guard rejects an April claim. No production import.

Evidence: ["data/raw/continuation/ftd_fixture_validation.json", "data/raw/continuation/cnsfails202104a_mirror_fixture.zip", "data/raw/continuation/cnsfails202104a_mirror_fixture.txt"]

Next step: Keep this sample as a quarantine/canary fixture; do not attribute the repository's outer-label error to SEC without independent source verification.

Sources:

- <https://github.com/dinghino/stocks-historical-data/blob/2554e1896b7446c2165fcefdc0c06e0584f57ea1/tests/mocks/source/cnsfails202104a.zip>
- <https://github.com/dinghino/stocks-historical-data/blob/2554e1896b7446c2165fcefdc0c06e0584f57ea1/tests/mocks/expected/cnsfails202104a.txt>

Artifacts: `docs/research_contributions/source_acquisition.json`

## R000055: Could valid FTD identity observations be lost because descriptions contain literal pipes?

**verified** · 2026-11-12 · Codex source acquisition · live

Action: Added conservative recovery using the first four structural fields and final numeric/missing price, retaining the interior raw pipe text; ambiguous extra fields remain rejected.

Outcome: Implemented row-level parse_quality and recovered-description counts; no guessed exclamation marks or corrected company names. Added regression tests.

Evidence: ["src/ticker_afterlife/sources/ftd.py", "scripts/backfill_ftd.py", "tests/test_ftd.py"]

Next step: Track recovered rows separately when real archives are collected and manually review rare formats. Keep original archive bytes.

Sources:

- <https://github.com/gaming-wall-street/cns-fails-sec/blob/main/README.md>

Artifacts: `docs/research_contributions/source_acquisition.json`

## R000056: Do date checks recognize the actual legacy SEC quarterly archive spelling?

**verified** · 2026-11-12 · Codex source acquisition · live

Action: Compared the maintainer's source paths and official archive index with archive_period regex; added optional underscore recognition.

Outcome: Fixed cnsp_sec_fails_2004q1.zip and legacy monthly underscore names so out-of-period rows cannot bypass date validation. Ten FTD tests pass after all changes.

Evidence: ["src/ticker_afterlife/sources/ftd.py", "tests/test_ftd.py"]

Next step: Use actual index-discovered archive URLs; do not construct all historical paths from one prefix.

Sources:

- <https://www.sec.gov/data-research/sec-markets-data/fails-deliver-data>
- <https://raw.githubusercontent.com/gaming-wall-street/cns-fails-sec/main/download-and-sanitize-cnsfails.ipynb>

Artifacts: `docs/research_contributions/source_acquisition.json`

## R000057: Is there a currently available attributed bulk FTD mirror beyond small GitHub fixtures?

**open** · 2026-11-12 · Codex source acquisition · live

Action: Verified XOOMAR's Hugging Face dataset card and fetched repository tree metadata; attempted only the first 100 dataset-server rows.

Outcome: Metadata confirms a 1,492,753,771-byte CSV and an SEC-origin/public-domain attribution claim. Card coverage is 2010-01-04 to 2026-10-14. The bounded 100-row API returned HTTP 502, so no row sample or bulk data was collected. Metadata does not prove completeness or primary authenticity.

Evidence: ["data/raw/continuation/hf_ftd_metadata.json"]

Next step: Investigate supported chunked/Parquet access and validate a bounded sample against official raw archives before any bulk merge. Do not download 1.49GB merely to claim more data.

Sources:

- <https://huggingface.co/datasets/XOOMAR/sec-fails-to-deliver/blob/main/README.md>
- <https://huggingface.co/api/datasets/XOOMAR/sec-fails-to-deliver/tree/main>
- <https://datasets-server.huggingface.co/rows?dataset=XOOMAR%2Fsec-fails-to-deliver&config=default&split=train&offset=0&length=100>

Artifacts: `docs/research_contributions/source_acquisition.json`

## R000058: Does datamule provide a usable older 2004+ FTD mirror?

**open** · 2026-11-12 · Codex source acquisition · live

Action: Found the publisher's older PyPI documentation advertising a 1.3GB FTD dataset since 2004 and inspected its current public repository.

Outcome: Promising older bulk-data claim, but no current exact downloadable dataset URL/hash or bounded row sample verified in this task. Not counted as acquired data.

Evidence: ["Older maintainer package documentation says download_dataset(dataset='ftd') and warns bulk datasets may become stale."]

Next step: Locate current maintainer dataset manifest and licensing/provenance, then inspect a small file; avoid assuming a two-year-old package description is an available current dataset.

Sources:

- <https://pypi.org/project/datamule/0.339/>
- <https://github.com/john-friedman/datamule-python>

Artifacts: `docs/research_contributions/source_acquisition.json`

## R000059: Did removing issuer leakage also remove evaluation bias?

**verified** · 2026-11-12 · Codex evaluation audit · live

Action: Reviewed the prior within-issuer-fold splitter and constructed a complete nine-issuer, 81-pair fixture to compare input and scored label prevalence.

Outcome: The legacy splitter scores 27 of 81 pairs: all nine positives but only 18 of 72 negatives. Positive prevalence rises from 11.11% in the fixture to 33.33% in the scored subset. This is selection bias even though endpoint issuers do not leak into training.

Evidence: ["src/ticker_afterlife/ml.py: issuer_folds", "docs/research_contributions/evaluation_experiment.json", "tests/test_evaluation_continuation.py: test_legacy_selection_is_explicit_and_full_split_is_deterministic"]

Next step: Use complete pair scoring for new results; keep the old selected-population mode explicitly available only to reproduce the earlier result.

Artifacts: `docs/research_contributions/evaluation.json`

## R000060: Can every labeled pair be evaluated while both endpoint issuers remain unseen during training?

**verified** · 2026-11-12 · Codex evaluation audit · live

Action: Implemented unordered issuer-fold-pair holdouts. Cross-fold pairs hold out the union of their endpoint folds; same-fold pairs hold out one fold. Every pair belongs to exactly one test split.

Outcome: The nine-issuer fixture scores all 81 pairs exactly once in six fitted splits, preserves label prevalence, and has no train/test endpoint overlap. Five issuer folds require at most 15 nonempty fitted splits. Runtime assertions enforce exact coverage and issuer exclusion.

Evidence: ["src/ticker_afterlife/ml.py: issuer_pair_folds and evaluate", "tests/test_evaluation_continuation.py", "scripts/evaluate.py: name_model_validation.json output"]

Next step: Run the real-data evaluation with bounded thread counts and compare models on identical splits. Report pair and issuer training fractions because same-fold and cross-fold splits use different training sizes.

Sources:

- <https://pmc.ncbi.nlm.nih.gov/articles/PMC4364066/>
- <https://staff.cs.utu.fi/~aatapa/software/RLScore/tutorial_kronecker.html>

Artifacts: `docs/research_contributions/evaluation.json`

## R000061: Could padded or numeric CIK spellings silently defeat issuer separation?

**verified** · 2026-11-12 · Codex evaluation audit · live

Action: Canonicalized endpoint CIKs for splitting and added a regression using 0000000001 on one endpoint and 1.0 on the other.

Outcome: Aliases are assigned to the same issuer fold. Missing, blank or nonpositive/noninteger endpoint identifiers fail validation instead of becoming separate pseudo-issuers.

Evidence: ["src/ticker_afterlife/ml.py: _issuer_fold_assignments", "tests/test_evaluation_continuation.py: test_cik_aliases_cannot_cross_split_boundary"]

Next step: Preserve source identifier spelling for provenance, but use canonical identifiers consistently in evaluation and identity joins.

Sources:

- <https://www.sec.gov/submit-filings/filer-support-resources/how-do-i-guides/understand-utilize-edgar-cik-cik-confirmation-code-ccc>

Artifacts: `docs/research_contributions/evaluation.json`

## R000062: Does complete scoring establish production precision or prove correct ticker histories?

**verified** · 2026-11-12 · Codex evaluation audit · live

Action: Separated evaluation coverage, sampled-pair prevalence, weak labels, issuer identity and historical/security identity in the evaluation report and machine-readable diagnostics.

Outcome: Complete scoring fixes one selection mechanism but does not make the deliberately sampled pair corpus representative. Different CIKs can belong to a reorganization or related legal entities; correct issuer-name matching does not validate share classes, effective boundaries or facts available at the historical time.

Evidence: ["scripts/evaluate.py report caveats", "src/ticker_afterlife/ml.py: evaluate validation metadata", "docs/AUDIT.md: material limitations"]

Next step: Build an independently labeled, entity-centered benchmark with confirmed ticker periods, security lines, reorganizations and unresolved cases; report calibration and abstention separately.

Sources:

- <https://arxiv.org/abs/2404.05622>
- <https://joss.theoj.org/papers/10.21105/joss.05619>

Artifacts: `docs/research_contributions/evaluation.json`

## R000063: Can temporal entity resolution or cold-start pairwise validation be presented as a new algorithm?

**rejected** · 2026-11-12 · Codex evaluation audit · live

Action: Checked primary research on temporal records, temporal entity-resolution datasets, entity-centered evaluation and pairwise learning with unseen endpoints.

Outcome: Rejected a blanket algorithm-novelty claim. Temporal linkage was studied in a 2011 VLDB paper; temporal benchmark construction and full cold-start pair prediction also have prior literature. A defensible project contribution is a transparent financial-domain evidence dataset, reproducible audits and a properly scoped benchmark, subject to further prior-art checking.

Evidence: ["Primary abstracts and methods inspected on 2026-11-12", "docs/research_contributions/evaluation.md: prior-art notes"]

Next step: Describe any proposed advance as an application or research hypothesis until a focused prior-art search and independent experiments support a narrower novelty claim.

Sources:

- <https://www.vldb.org/pvldb/vol4/p956-li.pdf>
- <https://arxiv.org/abs/1806.07524>
- <https://pmc.ncbi.nlm.nih.gov/articles/PMC4364066/>
- <https://arxiv.org/abs/2404.05622>

Artifacts: `docs/research_contributions/evaluation.json`

## R000064: Would measuring damage from naive ticker joins make the project more useful than another name-matching score?

**open** · 2026-11-12 · Codex evaluation audit · live

Action: Proposed a counterfactual join-error benchmark using independently verified recycled tickers and controls, comparing naive ticker-only joins with date-aware identity joins.

Outcome: Open research idea, not implemented and not novelty-certified. Potential outcomes include false cross-company joins, artificial price jumps, contaminated training labels and missing-security bias, measured without claiming profitable trading performance.

Evidence: ["Existing S/GM/DELL gold cases are starting examples, not an adequate benchmark", "docs/research_contributions/evaluation.md: proposed experiments"]

Next step: Obtain permitted price observations and at least 100 independently verified ticker transitions plus stable controls; predefine outcomes and freeze the holdout before improving the resolver.

Sources:

- <https://arxiv.org/abs/2404.05622>

Artifacts: `docs/research_contributions/evaluation.json`

## R000065: Could a two-clock benchmark distinguish historical truth from what was knowable at the time?

**open** · 2026-11-12 · Codex evaluation audit · live

Action: Proposed retaining effective/settlement time separately from publication, retrieval and first-known evidence time, then evaluating queries under a knowledge cutoff.

Outcome: Open design hypothesis. It would directly expose lookahead from later filing metadata or delayed published archives, but current retrospective inputs often lack reliable first-publication timestamps, so missing knowledge time must remain unknown.

Evidence: ["src/ticker_afterlife/api.py: resolve documentation", "docs/AUDIT.md: effective dates and availability limitations"]

Next step: Prototype a small prospective append-only observation set with trustworthy publication/retrieval evidence; compare retrospective and knowledge-cutoff resolution without backdating discovery.

Sources:

- <https://www.vldb.org/pvldb/vol4/p956-li.pdf>
- <https://arxiv.org/abs/1806.07524>

Artifacts: `docs/research_contributions/evaluation.json`

## R000066: Should future validation hold out corporate families as well as filer CIKs?

**open** · 2026-11-12 · Codex evaluation audit · live

Action: Identified that separate CIKs can share corporate names or reorganization lineage even when no exact CIK appears in both train and test sets.

Outcome: Open robustness test. CIK-disjoint validation measures unseen filers, not necessarily unseen business families or securities. Grouping by name alone would introduce a new circular labeling rule rather than solve this reliably.

Evidence: ["src/ticker_afterlife/ml.py: make_pairs weak-negative warning", "docs/AUDIT.md: issuer versus security distinctions"]

Next step: Curate a separate verified family/reorganization map and compare issuer-held-out and family-held-out results; do not infer ground-truth families solely from the same name features under evaluation.

Sources:

- <https://www.sec.gov/submit-filings/filer-support-resources/how-do-i-guides/understand-utilize-edgar-cik-cik-confirmation-code-ccc>
- <https://arxiv.org/abs/2404.05622>

Artifacts: `docs/research_contributions/evaluation.json`

## R000067: Does the CSI stock master contain accessible retired-symbol metadata, despite a premium delisted-price service?

**verified** · 2026-11-12 · Codex CSI access research · live

Action: Opened the publisher factsheet directory and followed its NYSE stock link; then extracted the rendered HTML with TinyFish.

Outcome: Ordinary web extraction showed only navigation, but rendered HTML exposed 100 records and a total of 17,159. Many records had blank active flags, and an exact public CSV link was present. The initial empty extraction was a tool/format dead end, not evidence that the source lacked data.

Evidence: ["data/raw/continuation/csi/nyse_page1_extracted.html"]

Next step: Follow publisher-linked CSV and verify full row counts and dates.

Sources:

- <https://apps.csidata.com/FactsheetListing.aspx>
- <https://apps.csidata.com/factsheets.php?exchangeid=NYSE&format=html&type=stock>

Artifacts: `docs/research_contributions/csi_access.json`

## R000068: Can the complete public NYSE, Nasdaq+OTC and AMEX metadata rosters be collected without a paid account?

**verified** · 2026-11-12 · Codex CSI access research · live

Action: Fetched the exact publisher-linked CSV URLs with TinyFish text extraction, preserved extracted CSVs locally, and recorded hashes/transport metadata.

Outcome: Retrieved 17,159 NYSE, 39,648 NASDAQ+OTC, and 1,870 AMEX vendor records, totaling 58,677. These are three vendor legacy-exchange buckets, not an exhaustive current US exchange roster. Prior CSV-access failures were overcome through a successful public extraction route; the reason earlier attempts failed is not established.

Evidence: ["data/raw/continuation/csi/nyse_extracted.csv", "data/raw/continuation/csi/nasdaq_extracted.csv", "data/raw/continuation/csi/amex_extracted.csv", "data/release/csi_evidence.manifest.json"]

Next step: Use as attributed vendor inventory, preserve raw spellings, and review unsupported preferred-share symbols.

Sources:

- <https://apps.csidata.com/factsheets.php?type=stock&format=csv&exchangeid=NYSE>
- <https://apps.csidata.com/factsheets.php?type=stock&format=csv&exchangeid=NASDAQ>
- <https://apps.csidata.com/factsheets.php?type=stock&format=csv&exchangeid=AMEX>

Artifacts: `docs/research_contributions/csi_access.json`

## R000069: Can CSI StartDate and EndDate be interpreted as dates when the attached ticker belonged to the attached company?

**rejected** · 2026-11-12 · Codex CSI access research · live

Action: Compared CSI's SITC series start with a dated primary exchange corporate-action notice and CSI's own explanation of factsheet start dates.

Outcome: CSI attaches SITC to a series starting 1993-02-02, whereas MIAX documents DDR to SITC effective 2018-10-12. CSI describes factsheet start dates as series starts. Therefore these fields cannot establish historical ticker-use intervals. The safe evidence export leaves identity dates blank and preserves vendor raw dates separately.

Evidence: ["data/raw/continuation/csi/nyse_manifest.json", "src/ticker_afterlife/sources/csi.py", "tests/test_csi.py"]

Next step: Recover actual rename boundaries from independently dated actions rather than coverage metadata.

Sources:

- <https://www.miaxglobal.com/alerts/2018/10/11/miax-options-and-miax-pearl-corporate-action-alert-ddr-corporation-ddr-name-and-0>
- <https://www.csidata.com/techjournal/csinews/200502/page01.html>

Artifacts: `docs/research_contributions/csi_access.json`

## R000070: Are valid ISO date strings necessarily historically plausible?

**verified** · 2026-11-12 · Codex CSI access research · live

Action: Inspected the oldest vendor dates and checked the two NYSE Ares Acquisition Corporation II records against the issuer's SEC filing.

Outcome: AACT and AACT.UN have CSI StartDate 1925-09-24. The issuer's 8-K reports an IPO consummated 2023-04-25. These dates pass ISO and ordering checks but are unsafe historical evidence. The two records are retained as undated inventory with extreme-date review flags, not silently corrected to a guessed year.

Evidence: ["data/raw/continuation/csi/nyse_manifest.json", "tests/test_csi.py"]

Next step: Develop a corroboration-based historical date plausibility audit using verified corporate actions and IPO evidence.

Sources:

- <https://www.sec.gov/Archives/edgar/data/1853138/000119312523131030/d505240d8k.htm>

Artifacts: `docs/research_contributions/csi_access.json`

## R000071: Can vendor-local IDs help preserve ticker reuse without pretending they are CIKs or globally permanent security identifiers?

**verified** · 2026-11-12 · Codex CSI access research · live

Action: Compared multiple CSI records carrying the same DPS symbol.

Outcome: CSI 1001 names Dr Pepper/7up; CSI 15382 names Dawson Production Services. The adapter preserves both as CSI-prefixed vendor-local records with no guessed CIK or exact ticker interval. Vendor ID permanence itself remains unverified.

Evidence: ["data/raw/continuation/csi/nyse_manifest.json", "tests/test_csi.py"]

Next step: Use local vendor-ID links as a separate graph layer, corroborated before identity promotion.

Sources:

- <https://apps.csidata.com/factsheets.php?type=stock&format=csv&exchangeid=NYSE>

Artifacts: `docs/research_contributions/csi_access.json`

## R000072: How much safe inventory evidence does this source add, and which rows require review?

**verified** · 2026-11-12 · Codex CSI access research · live

Action: Implemented a strict CSV adapter and complete-three-roster publication command, with offline regression tests and explicit row quarantine.

Outcome: Eight tests passed. Initial validated export contains 56,524 vendor records, 49,932 canonical symbols, 39,598 vendor-inactive flags and 13,605 symbols absent the then-current 64,531-symbol universe. Quarantined 2,153 records, chiefly unsupported plus-format symbols and six non-US/non-equity current-scope rows. Inactive flags are unconfirmed vendor claims, not verified delistings. All canonical identity date/CIK fields are blank.

Evidence: ["src/ticker_afterlife/sources/csi.py", "scripts/backfill_csi.py", "tests/test_csi.py", "data/release/csi_evidence.parquet", "data/release/csi_evidence.manifest.json", "data/raw/quarantine/csi_inventory.parquet"]

Next step: Parent should add the evidence file to historical aggregation and compare universe counts without changing identity periods.

Sources:

- <https://apps.csidata.com/FactsheetListing.aspx>

Artifacts: `docs/research_contributions/csi_access.json`

## R000073: Does public metadata access establish permission to redistribute the complete vendor roster?

**open** · 2026-11-12 · Codex CSI access research · live

Action: Read the publisher directory's access and copyright statements without accepting terms or creating an account.

Outcome: The directory distinguishes premium delisted price service from public factsheet links and carries an all-rights-reserved notice. No clear general redistribution grant for the full metadata roster was verified. This is an unresolved permission question, not a claim that reuse is prohibited.

Evidence: ["docs/SOURCE_REVIEW.md"]

Next step: Keep existing project publication restrictions; confirm the applicable metadata terms before any public bulk redistribution.

Sources:

- <https://apps.csidata.com/FactsheetListing.aspx>

Artifacts: `docs/research_contributions/csi_access.json`

## R000074: Can a governmental archived mapping still assign the wrong issuer?

**corrected** · 2026-11-12 · Codex integration · live

Action: Checked restored directory claims against Google's and Hertz's primary corporate filings, then quarantined the source for identity voting.

Outcome: The cached 2017-2018 directory carried stale pre-reorganization CIKs. Its 6,256 runs remain disputed evidence with claimed_cik, while authoritative identity rows no longer use them.

Evidence: See linked generated artifacts and source-specific contribution records.

Limitations: Source quarantine is conservative; it does not establish that every old mapping is wrong.

Next step: Validate a stratified primary-adjudicated sample before allowing any subset back into votes.

Sources:

- <https://www.sec.gov/Archives/edgar/data/1652044/000165204417000008/goog10-kq42016.htm>
- <https://www.sec.gov/Archives/edgar/data/1364479/000136447917000008/herc2016form10-k.htm>

Artifacts: `data/state/source_assessments.json`, `data/release/quarantined_source_claims.parquet`

Corrects/supersedes: R000027

## R000075: Can quarantining a source in the identity build leave contamination elsewhere?

**implemented** · 2026-11-12 · Codex integration · live

Action: Inspected model-label construction and discovery observation endpoints separately and added policy-aware exclusions with regression tests.

Outcome: Quarantined directory rows are excluded from ML training-label construction and cannot extend identity_last_observed_date. Disputed document facts remain visible in the separate evidence envelope.

Evidence: See linked generated artifacts and source-specific contribution records.

Limitations: Future data consumers also need to respect source eligibility; the public source label alone is not a trust decision.

Artifacts: `scripts/evaluate.py`, `src/ticker_afterlife/inventory.py`, `tests/test_research_continuation.py`

## R000076: Can verified corporate facts replace synthetic filing-window boundaries for specific CIK pairs?

**implemented** · 2026-11-12 · Codex integration · live

Action: Added four ticker-scoped primary references for three legal reorganizations and retained raw claims, old/new CIKs, effective-date semantics and filing URLs.

Outcome: DIS uses old CIK1001039 before2019-03-20 and new1744489 after; GOOG/GOOGL use Alphabet1652044 after2015-10-02; HTZ uses1657853 after2016-06-30 for the scoped issuer transition. Sample live resolver checks match these facts.

Evidence: See linked generated artifacts and source-specific contribution records.

Limitations: Corporate effectiveness is not automatically the first trading session. These are narrowly scoped issuer corrections, not complete security lifetimes.

Sources:

- <https://www.sec.gov/Archives/edgar/data/1744489/000095015719000301/form8k-12b.htm>
- <https://www.sec.gov/Archives/edgar/data/1652044/000119312515336577/d82837d8k12b.htm>
- <https://www.sec.gov/Archives/edgar/data/1657853/000110465916131559/a16-14596_18k.htm>

Artifacts: `data/reference/verified_issuer_transitions.csv`, `tests/test_verified_transitions.py`

## R000077: Does a synthetic transition affect only the inferred predecessor span?

**corrected** · 2026-11-12 · Codex integration · live

Action: Traced the first-filing-minus90-day split and propagated its provenance to both sides unless an explicitly verified primary correction supersedes it.

Outcome: The new release flags276 filing-heuristic periods, rather than hiding an invented successor start behind high confidence. Confidence caps remain enforced.

Evidence: See linked generated artifacts and source-specific contribution records.

Limitations: This makes the approximation honest; it does not turn unknown legal-entity dates into ground truth.

Artifacts: `src/ticker_afterlife/build.py`, `docs/DATA_QUALITY.md`

## R000078: Should a unique but zero-confidence candidate be returned as ordinary ok?

**implemented** · 2026-11-12 · Codex integration · live

Action: Changed resolve and audit to abstain when the sole exact candidate has nonpositive or missing confidence, retaining candidate metadata.

Outcome: Both public interfaces report uncertain for zero-confidence candidates. Two such periods remain explicitly visible in the release warnings.

Evidence: See linked generated artifacts and source-specific contribution records.

Limitations: Nonzero heuristic confidence is still not a calibrated probability.

Artifacts: `src/ticker_afterlife/api.py`, `tests/test_research_continuation.py`

## R000079: Did the new collection add genuinely new symbols or mostly overlapping records?

**verified** · 2026-11-12 · Codex integration · live

Action: Merged attributed CSI evidence and compared the broad union with the prior64,531-symbol milestone.

Outcome: The discovery universe contains78,136 symbols, a net increase of13,605. CSI's56,524 accepted records and49,932 symbols overlap existing sources substantially and are not counts of new companies.

Evidence: See linked generated artifacts and source-specific contribution records.

Limitations: CSI active/inactive flags and series dates remain vendor claims; unsupported rows are quarantined.

Sources:

- <https://apps.csidata.com/factsheets.php?type=stock&format=csv&exchangeid=NYSE>
- <https://apps.csidata.com/factsheets.php?type=stock&format=csv&exchangeid=NASDAQ>
- <https://apps.csidata.com/factsheets.php?type=stock&format=csv&exchangeid=AMEX>

Artifacts: `data/release/universe.parquet`, `data/release/csi_evidence.manifest.json`

## R000080: Can an options-operational document supply valid stock-symbol evidence?

**implemented** · 2026-11-12 · Codex integration · live

Action: Required explicit underlying-equity text and reviewed two OCC memo facts rather than accepting option-symbol headings.

Outcome: Integrated SIVB→SIVBQ effective2023-03-28 and BBBY→BBBYQ effective2023-05-03 as two attributed events and four document-evidence records. No issuer CIK was guessed.

Evidence: See linked generated artifacts and source-specific contribution records.

Limitations: Operational memos can be revised; initial inputs are factual excerpts, not original PDF byte downloads.

Sources:

- <https://infomemo.theocc.com/infomemos?number=52179>
- <https://infomemo.theocc.com/infomemos?number=52354>

Artifacts: `src/ticker_afterlife/sources/occ.py`, `data/release/occ_evidence.parquet`, `data/events/occ_symbol_changes.parquet`

## R000081: Does the complete real name-model evaluation preserve the supplied class prevalence?

**verified** · 2026-11-12 · Codex integration · live

Action: Ran15 issuer-fold-pair splits after excluding quarantined label sources; required each supplied pair to be tested once and both endpoint issuers excluded from training.

Outcome: 20,604/20,604 pairs were scored exactly once. Input/scored positive prevalence both39.48%. F1: rule0.8993, logistic0.9368, boosting0.9411 on this sampled weak-label task.

Evidence: See linked generated artifacts and source-specific contribution records.

Limitations: Training-pair fractions vary44.81%–71.09%; sampled weak labels and corporate-family overlap still prevent deployment/population-accuracy claims.

Artifacts: `data/release/name_model_validation.json`, `docs/RESULTS.md`

Corrects/supersedes: R000011

## R000082: Does good aggregate F1 settle the difficult reused-ticker problem?

**open** · 2026-11-12 · Codex integration · live

Action: Examined the hard_same_ticker subgroup and the information available to a name-only matcher.

Outcome: Only13 hard-same-ticker pairs are present; boosting accuracy there is46.15%, far weaker than aggregate metrics. This is too small and weakly labelled to establish robust transition performance.

Evidence: See linked generated artifacts and source-specific contribution records.

Limitations: Same-brand legal reorganizations need historical identifiers/events; better string matching alone cannot supply missing identity facts.

Next step: Build a larger primary-adjudicated transition/security-line benchmark before promoting the model into automated identity decisions.

Artifacts: `docs/RESULTS.md`, `docs/OPEN_QUESTIONS.md`

## R000083: Do the 18 broad name-regex smoke cases validate historical share classes?

**open** · 2026-11-12 · Codex integration · live

Action: Rechecked displayed GOOG2012 descriptions after source quarantine and compared what the gold regex actually tests.

Outcome: The broad Google-name case passes even when the description includes later ClassC wording. A correct company CIK and passing name regex do not establish historical security-class metadata.

Evidence: See linked generated artifacts and source-specific contribution records.

Limitations: Class-level temporal verification is not implemented; this remains a declared defect/limitation rather than being hidden by18/18 smoke results.

Artifacts: `docs/RESULTS.md`, `docs/OPEN_QUESTIONS.md`

## R000084: What did the continued release validate, and what warnings remain?

**verified** · 2026-11-12 · Codex integration · live

Action: Rebuilt all identity/evidence tables, exported the union and ran full tests plus real-data invariants.

Outcome: The milestone has41,469 identity periods,34,895 identity tickers,177,234 evidence rows,273,707 events and78,136 discovery symbols. The full suite passed231 tests. The invariant report has zero errors, with explicit uncertainty warnings.

Evidence: See linked generated artifacts and source-specific contribution records.

Limitations: Identity counts decreased after trust corrections. Zero invariant errors do not establish completeness, no bias or historical truth.

Artifacts: `docs/STATUS.md`, `docs/DATA_QUALITY.md`, `docs/CONTINUATION_REVIEW.md`

## R000085: How will a later Claude session preserve the same project history?

**implemented** · 2026-11-12 · Codex integration · live

Action: Created AGENTS.md and CLAUDE.md instructions, a structured append-only journal CLI, tamper-detection tests and a generated human-readable view with a dead-end index.

Outcome: Future assistants with repository access are instructed to read and append this shared record. Earlier reconstruction is marked retrospective; later corrections are linked without rewriting old claims.

Evidence: See linked generated artifacts and source-specific contribution records.

Limitations: An unrelated Claude chat does not automatically see this workspace; no other Claude session was invoked or observed reading the log.

Artifacts: `AGENTS.md`, `CLAUDE.md`, `docs/RESEARCH_JOURNAL.md`, `docs/research_log.jsonl`, `scripts/log_research.py`

## R000086: Which proposed advances are supported, and which are only ideas?

**planned** · 2026-11-12 · Codex integration · live

Action: Separated implemented source trust, validation and logging improvements from prospective security graphs, pre-EDGAR bridges, freshness models and calibration.

Outcome: The ideas register gives concrete experiments and failure criteria. A real I-1 ticker/CUSIP archival lead was documented, but its readable modern file was not obtained. No broad algorithm novelty or complete free CRSP-equivalent claim is made.

Evidence: See linked generated artifacts and source-specific contribution records.

Limitations: Promising evidence and original aggregation value are not proof of being first or groundbreaking.

Sources:

- <https://www.sec.gov/news/digest/1971/dig072271.pdf>
- <https://www.archives.gov/research/electronic-records/sec.html>

Artifacts: `docs/IDEAS.md`, `docs/OPEN_QUESTIONS.md`, `docs/PROJECT_STORY_NOTES.md`

## R000087: Can primary exchange documentation prove ticker continuity differs from security continuity within the same issuer?

**verified** · 2026-11-12 · Codex integration · live

Action: Read Nasdaq's 2014 Google Class C distribution FAQ, including the dated timeline, three CUSIPs and instructions for market-data history.

Outcome: Verified the April 3, 2014 transition: Class A GOOG becomes GOOGL; when-issued Class C GOOCV becomes regular GOOG. The same company and ticker can therefore refer to different share classes across the transition. A later Class C description must not be treated as verified GOOG 2012 metadata.

Evidence: [{"cusip": "38259P508", "date": "2014-04-03", "new_ticker": "GOOGL", "old_ticker": "GOOG", "security_class": "Class A"}, {"cusip": "38259P706", "date": "2014-04-03", "new_ticker": "GOOG", "old_ticker": "GOOCV", "security_class": "Class C"}, {"cusip": "38259P128", "date": "2014-03-27 through 2014-04-02", "security_class": "Class A ex-distribution when-issued", "ticker": "GOOAV"}]

Limitations: These document facts are logged as a security-layer seed, not inserted as an indefinite CUSIP ownership span. Later Alphabet reorganization changes and other share events still need independent evidence.

Next step: Build a separately validated security-line ledger before returning class-level historical identities; retain the current issuer resolver's scope explicitly.

Sources:

- <https://nasdaqtrader.com/content/GOOGfaqs.pdf>

Artifacts: `docs/CONTINUATION_REVIEW.md`, `docs/OPEN_QUESTIONS.md`

## R000088: Is the Quotelinks delisting CSV actually retrievable despite the generic web tool rejecting its content type?

**verified** · 2026-11-12 · Codex vendor validation · live

Action: Opened the publisher report, observed the CSV application/octet-stream rendering failure, then retrieved the same public CSV with TinyFish text extraction.

Outcome: The complete 478-row, 14-column reference was acquired. A tool rendering limitation was not a dead source. Raw claims and an extraction/hash manifest were preserved outside production inputs.

Evidence: {"columns": 14, "first_claimed_date": "2021-10-21", "last_claimed_date": "2026-10-05", "license_scope": "Publisher permits research and teaching with Quotelinks credit and report link; no broader open license inferred.", "manifest": "data/holdouts/quotelinks_manifest.json", "missing_outcome_links": 3, "raw_file": "data/holdouts/quotelinks_delistings_extracted.csv", "rows": 478}

Next step: Keep this selected large-company source as an attributed external reference, never an exhaustive universe or automatic identity input.

Sources:

- <https://www.quotelinks.com/delisted-stocks-report.html>
- <https://www.quotelinks.com/datasets/delisted-companies-1b.csv>

Artifacts: `docs/research_contributions/vendor_validation.json`

## R000089: Can the secondary CSV be treated as exact last-trading-day ground truth?

**verified** · 2026-11-12 · Codex vendor validation · live

Action: Compared SPLK's CSV date with Nasdaq corporate-action alert ECA2024-132 and Cisco's completion announcement.

Outcome: Quotelinks claims 2024-03-14; Nasdaq explicitly states last trading date 2024-03-15, merger close 2024-03-18, and suspension effective 2024-03-19. The raw claim remains unchanged; separate primary adjudication records the conflict. Unlike event dates cannot be scored as interchangeable boundary errors.

Evidence: {"adjudication_file": "data/holdouts/primary_adjudications.csv", "primary_last_trade": "2024-03-15", "primary_merger_close": "2024-03-18", "primary_suspension": "2024-03-19", "publisher_last_trade": "2024-03-14"}

Next step: Build typed event-date contracts and independently adjudicate a random or stratified sample before estimating date accuracy.

Sources:

- <https://www.quotelinks.com/datasets/delisted-companies-1b.csv>
- <https://www.nasdaqtrader.com/TraderNews.aspx?id=ECA2024-132>
- <https://newsroom.cisco.com/c/r/newsroom/en/us/a/y2024/m03/cisco-completes-acquisition-of-splunk.html>

Artifacts: `docs/research_contributions/vendor_validation.json`

## R000090: Do other primary notices corroborate the CSV, and can primary adjudications remain held out?

**verified** · 2026-11-12 · Codex vendor validation · live

Action: Verified ATVI and SGEN notices and implemented an offline diagnostic evaluator with a separate primary overlay and a source-leakage guard.

Outcome: ATVI's 2023-10-12 and SGEN's 2023-12-13 last-trade dates agree with the CSV. Three deliberately selected primary checks include one disagreement; this does not estimate the source-wide error rate. No reference or adjudication was used for identity building, boundary fitting or model training.

Evidence: {"adjudicated_symbols": ["SPLK", "ATVI", "SGEN"], "diagnostic_output": "data/validation/quotelinks_boundary_diagnostics.csv", "evaluator": "scripts/evaluate_delistings.py", "primary_date_conflicts": 1, "summary": "data/validation/quotelinks_boundary_summary.json", "tests_at_implementation": "8 passed"}

Next step: Expand independently verified cases while preserving source holdout and avoiding claims of unseen-issuer validation. Investigate public Nasdaq alert archives as a dated ticker/CUSIP source.

Sources:

- <https://nasdaqtrader.com/TraderNews.aspx?id=ECA2023-588>
- <https://www.nasdaqtrader.com/TraderNews.aspx?id=ECA2023-721>
- <https://www.nasdaqtrader.com/TraderNews.aspx?id=ECA2024-132>

Artifacts: `docs/research_contributions/vendor_validation.json`

## R000091: Does withholding a source automatically make its evaluation independent and representative?

**verified** · 2026-11-12 · Codex vendor validation · live

Action: Compared the 478 canonical symbols with existing Quant-Lodge and royelee references and reviewed the publisher's universe and upstream sources.

Outcome: Eight symbols overlap Quant-Lodge and 167 overlap royelee; no identical ticker/claimed-date pairs were found in royelee. Quotelinks selects recent companies above $1bn and uses EODHD prices plus mixed outcome sources. Source withholding differs from unseen-issuer validation, and source ancestry still needs checking.

Evidence: {"quantlodge_symbol_overlap": 8, "reference_symbols": 478, "royelee_same_ticker_date_overlap": 0, "royelee_symbol_overlap": 167, "scope": "Common stocks and ADRs, final market cap above $1bn, last US-exchange trading day since October 2021; funds and SPACs excluded."}

Next step: Report descriptive boundary/name diagnostics rather than population accuracy; document selection bias and any shared upstream data.

Sources:

- <https://www.quotelinks.com/delisted-stocks-report.html>
- <https://github.com/Quant-Lodge/ticker-reference-data>
- <https://github.com/royelee/delist-detection>

Artifacts: `docs/research_contributions/vendor_validation.json`

## R000092: Can an archived government ticker directory be treated as authoritative point-in-time issuer truth?

**corrected** · 2026-11-12 · Codex / identity semantics review · live

Action: Compared restored 2017-2018 Google and Hertz mappings with primary successor filings.

Outcome: The directory selected old Google CIK 1288776 and old Hertz CIK 1364479 after documented successor transactions. The source was quarantined from authoritative votes while its raw claims were retained. The previous decision to restore it as trusted history was corrected.

Evidence: The pre-correction release assigned GOOG/GOOGL and HTZ to predecessor CIKs during 2017-08-28 through 2018-05-04, despite Alphabet's 2015 reorganization and Hertz's 2016 split. Zero-confidence rows still returned status ok before the continuation fix.

Limitations: Counterexamples disprove blanket source trust, not every individual row. Capture time and issuer validity time are distinct.

Next step: Validate a stratified sample before restoring any authoritative source votes.

Sources:

- <https://www.sec.gov/Archives/edgar/data/1652044/000165204417000008/goog10-kq42016.htm>
- <https://www.sec.gov/Archives/edgar/data/1364479/000136447917000008/herc2016form10-k.htm>

Artifacts: `data/state/source_assessments.json`, `src/ticker_afterlife/build.py`, `docs/research_contributions/identity_semantics.json`

Corrects/supersedes: R000027

## R000093: Did flagging only one side of a filing-history split protect Disney's reconstructed ownership date?

**implemented** · 2026-11-12 · Codex / identity semantics review · live

Action: Inspected Old Disney and New Disney primary 8-K filings and compared them with the existing DIS spans.

Outcome: The release had moved DIS to CIK 1744489 in May 2018 with confidence 1, but the legal transition occurred on 2019-03-20. Both sides of synthetic filing-window splits now carry heuristic provenance. A strictly scoped primary transition reference corrects the documented pair.

Evidence: The filings identify Old Disney and New Disney, the 2019-03-20 merger and its 12:01 a.m. Eastern effective time. Registration activity in 2018 was not the same event.

Limitations: Corporate effectiveness is not automatically a first regular trading session. The earliest-event header can refer to another transaction.

Next step: Extend curated corrections only with primary evidence and explicit date meaning.

Sources:

- <https://www.sec.gov/Archives/edgar/data/1744489/000095015719000301/form8k-12b.htm>
- <https://www.sec.gov/Archives/edgar/data/1001039/000095015719000307/form8k.htm>

Artifacts: `data/reference/verified_issuer_transitions.csv`, `tests/test_verified_transitions.py`, `docs/research_contributions/identity_semantics.json`

## R000094: Can documented issuer transitions be corrected without globally guessing links between similar names?

**implemented** · 2026-11-12 · Codex / identity semantics review · live

Action: Implemented a primary reference table scoped to a ticker and two documented CIKs, applied after the filing-window heuristic.

Outcome: Four ticker records cover three legal transactions: DIS on 2019-03-20, GOOG/GOOGL on 2015-10-02, and HTZ on 2016-06-30. Original and pre-override CIKs are preserved. Unrelated recycled-ticker issuers and suspect wrong-name claims are excluded from the override.

Evidence: Reference validation checks exact CIKs, dates, canonical tickers and primary SEC URLs. Output retains verified transition date, URL and corporate-effective end-of-day basis.

Limitations: These curated facts are neither a complete transition history nor an independent accuracy benchmark.

Next step: Continue primary adjudication around reorganizations while separating issuer and security histories.

Sources:

- <https://www.sec.gov/Archives/edgar/data/1652044/000119312515336577/d82837d8k12b.htm>
- <https://www.sec.gov/Archives/edgar/data/1657853/000110465916131559/a16-14596_18k.htm>
- <https://www.sec.gov/Archives/edgar/data/1744489/000095015719000301/form8k-12b.htm>

Artifacts: `src/ticker_afterlife/build.py`, `data/reference/verified_issuer_transitions.csv`, `tests/test_verified_transitions.py`, `docs/research_contributions/identity_semantics.json`

## R000095: Should a verified corporate transition automatically fill GOOGL's unobserved 2015-2017 interval?

**rejected** · 2026-11-12 · Codex / identity semantics review · live

Action: Compared the legal Alphabet transition with local vendor observations starting 2017-01-02 and considered broadening the pinning limit.

Outcome: The proposal to broaden inference merely to force the known start was rejected. The observed 2017 start remains; the verified 2015 corporate date is attributed metadata rather than a fabricated continuous listing span.

Evidence: Read-only four-ticker experiments found no pre-2017 GOOGL observation in the local Massive runs. A regression preserves the gap and the separate verified transition date.

Limitations: A legal reorganization fact does not prove every interior market observation or first regular trading session.

Next step: Collect dated class/ticker cover-page observations for the missing interval.

Sources:

- <https://www.sec.gov/Archives/edgar/data/1652044/000119312515336577/d82837d8k12b.htm>

Artifacts: `tests/test_verified_transitions.py`, `docs/research_contributions/identity_semantics.json`

## R000096: Do 200 vendor-delisted/current-identity overlaps prove contradictory data?

**verified** · 2026-11-12 · Codex / identity semantics review · live

Action: Investigated AATC using its SEC filing and company announcement about OTCQX trading.

Outcome: No. AATC left Nasdaq and continued under the same symbol on OTCQX. Exchange delisting and current global ticker identity can both be true. These overlaps are review candidates, not 200 proven errors.

Evidence: The company announcement dated 2023-02-10 explicitly identifies AATC as OTCQX after Nasdaq.

Limitations: One case does not adjudicate all overlaps. Current mapping does not establish continuous history or liquidity.

Next step: Represent venue-specific listing status separately from ticker/issuer identity.

Sources:

- <https://www.sec.gov/Archives/edgar/data/943034/000089710123000036/aatc-20230117.htm>
- <https://www.autoscope.com/news-and-events/230210.html>

Artifacts: `docs/research_contributions/identity_semantics.json`

## R000097: Does a continuing CIK imply a continuing security through bankruptcy?

**open** · 2026-11-12 · Codex / identity semantics review · live

Action: Compared Hertz's continuous local HTZ span with its 2021 annual-report chronology.

Outcome: No. Old HTZ moved to HTZGQ on 2020-10-30; old equity was canceled on 2021-06-30 and new equity was issued. The local HTZ span still conflates security lifetimes. The 2016 issuer correction does not fix this 2020-2021 security-layer gap.

Evidence: The filing distinguishes OTC start 2020-10-30, NYSE delisting 2020-11-10, cancellation/reissue 2021-06-30, Nasdaq registration 2021-11-08, and actual Nasdaq trading 2021-11-09.

Limitations: Issuer continuity, security identity, legal listing and market trading are different facts. This issue remains unresolved rather than hidden by a passing invariant gate.

Next step: Add security-line and venue episodes, cancellation/reissue events and explicit interior ticker gaps.

Sources:

- <https://www.sec.gov/Archives/edgar/data/1657853/000165785322000012/htz-20211231.htm>

Artifacts: `docs/research_contributions/identity_semantics.json`

## R000098: Can OCC memos supply equity transitions without importing option roots?

**implemented** · 2026-11-12 · Codex / identity semantics review · live

Action: Read memos 52179 and 52354, cross-checked explicit stock-symbol sentences and Underlying Security sections, and implemented a bounded parser.

Outcome: Two proposed stock transitions were obtained: SIVB to SIVBQ effective 2023-03-28 and BBBY to BBBYQ effective 2023-05-03. Publication dates, string CUSIPs, source URLs and excerpt hashes are preserved; no CIK was guessed.

Evidence: The memos carry CUSIPs 78486Q101 and 075896100, respectively. The parser rejects option-only headings, contradictory sections, ambiguous transitions and correction notices. Proposed event and evidence Parquets were produced for root review.

Limitations: Collection used labeled short factual excerpts from web PDF extraction, not original PDF bytes. OCC calls these unofficial summaries; later corrections remain possible. Two memos do not establish archive completeness.

Next step: Review proposed events before integration and discover a bounded historical index with correction handling.

Sources:

- <https://infomemo.theocc.com/infomemos?number=52179>
- <https://infomemo.theocc.com/infomemos?number=52354>

Artifacts: `src/ticker_afterlife/sources/occ.py`, `scripts/backfill_occ.py`, `tests/test_occ.py`, `data/raw/continuation/occ_events.parquet`, `data/raw/continuation/occ_evidence.parquet`, `data/raw/continuation/occ/collection_manifest.json`, `docs/research_contributions/identity_semantics.json`

## R000099: Can the option-heading date substitute for the underlying stock date, and are there other operational date sources?

**verified** · 2026-11-12 · Codex / identity semantics review · live

Action: Inspected Hertz OCC memo 47774 and FINRA Uniform Practice Advisory 48-21; added an adversarial date-selection test.

Outcome: OCC's HTZ stock change was effective 2020-10-30 while option roots changed 2020-11-02. The parser uses the stock sentence. FINRA's public advisory separately confirms HTZGQ deletion on 2021-06-30 at 15:52:24 Eastern despite publication on July 1.

Evidence: The operational documents expose different announcement, underlying, option-adjustment and deletion times. Regression requires 2020-10-30 despite an 11/2/2020 option heading.

Limitations: These additional documents are verified leads, not a bulk UPC collector or extra integrated OCC event records. An exact primary historical SBNY OTC start was not established in this branch.

Next step: Investigate bounded UPC and OCC indexes, preserving publication/effective times and derivative/underlying distinctions.

Sources:

- <https://infomemo.theocc.com/infomemos?number=47774>
- <https://www.finra.org/sites/default/files/2021-07/UPC-48-2021-HTZGQ.pdf>

Artifacts: `tests/test_occ.py`, `docs/research_contributions/identity_semantics.json`

## R000100: Do scalar resolution and dataset auditing preserve the same uncertainty for undated last-ticker evidence?

**implemented** · 2026-11-14 · Codex / API deep review · live

Action: Compared resolve and audit using an isolated fixture and the current release, then aligned audit's exact-candidate filter with resolve's undated-last-ticker rule. Added regressions for repeated queries, nondefault row indexes, mismatched supplied CIKs and genuinely observed date flags.

Outcome: An undated last-ticker claim with positive heuristic confidence previously became status ok in audit while resolve returned uncertain. The fixed audit retains uncertain_boundary and withholds a definite CIK rather than authorizing an unsafe identity join.

Evidence: On the inspected 70,874-row release, 6,010 undated-last-ticker periods span 6,004 symbols. All 6,010 distinct period-start queries changed from ok to uncertain under the corrected policy. The 35,288-observation royelee check changed from 34,881 to 34,880 ok observations; NCC on 2008-11-18 is the single affected reference observation. Relevant tests: python -m pytest tests/test_api_review.py tests/test_build.py tests/test_identity_review.py -q; 72 passed, three existing SciPy/sklearn deprecation warnings.

Limitations: This corrects API consistency, not source truth or the dates of the underlying undated claims. Release tables and published evaluation reports were not rewritten by this worker; downstream evaluation summaries require regeneration by the integrator.

Next step: Regenerate external evaluation summaries and retain uncertainty rather than treating these candidates as verified historical identity.

Artifacts: `src/ticker_afterlife/api.py`, `tests/test_api_review.py`, `data/release/identity.parquet`, `data/release/ref_royelee_observations.parquet`

## R000101: Does an exact candidate currently overlap another issuer's possible-date window in the released table, requiring a broader change to scalar resolution?

**verified** · 2026-11-14 · Codex / API deep review · live

Action: Joined periods within each reused ticker, compared different issuer IDs, and checked intersections between reconstructed core intervals and other issuers' possible-date intervals, respecting open ends.

Outcome: No distinct-owner core/possible-window intersections were found in the inspected 70,874-row release. No broad exact-versus-possible policy change was made without evidence of affected released records.

Evidence: Read-only pairwise overlap count: zero. The documented merge procedure places different-issuer uncertainty in the unobserved gap; custom synthetic identity frames can express broader possibilities, so this result is specific to the inspected release.

Limitations: Zero internal overlap does not establish historical accuracy or settle policies for arbitrary caller-supplied identity tables.

Next step: Retain independent transition adjudication and revisit the uncertainty policy if actual contradictory overlapping evidence appears.

Artifacts: `src/ticker_afterlife/api.py`, `docs/METHOD.md`, `data/release/identity.parquet`

## R000102: Do public resolution dictionaries serialize open-ended and uncertain periods as strict JSON?

**implemented** · 2026-11-14 · Codex / API deep review · live

Action: An actual installed-wheel smoke exposed NaN for an open valid_to. Normalized missing scalar/candidate metadata to None and added allow_nan=False regressions.

Outcome: Open valid_to, absent optional metadata and missing candidate confidence now serialize to JSON null. Both scalar and uncertain-result serialization are tested.

Evidence: Combined targeted API/build/identity/diagnostics/config suite: 86 passed, three pre-existing SciPy/sklearn deprecation warnings. Installed-wheel smoke subsequently resolved an open-ended fixture with valid_to=null under strict JSON.

Limitations: DataFrame-returning interfaces retain pandas missing-value semantics; this correction concerns public dictionary results.

Next step: Retain strict JSON regression in the package validation suite.

Artifacts: `src/ticker_afterlife/api.py`, `tests/test_api_review.py`, `data/validation/wheel_portability_smoke_20261114.json`

## R000103: Which sources add attributed periods and unresolved identifier leads rather than duplicating headline counts?

**implemented** · 2026-11-14 · Codex / source marginal-support diagnostics · live

Action: Implemented source and known-publisher-bucket diagnostics over current identity, historical evidence and events. Counts exclusive support, ticker/issuer pairs, undated attribution, calendar-dated/CUSIP leads and unconfirmed events; writes CSV/JSON with hashes of the exact parsed input bytes.

Outcome: The inspected release contains 29 named sources, 17 publisher buckets and 31,277 evidence-only symbols. Ritter has 1,339 evidence-only symbols, including 811 with dated CUSIP-format leads; these need validation rather than automatic merging. The existing universe missed 6,306 current identity symbols.

Evidence: Inputs: 70,874 identity periods / 56,089 symbols; 177,240 historical-evidence rows / 74,299 symbols; 352,612 events. Known-family exclusive attributed periods: SEC 13,556; Nasdaq 2,166; Massive 11,949. All 62 preserved quarantined-date rows appear in diagnostics. Eight targeted diagnostics tests pass.

Limitations: These are empirical overlapping release-attribution counts, not leave-one-source-out rebuilds, independent-source probabilities, proven historical identities or acquisition-benefit estimates. Calendar endpoints retain their source semantics. Unknown genealogy remains explicitly unmapped. Quarantined claims are reviewed without restoring trust.

Next step: Refresh the stale universe and validate the unresolved dated-CUSIP leads using security-level, date-compatible evidence.

Artifacts: `src/ticker_afterlife/source_diagnostics.py`, `scripts/source_diagnostics.py`, `tests/test_source_diagnostics.py`, `data/release/source_diagnostics.csv`, `data/release/source_diagnostics.json`

## R000104: Can an installed wheel resolve a user-supplied database outside the editable checkout without creating data in installation directories?

**implemented** · 2026-11-14 · Codex / package portability · live

Action: Added TICKER_AFTERLIFE_HOME workspace selection, source-layout/pyproject detection for the checkout default and ~/.ticker_afterlife for installed wheels. Added five unit tests and an offline build/install smoke command using only the built wheel in a temporary target.

Outcome: Wheel build and isolated installation both passed. From a directory outside the checkout, the installed wheel resolved a tiny fixture in the explicitly selected workspace. Without the override it selected a temporary user home; no data directory was created inside the installation or its ancestors.

Evidence: python scripts/check_wheel_portability.py builds with --no-deps --no-build-isolation and PIP_NO_INDEX=1, installs with --target outside the active environment and validates strict JSON output. The saved report includes wheel SHA-256 6997115de60b1d7066298cf45f250acdc46b0867aaf0b24259b766b4795fda39. Combined relevant tests: 86 passed.

Limitations: TICKER_AFTERLIFE_HOME is a workspace root containing data/ and optional config.local.json, not the release directory itself. The wheel smoke uses an isolated tiny fixture and installed dependency versions; it does not bundle the production database or establish all-platform compatibility.

Next step: Document workspace selection and keep the installed-wheel smoke available for release checks.

Artifacts: `src/ticker_afterlife/config.py`, `tests/test_config_portability.py`, `scripts/check_wheel_portability.py`, `data/validation/wheel_portability_smoke_20261114.json`

## R000105: Can official SEC FTD archives now be retrieved as attributed sparse evidence?

**verified** · 2026-11-14 · Codex / official FTD source expansion · live

Action: Retried official downloads with the configured contact header; implemented bounded staged collection, raw ZIP SHA256 manifests, daily Parquets and sparse evidence. Downloaded 2004Q1-2006Q4, two recent files and six corporate-action windows.

Outcome: Access now succeeds. Twenty official ZIPs total 48,160,169 bytes. Nineteen accepted archives provide 2,245,343 valid daily observations and 198,478 compact evidence rows covering 42,085 symbols and 44,751 CUSIPs. The 2004Q1 archive remains quarantined. Staged for integrator review; no identity intervals or CIKs inferred.

Evidence: Per-archive source URLs, dates, raw member names, hashes, counts and dispositions retained in two collection manifests. Archives share one upstream source family. Against the pre-integration 83,418-symbol discovery file (SHA256 recorded), 7,546 symbols are newly evidenced; these are not newly identified companies.

Limitations: Bounded sample, not complete history or common-stock-only coverage. Sparse settlement rows do not establish continuous identity, live securities, trading dates or contemporary information availability.

Next step: Integrator should verify hashes and import accepted compact evidence idempotently; keep daily caches and quarantine outside identity inference.

Sources:

- <https://www.sec.gov/data-research/sec-markets-data/fails-deliver-data>

Artifacts: `scripts/collect_ftd_evidence.py`, `scripts/summarize_ftd_collection.py`, `src/ticker_afterlife/sources/ftd_collection.py`, `data/raw/continuation/2026-11-14-ftd/collection_manifest.json`, `data/raw/continuation/2026-11-14-ftd-stress/collection_manifest.json`, `data/raw/continuation/2026-11-14-ftd/ftd_evidence_combined.parquet`, `data/raw/continuation/2026-11-14-ftd/combined_collection_summary.json`

Corrects/supersedes: ['R000049']

## R000106: Must an official second-half FTD file start on calendar day 16?

**corrected** · 2026-11-14 · Codex / official FTD source expansion · live

Action: Independently parsed raw settlement-date fields with datetime.strptime, checking exact first/last lines and per-date counts against archive_period().

Outcome: No. Our guard incorrectly required day 16. Official October 2020, June 2021 and September 2026 second-half files include day 15: 5,014, 6,489 and 5,812 raw rows respectively. The guard now permits day 15 in either half as an inclusive validation-envelope allowance. Exact row dates remain unchanged; cached ZIPs were reprocessed offline and prior false rejections retained in sidecar validation_history. This corrects our parser, not SEC data.

Evidence: Sixteen FTD tests pass, including day-15 acceptance, day-14/wrong-month rejection, quarter rejection, offline staging, release preservation and raw-hash tamper rejection.

Limitations: The envelope is not an exact coverage, publication or knowledge-time window, nor a claim of a universal disjoint half-month partition.

Next step: Preserve exact row dates and deduplicate any archive overlap without counting it as independent evidence.

Sources:

- <https://www.sec.gov/files/data/fails-deliver-data/cnsfails202609b.zip>
- <https://www.sec.gov/files/data/fails-deliver-data/cnsfails202010b.zip>
- <https://www.sec.gov/files/data/fails-deliver-data/cnsfails202106b.zip>

Artifacts: `src/ticker_afterlife/sources/ftd.py`, `src/ticker_afterlife/sources/ftd_collection.py`, `tests/test_ftd.py`, `tests/test_ftd_collection.py`

## R000107: Does the official 2004Q1 archive disagree with a calendar-quarter envelope after independent raw inspection?

**verified** · 2026-11-14 · Codex / official FTD source expansion · live

Action: Opened cnsp_sec_fails_200403.txt inside the original official ZIP and independently checked raw date fields and boundary lines.

Outcome: The member contains 25,381 valid raw settlement-date rows from 2004-03-22 through 2004-04-01; 2,826 rows carry April 1. The entire ZIP remains preserved and quarantined with member names, raw boundary-line samples and out-of-period counts. It contributes no accepted evidence.

Evidence: Independent raw date counts: 2004-04-01 has 2,826 rows outside January-March. Exact first/last raw lines are retained in the archive sidecar.

Limitations: This establishes a filename/calendar-quarter mismatch, not that every row is wrong. Partial salvage has not been adjudicated.

Next step: Compare overlapping April 1 rows with 2004Q2 before considering documented row-level salvage.

Sources:

- <https://www.sec.gov/files/data/fails-deliver-data/cnsp_sec_fails_2004q1.zip>

Artifacts: `data/raw/continuation/2026-11-14-ftd/cnsp_sec_fails_2004q1.zip`, `data/raw/continuation/2026-11-14-ftd/cnsp_sec_fails_2004q1.zip.json`

## R000108: Can FTD CUSIP observations pin ticker switches or share cancellation dates?

**verified** · 2026-11-14 · Codex / official FTD source expansion · live

Action: Examined dated GOOG/GOOGL and HTZ/HTZGQ/HTZZ identifiers in six targeted corporate-action windows.

Outcome: The reports distinguish security identifiers but can retain old printed symbols after trading events. Old HTZ CUSIP 42806J106 appears on 2020-11-02; HTZGQ with that CUSIP appears on 2021-07-01 after June 30 cancellation. New HTZZ/HTZ uses 42806J700. In April 2014 GOOG changes observed CUSIP from 38259P508 to 38259P706 while GOOGL uses 38259P508. Evidence notes now explicitly exclude live-security and trading-date inference.

Evidence: Daily report observations and source-member names retained separately from corporate-action facts. No transition date or CIK was inferred.

Limitations: Sparse settlement reports can refer to unsettled obligations. First/last report dates are not listing, symbol-effective or cancellation dates.

Next step: Use CUSIP contrasts as attributed security evidence while preserving report-date versus trading-date semantics.

Sources:

- <https://www.sec.gov/data-research/sec-markets-data/fails-deliver-data>

Artifacts: `src/ticker_afterlife/sources/ftd.py`, `data/raw/continuation/2026-11-14-ftd-stress/ftd_stress_security_observations.parquet`, `scripts/summarize_ftd_collection.py`

## R000109: Can the 1.49GB SEC-attributed Hugging Face mirror be inspected with a bounded request?

**partial** · 2026-11-14 · Codex / official FTD source expansion · live

Action: Requested bytes 0-1023 with HTTP Range; retained that prefix, publisher README and SHA256 manifest.

Outcome: HTTP 206 returned 1,024 bytes from a 1,492,753,771-byte CSV. Header and first visible 2010-01-04 rows were verified, including explicit CLOSEOUT TEST securities. This resolves bounded-preview access, not authentication or full coverage. Official SEC ZIPs were used for new evidence instead.

Evidence: HTTP Content-Range bytes 0-1023/1492753771; exact 1,024-byte prefix cached. No mirror rows ingested.

Limitations: Only a tiny prefix was inspected. No claim about full mirror content, independent provenance or completeness.

Next step: Keep mirror investigation optional while official access works; distinguish test instruments from real coverage.

Sources:

- <https://huggingface.co/datasets/XOOMAR/sec-fails-to-deliver/resolve/main/sec-fails-to-deliver.csv>
- <https://huggingface.co/datasets/XOOMAR/sec-fails-to-deliver/raw/main/README.md>

Artifacts: `data/raw/continuation/2026-11-14-ftd/hf_bounded_probe/manifest.json`, `data/raw/continuation/2026-11-14-ftd/hf_bounded_probe/prefix_0_1023.csv.part`

Corrects/supersedes: ['R000057']

## R000110: Can ticker/CIK continuity conceal a canceled security or a different share class?

**verified** · 2026-11-14 · Codex / security lifecycle continuation · live

Action: Independently reread Hertz's annual report, NYSE suspension notice, OCC47774/48946/49547, FINRAUPC48-21, the issuer emergence release preserved in an SEC exhibit, and Nasdaq's Google2014 distribution FAQ.

Outcome: Verified two distinct Hertz common-security lines under the same CIK and three Google2014 trading/security lines. The ledger distinguishes issuer, security class, CUSIP, symbol, venue, legal delisting, cancellation, registration and actual trading dates.

Evidence: ["HTZ equity symbol changed to HTZGQ2020-10-30, while option-root dates in the same OCC memo are2020-11-02.", "FINRA's2021-07-01 notice confirms HTZGQ deletion2021-06-30 at15:52:24Eastern; share cancellation has no separately established intraday timestamp.", "Old Hertz common CUSIP42806J106 and new common CUSIP42806J700 identify different security lines under CIK1657853.", "Nasdaq's FAQ directs GOOG ClassA history to GOOGL and GOOCV ClassC history to GOOG effective2014-04-03; it lists38259P508,38259P706 and temporary ex-distribution38259P128.", "The original Hertz newsroom PDF route returned404; the dated issuer release was successfully read as an SEC exhibit instead."]

Limitations: Eight primary documents were read via web document text; original PDF bytes were not cached by this branch. These curated production facts are not independent benchmark observations. First publication remains unknown for the annual report and Nasdaq FAQ; the FAQ version date is not substituted. The dated issuer release's original publisher day is distinct from later EDGAR availability.

Next step: Extend security histories only with separately attributed primary facts, retaining legal, trading, source-publication and retrieval clocks.

Sources:

- <https://www.sec.gov/Archives/edgar/data/1657853/000165785322000012/htz-20211231.htm>
- <https://s2.q4cdn.com/154085107/files/doc_news/NYSE-Announces-Decision-to-Suspend-and-Remove-Hertz-Global-Holdings-Inc.-HTZ-From-the-List-2020.pdf>
- <https://infomemo.theocc.com/infomemos?number=47774>
- <https://www.finra.org/sites/default/files/2021-07/UPC-48-2021-HTZGQ.pdf>
- <https://infomemo.theocc.com/infomemos?number=48946>
- <https://www.sec.gov/Archives/edgar/data/1657853/000110465921089858/tm2121430d1_ex99-1.htm>
- <https://infomemo.theocc.com/infomemos?number=49547>
- <https://nasdaqtrader.com/content/GOOGfaqs.pdf>

Artifacts: `data/reference/security_lifecycle.json`, `docs/SECURITY_LIFECYCLE.md`

## R000111: Can a bounded security layer answer questions an issuer-only resolver cannot without fabricating a complete security master?

**implemented** · 2026-11-14 · Codex / security lifecycle continuation · live

Action: Implemented a versioned security reference, separate event/episode tables, security_history, assess_security, strict publication-date filtering and release validators. Added targeted adversarial regressions and a standalone table builder.

Outcome: The layer contains15events,9boundedepisodes and5explicitly local/nonpermanent security-line labels for two issuers. It reports Google's same-CIK class switch, Hertz's documented HTZ symbol gap and old/new security distinction, and conservative transition-day or unknown answers. Existing issuer spans and held-out benchmark data are not rewritten.

Evidence: ["python -m pytest tests/test_security_lifecycle.py -q:32passed after adding the batch audit.", "python scripts/build_security.py --output-dir data/raw/continuation/2026-11-14-security-review completed, writing15event rows and9episode rows.", "assess_security('HTZ','2021-04-01') returns documented_symbol_gap scoped only to the reviewed Hertz issuer; GOOG2014-04-01 and2014-04-04 have the same CIK but different classes, CUSIPs and local lines.", "Unknown publication dates are excluded under as_known_on. Source filtering runs before alias/line expansion so future connections cannot select earlier records. Review cutoffs return unknown afterward rather than synthetic delistings."]

Limitations: This is a small curated worked-example layer, not exhaustive US security history or calibrated probabilistic inference. Event-bounded episodes do not assert an observation on every day. Local labels are descriptive project identifiers, not permanent market IDs. Publication filtering concerns publisher dates at day granularity, not investor/system acquisition.

Next step: Integrate the two new tables and optional validation gate into release creation, export the public functions, and expand an independent evaluation set outside these production references.

Sources:

- <https://nasdaqtrader.com/content/GOOGfaqs.pdf>
- <https://www.finra.org/sites/default/files/2021-07/UPC-48-2021-HTZGQ.pdf>

Artifacts: `src/ticker_afterlife/security.py`, `scripts/build_security.py`, `data/reference/security_lifecycle.json`, `tests/test_security_lifecycle.py`, `docs/SECURITY_LIFECYCLE.md`, `data/raw/continuation/2026-11-14-security-review/security_events.parquet`, `data/raw/continuation/2026-11-14-security-review/security_episodes.parquet`

## R000112: Can a batch audit flag same-ticker security changes while preserving settlement-date observations and original data?

**implemented** · 2026-11-14 · Codex / security lifecycle continuation · live

Action: Added audit_security with cached unique ticker/date/CIK queries and tests for duplicate indexes, original columns, transitions, missing dates and publisher cutoffs. Ran it on the124-row official FTD stress-security sample acquired by the source-expansion worker.

Outcome: The observed batch contains70unknown-security rows,39documented rows flagged ok,9rows in mixed-security-line ticker series,5transition-day rows and1scoped symbol-gap row. These are bounded-context diagnostics, not error rates or evidence of illegal trading.

Evidence: ["The actual124-row Parquet retained GOOG/ClassA CUSIP38259P508 on settlement2014-04-03 and ClassC38259P706 on2014-04-04; the audit returns transition_day then mixed_security_lines in the sampled ticker series.", "HTZ with old CUSIP42806J106 appears on settlement2020-11-02 after the OTC symbol change; HTZGQ with that CUSIP appears on2021-07-01 after documented cancellation. These rows preserve settlement meaning rather than being treated as trading observations.", "Batch tests assert original frame/index/order/value preservation, exact query deduplication, conservative missing-source-date behavior, and no conversion of settlement observations into unlawful-trading labels."]

Limitations: The diagnostic sample is targeted around known cases, not random or independent population validation. It cannot establish a resolver accuracy rate or imply that an old-symbol settlement record is erroneous. Only documented episodes contribute resolved line counts.

Next step: Retain the stress sample's source and settlement-date semantics in user-facing reports; compare independently verified trade-date data separately.

Sources:

- <https://www.sec.gov/files/data/frequently-requested-foia-document-fails-deliver-data/cnsfails201404a.zip>
- <https://www.sec.gov/data-research/sec-markets-data/fails-deliver-data>

Artifacts: `src/ticker_afterlife/security.py`, `tests/test_security_lifecycle.py`, `docs/SECURITY_LIFECYCLE.md`, `data/raw/continuation/2026-11-14-ftd-stress/ftd_stress_security_observations.parquet`

## R000113: Did an inaccessible November 11 daily index leave later SEC Form 25/15 events permanently missing?

**verified** · 2026-11-14 · Codex / SEC daily-index access audit · live

Action: Read the updater loop, fallback parser, stored public update log and checkpoint. Made bounded read-only requests to the official quarter listing and November 11/13 daily form indexes, then exercised the existing parser without upserting events or state.

Outcome: The historical update log records a November 11 HTTP403 and abort of that SEC step. In this probe the official quarter listing returned HTTP200, omitted November 11 and included November 12/13. The current parser correctly used that listing to return an empty November 11 result. November 13 parsed into 15 events, ten 25-NSE and five 25. Existing checkpoint and stored events already reached November 12; November 13 was intentionally ineligible in the November 13 run.

Evidence: Quarter index: 150 files. November 11 direct request: HTTP403; existing fallback result: zero rows. November 13: HTTP200, 1,455,630 bytes, 15 parsed events dated November 13. Existing holiday/refusal regression: one test passed. State and event files were modified after last_update.json, so the log does not establish a persistent November 12 gap.

Limitations: No source, production event store or checkpoint was changed. A successful current probe does not retroactively turn the failed historical update into success. This source audit does not certify every index or complete SEC coverage.

Next step: Root may run the bounded update after the main build, preserving parsed source dates; correct documentation claiming every source answered.

Sources:

- <https://www.sec.gov/Archives/edgar/daily-index/2026/QTR4/index.json>
- <https://www.sec.gov/Archives/edgar/daily-index/2026/QTR4/form.20261111.idx>
- <https://www.sec.gov/Archives/edgar/daily-index/2026/QTR4/form.20261113.idx>

Artifacts: `src/ticker_afterlife/sources/sec.py`, `scripts/update_daily.py`, `tests/test_scope.py`, `data/validation/sec_index_access_probe_20261114.json`

## R000114: Does allowing abstention make difficult ticker-reuse matching reliable?

**implemented** · 2026-11-14 · Codex / integrated deep review · live

Action: Reran rule, logistic and boosting evaluation on every sampled pair with both endpoint issuers excluded from training; retained split-labelled held-out predictions and evaluated seven prespecified margins.

Outcome: 20,604 pairs were scored once in 15 splits. Logistic accepted error versus weak labels is 5.096% at full coverage and 1.432% at 79.334% coverage with margin 0.45. Positive coverage is 77.050%, so low aggregate error must not conceal rejected positives. The 13 same-ticker pairs remain weak; high model scores can still be wrong.

Evidence: {"margins_fixed_before_evaluation": [0, 0.1, 0.2, 0.3, 0.4, 0.45, 0.49], "pairs": 20604, "production_threshold_changed": false, "splits": 15}

Limitations: Sampled weak labels are not deployment truth; CIK-disjoint does not guarantee corporate-family-disjoint. No calibration/risk guarantee or automatic relabeling is claimed.

Next step: Obtain primary-adjudicated unseen cases before calibrating or selecting a production rejection rule.

Sources:

- <https://www.jmlr.org/papers/volume11/el-yaniv10a/el-yaniv10a.pdf>
- <https://proceedings.mlr.press/v97/geifman19a.html>
- <https://papers.nips.cc/paper_files/paper/2024/hash/047c84ec50bd8ea29349b996fc64af4b-Abstract-Conference.html>

Artifacts: `src/ticker_afterlife/selective.py`, `scripts/evaluate.py`, `data/release/name_model_oof.parquet`, `data/release/name_model_risk_coverage.csv`, `data/release/name_model_review_queue.csv`, `docs/figures/name_model_risk_coverage.png`

## R000115: Are newly collected symbols being confused with stale-export corrections or new companies?

**corrected** · 2026-11-14 · Codex / integrated deep review · live

Action: Saved initial release counts, rebuilt the existing discovery inventory before import, then compared the official FTD symbols with that refreshed baseline.

Outcome: The stale export had 83,418 symbols; existing inputs alone rebuild 87,366. The 19 accepted FTD archives add 7,339 symbols beyond that fresh baseline, versus 7,546 compared with the older export and 9,193 new to the historical-evidence table alone. These are different denominators and none is a count of new companies.

Evidence: {"baseline_sha256": "3dbd4152b36f1048ac04997b01aabc3425b0adecf653e1c6d5bbe82d5611079e", "baseline_universe_rows": 87366, "novel_ftd_symbols_against_fresh_baseline": 7339, "prior_stale_export_rows": 83418}

Limitations: Discovery symbols include multiple security types and venues and do not establish complete US common-stock coverage.

Next step: Use refreshed manifests and marginal unique symbols when selecting new data sources.

Sources:

- <https://www.sec.gov/data-research/sec-markets-data/fails-deliver-data>

Artifacts: `data/raw/continuation/2026-11-14-audit/baseline_counts.json`, `data/raw/continuation/2026-11-14-audit/fresh_universe_baseline.json`, `data/raw/continuation/2026-11-14-ftd/combined_collection_summary.json`

## R000116: Which academic foundations are documented, and which full papers were actually acquired?

**verified** · 2026-11-14 · Codex / integrated deep review · live

Action: Verified primary papers and publisher documentation for record linkage, temporal linkage, source dependence, selective prediction and delisting bias; added implementation-scope notes and downloaded bounded local reading copies.

Outcome: METHOD.md now documents 8 academic references. Seven full PDFs were downloaded, parsed for page counts and hashed; the Shumway author-PDF request returned HTTP 502 and is recorded as failed. Existing methods are prior art, not claims of a new general algorithm or full paper replication.

Evidence: {"downloaded_pdfs": 7, "failed_binary_downloads": 1, "references": 8}

Limitations: References inform design; Bayesian dependence learning, CHRONOS clustering, SelectiveNet and AUGRC are not implemented. Local PDF acquisition is separate from a citation being verified.

Next step: Use cited method distinctions in the class presentation and retry the unavailable reading copy only if needed.

Sources:

- <https://doi.org/10.1080/01621459.1969.10501049>
- <https://www.lunadong.com/publication/dependence_vldb.pdf>
- <https://www.vldb.org/pvldb/vol4/p956-li.pdf>
- <https://www.vldb.org/pvldb/vol5/p2006_peili_vldb2012.pdf>
- <https://www.jmlr.org/papers/volume11/el-yaniv10a/el-yaniv10a.pdf>
- <https://proceedings.mlr.press/v97/geifman19a.html>
- <https://papers.nips.cc/paper_files/paper/2024/hash/047c84ec50bd8ea29349b996fc64af4b-Abstract-Conference.html>
- <https://www.tylergshumway.org/Shumway-DelistingBiasCRSP-1997.pdf>

Artifacts: `docs/METHOD.md`, `data/raw/literature/2026-11-14/manifest.json`

## R000117: Does a same-CIK join still mix different documented share classes?

**verified** · 2026-11-14 · Codex / integrated deep review · live

Action: Ran the public batch security audit on the actual 124-row FTD stress sample and two GOOG dates, preserving settlement-date meaning and original columns; generated a primary-episode versus settlement-observation figure.

Outcome: GOOG on 2014-04-01 and 2014-04-04 both resolve to CIK 1288776, while the security audit distinguishes Class A / CUSIP 38259P508 and Class C / CUSIP 38259P706 and flags mixed_security_lines. The 124-row stress sample has 70 unknown, 39 ok, 9 mixed-line, 5 transition-day and 1 scoped-gap rows; these are context diagnostics, not error rates.

Evidence: {"mixed_security_lines": 9, "ok": 39, "plotted_observations": 65, "stress_rows": 124, "symbol_gap": 1, "transition_day": 5, "unknown_security": 70}

Limitations: Worked curated cases do not independently validate the whole database. Settlement obligations can retain old symbols after cancellation; flagged rows do not imply invalid trades.

Next step: Expand verified security-line coverage using additional primary corporate-action documents.

Sources:

- <https://nasdaqtrader.com/content/GOOGfaqs.pdf>
- <https://www.finra.org/sites/default/files/2021-07/UPC-48-2021-HTZGQ.pdf>

Artifacts: `scripts/plot_security_history.py`, `docs/figures/security_lifecycle.png`, `data/release/security_settlement_comparison.csv`, `data/validation/security_stress_audit_20261114.parquet`

## R000118: Can wheel users restore the released security data and call the public security APIs without a source checkout?

**implemented** · 2026-11-14 · Codex / security release portability · live

Action: Added validated release-JSON fallback, retaining precedence of the canonical code-versioned reference. Security export now includes the reviewed JSON snapshot. The workflow builds and uploads that asset plus the two security tables; the state archive remains limited to runs/events/state/release and cannot overwrite newer canonical reference inputs. Extended the actual installed-wheel smoke to all three security APIs.

Outcome: An installed wheel outside the checkout resolves the isolated issuer fixture, assesses the documented HTZ symbol gap, retrieves Google security history and flags two GOOG rows as different security lines using only the restored release JSON. Canonical malformed references fail instead of falling back to older release facts.

Evidence: 50 relevant security/config/quality tests passed. Offline wheel build and target installation passed. Wheel SHA-256: 5fa8b68dca0531a0a0b54f357e14c6b72fa4f88271bf8abdcd154f3d97c99566. Restored reference SHA-256: 2a45e612a01e61e6a408653bfa08c9f89fd3d9528248210b5212615066dda1eb. No canonical reference directory existed in the temporary data workspace.

Limitations: The GitHub workflow itself has not been executed. This worker did not run a production rebuild or overwrite production security tables while the integrator build was active. Restoring a release snapshot preserves that version; it does not certify factual completeness.

Next step: After the active core build completes, run scripts/build_security.py and the full regression suite; retain canonical-reference precedence during future restores.

Artifacts: `src/ticker_afterlife/security.py`, `tests/test_security_lifecycle.py`, `scripts/check_wheel_portability.py`, `.github/workflows/daily-update.yml`, `data/validation/wheel_portability_smoke_20261114.json`

## R000119: Do the exported abstention diagnostics and security figure values match their stated weak-label and settlement semantics?

**verified** · 2026-11-14 · Codex / adversarial evaluation review · live

Action: Recomputed risk-coverage values from the existing held-out predictions without fitting models. Rechecked issuer-fold assignments, input fingerprint, security-table invariants and the plotted settlement comparison rows. Reviewed the current research extras and confirmed matplotlib is declared.

Outcome: The saved coverage, accepted-error and per-class coverage columns reproduce. Every pair position is unique across 15 splits, and no endpoint-issuer overlap was found. The 13 hard-same-ticker examples all have weak negative labels. The graph data preserve the old Hertz CUSIP settlement observation on July 1 rather than treating it as continued trading.

Evidence: 20,604 held-out rows; zero reconstructed split violations; saved prediction SHA-256 matches the held-out CSV representation. Security table validation passed. The plotted dataset has 65 observations: 9 Google Class A, 7 Class C, 33 old Hertz CUSIP and 16 new Hertz CUSIP observations.

Limitations: No new models or full rebuild were run in this review. These checks validate internal reproduction, not calibrated risk, independent legal labels or market-wide accuracy. The 13 hard examples cannot support a reliable deployment estimate.

Next step: Keep the weak-label, small-hard-case and different-clock limitations visible in the report and presentation.

Artifacts: `src/ticker_afterlife/selective.py`, `src/ticker_afterlife/ml.py`, `scripts/evaluate.py`, `data/release/name_model_oof.parquet`, `data/release/name_model_risk_coverage.csv`, `data/release/name_model_selective.json`, `data/release/security_settlement_comparison.csv`

## R000120: Did the complete reconstruction, current exports, actual APIs and package agree after integration?

**verified** · 2026-11-14 · Codex / integrated deep review · live

Action: Completed the full offline issuer rebuild, emitted the security reference snapshot, refreshed discovery and source reports, ran the full regression suite and isolated-wheel check, verified actual uncertain-period queries and current input hashes, and updated current reports.

Outcome: Final release: 70,874 issuer periods, 56,089 identity tickers, 94,705 discovery symbols, 375,718 historical evidence records and 352,861 exported events. The 19 accepted official FTD archives add 198,478 compact records and 7,339 new symbols against a refreshed baseline. All 371 tests pass; the release gate has zero errors and 140,322 explicit warning occurrences. All 6,010 actual undated period-start bulk queries abstain; 18 familiar company-name smoke checks pass without being treated as population accuracy. Source diagnostics match current file hashes and contain no stale-inventory mismatch.

Evidence: {"core_rebuild": {"command": "python scripts/build_release.py", "exit_code": 0}, "environment": {"matplotlib": "3.10.9", "numpy": "2.4.6", "pandas": "3.0.3", "pyarrow": "24.0.0", "pypdf": "6.12.2", "python": "3.12.10", "rapidfuzz": "3.14.6", "scikit-learn": "1.6.1"}, "ftd": {"accepted_archives": 19, "accepted_daily_observations": 2245343, "cusips": 44751, "evidence_spans": 198478, "quarantined_archives": 1, "tickers": 42085}, "limitations": ["Internal invariants do not establish complete or historically correct market coverage.", "The source and security layers retain unresolved uncertainty.", "Name-pair labels are sampled and weak; the hard-case population has only 13 pairs.", "Hosted GitHub Actions workflow has not been executed."], "models": {"held_out_pairs": 20604, "production_rejection_threshold_changed": false, "validation_splits": 15}, "other_checks": ["Offline wheel build and isolated install, including release-only security reference", "Compilation of source and scripts", "Two scientific figures visually inspected", "Official SEC raw ZIP hashes verified", "Current source input fingerprints retained"], "quality": {"errors": 0, "passed": true, "warning_occurrences": 140322}, "recorded_at_utc": "2026-11-14T05:32:50+00:00", "release_api_checks": {"all_uncertain": true, "familiar_smoke_cases_passed": 18, "real_undated_bulk_queries": 6010, "reference_snapshot_semantically_matches_canonical": true, "smoke_cases": 18, "source_diagnostics_match_current_files": true, "strict_scalar_json": true}, "release_counts": {"core_stock_periods": 26302, "discovery_symbols": 94705, "events": 352861, "evidence_only_symbols": 38616, "historical_evidence": 375718, "identity": 70874, "identity_tickers": 56089, "quarantined_source_claims": 6256, "security_episodes": 9, "security_events": 15, "tickers": 56089}, "source_diagnostics": {"named_sources": 30, "publisher_buckets": 17, "stale_inventory_warnings": []}, "tests": {"command": "python -m pytest -q", "existing_deprecation_warnings": 3, "failed": 0, "passed": 371}}

Limitations: Internal consistency, curated examples and sampled weak labels do not establish complete or historically correct coverage. Warning occurrences can overlap. The hosted workflow remains unexecuted; FTD observation dates are settlement dates, and security examples are bounded. The new FTD evidence is not used as supervised issuer-identity truth.

Next step: Prioritize primary adjudication of unresolved dated-CUSIP leads and unseen security transitions while preserving uncertainty and independent holdouts.

Sources:

- <https://www.sec.gov/data-research/sec-markets-data/fails-deliver-data>

Artifacts: `docs/CONTINUATION_REVIEW.md`, `docs/RESULTS.md`, `docs/STATUS.md`, `docs/DATA_QUALITY.md`, `data/validation/deep_review_20261114.json`, `data/validation/deep_review_input_manifest_20261114.json`, `data/release/source_diagnostics.json`, `data/release/ftd_import_manifest.json`, `data/release/security_lifecycle.json`, `dist/deep-review-20261114/ticker_afterlife-0.1.0-py3-none-any.whl`

## R000121: Do the 13 hard same-ticker ML cases represent unrelated ticker reuse, legal continuity or corporate successors, and can their boundaries be corrected from primary sources?

**verified** · 2026-11-14 · Codex reuse adjudication agent · live

Action: Inspected every hard_same_ticker OOF row, grouped reverse duplicates into eight transactions, cached successor/predecessor SEC submissions and primary filings plus exchange/issuer notices, separated legal and market clocks, and staged post-hoc adjudications and seven scoped reference proposals.

Outcome: All eight legal pairs (13 rows) are documented distinct predecessor/successor public entities with varying business continuity. Seven exact legal dates are staged for issuer-only corrections. GORO legal succession is verified but conflicting listing statements prevent an automatic ticker handoff or symbol-gap claim. This is diagnosis after observing model outputs, not independent model validation.

Evidence: {"cached_bytes": 2244943, "checks": ["40 raw source lengths and SHA-256 hashes verified", "8 short source excerpts verified", "7 proposed rows accepted by existing reference loader", "1 focused regression test passed"], "distinct_legal_entity_pairs": 8, "legal_transition_proposals": 7, "market_conflict": "GORO July 20 succession filing denies immediate listing, but August 13 notice says dual listing effective July 20.", "posthoc_rows": 13, "primary_documents": 24, "submissions_snapshots": 16, "unique_transactions": 8}

Limitations: Cases were selected after observing model outputs and include reverse duplicates. They are not independent held-out validation and must not enter training or threshold selection. Announced market dates are not observed trading starts. GORO disagreement is retained; no nonuse interval is proved. Registrant succession does not imply universal economic or security continuity.

Next step: Integrator may merge the seven scoped legal-date references after inspecting the proposal and run resolver regression tests. Keep post-hoc labels outside ingestion/training. Seek dated exchange or actual trading confirmation before resolving the GORO market-clock conflict.

Sources:

- <https://www.sec.gov/Archives/edgar/data/2086841/000121390026071131/ea0295552-8k12b_cbak.htm>
- <https://www.sec.gov/Archives/edgar/data/2119322/000143774926017527/desp20260512_8k12b.htm>
- <https://www.sec.gov/Archives/edgar/data/2104052/000119312526251752/d258410d8k.htm>
- <https://www.sec.gov/Archives/edgar/data/2115436/000119312526291990/d71068d8k12b.htm>
- <https://www.sec.gov/Archives/edgar/data/2143673/000149315226034947/form8-k12b.htm>
- <https://www.sec.gov/Archives/edgar/data/2126198/000110465926083106/tm2620278d1_8k12b.htm>
- <https://www.sec.gov/Archives/edgar/data/2136387/000110465926100334/tm2623736d2_8k12b.htm>
- <https://www.sec.gov/Archives/edgar/data/1515964/000110465926085075/tm2620533d1_8k12b.htm>
- <https://www.sec.gov/Archives/edgar/data/876661/000087666126000593/ruleprovisionnotice.htm>
- <https://www.sec.gov/Archives/edgar/data/1143313/000114331326000042/ruleprovisionnotice.htm>
- <https://www.sec.gov/Archives/edgar/data/1515964/000110465926098876/goro-20260819xex99d2.htm>

Artifacts: `data/reference/proposals/2026-11-14_round2_reuse/adjudication_packet.json`, `data/reference/proposals/2026-11-14_round2_reuse/posthoc_case_rows.csv`, `data/reference/proposals/2026-11-14_round2_reuse/verified_issuer_transitions_proposed.csv`, `docs/ROUND2_REUSE_ADJUDICATION.md`, `scripts/validate_round2_reuse_adjudication.py`, `tests/test_round2_reuse_adjudication.py`, `data/reference/proposals/2026-11-14_round2_reuse/validation.json`

## R000122: Will an optional issuer-scoped symbol-gap exclusion table independently prevent exact identity spans and possible boundary windows from crossing a documented nonuse interval?

**implemented** · 2026-11-14 · Codex reuse adjudication agent · live

Action: Added independent loading and validation of symbol_gap_exclusions in quality.py without changing the paired security-table contract. Added focused tests for schema, source provenance, canonical symbols, positive unpadded CIKs, date order, scope, empty tables, exact and possible-window intersections, unrelated issuer/ticker isolation, and Parquet release loading.

Outcome: The independent table is audited when present and causes documented_symbol_gap_overlap errors when the same ticker and CIK intersects a verified gap through either the exact period or its possible window. Other issuers and tickers are unaffected. All 73 quality and security lifecycle tests pass.

Evidence: {"error_code": "documented_symbol_gap_overlap", "initial_experiment": "An empty schema-valid Arrow-string exclusion table initially exposed an empty-series type error. The optional audit now accepts schema-valid empty tables without row validation; regression passes.", "scope": "reviewed_issuer_only_not_global_ticker_absence", "test_command": "python -m pytest tests/test_quality.py tests/test_security_lifecycle.py -q", "tests_failed": 0, "tests_passed": 73}

Limitations: This work audits supplied documented gaps; it does not establish new gaps or change identity reconstruction, canonical references or ML labels. GORO source disagreement remains explicit, and its current high-confidence snapshot boundary is not verified.

Next step: Integrator should rebuild identity tables using the separately implemented clipping logic, export symbol_gap_exclusions, run the full release gate and complete regression suite, and import this contribution into the central journal.

Artifacts: `src/ticker_afterlife/quality.py`, `tests/test_quality.py`, `docs/ROUND2_REUSE_ADJUDICATION.md`

## R000123: Can genuinely additional pre-EDGAR and 1990s ticker documents expand discovery without fabricating identity lifetimes?

**implemented** · 2026-11-14 · Codex / historical sources round 2 · live

Action: Implemented a bounded public HTML collector and source adapter. Retained a 7 April 1997 public forwarded symbol inventory, six FINRA-hosted primary NASD NMS notices, five discovery pages, acquisition timestamps and SHA-256 manifests. Staged evidence only; the integrator copied the frozen proposal to historical_document_evidence.parquet and added that file to the supplemental historical-evidence loop.

Outcome: 9,995 published document claims cover 9,844 symbols: 9,600 inventory claims and 395 NASD claims. The seven publication days span 1984-05-29 to 1997-04-07. Against the frozen 94,705-symbol discovery baseline, 298 distinct symbols are newly evidenced (236 inventory; 62 NASD). A separate historical-evidence-only comparison finds 844 additional symbols; that larger denominator comparison is not the net discovery contribution. No CIK, identity run, exchange delisting or event boundary was generated.

Evidence: {"accepted_claims": 9995, "baseline_sha256": "2382a84349f600ea5dd48e74e8116b1aec91d07f65680a6dac87cfeeae0dbb4a", "baseline_unique_symbols": 94705, "distinct_publication_days": 7, "distinct_ticker_publication_day_pairs": 9988, "evidence_sha256": "c9535de185284d3530cfc5d8553525bf9688eb8565b58207557d0422f1944fed", "manifest_sha256": "8922fbf320fbdfc4db9103d48a916b2d9623e6e88a92e54a89f85467d2dacad6", "net_new_discovery_symbols": 298, "new_symbols_absent_historical_evidence_only": 844, "pending_nms_claims_without_action_date": 14, "raw_bytes": 1809786, "raw_documents": 12, "separate_printed_action_date_claims": 381, "tests": "14 focused tests passed; all raw/output SHAs, counts, blank CIK/CUSIP, publication-point dates and absence of event columns independently verified. An isolated integration test compares actual claims/votes/events/trading observations and SEC-corroborated ML pair readers before and after adding a conflicting historical claim: evidence changes; all those identity/training inputs remain unchanged.", "unique_symbols": 9844}

Limitations: The mailing-list inventory is unverified and may have been stale when posted. NASD NMS status is not exchange listing status; pending/scheduled actions are not independently verified execution. Publication metadata assert days, not actual historical publication timestamps. Multiple security types are retained and these are not counts of companies. Six notices share one upstream publisher. Public access does not establish an affirmative redistribution license for either family; no CC0 or publisher endorsement is claimed.

Next step: Keep both source families evidence-only during the frozen core rebuild. Review explicit historical transitions against independent primary issuer filings before curating any CIK or boundary. Preserve attribution and source-specific terms for any redistribution.

Sources:

- <https://user.xmission.com/~mcjathan/cgi/lwgate.cgi/CANSLIM/archives/v01.n130/Date/article-22.html>
- <https://www.finra.org/rules-guidance/notices/89-81>
- <https://www.finra.org/rules-guidance/notices/93-91>
- <https://www.finra.org/rules-guidance/notices/84-29>
- <https://www.finra.org/rules-guidance/notices/84-59>
- <https://www.finra.org/rules-guidance/notices/84-49>
- <https://www.finra.org/rules-guidance/notices/84-67>

Artifacts: `src/ticker_afterlife/sources/historical_documents.py`, `scripts/collect_historical_documents.py`, `tests/test_historical_documents.py`, `docs/SOURCE_REVIEW.md`, `data/raw/continuation/2026-11-14-round2-historical/manifest.json`, `data/raw/continuation/2026-11-14-round2-historical/historical_document_facts.parquet`, `data/raw/continuation/2026-11-14-round2-historical/proposed_historical_evidence.parquet`, `data/release/historical_document_evidence.parquet`

## R000124: Does whitespace parsing invent bare ticker claims from printed class and warrant suffixes?

**corrected** · 2026-11-14 · Codex / historical sources round 2 · live

Action: Inspected original fixed-width rows and corrected the new inventory adapter to parse the verified eight-character symbol field. Rows such as BRK  A and ZLC X remain quarantined rather than moving the class/warrant code into the company name. Expanded later NASD title/header recognition and distinguished reported joined, pending and prospective NMS claims.

Outcome: The preliminary whitespace interpretation of 9,709 inventory claims with 50 flagged rows was corrected before release integration to exactly 9,600 simple-symbol claims and 167 quarantined spaced-symbol fields. Three non-data notice routing tables are also excluded. Every raw line, source row locator and rejected layout remains auditable. A short schedule lead-in may reuse only a unique explicitly printed matching month/day from the preceding paragraph; no year or CIK is guessed.

Evidence: Fourteen tests cover fixed-width class/warrant traps, publication/effective-date separation, prospective versus retrospective/pending status, original new/old roles, unsupported fixed-income tables, canonical source scope, real date validation, index discovery, and isolated release/claims/vote/event/ML non-contamination. Final SHA-verified data contain 167 prospective NMS claims, 124 reported NMS claims, 56 NMS deletion claims, 34 new/old symbol-or-name role claims and 14 pending claims. Same-symbol name changes remain name claims, not ticker reuse.

Limitations: Spaced class/suffix spellings remain unresolved rather than guessed. Names in combined New/Old Security cells are preserved as printed instead of heuristic name splitting. Reported or announced dates do not automatically validate security continuity.

Next step: A future reviewed mapping can recover explicit class/warrant fields only with source-specific semantics and regression tests; do not add bare root symbols from those rows.

Sources:

- <https://user.xmission.com/~mcjathan/cgi/lwgate.cgi/CANSLIM/archives/v01.n130/Date/article-22.html>
- <https://www.finra.org/rules-guidance/notices/89-81>
- <https://www.finra.org/rules-guidance/notices/93-91>
- <https://www.finra.org/rules-guidance/notices/84-29>
- <https://www.finra.org/rules-guidance/notices/84-59>
- <https://www.finra.org/rules-guidance/notices/84-49>
- <https://www.finra.org/rules-guidance/notices/84-67>

Artifacts: `src/ticker_afterlife/sources/historical_documents.py`, `tests/test_historical_documents.py`, `data/raw/continuation/2026-11-14-round2-historical/parser_quarantine.json`

## R000125: Can all historical NASD notices be considered collected after first-page discovery and intermittent host errors?

**partial** · 2026-11-14 · Codex / historical sources round 2 · live

Action: Attempted primary FINRA index/notice downloads. Initial HTTP 429 and a later batch HTTP 429 stopped further requests to that host; preserved the partial run manifests. After cooldown, a smaller public request pass spaced notices 30 seconds apart succeeded. No challenge bypass or alternate-host evasion was used.

Outcome: Six actual raw NASD notice documents are retained with HTTP-200 acquisition metadata, not merely links or transcriptions. The four fetched year-index pages for 1984, 1989, 1993 and 1996 each contain 40 notice rows; a larger requested items_per_page value was ignored. Twenty-one candidate links were discovered across those bounded pages. This does not constitute a complete annual or 1983-1996 corpus; no relevant title on the 1996 first page is not proof of historical absence.

Evidence: collection_run_20261114T1214028036420000.json preserves the HTTP-429 response for notice 84-49 and skipped-after-host-block outcomes. collection_run_20261114T1218280116290000.json preserves the following offline partial run. The final manifest records six accepted notice parsers and bounded first-page index dispositions. Collection caps each document at 4 MiB, the current download run at 40 MiB and requested notices at 30.

Limitations: No claim of complete yearly collection, uninterrupted coverage, or guaranteed future host availability. Historical CMS dates may express only a publisher-asserted day. A currently successful cache does not erase previous access failures.

Next step: For a later bounded expansion, inspect and follow actual publisher pagination links, retain HTTP dispositions and honor rate limits. Do not blindly repeat the blocked large batch or infer absence from an empty page/candidate set.

Sources:

- <https://www.finra.org/rules-guidance/notices>

Artifacts: `scripts/collect_historical_documents.py`, `data/raw/continuation/2026-11-14-round2-historical/collection_run_20261114T1214028036420000.json`, `data/raw/continuation/2026-11-14-round2-historical/collection_run_20261114T1218280116290000.json`, `data/raw/continuation/2026-11-14-round2-historical/notice_candidates.json`

## R000126: Are NASD FIPS symbol-change notices usable as historical equity identity evidence?

**rejected** · 2026-11-14 · Codex / historical sources round 2 · live

Action: Reviewed primary notice leads 96-79 and 98-41 and checked their fixed-income subject matter before designing the equity-table parser.

Outcome: Rejected these leads for this equity collector: FIPS denotes fixed-income bond information here. Coupon/maturity/FIPS table guards prevent bond symbols from silently entering the new stock evidence layer. No FIPS bond rows were ingested.

Evidence: The dedicated fixed-income test rejects a symbol/company table carrying coupon and maturity columns even inside a scoped NMS article.

Limitations: A page title mentioning symbols does not identify the instrument class. This rejection concerns the equity identity task, not the usefulness of those documents for bond research.

Next step: Keep instrument-class screening ahead of ticker canonicalization when expanding the notice corpus.

Sources:

- <https://www.finra.org/rules-guidance/notices/96-79>
- <https://www.finra.org/rules-guidance/notices/98-41>

Artifacts: `src/ticker_afterlife/sources/historical_documents.py`, `tests/test_historical_documents.py`

## R000127: Does retaining original numeric, legal-form, class and suffix information improve issuer-disjoint name matching without memorizing issuer identifiers?

**verified** · 2026-11-14 · Codex / round-two ML comparison · live

Action: Registered one raw-information representation block before fitting. Kept the existing logistic and gradient-boosting learners and fixed thresholds. Compared baseline and raw_v2 on the exact same frozen 20,604 input pairs and 15 issuer-fold-pair splits. Excluded all 13 original hard_same_ticker diagnostic pairs from every training fit for both representations; both endpoint CIKs remain absent from each held-out pair's training set. No adjudication files or labels were read.

Outcome: On 20,591 primary non-diagnostic weak-label pairs, logistic errors fell from 1,043 to 884 (269 corrected, 110 newly wrong); F1 increased from 0.93719 to 0.94655, AUC from 0.98283 to 0.98780 and average precision from 0.97062 to 0.97561. Boosting errors fell from 932 to 647 (409 corrected, 124 newly wrong); F1 increased from 0.94330 to 0.96027, AUC from 0.98398 to 0.98839 and average precision from 0.95887 to 0.96261. The candidate improves this bounded benchmark while introducing some new errors.

Evidence: ["data/experiments/round2_ml/design.json was written before fitting; one representation block and unchanged learners, no hyperparameter search.", "Each representation retains genuine held-out predictions, split-level training/exclusion metadata, per-kind metrics and class-specific abstention coverage.", "The previous release is frozen with SHA256 manifest under baseline_release; its training rule differs because it did not globally exclude the 13 diagnostic rows.", "The original registered script snapshot remains in registered_protocol.py. Reporting-only changes for figure layout and explicit research-model export are separately recorded in reporting_revision.json; fitting is forbidden under that reporting amendment."]

Limitations: ["Retrospective sampled weak labels measure company-name agreement, not verified legal-filer continuity, security identity, full historical coverage or trading usefulness.", "Issuer-disjoint splitting does not remove corporate-family, source-format or temporal dependence. No independent temporal/source/family test or calibrated risk guarantee is established.", "Pair outcomes share issuers and cross-validation training sets overlap; no independent-fold significance claim or ordinary independent-pair confidence interval is made.", "Positive results do not show which individual raw feature causes the gain; this is one combined representation ablation."]

Next step: Replicate on independent human-verified legal-identity labels, time/source/family-held-out data and separately evaluated security classes before any resolver or acceptance-threshold deployment.

Artifacts: `scripts/evaluate_ml_round2.py`, `data/experiments/round2_ml/baseline_release/manifest.json`, `data/experiments/round2_ml/design.json`, `data/experiments/round2_ml/registered_protocol.py`, `data/experiments/round2_ml/reporting_revision.json`, `data/experiments/round2_ml/metrics.csv`, `data/experiments/round2_ml/summary.json`, `data/experiments/round2_ml/paired_error_changes.csv`, `data/experiments/round2_ml/feature_comparison.png`

## R000128: Does legacy name normalization hide useful original digit information, and are form/class disagreements equivalent to identity labels?

**verified** · 2026-11-14 · Codex / round-two ML comparison · live

Action: Audited raw versus normalized digit comparisons and added symmetric, stateless pair-comparison features. Added regression coverage for original digit differences, canonical legal-form aliases, share classes and literal trailing slash tags. Preserved the original feature vector for legacy model compatibility.

Outcome: On the frozen 20,604 pairs, legacy digits_mismatch is nonzero on 1,296 rows and original_digits_mismatch on 4,087 rows, recovering 2,791 additional original digit disagreements. Legal-form, class and suffix disagreements remain learned comparison inputs; no rule forces different legal identities or infers a real jurisdiction from a trailing tag.

Evidence: ["Example 12 Inc versus Example 34 Inc loses its numeric disagreement in legacy normalization but retains it in raw_v2.", "The legacy digit feature is not universally constant: embedded numeric tokens can survive normalization. The finding is loss of some original digit information.", "Inc/Incorporated and N.V./NV aliases are tested; Inc/LLC, Class A/Class B and /CA versus /US differences are represented without deterministic identity labeling."]

Limitations: ["Name tokens can describe marketing labels, old entities, share classes or filing conventions; lexical differences alone do not establish historical ownership or legal continuity."]

Next step: Review remaining errors by source formatting and legal-identity scope rather than introducing issuer-specific overrides into the learned features.

Artifacts: `src/ticker_afterlife/ml.py`, `tests/test_ml_round2.py`

## R000129: How does the predeclared representation behave on the original 13 uncertain same-ticker cases without using them for training or tuning?

**verified** · 2026-11-14 · Codex / round-two ML comparison · live

Action: Kept the original weak-negative labels and reported the 13 cases only as a separate post-hoc diagnostic, globally excluded from every training fit. Did not read independent legal-source adjudications, relabel these pairs or select features/thresholds using their outcomes.

Outcome: Logistic disagreement with the original weak labels remained 6 of 13 for both representations; boosting disagreement declined from 7 to 3 of 13. The rule baseline disagreed on 9 of 13. These small post-hoc numbers are separate from the 20,591-pair primary comparison and do not establish legal truth.

Evidence: ["tests/test_ml_round2.py captures training indices and verifies that diagnostic rows never enter training and that baseline/raw_v2 use identical test folds."]

Limitations: ["Only 13 rows; all original labels are weak negatives. Different CIKs can reflect reorganizations, and human legal-source adjudications must remain a separately scoped assessment."]

Next step: Keep legal-issuer, company-name and security-class assessments separate when incorporating the independent evidence review into reports.

Artifacts: `data/experiments/round2_ml/metrics.csv`, `tests/test_ml_round2.py`, `scripts/evaluate.py`

## R000130: Can the improved portable model be shared reproducibly while retaining the original resolver and saved-model compatibility?

**implemented** · 2026-11-14 · Codex / round-two ML comparison · live

Action: Exported an explicitly versioned raw_v2 logistic research model trained on the 20,591 non-diagnostic pairs. Added declared feature-set dispatch, exact feature-list validation, legacy JSON support and roundtrip tests. Integrated the paired comparison and figure into the main report generator. Kept the legacy name_model.json and resolver heuristics unchanged.

Outcome: data/release/name_model_raw_v2.json declares research_name_matching_not_production_resolver, version raw_v2_20261114, its training scope and uncalibrated score status. The exported model reproduces the staged model's example predictions. One command, python scripts/evaluate_ml_round2.py, verifies cached experiment hashes and regenerates the comparison, figure and explicit research export. Relevant regression suite passed: 18 tests, with two existing sklearn/SciPy optimizer deprecation warnings. Figure visually reviewed; main-report integration smoke verified matching population and the primary 0.96027 boosting F1.

Evidence: ["Executed python -m pytest -q tests/test_ml_round2.py tests/test_evaluation_continuation.py tests/test_selective.py: 18 passed.", "The experiment command checks the frozen baseline hashes, paired split identities and cached OOF/validation hashes. Legacy model hash is checked unchanged during research export.", "The raw_v2 portable artifact has 28 declared features; legacy models without feature_set still receive the original 11-feature vector."]

Limitations: ["The .5 decision threshold is unchanged and uncalibrated. No automatic acceptance policy, legal-identity override, production resolver replacement or boosting deployment is introduced."]

Next step: Integrator should rerun the full project suite and main report after historical-source integrations, then import this contribution with scripts/log_research.py.

Artifacts: `data/release/name_model_raw_v2.json`, `src/ticker_afterlife/ml.py`, `scripts/evaluate_ml_round2.py`, `scripts/evaluate.py`, `tests/test_ml_round2.py`

## R000131: Can report readers distinguish the improved paired research model from the original benchmark and its different training rule?

**implemented** · 2026-11-14 · Codex / round-two ML validation follow-up · live

Action: Moved the paired 20,591-pair raw_v2 comparison to the start of the ML report section. Labeled the original benchmark and original abstention diagnostics separately. Kept original baseline metrics and per-kind CSV diagnostics, while removing the second displayed legacy same-ticker abstention table. Added a report-order smoke test without rerunning model fitting.

Outcome: The ML section now presents the current versioned research model before the reproducibility baseline, explains global diagnostic exclusion versus the original training rule, and includes each research comparison and original baseline subsection once.

Evidence: ["tests/test_ml_round2_integrity.py::test_report_leads_with_paired_comparison_and_includes_legacy_once passed."]

Limitations: ["This changes report presentation, not the measured model results or training populations. The integrator still needs to regenerate the complete main report after source integration."]

Next step: Regenerate docs/RESULTS.md during the integrated release checks.

Artifacts: `scripts/evaluate.py`, `tests/test_ml_round2_integrity.py`

## R000132: Could malformed portable models or stale experiment caches silently produce plausible-looking predictions or reports?

**verified** · 2026-11-14 · Codex / round-two ML validation follow-up · live

Action: Added saved-model schema/version, vector shape, finite-value, positive-scale and threshold checks before prediction. Added cache checks for complete original names, labels, CIKs, order, folds, feature-set metadata, finite scores in [0,1], and recomputed split-level training exclusions. Anchored OOF files, metadata and the staged candidate with a post-fit SHA256 manifest, explicitly distinguished from preregistration. Preserved original registered ML implementation bytes before changing inference checks; cached reuse requires an AST-identical full module after excluding only predict and validate_saved_model. Any fitting, feature, constant or import change requires a new experiment directory. Recorded the validation-only amendment without replacing the earlier reporting amendment.

Outcome: Found and fixed a genuine shape-validation gap: a one-element scaler vector could previously broadcast across every feature silently. Legacy unversioned baseline JSON remains supported. The cached experiment reran successfully with verified original outputs and unchanged primary results: logistic F1 0.94655 and boosting F1 0.96027. No models were refitted. Relevant regression suite: 28 passed, with two sklearn/SciPy optimizer deprecation warnings.

Evidence: ["Executed python -m pytest -q tests/test_ml_round2.py tests/test_ml_round2_integrity.py tests/test_evaluation_continuation.py tests/test_selective.py: 28 passed.", "Executed python scripts/evaluate_ml_round2.py: verified cached baseline and raw_v2 predictions reused, unchanged metrics, versioned research export regenerated.", "Original registered ML hash 00e0073f96aaebe37cf549eceb60d5773933930d51d306cb70d43b859cd5c812 preserved by registered_ml_implementation.py.", "Regression tests reject wrong vector lengths, nonfinite values, unsupported model schema, corrupted original pair labels/names/folds, wrong feature metadata and inconsistent exclusion counts. They also verify that a fitting or feature change fails the training-AST compatibility check."]

Limitations: ["Post-fit integrity hashes detect accidental changes; they are not evidence that result values were known before fitting and are not claimed as preregistered outcomes.", "The training compatibility check permits only explicitly scoped inference-entry-point changes. It does not authorize revised fitting or feature extraction under the old protocol.", "Ordinary main-report generation retains its previous behavior of fitting and saving the legacy baseline; only the round2 experiment/export guarantees no mutation of the current legacy model during that command. Original released bytes remain frozen in baseline_release."]

Next step: Run the complete project suite after the integrated core rebuild and keep the paired experiment's original training protocol immutable.

Artifacts: `src/ticker_afterlife/ml.py`, `scripts/evaluate_ml_round2.py`, `tests/test_ml_round2_integrity.py`, `data/experiments/round2_ml/registered_ml_implementation.py`, `data/experiments/round2_ml/fitted_artifact_manifest.json`, `data/experiments/round2_ml/validation_revision.json`

## R000133: Does the new issuer-scoped symbol-gap integration preserve query bounds under splitting, empty frames, multiple gaps, repeated application and earlier reconstruction cutoffs?

**corrected** · 2026-11-14 · Codex reuse adjudication agent · live

Action: Read the new gap module, build integration, API metadata and release audit; ran 300 deterministic in-memory three-gap interval probes and empty identity/API probes. Reported a future-cutoff equality bug for root to fix. Corrected empty Arrow-string boolean predicates in the generic quality date/order helpers and added a schema-valid empty-release regression.

Outcome: All 300 multi-gap cases preserved interval safety, unique keys, idempotence and both inputs. Root corrected the cutoff equality case that manufactured a next-day active successor. Empty scalar and bulk APIs already abstained correctly; the generic empty release audit now passes. All 83 focused identity-gap, quality and security tests passed.

Evidence: {"focused_test_command": "python -m pytest tests/test_identity_gaps.py tests/test_quality.py tests/test_security_lifecycle.py -q", "focused_tests_failed": 0, "focused_tests_passed": 83, "future_cutoff_reproduction": "as_of and gap end 2021-11-08 incorrectly created active HTZ period from 2021-11-09 before the root guard; after fix the next-day query returns unknown.", "generic_empty_audit_fix": "Mapped ISO-date predicates explicitly cast to bool before logical operations; missing-column errors unchanged.", "independent_gap_intervals_per_trial": 3, "interval_probe_trials": 300, "random_seed": 101}

Limitations: The probes are synthetic implementation checks, not external historical validation. The current nonempty 2026 reconstruction is unaffected by the two edge-case fixes. Root owns full rebuild, full tests and package verification. No additional reference or ML changes were made in this review.

Next step: Integrator should run final full regression and wheel checks after the fixes, and append this contribution to the central research journal.

Artifacts: `src/ticker_afterlife/identity_gaps.py`, `src/ticker_afterlife/quality.py`, `tests/test_identity_gaps.py`, `tests/test_quality.py`, `data/validation/round2_gap_review_20261114.json`

## R000134: Does frozen historical integration preserve every accepted source claim and reproduce novelty against the integrator's saved baseline?

**verified** · 2026-11-14 · Codex / frozen historical integration audit · live

Action: Performed a read-only audit of all raw files, a full adapter reparse, independent source-line/table-cell checks, the frozen discovery baseline and historical.build_evidence(). Wrote a separate validation JSON without changing any release input, source, manifest or production table.

Outcome: All 12 raw files match recorded SHA-256 and size; no acquired HTML is omitted. All 9,995 full fact signatures reparse identically. The saved 94,705-symbol baseline has the same recorded SHA and reproduces the exact 298 new symbols (236 inventory and 62 NASD). Independent original-row checks found zero discrepancies across 9,995 name/symbol/locator/direction checks and 214 explicit numeric date cells. The evidence builder returns all 9,995 new provenance keys exactly once within 385,713 total rows. No additional quarantine was identified within the evidence-only scope.

Evidence: Frozen proposal SHA-256 remains c9535de185284d3530cfc5d8553525bf9688eb8565b58207557d0422f1944fed and matches the release input. Every staged factual column matches the built row as a string except numeric count representation: n_observations integer 1 becomes string 1.0 after heterogeneous source concatenation, preserving the numeric count. All 167 prospective NMS claims have future printed schedules; no reported entry/change/deletion claim has a future action date. All 14 pending claims have no action date. No encoding replacement/mojibake or slipped single-letter class prefix was found in accepted names.

Limitations: This audit verifies preservation and safe evidence semantics, not the truth of every historical printed claim. NASD exchange=NASDAQ is document market context rather than independently verified venue on publication day. announced_effective_date includes retrospectively printed action dates and must be interpreted with claim_type/effective_date_basis. Seven same-symbol source changes yield 14 intentional role rows, not seven ticker reuse transitions. Literal warrant expiration placeholders remain descriptors, never evidence dates.

Next step: Keep the frozen inputs unchanged during the active core rebuild. Carry the nonblocking metadata interpretation notes into any future public data dictionary; retain evidence-only routing and avoid treating row roles as independent corroboration.

Sources:

- <https://user.xmission.com/~mcjathan/cgi/lwgate.cgi/CANSLIM/archives/v01.n130/Date/article-22.html>
- <https://www.finra.org/rules-guidance/notices/84-29>
- <https://www.finra.org/rules-guidance/notices/84-49>
- <https://www.finra.org/rules-guidance/notices/84-59>
- <https://www.finra.org/rules-guidance/notices/84-67>
- <https://www.finra.org/rules-guidance/notices/89-81>
- <https://www.finra.org/rules-guidance/notices/93-91>

Artifacts: `data/raw/continuation/2026-11-14-round2-historical/frozen_integration_validation.json`, `data/raw/continuation/2026-11-14-round2-root/baseline/universe.parquet`, `data/raw/continuation/2026-11-14-round2-historical/manifest.json`

## R000135: Can documented issuer-scoped ticker non-use prevent the core resolver from falsely bridging a surviving issuer through a ticker change?

**implemented** · 2026-11-14 · Codex / root integration · live

Action: Added identity_gaps.py and applied validated scoped exclusions after name-derived CIK enrichment and before final summaries. Clip exact and possible windows, split only existing spans, resequence keys, preserve raw claims, unrelated owners and alternate tickers, and expose source metadata plus an independently audited release table. Integrated seven validated corporate-date reference rows and the frozen historical evidence-only file before starting the full rebuild.

Outcome: Targeted tests verify scalar and bulk unknown results inside the HTZ/1657853 gap and stable endpoints. Independent review found and corrected a cutoff-equality successor invention and an empty Arrow-mask release-audit error. Final code suite has 439 passes, zero failures/errors/skips; 300 deterministic multi-gap probes pass. Latest isolated offline wheel passes resolve plus three security APIs. Full core rebuild remains running at this entry; release counts and actual boundary outcomes will be recorded after completion.

Evidence: ["data/validation/round2_pytest.xml: 439 tests, zero errors/failures/skips.", "data/validation/round2_gap_review_20261114.json: 300 valid multi-gap probes, cutoff correction and empty-frame review.", "data/validation/round2/wheel_portability.json: latest code-wheel build/install and restored security reference smoke.", "Canonical transition loader validated four original plus seven proposed legal rows; GORO deliberately excluded.", "Historical source SHA and empty CIK constraint checked before copying 9,995 evidence-only rows."]

Limitations: ["Synthetic probes verify specified properties, not external historical truth.", "The right split is not manufactured on or after a cutoff equal to the last gap day.", "No global ticker absence, trading continuity, population accuracy or score calibration is inferred.", "The frozen source inputs were reviewed before rebuild; input SHA fingerprints were sampled during the active rebuild and are explicitly not pretended pre-build timestamps."]

Next step: Complete the active rebuild, run the actual release gate and legal/HTZ integration probes, rerun evaluation and regenerate current reports/figures/counts.

Sources:

- <https://infomemo.theocc.com/infomemos?number=47774>
- <https://infomemo.theocc.com/infomemos?number=49547>

Artifacts: `src/ticker_afterlife/identity_gaps.py`, `src/ticker_afterlife/build.py`, `src/ticker_afterlife/api.py`, `src/ticker_afterlife/security.py`, `src/ticker_afterlife/quality.py`, `tests/test_identity_gaps.py`, `data/reference/verified_issuer_transitions.csv`, `data/release/historical_document_evidence.parquet`, `scripts/summarize_round2.py`, `docs/OPEN_QUESTIONS.md`, `docs/IDEAS.md`

## R000136: Can another reviewer rerun the exact deterministic 300-case multi-gap interval probe on the final implementation?

**verified** · 2026-11-14 · Codex reuse adjudication agent · live

Action: Saved the original seed, sampling ranges, three disjoint gaps and safety/idempotence/immutability assertions in scripts/check_identity_gap_intervals.py, and executed the standalone script once against the final implementation.

Outcome: All 300 cases passed on final code. The output records the run timestamp, Python and pandas versions, generated-input fingerprint, implementation hash and script hash. No implementation or regression test files were changed for this replay.

Evidence: {"command": "python scripts/check_identity_gap_intervals.py", "generated_bounds_sha256": "224e86620b98766b9c6960e9d16124fe9fbb00d644d430af85d743b3d7d0456d", "implementation_sha256": "888e45bad60688da6c494e2144aa9d9fae539e5ab9022c18ec042be03ffce454", "recorded_at_utc": "2026-11-14T12:45:25.805264+00:00", "regression_suite_expanded": false, "seed": 101, "status": "passed", "trials": 300}

Limitations: Synthetic finite-period interval safety checks are not historical validation or proof of complete preservation of every possible ownership date. The regression suite was not expanded by this reproducibility task.

Next step: Integrator can include the runnable probe and its final-code result in the final validation manifest and append this small contribution to the central research record.

Artifacts: `scripts/check_identity_gap_intervals.py`, `data/validation/identity_gap_interval_probe_20261114.json`, `data/validation/round2_gap_review_20261114.json`

## R000137: Do the deeply reviewed historical documents, legal handoffs and ML extension survive a complete rebuilt release and report rerun?

**verified** · 2026-11-14 · Codex / root final integration · live

Action: Completed one full stored-input reconstruction, regenerated the curated security exports, discovery inventory, release quality audit, original benchmark, versioned paired feature report, Quotelinks diagnostic, source diagnostics, security graph, current status and second-continuation comparison graph/report. Preserved baseline tables and prior reports. Verified legal-date scalar and bulk queries, Hertz gap queries, source-input fingerprints and final installed-wheel source parity.

Outcome: Final release: 70,873 identity periods, 56,089 identity tickers, 26,317 NYSE/Nasdaq stock periods, 385,713 historical evidence rows and 95,003 discovery symbols. Historical acquisition adds exactly 9,995 claims and 298 new symbols versus frozen release baseline. All seven integrated legal-date queries return the documented successor in scalar and bulk APIs. HTZ/1657853 is excluded from both exact and possible candidates during its primary-documented gap. Full post-rebuild suite: 439 passed, zero failures/errors/skips. Release gate: zero invariant errors, 140,322 warning occurrences retained. Main gold smoke cases: 18/18. Source diagnostics: 32 named sources,18 publisher buckets, no stale inventory warnings. Paired weak-label boosting F1 increases0.94330 to0.96027 and errors932 to647 on20,591 primary rows; logistic F1 increases0.93719 to0.94655. New adjudication labels never enter training; all13diagnostic rows are globally excluded specifically in the paired experiment.

Evidence: ["data/validation/round2/integration_summary.json: frozen baseline hashes, actual counts, seven legal queries and Hertz probes.", "data/validation/round2/legal_query_smoke.json and legal_bulk_query_smoke.csv verify exported-table API behavior.", "data/validation/round2_pytest.xml records439 tests with no errors,failures or skips after the rebuild.", "data/release/quality_report.json records0 errors and140322 warning occurrences, including6010 undated issuer periods and34430 unconfirmed events.", "data/release/source_diagnostics.json confirms synchronized inventory with32 named sources/18 known or explicit unmapped publisher buckets.", "The558 additional released events come from refreshing pre-existing stored change_pages input (raw file modified12:01:42UTC, before12:22:19 core start); the new historical document parser adds no boundary events.", "All23 input fingerprints sampled during the rebuild still match after completion.", "Latest wheel SHA256269273c2d91fb1549b185f19aa5361d9fa34ae1ae199021a3612304aef8400e9 installs offline outside the checkout; all37 packaged Python files match current sources.", "Separate124-row security stress rerun retains70unknown,39ok,9mixed-line,5transition-day and1issuer-scoped-gap diagnostics."]

Limitations: ["GORO legal merger is verified but primary listing statements conflict; no forced transition/gap and no claim its current snapshot boundary is adjudicated.", "Acquisition includes multiple security types and weaker publication claims; discovery counts are not company counts or completeness.", "Seven adjudicated legal handoffs and18smoke cases are not independent population-accuracy estimates.", "Weak-label improvements and300synthetic probes do not establish calibrated deployment error or live-trading availability.", "The legacy baseline rerun retains its original training design, separately from the paired experiment with all13 diagnostic rows globally excluded.", "Prior failed/blocked access, parser corrections, uncertain publication dates and rights limitations remain in the journal/reports."]

Next step: Current requested continuation is complete. Future research should obtain independent unseen corporate-family cases, dated GORO exchange/first-trading evidence, and authenticated older archival identifier files before broadening claims.

Sources:

- <https://www.sec.gov/Archives/edgar/data/2086841/000121390026071131/ea0295552-8k12b_cbak.htm>
- <https://www.sec.gov/Archives/edgar/data/2119322/000143774926017527/desp20260512_8k12b.htm>
- <https://www.sec.gov/Archives/edgar/data/2104052/000119312526251752/d258410d8k.htm>
- <https://www.sec.gov/Archives/edgar/data/2115436/000119312526291990/d71068d8k12b.htm>
- <https://www.sec.gov/Archives/edgar/data/2143673/000149315226034947/form8-k12b.htm>
- <https://www.sec.gov/Archives/edgar/data/2126198/000110465926083106/tm2620278d1_8k12b.htm>
- <https://www.sec.gov/Archives/edgar/data/2136387/000110465926100334/tm2623736d2_8k12b.htm>
- <https://www.sec.gov/Archives/edgar/data/1117171/000121390026071130/ea0295553-8k_cbak.htm>
- <https://www.sec.gov/Archives/edgar/data/1438231/000143774926017528/dmrc20260427c_8k.htm>
- <https://www.sec.gov/Archives/edgar/data/45876/000119312526251741/d129138d8k.htm>
- <https://www.sec.gov/Archives/edgar/data/34088/000119312526291986/d70995d8k.htm>
- <https://www.sec.gov/Archives/edgar/data/1711570/000149315226034770/form6-k.htm>
- <https://www.sec.gov/Archives/edgar/data/1575828/000110465926086299/tm2621153d3_s8pos.htm>
- <https://www.sec.gov/Archives/edgar/data/1862461/000110465926100333/tm2623609d5_6k.htm>

Artifacts: `docs/ROUND2_CONTINUATION_REVIEW.md`, `docs/RESULTS.md`, `docs/STATUS.md`, `docs/DATA_QUALITY.md`, `docs/SOURCE_REVIEW.md`, `docs/METHOD.md`, `docs/figures/round2_legal_handoffs.png`, `data/experiments/round2_ml/feature_comparison.png`, `data/release/name_model_raw_v2.json`, `data/validation/round2/integration_summary.json`, `data/validation/round2/security_stress_summary.json`, `dist/deep-review-20261114-round2/ticker_afterlife-0.1.0-py3-none-any.whl`

## R000138: Can a bounded expansion of primary historical NASD notices add dated discovery facts beyond the previous six notices?

**verified** · 2026-11-14 · Codex / historical sources round 3 · live

Action: Read the shared journal/registers and source review, reused four SHA-verified index pages, fetched three official 1990-1992 index pages, and acquired twenty additional canonical FINRA-hosted NASD notices at thirty-second request spacing. Skipped the old mailing inventory, six prior accepted notices and two reviewed 1984 policy-only leads. Retained all raw bytes, acquisition metadata, hashes, parser diagnostics and intermediate collection manifests in a separate round-3 cache.

Outcome: Nineteen accepted new notices contribute 1,352 publication claims for 1,225 symbols, including exactly 215 net-new symbols against the frozen 95,003-symbol discovery baseline. One downloaded notice, 91-78, is policy-only and yields no supported equity tables. No HTTP 403/429 occurred in this batch. The new claims cover nineteen publication days from 1984-10-19 through 1993-11-01; this is bounded document coverage, not continuous trading history. No production file was mutated by this worker.

Evidence: {"accepted_claims": 1352, "accepted_notice_documents": 19, "acquired_notice_documents": 20, "baseline_sha256": "ae6d9f6052067bb2fe47fddbaa94079f6b28513760bd4e5ed6f75e345cc82544", "claims_by_type": {"announced_symbol_or_name_change": 294, "nms_designation_deletion_claim": 449, "pending_nms_designation_claim": 24, "prospective_nms_designation_claim": 3, "reported_nms_designation_claim": 582}, "date_facts": {"distinct_publication_days": 19, "distinct_ticker_publication_day_pairs": 1280, "unresolved_underlying_inventory_dates": 0, "with_separate_action_date": 1328}, "frozen_proposal_sha256": "b1f5665fdc6b5180841462c34a9832a40d40f05f3167f6208d1a2a127fd2946b", "net_new_symbols": 215, "newly_downloaded_raw_bytes": 2631970, "raw_manifested_files": 27, "same_symbol_name_or_terms_change_rows": 65, "source_change_rows": 147, "total_manifested_raw_bytes_including_reused_indices": 3323731, "unique_symbols": 1225}

Limitations: All new documents share one NASD publisher family and include warrants, rights, preferreds and other security descriptions. Counts are not companies or independent confirmations. Publisher-asserted publication days differ from entry/change dates; schedules and pending additions do not prove execution. NASD NMS-status changes are not exchange listing/delisting. Modern archived transcriptions may preserve typographical/layout errors. No affirmative open redistribution license was verified; retain attribution and source-specific terms.

Next step: Integrator should append the frozen verified proposal to the prior 9,995 historical document claims, expecting 11,347 document-evidence rows, then rebuild derived evidence/discovery reports. Keep CIK, voting, event and ML-label paths separate.

Sources:

- <https://www.finra.org/rules-guidance/notices/90-84>
- <https://www.finra.org/rules-guidance/notices/91-85>
- <https://www.finra.org/rules-guidance/notices/92-71>
- <https://www.finra.org/rules-guidance/notices/89-75>
- <https://www.finra.org/rules-guidance/notices/90-78>
- <https://www.finra.org/rules-guidance/notices/91-78>
- <https://www.finra.org/rules-guidance/notices/92-64>
- <https://www.finra.org/rules-guidance/notices/93-80>
- <https://www.finra.org/rules-guidance/notices/89-68>
- <https://www.finra.org/rules-guidance/notices/90-71>
- <https://www.finra.org/rules-guidance/notices/91-77>
- <https://www.finra.org/rules-guidance/notices/92-55>
- <https://www.finra.org/rules-guidance/notices/93-75>
- <https://www.finra.org/rules-guidance/notices/89-63>
- <https://www.finra.org/rules-guidance/notices/90-60>
- <https://www.finra.org/rules-guidance/notices/91-66>
- <https://www.finra.org/rules-guidance/notices/92-49>
- <https://www.finra.org/rules-guidance/notices/93-66>
- <https://www.finra.org/rules-guidance/notices/84-56>
- <https://www.finra.org/rules-guidance/notices/89-61>

Artifacts: `data/raw/continuation/2026-11-14-round3-historical/manifest.json`, `data/raw/continuation/2026-11-14-round3-historical/collection_summary.json`, `data/raw/continuation/2026-11-14-round3-historical/historical_document_facts.parquet`, `data/raw/continuation/2026-11-14-round3-historical/proposed_historical_evidence.parquet`, `data/raw/continuation/2026-11-14-round3-historical/parser_quarantine.json`

## R000139: Do new historical notice layouts require evidence-aware parser corrections without changing prior frozen facts?

**corrected** · 2026-11-14 · Codex / historical sources round 3 · live

Action: Added a strict adapter for the exact New/Old Symbol, blank middle header, Date of Change shape only when a nearby heading explicitly identifies symbol/name changes. Quarantined the wrapped TELU/FARA name/date fragments rather than stitching them. Added context handling for prospective joining and retrospective issues listed with explicit Entry Date columns. Reparsed the complete prior frozen source corpus.

Outcome: Recovered twenty valid role claims from the previously unsupported 91-85 change table while preserving all 9,995 prior fact signatures. The TELU/FARA row and its continuation, and printed symbols TIB I and FAB KM, remain quarantined. Eighteen routing tables are excluded as non-data. The final batch distinguishes 582 reported NMS entry claims, 449 NMS deletion claims, 294 new/old symbol/name role claims, twenty-four pending claims and three prospective NMS additions. All 1,328 separate printed action dates retain their exact meanings.

Evidence: Twenty-one focused tests pass across tests/test_historical_documents.py and tests/test_historical_collection.py. The independent validator reproduces 1,352 original row/locator/name/symbol checks, 1,325 numeric action-date cells and three full scheduled dates retained in original context. All previous round-2 facts reparse identically; no previously accepted document is repeated.

Limitations: Header recovery is confined to an exact structure plus explicit surrounding meaning. Quarantined spaced symbols and wrapped fragments are not normalized by guesswork. Sixty-five same-symbol name/terms change rows are not sixty-five ticker reuses; paired roles are not independent confirmations.

Next step: Use authenticated original notices or independent issuer documents to resolve the four quarantined source fragments before any curated symbol or issuer change is proposed.

Sources:

- <https://www.finra.org/rules-guidance/notices/91-85>
- <https://www.finra.org/rules-guidance/notices/92-64>
- <https://www.finra.org/rules-guidance/notices/84-56>
- <https://www.finra.org/rules-guidance/notices/91-77>

Artifacts: `src/ticker_afterlife/sources/historical_documents.py`, `tests/test_historical_documents.py`, `tests/test_historical_collection.py`, `data/raw/continuation/2026-11-14-round3-historical/source_validation.json`

## R000140: Can collection and validation preserve failed attempts, exclude prior documents and reproduce novelty safely?

**implemented** · 2026-11-14 · Codex / historical sources round 3 · live

Action: Extended the collector with notice-only mode and explicit prior/policy exclusions, and ensured zero-accepted-claim attempts retain failure dispositions without replacing reviewed evidence. Added a standalone read-only validator for raw/output SHA and byte counts, source reparsing, independent raw-cell date/name checks, proposal-only semantics, exact baseline novelty and prior frozen-signature preservation.

Outcome: Offline acquisition reproduces the frozen proposal. The validator passes 27 raw hashes, three output hashes, all 1,352 source rows, exact novelty and all 9,995 prior signatures. Tests reject a corrupt cached document, altered facts even after refreshing output hashes, and a first HTTP 429 that must stop the host and preserve the attempt log. The 1982 year is not exposed by the verified index form; recorded that limitation instead of guessing. Policy-only 91-78 is retained raw and rejected; index first pages do not establish full-year completeness.

Evidence: Executed python scripts/validate_historical_collection.py with the round-3 stage, frozen round-3 universe and prior round-2 stage: PASS. Executed python -m pytest tests/test_historical_documents.py tests/test_historical_collection.py -q: 21 passed. The final proposal SHA256 is b1f5665fdc6b5180841462c34a9832a40d40f05f3167f6208d1a2a127fd2946b. New collection_run manifests preserve the early parser dispositions before the final offline correction; old round-2 HTTP-429 failures remain untouched.

Limitations: Hash validation detects byte changes after collection; it does not certify the historical truth of a printed notice or remove modern transcription errors. The current successful bounded batch does not erase earlier access failures or guarantee future host access. No separate authoritative inventory family was added in this round.

Next step: Reuse the validator and offline cache for reporting. Expand only through actual official index links or authenticated archival source links, honoring host limits and preserving unresolved/negative dispositions.

Sources:

- <https://www.finra.org/rules-guidance/notices>
- <https://www.finra.org/rules-guidance/notices/91-78>
- <https://www.finra.org/rules-guidance/notices/84-72>

Artifacts: `scripts/collect_historical_documents.py`, `scripts/validate_historical_collection.py`, `tests/test_historical_collection.py`, `data/raw/continuation/2026-11-14-round3-historical/source_validation.json`, `data/raw/continuation/2026-11-14-round3-historical/collection_summary.json`

## R000141: Does one generic character/token multiset and initialism representation block improve the raw_v2 name matcher under the same bounded evaluation?

**verified** · 2026-11-14 · Codex / round-three lexical ML experiment · live

Action: Declared one ten-feature lexical_v3 block and a model-specific criterion before fitting: strictly higher primary F1 AND fewer primary errors than raw_v2. Registered the exact feature formulas, unchanged learner settings, fixed thresholds/margins, input/implementation/dependency hashes and environment in design.json before candidate fitting. Used the same frozen 20,604 pair population and 15 issuer-fold-pair splits, with all 13 original hard_same_ticker rows excluded from every training fit. No additional candidate, hyperparameter search, adjudication labels, absolute issuer identifiers, learned vocabulary or corpus IDF was used. Kept the implementation isolated from ml.py and the production resolver.

Outcome: On 20,591 primary non-diagnostic weak-label pairs, logistic errors decreased 884 to 776, F1 0.94655 to 0.95291, AUC 0.98780 to 0.98880 and average precision 0.97561 to 0.97862. It corrected 150 prior errors and introduced 42. Boosting errors decreased 647 to 608, F1 0.96027 to 0.96264 and AUC 0.98839 to 0.98859, correcting 94 errors while introducing 55. Both passed the predeclared primary criterion. The lexical logistic model was exported as a versioned research artifact with its own strict predictor; the resolver and previous research artifacts remain unchanged.

Evidence: ["data/experiments/round3_ml/design.json records registered_before_candidate_fitting=true and the registration time 2026-11-14T14:26:46+00:00. The file was created by the runner before invoking candidate.evaluate().", "The block comprises raw/core character bigram/trigram multiset Dice (four), raw/core token-multiset Dice and containment (four), and core initialism-name match plus multi-token initials equality (two). Existing raw_v2 features are retained unchanged as a prefix.", "All per-kind primary error counts improve: logistic positive 308 to 283, near-first-token negatives 532 to 464, random negatives 44 to 29; boosting 316 to 303, 310 to 290 and 21 to 15.", "Executed python scripts/evaluate_ml_round3.py to fit the one registered candidate with two CPU threads, then reran it using verified cached predictions and coefficients with unchanged results."]

Limitations: ["The benchmark has been inspected and revisited across rounds. This is adaptive research on the same sampled weak-label population, not a fresh independent generalization estimate.", "The primary criterion was fixed-threshold F1 and error count. Passing it does not mean all ranking, calibration, diagnostic or coverage measures improve.", "Issuer-disjoint does not establish corporate-family, time or source independence. Rows share issuers and training sets overlap; no naive independent-pair/fold significance claim is made.", "Name matching does not establish legal-filer continuity, historical security identity, first trading dates or deployment precision."]

Next step: Evaluate the frozen representation on newly collected, independently adjudicated corporate families, source conventions and dates; do not select another feature block using the original 13 cases.

Sources:

- <https://users.cecs.anu.edu.au/~christen/publications/mcd2006.pdf>
- <https://www.cs.cmu.edu/~wcohen/postscript/ijcai-ws-2003.pdf>

Artifacts: `src/ticker_afterlife/research_lexical.py`, `scripts/evaluate_ml_round3.py`, `data/experiments/round3_ml/design.json`, `data/experiments/round3_ml/reference_raw_v2`, `data/experiments/round3_ml/oof_lexical_v3.parquet`, `data/experiments/round3_ml/validation_lexical_v3.json`, `data/experiments/round3_ml/artifact_manifest.json`, `data/experiments/round3_ml/metrics.csv`, `data/experiments/round3_ml/paired_error_changes.csv`, `data/experiments/round3_ml/changed_primary_pairs.csv`, `data/experiments/round3_ml/summary.json`, `data/release/name_model_lexical_v3.json`

## R000142: Which negative results and tradeoffs remain after the primary F1/error improvement?

**verified** · 2026-11-14 · Codex / round-three lexical ML experiment · live

Action: Retained all metrics and changed-error rows, reported original 13-row post-hoc diagnostics separately and computed the previously fixed rejection margins with positive/negative class coverage. Added explicit negative findings to the discussion and main report helper without altering the registered candidate, implementation, thresholds or fitting script.

Outcome: Boosting average precision decreased from 0.96261 to 0.95679 despite improved F1 and error count. Its 13-case post-hoc weak-label disagreements increased from 3 to 4 (one corrected and two newly wrong); logistic changed from 6 to 5. At fixed margin 0.45, logistic accepted weak-label error fell 0.011573 to 0.010943, but overall coverage slightly decreased 0.839250 to 0.838813 and positive-class coverage decreased 0.855194 to 0.844007. Boosting primary coverage/error changed 0.929144/0.017405 to 0.932640/0.016611. No threshold was selected from these curves.

Evidence: ["risk_coverage.csv retains the same seven fixed margins, all pair kinds, primary-only overall coverage, accepted error and class-specific coverage.", "The main report helper explicitly says boosting average precision decreases and records post-hoc errors 3 to 4; a smoke check verified those actual values plus the adaptive-reuse limitation.", "No further candidate or model tuning was attempted after observing these tradeoffs."]

Limitations: ["Accepted error is disagreement with sampled weak labels. Scores remain uncalibrated; these rejection curves are not deployment safety guarantees. Only 13 post-hoc diagnostic rows exist and are not an independent test set."]

Next step: Keep both gains and negative findings visible in the integrated class presentation and require independent adjudicated data for calibration or deployment decisions.

Artifacts: `data/experiments/round3_ml/risk_coverage.csv`, `data/experiments/round3_ml/REPORT.md`, `data/experiments/round3_ml/DISCUSSION.md`, `data/experiments/round3_ml/feature_comparison.png`, `scripts/evaluate.py`

## R000143: Can the new representation and portable predictor be reproduced without breaking the earlier experiment or allowing diagnostic leakage?

**verified** · 2026-11-14 · Codex / round-three lexical ML experiment · live

Action: Added semantic bag-multiplicity/empty-name/symmetry tests, captured both learners' training rows to verify global diagnostic and endpoint-issuer exclusion, compared portable JSON predictions against independently fitted sklearn predictions, tested malformed schema/vector/finite-value rejection, checked primary-only selection logic and candidate cache schema/population rejection. Added a report-order test and made the old report unit test explicitly isolate the new optional helper. Reviewed the generated figure and reran the cached command. Did not execute the main report or mutate source inputs/round-two artifacts.

Outcome: 35 relevant tests passed, with four existing sklearn/SciPy optimizer deprecation warnings. Portable predictions match sklearn to absolute tolerance 1e-12 on the test fixture. The artifact has 38 features, trains on 20,591 non-diagnostic pairs and uses ticker_afterlife.research_lexical.predict. Cached regeneration verifies reference and candidate hashes, names, weak labels, folds, schema and exclusion counts. Main report ordering is latest lexical experiment, prior raw_v2 experiment, then original baseline; actual-score smoke checks passed.

Evidence: ["python -m pytest -q tests/test_ml_round3.py tests/test_ml_round2.py tests/test_ml_round2_integrity.py tests/test_evaluation_continuation.py tests/test_selective.py: 35 passed.", "python scripts/evaluate_ml_round3.py: Reusing verified lexical_v3 held-out predictions; same metrics and primary decisions.", "Visual inspection verified readable axes, labels, baseline/candidate legend and explicit repeated-benchmark limitation in feature_comparison.png."]

Limitations: ["The integrator still needs to run the full project suite, wheel check and main reports after the round-three source freeze. The new module is a research API; ml.predict and production resolver behavior are unchanged."]

Next step: Integrator should include the stable module/script in its freeze, rerun complete checks and regenerate RESULTS.md using the new helper before importing this contribution.

Artifacts: `tests/test_ml_round3.py`, `tests/test_ml_round2_integrity.py`, `src/ticker_afterlife/research_lexical.py`, `scripts/evaluate_ml_round3.py`, `scripts/evaluate.py`

## R000144: Which primary academic sources support the chosen comparison ideas, and were full papers actually retained?

**partial** · 2026-11-14 · Codex / round-three lexical ML experiment · live

Action: Read author/institution-hosted copies of Christen's 2006 name-comparison paper and Cohen, Ravikumar and Fienberg's 2003 entity-name comparison paper through the research browser. Attempted bounded local PDF downloads and recorded actual outcomes, URLs, retrieval details, size and SHA256 where available.

Outcome: Christen section 3.2 describes q-gram overlap normalized by minimum/average/maximum counts; its personal-name experiments report no universally best method. Cohen and colleagues compare character, token and hybrid entity-name similarities, motivating combined comparison inputs. This project adapts those generic ideas and does not replicate their data, corpus-weighted algorithms or empirical results. The 427,615-byte CMU author PDF was retained with SHA256 3a1735cc9d325993874cf859a68b1061c7b08c63a0c05126a3236896e2cdb00a. The ANU local download timed out, despite browser-readable paper content; the failure remains in the manifest.

Evidence: ["data/experiments/round3_ml/references/manifest.json distinguishes downloaded_primary_author_copy from download_failed/ReadTimeout."]

Limitations: ["Containment and initialism remain this project's generic feature design, not a paper-proven issuer identity method. Public author access is not an affirmative redistribution license."]

Next step: Retain source attribution and actual acquisition outcomes; obtain an additional stable author/repository copy of Christen if offline full-text access is needed.

Sources:

- <https://users.cecs.anu.edu.au/~christen/publications/mcd2006.pdf>
- <https://www.cs.cmu.edu/~wcohen/postscript/ijcai-ws-2003.pdf>

Artifacts: `data/experiments/round3_ml/references/manifest.json`, `data/experiments/round3_ml/references/cohen_ravikumar_fienberg2003.pdf`, `data/experiments/round3_ml/REPORT.md`

## R000145: Q023: Can independent primary exchange facts resolve the contradictory GORO successor first-session statements?

**verified** · 2026-11-14 · Codex GORO primary adjudication agent · live

Action: Read the round2 packet and current registers, acquired the signed exchange CERT and issuer Form 8-A, discovered the public NYSE corporate-action endpoint from its live component, obtained the two named effective July 20 actions, and corroborated executions from four official NYSE American daily files. Acquired dated class-identifier disclosures and filing metadata, retained the contrary paragraph, and staged separate legal-clock and security-clock proposals.

Outcome: Direct exchange evidence adjudicates Goldgroup CIK 1515964 first NYSE American GORO session as July 20 before-open listing, with actual same-day venue execution corroboration. Old GoldResource suspension is separately named. July 17 remains the legal after-close merger date; registration is not trading. The contrary succession listing paragraph is preserved as contradicted by direct exchange facts. Proposed full security JSON adds five events and two bounded sessions without altering existing facts or asserting a weekend gap.

Evidence: {"dated_query_rows_in_window": 23, "exact_first_print_time": null, "first_successor_session": "2026-07-20", "legal_date_basis": "corporate_effective_date_end_of_day_not_trading_start", "legal_effective_date": "2026-07-17", "named_exchange_actions": 2, "new_acquisition_files": 19, "new_cached_bytes": 1903865, "proposed_local_lines": 7, "proposed_security_episodes": 11, "proposed_security_events": 20, "query_rows_returned": 24, "same_day_NYSEAmerican_total_venue_executions": 572162, "source_files_hashed": 27, "undated_row_retained": 1, "validation_command": "python scripts/validate_round3_goro.py", "validation_result": "passed"}

Limitations: This is an inspected post-hoc case, never training, tuning or an independent holdout. Symbol-only execution records have no issuer ID or CUSIP; attribution uses the named exchange pair and CIK-specific CERT/Form 8-A. Exact first print and original publication dates for the API/execution files remain unknown. Dated class CUSIPs are not asserted as trade-level identifiers. No explanation or correction of the contradictory filing paragraph was found; all source claims remain preserved. Proposed references are not themselves a completed release rebuild.

Next step: Integrator should review and merge the July 17 legal row and full security proposal, preserve the July 20 market-clock distinction and unknown-publication metadata, test actual rebuilt scalar/bulk queries and security dates, and update Q023 with this evidence.

Sources:

- <https://www.nyse.com/api/nyseservice/v1/corpax/?action_date__gte=2026-07-17&action_date__lte=2026-07-22&page=1&page_size=100>
- <https://ftp.nyse.com/ShortData/Amexshvol/Amexshvol2026/Amexshvol202607/Amexshvol20260720.txt>
- <https://www.sec.gov/Archives/edgar/data/1515964/000114331326000040/GORO.pdf>
- <https://www.sec.gov/Archives/edgar/data/1515964/000110465926084673/tm2620533d9_8a12b.htm>
- <https://www.sec.gov/Archives/edgar/data/1143313/000114331326000042/ruleprovisionnotice.htm>
- <https://www.sec.gov/Archives/edgar/data/1515964/000110465926085075/tm2620533d1_8k12b.htm>
- <https://www.sec.gov/Archives/edgar/data/1515964/000110465926085075/tm2620533d1_ex99-94.htm>
- <https://www.sec.gov/Archives/edgar/data/1160791/000201238326002510/primary_doc.xml>

Artifacts: `docs/ROUND3_GORO_ADJUDICATION.md`, `scripts/validate_round3_goro.py`, `data/reference/proposals/2026-11-14_round3_goro/adjudication_packet.json`, `data/reference/proposals/2026-11-14_round3_goro/verified_issuer_transitions_proposed.csv`, `data/reference/proposals/2026-11-14_round3_goro/security_lifecycle_round3.json`, `data/reference/proposals/2026-11-14_round3_goro/validation.json`

## R000146: Can the official NYSE CorpAx service add primary exchange-action evidence without inventing historical execution dates, identifiers or complete history?

**verified** · 2026-11-14 · Codex / bounded NYSE primary-action collector · live

Action: Implemented a separate strict-schema NYSE adapter and bounded collector. Queried only June 2009, October-November 2020 and July 2026 with page_size 100, at most three pages per range, at least five seconds between sequential requests and a persistent nine-attempt cache limit. Cached raw bytes, acquisition status/URL/time/content type, byte lengths and SHA256. Locally quarantined missing/invalid/out-of-range action dates and ambiguous/noncanonical symbols; retained native action/status/update/market-event UUID and explicit query/page/row provenance. Staged evidence only, without publishing OUT files, identity votes, events, CIKs, references or ML labels.

Outcome: Six HTTP-200 pages return 465 raw rows. The frozen proposal contains 309 accepted primary exchange-action claims for 295 symbols: 180 in the bounded 2020 sample, 129 in July 2026 and zero valid June 2009 rows. All 295 symbols already exist in the frozen 95,003-symbol baseline; novelty is zero. The 156 quarantined rows comprise 153 ambiguous/noncanonical symbol records and three null-date MYND records. Native actions include 111 New Listing, 69 Suspend and 28 Reverse Stock Split claims, alongside other native types. The GORO July 20 Goldgroup New Listing and predecessor Gold Resource Suspend remain separate evidence rows.

Evidence: ["proposed_nyse_evidence.parquet SHA256: 8cd6777603139185a3df863dba8a09831c121ec1b5367c52f19901782a277299; all309 CIK and published_date fields are empty.", "The 2020 service reports count410; collection intentionally stops after three100-row pages and records bounded_page_cap_truncated. July reports164 raw rows over two pages; terminal pagination is not called complete historical coverage.", "The June2009 query reports count1 but its only record is unrelated MYND with action_date=null and updated_at in November2026. It is quarantined rather than treated as a June2009 fact or evidence that no June2009 actions existed.", "An offline rerun makes zero HTTP requests and reproduces the same309 rows and proposal hash. Every recorded raw file size and SHA256 was independently checked. Accepted records have valid in-query dates, unique market_event UUIDs and no spaced symbols."]

Limitations: ["Source action dates are exchange-asserted market-action days, not independently verified execution, legal-succession boundaries or ticker lifetimes. updated_at is a native update timestamp, never a publication timestamp or proof of information availability.", "Server counts include unrelated null-date rows. Neither date-query semantics, terminal pages nor missing historical results establish full historical coverage.", "2020 is deliberately truncated; accepted symbols include funds and other instruments, with no independently inferred common-stock classification.", "Spaced preferred, warrant and bond notation remains quarantined rather than guessed into canonical stock tickers.", "The new primary source adds corroborating evidence quality, not new discovery symbols. Public API accessibility does not establish an affirmative redistribution license."]

Next step: Integrator may copy the frozen proposal under a separately named supplemental evidence input, add publisher/source semantics and rerun the release; do not turn this collector's claims into automatic identity boundaries or ML labels.

Sources:

- <https://www.nyse.com/api/nyseservice/v1/corpax/?action_date__gte=2009-06-01&action_date__lte=2009-06-30&page=1&page_size=100>
- <https://www.nyse.com/api/nyseservice/v1/corpax/?action_date__gte=2020-10-01&action_date__lte=2020-11-30&page=1&page_size=100>
- <https://www.nyse.com/api/nyseservice/v1/corpax/?action_date__gte=2026-07-01&action_date__lte=2026-07-31&page=1&page_size=100>

Artifacts: `src/ticker_afterlife/sources/nyse_actions.py`, `scripts/collect_nyse_actions.py`, `tests/test_nyse_actions.py`, `data/raw/continuation/2026-11-14-round3-nyse/manifest.json`, `data/raw/continuation/2026-11-14-round3-nyse/accepted_facts.parquet`, `data/raw/continuation/2026-11-14-round3-nyse/quarantine.parquet`, `data/raw/continuation/2026-11-14-round3-nyse/proposed_nyse_evidence.parquet`

## R000147: Will strict parsing and bounded collection fail safely on actual NYSE pagination, corrupt cache data and ambiguous action records?

**verified** · 2026-11-14 · Codex / bounded NYSE primary-action collector · live

Action: Tested null/out-of-query/invalid dates, spaced symbols, malformed schemas/row types/UUIDs/timestamps, point-claim semantics, untrusted or changed-range/page pagination, immutable verified cache behavior, tamper rejection without redownload, five-second spacing, persistent 403/429 stop policy, nine-attempt cap and invalid page-limit rejection. Preserved the initial parser rejection when actual service pagination used the official api.nyse.com alias; validated the observed exact alias while keeping every outbound request on the original www.nyse.com endpoint.

Outcome: All12 focused tests pass. The service's native next links use https://api.nyse.com/corpax/ with the same date range, page_size and next page; the collector never follows them directly and constructs its own authorized www endpoint requests. Cached first pages were reparsed after this narrowly documented compatibility correction, with no repeated downloads. No host block occurred and only six requests were needed.

Evidence: ["python -m pytest -q tests/test_nyse_actions.py: 12 passed.", "python scripts/collect_nyse_actions.py --offline:309 accepted,295 symbols,156 quarantined,0 novel; lifetime network attempts remain6.", "collection_run_20261114T1439250000.json preserves the initial schema_or_pagination_rejected outcomes before the exact official alias was accepted."]

Limitations: ["Regression tests and byte hashes establish parsing/integration safety for the observed schema, not the truth or realized execution of every action. The collector has no completeness, automatic boundary or trading-performance guarantee."]

Next step: Keep the staging and its source fingerprints frozen during the active core rebuild; run complete project tests after integration.

Sources:

- <https://www.nyse.com/api/nyseservice/v1/corpax/>

Artifacts: `tests/test_nyse_actions.py`, `src/ticker_afterlife/sources/nyse_actions.py`, `scripts/collect_nyse_actions.py`, `data/raw/continuation/2026-11-14-round3-nyse`

## R000148: Does the frozen NASD/NYSE integration preserve prior evidence and all provenance while respecting action/publication clocks and bounded query limits?

**verified** · 2026-11-14 · Codex / round-three independent source integration audit · live

Action: Compared the exact frozen source unions and release inputs, independently checked NYSE raw JSON records and local date/symbol quarantines, verified all raw hashes, reproduced discovery novelty, and called historical.build_evidence read-only during the active core rebuild. Appended only the two requested NASD/NYSE sections to SOURCE_REVIEW and wrote a separate audit.

Outcome: The in-memory builder returns exactly 387,374 evidence rows: all 385,713 prior baseline rows plus 1,352 NASD and 309 NYSE claims. No prior full-field signature is missing. The document release input is the exact union of 9,995 old and 1,352 new claims (11,347); NYSE input exactly matches its 309-row proposal. There are no duplicate document provenance keys or accepted NYSE UUIDs. Actual symbol novelty is the same 215-symbol union against 95,003; NYSE adds no symbols.

Evidence: {"NYSE_2009_accepted": 0, "NYSE_2020_accepted": 180, "NYSE_2026_accepted": 129, "NYSE_accepted": 309, "NYSE_quarantined_complex_symbols": 153, "NYSE_quarantined_null_date_rows": 3, "NYSE_raw_rows_accounted_for": 465, "distinct_raw_hashes": 41, "expected_in_memory_evidence": 387374, "missing_full_baseline_rows": 0, "new_nasd_claims": 1352, "novel_union_symbols": 215, "raw_file_paths_checked": 45}

Limitations: This is an in-memory source-integration check during the active core build, not a claim that the new core release has finished. NYSE action dates are asserted market-action days; all 309 publication dates remain unknown and updated_at is not publication. The same null-date MYND UUID leaks into all three query ranges. The 2020 sample stops at three pages/300 raw rows despite server count410; neither that count nor terminal July pagination proves complete history. A naive string comparison exposed only numeric page normalization (1 to 1.0); one-to-one UUID comparison confirmed every other NYSE field exact and numeric pages unchanged. No source/package fix was needed or performed.

Next step: Complete the active core rebuild and final release gate; retain source-family, security-type, publication/action-clock, rights and completeness limits in reports. A future data dictionary may explicitly document numeric metadata string normalization.

Sources:

- <https://www.finra.org/rules-guidance/notices/91-85>
- <https://www.finra.org/rules-guidance/notices/84-56>
- <https://www.nyse.com/api/nyseservice/v1/corpax/?action_date__gte=2020-10-01&action_date__lte=2020-11-30&page=1&page_size=100>
- <https://www.nyse.com/api/nyseservice/v1/corpax/?action_date__gte=2026-07-01&action_date__lte=2026-07-31&page=1&page_size=100>

Artifacts: `data\validation\round3\source_integration_audit.json`, `docs/SOURCE_REVIEW.md`, `data/raw/continuation/2026-11-14-round3-historical/source_validation.json`, `data/raw/continuation/2026-11-14-round3-nyse/manifest.json`

## R000149: Can the newly resolved GORO clocks and two primary source batches be integrated with a reproducible complete rerun?

**implemented** · 2026-11-14 · Codex / root round-three integration · live

Action: Froze sixteen baseline artifacts, integrated one primary corporate-date GORO row under the existing legal end-of-day contract, and preserved separate July20 exchange-trading facts in a full curated security proposal. Added the explicit security_conversion event type and narrowly attributed NYSE hosts. Appended 1,352 NASD claims without replacing the prior9,995, and installed309 evidence-only NYSE action claims. Added an offline core/reports runner with unique command logs, immutable input hashes, failure stopping, successful-core retry checkpoints, explicit workspace selection and separately tracked mutable cache. Created a current comparison report/figure generator.

Outcome: The active core reconstruction is using54 frozen source-input hashes. Before its final exports, the complete code suite passes472 tests with no failures/errors/skips. The GORO documentary validator verifies27 raw sources and correct proposed market behavior. Independent source audit reproduces387,374 evidence rows, preserving all385,713 prior rows and yielding215 new discovery symbols. Early offline wheel smoke verifies all issuer/security APIs, the GORO successor episode and identical lexical research probabilities outside the checkout. The core rebuild and post-build reports remain in progress at this entry.

Evidence: ["data/validation/round3/prebuild_tests.xml:472 passes, zero failures/errors/skips.", "data/validation/round3/source_integration_audit.json:45 raw paths,41 distinct hashes, zero lost prior rows/provenance keys; page integer-to-string normalization only.", "data/reference/proposals/2026-11-14_round3_goro/validation.json:27 primary/source records, two named actions, four execution records and availability-abstention checks.", "tests/test_research_pipeline.py: actual subprocess failure stops later steps, preserves successful core for reports-only retry, fixes data home and rejects changed mutable cache.", "An old fixed15-event export test failed after valid expansion to20; it now checks every curated event/episode identifier instead of a stale dataset-size constant.", "The current core process started before the runner review enhancements. Its actual data home is this checkout and its immutable input guard is valid; a mutable cache fingerprint was recorded during the core before CIK filling, without pretending a pre-start timestamp. Future version2 runs capture cache before/after explicitly."]

Limitations: ["GORO legal effect July17 at day end is not its first NYSEAmerican session July20; intraday old-share trading on July17 remains a different question.", "Exact first-print time, API original publication and trade-level CUSIPs remain unknown.", "A source date filter and terminal page do not prove coverage; the NYSE2020 sample is truncated and June2009 has zero accepted facts only.", "New source facts supply no guessed CIK, automatic boundary vote or ML truth label.", "Repeated benchmark research is adaptive; boosting AP and its small post-hoc subset worsen despite primary F1/error improvement.", "No final release success or post-build test count is claimed before the active pipeline completes."]

Next step: Complete core reconstruction and the logged reports phase; verify actual scalar/bulk legal handoff, market-day and Hertz probes; regenerate graphs and current status/evaluation before closeout.

Sources:

- <https://www.sec.gov/Archives/edgar/data/1515964/000114331326000040/GORO.pdf>
- <https://www.nyse.com/api/nyseservice/v1/corpax/?action_date__gte=2026-07-17&action_date__lte=2026-07-22&page=1&page_size=100>
- <https://ftp.nyse.com/ShortData/Amexshvol/Amexshvol2026/Amexshvol202607/Amexshvol20260720.txt>

Artifacts: `scripts/run_research_pipeline.py`, `scripts/summarize_round3.py`, `scripts/check_wheel_portability.py`, `src/ticker_afterlife/security.py`, `src/ticker_afterlife/historical.py`, `src/ticker_afterlife/source_diagnostics.py`, `src/ticker_afterlife/inventory.py`, `data/reference/verified_issuer_transitions.csv`, `data/reference/security_lifecycle.json`, `data/release/historical_document_evidence.parquet`, `data/release/nyse_action_evidence.parquet`, `data/validation/round3/early_wheel.json`, `data/validation/round3/mutable_cache_observed_during_core.json`

## R000150: Which public entry points did the installed-wheel smoke actually exercise?

**corrected** · 2026-11-14 · Codex / root validation clarification · live

Action: Reviewed the portable-wheel validation scope and corrected the current report wording. Bound pytest/wheel inputs to the selected successful run and added source/release artifact hash rechecks.

Outcome: The wheel smoke exercises resolve, security_history, assess_security and audit_security, plus a GORO episode and standalone lexical research inference. It does not exercise every exported public function. Research scores are compared within tolerance1e-12, rather than a claimed universal bit-for-bit guarantee. All other evidence in the prior implementation entry remains unchanged.

Evidence: ["scripts/check_wheel_portability.py enumerates the actual API calls and tolerance.", "scripts/summarize_round3.py now reads selected-run validation files and checks current source/release hashes."]

Limitations: ["This clarifies validation scope; it is not new empirical historical or population-accuracy evidence."]

Next step: Complete the active core/reports pipeline and retain precise validation wording in final artifacts.

Artifacts: `scripts/check_wheel_portability.py`, `scripts/summarize_round3.py`, `scripts/run_research_pipeline.py`

Corrects/supersedes: ['R000149']

## R000151: Does the completed third continuation resolve GORO and deliver expanded primary evidence, improved ML and fully rerun artifacts?

**verified** · 2026-11-14 · Codex / root round-three closeout · live

Action: Completed the full core rebuild and logged reports pipeline, regenerated the current comparison report and three research/source/GORO figures, visually corrected a clipped GORO title, verified local links and code-wheel source parity, and retained prior artifacts and contrary primary documents. Tested actual scalar/bulk legal queries and separate security session probes against the exported release.

Outcome: GORO legal issuer handoff now uses July17 at day end; named NYSE action records and actual venue executions establish July20 as the successor first session. All legal scalar/bulk probes return the documented successor after the legal boundary, while the security layer preserves conversion, registration, suspension/trading and administrative-removal meanings. The final release has70,873 identity periods,56,089 identity symbols,26,310 in-scope NYSE/Nasdaq stock periods,387,374 historical evidence rows and95,218 discovery symbols. This round adds1,661 primary-source claims and215 net-new symbols. The lexical experiment improves primary logistic F1 .94655→.95291 and errors884→776; boosting F1 .96027→.96264 and errors647→608, with AP and post-hoc diagnostic regressions explicitly retained. Full post-build suite472passed, zero failures/errors/skips; release gate zero invariant errors and140,324 warning occurrences;300 interval probes pass. Main18gold cases remain smoke checks. All pipeline steps complete successfully.

Evidence: ["data/validation/round3/latest_core_run.json: successful core and54 frozen immutable source-input hashes; source guard passed.", "data/validation/round3/latest_reports_run.json: every child exit code0, selected-run test/wheel outputs, release-artifact hashes and unchanged mutable cache across reports.", "data/validation/round3/integration_summary.json: actual counts, 215-symbol union novelty and legal-date query assertions; current release/source hashes rechecked before report generation.", "data/validation/round3/source_integration_audit.json: zero missing prior rows; all factual/provenance fields retained; NYSE page integer/string normalization only.", "data/validation/round3/final_delivery_checks.json:13 document/readme link checks,39 packaged Python files byte-equal to checkout, installed wheel SHA22b0d86b04c9812ce7cf48c42b594dd8a9cdd968c9095b0239ce30d2bf7baa98.", "The event export refreshes252 existing change_pages rows (raw file updated14:24:10UTC before14:42:03 core freeze), separate from new evidence-only imports. Initial-to-core overlapping source changes are only that event file and the two intentionally updated canonical references.", "data/release/source_diagnostics.json:33 named sources/19 publisher buckets, no stale-inventory warning; publisher buckets do not prove independence.", "Selected-run wheel check exercises resolve,security_history,assess_security,audit_security and standalone lexical prediction; model scores match within1e-12 with release-only restored data.", "All generated figures were inspected; source/ML figures retain collection/benchmark limits, and GORO figure separates17July legal,20July first session and old27July snapshot."]

Limitations: ["Exact first-print time, original publication of API/daily-execution data and the reason for the contradictory issuer paragraph remain unknown.", "Trade-level CUSIPs are blank where venue files provide none; dated class associations are not upgraded into actual execution identifiers.", "Source batches include multiple security types, explicit complex-symbol quarantines and truncated/empty query outcomes; they do not establish market completeness.", "The newly fitted lexical block and subsequent cached replay use an adaptively inspected weak-label benchmark, not new independent generalization evidence.", "Boosting AP falls .96261→.95679 and13-row diagnostic errors rise3→4; logistic high-margin coverage also has tradeoffs.", "472 code tests,18smokes and300synthetic probes do not prove population historical accuracy or calibrated model scores.", "Current core ran the earlier runner checkpoint schema with a verified ROOT workspace; the separately observed mutable cache before its filling stage and after core is unchanged. Future schema2 runs capture pre/post cache explicitly."]

Next step: Requested continuation is complete. Future work can add independently adjudicated unseen corporate families and dates, more bounded primary archives and calibrated rejection studies without reusing inspected cases as new holdouts.

Sources:

- <https://www.sec.gov/Archives/edgar/data/1515964/000114331326000040/GORO.pdf>
- <https://www.nyse.com/api/nyseservice/v1/corpax/?action_date__gte=2026-07-17&action_date__lte=2026-07-22&page=1&page_size=100>
- <https://ftp.nyse.com/ShortData/Amexshvol/Amexshvol2026/Amexshvol202607/Amexshvol20260720.txt>
- <https://users.cecs.anu.edu.au/~christen/publications/mcd2006.pdf>
- <https://www.cs.cmu.edu/~wcohen/postscript/ijcai-ws-2003.pdf>

Artifacts: `docs/ROUND3_CONTINUATION_REVIEW.md`, `docs/ROUND3_GORO_ADJUDICATION.md`, `docs/RESULTS.md`, `docs/STATUS.md`, `docs/DATA_QUALITY.md`, `docs/SOURCE_REVIEW.md`, `docs/METHOD.md`, `docs/OPEN_QUESTIONS.md`, `docs/IDEAS.md`, `docs/figures/round3_goro_clocks.png`, `docs/figures/round3_source_expansion.png`, `data/experiments/round3_ml/feature_comparison.png`, `data/release/name_model_lexical_v3.json`, `data/validation/round3/integration_summary.json`, `dist/deep-review-20261114-round3/ticker_afterlife-0.1.0-py3-none-any.whl`

## R000152: Can twenty additional primary NASD notices extend the historical evidence without repeating prior documents or contaminating the unseen ML test?

**verified** · 2026-11-14 · Codex / round-four historical sources · live

Action: Read journal through R000151 and the mandatory registers/source review. Reused one verified discovery index, fetched five official year-index pages for 1985-1988 and 1994, then acquired twenty actual candidate notices at thirty-second spacing. Excluded twenty-eight prior accepted/rejected/reviewed IDs and skipped the mailing inventory. Cached raw bytes, hashes, acquisition timestamps, source row locators and quarantines in a separate round-four stage. Used no SEC new-company labels or held-out identity datasets.

Outcome: All twenty new notices contain accepted primary NMS tables and none hit a host block. The frozen proposal contains 1,319 claims for 1,167 symbols, including exactly 209 new symbols against the frozen 95,218-symbol baseline. Nineteen distinct publication days span 1985-11-12 to 1994-12-01; four documents were selected from each of five years. No OUT, build, canonical reference, event, CIK or model-label input was mutated by this worker.

Evidence: {"accepted_claims": 1319, "baseline_sha256": "cc92401f5e052eee70ed168ccd73e0c333930a34ea35085af71c05edf593b115", "baseline_unique_symbols": 95218, "claims_by_type": {"announced_symbol_or_name_change": 276, "nms_designation_deletion_claim": 394, "pending_nms_designation_claim": 92, "prospective_nms_designation_claim": 208, "reported_nms_designation_claim": 349}, "date_facts": {"distinct_publication_days": 19, "distinct_ticker_publication_day_pairs": 1247, "unresolved_underlying_inventory_dates": 0, "with_separate_action_date": 1227}, "frozen_proposal_sha256": "598158d213663565bd82a64fd886f26e580bdf56baf898b0b41cab5f10cba06e", "net_new_symbols": 209, "new_index_pages": 5, "new_notice_documents": 20, "newly_downloaded_raw_bytes": 2974934, "total_manifested_bytes_including_reused_index": 3149378, "unique_symbols": 1167}

Limitations: These are publication claims from one NASD publisher family, including multiple security types. NMS addition/deletion is not exchange listing/delisting, and a reported/scheduled action is not independently authenticated execution. The bounded first-page sample is not annual completeness or continuous history. No affirmative redistribution license was verified. Exact original publication timing may differ from modern archived metadata.

Next step: Integrator should append the SHA-verified 1,319 claims to the prior 11,347 document-evidence rows, expecting 12,666. Preserve evidence-only routing and the explicit source chronology flag; combine union novelty separately with the root-owned NYSE continuation.

Sources:

- <https://www.finra.org/rules-guidance/notices/85-88>
- <https://www.finra.org/rules-guidance/notices/86-86>
- <https://www.finra.org/rules-guidance/notices/87-86>
- <https://www.finra.org/rules-guidance/notices/88-102>
- <https://www.finra.org/rules-guidance/notices/94-100>
- <https://www.finra.org/rules-guidance/notices/85-83>
- <https://www.finra.org/rules-guidance/notices/86-84>
- <https://www.finra.org/rules-guidance/notices/87-80>
- <https://www.finra.org/rules-guidance/notices/88-94>
- <https://www.finra.org/rules-guidance/notices/94-91>
- <https://www.finra.org/rules-guidance/notices/85-78>
- <https://www.finra.org/rules-guidance/notices/86-78>
- <https://www.finra.org/rules-guidance/notices/87-81>
- <https://www.finra.org/rules-guidance/notices/88-79>
- <https://www.finra.org/rules-guidance/notices/94-87>
- <https://www.finra.org/rules-guidance/notices/85-76>
- <https://www.finra.org/rules-guidance/notices/86-75>
- <https://www.finra.org/rules-guidance/notices/87-74>
- <https://www.finra.org/rules-guidance/notices/88-71>
- <https://www.finra.org/rules-guidance/notices/94-77>

Artifacts: `data/raw/continuation/2026-11-14-round4-historical/manifest.json`, `data/raw/continuation/2026-11-14-round4-historical/collection_summary.json`, `data/raw/continuation/2026-11-14-round4-historical/historical_document_facts.parquet`, `data/raw/continuation/2026-11-14-round4-historical/proposed_historical_evidence.parquet`, `data/raw/continuation/2026-11-14-round4-historical/parser_quarantine.json`

## R000153: Do older interim and mandatory NMS tables require additional source-semantic handling?

**corrected** · 2026-11-14 · Codex / round-four historical sources · live

Action: Added narrow completed-claim recognition for commenced trading and explicitly labeled Interim Additions with printed entry dates. Recognized the observed Date of Entity header in notice 86-78 only under that explicit interim heading; retained its original header and date without inferring legal entity creation. Added will enter mandatory-schedule context handling. Preserved all starred/spaced/overlength tickers and an ambiguous new/old row in quarantine rather than guessing symbols.

Outcome: The final batch distinguishes 349 reported NMS entries, 394 NMS-status deletions, 276 name/symbol role claims, 208 prospective schedules and 92 pending claims. The 276 roles describe 138 source change rows, including 68 unchanged-symbol name/terms changes. There are 1,227 separate printed action dates. Twenty-three quarantine entries retain ten ambiguous ticker strings, one ambiguous new/old row, eight routing tables and four worked-transaction example tables. All 11,347 earlier fact signatures remain exactly unchanged.

Evidence: Twenty-five focused source/parser/collector tests pass. Independent validation passes 26 raw hashes, three output hashes, 1,319 raw locator/name/symbol checks, 1,019 numeric action-date checks, 208 explicit schedule-context checks and exact reproduction of the 209-symbol novelty set. Tests distinguish commenced trading from may commence, retain the literal Date of Entity typo as a status-date basis, preserve mandatory schedules and prevent duplicated prior-cache counts.

Limitations: Reported trading wording remains a document claim, not venue execution verification. Footnote markers and source typos are not silently normalized. The source header typo is preserved, and no legal identity date is derived from it. Duplicate role records are not independent evidence or automatic ticker reuse.

Next step: Keep these scoped rules and frozen-regression guards. Resolve quarantined printed tickers only with authenticated source-specific evidence; do not use unrelated heldout datasets as an ingestion correction.

Sources:

- <https://www.finra.org/rules-guidance/notices/85-88>
- <https://www.finra.org/rules-guidance/notices/86-78>
- <https://www.finra.org/rules-guidance/notices/86-75>
- <https://www.finra.org/rules-guidance/notices/87-86>

Artifacts: `src/ticker_afterlife/sources/historical_documents.py`, `scripts/validate_historical_collection.py`, `tests/test_historical_documents.py`, `tests/test_historical_collection.py`, `data/raw/continuation/2026-11-14-round4-historical/source_validation.json`

## R000154: Does an official archived publication date guarantee internally consistent historical chronology?

**verified** · 2026-11-14 · Codex / round-four historical sources · live

Action: Compared the official notice 87-80 index/article publication metadata with its schedule text. Extended the read-only validator to report chronology conflicts while preserving the exact original publication/action claims. Added validation of multiple disjoint prior caches and tests that prevent double counting or silently rewriting a past schedule.

Outcome: Notice 87-80 asserts publication on 1987-12-30 while its text schedules two issues to join NMS on 1987-12-01. The discrepancy is retained explicitly in source_chronology_flags; neither date was changed. No original-publication correction or independent execution claim was invented. The new validator simultaneously proves all 9,995 round-two and 1,352 round-three fact signatures unchanged, with zero repeated claim documents.

Evidence: {"chronology_flags": [{"announced_effective_date": "1987-12-01", "claim_type": "prospective_nms_designation_claim", "claims": 2, "document_id": "nasd_87-80", "published_date": "1987-12-30"}], "repeated_documents": 0, "unchanged_prior_fact_signatures": 11347, "validation_status": "PASS", "validator_command": "python scripts/validate_historical_collection.py --stage data/raw/continuation/2026-11-14-round4-historical --baseline data/raw/continuation/2026-11-14-round4-root/baseline/universe.parquet --prior-stage data/raw/continuation/2026-11-14-round2-historical --additional-prior-stage data/raw/continuation/2026-11-14-round3-historical"}

Limitations: The cause of the publication/schedule contradiction is unknown. Publisher-asserted metadata are not proof of actual original release time, historical information availability or realized actions. The passing validator proves preservation and scoped consistency checks, not that the publisher is historically correct.

Next step: Keep notice 87-80 flagged as documentary evidence; obtain an authenticated original dated bulletin before using its publication day as a historical knowledge-time constraint.

Sources:

- <https://www.finra.org/rules-guidance/notices/87-80>

Artifacts: `scripts/validate_historical_collection.py`, `tests/test_historical_collection.py`, `data/raw/continuation/2026-11-14-round4-historical/source_validation.json`, `data/raw/continuation/2026-11-14-round4-historical/collection_summary.json`

## R000155: Can the existing frozen models be tested on genuinely new stock-company issuers rather than new folds of the inspected benchmark?

**implemented** · 2026-11-14 · Codex / unseen-company ML design · live

Action: Froze the portable raw_v2 and lexical_v3 logistic models, the original20,604 pair population, SEC profiles/former names, stock-period eligibility and verified legal-transition references. Built conservative connected components from exact raw/core/sorted-core aliases and documented legal-CIK edges. Excluded every component touching any original endpoint CIK or endpoint-name alias, then assigned components deterministically to development versus encrypted locked test before computing any new-company model scores. Coordinated a separately primary-adjudicated cohort with a score-blind agent and reserved the first256 hash-ranked components per partition exclusively for that cohort.

Outcome: Original exclusions cover15,817 endpoint CIKs and55,770 alias keys, expanding to22,011 CIKs through known alias/legal components. A current-exchange-only pilot leaves only one CHS preferred-symbol candidate, so it cannot support a current common-stock-company cohort. That dead end and its original script/design remain frozen. Root approved a historical-stock-company screening amendment before any scores. The historical candidate pool contains8,147 operating issuers in7,981 components:4,883 development and3,264 locked-test candidates. Current exchange listing is not claimed; the primary subset additionally requires documentary historical listing/stock proof.

Evidence: ["Current-only design and failed feasibility result remain under data/experiments/round4_unseen/pool_design.json and pool_manifest.json; exact original script snapshot is registered_pool_protocol.py.", "Historical pool design SHA256 dc701679b26d2de0892f9ebe1cf042773d64f613a71aeda220387f11b7cddcaa; scores_computed=false in the pool manifest.", "Only portable logistic models have frozen deployable full-data artifacts. Previous boosting OOF scores are not presented as a model able to score new companies."]

Limitations: ["The exclusion graph captures exact known aliases and documented legal edges, not complete all-time ultimate-parent relationships. Unknown family links remain possible.", "The weak stock-company screen uses derived historical stock periods, not new independent common-stock verification. Debt/private/preferred-only primary candidates require rejection or separate explicit scope.", "This is deliberate historical-domain composition change, not an independent time holdout. Cached SEC publisher/source conventions overlap the earlier research corpus even though model-training CIK/name rows do not."]

Next step: Complete score-blind primary collection, freeze primary labels/test cipher, register scoring/policy code before development inference, and authorize final-test unseal only after the development decision is immutable.

Sources:

- <https://data.sec.gov/submissions/>

Artifacts: `scripts/prepare_unseen_ml_round4.py`, `data/experiments/round4_unseen`, `data/experiments/round4_unseen/pool_historical_stock/candidate_pool.csv`, `data/experiments/round4_unseen/pool_historical_stock/excluded_ciks.csv`, `data/experiments/round4_unseen/pool_historical_stock/family_components.parquet`

## R000156: Can one development-selected abstention policy improve decision quality without hidden test tuning or trivial rejection of positives?

**implemented** · 2026-11-14 · Codex / unseen-company ML design · live

Action: Before any new-company scores, declared six agreement-margin candidates m in0,.1,.2,.3,.4,.45 over two frozen logistic models. Acceptance requires equal .5 decisions and minimum absolute distance from .5 at least m. Minimize primary-development accepted error subject to at least60% overall coverage and50% coverage of each label on BOTH primary and weak development cohorts; ties prefer higher primary coverage then the smaller margin. Adopt only on strictly lower primary-development accepted error than full-decision lexical_v3; otherwise retain that baseline. Locked-test confirmation uses the same floors on both locked cohorts and strict primary accepted-error improvement, without reselection.

Outcome: Weak probes are frozen and partitioned without score access. Development has444 pairs in200 disjoint connected units/444 companies:200 current-former positives,200 hash-random negatives and44 same-first-core-token negatives. Encrypted locked test has429 pairs/200 units/429 companies, including200 positives,200 random negatives and29 available first-token negatives. No component is reused across connected units or primary/weak reservations. Research inference, cache replay, grouped uncertainty and once-only final authorization are implemented. Nine new regression tests pass, including an encrypted toy development/final/replay cycle proving one selection call, one final scoring pass, immutable policy and repeated-unseal rejection. Real development and final test have not been scored at this record.

Evidence: ["scripts/prepare_unseen_probe_round4.py freezes weak_development.parquet, weak_locked_test.fernet, primary_reserved_components.csv and weak_probe_manifest.json before scoring.", "scripts/evaluate_ml_round4.py has develop/final/replay phases; replay is the default and never calls selection or input inference. Hash-bound root authorization and an exclusive unseal marker are required for final scoring; incomplete unseal cannot be reported as completed.", "python -m pytest -q tests/test_ml_round4.py:9 passed. Earlier combined compatibility check passed43 tests before the added encrypted-cycle test.", "cryptography was added only to the research dependency extra for reproducible sealing; base package imports do not require it."]

Limitations: ["Abstention leaves forced classifier predictions unchanged; a conditional accepted-error decrease is not classifier F1 improvement. Forced errors, rejected cases, accepted-errors/all-pairs and positive/negative coverage are all reported.", "Primary case-control legal-filer labels and weak same-CIK name associations remain separate. Neither establishes calibrated deployment risk or population precision.", "Connected-unit bootstrap intervals are descriptive; tiny samples and zero-error boundary degeneracy cannot certify a zero upper error risk.", "The actual policy can be rejected or fail locked-test confirmation. No new feature search, classifier refit or test-driven threshold revision is authorized."]

Next step: Wait for the complete score-blind primary manifest, run development only, send decision/protocol/model/cohort hashes to root, then unseal once after authorization and retain negative results if any.

Artifacts: `scripts/prepare_unseen_probe_round4.py`, `src/ticker_afterlife/research_unseen.py`, `scripts/evaluate_ml_round4.py`, `tests/test_ml_round4.py`, `pyproject.toml`, `data/experiments/round4_unseen/weak_probe_manifest.json`

## R000157: Does the fourth frozen historical-source integration preserve all prior claims, original source clocks and exact novelty without reading the unseen ML holdout?

**verified** · 2026-11-14 · Codex / round-four read-only source integration audit · live

Action: Independently verified the exact document and NYSE unions, all prior NYSE fields and new UUIDs, eight raw NYSE pages, local date/symbol quarantine and raw source hashes. Called historical.build_evidence read-only and compared every normalized prior field and multiplicity using hashes solely for row alignment followed by explicit field equality. Preserved the 87-80 source chronology flag. Appended only the two requested round-four sections to SOURCE_REVIEW and wrote a separate audit/contribution. No ML holdout directory or new-company label file was opened.

Outcome: The in-memory builder contains exactly 388,751 rows: all 387,374 prior rows plus 1,319 NASD claims and 58 new NYSE UUIDs. No prior fact or source provenance key is lost or duplicated. The document input is the exact 12,666-row union; NYSE expands from 309 to 367 UUID claims with all old309 fields preserved. Actual acquisition novelty remains exactly 209 symbols against the frozen95,218 baseline; NYSE adds no discovery symbols.

Evidence: {"chronology_flag_rows_preserved": 2, "combined_document_claims": 12666, "combined_nyse_claims": 367, "distinct_raw_hashes": 68, "expected_and_actual_in_memory_rows": 388751, "new_nasd_claims": 1319, "new_nyse_UUIDs": 58, "novel_union_symbols": 209, "nyse_accepted": 367, "nyse_complex_symbol_quarantine": 205, "nyse_null_date_quarantine": 3, "nyse_quarantined": 208, "nyse_raw_rows": 575, "prior_rows_full_fields_checked": 387374, "raw_paths_verified": 73}

Limitations: This validates frozen inputs and the in-memory evidence builder while the core rebuild is active, not the completed exported-core gate. All five cached 2020 pages now total the service-reported410 raw rows and yield238 accepted claims; that is bounded pagination completion, not all historical NYSE actions or an atomic snapshot across copied/new acquisitions. The same null-date MYND UUID still leaks into all three query ranges. All367 publication dates remain unknown, and updates are not publication. Notice87-80 still asserts publication1987-12-30 while scheduling two additions for1987-12-01; neither printed date was changed. Existing page/observation-count integer versus string .0 normalization preserves numeric metadata and all other factual fields. Source primary status does not independently authenticate execution, legal identity or historical knowledge availability.

Next step: Finish the active core rebuild and final exported-table gate; retain source chronology, publication/action-clock, quarantine, rights, instrument-type and coverage limits in current reports. Keep all new ML holdout labels inaccessible to source collection and tuning.

Sources:

- <https://www.finra.org/rules-guidance/notices/87-80>
- <https://www.finra.org/rules-guidance/notices/86-78>
- <https://www.nyse.com/api/nyseservice/v1/corpax/?action_date__gte=2020-10-01&action_date__lte=2020-11-30&page=4&page_size=100>
- <https://www.nyse.com/api/nyseservice/v1/corpax/?action_date__gte=2020-10-01&action_date__lte=2020-11-30&page=5&page_size=100>

Artifacts: `data\validation\round4\source_integration_audit.json`, `docs/SOURCE_REVIEW.md`, `data/raw/continuation/2026-11-14-round4-historical/source_validation.json`, `data/raw/continuation/2026-11-14-round4-nyse/manifest.json`

## R000158: Can the unrequested pages of the bounded2020 NYSE query add authenticated primary claims without replacing prior evidence or asserting complete market history?

**verified** · 2026-11-14 · Codex / round-four primary NYSE continuation · live

Action: Extended the explicit page bound from3to5 while retaining default3 and the nine-attempt cache-lifetime limit. Copied and hash-verified the prior six raw pages into a separate continuation cache, obtained only pages4and5 of the same2020 date query, reparsed offline and compared every prior309 record field by UUID before atomic replacement of the source input. Added continuation/budget tests.

Outcome: The bounded2020 query now has all410 returned server-count rows across five pages. The full three-range sample has575 returned rows,367 accepted claims across353 symbols,208 quarantined rows and eight total network attempts (six reused pages plus two new requests). Every prior309 claim is preserved;58 unique claims are added and zero discovery symbols are new against95,218. This is completion of a bounded endpoint response only, not complete NYSE historical coverage.

Evidence: ["data/validation/round4/nyse_continuation_validation.json records raw hashes,309 preserved/58 added/367 combined,0 novel symbols.", "tests/test_nyse_actions.py:13focused tests pass, including pages4/5 retaining strict date/symbol quarantine and never resetting request budget.", "A console Unicode-encoding error occurred only after successful atomic publication; the follow-up compared the full published frame with staging and confirmed no duplicated publication.", "Source update/action dates remain separate from unknown publication and actual execution; no CIK or identity/event vote is inferred."]

Limitations: ["Complex symbols and null-date rows remain quarantined; the query includes three instances of an unrelated undated record.", "Pagination combines six retained pages with two later acquisitions; it is not an atomic exchange snapshot or proof of complete historical retention.", "Primary action claims are not independent execution observations or training labels."]

Next step: Complete the active release and separate unseen-company evaluation; replay all reports once the locked final test has been scored under its frozen policy.

Sources:

- <https://www.nyse.com/api/nyseservice/v1/corpax/?action_date__gte=2020-10-01&action_date__lte=2020-11-30&page=4&page_size=100>
- <https://www.nyse.com/api/nyseservice/v1/corpax/?action_date__gte=2020-10-01&action_date__lte=2020-11-30&page=5&page_size=100>

Artifacts: `src/ticker_afterlife/sources/nyse_actions.py`, `scripts/collect_nyse_actions.py`, `tests/test_nyse_actions.py`, `data/raw/continuation/2026-11-14-round4-nyse/manifest.json`, `data/release/nyse_action_evidence.parquet`, `data/validation/round4/nyse_continuation_validation.json`

## R000159: Can the new primary history be rebuilt without changing issuer semantics or losing the former evidence?

**implemented** · 2026-11-14 · Codex / round-four release integration · live

Action: Froze 17 baseline artifacts, integrated 1,319 new NASD claims and 58 new NYSE UUID claims after preservation checks, and ran the round-four cached core reconstruction with source and mutable-cache fingerprints. Added an explicit chronology warning for a prospective schedule preceding asserted publication, preserving both source dates.

Outcome: The successful core checkpoint contains 70,873 identity periods, 56,089 identity tickers, 353,917 events and 388,751 historical evidence records. A separate current audit passes with zero invariant errors and 140,326 warnings, including two new chronology warnings. The four additional event rows are from existing change_pages on 13 July 2017, not the new historical-document inputs. The pre-final full suite passed 489 tests; later final checks remain required.

Limitations: ["The discovery/status exports await the completed reports phase; the successful core is not a claim that all final deliverables have been regenerated.", "Passing invariants does not prove complete historical coverage or issuer-label accuracy.", "Two scheduled claims in NASD 87-80 keep the publisher's asserted 30 December 1987 publication and 1 December action dates; neither is silently corrected."]

Next step: Complete the independently selected new-company evaluation, then run reports/tests/wheel validation and compare the final release with the frozen baseline.

Artifacts: `data/raw/continuation/2026-11-14-round4-root/baseline/manifest.json`, `data/validation/round4/latest_core_run.json`, `data/validation/round4/pre_final_tests.xml`, `src/ticker_afterlife/quality.py`, `tests/test_quality.py`

## R000160: Can routine regeneration accidentally retune a final test or mark an incomplete report run successful?

**implemented** · 2026-11-14 · Codex / round-four pipeline safeguards · live

Action: Added explicit round-four report replay, blocked reports/all before the once-only final-test completion marker, and preserved the core-only checkpoint path. Read-only peer review identified that output-copy failure could leave passed=true; fixed exception handling and added regression tests. Reports now reject a checkpoint from another research round. Added a summary verifier for source, model, cohort and saved-prediction hashes and decision/unseal chronology.

Outcome: Seven pipeline tests pass, including simulated validation-output copy failure, report retry, changed mutable cache, round mismatch and development-only publication rejection. The new summary script compiles; final-data execution remains pending. Routine replay neither decrypts keys nor selects a policy nor rescans locked predictions.

Limitations: ["Safeguards establish the recorded procedure, not independent proof against unobserved human access or complete corporate-family leakage.", "A completed final assessment may reject the development improvement; the policy must remain unchanged afterward."]

Next step: Verify the frozen development decision and hashes before authorizing internal one-time test unseal, then execute the final report pipeline.

Artifacts: `scripts/run_research_pipeline.py`, `scripts/summarize_round4.py`, `tests/test_research_pipeline.py`

## R000161: Which academic results support the new evaluation without overstating replication or guarantees?

**verified** · 2026-11-14 · Codex / round-four academic verification · live

Action: Read the primary author/publisher records for WDC Products, noise-free selective classification, and selective classification under distribution shifts. Added explicit method-to-source mappings and replication limits to METHOD and the new report generator.

Outcome: WDC Products motivates evaluation on unseen entities; El-Yaniv and Wiener supplies the risk/coverage framing; Liang, Peng and Sun highlights shifted-domain selective-evaluation concerns. None of their product/deep-model performance, noise-free algorithms or statistical guarantees is transferred to this logistic issuer-name experiment.

Limitations: ["This is an adapted evaluation design, not a full replication of any cited study.", "Same-publisher conventions, historical-domain selection, weak labels and incomplete ultimate-parent links remain material limitations."]

Next step: Report frozen classifiers and selective decisions separately on primary and weak locked cohorts, including failed criteria and unresolved work.

Sources:

- <https://arxiv.org/abs/2301.09521>
- <https://jmlr.org/papers/v11/el-yaniv10a.html>
- <https://pmc.ncbi.nlm.nih.gov/articles/PMC12470254/>

Artifacts: `docs/METHOD.md`, `scripts/summarize_round4.py`

## R000162: Can later acquisitions invalidate apparently unseen historical stock-company cases?

**verified** · 2026-11-14 · Codex / independent pre-score ownership check · live

Action: Before any new-cohort scores, followed the adjudicator's four DEVELOPMENT-only acquisition leads to primary SEC filings. Opened the Quanta, Bioventus, Park Hotels and Cadence filings and checked all four acquirer CIKs against the frozen original benchmark endpoint list. Sent primary URLs to the adjudicator for exact target-chain matching and cache/locator review. Authorized a bounded extra20collector requests/12MiB for targeted verification/replacements, preserving original score-independent selection rules.

Outcome: Primary filings confirm Quanta/InfraSource completion on30August2007, Bioventus/Misonix on29October2021, Park/Chesapeake on18September2019, and Cadence/Quickturn inMay1999. Acquirer CIKs1050915,1665988,1617406 and813672 are all original benchmark endpoints. Exact endpoint/successor chains still require adjudicator matching, especially Misonix's2019 succession; a shared brand alone is insufficient. Known failed family guards must be excluded or distinctly flagged, not passed as independent because an earlier cover predates acquisition. The final primary count may fall below the planned24units; this is a source-feasibility amendment before scores, not model-driven case pruning.

Limitations: ["Web-read primary records are distinct from downloaded, hash-authenticated adjudication cache copies.", "Acquisition completion alone does not establish the exact endpoint CIK chain or perpetual ownership; the packet must preserve dates and target entities.", "No final-test identities, rows, keys or model scores were accessed."]

Next step: Seal final eligible cohorts and their exact exclusions/counts before development scoring; use smaller cohorts if source independence cannot be established within the bounded extension.

Sources:

- <https://www.sec.gov/Archives/edgar/data/1050915/000095012907004509/h49711e8vk.htm>
- <https://www.sec.gov/Archives/edgar/data/1665988/000119312521313521/d248592d8k.htm>
- <https://www.sec.gov/Archives/edgar/data/1617406/000119312519248373/d805733dex991.htm>
- <https://www.sec.gov/Archives/edgar/data/813672/000109581101001886/f70468e10-k.txt>

Artifacts: `data/experiments/round4_unseen/pool_historical_stock/original_benchmark_ciks.csv`

## R000163: Does the actual published round-four historical evidence preserve all frozen prior facts and integrated primary claims after the second core completion?

**verified** · 2026-11-14 · Codex / independent published historical preservation audit · live

Action: Read-only comparison of published historical_evidence against the frozen round-four baseline and full document/NYSE inputs. Used row hashes solely to align candidates, then exact55-field equality and multiplicity checks. Reverified73 raw-source paths, source clocks, chronology flags and discovery novelty. Saved reproducible validator and separate published audit.

Outcome: PASS: published388751 rows preserve all387374 prior rows and contain all12666 document and367 NYSE input claims, including1319 new NASD and58 new NYSE UUID claims. No duplicate provenance keys or missing facts. Novelty remains209 symbols against95218. Both87-80 contradictory publication/schedule claims remain unchanged.

Evidence: {"distinct_raw_hashes": 68, "document_input_rows": 12666, "input_hashes_unchanged": true, "new_nasd_rows": 1319, "new_nyse_UUIDs": 58, "novel_symbols": 209, "nyse_input_rows": 367, "prior_fields_checked": 55, "prior_rows_checked": 387374, "published_rows": 388751, "raw_paths_reverified": 73}

Limitations: ["This validates actual stored release preservation and provenance, not complete market history or primary-source factual truth.", "NMS/exchange action claims retain evidence-only semantics, unknown publication where applicable, local query quarantine and incomplete coverage.", "This independent audit did not open models, predictions, holdout or primary-cohort labels; primary-cohort work is separately controlled by the adjudicator."]

Next step: Integrator can cite the completed published audit and import this contribution once, while retaining limitations in final reports.

Artifacts: `data/validation/round4/published_historical_evidence_audit.json`, `data/validation/round4/audit_published_historical.py`

## R000164: Can a new primary-adjudicated historical-company name cohort pass both old-CIK/alias and known-family guards without selecting cases from model errors?

**verified** · 2026-11-14 · adjudicate_reuse_round2 · live

Action: Reserved the first256 hash-ranked components per split from the frozen historical-stock pool; conducted bounded SEC registry, filed-cover/common-stock and corporate-family review; froze strict and separately secondary cohorts before scores; encrypted all locked labels and explicit rejection/selection audit.

Outcome: Frozen31units/34pairs/46endpointCIKs: strict14units/17pairs/16CIKs, separately secondary17units/17pairs/30CIKs. StrictDEV7units/7pairs has6positive and1negative unit; strictTEST7units/10pairs has6positive rename units(9pairs) and1negative unit. SecondaryDEV10units/10pairs has4positive and6negative; secondaryTEST7negative-only units. StrictDEV fails the predeclared minimum10units and3units each class, so policy-grid selection is ineligible before any scores. Larger target attrition is documented rather than hidden.

Evidence: {"collection_failures": "Five unavailable, transport-failed or capped/quarantined requests retained. Known original/cross-split/outside-reservation parents and unresolved later-parent leads excluded strict; source-access failures are not evidence no report exists.", "frozen_manifest_sha256": "a624102c3c595d0b4102abc7a265798addbc567e77e6f210865623c57596cf0f", "locked_plaintext_sha256": "125ff152fff56254c96d98e00053f506df62da5dbef1570bf3c2f8a9f42bfbae", "recorded_at_utc": "2026-11-14T17:21:23.094940+00:00", "source_integrity": {"DEV_bytes_received_conservative": 44614431, "DEV_requests": 105, "TEST_bytes_received_conservative": 40601345, "TEST_requests": 91, "approved_initial_cap_bytes": 83886080, "approved_initial_cap_requests": 180, "approved_prescore_DEV_extension_bytes": 12582912, "approved_prescore_DEV_extension_requests": 20, "bytes_received_conservative": 85215776, "downloaded_raw_sources": 191, "parsed_official_registry_sources": 73, "receipt_hashes": 196, "requests": 196}, "validation": "Offline raw/receipt/hash verification, exact official registry name membership, CIK/component/split/old-alias guards and cited DEV stock excerpt locators passed. Test row/document semantics were checked by adjudicator before encryption; default replay does not decrypt TEST. Five synthetic validator regression tests passed."}

Limitations: ["Purposeful historical NYSE/Nasdaq common-equity cohort, not current-company or population accuracy.", "CIK/known-alias component novelty does not guarantee exhaustive all-time ultimate-parent independence or statistical independence.", "Strict family attrition makes the planned primary policy selection infeasible; secondary cases never rescue selection.", "Secondary TEST contains only negative pairs; positive recall/F1/AUC are not interpretable as general classification estimates.", "SEC publisher and historical-time conventions are not held out; source counts are not independent confirmations.", "Filing, report, historical listing, registry observation, retrieval and publication clocks are distinct.", "Hashes prove cached-byte integrity, not source truth. All labels remain outside ingestion/training."]

Next step: Root confirms immutable model/candidate decision hash, then adjudicator releases test key with separate authorization artifact. Preserve manifest unchanged and perform once-only final scoring plus byte-identical released-packet source validation; no post-test tuning.

Sources:

- <https://www.sec.gov/search-filings/edgar-application-programming-interfaces>

Artifacts: `data/experiments/round4_unseen/primary_cohort/cohort_manifest.json`, `data/experiments/round4_unseen/primary_cohort/pre_score_amendment.json`, `data/experiments/round4_unseen/primary_cohort/source_inventory.json`, `data/experiments/round4_unseen/primary_cohort/development_pairs.csv`, `data/experiments/round4_unseen/primary_cohort/secondary_development_pairs.csv`, `data/experiments/round4_unseen/primary_cohort/development_adjudications.json`, `data/experiments/round4_unseen/primary_cohort/locked_test.fernet`, `data/experiments/round4_unseen/primary_cohort/primary_source_validation.json`, `scripts/validate_round4_primary_cohort.py`, `tests/test_primary_cohort_round4.py`

## R000165: Can a bounded, score-blind development-only primary SEC review supply legally supported unseen-company cases while enforcing the frozen corporate-family exclusions?

**partial** · 2026-11-14 · Codex / development-only primary-source helper · live

Action: Used only the development reservation and caches, acquired primary SEC submissions/filings within adjudicator-allocated request/byte partitions, normalized visible filing text without hidden inline-XBRL, retained failed requests and source hashes, reviewed common-equity scope and legal identity, and staged terminal strict/secondary proposals for adjudicator sealing. No model scores, locked-test artifacts, canonical tables or release inputs were accessed or mutated by this helper.

Outcome: The source review reduced the originally proposed12 strict development units to7 source-feasible units before scoring. Ten separately tagged secondary units retain useful historical cases whose known or unresolved family links prevent strict independent-company inclusion. The adjudicator owns final validation, sealing and any score authorization.

Evidence: {"conservatively_charged_received_bytes": 44614431, "development_request_receipts": 105, "distinct_public_source_URLs": 105, "downloaded_SEC_filings": 67, "downloaded_SEC_profiles": 36, "locked_test_files_read": false, "proposed_secondary_units": 10, "proposed_strict_units": 7, "raw_hashes_reverified": 103, "retained_failures": 2, "scores_accessed": false, "strict_secondary_component_overlap": 0}

Limitations: ["Counts describe requests and retained SEC source files from one publisher, not independent confirmations or market coverage.", "The selected first annualURL404 is a source-access failure, not proof that no filing exists. The profile transport failure is conservatively charged2MiB because interrupted body accounting was unrecoverable; it is not a retained source proof.", "Registry former-name observation windows are not legal effective dates. Historical common-equity listing proof does not imply current listing.", "SameCIK alone does not resolve disputed EIN/legal-reorganization continuity; such cases remain excluded.", "Corporate-family review is bounded and incomplete; prospective mergers, unresolved successor chains, source-verified completions and private relationships remain distinct.", "Secondary cases cannot rescue strict policy selection. No accuracy or improvement conclusion follows from this source acquisition.", "Adjudicator may exclude additional cases under automatic old-alias/source validation; this helper does not seal the cohort."]

Next step: Adjudicator validates and seals both partitions before any scores; integrator may import this aggregate-only contribution after sealing and report actual source attrition and tiny strict sample.

Artifacts: `data/raw/continuation/2026-11-14-round4-primary/development/helper_historical/development_terminal_manifest.json`, `data/raw/continuation/2026-11-14-round4-primary/development/helper_historical/collect_development_primary.py`, `data/raw/continuation/2026-11-14-round4-primary/development/helper_historical/normalize_development_filings.py`, `data/raw/continuation/2026-11-14-round4-primary/development/helper_historical/assemble_development_terminal.py`, `data/experiments/round4_unseen/primary_cohort/development_scope_dispositions.json`

## R000166: Did the authorized released primary test preserve its source audit, and which documented renames illustrate remaining model errors?

**verified** · 2026-11-14 · adjudicate_reuse_round2 · live

Action: Verified hash-bound root authorization, released the retained key without printing bytes, ran the offline validator against byte-identical released test payload, and documented first3 erroneous distinct units in frozen row order.

Outcome: Released-test validation passed191raw/196receipt hashes and official registry/name/CIK/component/document locators for strict and secondary DEV/TEST. Manifest unchanged. Strict TEST lexical errors9/10 versus frozen raw errors8/10; all9same-filer rename pairs missed by lexical and the1negative was correct. These selected, small counts do not imply population model ranking. DEV sufficiency failed before scores, so lexical was retained without margin-grid search or refit.

Evidence: {"cohort_manifest_sha256": "a624102c3c595d0b4102abc7a265798addbc567e77e6f210865623c57596cf0f", "decision_sha256": "9fd26739d17ebde85bf9984db64af64a84c1dc4f529660032dc67f7d82092db5", "first3_diagnostic_units": ["primary_test_01", "primary_test_02", "primary_test_03"], "released_plaintext_sha256": "125ff152fff56254c96d98e00053f506df62da5dbef1570bf3c2f8a9f42bfbae", "root_authorization_sha256": "730685f3d1c644b27a07a929ec9a215dc74452dafd5c6ce0ef17d85748bb1fbf", "validator_result": "passed; all test semantics checked from authorized original plaintext bytes; validator itself never decrypts or predicts"}

Limitations: ["Post-hoc examples are explanatory only and never added to training or tuning.", "One negative in strict test limits class comparisons; no population accuracy or general superiority claim.", "Secondary TEST is7negative-only cases and cannot establish positive recall/F1/AUC.", "Same SEC legal registrant differs from unchanged business/security identity; registry/header observations do not establish legal rename effective dates."]

Next step: Integrate the factual limitations, raw error counts and up to3 cited documentary cases into final report/slides. Future redesigned semantic/legal evidence model needs a new predeclared, sufficiently large untouched company test; do not retune on this released cohort.

Sources:

- <https://data.sec.gov/submissions/CIK0000724621.json>
- <https://data.sec.gov/submissions/CIK0000927472.json>
- <https://data.sec.gov/submissions/CIK0000068480.json>
- <https://www.sec.gov/Archives/edgar/data/724621/0000899243-98-001768.txt>
- <https://www.sec.gov/Archives/edgar/data/927472/000143774913003802/parabel_10k-123112.htm>
- <https://www.sec.gov/Archives/edgar/data/68480/000110465902000719/0001104659-02-000719.txt>

Artifacts: `data/experiments/round4_unseen/primary_key_release.json`, `data/experiments/round4_unseen/final_primary_adjudication.json`, `data/experiments/round4_unseen/primary_cohort/primary_source_validation_released.json`, `data/experiments/round4_unseen/primary_documentary_error_examples.json`

## R000167: Can development-only adaptation improve the historical filer-name task after the first untouched test exposed domain shift?

**planned** · 2026-11-14 · Codex / separate post-diagnostic remediation design · live

Action: Preserved the original once-only final results and registered a separate one-candidate experiment before any fresh-holdout score. The first study found lexical159/429 versus raw145/429 weak-test errors and lexical9/10 versus raw8/10 small strict-test errors. Requested one fixed L2 logistic candidate with the existing38 lexical features, training-only standardization, C=1, lbfgs, max_iter=2000, random_state=0 and threshold0.5, fit only to the frozen444weak-development rows. Assigned an independent worker to freeze/encrypt200fresh connected test units from unused original locked-pool components, excluding every prior weakDEV/TEST component and aliases plus the complete512-component primary reservation.

Outcome: The separate design tests a concrete development-data adaptation hypothesis rather than editing the failed first test or searching its outcomes. Acceptance requires strictly fewer fresh errors than BOTH old frozen models and positive recall no lower than old lexical_v3. All precision/recall/F1/AUC/AP and error tradeoffs must remain visible. Candidate/model/code/protocol hashes will be frozen before root-authorized once-only fresh unseal. Stop after this one fresh assessment regardless of result; no additional source acquisition.

Limitations: ["The hypothesis is informed by the first test and is not presented as its original preregistration.", "The new candidate and test concern weak SEC filer-name associations and historical-stock candidate metadata, not independently proved legal identity or ultimate-parent coldstart.", "No old final/secondary/primary row may enter candidate training or threshold choice; known original publishers and domains remain shared.", "No production resolver or original saved model is automatically replaced."]

Next step: Finish the fresh encrypted metadata-only cohort and pre-fit protocol, fit the single candidate, freeze it, then authorize one fresh assessment and update every report with both studies.

Artifacts: `data/experiments/round4_unseen/summary.json`, `data/experiments/round4_remediation`

## R000168: Do the two original name models and one development-only abstention proposal hold up on companies excluded from the original training CIKs, known families and cached aliases?

**verified** · 2026-11-14 · Codex / round-four frozen-model unseen-company experiment · live

Action: Froze models, exclusion graph, historical-stock candidate pool, development/locked partitions and one finite agreement-margin family before scores. Preserved the current-only pool dead end. Primary-source attrition produced only seven strict development units (six positive, one negative), below the registered ten-unit and three-per-class feasibility minimum. The margin grid was therefore never evaluated, secondary cases were never substituted and the unchanged lexical baseline was retained. After root hash-bound authorization, executed exactly one locked unseal and saved primary/weak/secondary predictions, source-audit plaintext, metrics and descriptive whole-unit uncertainty outputs. Replayed cached outputs without refitting, predicting, decrypting or selecting again.

Outcome: Negative result: on ten strict primary pairs in seven units (nine positive, one negative), raw_v2 made eight errors and lexical_v3 nine; lexical missed all nine substantive same-filer rename pairs. On 429 weak pairs in 200 connected units, raw made 145 errors versus lexical159; F1 was0.440154 versus0.340249 and positive recall0.285 versus0.205. All200 random negative controls were correct for both, while29 shared-first-token negatives had raw2errors and lexical0; positive rename misses dominated. The retained decision kept full coverage and produced no measured abstention improvement. Separate secondary final data were seven negative-only pairs with zero errors for both; positive recall/F1/AUC/AP remain undefined. The original adaptive-benchmark improvement did not establish transferable historical-company performance.

Evidence: {"decision_sha256": "9fd26739d17ebde85bf9984db64af64a84c1dc4f529660032dc67f7d82092db5", "final_completed_utc": "2026-11-14T17:23:50+00:00", "primary_manifest_sha256": "a624102c3c595d0b4102abc7a265798addbc567e77e6f210865623c57596cf0f", "protocol_sha256": "a9e5448536c78df31b81b80ff5271ae9c577e46fb3f1734ba8fceec126bef671", "regression_tests": "Fourteen round-four tests pass; new remediation tests separately exercise training isolation and saved-only replay without modifying this study.", "released_primary_plaintext_sha256": "125ff152fff56254c96d98e00053f506df62da5dbef1570bf3c2f8a9f42bfbae", "root_authorization_sha256": "730685f3d1c644b27a07a929ec9a215dc74452dafd5c6ce0ef17d85748bb1fbf", "secondary_final": {"lexical_errors": 0, "negative_pairs": 7, "pairs": 7, "positive_pairs": 0, "raw_errors": 0, "units": 7}, "strict_primary_development": {"grid_evaluated": false, "negative_units": 1, "pairs": 7, "positive_units": 6, "units": 7}, "strict_primary_final": {"lexical_errors": 9, "negative_pairs": 1, "pairs": 10, "positive_pairs": 9, "raw_errors": 8, "units": 7}, "weak_final": {"lexical_ap": 0.805658298841256, "lexical_auc": 0.779366812227074, "lexical_errors": 159, "lexical_f1": 0.340248962655602, "negative_pairs": 229, "pairs": 429, "positive_pairs": 200, "raw_ap": 0.805105422501156, "raw_auc": 0.781877729257642, "raw_errors": 145, "raw_f1": 0.44015444015444, "units": 200}}

Limitations: ["The small source-feasible primary case-control sample is highly imbalanced; nine positives and one negative cannot establish population model ranking. AP0.988889 for lexical is a ranking statistic on that imbalanced sample, while its fixed0.5 decision misses every positive; AP is not precision or success.", "Historical listed-stock scope was amended before scores after the current-only cold-company pool was infeasible. This is a deliberate domain/time-composition shift, not an independent future-time evaluation.", "Known CIK/family-component and cached-alias exclusions reduce observed overlap without guaranteeing exhaustive all-time ultimate-parent independence. SEC publisher context remains shared.", "The larger weak cohort uses SEC filer current/former-name associations and constructed negatives, not primary-adjudicated security/business continuity labels.", "Secondary known-parent-linked cases remain separate and never rescue primary policy selection. Their negative-only final sample cannot estimate positive performance.", "Original final predictions, models, policy and registered scorer remain unchanged. A separate development-only adaptation hypothesis requires a fresh untouched assessment, not reclassification of this failed test."]

Next step: Report the original failure and source-feasibility limits prominently. Complete only the separately registered one-candidate development-only adaptation on a fresh disjoint sealed metadata cohort; stop after that assessment regardless of result.

Sources:

- <https://data.sec.gov/submissions/CIK0000724621.json>
- <https://data.sec.gov/submissions/CIK0000927472.json>
- <https://data.sec.gov/submissions/CIK0000068480.json>

Artifacts: `data/experiments/round4_unseen/evaluation_protocol.json`, `data/experiments/round4_unseen/chosen_policy_decision.json`, `data/experiments/round4_unseen/final_unseal_completed.json`, `data/experiments/round4_unseen/summary.json`, `data/experiments/round4_unseen/unseen_metrics.csv`, `data/experiments/round4_unseen/final_primary_scores.parquet`, `data/experiments/round4_unseen/final_weak_scores.parquet`, `data/experiments/round4_unseen/final_primary_adjudication.json`, `data/experiments/round4_unseen/primary_documentary_error_examples.json`, `data/experiments/round4_unseen/primary_cohort/primary_source_validation_released.json`

## R000169: How does retained name-token overlap differ between the old frozen benchmark and the already known weak-development pairs?

**verified** · 2026-11-14 · Codex / bounded post-test domain-composition diagnosis · live

Action: Compared only the old frozen original_pairs snapshot and known weak_development file, using the identical existing stateless name normalizer and class-specific core-token Jaccard. Reported class/kind counts, zero-overlap and empty-core fractions, deterministic row-order illustrations and pair-weighted ECDFs. No fit, model loading, score calls, fresh/private test access or candidate changes.

Outcome: Positive-pair median overlap changes from 1.00 to 0.00; mean overlap from 0.894467 to 0.205524; no-overlap fraction from 1.75% to 63.50%. Different negative sampling mixtures are also documented. This is descriptive evidence of lexical composition shift, not proof of error causation or an independent performance result.

Evidence: {"class_statistics": [{"dataset": "old_benchmark", "empty_core_endpoint_pairs": 2, "label": 1, "label_description": "Existing same-filer/source-association weak label", "mean_jaccard": 0.8944670108284122, "median_jaccard": 1.0, "pairs": 8135, "q25_jaccard": 1.0, "q75_jaccard": 1.0, "same_core_token_set_fraction": 0.8253226797787339, "same_core_token_set_pairs": 6714, "zero_overlap_fraction": 0.01745543945912723, "zero_overlap_pairs": 142}, {"dataset": "old_benchmark", "empty_core_endpoint_pairs": 4, "label": 0, "label_description": "Existing distinct-filer weak label", "mean_jaccard": 0.12544302657542317, "median_jaccard": 0.0, "pairs": 12469, "q25_jaccard": 0.0, "q75_jaccard": 0.25, "same_core_token_set_fraction": 0.015077391931991339, "same_core_token_set_pairs": 188, "zero_overlap_fraction": 0.5919480311171705, "zero_overlap_pairs": 7381}, {"dataset": "weak_development", "empty_core_endpoint_pairs": 0, "label": 1, "label_description": "Existing same-filer/source-association weak label", "mean_jaccard": 0.20552380952380955, "median_jaccard": 0.0, "pairs": 200, "q25_jaccard": 0.0, "q75_jaccard": 0.3333333333333333, "same_core_token_set_fraction": 0.105, "same_core_token_set_pairs": 21, "zero_overlap_fraction": 0.635, "zero_overlap_pairs": 127}, {"dataset": "weak_development", "empty_core_endpoint_pairs": 0, "label": 0, "label_description": "Existing distinct-filer weak label", "mean_jaccard": 0.05438784803538902, "median_jaccard": 0.0, "pairs": 244, "q25_jaccard": 0.0, "q75_jaccard": 0.0, "same_core_token_set_fraction": 0.0, "same_core_token_set_pairs": 0, "zero_overlap_fraction": 0.8155737704918032, "zero_overlap_pairs": 199}], "counts": {"old_benchmark": {"all_pairs": 20604, "endpoint_filers": 15817, "negative_pairs": 12469, "pair_kind_counts": {"hard_same_ticker": 13, "near_same_first_word": 4956, "positive": 8135, "random": 7500}, "positive_pairs": 8135}, "weak_development": {"all_pairs": 444, "endpoint_filers": 444, "negative_pairs": 244, "pair_kind_counts": {"hash_random_distinct_filer": 200, "near_first_core_token": 44, "same_cik_former_name": 200}, "positive_pairs": 200}}, "fresh_private_holdout_accessed": false, "input_hashes_unchanged": true, "model_fits": 0, "model_score_calls": 0}

Limitations: ["Descriptive lexical composition, not independent model performance, statistical significance or proof of why any classifier failed.", "Existing weak labels and sampling recipes differ: contemporaneous cross-source same-CIK names versus current/former SEC filer names; negative kind proportions differ too.", "Set overlap1 does not establish cosmetic-only variation; lower overlap does not establish a legal rename, distinct business or legal identity.", "The existing heuristic normalizer removes legal/security/jurisdiction terms and some words; empty-core cases remain explicitly counted.", "Pairs can share issuers or aliases, so these are pair-weighted empirical distributions, not independent issuer samples or population estimates.", "This diagnosis followed the first test and is not its preregistration, a fresh-test inspection, a new feature/model criterion or causal attribution."]

Next step: Integrator may cite the descriptive shift and limitations; stop after this one comparison. Do not change the fixed candidate, feature set or evaluation criterion using this diagnostic.

Artifacts: `scripts/diagnose_round4_training_domain_shift.py`, `data/validation/round4/training_domain_shift.json`, `docs/ROUND4_TRAINING_DOMAIN_SHIFT.md`, `docs/figures/round4_training_domain_shift.png`

## R000170: Can one fixed remediation fit on prior weak development labels be assessed on an untouched set of historical-company metadata associations?

**verified** · 2026-11-14 · adjudicate_reuse_round2 · live

Action: Prepared one score-blind fresh200-unit locked cohort from original frozen locked_test component hash rank, excluding the entire512-component primary reservation, all873priorweakDEV/TEST components and every cached alias in their known closure. Source acquisition remained closed. Registered the fixed weakDEV-only logistic/scaler/threshold contract and one-assessment criterion before new model calls.

Outcome: Fresh frozen433pairs/200connectedunits/433endpointCIKs:200same-filer metadata associations,200hash-random different-filer negatives,33available first-normalized-token negatives. All16,199 excluded known components/23,531CIKs and97,187alias keys are hash-bound;73already-cached primary SEC registries supplement prior alias exclusions. No fresh identities/labels shared with model developer/root before authorization. A lost background key response required transparent envelope repair before model registration/fit: original failed bundle preserved and identical original full plaintext SHA recovered/proved; only encryption changed, never rows or sampling.

Evidence: {"fixed_model_contract": "Only444priorweakDEV rows; unchanged38lexical features; StandardScaler on those rows only; L2logisticC1/lbfgs/max_iter2000/random_state0; fixed0.5; exactlyone candidate.", "fresh_protocol_sha256": "18a97a598590a1ef52be877a42d5bd98432a3a9afba87cff5d374bff3fb82dc9", "hash_validation": "92bound input/output artifacts passed; default verifier does not decrypt or inspect fresh rows. Four synthetic sampling/exclusion/alias/reuse/partition regression tests passed.", "original_failed_manifest_sha256": "d078f362e90b827699e505739c9a2f008c0587b8b706c3061340bef647826fd9", "prespecified_success": "Strictly fewer fresh forced errors than BOTH old frozen models and positive recall no lower than old lexical_v3; no further model/threshold/cohort search regardless outcome.", "recorded_at_utc": "2026-11-14T17:46:31.649407+00:00", "replacement_cipher_sha256": "febe0125eeea60331539d1407d9e0dae9924abfd809a9254627f09d80719599f", "unchanged_original_full_plaintext_sha256": "c81936f09b51897b5ffb6fe7a8f34ea6c14716d550487be57d9388e56ac840bf", "usable_cohort_manifest_sha256": "5f30c86fe6052056adde0eb6dad0c869f1a239d82af521bfe00ddf9e007c1d08"}

Limitations: ["Metadata-weak SEC filer-name associations, not newly document-adjudicated legal identity or unchanged business/security.", "Historical-stock screening, not current listing or random population coverage.", "Known CIK/alias-component separation does not ensure complete ultimate-parent independence.", "Same cached SEC publisher and historical-time conventions remain; blinding is procedural because deterministic public inputs exist.", "The remediation design follows prior observed failure; the new cohort remains untouched and all original failed results remain reported.", "The first key-bearing background result was lost due orchestration; recovery is recorded rather than hidden. Exact original plaintext digest was proved before reuse."]

Next step: ML agent registers and freezes the one candidate from prior444weakDEV rows, root verifies model/protocol/cohort hashes and authorizes one final unseal, then adjudicator releases retained key privately. No resampling or post-test tuning.

Artifacts: `scripts/prepare_fresh_unseen_round4.py`, `scripts/recover_fresh_envelope_round4.py`, `tests/test_fresh_cohort_round4.py`, `data/experiments/round4_remediation/fresh_protocol.json`, `data/experiments/round4_remediation/fresh_cohort_manifest.json`, `data/experiments/round4_remediation/fresh_locked_test.fernet`, `data/experiments/round4_remediation/excluded_prior_components.csv`, `data/experiments/round4_remediation/excluded_prior_alias_keys.json`, `data/experiments/round4_remediation/envelope_recovery.json`, `data/experiments/round4_remediation/failed_key_capture_envelope`, `data/experiments/round4_remediation/fresh_source_validation.json`

## R000171: Did the single authorized fresh remediation assessment preserve its unseen-component/source constraints and fixed candidate?

**verified** · 2026-11-14 · adjudicate_reuse_round2 · live

Action: Verified root hash-bound final authorization, released retained key privately without printing bytes, and reran offline source/exclusion/row validator against the byte-identical original fresh payload after once-only scoring. Independently rehashed the preserved failed-envelope archive and all86unchanged original inputs. No refit, threshold adjustment, selection change or acquisition followed results.

Outcome: PASS: original full plaintext SHAc81936f09b51897b5ffb6fe7a8f34ea6c14716d550487be57d9388e56ac840bf,92bound artifact hashes and all433released rows/200connected units verified. Exact one-candidate criterion passed:125errors versus148raw/160oldlexical, positive recall0.590 versus0.215oldlexical. Tradeoff retained: candidate43false positives versus3oldlexical(4raw), with precision0.733 versus0.935oldlexical. This supports only the prespecified weak-metadata experiment, not improved primary legal-identity or deployment guarantees.

Evidence: {"candidate_freeze_sha256": "e37caf18aadb1600f6c22f852b317b889f6209344b0c96f1383ff53d7d500ff9", "candidate_model_sha256": "32631914ed4ff2f2dbd7561ffeb11afe1c4635438898d7bee078f0b8e971b0bf", "cohort_manifest_sha256": "5f30c86fe6052056adde0eb6dad0c869f1a239d82af521bfe00ddf9e007c1d08", "evaluation_protocol_sha256": "e352dca7c8afd32f9950e7a5d2d33be2f6f022c9e422a25c642ce7ae330e74c2", "metrics_sha256": "90e7347586d83b170f040b9ed4749a6248e02aa77a6e4ca0d83cba1627238d2e", "no_post_test_refit_or_selection": true, "original_round4_unchanged": true, "preserved_failed_envelope_archive_validation": {"counts_unchanged": true, "failed_manifest_sha256": "d078f362e90b827699e505739c9a2f008c0587b8b706c3061340bef647826fd9", "identical_full_plaintext_sha256": "c81936f09b51897b5ffb6fe7a8f34ea6c14716d550487be57d9388e56ac840bf", "models_or_scores_read": false, "passed": true, "preserved_failed_outputs_hashed": 4, "protocol_unchanged": true, "sampler_source_unchanged": true, "unchanged_original_input_hashes": 86, "validated_at_utc": "2026-11-14T17:51:25.746848+00:00"}, "recorded_at_utc": "2026-11-14T17:53:21.789766+00:00", "released_plaintext_sha256": "c81936f09b51897b5ffb6fe7a8f34ea6c14716d550487be57d9388e56ac840bf", "root_authorization_sha256": "d361dda12afc050995c3e39de135e3c03dd0fc7ac95307338a533346851a5c01", "validator": {"bound_artifact_hashes_checked": 92, "counts": {"by_kind": {"hash_random_distinct_filer": 200, "near_first_core_token": 33, "same_cik_former_name": 200}, "companies": 433, "negative_pairs": 233, "positive_pairs": 200, "rows": 433, "units": 200}, "heldout_rows_inspected": true, "manifest_sha256": "5f30c86fe6052056adde0eb6dad0c869f1a239d82af521bfe00ddf9e007c1d08", "new_scores_accessed": false, "passed": true, "validated_at_utc": "2026-11-14T17:52:20.741586+00:00"}}

Limitations: ["Fresh labels are cached SEC filer-name associations with historical-stock screening; no new document-adjudicated primary cohort was acquired.", "Known CIK/alias components are disjoint but ultimate-parent, publisher and temporal independence are not guaranteed.", "Case-control construction does not estimate population financial-market prevalence or legal decision probabilities.", "The registered criterion did not impose a precision floor; the observed increase in false positives must accompany any reported gain.", "The original primary/weak failures remain unchanged and are not retrospectively relabeled as success."]

Next step: Integrate the separate fresh weak result and precision/false-positive tradeoff into reports/slides, retain original failed assessments, and stop model search. Future stronger legal-identity claims need a separately designed and sufficiently sourced untouched primary cohort.

Artifacts: `data/experiments/round4_remediation/fresh_key_release.json`, `data/experiments/round4_remediation/fresh_released_adjudication.json`, `data/experiments/round4_remediation/fresh_source_validation_released.json`, `data/experiments/round4_remediation/envelope_archive_validation.json`, `data/experiments/round4_remediation/metrics.csv`, `data/experiments/round4_remediation/final_unseal_completed.json`

## R000172: Can one fixed development-only adaptation reduce errors on a completely fresh, disjoint historical-company weak-label sample after the first unseen study failed?

**verified** · 2026-11-14 · Codex / separately registered weak-development remediation · live

Action: Kept every original round-four model, decision, final prediction and registered scorer unchanged. Predeclared one candidate: unchanged38stateless lexical_v3 features, training-only StandardScaler, L2 LogisticRegression C=1, lbfgs, max_iter=2000, random_state=0, threshold0.5; fit ONLY the frozen444weak-development pairs. Independent worker froze and encrypted200fresh connected units excluding the original benchmark closure, all512primary-reserved components, all873prior weakDEV/TEST components and all cached aliases. Registered code, numerical environment,99input hashes, objective and sealed cohort before the only real fit; fixed a RapidFuzz/SciPy environment-guard omission identified by independent code review before registration. Root reviewed the candidate freeze and authorized one fresh unseal. Executed final exactly once, preserved full original plaintext, then verified saved-only replay. No refit, threshold/feature search or further assessment followed.

Outcome: The predeclared weak-label criterion passed: the adapted model made125/433errors versus148raw_v2 and160oldlexical_v3, improving F1 to0.653740 from0.430769/0.349593 and positive recall to0.590 from0.280/0.215. The practical tradeoff is substantial: false positives increased to43 from4/3, precision fell to0.732919 from0.933333/0.934783, while false negatives fell to82 from144/157. AUC and AP improved on this fresh constructed sample. All methods used full coverage and the same fixed0.5threshold. This supports a bounded research adaptation finding, not automatic production deployment or a repair of the original failed primary legal-identity test.

Evidence: {"artifact_manifest_sha256": "34fe473af22d98e2bd1cbc44b81707c5c06ecc12954462d1132956901d1e0706", "candidate_freeze_sha256": "e37caf18aadb1600f6c22f852b317b889f6209344b0c96f1383ff53d7d500ff9", "candidate_freeze_utc": "2026-11-14T17:47:20+00:00", "candidate_metrics": {"auc": 0.7542703862660944, "average_precision": 0.7751844383366389, "error_rate": 0.28868360277136257, "errors": 125, "f1": 0.6537396121883656, "false_negatives": 82, "false_positives": 43, "precision": 0.7329192546583851, "recall": 0.59}, "criterion": "Strictly fewer fresh forced errors than BOTH frozen old models and positive recall no lower than frozen lexical_v3; passed without changing criterion", "final_completed_utc": "2026-11-14T17:51:32+00:00", "fresh": {"endpoint_filers": 433, "near_negative_pairs": 33, "negatives": 233, "pairs": 433, "positives": 200, "units": 200}, "fresh_manifest_sha256": "5f30c86fe6052056adde0eb6dad0c869f1a239d82af521bfe00ddf9e007c1d08", "fresh_plaintext_sha256": "c81936f09b51897b5ffb6fe7a8f34ea6c14716d550487be57d9388e56ac840bf", "kind_error_pattern": {"first_token_negatives33": {"adapted": 3, "old_lexical": 1, "raw": 1}, "random_negatives200": {"adapted": 40, "old_lexical": 2, "raw": 3}, "rename_positives200": {"adapted": 82, "old_lexical": 157, "raw": 144}}, "model_sha256": "32631914ed4ff2f2dbd7561ffeb11afe1c4635438898d7bee078f0b8e971b0bf", "old_lexical_metrics": {"auc": 0.719206008583691, "average_precision": 0.7431773801227923, "errors": 160, "f1": 0.34959349593495936, "false_negatives": 157, "false_positives": 3, "precision": 0.9347826086956522, "recall": 0.215}, "paired_error_effects": {"candidate_minus_old_lexical": {"descriptive_lower": -0.1221268664658741, "descriptive_upper": -0.04155623477670749, "point": -0.08083140877598155}, "candidate_minus_raw": {"descriptive_lower": -0.09513314088382885, "descriptive_upper": -0.011547344110854505, "point": -0.053117782909930744}, "method": "1000paired whole-connected-unit resamples, seed20261114; descriptive95percentile intervals"}, "protocol_sha256": "e352dca7c8afd32f9950e7a5d2d33be2f6f022c9e422a25c642ce7ae330e74c2", "raw_metrics": {"auc": 0.7421673819742489, "average_precision": 0.7525925137320723, "errors": 148, "f1": 0.4307692307692308, "false_negatives": 144, "false_positives": 4, "precision": 0.9333333333333333, "recall": 0.28}, "registration_utc": "2026-11-14T17:47:19+00:00", "root_authorization_sha256": "d361dda12afc050995c3e39de135e3c03dd0fc7ac95307338a533346851a5c01", "training": {"negatives": 244, "pairs": 444, "portable_max_abs_difference": 3.3306690738754696e-16, "positives": 200, "solver_iterations": 44, "units": 200}, "training_sha256": "ba7aeb6a9feb27e4f0547ae7592652472c93ceb3b6e078c9ab599673c47697e3", "validation": "Twenty focused synthetic regression tests pass; original round-four plus remediation tests34passed. Saved-only final replay passed without fitting/predicting/decrypting/selecting. Independent sampler validator verified92bound artifacts before fit and after authorized release, including all433row/source/exclusion/name/component/unit checks and byte-identical original plaintext. Separate envelope audit verified all4failed old outputs and86original input hashes preserved. Generated scientific figure visually inspected; minor legend overlap retained in immutable artifact and disclosed to report integrator."}

Limitations: ["The hypothesis was developed after the first released test exposed weakness. This is a separate follow-up study, never the original preregistration or a replacement for its negative results.", "Fresh labels are cached SEC filer current/former-name associations and constructed distinct-filer controls, not newly adjudicated legal reorganization/security identity. The adapted model has not been assessed on a new primary-adjudicated cohort.", "Known components/CIKs/all cached aliases are disjoint, but unknown historical parent links and shared publisher/time conventions remain possible. Deterministic data blinding is procedural; developers did not reconstruct fresh rows before authorization.", "Changing training domain, sample size and standardization together is a fixed adaptation recipe, not evidence that a new representation outperforms the old representation. The38feature set is unchanged.", "Large precision/false-positive regression matters for erroneous financial joins; lower total sample errors and better F1 do not establish acceptable production risk.", "The433pairs share200connected units and purposeful positive/negative sampling. Whole-unit uncertainty intervals are descriptive and do not establish population rates or calibrated probabilities.", "One candidate and one fresh assessment only. Existing production heuristics, original frozen research weights and original test results remain separate and unchanged."]

Next step: Stop this bounded experiment. Integrator publishes original negative study and separate adaptation findings together, keeps the precision regression and absence of new primary proof prominent, and reruns routine reports using saved-only replay. Any later model/threshold selection needs a new registered study and untouched cohort.

Artifacts: `scripts/evaluate_ml_remediation_round4.py`, `src/ticker_afterlife/research_remediation.py`, `tests/test_ml_remediation_round4.py`, `data/experiments/round4_remediation/evaluation_protocol.json`, `data/experiments/round4_remediation/candidate_freeze.json`, `data/experiments/round4_remediation/name_model_lexical_v3_weakdev_v1.json`, `data/experiments/round4_remediation/training_diagnostics.json`, `data/experiments/round4_remediation/root_final_authorization.json`, `data/experiments/round4_remediation/fresh_cohort_manifest.json`, `data/experiments/round4_remediation/fresh_released_adjudication.json`, `data/experiments/round4_remediation/fresh_source_validation_released.json`, `data/experiments/round4_remediation/envelope_archive_validation.json`, `data/experiments/round4_remediation/fresh_scores.parquet`, `data/experiments/round4_remediation/metrics.csv`, `data/experiments/round4_remediation/by_kind.csv`, `data/experiments/round4_remediation/summary.json`, `data/experiments/round4_remediation/artifact_manifest.json`, `data/experiments/round4_remediation/final_unseal_completed.json`, `docs/figures/round4_remediation_fresh_test.png`

## R000173: Do the final reports describe the same unchanged source version as the rebuilt release?

**verified** · 2026-11-14 · Codex / final round-four reconstruction and freshness audit · live

Action: Freshness guards detected two later changes to the pre-existing change_pages event cache after successful earlier core checkpoints. Preserved those source bytes separately and rebuilt again, without stopping or attributing the external writer. The final reports phase checked core inputs and mutable CIK cache both before and after reporting. Reran actual published historical preservation, primary documentary validation, fresh-cohort exclusion validation, model replays, data quality, source diagnostics, temporal probes, all tests and isolated wheel installation.

Outcome: Final pipeline passed. Release: 70,873 identity periods, 56,089 identity symbols, 354,032 events, 388,751 historical evidence rows and 95,427 discovery symbols. All 387,374 prior historical rows survive across 55 fields/multiplicity; 1,319 new NASD plus 58 new NYSE claims explain all 1,377 evidence additions and all 209 new discovery symbols. The separate event increase of 119 comes from the existing archive-event input, not our primary claim acquisition. No invariant errors; 140,326 warning occurrences remain explicit. The full suite passed 527 tests with zero failures/errors/skips; 300 synthetic interval probes pass. Final source and mutable-cache fingerprints match the successful core.

Evidence: ["Final core logs: data/validation/round4/runs/20261114T175115951217Z; reports logs: data/validation/round4/runs/20261114T180053804805Z.", "Primary validator rechecks 191 raw files, 196 acquisition receipts and 73 registry sources, plus released strict/secondary documentary locators.", "Fresh validator checks 92 bound artifacts, exact released payload and all 433 row/unit/alias/component exclusions.", "Core rebuilds do not refit or alter the frozen research cohorts. Reports use saved predictions; new tests are not repeatedly decrypted or scored."]

Limitations: ["The archive-event writer was not observed; those refreshes are not claimed as newly primary-adjudicated facts.", "Passing internal invariants and finite temporal probes does not establish exhaustive historical accuracy or complete market coverage.", "Unknown publication dates, unconfirmed events, mixed instrument types and two NASD chronology conflicts remain visible."]

Next step: Keep the verified release and cached experiments reproducible; investigate remaining source/date/family questions through fresh independently sourced cases.

Artifacts: `data/raw/continuation/2026-11-14-round4-root/source_refresh_1635/manifest.json`, `data/raw/continuation/2026-11-14-round4-root/source_refresh_1750/manifest.json`, `data/validation/round4/latest_core_run.json`, `data/validation/round4/latest_reports_run.json`, `data/validation/round4/integration_summary.json`, `data/validation/round4/pytest.xml`, `docs/STATUS.md`, `docs/DATA_QUALITY.md`

## R000174: Can a reader reproduce both the first failure and the later measured improvement without losing the tradeoffs?

**verified** · 2026-11-14 · Codex / final research artifacts and package verification · live

Action: Generated the final round-four report, primary notice catalog, source-backed rename examples, explanatory domain-shift diagnostic and four publication figures. Preserved original scorer figures and used separate derivative filenames for clearer presentation. Updated main results, method, README, story and question/idea registers. Exported the criterion-passing candidate as a distinct research JSON. Archived the verified offline wheel and compared every packaged Python source byte with the checkout.

Outcome: The first strict primary test remains lexical9/10 errors and the abstention experiment remains infeasible. The separate one-candidate development-only refit passes on 433 fresh weak pairs: 125 errors versus 148 raw and 160 lexical; F1 .65374 versus .43077/.34959. Its false positives increase 3 to 43 versus lexical, precision .93478 to .73292, while recall improves .215 to .590. These limitations are prominent. Installed synthetic-name predictions agree for lexical, retained policy and adapted model; all 41 packaged Python files match source bytes. Wheel SHA256 ae322f433d12d3f265569a17656ba5fed995f180997685fbd76a70e2963df2fd is archived under dist/deep-review-20261114-round4/ae322f433d12/.

Limitations: ["The improved result uses weak SEC name associations, sampled prevalence and historical-stock candidate metadata, not independent legal truth or complete ultimate-parent separation.", "The 38-feature candidate is a research artifact; production issuer rules and original model artifacts are not automatically replaced.", "The code wheel requires separately restored release data. Packaging uses synthetic names and never rescores actual fresh-test rows.", "Academic methods are adapted with explicit limits, not claimed as full replications or transferred statistical guarantees."]

Next step: Stop this bounded experiment after its one fresh assessment. Any further model choice requires a new protocol and fresh companies; larger primary evaluation and explicit false-match costs remain open.

Artifacts: `docs/ROUND4_CONTINUATION_REVIEW.md`, `docs/ROUND4_TRAINING_DOMAIN_SHIFT.md`, `docs/RESULTS.md`, `docs/METHOD.md`, `docs/figures/round4_remediation_comparison.png`, `docs/figures/round4_first_unseen_test.png`, `docs/figures/round4_training_domain_shift.png`, `docs/figures/round4_source_expansion.png`, `data/release/name_model_lexical_v3_weakdev_v1.json`, `data/validation/round4/wheel_portability.json`, `data/validation/round4/wheel_source_byte_parity.json`, `scripts/summarize_round4.py`

## R000175: Do every report link and archived reproduction script refer to a real final artifact?

**corrected** · 2026-11-14 · Codex / final publication-link verification · live

Action: A final local-link scan found that the main results linked a separate remediation REPORT.md which the frozen scorer did not generate. Added a publication-only report generator to summarize_round4.py, using verified cached metrics, per-kind confusion counts and paired-unit intervals. Regenerated the linked report and refreshed the archived reproduction-script hash manifest. No registered scorer, model, source data or saved prediction was changed.

Outcome: All39 local links across the main continuation, results, README and separate remediation report now resolve. Source-refresh journal artifact paths exist; current source/cache fingerprints still match the successful core and reports checkpoint. The archived wheel remains unchanged with all41 package Python files matching the tested checkout. This clarifies the publication completeness described in R000174; its source counts,527 passed tests and model results are unchanged.

Limitations: ["The added report is a readable derivative, not another independent experiment or a modification of the immutable assessment."]

Next step: Deliver the completed report, graphs and exact performance/false-match tradeoff; no further fitting, scoring, resampling or acquisition in this bounded study.

Artifacts: `scripts/summarize_round4.py`, `data/experiments/round4_remediation/REPORT.md`, `docs/ROUND4_CONTINUATION_REVIEW.md`, `data/validation/round4/wheel_source_byte_parity.json`

Corrects/supersedes: R000174

## R000176: Can false matches be reduced without losing the round-four recall improvement on companies excluded from all previous evaluations?

**planned** · 2026-11-14 · Codex root · live

Action: Before any round-five fit or model scores, freeze 21 baseline artifacts and approve one finite experiment: 444 legacy weak training pairs plus 600 new training units, 200 new validation units, 200 locked test units; the unchanged 38 lexical features; fixed logistic, gradient boosting and extra trees learners; 91 thresholds each selected on validation only, no validation refit.

Outcome: Design registered before fitting. Selection requires validation recall at least max(0.65, frozen adapted baseline recall + 0.02) and fewer false positives. Final success requires fewer false positives on the same new test, recall no lower than its frozen baseline and at least 0.59, and full coverage. Infeasible selection has a predefined LR/0.5 descriptive fallback and cannot be adopted.

Limitations: ["Weak SEC filer-name labels do not establish legal or security identity. Known components and cached aliases are excluded; unknown corporate-family, source and time independence are not established. No Neyman-Pearson population error guarantee is claimed."]

Next step: Verify frozen cohorts and selected candidate hashes before once-only final release; collect historical documents independently of ML labels.

Artifacts: `data/raw/continuation/2026-11-14-round5-root/baseline/manifest.json`, `scripts/evaluate_ml_round5.py`, `scripts/prepare_precision_cohorts_round5.py`, `src/ticker_afterlife/research_precision.py`

## R000177: Can a bounded new 1995–1996 primary NASD batch improve historical evidence without duplicate prior claims, guessed dates or identity labels?

**verified** · 2026-11-14 · Codex / round-five historical primary-source expansion · live

Action: Followed at most three actual same-filter FINRA index pages per year and up to 20 notice candidates, excluded 46 prior attempts, spaced requests by 30 seconds and stopped acquisition within budget. Extended bounded pagination with default one page unchanged; added exact-heading case/number checks and conservative malformed/mixed-date handling. Replayed cached bytes offline and independently validated all locators, date quarantine, novelty and prior signatures. Wrote separate staging only; no release, state, events, identifiers or ML-bound implementation changed.

Outcome: Fourteen accepted new notices yield 1,827 publication claims for 1,608 symbols, including 116 new symbols versus 95,427. Three whole documents have notice-year/CMS-date contradictions and remain rejected. In 96-21, 82 publication claims remain while their entire mixed-order additions-date column is quarantined; no date flipping. All 12,666 prior signatures and 27 prior evidence fields/multiplicity survive the proposed 14,493-row union.

Evidence: {"HTTP_blocks": 0, "accepted_notices": 14, "action_dates_quarantined": 82, "baseline_symbols": 95427, "duplicate_provenance_keys": 0, "focused_tests_passed": 24, "net_new_symbols": 116, "new_bytes": 2746826, "new_claims": 1827, "other_unresolved_action_dates": 5, "parsed_numeric_dates": 1740, "parser_review_entries": 107, "prior_evidence_fields_preserved": 27, "prior_signatures_preserved": 12666, "proposal_sha256": "c4f06b75e762129beab1b7ad7be6acb73f50aebcc156f5b6ac514d4bd3c1e145", "prospective_union_rows": 14493, "raw_hashes_checked": 24, "rejected_notices": 3, "requests": 22, "reused_indices": 2, "symbols": 1608}

Limitations: ["Publication/action/retrieval clocks differ. These facts do not independently prove execution, legal identity, common-stock classification or ticker lifetimes.", "Numeric-format uncertainty is quarantined, not corrected from apparent chronological intent. Five malformed 2/1496 rows and one displaced descriptor row are excluded. Three contradictory whole-document CMS dates remain raw evidence only.", "The 107 parser entries include 82 retained publication claims with quarantined action dates; they are not 107 excluded facts.", "One publisher family and bounded index pagination do not establish independent confirmations or full annual/market history.", "No affirmative open redistribution license verified; preserve attribution, original terms and internal audit-copy limits.", "The first online run loaded the older heading check; typography-only1996 rejections were corrected by tested cached replay, with earlier run manifests retained. Further raw-date review changed date interpretation only before final freeze."]

Next step: Integrator may merge the frozen evidence-only proposal, preserve the 82 action-date quarantine flags and rerun published preservation/quality reports. No new acquisitions or date guesses are required.

Sources:

- <https://www.finra.org/rules-guidance/notices/94-51>
- <https://www.finra.org/rules-guidance/notices/95-108>
- <https://www.finra.org/rules-guidance/notices/96-30>
- <https://www.finra.org/rules-guidance/notices/94-5>
- <https://www.finra.org/rules-guidance/notices/95-99>
- <https://www.finra.org/rules-guidance/notices/96-21>
- <https://www.finra.org/rules-guidance/notices/94-42>
- <https://www.finra.org/rules-guidance/notices/95-92>
- <https://www.finra.org/rules-guidance/notices/96-12>
- <https://www.finra.org/rules-guidance/notices/95-78>
- <https://www.finra.org/rules-guidance/notices/96-06>
- <https://www.finra.org/rules-guidance/notices/95-71>
- <https://www.finra.org/rules-guidance/notices/95-57>
- <https://www.finra.org/rules-guidance/notices/95-52>
- <https://www.finra.org/rules-guidance/notices/95-40>
- <https://www.finra.org/rules-guidance/notices/95-31>
- <https://www.finra.org/rules-guidance/notices/95-18>

Artifacts: `scripts/collect_historical_documents.py`, `scripts/validate_historical_collection.py`, `src/ticker_afterlife/sources/historical_documents.py`, `tests/test_historical_documents.py`, `tests/test_historical_index_pagination.py`, `data/raw/continuation/2026-11-14-round5-historical/manifest.json`, `data/raw/continuation/2026-11-14-round5-historical/collection_summary.json`, `data/raw/continuation/2026-11-14-round5-historical/source_validation.json`, `docs/SOURCE_REVIEW.md`

## R000178: Can round-five generic cohort validation mistake repeated group IDs across roles or overwrite partial frozen protocol bytes?

**corrected** · 2026-11-14 · Codex / generic score-blind sampler code review · live

Action: Read only scripts/prepare_precision_cohorts_round5.py during spaced historical downloads; did not call selection/freezing or inspect any real cohort rows, models, labels or keys. Reported two pre-freeze issues to the independent adjudicator.

Outcome: Adjudicator fixed component/alias ownership to bind (role, evaluation_group), preventing identical group strings from bridging training/validation. Partial-freeze outputs now fail closed, preserving protocol/envelope bytes; adjudicator reports six focused synthetic tests passed before construction.

Limitations: ["This was a generic code review, not validation of any real cohort or observation of model performance. Synthetic test completion was reported by the implementing adjudicator."]

Next step: Integrator/adjudicator own actual freeze validation; reviewer performs no real cohort inspection or further acquisition.

Artifacts: `scripts/prepare_precision_cohorts_round5.py`

## R000179: Can a larger precision-focused experiment obtain new training, threshold-selection validation and locked assessment companies without reusing any earlier case or alias group?

**verified** · 2026-11-14 · adjudicate_reuse_round2 · live

Action: Read the current project record, audited offline feasibility before construction, and received root approval for600NEWtraining/200validation/200locked connected units. Constructed one originalDEV hash-rank stream assigned first600toNEWtraining and next200to validation, plus200unused originalLOCKED units. Excluded original benchmark closure, full512primary reservation,873priorweakDEV/TEST components,433priorremediationfresh components and all cached aliases, including73primary registries. Froze all3cohorts together before any new model fit/score; retained the locked key privately with immediate flushed persistence and a canonical timestamp-free payload.

Outcome: Approved targets achieved: NEWtraining1317pairs/600units/1317endpointCIKs(600positive,717negative,117near); validation424pairs/200units/424CIKs(200positive,224negative,24near); locked428pairs/200units/428CIKs(200positive,228negative,28near). Total2169new weak metadata pairs and endpointCIKs in1000connected sampling units. All2169selected known components and every cached alias of all linked CIks pass zero-prior/cross-unit/cross-cohort overlap checks before encryption. Exclusion ledger16632components/99493alias keys. Original444weakDEV remains separate legacy training only, with all its groups excluded from new cohorts. No new source acquisition or outcome-based sampling.

Evidence: {"counts": {"locked_test": {"by_kind": {"hash_random_distinct_filer": 200, "near_first_core_token": 28, "same_cik_former_name": 200}, "companies": 428, "negative_pairs": 228, "positive_pairs": 200, "rows": 428, "units": 200}, "training": {"by_kind": {"hash_random_distinct_filer": 600, "near_first_core_token": 117, "same_cik_former_name": 600}, "companies": 1317, "negative_pairs": 717, "positive_pairs": 600, "rows": 1317, "units": 600}, "validation": {"by_kind": {"hash_random_distinct_filer": 200, "near_first_core_token": 24, "same_cik_former_name": 200}, "companies": 424, "negative_pairs": 224, "positive_pairs": 200, "rows": 424, "units": 200}}, "feasibility_before_construction": {"development": {"former_name_anchor_ready_components": 1243, "unused_components": 4088}, "locked_test": {"former_name_anchor_ready_components": 497, "unused_components": 2075}}, "locked_plaintext_sha256": "ba7fddc484ea16e49fbe8e44049da2eb47740e6a1c8d093855a218df6d6f34c7", "locked_rows_canonical_sha256": "8e1f51efe65bed0e8261cc3059c5c475f8a15aea4cae87ffd762a420d092f996", "manifest_sha256": "cf68fbebf2f12e400700207cb930b66e7faa91c44154e29f2843cd32d4c2bded", "new_source_acquisitions": 0, "peer_review": "Independent generic code review identified crossrole reuse possible with identical unit strings and partial-protocol overwrite after failure. Both fixed BEFORE construction; assignments now bind(role,unitID), and any partial cohort freeze fails closed preserving bytes.", "recorded_at_utc": "2026-11-14T19:32:30.994624+00:00", "sampling_protocol_sha256": "a3738cf3f0f7394db2dfe936ca0df37275310b67d79826f7aa43c801bddac6b6", "tests": "6synthetic tests passed: deterministic original-rank role stream/no input mutation, component/undisplayed-alias checks including identical-ID crossrole reuse, original split isolation, other-CIK aliases inside a selected component, canonical payload/persisted key recovery, and partial protocol byte preservation.", "validation": "104bound artifact hashes and training/validation component/name/all-cached-alias semantics pass. The default validator does not decrypt or inspect locked rows. Adjudicator checked all3partitions before encryption."}

Limitations: ["New labels are cached SEC filer-name associations and constructed different-filer controls, not newly primary-adjudicated legal/business/security identity.", "EndpointCIKs and known alias components are reported separately from connected sampling units; none is a guarantee of distinct ultimate-parent business families.", "Historical-stock screening is not current listing or population prevalence; same publisher/time conventions remain.", "Blinding is procedural because deterministic frozen metadata inputs exist; model developer/root received no locked identities, labels or key before authorization.", "Inherited used-set-copy partner filtering made the one construction slow; unchanged frozen code completed correctly. This is performance overhead, not extra sampling or inference."]

Next step: Model owner registers the bounded3candidate/threshold-grid experiment before all fits and validation scores. Choose model/threshold using only new validation, freeze choice/code/model, then root verifies hashes and authorizes one locked unseal. Never refit on validation or tune after locked results.

Artifacts: `scripts/prepare_precision_cohorts_round5.py`, `tests/test_precision_cohorts_round5.py`, `data/experiments/round5_precision/feasibility.json`, `data/experiments/round5_precision/sampling_protocol.json`, `data/experiments/round5_precision/cohort_manifest.json`, `data/experiments/round5_precision/new_training.parquet`, `data/experiments/round5_precision/validation.parquet`, `data/experiments/round5_precision/locked_test.fernet`, `data/experiments/round5_precision/excluded_components.csv`, `data/experiments/round5_precision/excluded_alias_keys.json`, `data/experiments/round5_precision/cohort_validation.json`

## R000180: Does the authorized round-five descriptive assessment preserve the simultaneously frozen train/validation/locked data and complete known-alias exclusions?

**verified** · 2026-11-14 · adjudicate_reuse_round2 · live

Action: Verified root authorization bound to candidate/model/protocol/cohort hashes, privately released the immediately persisted key without printing bytes, waited for model-owner completion, then ran the independent offline validator against byte-identical canonical released test JSON. No models, thresholds, rows, source bytes or cohort artifacts were changed.

Outcome: PASS:104bound artifact hashes and all3partitions verified, including every cached alias across2169selected known components. Newtraining1317pairs/600units,validation424/200,test428/200; prior/cross-unit/cross-cohort component and cached-alias overlaps remain zero. All273validation operating points were ineligible, so the preregistered LR/.5 fallback was assessed descriptively once. Final criterion failed: FP40to27 and precision.7143to.7805 improve, while recall.50to.48 falls and misses.59floor. No adoption or further search is authorized.

Evidence: {"candidate_freeze_sha256": "42376b4dd5285ae0f8f186d80607c20c540103c767e69d53d5e51a8628366be8", "cohort_manifest_sha256": "cf68fbebf2f12e400700207cb930b66e7faa91c44154e29f2843cd32d4c2bded", "evaluation_protocol_sha256": "34676142a503e904f56a4c885da924f450e8033c01ab1c1f6a1c047d4809ed94", "final_criterion": {"absolute_recall_at_least_059": false, "absolute_recall_floor": 0.59, "baseline_fp": 40, "baseline_recall": 0.5, "candidate_fp": 27, "candidate_recall": 0.48, "full_coverage": true, "lower_fp": true, "paired_recall_noloss": false, "passed": false, "rule": "Strictly fewer FP than frozen adapted LR on the SAME fresh test, recall no lower than that baseline and at least .59, full coverage"}, "model_sha256": "1b7e062baf2e983497b14f4a855a571765078a334e46407fcaf80ee454f9b925", "no_post_test_refit_selection_or_acquisition": true, "recorded_at_utc": "2026-11-14T19:40:11.936035+00:00", "released_plaintext_sha256": "ba7fddc484ea16e49fbe8e44049da2eb47740e6a1c8d093855a218df6d6f34c7", "root_authorization_sha256": "9787d6e7e435ea264bba30bcac0a1772b183f7fc8776cb5d3c25230fca03822b", "selection_status": "infeasible_validation_constraints_descriptive_fallback", "validator": {"all_cached_alias_checks": {"alias_key_counts_by_partition": {"locked_test": 2267, "training": 7230, "validation": 2153}, "alias_key_sha256_by_partition": {"locked_test": "62fb9c01a96ad2e3d8294f7d8c2a7b094d6d581139ee66e8fdd99bdddff26c68", "training": "0c0727e33fac83c8b9f135c975e36b84391f1f0bc00dc7a7694e87fcf6b71e7b", "validation": "835ce7e1dc8ac008599d629f26e68ef1e484ffd422004126fbb2cacaab99d5a1"}, "all_cached_alias_reuse": 0, "all_component_aliases_checked": 2169, "component_reuse": 0, "old_alias_overlap": 0}, "bound_artifact_hashes_checked": 104, "locked_rows_inspected": true, "manifest_sha256": "cf68fbebf2f12e400700207cb930b66e7faa91c44154e29f2843cd32d4c2bded", "model_or_scores_read": false, "passed": true, "validated_at_utc": "2026-11-14T19:37:12.908818+00:00", "validated_partitions": {"locked_test": {"by_kind": {"hash_random_distinct_filer": 200, "near_first_core_token": 28, "same_cik_former_name": 200}, "companies": 428, "negative_pairs": 228, "positive_pairs": 200, "rows": 428, "units": 200}, "training": {"by_kind": {"hash_random_distinct_filer": 600, "near_first_core_token": 117, "same_cik_former_name": 600}, "companies": 1317, "negative_pairs": 717, "positive_pairs": 600, "rows": 1317, "units": 600}, "validation": {"by_kind": {"hash_random_distinct_filer": 200, "near_first_core_token": 24, "same_cik_former_name": 200}, "companies": 424, "negative_pairs": 224, "positive_pairs": 200, "rows": 424, "units": 200}}}}

Limitations: ["Cached SEC weak filer-name associations with historical-stock screening; no new primary-adjudicated legal-identity test.", "Known CIK/component/all-cached-alias separation is not complete ultimate-parent, publisher or time independence.", "Purposefully constructed pairs do not estimate market prevalence or calibrated identity probabilities.", "Lower false matches/total errors cannot override a failed recall constraint or validation infeasibility."]

Next step: Publish the failed validation/final precision-recall criterion and descriptive fallback honestly, retain all prior results, and stop this bounded search. Routine replay uses saved arithmetic and source hashes only.

Artifacts: `data/experiments/round5_precision/key_release.json`, `data/experiments/round5_precision/final_released_cohort.json`, `data/experiments/round5_precision/cohort_validation_released.json`, `data/experiments/round5_precision/metrics.csv`, `data/experiments/round5_precision/final_unseal_completed.json`

## R000181: Can the round-five publication/reconstruction checks misstate or incompletely verify their data and results?

**verified** · 2026-11-14 · adjudicate_reuse_round2 · live

Action: Read-only review of summarize_round5.py, validate_round5_release.py and round-five pipeline/evaluate/wheel changes, without opening locked rows before model-owner completion. Sent actionable findings to integrator; did not edit reviewed files.

Outcome: Identified component-versus-unit report wording (200units span428endpointCIKs), stale/missing latest_reports checkpoint after phaseall, a recall-retention heading contradicted by final recall decline, historical containment-plus-length checks weaker than exact addition multiset equality, and an unbound stage-source file read for the publication notice catalog. Also requested that no-retraining reproduction wording be limited to frozen research candidates because the pre-existing original baseline report still fits its model. Integrator correction/verification remains separate; no wheel inference mismatch found by static inspection.

Evidence: {"corrections_observed": "Source catalog grouping changed from url to source_url, and report now says200sampling units/428endpointCIKs. Other suggested safeguards were sent for integrator action.", "recorded_at_utc": "2026-11-14T19:40:11.936035+00:00", "review_scope": "Static code and public saved schemas/metrics only; no hidden test reconstruction or model modification."}

Limitations: ["Read-only review does not substitute for final source preservation, pipeline, rendering, tests or installed-wheel execution.", "The multiset/stage-hash findings identify general verification gaps; they do not assert corruption in the current historical batch."]

Next step: Integrator implements justified corrections and regression checks, runs source-coherent reports/tests/wheel and records outcomes in its own contribution.

Artifacts: `scripts/summarize_round5.py`, `scripts/validate_round5_release.py`, `scripts/run_research_pipeline.py`, `scripts/evaluate.py`, `scripts/check_wheel_portability.py`

## R000182: Were the independent round-five publication and verification findings addressed before final reporting?

**verified** · 2026-11-14 · adjudicate_reuse_round2 · live

Action: Read-only follow-up inspection after integrator reported corrections; no source, cohort, model or reviewed file edited.

Outcome: Confirmed code now accepts latest successful round5all/reports checkpoints, uses a neutral false-match/recall heading, rejects proposed/prior provenance overlap and checks the exact prior-plus-new document multiset, binds the staging proposal hash to both selected raw and preservation audits, reports200testunits spanning428endpointCIKs/components, and distinguishes frozen R4/R5 replay from existing legacy baseline fitting. These are static code observations; final regression/source/pipeline/render/wheel execution remains the integrator’s check.

Evidence: {"additional_source_acquisition": 0, "new_model_studies": 0, "read_only": true, "recorded_at_utc": "2026-11-14T19:41:30.627514+00:00"}

Limitations: ["Static review does not establish final runtime success or complete historical/source truth.", "Earlier finding entry describes the code as first reviewed; this follow-up records the subsequently observed fixes without rewriting history."]

Next step: Integrator completes its source-coherent pipeline, tests, publication rendering and installed-wheel checks, then reports the failed precision/recall criterion without adoption or further model search.

Artifacts: `scripts/summarize_round5.py`, `scripts/validate_round5_release.py`, `scripts/evaluate.py`, `docs/research_contributions/round5_cohort_release_and_review.json`

## R000183: Can a small predeclared larger-data learner family reduce false matches without losing adapted-model recall on newly unseen company-name pairs?

**rejected** · 2026-11-14 · Codex / round-five finite precision-recall experiment · live

Action: Preserved all old models, tests, predictions and results. Registered108frozen data/model/input hashes, seven scorer/dependency hashes and numerical versions before fitting or validation inference. Fit exactly the approved three fixed models on1761weak pairs: original444development plus1317new training pairs in600new units. Used424new validation pairs/200units only for the approved3x91learner/threshold grid. Required recall>=max(.65,baseline validation recall+.02) and FP strictly below baseline; did not change the grid, floors or learners. Zero points were eligible, so froze the predeclared larger-dataLR/.5 descriptive nonadoption fallback without refitting on validation. Root verified all bindings and authorized one final assessment; key released privately, test scored exactly once, then saved-only replay verified arithmetic without fitting, predicting, decrypting or selection. Generated separate descriptive development-frontier metadata from the immutable grid; no test-driven method revision.

Outcome: Joint objective failed and adoption is rejected. On428new locked weak pairs/200units, the fallback reduced FP40→27 and increased precision.714286→.780488, but recall fell.500→.480 (TP100→96; FN100→104) and remained below the absolute.59floor. Errors fell140→131, F1 rose.588235→.594427, AUC.693618→.723772 and AP.737817→.764590, but these secondary improvements do not satisfy the registered recall-preservation goal. Validation already showed the conflict: minimum FP at recall>=.65 was53LR/56GB/58ET versus baseline39; maximum recall while reducing FP was.570LR/.550GB/.575ET. This is a negative result for the specific fixed family and data, not proof that every name model is incapable.

Evidence: {"artifact_manifest_sha256": "aaaf3be9ff83f0ecc8dca83968f5d12d0d117b977bc5c41c7dc8b87e22158473", "baseline_metrics": {"ap": 0.7378172260865197, "auc": 0.6936184210526316, "coverage": 1.0, "errors": 140, "f1": 0.5882352941176471, "fn": 100, "fp": 40, "precision": 0.7142857142857143, "recall": 0.5, "tn": 188, "tp": 100}, "by_kind": {"first_token_negatives28": {"baseline_fp": 2, "fallback_fp": 6}, "random_negatives200": {"baseline_fp": 38, "fallback_fp": 21}, "same_filer_positives200": {"baseline_fn": 100, "fallback_fn": 104}}, "candidate_freeze_sha256": "42376b4dd5285ae0f8f186d80607c20c540103c767e69d53d5e51a8628366be8", "candidate_freeze_utc": "2026-11-14T19:32:27+00:00", "chosen_model_sha256": "1b7e062baf2e983497b14f4a855a571765078a334e46407fcaf80ee454f9b925", "cohort_manifest_sha256": "cf68fbebf2f12e400700207cb930b66e7faa91c44154e29f2843cd32d4c2bded", "decision_sha256": "8a2066fb08855d24fa559a7b40952a1802c245e453348c52906532f808d03d19", "descriptive_fallback_metrics": {"ap": 0.7645897542052928, "auc": 0.7237719298245614, "coverage": 1.0, "errors": 131, "f1": 0.5944272445820433, "fn": 104, "fp": 27, "precision": 0.7804878048780488, "recall": 0.48, "tn": 201, "tp": 96}, "descriptive_paired_intervals": {"error_rate_difference": {"lower": -0.047961630695443624, "point": -0.021028037383177545, "upper": 0.004619743273000742}, "fp_count_difference": {"lower": -23.0, "point": -13, "upper": -3.9750000000000227}, "recall_difference": {"lower": -0.06, "point": -0.020000000000000018, "upper": 0.020000000000000018}, "unit": "1000paired connected-unit resamples; descriptive, not a formal noninferiority or population guarantee"}, "final_completed_utc": "2026-11-14T19:34:46+00:00", "fresh_test": {"endpoint_filers": 428, "near_negative_pairs": 28, "negative_pairs": 228, "pairs": 428, "positive_pairs": 200, "units": 200}, "portable_inference": {"et_max_abs_parity": 1.3322676295501878e-15, "gb_max_abs_parity": 2.7755575615628914e-16, "logistic_solver_iterations": 58, "lr_max_abs_parity": 2.220446049250313e-16, "unchanged_feature_count": 38}, "protocol_sha256": "34676142a503e904f56a4c885da924f450e8033c01ab1c1f6a1c047d4809ed94", "registered_criterion": {"absolute_recall_at_least_059": false, "full_coverage": true, "lower_fp": true, "paired_recall_noloss": false, "passed": false}, "registered_utc": "2026-11-14T19:32:01+00:00", "released_plaintext_sha256": "ba7fddc484ea16e49fbe8e44049da2eb47740e6a1c8d093855a218df6d6f34c7", "root_authorization_sha256": "9787d6e7e435ea264bba30bcac0a1772b183f7fc8776cb5d3c25230fca03822b", "training": {"combined_sha256": "52dc47a296ffe7f7345df2bf6d795dd44d397319bd60178e8254c7629d615a5f", "connected_units": 800, "legacy_pairs": 444, "negative_pairs": 961, "new_pairs": 1317, "positive_pairs": 800, "total_pairs": 1761}, "validation": {"baseline_fp": 39, "baseline_recall": 0.56, "eligible_points": 0, "negatives": 224, "pairs": 424, "points": 273, "positives": 200, "required_recall": 0.65, "units": 200}, "verification": "Twenty-two synthetic ML tests pass, including model/ID isolation, float32 tree branching, invalid topology/shape/finite contracts, exact recall-floor boundary, finite family/fallback, three final conditions, saved-only replay and exclusive once-only marker. Independent sampler default validator passed104hashes and all newtraining/validation cached-alias checks before fit. Completed saved-only replay passed. Registered sources/model files remain unchanged."}

Limitations: ["This is an adaptive follow-up to earlier observed false positives, with new untouched companies, not the original study's preregistration. Earlier successes and failures remain unchanged.", "All new labels remain cached SEC filer-name metadata and constructed controls, not independently document-adjudicated legal entity/security continuity. Historical stock screening does not imply current listing.", "Known CIK/component/all-cached-alias exclusion reduces observed overlap without exhaustive ultimate-parent independence. Publisher and historical-time conventions remain shared.", "Three fixed learners and91thresholds introduce development selection uncertainty. The selector is empirical constrained optimization; it does not implement Tong/Feng/Li's NP umbrella method or inherit its finite-sample guarantees.", "Precision, PR and AP depend on prevalence. The purposeful grouped sample does not establish financial-market population precision or calibrated legal identity probabilities.", "The paired recall interval includes zero, but that does not turn the strict failed recall-preservation criterion into a pass or establish noninferiority.", "The generic immutable scientific plot labels a selected candidate; publication derivatives must explicitly identify the predeclared descriptive fallback and nonadoption. No registered plot/code was rewritten after scores.", "A separate development-report helper initially wrote a publication-figure path concurrently with integration; it was changed to metadata-only and ownership returned to root. Bound experiment outputs were unaffected.", "No production changes, threshold relaxation, further candidate search or post-test refitting are made. This bounded experiment stops after the failed joint goal."]

Next step: Stop model/threshold search. Integrator reports the failed joint objective, observed reduction in false matches with recall loss, full validation frontier and all previous outcomes; routine regeneration uses saved-only replay. Stronger claims require a separately designed untouched primary-adjudicated cohort and genuinely additional information, not another threshold selected from this test.

Sources:

- <https://pubmed.ncbi.nlm.nih.gov/29423442/>
- <https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0118432>

Artifacts: `src/ticker_afterlife/research_precision.py`, `scripts/evaluate_ml_round5.py`, `tests/test_ml_round5.py`, `scripts/summarize_ml_round5_development.py`, `data/experiments/round5_precision/evaluation_protocol.json`, `data/experiments/round5_precision/candidate_freeze.json`, `data/experiments/round5_precision/chosen_candidate_decision.json`, `data/experiments/round5_precision/chosen_model.json`, `data/experiments/round5_precision/training_diagnostics.json`, `data/experiments/round5_precision/validation_grid.csv`, `data/experiments/round5_precision/development_frontier_diagnostic.json`, `data/experiments/round5_precision/cohort_validation.json`, `data/experiments/round5_precision/final_released_cohort.json`, `data/experiments/round5_precision/final_scores.parquet`, `data/experiments/round5_precision/metrics.csv`, `data/experiments/round5_precision/by_kind.csv`, `data/experiments/round5_precision/summary.json`, `data/experiments/round5_precision/artifact_manifest.json`, `data/experiments/round5_precision/final_unseal_completed.json`, `docs/figures/round5_precision_recall.png`

## R000184: Can release quality retain publication evidence while making numeric action-date quarantine visible and rejecting silent date guesses?

**implemented** · 2026-11-14 · Codex / round-five action-date quality invariant · live

Action: Added a warning for historical evidence with effective_date_basis=quarantined_numeric_date_order and an error if its announced action date is filled. The audit preserves input publication fields and includes up to five ticker/document/date examples. Added focused null/blank, bounded-example, nonblank-error and nonmutation regressions. Only quality.py and test_quality.py changed; frozen source, collectors and registered ML code were untouched.

Outcome: All 44 quality tests pass. A synthetic release harness using the frozen 1,827-row source proposal passes with exactly 82 quarantine warnings, zero errors and five limited examples; the proposal SHA remains unchanged. Valid publication observations remain available while a date inserted under the quarantine flag fails the audit.

Evidence: {"limited_examples": 5, "quality_tests_passed": 44, "quarantined_action_dates_warned": 82, "source_proposal_unchanged": true, "staged_publication_rows": 1827, "synthetic_harness_errors": 0}

Limitations: ["The staged-data harness is not the completed published-release quality run; the fresh reports phase owns that verification.", "A warning establishes retained uncertainty, not a repaired date or authenticated action execution."]

Next step: Run fresh quality/report imports after the active core finishes so the release reports include the 82 action-date warnings. Import this separate contribution once; no journal append by this worker.

Artifacts: `src/ticker_afterlife/quality.py`, `tests/test_quality.py`, `data/raw/continuation/2026-11-14-round5-historical/proposed_historical_evidence.parquet`

## R000185: Can source expansion and the new precision-recall experiment be integrated into a reproducible release while preserving the failed joint objective?

**partial** · 2026-11-14 · Codex root / round-five integration and publication · live

Action: Integrated the verified NASD proposal, rebuilt all cached release tables, replayed frozen evaluations, ran source/cohort/release/interval/regression/package checks, regenerated reports and three figures, and checked links and archived source bytes.

Outcome: Release checks pass, but the joint ML goal is not achieved. Historical evidence grows 388751 to 390578; discovery symbols 95427 to 95543. Fourteen additional notices supply 1827 claims and 116 new symbols. All prior historical rows and 12666 document-input rows survive. Eighty-two action dates remain blank and quarantined. On 428 fresh weak pairs, the prescribed LR fallback reduces FP 40 to 27 but recall falls .50 to .48 and misses the .59 floor. Shared-token negative FP worsens 2 to 6. No adoption or post-test revision; all four previous model files retain exact bytes.

Evidence: {"additional_safeguards": "Reports bind current code, source inputs, mutable cache and release fingerprints. Historical preservation rejects new/prior provenance overlap and verifies the exact document union. The latest completed all/reports checkpoint must pass; a newer failure cannot silently reuse an older success. Final authorization hashes and chronology are verified.", "full_suite": {"errors": 0, "failures": 0, "passed": 571, "skipped": 0}, "interval_probes": 300, "locked_test_pairs": 428, "locked_test_units": 200, "package_python_files_byte_equal": 42, "pipeline_core": "data/validation/round5/runs/20261114T193857183034Z/manifest.json", "pipeline_reports": "data/validation/round5/runs/20261114T200541637681Z/manifest.json", "preexisting_event_refresh": "The change_pages input differed from the last round-four core before round five began. All 54 inputs stayed fixed during reconstruction and reports. Derived events grow 354032 to 354058; the 26-event delta is not attributed to the new NASD claims. Current feed bytes and comparison are preserved.", "publication_correction": "The first renderer check stopped on CSV blank/NaN versus JSON null in undefined single-class metrics under Pandas 3. Only the publication comparison normalizes these as absence, never zero. Frozen scores and summaries were unchanged. Rendering then passed.", "publication_review": {"broken_links": 0, "documents": 11, "final_graphs_visually_inspected": 3, "local_links": 42}, "quality": {"errors": 0, "new_ambiguous_action_date_warnings": 82, "warning_occurrences": 140408}, "source_validation": "New stage validates 24 raw files, 1827 row locators, 1740 numeric dates and 82 quarantined dates. Earlier primary evidence retains 191 source files and 196 receipts. The weak/primary distinction remains explicit.", "total_training_pairs": 1761, "training_units": 800, "validation_pairs": 424, "validation_units": 200, "wheel_sha256": "cf782c399d2aa114e95a73026eb4bb4215bf823e98561359cb7b7094941f21e1"}

Limitations: ["Weak SEC name associations and constructed controls do not establish legal/security identity accuracy or market prevalence.", "Known components and cached aliases are separated; exhaustive ultimate-parent, publisher and time independence remain unestablished.", "Empirical validation selection has no NP population error guarantee. A recall interval crossing zero does not establish noninferiority.", "Historical publication evidence is not actual execution. Contradictory documents and malformed rows remain rejected. No PDF is linked in the cached 96-21 article; that does not prove no original image survives.", "The immutable experiment figure keeps its generic caption. Final reports use separate, explicitly labeled fallback figures."]

Next step: Stop this experiment. Further improvement needs new primary-adjudicated context and separately frozen untouched company/source/time controls. Resolve the mixed 96-21 dates only through authenticated original images or independent primary corroboration; never tune on this final cohort.

Sources:

- <https://pmc.ncbi.nlm.nih.gov/articles/PMC5804623/>
- <https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0118432>

Artifacts: `scripts/validate_round5_release.py`, `scripts/run_research_pipeline.py`, `scripts/summarize_round5.py`, `scripts/check_wheel_portability.py`, `tests/test_round5_preservation.py`, `tests/test_research_pipeline.py`, `docs/ROUND5_CONTINUATION_REVIEW.md`, `data/experiments/round5_precision/REPORT.md`, `docs/RESULTS.md`, `docs/STATUS.md`, `docs/DATA_QUALITY.md`, `docs/METHOD.md`, `docs/SOURCE_REVIEW.md`, `docs/OPEN_QUESTIONS.md`, `docs/IDEAS.md`, `docs/PROJECT_STORY_NOTES.md`, `README.md`, `data/validation/round5/publication_validation.json`, `data/validation/round5/final_artifact_review.json`, `data/raw/continuation/2026-11-14-round5-root/preexisting_input_refresh/audit.json`, `docs/figures/round5_precision_comparison.png`, `docs/figures/round5_validation_frontier.png`, `docs/figures/round5_source_expansion.png`, `dist/deep-review-20261114-round5/cf782c399d2a/ticker_afterlife-0.1.0-py3-none-any.whl`

## R000186: How can a short class presentation explain the project's practical use, difficulty and ML exercise while answering the professor's scope and distribution questions?

**implemented** · 2026-11-14 · Codex / session-seven presentation · live

Action: Read the supplied course HTML ZIP offline as reference and verified current scope, update workflow and frozen ML results. Created a saved three-slide English presentation with editable text/chart, a conceptual background, 331-word core speech and optional extension/Q&A notes. Rendered every slide, corrected the chart's visual zero baseline, and checked committed slide count, chart values and notes.

Outcome: The presentation explains ticker-only join corruption using S snapshots, specifies 20508 historical US-listed in-scope issuers, identifies reused symbols/date conflicts/history gaps, distinguishes implemented daily workflow/local exports from a planned public release URL, and reports FP40 to27 with recall50% to48% and no model adoption. AI help is disclosed visibly and in notes.

Evidence: {"all_slides_visually_reviewed": true, "artifact_ref": "artifact_external_5e4d5add-b066-4639-99c5-c23b770e1442", "chart_values": [40, 27], "committed_state_version": 5, "data_or_model_changes": false, "native_chart_count": 1, "page_id": "page_6461a7b826a88191b8abbe878bf3e9cc", "slide_count": 3, "source_notes_present": true, "speech_words": [92, 111, 128], "target_seconds": [50, 65, 65]}

Limitations: ["The attached course specification asks for five minutes and three slides, whereas the direct user request asks for three minutes. The core speech follows the direct request, with optional extra notes for the remaining time.", "20508 counts historical issuer IDs in the in-scope table, not independent businesses or firms currently trading. Geography refers to US exchange listing, not issuer nationality.", "A public project data URL is still a deployment plan; no repository publication or data redistribution was performed.", "The ML results use SEC metadata associations and constructed controls, not independently verified population legal-identity accuracy.", "The background is generated conceptual art and is identified as such in notes. Speaking duration requires the student's own rehearsal and understanding."]

Next step: Rehearse the 331-word core at about110words per minute with the opening pause. Use the optional notes for questions or a five-minute slot. Keep the financial use case and source limitations clear.

Artifacts: `presentation/session7/delivery_manifest.json`, `presentation/session7/assets/ticker-tape-concept.png`

## R000187: How can the revised class deck make usefulness and difficulty more concrete, while providing an exact three-minute English speech and PowerPoint export access?

**implemented** · 2026-11-15 · Codex / session-seven presentation revision · live

Action: Reworked the existing saved deck in place: strengthened the ticker-join hook, added an editable real lookup example, replaced the single-result chart with two zero-based native charts, and synchronized the exact English speech to the slide notes. Reverified the lookup through the project API and visually inspected all three rendered slides.

Outcome: Three-slide revised presentation committed at state9, with one native table, two charts, and328speech words targeting50/65/65seconds. The same fresh benchmark shows FP40to27 and FN100to104 with recall50%to48%, no adoption. Historical scope20508, workflow readiness, planned publicURL, uncertainty and AI help remain explicit. Exact script saved locally and supplied in the response. PowerPoint download/export uses the saved deck viewer.

Evidence: {"artifact_ref": "artifact_external_5e4d5add-b066-4639-99c5-c23b770e1442", "native_charts": 2, "native_tables": 1, "no_data_or_model_changes": true, "page_id": "page_6461a7b826a88191b8abbe878bf3e9cc", "slide_count": 3, "spoken_words": [85, 110, 133], "state_version": 9, "verified_lookup": {"cik": "101830", "date": "2010-06-01", "issuer_name": "Sprint  Corporation", "slide_display": "Sprint", "ticker": "S"}, "visually_reviewed_slides": 3}

Limitations: ["Public project data URL is planned, not live.", "SEC association benchmark labels do not prove legal/security identity. Candidate not adopted.", "Speaking duration depends on rehearsal and pauses.", "Course specification asks for5minutes/3slides; user explicitly requests3minutes. Three slides retained, optional extension/Q&A notes preserved."]

Next step: Rehearse with the three timing landmarks. Download/export the saved presentation asPPTX through its viewer for the classroom, and use optional notes if the full five-minute course slot is required.

Artifacts: `presentation/session7/Speech_EN_3min_v2.txt`, `presentation/session7/delivery_manifest_v2.json`

## R000188: Which ML exercise would demonstrate a concrete financial use for Ticker Afterlife rather than merely fit another name classifier?

**planned** · 2026-11-15 · Codex / useful financial ML feasibility review · live

Action: Reviewed current data/code and primary studies. Compared a downstream identity-contamination experiment, budgeted primary review, source-heldout issuer assignment, and ticker-reassignment prediction. Inspected local source schemas and label genealogy. Asked optionally whether academic CRSP/WRDS access exists; no access is assumed.

Outcome: Preferred scientific question: do wrong ticker links alter a small financial risk model's conclusions? A same-label/same-row temporal comparison is proposed, contingent on obtaining independently identified security prices, including delisted coverage. No local usable OHLCV table was found. The no-price review-ranking alternative requires new independent primary error labels. Existing-source issuer ranking is another possible fallback, but must exclude the complete heldout publisher from candidate reconstruction. No model was fitted or scored and no slides were changed to imply future results.

Evidence: {"access_outcomes": "VLDB paper, arXiv papers, Wiley abstract and current Morningstar product page readable. AAAI publisher request denied; linked Basile code repository and two old CRSP guide URLs returned404. No circumvention or substitute dataset claim.", "circular_labels": "collision_risk_score explicitly depends on company counts/gaps/conflicts/source support; reused/n_companies include name-based successor rules. Compiled OpenFIGI CIKs are name-linked rather than source-supplied.", "counts_scope": "Nominal cached source counts before prior-evaluation/component/alias exclusions, not fresh eligible cohort sizes.", "data_changes": false, "massive_nominal": {"distinct_CIKs": 15296, "nonblank_CIK_rows": 36180, "rows": 45547}, "nasdaq_daily_nominal": {"explicit_CIKs": 0, "rows": 14482}, "new_final_predictions": 0, "new_fits": 0, "price_coverage_schema": "tiingo_coverage has ticker,exchange,assetType,priceCurrency,startDate,endDate, not actual prices.", "sec_daily_nominal": {"distinct_CIKs": 8542, "rows": 13143}}

Limitations: ["This is a prospective design, not a registered completed experiment or demonstrated performance improvement.", "The price-dependent study cannot run on date-coverage or settlement metadata. Stable issuer CIKs alone do not distinguish security classes/reissues.", "Corrected inputs may improve, worsen or leave scores unchanged. No fake returns across long gaps, changed labels/samples or silent removal of uncertain rows may manufacture a gain.", "Retrospective reconstructed identities do not establish when all facts were available to an investor.", "Review ranking needs independent labels and a separate test. Uncertainty, disagreement and current risk formulas are not error ground truth.", "A missing price source or code link is an access/feasibility constraint, not proof that a method or dataset cannot exist."]

Next step: Resolve the price-access gate before implementing the preferred financial experiment. If unsuitable, scope fresh primary review labels or a publisher-heldout source-association experiment and freeze all evaluation choices before scores.

Sources:

- <https://doi.org/10.1111/j.1540-6261.1997.tb03818.x>
- <https://www.vldb.org/pvldb/vol4/p956-li.pdf>
- <https://arxiv.org/abs/2411.02695>
- <https://arxiv.org/html/2303.05391v2>
- <https://indexes.morningstar.com/research-data-products/permno>

Artifacts: `presentation/session7/ml_extension_proposal.json`, `docs/IDEAS.md`, `docs/OPEN_QUESTIONS.md`, `docs/SOURCE_REVIEW.md`

## R000189: Which useful ML task should the class project pursue after the user confirmed no WRDS/CRSP access?

**planned** · 2026-11-15 · Codex / no-price class ML direction · live

Action: Selected a contextual issuer-assignment/review experiment from the prior feasibility comparison. Defined independent-source labels, full publisher exclusion, strong rule baseline and all-query candidate coverage. Ran only an aggregate metadata exclusion count, with no fitting or predictions.

Outcome: Recommend a model that ranks candidate issuers for ticker/date/name/venue records and signals which financial CSV links need review. It uses existing identity metadata rather than unavailable returns. Rank agreement with source CIK can be assessed first; real legal/security error claims and review-budget gains require new primary adjudication. Price-dependent risk forecasting remains a deferred extension.

Evidence: {"bound_meaning": "Outside original closure and known component exclusions representable in the frozen pool, including round-five participants. Complete aliases/additional registries, stock/date quality and independent candidate coverage remain unchecked. These are not promised fresh sample sizes.", "new_cohorts_created": 0, "new_models_fitted": 0, "new_predictions": 0, "production_or_slide_changes": false, "score_blind_upper_bounds": {"Massive_CIKs": 4782, "Massive_rows": 11755, "SEC_CIKs": 1802, "SEC_rows": 2992}, "user_access_reply": "No WRDS/CRSP access"}

Limitations: ["The benchmark feasibility gate is incomplete. No performance or improvement is established.", "Source-reported CIK agreement is not legal or security truth; ambiguous windows are soft context, not exact lifetimes.", "The whole heldout publisher must be excluded from candidate construction, not just its name column. Candidate-generation failures count in all-query metrics.", "Unknown/deferred cases remain unresolved. Existing confidence, collision-risk, reused flags and compiled name associations cannot supply independent gold.", "Expected error ranking differs from active-learning uncertainty and requires primary error labels before claiming useful review yield."]

Next step: Finish a score-blind feasibility audit and freeze one fresh source/group-split protocol before fitting a small contextual model. Collect a separate primary subset for genuine error and review-yield evaluation. Preserve every previous final test.

Sources:

- <https://arxiv.org/abs/2411.02695>
- <https://www.vldb.org/pvldb/vol4/p956-li.pdf>
- <https://arxiv.org/html/2303.05391v2>

Artifacts: `presentation/session7/ml_extension_proposal.json`, `presentation/session7/source_assignment_feasibility_bounds.json`, `docs/IDEAS.md`, `docs/SOURCE_REVIEW.md`

## R000190: Can Ticker Afterlife support a genuine prospective bankruptcy ML exercise without WRDS/CRSP access?

**partial** · 2026-11-15 · Codex / bankruptcy open-data feasibility audit · live

Action: Read primary papers, author repositories, actual downloaded author CSVs, and official SEC/BRD definitions. Audited schema, labels, horizons, eligibility, duplicate records, source access and stated licenses. No training or performance evaluation.

Outcome: A public ECL metadata file supplies identifiable CIK-level dated bankruptcy labels without WRDS, so a separate future text-only/SEC-accounting pilot is feasible after feature acquisition and eligibility/as-of audits. The American accounting file is rejected for a direct 12-month issuer-linked task because anonymous firms carry repeated eventual-status labels with no event dates. No bankruptcy model is currently trained or validated.

Next step: Keep the already-authorized ticker-reuse experiment as the current concrete ML deliverable. For bankruptcy, resolve metadata/text reuse terms, retrieve a bounded accession-verified historical predictor sample, audit dates and eligibility, then preregister and implement a separate pilot.

Artifacts: `data\raw\feasibility\2026-11-15-ecl-author`, `data\raw\feasibility\2026-11-15-us-bankruptcy-author`, `docs/BANKRUPTCY_ML_FEASIBILITY.md`

## R000191: Does the new reassignment pilot construct first-return labels, risk intervals and disjoint temporal cohorts correctly from raw vendor snapshots?

**verified** · 2026-11-15 · Codex / independent reassignment methods and label review · live

Action: Reviewed the new module and experiment driver without fitting or reading model/score artifacts. Independently scanned raw ticker/native-CIK rosters, rebuilt all eligible vacancy landmarks, reconstructed full bipartite ticker/CIK connected components, verified reviewed-component exclusions and chronological reservation, rescanned selected first returns against the registered outcome cutoffs, and compared every training interval with an independently generated expected row. Verified frozen source, code and cohort hashes before and after the audit.

Outcome: Independent audit passes: all 6734 eligible landmarks and 3501 selected episodes match, with zero status/date/CIK mismatches and zero differences across 7972 training intervals. Full component hashes, reviewed exclusions and split reservations agree. Three leading empty 2003 snapshots are excluded; 93 nonempty quarters begin in 2003Q4. ADRP occurs in zero eligible departures, so its explicitly declared inclusion has no empirical effect in this pilot. This verifies construction and integrity, not predictive performance, legal identity, bankruptcy or historical completeness.

Evidence: {"all_eligible_landmarks": 6734, "audit": "data/validation/reassignment_pilot_independent_audit.json", "auditor_correction": "The first independent audit attempt used sorted JSON key order as split order and stopped before saving. The auditor corrected this bookkeeping mistake by ordering windows chronologically. Project code, cohorts and sources were unchanged.", "controls": {"frozen_inputs_unchanged_during_audit": true, "model_fits": 0, "model_or_score_files_read": false, "model_predictions": 0, "source_mutations": 0}, "first_usable_observation": "2003-10-02", "freeze_sha256": "d9ae6b2e502b81a10bebe86fd488b4a00d12a5c4dcc7dfbf40f65c8d2dcb95b0", "nonempty_quarters": 93, "outcome_cutoffs": {"test": "2025-12-31", "train": "2014-12-31", "validation": "2019-12-31"}, "reviewed_fixes": ["The protocol now explicitly retains one landmark per vacancy spell, allowing repeated episodes within one component, rather than claiming one lifetime landmark.", "Continuous known-owner tenure breaks at blank-CIK observations. Separate last actual and last known CIK fields prevent an unknown quarter from extending known tenure.", "Preferred ADRs remain an explicitly declared possible origin type, while all raw instrument types always count for presence and return detection."], "selected_episodes": 3501, "selected_raw_types": {"all_eligible_ADRP": 0, "test_ADRC": 112, "test_CS": 1775, "train_CS": 1072, "validation_ADRC": 11, "validation_CS": 531}, "source_files": 96, "status_date_CIK_mismatches": 0, "test_statuses": {"different_cik": 49, "no_return": 1807, "same_cik": 27, "unknown_return": 4}, "train_statuses": {"different_cik": 110, "no_return": 910, "same_cik": 17, "unknown_return": 35}, "training_interval_mismatches": 0, "training_intervals": 7972, "validation_statuses": {"different_cik": 20, "no_return": 513, "same_cik": 9}}

Limitations: ["The target is the first observed return under a different vendor-reported CIK. A same-CIK first return is terminal competition even if a different CIK appears later.", "Missing-CIK returns remain unresolved and censor before their interval. Complete-case Brier evaluation must report its coverage and cannot establish population calibration when identity missingness is informative.", "Cached vendor rosters were reconstructed retrospectively. Nonempty files and row-count guards do not prove historical completeness or information availability to an investor at the time.", "Source CIK and ticker-component separation is not exhaustive ultimate-parent independence or proof of legal/security continuity.", "The selected training cohort contains only CS-coded origins. No ADR-specific learned effect is established, despite ADRC observations in later evaluation windows.", "No prediction or model-performance conclusion forms part of this independent audit."]

Next step: Integrator can append this contribution and link the audit in the pilot report. Preserve all unknown outcomes, report performance honestly against the fixed baselines, and do not revise models or thresholds using final results.

Sources:

- <https://massive.com/knowledge-base/article/what-are-the-different-types-of-tickers-that-massive-supports>
- <https://massive.com/knowledge-base/article/does-massive-have-a-downloadable-security-master>

Artifacts: `src/ticker_afterlife/research_reassignment.py`, `scripts/evaluate_reassignment_pilot.py`, `tests/test_reassignment_pilot.py`, `data/experiments/reassignment_pilot_v1/protocol.json`, `data/experiments/reassignment_pilot_v1/freeze.json`, `data/validation/reassignment_pilot_independent_audit.json`

## R000192: Can ML predict whether and when an absent ticker is reassigned, or whether its issuer will go bankrupt, without WRDS?

**implemented** · 2026-11-15 · Codex / observed reassignment ML pilot · live

Action: Audited raw quarterly source states and primary methodology/rules. Registered a fixed discrete-quarter competing-risk logistic model and two historical-frequency baselines, then fitted once on earlier episodes and scored validation/test once. Preserved an initial superseded preparation before a pre-fit owner-spell correction and explicit per-vacancy wording. Ran focused and full tests, independent raw endpoint/interval checks, saved-score replay, report rendering and visual inspection. Audited separate public bankruptcy data without fitting a bankruptcy model.

Outcome: A concrete observed-vendor-CIK first-return forecasting prototype is implemented. Test ranking is weak:49events in1883resolved episodes,AP0.03665,ROC0.5198,7events in189priority cases and182non-events. It beats both historical rules and passes its predeclared descriptive comparison, but AP-gain interval includes zero and an all-zero forecast has slightly lower Brier. No operational adoption or old-model changes. Public ECL dated labels enable a future text/SEC-accounting exercise after predictor and eligibility work.

Evidence: {"cohort": {"all_eligible_vacancy_episodes": 6734, "test_components": 1750, "test_episodes": 1887, "test_events": 49, "test_known": 1883, "test_unknown_returns": 4, "train_components": 909, "train_episodes": 1072, "train_events": 110, "train_intervals": 7972, "train_unknown_returns": 35, "validation_components": 533, "validation_episodes": 542, "validation_events": 20}, "design": "One first-absence landmark per vacancy spell, all raw instruments count as presence. First same-CIK return is competing, blank-CIK return unresolved, short follow-up censored. Full native-CIK/ticker components partitioned chronologically with maturity embargoes; future closure never enters features. Exact native uppercase1-5letter origins, known prior scope, reviewed-component exclusions.", "freeze_sha256": "d9ae6b2e502b81a10bebe86fd488b4a00d12a5c4dcc7dfbf40f65c8d2dcb95b0", "frozen_model_sha256": "0b906ce3aea40e82cdaa0394ad071b65ef85dae333b225d0bd116d9d278fdefe", "presentation": "Existing saved slides unchanged; new report includes a separate short English classroom explanation and scientific graph.", "raw_rosters": {"coverage": "2003Q4 to2026Q4, retrospectively maintained vendor records", "files": 96, "leading_empty": 3, "rows": 841142, "used_quarters": 93}, "source_scope": "Train1072CS; validation531CS/11ADRC;test1775CS/112ADRC. No ADRP/OS/REIT selected. ADR andREIT indicators constant in training; no learned effects claimed.", "test": {"AP_diff_component_95pct": [-0.0011704157849951925, 0.04762601132709955], "ML_AP": 0.03664786498829449, "ML_Brier": 0.0266573481327665, "ML_ROC_AUC": 0.5198017047604211, "length_Brier": 0.08505686365731725, "pooled_Brier": 0.032077042130906966, "post_result_always_zero_Brier": 0.026022304832713755, "top189_events": 7, "top189_other_outcomes": 182}, "training": "Unweighted multinomial LogisticRegression C1/lbfgs/seed0/train-only scaler; no validation selection, threshold search or refit. Portable parity max error0.", "validation": {"errors": 0, "failures": 0, "final_graph_visually_checked": true, "guarded_old_files_unchanged": 175, "independent_endpoint_checks": 3501, "independent_training_intervals": 7972, "label_mismatches": 0, "new_focused_tests": 19, "replay_no_fits_or_rescoring": true, "tests_passed": 590}}

Limitations: ["The endpoint is first observed vendor-CIK return, not unrelated economic-company reuse, exact exchange release, bankruptcy or security continuity. Direct switches without observed absence are outside scope.", "Retrospective vendor maintenance, missing historical fields, unknown publication clocks and holiday snapshot dates prevent a true investor-available backtest claim. Historical2016reservation rule change is context, not a complete current legal review.", "Weak ROC, AP uncertainty, many false priority alerts, historical-rule drift and the post-result zero-probability diagnostic prevent reliable operational prediction claims. The once-used final must not guide a revised model.", "CIK/ticker components guard this experiment, not every possible parent/family relation or all previous project inspection. Complete-case metrics may be biased by informative missing identity.", "Bankruptcy metadata has no explanatory texts/accounting features; no bankruptcy classifier was trained. Same-day labels, debtor coverage, author split overlap and reuse rights need explicit handling."]

Next step: Keep this final immutable. A separately registered extension needs primary action/publication/reservation signals or original pre-event10-K text/accounting variables, independently justified event coverage and untouched future groups. Do not infer bankruptcy from source absence or train on eventual-status labels.

Sources:

- <https://massive.com/docs/rest/stocks/tickers/all-tickers>
- <https://massive.com/knowledge-base/article/does-massive-have-a-downloadable-security-master>
- <https://www.sec.gov/files/rules/sro/nms/2016/34-77395.pdf>
- <https://doi.org/10.3102/10769986018002155>
- <https://cran.r-project.org/web/packages/survival/vignettes/compete.pdf>
- <https://doi.org/10.1086/209665>
- <https://github.com/henriarnoUG/ECL>
- <https://arxiv.org/html/2401.12652v1>

Artifacts: `src/ticker_afterlife/research_reassignment.py`, `scripts/evaluate_reassignment_pilot.py`, `scripts/report_reassignment_pilot.py`, `tests/test_reassignment_pilot.py`, `data/experiments/reassignment_pilot_v1/protocol.json`, `data/experiments/reassignment_pilot_v1/freeze.json`, `data/experiments/reassignment_pilot_v1/completed.json`, `data/experiments/reassignment_pilot_v1/summary.json`, `data/experiments/reassignment_pilot_prefit_superseded_20261115`, `data/validation/reassignment_pilot_tests.xml`, `data/validation/reassignment_pilot_independent_audit.json`, `docs/TICKER_REASSIGNMENT_ML_PILOT.md`, `docs/figures/reassignment_pilot_results.png`, `docs/BANKRUPTCY_ML_FEASIBILITY.md`, `presentation/session7/ml_extension_proposal.json`, `docs/OPEN_QUESTIONS.md`, `docs/IDEAS.md`, `docs/SOURCE_REVIEW.md`, `docs/STATUS.md`, `docs/RESULTS.md`

## R000193: How can a three-minute class presentation explain Ticker Afterlife through the story of a youngML researcher discovering stock-identity errors?

**implemented** · 2026-11-15 · Codex / session-seven narrative presentation · live

Action: Reworked the existing saved three-slide deck in place, retaining its slideIDs, conceptualbackground and palette. Distinguished FB/METAcontinuity from reusedS snapshots; verifiedprimaryMeta/OpenFIGI/CRSPclaims, current scope, two real APIlookups and saved lifecycleMLnumbers. Added a316word exact Englishspeech synchronized to speaker notes, a native lookup table and a native zero-based7/42eventchart. Rendered and visuallychecked allslides and verified exact notes/chartdata. No new fits or data ingestion.

Outcome: The deck now motivates dated issuer checks beforeML, explains the substantial work of reconciling scattered sources and conflicting dates, answers scope/update/sharing questions, and gives an honestly weak MLpilot. It presents a free documented public-source release as a goal, with current coverage incomplete and deployment pending. It does not claim onlypaid mappings exist, universal immutable companyIDs, completehistory, or measuredfinancialreturn improvements.

Evidence: {"all_slides_visually_reviewed": true, "artifact_ref": "artifact_external_8140decf-6dd8-4911-a649-0d045d7072a7", "chart_values": [7, 42], "data_model_changes": false, "historical_scope_count": 20508, "native_charts": 1, "native_tables": 1, "notes_exact": true, "page_id": "page_6461a7b826a88191b8abbe878bf3e9cc", "priority_count": 189, "priority_non_events": 182, "real_lookup_names": ["Sprint", "SentinelOne"], "slide_count": 3, "speech_words": [97, 108, 111], "state_version": 12, "target_seconds": [60, 60, 60]}

Limitations: ["The opening is hypothetical; a ticker rename does not itself create a price jump and some vendors already handle changes correctly.", "20508counts stored historicalissuerIDs, notverifiedindependentcompanies. Publication and historicalcoverage remainlimited.", "FreeOpenFIGIandSECtools exist. Current researchinputs include separatevendor terms, so a free public-source release cannotmean blanketredistribution ofeverycachedfile.", "CIKchanges caninclude reorganizations. The pilot found7of49events in189priorities, leaving182non-events, and isnotadopted.", "The user asks3minutes whilecourse specifies5minutes/3slides; core followsdirectrequest and optionalQ&Aremainsinnotes."]

Next step: Rehearse the316word Englishcore withopeningpause and thethree timinglandmarks. ExportPPTXthroughsaveddeckviewer. Keep thepublic-release goal and limitedMLresults explicit in class.

Sources:

- <https://investor.atmeta.com/investor-news/press-release-details/2022/Meta-Platforms-Inc.-to-Change-Ticker-Symbol-to-META-on-June-9/default.aspx>
- <https://www.nasdaqtrader.com/TraderNews.aspx?id=ECA2022-125>
- <https://www.openfigi.com/api/overview>
- <https://www.openfigi.com/about/overview>
- <https://indexes.morningstar.com/research-data-products/permno>

Artifacts: `presentation/session7/delivery_manifest_v3.json`, `presentation/session7/revision3_narrative.json`, `presentation/session7/Speech_EN_3min_v3.txt`, `presentation/session7/narrative_fact_check_20261115.json`

## R000194: Which native or derived issuer labels and candidate catalogues can support a publisher-heldout contextual issuer-assignment ML exercise without hidden Massive contamination?

**verified** · 2026-11-15 · Codex / independent contextual source-genealogy and methods audit · live

Action: Read source collectors, parsers, compilers and enrichment paths; audited SEC catalogue genealogy; checked a deterministic sample directly against the original local SEC bulk ZIP; reviewed primary temporal linkage, unseen-entity evaluation and human-review papers. No candidate cohorts, fits, predictions or old-source modifications.

Outcome: SEC issuer and former-name tables have a SEC-native bulk writer with no Massive lookup or target-CIK selection. All16profile and16former-name CIK samples (25distinctCIKs) match their native ZIP fields exactly. Item5 ticker association, EDGAR-FTS owner assignment and populated CMU CIKs remain derived or heuristic and cannot be treated as independent gold. Fixed known-catalogue retrieval with unseen target families is defensible with all-query recall and explicit train/validation candidate-endpoint guards.

Evidence: {"audit": "data/validation/contextual_source_genealogy_audit_20261115.json", "cohorts_created": 0, "former_name_rows": 30534, "issuer_rows": 66948, "model_fits": 0, "raw_former_name_CIKs": 16, "raw_former_name_mismatch_CIKs": 0, "raw_profile_CIKs": 16, "raw_profile_mismatch_CIKs": 0, "raw_sample_distinct_CIKs": 25, "source_mutations": 0}

Limitations: ["No model fit, candidate cohort, scoring or metric claims in this audit.", "No cikaliases_ source was found in searched repository paths or bounded market_data/edgar filename search; unknown alias files cannot be certified.", "Known SEC name catalogue metadata is available retrospectively; no historical-availability claim.", "Ultimate-parent family grouping may remain incomplete and must be described.", "Bounded sample verifies selected native cache fields only, not every SEC row.", "SEC current tickers are undated; native former-name dates do not establish trading lifetime.", "Source agreement is not independent legal/security truth; current risk flags cannot serve as error labels.", "No performance, novelty or real-world error-detection success is established by this methods audit."]

Next step: Integrator may append this contribution. Register retrieval, target-family splits, candidate-endpoint filtering, baselines and review budget before fitting; preserve misses and unknown adjudications.

Sources:

- <https://www.vldb.org/pvldb/vol4/p956-li.pdf>
- <https://www.openproceedings.org/2024/conf/edbt/paper-14.pdf>
- <https://pages.cs.wisc.edu/~anhai/papers/corleone-sigmod14.pdf>
- <https://arxiv.org/abs/2003.13114>
- <https://aclanthology.org/2021.econlp-1.2/>
- <https://www.sec.gov/search-filings/edgar-application-programming-interfaces>
- <https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data>

Artifacts: `data/validation/contextual_source_genealogy_audit_20261115.json`

## R000195: Can independently sourced candidate histories support a fresh contextual issuer-assignment benchmark with the whole Massive publisher withheld?

**verified** · 2026-11-15 · Codex / contextual feasibility helper · live

Action: Audited native source genesis, quarantine policy, raw observation clocks and previous-study component/alias exclusions. Added a reusable score-blind helper, reconstructed prior reassignment components, counted mechanically capped real queries and independent exact-ticker candidate coverage. No new model or scoring was performed.

Outcome: The strict aggregate pool has 1,527 queries, 38,722 fresh SEC registry CIKs and 53,033 current/former name rows. Native SEC/10-K exact-ticker history contains 6,081 fresh ticker-CIK pairs, but supplies the correct CIK for only 241 queries and no candidates for 1,210. A separately registered independent registry-name retrieval stage is necessary. Quarantined archived SEC mappings and name-inferred identifier sources are excluded.

Evidence: {"by_era": {"2003-2009": {"CIKs_with_competing_exact_candidates": 6, "correct_CIK_in_exact_candidates": 35, "no_exact_ticker_candidates": 171, "queries": 218, "target_CIKs": 218, "two_or_more_exact_candidates": 6}, "2010-2016": {"CIKs_with_competing_exact_candidates": 8, "correct_CIK_in_exact_candidates": 36, "no_exact_ticker_candidates": 236, "queries": 291, "target_CIKs": 291, "two_or_more_exact_candidates": 8}, "2017-2021": {"CIKs_with_competing_exact_candidates": 7, "correct_CIK_in_exact_candidates": 96, "no_exact_ticker_candidates": 450, "queries": 575, "target_CIKs": 575, "two_or_more_exact_candidates": 7}, "2022-2026": {"CIKs_with_competing_exact_candidates": 4, "correct_CIK_in_exact_candidates": 74, "no_exact_ticker_candidates": 353, "queries": 443, "target_CIKs": 443, "two_or_more_exact_candidates": 4}}, "catalog": {"by_source": {"sec_daily": 2357, "tenk_item5": 12547}, "fresh_native_claims": 14904, "fresh_registry_CIKs": 38722, "fresh_registry_name_rows": 53033, "fresh_ticker_CIK_pairs": 6081}, "date_point_validation": {"SEC_metadata_groups_checked": 12467, "actual_SEC_points_preserved": true, "passed": true, "tenk_fake_exact_points": 0, "tenk_soft_year_claims_checked": 39313}, "exclusions": {"blocked_CIKs": 28399, "blocked_alias_keys": 118339, "closure_iterations": 2, "prior_component_ids": 18801, "reassignment": {"displayed_CIKs": 3484, "included": true, "reviewed_component_CIKs": 37, "reviewed_components": 11, "saved_component_hashes_reproduced": true, "selected_components": 3192, "whole_component_CIKs": 5053}, "reviewed_tickers": ["CBAT", "DMRC", "GOOG", "GOOGL", "GORO", "HTZ", "HTZGQ", "NVRI", "REAX", "S", "UROY", "XOM", "XPRO"], "scope": "Known cached CIK/alias-family closure, not a complete ultimate-parent map"}, "experiment_frozen": false, "new_models_fitted": 0, "new_predictions": 0, "new_query_cohorts_saved": 0, "query_aggregates": {"CIKs_with_competing_exact_candidates": 14, "correct_CIK_in_exact_candidates": 241, "no_exact_ticker_candidates": 1210, "queries": 1527, "target_CIKs": 837, "two_or_more_exact_candidates": 25}}

Limitations: ["Exact ticker candidate coverage is weak; name-based registry retrieval is proposed but not scored here.", "SEC registry current/former names are retrospective maintained aliases, not contemporaneous stock or publication proof.", "10-K report-year clocks are soft and document ticker extraction can be wrong; own-filer CIK does not prove every mention describes its equity.", "SEC snapshot envelopes are observations, not continuous ownership intervals.", "Complete parent-family exclusions are not established; Massive is wholly absent from candidate identities and aliases.", "Native historical vendor fields are retrospectively maintained, not established contemporaneously published records.", "Massive is used for query observations and conservative exclusion-only closure, never candidate names/identity/date claims.", "Registry candidates are source-reported filers, not necessarily independently verified listed stock companies."]

Next step: Integrator should freeze one fresh candidate-generation/scoring protocol before fitting, preserve missing-candidate cases in all-query metrics, use actual SEC date points and report-year uncertainty, and keep all earlier final evaluations immutable.

Artifacts: `scripts/audit_contextual_feasibility.py`, `data/validation/contextual_feasibility_20261115.json`

## R000196: Does the contextual issuer pilot preserve its pre-fit cache correction, source-independent candidates, unseen target-family partitions and native evidence features without label leakage?

**verified** · 2026-11-15 · Codex / independent contextual pilot integrity and anti-leak audit · live

Action: Independently checked all frozen source/code/artifact/preservation hashes; compared the superseded and corrected preparations; reconstructed native alias plus known-family component hashes and every target split/purge; checked every pair label and observation-count feature. Verified20deterministic pairs, their fuzzy candidate rosters,25claim records with436native observations and20actual query rows. No current model or score artifacts parsed, fits or predictions.

Outcome: Audit passes. Exactly77values of the declared count feature changed; allotherfeatures, pairmetadata and sixcopiedfiles remainidentical. All7748labels,38743CIKcomponents and allreserved/finalsplit assignments match, withzero held-out target-family candidates in train or test-family candidates in validation. Whole-query purges are26train and6validation; all293testqueries remain. All20sampled pairchecks,25native claimrecords/436observations and20native queryrows pass.

Evidence: {"CIKcomponents_checked": 38743, "audit": "data/validation/contextual_pilot_independent_audit_20261115.json", "audit_attempt_correction": "Initial audit attempt stopped before saving because of an inefficient repeated sample-conversion/component hashing loop. Optimized audit rerun uses the identical predetermined sample and checks; experiment untouched.", "auditor_fits": 0, "auditor_predictions": 0, "bounded_pair_checks": 20, "changed_count_values": 77, "current_model_score_files_parsed": false, "freeze_sha256": "6f8a7030bd49a151d2bf54c1aa7b3e3da189d4ff9de6cf5a7dda05ea539fd297", "label_or_group_mismatches": 0, "native_claim_records": 25, "native_observations": 436, "native_queries": 20, "old_freeze_sha256": "778892e1ce5a2ff57222b95d5c2977b0e97de2c5f5d5ef6bbea8dec6e33d127f", "pair_labels_checked": 7748, "partition_or_purge_mismatches": 0, "train_heldout_candidates": 0, "validation_test_candidates": 0}

Limitations: ["Publisher-CIK agreement is not independently adjudicated legal/security identity.", "20pair sample, not full fuzzy retrieval or raw-query reconstruction.", "All candidate labels, partition purges and corrected observation features were checked.", "Known-family grouping is incomplete ultimate-parent independence; familiar distractors remain allowed.", "Report-year ticker claims are regex-derived associations, not exact effective dates.", "Audit hashes old model/score files only to check preservation; no numeric outputs parsed.", "This audit validates construction and sampled source parity, not predictive performance or legal identity."]

Next step: Integrator may append this contribution and cite the audit. Keep final scores immutable, describe publisher-CIK agreement and retrieval misses honestly, and require primary adjudication before legal-error or operational adoption claims.

Sources:

- <https://www.sec.gov/search-filings/edgar-application-programming-interfaces>
- <https://aclanthology.org/2021.econlp-1.2/>

Artifacts: `data/validation/contextual_pilot_independent_audit_20261115.json`, `data/experiments/contextual_issuer_pilot_v1/freeze.json`, `data/experiments/contextual_issuer_pilot_v1/prefit_cache_correction.json`, `data/experiments/contextual_issuer_prefit_superseded_20261115/executed_code`

## R000197: Can the earlier contextual issuer-ranking idea improve historical financial-CSV checks compared with deterministic matching?

**implemented** · 2026-11-15 · Codex / contextual issuer assignment and review experiment · live

Action: Implemented a separate registered publisher-heldout candidate-ranking and review pilot. Rebuilt candidates only from fresh independent SEC aliases/observations and soft report-year mentions; Massive supplied actual query fields and withheld native-CIK labels. Excluded earlier evaluated families and all consumed reuse components. Preserved a score-blind preparation, corrected one observation-count feature before fitting, then fitted one query-weighted logistic model, selected a finite comparator/policy on DEV and scored the final once. Added an artifact-verified CSV helper, saved-score reports/graphs, independent construction/source audits and a full test run.

Outcome: The practical task is implemented with a modest gain: ML matches the heldout source CIK on238/293rows versus233/293 for the registered five-weight fuzzy-rule comparator. All55remaining ML disagreements have no reference CIK among candidates. Both fixed20-case audit queues flag20source disagreements, so there is no measured audit-yield advantage over that rule. The empirical policy marks37rows source-supported with0reference disagreements and256REVIEW. This is a source-association research prototype, not legal/security truth, calibrated identity probability, financial gain or a production replacement.

Evidence: {"catalogue": {"Massive_features_or_candidate_history": false, "alias_rows_before_duplicate_normalization": 53033, "families_map_CIKs": 38743, "fresh_SEC_CIKs": 38722, "quarantined_archive_excluded": true}, "checks": {"CLI_probe": "One synthetic, non-benchmark input runs through the real frozen model/catalogue helper and receives REVIEW. No real final row is rescored.", "actual_query_rows_checked": 20, "errors": 0, "failures": 0, "full_tests_passed": 607, "graph_visually_reviewed": true, "guarded_prior_files_unchanged": 212, "independent_group_assignments": 38743, "independent_pair_labels": 7748, "native_observations_checked": 436, "new_focused_and_CSV_tests": 17, "replay_fits": 0, "replay_new_model_scores": 0, "sample_retrieval_feature_pairs": 20, "source_bulk_parity_CIKs": 25}, "cohort": {"DEV_groups": 161, "DEV_queries": 291, "all_candidate_pairs_including_purges": 7748, "test_groups": 166, "test_queries": 293, "test_target_CIKs": 167, "train_candidate_pairs": 4629, "train_queries": 911, "train_target_groups": 496, "whole_DEV_queries_purged": 6, "whole_train_queries_purged": 26}, "final": {"context_rule": {"MRR": 0.8004550625711035, "accepted_source_agreement": null, "accepted_source_disagreements": 0, "all_queries": 293, "auto_accept": 0, "auto_accept_coverage": 0.0, "candidate_coverage": 0.8122866894197952, "conditional_top1_if_reference_available": 0.9789915966386554, "correct": 233, "random_review_expected_mismatches_at20": 4.09556313993174, "review": 293, "reviewed_assigned_budget": 20, "source_mismatch_recall_at20": 0.3333333333333333, "source_mismatches_in_top20_assigned_reviews": 20, "target_groups": 166, "top1_source_agreement": 0.7952218430034129, "top3_source_agreement": 0.8054607508532423, "unassigned": 0, "wrong_assignments": 60}, "contextual_ML": {"MRR": 0.8122866894197952, "accepted_source_agreement": 1.0, "accepted_source_disagreements": 0, "all_queries": 293, "auto_accept": 37, "auto_accept_coverage": 0.12627986348122866, "candidate_coverage": 0.8122866894197952, "conditional_top1_if_reference_available": 1.0, "correct": 238, "random_review_expected_mismatches_at20": 3.7542662116040955, "review": 256, "reviewed_assigned_budget": 20, "source_mismatch_recall_at20": 0.36363636363636365, "source_mismatches_in_top20_assigned_reviews": 20, "target_groups": 166, "top1_source_agreement": 0.8122866894197952, "top3_source_agreement": 0.8122866894197952, "unassigned": 0, "wrong_assignments": 55}, "name_rule": {"MRR": 0.8004550625711035, "accepted_source_agreement": null, "accepted_source_disagreements": 0, "all_queries": 293, "auto_accept": 0, "auto_accept_coverage": 0.0, "candidate_coverage": 0.8122866894197952, "conditional_top1_if_reference_available": 0.9789915966386554, "correct": 233, "random_review_expected_mismatches_at20": 4.09556313993174, "review": 293, "reviewed_assigned_budget": 20, "source_mismatch_recall_at20": 0.3333333333333333, "source_mismatches_in_top20_assigned_reviews": 20, "target_groups": 166, "top1_source_agreement": 0.7952218430034129, "top3_source_agreement": 0.8054607508532423, "unassigned": 0, "wrong_assignments": 60}}, "model": {"features": "38stateless lexical plus10context descriptors, no issuer/ticker IDs or old scores", "final_batches": 1, "fit_calls": 1, "frozen_comparator_time_weight": 0.0, "learner": "One train-only scaled LogisticRegression C1/lbfgs/seed0, query-balanced candidate weights", "model_sha256": "068867629ce436ab7e169ce757ce8993ae0de6790191b4913eaa2f76b7d98409"}, "paired_difference": {"descriptive95pct": [0.003458784366318613, 0.03304344661960556], "point": 0.017064846416382253, "resamples": 500}, "post_result_diagnostics": "Five improved proposals and0reverse changes. Partial-name/tie cases expose limits of registered WRatio baseline; no proof ML or dates are necessary. NXJ fund in vendor-CS cohort retained;2015SEC report corroborates fund/CIK but does not validate entire cohort. No filter, label, score or model changes followed final inspection.", "prefit_correction": {"cause": "Independent code review found grouped-record count should count actual snapshot points. First preparation artifacts completed; its process was stopped during cleanup to apply the review fixes. Archived artifacts/executed code and verified cache correction preserve the attempt.", "changed_feature": "log_ticker_observations", "changed_pair_values": 77, "old_preparation": "data/experiments/contextual_issuer_prefit_superseded_20261115", "other_features_labels_candidates_splits_unchanged": true, "real_fits_before_correction": 0}, "review_semantics": "Fixed20-case assignment audit spans all assigned cases, distinct from routed REVIEW. Name-only registry hypotheses always REVIEW. Source-supported means empirical source agreement, not safe/security verified.", "sampling": {"eras": ["2003-2009", "2010-2016", "2017-2021", "2022-2026"], "exact_ticker_only_reference_coverage": 241, "one_SHA_selected_actual_row_per_CIK_era": true, "real_queries_before_whole_query_purges": 1527}, "slides": "Existing saved three-slide presentation is unchanged during this model test."}

Limitations: ["Agreement with a native vendor CIK is not independently adjudicated legal/security identity. Vendor and SEC may share upstream information; publisher separation is not independent truth.", "Candidate catalogue is restricted to fresh SEC alias families; registry entries need not be listed stocks. Vendor-CS/ADRC query filters do not certify operating-company scope. NXJ is an observed fund case.", "55reference candidates are missing. Conditional100% agreement must not replace81.23% all-query agreement. Both audit queues already achieve20/20, so the measured ML improvement is five proposals, not a better audit yield.", "The comparator is best of five registered fuzzy/time weights, not every deterministic matcher. Exact-normalized/full-string rules and date/name ablations were not tested prospectively. The final cannot now select them.", "The retrospective catalogue uses2026available metadata. Source date points/report-year intervals are not exact listing lifetimes or investor-time availability. Unseen target-family protection is not exhaustive all-distractor or ultimate-parent independence.", "Zero source disagreements among37supported rows does not establish zero future/legal error. No operational promotion, financial backtest uplift or comparison of assignment accuracy to reuse-forecast AUC is claimed."]

Next step: Prefer this practical source-assignment exercise for explaining the database utility. Keep the consumed final immutable. New primary-adjudicated labels, better historical candidate evidence, stronger registered lexical comparators and ablations require newly reserved data before further model selection or legal/security-error claims.

Sources:

- <https://www.vldb.org/pvldb/vol4/p956-li.pdf>
- <https://arxiv.org/abs/2411.02695>
- <https://www.openproceedings.org/2024/conf/edbt/paper-14.pdf>
- <https://arxiv.org/abs/2003.13114>
- <https://www.sec.gov/Archives/edgar/data/1087786/000089180415000434/nxj.htm>
- <https://www.sec.gov/Archives/edgar/data/1087786/0000891804-15-000434-index.htm>

Artifacts: `src/ticker_afterlife/research_contextual.py`, `scripts/audit_contextual_feasibility.py`, `scripts/evaluate_contextual_pilot.py`, `scripts/repair_contextual_prefit.py`, `scripts/audit_company_links.py`, `scripts/report_contextual_pilot.py`, `tests/test_contextual_pilot.py`, `tests/test_contextual_csv.py`, `data/experiments/contextual_issuer_pilot_v1/protocol.json`, `data/experiments/contextual_issuer_pilot_v1/freeze.json`, `data/experiments/contextual_issuer_pilot_v1/decision.json`, `data/experiments/contextual_issuer_pilot_v1/summary.json`, `data/experiments/contextual_issuer_pilot_v1/completed.json`, `data/experiments/contextual_issuer_pilot_v1/annotated_financial_rows.csv`, `data/experiments/contextual_issuer_pilot_v1/assignment_audit_top20.csv`, `data/validation/contextual_source_genealogy_audit_20261115.json`, `data/validation/contextual_pilot_independent_audit_20261115.json`, `data/validation/contextual_pilot_tests.xml`, `data/validation/contextual_environment_20261115.json`, `docs/CONTEXTUAL_ISSUER_ML_PILOT.md`, `docs/figures/contextual_issuer_pilot_results.png`, `docs/OPEN_QUESTIONS.md`, `docs/IDEAS.md`, `docs/SOURCE_REVIEW.md`, `docs/STATUS.md`, `docs/RESULTS.md`, `presentation/session7/ml_extension_proposal.json`

## R000198: Is Ticker Afterlife genuinely interesting and new, or do equivalent core capabilities already exist?

**verified** · 2026-11-15 · Codex / honest novelty and positioning review · live

Action: Compared current project claims and frozen ML findings with primary provider documentation and existing linking literature. Checked historical functionality, free access versus local download/platform use, and limits of the measured contribution. No models, data inputs or slides changed.

Outcome: The core idea is established. QuantConnect is an important previously omitted example of historical symbol-change/delisting infrastructure with free cloud access; free access alone cannot establish novelty. CRSP, OpenFIGI, Massive and public reference projects cover overlapping needs. Ticker Afterlife is defensible as an applied class implementation and evidence-backed audit study; scientific novelty, complete coverage, freely redistributable full data, legal accuracy and superiority over existing platforms remain unproven.

Evidence: {"additional_lead": "SymbologyData homepage advertises related features; ownership, real coverage and accessible dataset were not established, so it is not an audited independent comparator.", "class_context": "User supplied professor approval and a request for a small ML exercise, not a new algorithm.", "local_ML_limit": "238versus233source agreements on293rows; both fixed20-case queues find20source disagreements;55reference candidates absent. No date-feature ablation or prospective stronger normalized-name comparator.", "primary_provider_pages_verified": ["QuantConnect US Equity Security Master product and documentation", "CRSP current permanent-ID provider page", "OpenFIGI API overview", "Massive All Tickers", "Adanos Free Ticker Database README"]}

Limitations: ["Bounded prior-art search is not proof that no identical implementation exists.", "Provider feature descriptions were checked; no dataset was purchased or empirically benchmarked against this project.", "Free cloud availability does not imply open redistribution, free local downloads or free underlying prices.", "Interest for a class is a reasoned assessment, not a scientific novelty determination or grade guarantee."]

Next step: Present the project as an independently implemented, evidence-transparent historical-link audit. State existing alternatives and the modest ML result. Demonstrate primary-verified before/after cases and measure a concrete advantage on new data before asserting novelty or platform superiority.

Sources:

- <https://www.quantconnect.com/data/quantconnect-us-equity-security-master>
- <https://www.quantconnect.com/docs/v2/writing-algorithms/datasets/quantconnect/us-equity-security-master>
- <https://indexes.morningstar.com/research-data-products/permno>
- <https://www.openfigi.com/api/overview>
- <https://massive.com/docs/rest/stocks/tickers/all-tickers>
- <https://github.com/adanos-software/free-ticker-database>
- <https://www.vldb.org/pvldb/vol4/p956-li.pdf>
- <https://arxiv.org/abs/2411.02695>

Artifacts: `docs/SOURCE_REVIEW.md`, `docs/OPEN_QUESTIONS.md`, `docs/IDEAS.md`

## R000199: Which complete public Adanos reference tables are actually available, and do they provide historical identities rather than only current aliases?

**verified** · 2026-11-15 · Codex / Adanos external-reference collection · live

Action: Pinned a public GitHub commit and downloaded a bounded complete-table subset, schemas, licensing/quality records and relevant generator code. Verified all payloads against immutable Git blob SHA1 and SHA256, parsed every selected CSV, audited geography/identifiers/date clocks and compared exact current reported CIK associations read-only.

Outcome: Collected71 files/196868676bytes, including28 complete CSV tables. Core63611, compatibility65708, full venue97757, aliases129143/corealiases126002. Canonical lifecycle infrastructure exists, but collected event/status evidence is2026 observation history: legacy events have0effective dates and all91710canonical event dates equal observation timestamps. Seven closed canonical listing lifecycles are present. Source-specific licensing and failing upstream stable/complete/trust profiles prevent blanket completeness/redistribution claims. Reserved as external holdout; no ingestion or ML use.

Evidence: {"CSV_audit": {"aggregate_rows_across_overlapping_tables": 1724871, "all_consistent_row_width": true, "complete_tables": 28}, "all_downloads_HTTP200": true, "all_git_blobs_verified": true, "canonical_rows_written": 0, "commit": "1865e9405069262e72a23f9c37b830470c51973f", "commit_utc": "2026-11-14T18:53:03Z", "date_audit": {"data/canonical_v4/identifier_assertions.csv": {"adjudication_status": {"accepted": 123734, "provisional": 38196, "quarantined_identity_conflict": 6803}, "rows": 168733, "scheme": {"CIK": 7885, "FIGI": 64867, "ISIN": 73992, "LEI": 17613, "WKN": 4376}, "valid_from": {"max": "2026-11-14T13:34:12Z", "min": "2026-04-02T07:11:51Z", "nonblank": 168733, "year_counts": {"2026": 168733}}, "valid_to": {"max": null, "min": null, "nonblank": 0, "year_counts": {}}}, "data/canonical_v4/instruments.csv": {"rows": 75329, "status": {"active": 75322, "historical": 7}, "valid_from": {"max": "2026-11-14T13:34:12Z", "min": "2026-04-02T07:11:51Z", "nonblank": 75329, "year_counts": {"2026": 75329}}, "valid_to": {"max": "2026-10-19T14:58:37Z", "min": "2026-09-08T09:30:19Z", "nonblank": 7, "year_counts": {"2026": 7}}}, "data/canonical_v4/listing_events.csv": {"effective_at": {"max": "2026-11-14T13:34:12Z", "min": "2026-04-04T13:59:38Z", "nonblank": 91710, "year_counts": {"2026": 91710}}, "effective_equals_observed_rows": 91710, "event_type": {"country_changed": 3563, "delisted": 7, "identifier_changed": 2547, "identifier_removed": 437, "listed": 49094, "not_observed": 5084, "reclassified": 55, "renamed": 8830, "taxonomy_changed": 22093}, "evidence_status": {"observed_unverified": 66664, "official": 284, "reviewed": 24279, "verified": 483}, "observed_at": {"max": "2026-11-14T13:34:12Z", "min": "2026-04-04T13:59:38Z", "nonblank": 91710, "year_counts": {"2026": 91710}}, "rows": 91710}, "data/canonical_v4/listings.csv": {"rows": 97764, "status": {"active": 97757, "delisted": 7}, "valid_from": {"max": "2026-11-14T13:34:12Z", "min": "2026-04-02T07:11:51Z", "nonblank": 97764, "year_counts": {"2026": 97764}}, "valid_to": {"max": "2026-10-19T14:58:37Z", "min": "2026-09-08T09:30:19Z", "nonblank": 7, "year_counts": {"2026": 7}}}, "data/history/listing_events.csv": {"effective_at": {"max": null, "min": null, "nonblank": 0, "year_counts": {}}, "effective_equals_observed_rows": 0, "event_type": {"country_changed": 3591, "delisted": 7, "identifier_changed": 2567, "identifier_removed": 444, "listed": 49917, "not_observed": 11417, "reclassified": 55, "renamed": 8964, "symbol_changed": 1, "taxonomy_changed": 22125}, "evidence_status": {"": 34754, "observed_unverified": 39230, "official": 289, "reviewed": 24330, "verified": 485}, "observed_at": {"max": "2026-11-14T18:28:56Z", "min": "2026-04-04T13:59:38Z", "nonblank": 99088, "year_counts": {"2026": 99088}}, "rows": 99088}, "data/history/listing_status_history.csv": {"effective_at": {"max": null, "min": null, "nonblank": 0, "year_counts": {}}, "evidence_status": {"observed_unverified": 114115, "official": 37}, "first_observed_at": {"max": "2026-11-14T13:34:12Z", "min": "2026-04-02T07:11:51Z", "nonblank": 114152, "year_counts": {"2026": 114152}}, "last_observed_at": {"max": "2026-11-14T13:34:12Z", "min": "2026-04-05T11:19:08Z", "nonblank": 114152, "year_counts": {"2026": 114152}}, "rows": 114152, "status": {"active": 114115, "delisted": 37}}}, "downloaded_bytes": 196868676, "files_downloaded": 71, "licensing": {"independent_legal_adjudication": false, "repository_license": "MIT", "repository_license_file": "snapshot/LICENSE", "scope": "Repository code/original material; upstream data rights remain source-specific, not blanket MIT", "source_policy_file": "snapshot/docs/SOURCE_LICENSING.md", "source_status_counts_declared_by_upstream": {"review_required": 128, "verified_open": 1, "verified_restricted": 9}}, "local_exact_CIK_comparison": {"Adanos_eligible_rows": 5431, "counts": {"no_local_active_association": 286, "same_reported_CIK": 5145}, "local_active_in_scope_rows_with_CIK": 5607, "local_input": "data/release/identity.parquet", "local_input_sha256": "95419a6eddf23574dcdfc7f005878c21041e828c3e276189531b9528f672ee11", "local_input_unchanged": true, "meaning": "Shared-publisher descriptive overlap, not independent legal/security accuracy"}, "new_model_fits": 0, "table_rows": {"data/aliases.csv": 129143, "data/canonical_v4/coverage_contracts.csv": 136, "data/canonical_v4/identifier_assertions.csv": 168733, "data/canonical_v4/instruments.csv": 75329, "data/canonical_v4/issuers.csv": 75329, "data/canonical_v4/listing_events.csv": 91710, "data/canonical_v4/listings.csv": 97764, "data/canonical_v4/sources.csv": 147, "data/canonical_v4/venues.csv": 87, "data/core_aliases.csv": 126002, "data/core_listings.csv": 63611, "data/coverage_expansion_listings.csv": 19650, "data/cross_listings.csv": 43013, "data/history/daily_listing_summary.csv": 87, "data/history/latest_snapshot.csv": 97757, "data/history/listing_events.csv": 99088, "data/history/listing_status_history.csv": 114152, "data/identifiers.csv": 65708, "data/identifiers_extended.csv": 97757, "data/instrument_scopes.csv": 97757, "data/listing_index.csv": 97757, "data/listings.csv": 97757, "data/masterfiles/commercial_source_options.csv": 6, "data/masterfiles/exchange_scope_decisions.csv": 38, "data/masterfiles/financialdata_isin_supplemental_listings.csv": 557, "data/masterfiles/symbol_mapping_overrides.csv": 0, "data/masterfiles/venue_mic_mapping.csv": 88, "data/tickers.csv": 65708}, "upstream_code_executed": false}

Limitations: ["This is a bounded197MBsubset, not all1070repository files;241uncollected CSV tables are inventoried.", "Current venue/symbol keys and natural-language aliases are not permanent or historically dated issuer identities.", "Observation timestamps substituted into canonical effective/validity fields do not establish actual exchange/legal dates.", "MIT for repository code/original material does not override upstream source rights; source-license statuses were recorded, not independently legally adjudicated.", "Current reported-CIK overlap shares SEC source lineage and is not independent accuracy or coverage ground truth.", "Issuer IDs are conservative instrument-scoped placeholders; source rows and overlapping tables are not independent companies."]

Next step: Integrator should append this contribution and link the reserved subset in the alternatives index. Keep source-specific terms and date-clock distinctions explicit; register any future comparator experiment separately and obtain independently checked historical cases before accuracy or novelty claims.

Sources:

- <https://github.com/adanos-software/free-ticker-database/tree/1865e9405069262e72a23f9c37b830470c51973f>
- <https://raw.githubusercontent.com/adanos-software/free-ticker-database/1865e9405069262e72a23f9c37b830470c51973f/docs/CANONICAL_V4.md>
- <https://raw.githubusercontent.com/adanos-software/free-ticker-database/1865e9405069262e72a23f9c37b830470c51973f/docs/SOURCE_LICENSING.md>

Artifacts: `data/holdouts/external_security_masters/2026-11-15/adanos/collection_manifest.json`, `data/holdouts/external_security_masters/2026-11-15/adanos/report.md`, `data/holdouts/external_security_masters/2026-11-15/adanos/audit_summary.json`

## R000200: Which QuantConnect historical symbology resources can actually be obtained publicly without purchase or an account?

**verified** · 2026-11-15 · Codex / public QuantConnect collection · live

Action: Pinned the official LEAN repository commit, downloaded every public US-equity map/factor sample CSV plus primary documentation, license, inventories and native readers; checked date/field semantics and Git blob/checksum integrity. Saved an external holdout manifest and report without ingestion or model work.

Outcome: Obtained 26 map files / 66 rows / 33 distinct mapped-symbol strings and 22 factor files / 897 rows, totaling 25,606 CSV bytes. This is a small older sample fixture, not the advertised 27,500-equity production master. Free cloud access and separately priced local internal-use access are documented; no account, login, purchase or production dataset download occurred.

Evidence: {"CIK_or_issuer_fields": false, "CSV_bytes": 25606, "ML_fits": 0, "all_stdlib_raw_payload_hashes_match": true, "canonical_mutations": 0, "central_journal_appended": false, "commit": "82d26047e95a89b53c9cbe02b67efaa3c4455ed9", "commit_author_date": "2026-11-13T21:23:58Z", "distinct_mapped_symbols": 33, "factor_files": 22, "factor_rows": 897, "factor_sentinel_rows": 22, "failed_attempt": "Data/README.md returned 404; actual Data/readme.md was then downloaded, with the first failed response retained.", "git_blob_mismatches": 0, "latest_non_sentinel_factor_date": "2021-03-24", "latest_non_sentinel_map_date": "2021-01-20", "license": "Repository root Apache-2.0 retained; CSVs have no individual notice; separately licensed production access is not covered by this collection.", "malformed_dates": 0, "map_files": 26, "map_rows": 66, "map_sentinel_rows": 18, "missing_exchange_map_rows": 6, "new_scores": 0, "nonfinite_factor_cells": 0, "provider_advertised_cloud_access": "Free", "provider_advertised_on_premise_access": "USD 600/year for internal use, observed 2026-11-15", "successful_raw_payloads_rechecked_with_stdlib_TLS": 56, "transport": "Initial concurrent requests-library acquisitions emitted TLS warnings even with verify=True requested. Every successful raw repository payload was independently re-fetched via stdlib urllib and ssl.create_default_context requiring certificates and hostname checks; all hashes matched. Official HTML pages were also reacquired through this path. Both initial and verification receipts remain in the manifest."}

Limitations: ["Only the two public sample directories were collected. The full advertised master and underlying prices were not downloaded.", "Sample end dates are stale and 20501231 is a sentinel; file dates do not prove legal event or publication clocks.", "33 symbol strings and 26 filename series do not mean 33 independent companies. The files lack native issuer identifiers.", "A repository license and public cloud availability do not establish open redistribution of the separately offered production dataset.", "This external resource is preserved outside training and ingestion and is not a fresh untouched model evaluation set."]

Next step: Integrator can append this contribution and inventory these samples alongside other external sources. Use only a separately authorized, newly reserved protocol for any future source comparison; keep full-product access distinct from public fixtures.

Sources:

- <https://www.quantconnect.com/data/quantconnect-us-equity-security-master>
- <https://www.quantconnect.com/docs/v2/writing-algorithms/datasets/quantconnect/us-equity-security-master>
- <https://github.com/QuantConnect/Lean/tree/82d26047e95a89b53c9cbe02b67efaa3c4455ed9/Data/equity/usa/map_files>
- <https://github.com/QuantConnect/Lean/tree/82d26047e95a89b53c9cbe02b67efaa3c4455ed9/Data/equity/usa/factor_files>
- <https://github.com/QuantConnect/Lean/blob/82d26047e95a89b53c9cbe02b67efaa3c4455ed9/LICENSE>

Artifacts: `data/holdouts/external_security_masters/2026-11-15/quantconnect/collection_manifest.json`, `data/holdouts/external_security_masters/2026-11-15/quantconnect/audit.json`, `data/holdouts/external_security_masters/2026-11-15/quantconnect/report.md`, `data/holdouts/external_security_masters/2026-11-15/quantconnect/data/map_files`, `data/holdouts/external_security_masters/2026-11-15/quantconnect/data/factor_files`

## R000201: Which additional security-master comparators actually provide public downloadable data or only documentation/demos, and what are their access, provenance and reuse limits?

**verified** · 2026-11-15 · Codex / public external-master access and provenance collection · live

Action: Browsed official SymbologyData, CRSP/Morningstar, WRDS and New York Fed pages; saved bounded public responses and five small local HTML extracts with URL/UTC/status/byte/SHA manifests; parsed row counts and checked every saved payload hash. No accounts/login/purchases, canonical ingestion, fits or evaluations. Then independently re-fetched four requested source files using standard-library urllib with explicit certificate/hostname verification, retaining the original warning record and comparing byte hashes/content parity.

Outcome: Collected21payload/extract files (4099111bytes): NYFed native1495dated RSSD-PERMCO links and correction/method docs; actual WRDS CRSP demo24rows/2securities rather than advertised48/4; SymbologyData oneissuer with4intervals/4securities/7events; official CRSP guides/product documentation. FullCRSPsamples remain request/licence based; WRDS terms redirect to login; SymbologyData operator/licence/bulkAPI not established from bounded public pages. No source is treated as independent ground truth. AllfourverifiedHTTPSre-fetches succeeded: three originals match exactly; WRDS has identical24rowdata/visibletext despite a different fullHTML hash; its verifiedHTML is preserved separately and the cause of allHTML differences is not established.

Evidence: {"NYFed_PERMCOs": 1450, "NYFed_RSSD_IDs": 1492, "NYFed_date_format": "YYYYMMDD", "NYFed_date_parse_failures": 0, "NYFed_end_date_corrections_in_2026_notice": 49, "NYFed_links": 1495, "NYFed_reversed_intervals": 0, "Symbology_META_events": 7, "Symbology_META_intervals": 4, "Symbology_META_securities": 4, "WRDS_HTML_difference_only_hidden_CSRF_values": false, "WRDS_demo_actual_rows": 24, "WRDS_demo_actual_securities": 2, "WRDS_demo_advertised_rows": 48, "WRDS_same_static_data_after_verified_refetch": true, "all_payload_hashes_verified": true, "folder": "data/holdouts/external_security_masters/2026-11-15/other_public_masters", "logins_or_accounts": 0, "manifest": "data/holdouts/external_security_masters/2026-11-15/other_public_masters/collection_manifest.json", "models_or_benchmarks_run": 0, "payload_bytes": 4099111, "payload_files": 21, "sitemap_URLs_not_mappings": 13598, "verified_https_byte_identical_originals": 3, "verified_https_retrievals": 4}

Limitations: ["NYFed link table is bank-focused company-level data, lacks ticker/CIK/PERMNO, and includes vendor-derived methods plus documented revisions; no direct universal ticker benchmark.", "CRSP full database and underlying requested sample files not downloaded. Public documentation/demo availability does not grant blanket redistribution rights.", "WRDS complete terms were inaccessible without login, which was not attempted.", "SymbologyData legal operator, licence and public bulk/API export were not established; shared SEC upstream and sampled page claims are not independent truth.", "Sitemap URLs are discovery metadata, not verified issuer or mapping counts.", "NYFed dates describe company-level identifier links, not ticker or security lifetimes; endpoint inclusivity was not independently established.", "Initial requests warnings are preserved. Verified urllib TLS re-fetch closes that limitation for the four requested content sources only; other initial documentation was not re-fetched. TLS verification does not establish historical correctness or reuse rights."]

Next step: Integrator may append this contribution. Keep these files isolated from canonical sources and consumed finals; resolve reuse rights and an independent bank identifier bridge before registering any new evaluation.

Sources:

- <https://symbologydata.com/>
- <https://symbologydata.com/sitemap.xml>
- <https://symbologydata.com/robots.txt>
- <https://symbologydata.com/search?q=META>
- <https://www.newyorkfed.org/research/banking_research/crsp-frb>
- <https://www.newyorkfed.org/medialibrary/media/research/banking_research/data/crsp_20240930v2.csv>
- <https://www.newyorkfed.org/medialibrary/media/research/banking_research/data/permco-rssdtruedocumentation_093024.pdf>
- <https://www.newyorkfed.org/medialibrary/media/research/banking_research/data/crsp_20240930_revised_links.pdf>
- <https://www.newyorkfed.org/privacy/termsofuse>
- <https://www.crsp.org/wp-content/uploads/2023/09/CRSP_Sample_Data_and_Software_Guide.pdf>
- <https://www.crsp.org/wp-content/uploads/2023/08/CRSP10-User-Guide.pdf>
- <https://indexes.morningstar.com/research-data-products/crsp-us-stock-databases>
- <https://wrds-www.wharton.upenn.edu/demo/crsp/result/>
- <https://wrds-www.wharton.upenn.edu/demo/crsp/data/>
- <https://wrds-www.wharton.upenn.edu/pages/support/getting-started/wrds-policies/wrds-terms-use/>

Artifacts: `data/holdouts/external_security_masters/2026-11-15/other_public_masters/collection_manifest.json`, `data/holdouts/external_security_masters/2026-11-15/other_public_masters/report.md`, `data/holdouts/external_security_masters/2026-11-15/other_public_masters/nyfed_crsp_20240930v2.csv`, `data/holdouts/external_security_masters/2026-11-15/other_public_masters/wrds_crsp_demo_24rows_derived.csv`, `data/holdouts/external_security_masters/2026-11-15/other_public_masters/symbology_META_intervals_derived.csv`

## R000202: Can the available existing security-master data actually be collected and compared, rather than merely linked?

**implemented** · 2026-11-15 · Codex / external reference collection integration · live

Action: Downloaded complete current SEC ticker feeds, fixed 200-symbol unauthenticated OpenFIGI mapping observations and primary Massive documentation/access probe. Integrated separate pinned Adanos and LEAN collections and public NYFed/CRSP/Symbology samples. Added source-clock/access reports, a unified byte inventory, a resumable collector and independent receipt/preservation audit. Reserved every external source from canonical ingestion and completed ML tests.

Outcome: Public data and samples are staged with provenance. SEC supplies10404listing rows/7997CIKs;542symbols and544native ticker-CIK pairs are absent from canonical metadata and saved as review leads. OpenFIGI returns199rows from195of200queries, including4multi-result queries. No new Massive history is accessible without authentication (HTTP401). Other contributions document actual Adanos, LEAN and bank/demo data and their limitations. All607tests pass;330guarded earlier release/experiment/run files remain byte-identical. No new model fit, final scoring, canonical database expansion or slide change is claimed.

Evidence: {"Massive_unauthenticated_HTTP_status": 401, "OpenFIGI_fixed_queries": 200, "OpenFIGI_mapping_rows": 199, "OpenFIGI_multi_result_queries": 4, "OpenFIGI_native_CIK": false, "OpenFIGI_no_result_queries": 5, "OpenFIGI_queries_with_results": 195, "SEC_CIKs": 7997, "SEC_rows": 10404, "SEC_symbols_outside_canonical": 542, "SEC_ticker_CIK_pairs_outside_all_canonical_periods": 544, "full_test_suite": {"existing_SciPy_deprecation_warnings": 20, "failures": 0, "passed": 607}, "guarded_earlier_files": 330, "initial_validation_correction": "First generic receipt audit interpreted Adanos upstream data/... paths as local project data/... paths. Saved its failed output, corrected source-specific snapshot path resolution and reran the audit successfully. No raw bytes needed correction."}

Limitations: ["Current observations, name aliases, segment endpoints, filing dates and exchange-effective actions have different meanings. No reference row is backdated to earlier history.", "The OpenFIGI200symbol sample is bounded and has multiple/no-result cases. Native FIGIs are not native CIKs or verified issuer links.", "External staging is not proof of new unseen-company ML holdouts or independence. Several providers share SEC upstream information. No data collection is reported as an ML improvement.", "Full CRSP history and the QuantConnect production master were not downloaded. Massive authentication remains required. Adanos upstream rights vary; repository code licence does not license every input.", "SHA256 and passing tests establish integrity/regression checks, not temporal identity truth, comprehensive coverage or legal reuse certification."]

Next step: Review the542SEC symbol leads and source-specific terms before canonical ingestion. Register fresh historical-company cases, primary labels, candidate-retrieval rules and source/date exclusions before using richer references in a new ML experiment. Preserve all consumed final results.

Sources:

- <https://www.sec.gov/files/company_tickers.json>
- <https://www.sec.gov/files/company_tickers_exchange.json>
- <https://www.sec.gov/search-filings/edgar-application-programming-interfaces>
- <https://www.openfigi.com/api/documentation>
- <https://api.openfigi.com/v3/mapping>
- <https://www.openfigi.com/docs/terms-of-service>
- <https://massive.com/docs/rest/stocks/tickers/all-tickers>
- <https://massive.com/docs/rest/stocks/tickers/ticker-overview>
- <https://massive.com/knowledge-base/article/does-massive-have-a-downloadable-security-master>

Artifacts: `scripts/collect_external_reference.py`, `scripts/audit_external_references.py`, `docs/EXTERNAL_DATA_COLLECTION.md`, `data/holdouts/external_security_masters/2026-11-15/README.md`, `data/holdouts/external_security_masters/2026-11-15/all_files_inventory.json`, `data/holdouts/external_security_masters/2026-11-15/validation.json`, `data/holdouts/external_security_masters/2026-11-15/validation_initial_manifest_path_failure.json`, `data/holdouts/external_security_masters/2026-11-15/sec_openfigi_massive/collection_manifest.json`, `data/holdouts/external_security_masters/2026-11-15/sec_openfigi_massive/protocol.json`, `data/holdouts/external_security_masters/2026-11-15/sec_openfigi_massive/audit.json`, `data/holdouts/external_security_masters/2026-11-15/sec_openfigi_massive/sec_listing_observations.csv`, `data/holdouts/external_security_masters/2026-11-15/sec_openfigi_massive/sec_tickers_outside_canonical.csv`, `data/holdouts/external_security_masters/2026-11-15/sec_openfigi_massive/sec_ticker_CIK_pairs_outside_canonical.csv`, `data/holdouts/external_security_masters/2026-11-15/sec_openfigi_massive/openfigi_mapping_observations.csv`, `data/holdouts/external_security_masters/2026-11-15/sec_openfigi_massive/openfigi_query_outcomes.csv`, `data/validation/external_reference_collection_tests.xml`, `docs/SOURCE_REVIEW.md`, `docs/OPEN_QUESTIONS.md`, `docs/IDEAS.md`, `docs/STATUS.md`, `README.md`

## R000203: Which of 542 raw SEC symbol leads can be verified as current issuer observations, and which are spelling variants, stale references, prospective listings or unresolved securities?

**verified** · 2026-11-15 · Codex / SEC additions verification · live

Action: Retrieved 276 native submissions profiles for all 542 leads, two official current directories and 20 bounded primary filings. Implemented pure verification/classification helpers, staged every per-row result with hashes, preserved conflicts, and separately adjudicated seven new current associations with nine filing-day observation points. Kept canonical integration to the root worker.

Outcome: 530 of 542 raw symbols already exist after project canonicalization. Native/current verification accepts 493 associations and quarantines 49. Primary filings plus the current directory resolve seven of 12 genuinely new symbols, producing 500 combined current observations and 42 unresolved leads. New accepted symbols are QUIT, XGPU, CRMN, LOVIW, SCQCR, SCQCW and LOB.PRB; these include three common-share names and four other securities. 276 native profiles and 237 former names are staged. No IPO/start date or exact trading execution is inferred.

Evidence: {"base_summary": {"accepted_current_associations": 493, "accepted_genuinely_new_symbols": 0, "canonical_data_writes": 0, "current_clock_only": true, "directory_audit": [{"http_status": 200, "parsed_rows": 5604, "printed_creation_line": "File Creation Time: 1113202621:31|||||||", "source": "nasdaqlisted"}, {"http_status": 200, "parsed_rows": 7682, "printed_creation_line": "File Creation Time: 1113202621:31||||||", "source": "otherlisted"}], "existing_canonical_symbols_after_normalization": 530, "genuinely_new_canonical_symbols": 12, "input_rows": 542, "local_identity_sha256": "95419a6eddf23574dcdfc7f005878c21041e828c3e276189531b9528f672ee11", "local_identity_unchanged": true, "model_fits": 0, "native_former_names": 237, "native_profile_requests": 276, "quarantined": 49, "reasons": {"current_native_exchange_disagrees_with_feed": 1, "native_SEC_profile_confirms_current_ticker_CIK": 493, "official_directory_exchange_conflict": 28, "ticker_not_in_current_native_profile": 20}, "same_SEC_publisher_not_independent_gold": true, "scope_status": {"NYSE_Nasdaq_stock_name_hint": 22, "known_other_security": 454, "unknown_security_class": 17}, "security_type_hints": {"": 17, "ADRC": 1, "CS": 21, "NOTE": 16, "PFD": 322, "RIGHT": 34, "UNIT": 4, "WARRANT": 78}, "valid_native_profiles": 276}, "canonical_data_writes_by_worker": 0, "focused_tests_passed": 13, "independent_checks": {"all_HTTP200_and_SHA256_match": true, "all_current_points_retrieved_20261115": true, "all_primary_points_equal_native_filing_date": true, "base_transfer_rows": 493, "canonical_writes_by_this_task": 0, "combined_current_rows": 500, "initial_max_request_starts_in_one_second": 3, "initial_request_start_minimum_gap_seconds": 0.335506, "model_fits": 0, "primary_current_rows_checked": 7, "primary_extension_current_rows": 7, "primary_observation_points_checked": 9, "raw_source_bytes": 50609292, "source_receipts_checked": 298, "unresolved_leads_after_primary": 42}, "initial_validation_corrections": ["Native null venue entries remain unknown rather than rejecting an entire issuer profile.", "A focused ADR/depositary-share test caught rule ordering and was fixed before final transfer."], "new_models_fitted": 0, "primary_transfer": {"accepted_current_rows": 7, "accepted_current_symbols": ["CRMN", "LOB.PRB", "LOVIW", "QUIT", "SCQCR", "SCQCW", "XGPU"], "accepted_primary_observation_points": 9, "base_transfer_unchanged": true, "created_at_utc": "2026-11-15T02:36:11.104822+00:00", "files": [{"bytes": 5936, "path": "accepted_primary_current.csv", "rows": 7, "sha256": "f32b7ac3e56d954bce5a1bfbe0a52fc1fb8c019dac14bf65dc7d5d94004b264e"}, {"bytes": 5307, "path": "primary_symbol_observation_points.csv", "rows": 9, "sha256": "cd755b2b8c9b802e986ff9d69262a108f9e3ecaaeea1f04d56c5b28abad7f34f"}, {"bytes": 4672, "path": "primary12_adjudication_matrix.csv", "rows": 12, "sha256": "da3ee67a101033a4ac66f8197c6c39d11bafe01a700a7c97560a2c10083def38"}], "unresolved_symbols": ["ABGC", "GLLD", "KNRXF", "KPTIQ", "TORXF"]}, "private_headers_saved": false}

Limitations: ["Native SEC submissions and ticker feeds share a publisher and are not independent legal/security gold.", "Directory classifications are printed-name/flag hints, not a complete independently adjudicated common-stock scope.", "The nine primary dates are filing observations; no continuous history, IPO date or actual exchange first print is established.", "XGPU remains current-only despite an earlier intended date; CRMN announced effect is not execution verification.", "Five genuinely new leads and 42 total leads remain unresolved after bounded follow-up.", "The 493-row subset is a partial source, not a complete daily snapshot. The full 10,404-row feed remains reserved."]

Next step: Root should integrate only explicitly selected current/point observations with SEC-family weighting, retain partial-source semantics and all quarantines, preserve frozen earlier models/tests and register any new ML experiment separately.

Sources:

- <https://data.sec.gov/submissions/>
- <https://www.nasdaqtrader.com/dynamic/symdir/nasdaqlisted.txt>
- <https://www.nasdaqtrader.com/dynamic/symdir/otherlisted.txt>
- <https://www.sec.gov/Archives/edgar/data/1462120/000146212026000075/lob-20261104.htm>
- <https://www.sec.gov/Archives/edgar/data/1462120/000146212026000081/lob-20261109.htm>
- <https://www.sec.gov/Archives/edgar/data/1503802/000119312526444164/d141618d8k.htm>
- <https://www.sec.gov/Archives/edgar/data/1503802/000119312526448516/d122780d8k.htm>
- <https://www.sec.gov/Archives/edgar/data/1561540/000106299326005869/form6k.htm>
- <https://www.sec.gov/Archives/edgar/data/1812727/000149315226048229/form8-k.htm>
- <https://www.sec.gov/Archives/edgar/data/1812727/000149315226050810/form8-k.htm>
- <https://www.sec.gov/Archives/edgar/data/1982960/000149315226048803/form6-k.htm>
- <https://www.sec.gov/Archives/edgar/data/1982960/000149315226051607/form6-k.htm>
- <https://www.sec.gov/Archives/edgar/data/2031009/000121390026118516/ea0312035-6k_skyline.htm>
- <https://www.sec.gov/Archives/edgar/data/2031009/000121390026118491/ea0311820-6k_skyline.htm>
- <https://www.sec.gov/Archives/edgar/data/2115191/000121390026105260/ea0306958-8k_live6.htm>
- <https://www.sec.gov/Archives/edgar/data/2115191/000121390026118124/ea0311750-8k_live6.htm>
- <https://www.sec.gov/Archives/edgar/data/2131303/000118518526005145/spac8k110226.htm>
- <https://www.sec.gov/Archives/edgar/data/2131303/000118518526005247/spac8k110626.htm>
- <https://www.sec.gov/Archives/edgar/data/2162540/000119312526455481/d338869ds1.htm>
- <https://www.sec.gov/Archives/edgar/data/927971/000119312526393059/d538647d6k.htm>
- <https://www.sec.gov/Archives/edgar/data/927971/000119312526426817/d166655d6k.htm>
- <https://www.sec.gov/Archives/edgar/data/949858/000119312526410781/achv-20261001.htm>
- <https://www.sec.gov/Archives/edgar/data/949858/000119312526455404/achv-20261110.htm>

Artifacts: `scripts/verify_sec_additions_20261115.py`, `src/ticker_afterlife/sec_additions.py`, `tests/test_sec_additions.py`, `data/validation/sec_additions_20261115/collection_manifest.json`, `data/validation/sec_additions_20261115/transfer_manifest.json`, `data/validation/sec_additions_20261115/primary_adjudication_transfer.json`, `data/validation/sec_additions_20261115/per542_audit.csv`, `data/validation/sec_additions_20261115/accepted_current_observations.csv`, `data/validation/sec_additions_20261115/accepted_primary_current.csv`, `data/validation/sec_additions_20261115/primary_symbol_observation_points.csv`, `data/validation/sec_additions_20261115/primary12_adjudication_matrix.csv`, `data/validation/sec_additions_20261115/verification_report.md`, `data/validation/sec_additions_20261115/independent_verification_checks.json`

## R000204: Can broader independent SEC names and distinct-issuer retrieval improve source-heldout issuer matching on genuinely untouched target companies?

**partial** · 2026-11-15 · Codex / contextual V2 preparation · live

Action: Inspected the immutable V1 protocol, exclusions and structural candidate failures. Attempted a stricter fresh same-scope pool, then prospectively registered a separately approved XASE-only stress study after the original pool was exhausted. Implemented new ranking, explicit NULL abstention, strong normalized-name baselines, finite four-option development and hash-gated stages. Copied archived preintegration SEC inputs and accepted staged additions, prepared all new cases without fitting, ran focused tests and verified the freeze.

Outcome: The old NYSE/Nasdaq query scope has zero untouched target families after excluding all consumed V1 query/candidate CIKs and aliases. A prospectively approved XASE-only scope has 478 actual issuer-era queries from 261 CIKs. After whole-query candidate-family purges, 240 train, 107 development and 65 test queries remain, with 54 train and 12 development queries retained as purged records. All 65 test queries remain. Preparation meets registered minimums; no learner was fitted or scored. Development and final stages require separate integrator authorizations.

Evidence: {"V1_consumed_query_CIKs": 837, "V1_consumed_query_or_candidate_CIKs": 1838, "accepted_SEC_additions": {"former_names": 237, "native_profiles": 276, "not_542_new_firms": true, "observations": 493, "quarantined_leads_excluded": 49}, "authorization": "No development_authorized.json or final_authorized.json was created by this worker. Each stage checks matching freeze/decision hashes.", "finite_grid": {"C": [0.1, 1.0], "K": [10, 30]}, "freeze_sha256": "418dde86a2a47e5c6aa862841c2a813f0995dea4a2fdf231e0087179c3c7d086", "freshness": {"blocked_CIKs": 30366, "blocked_alias_keys": 128475, "new_target_CIK_overlap_V1": 0, "scope": "known cached alias/family closure, not complete ultimate-parent independence"}, "frozen_development": {"K10_real_pairs": 1690, "K30_real_pairs": 5099, "candidate_coverage_both_K": 0.9252336448598131, "groups": 56, "queries": 107}, "frozen_test": {"K10_real_pairs": 1004, "K30_real_pairs": 3050, "candidate_coverage_both_K": 0.9846153846153847, "groups": 40, "queries": 65}, "frozen_train": {"K10_real_pairs": 3815, "K30_real_pairs": 11399, "candidate_coverage_both_K": 0.9708333333333333, "groups": 132, "queries": 240}, "independent_catalogue": {"alias_rows": 97476, "claim_rows": 51810, "source_family": "SEC only"}, "initial_same_scope_fresh_queries": 0, "integrity": {"frozen_source_paths": 229, "new_focused_tests_passed": 12, "prior_experiment_files_verified_unchanged": 257, "real_fits": 0, "real_predictive_scores": 0}, "maximum_registered_fits": 4, "null_interpretation": "NULL is abstention and is NEVER counted as a correct issuer assignment, including when no reference candidate exists. Correct unknown rejections and rejected possible correct links are separate metrics.", "score_blind_other_venues": {"ARCX": {"CIKs": 4, "queries": 6}, "BATS": {"CIKs": 3, "queries": 3}, "XASE": {"CIKs": 261, "queries": 478}, "explicit_OTC": {"queries": 0}}, "selected_scope": "XASE ONLY, prospectively approved; no ARCX/BATS/empty-venue or OTC substitution", "structural_diagnosis_not_new_prediction": {"V1_final_missing_reference_candidates": 55, "reference_CIK_absent_full_SEC_catalogue": 6, "reference_CIK_in_full_SEC_catalogue": 49}, "whole_query_purges": {"development": 12, "test": 0, "train": 54}}

Limitations: ["Prepared candidate coverage is not predictive model performance. There are no new ML results yet.", "XASE is a new exchange scope, not a replacement sample from the exhausted NYSE/Nasdaq universe. Comparing the two cohort accuracies would confound scope with implementation.", "Only 65 untouched test queries in 40 target groups remain; uncertainty and eras must be reported.", "Current SEC names and former-name records are reconstructed retrospectively, not investor-time information or proof of stock listing validity.", "The reference is source-reported CIK, not independently adjudicated legal/security identity. Vendor CS/ADRC labels do not prove operating-company scope.", "Familiar distractors can occur. Whole-query purges protect reserved target families; ultimate-parent independence is not established.", "No expected gain, production adoption, calibrated probability or financial backtest improvement is promised."]

Next step: Integrator independently reviews the frozen preparation and code, then may authorize exactly the four development fits. Freeze the DEV-only model/baseline/policy decisions and review them before authorizing one final score batch. Preserve the immutable V1 and reassignment finals.

Sources:

- <https://massive.com/docs/rest/stocks/tickers/all-tickers>
- <https://www.sec.gov/search-filings/edgar-application-programming-interfaces>

Artifacts: `src/ticker_afterlife/research_contextual_v2.py`, `scripts/evaluate_contextual_v2.py`, `scripts/report_contextual_v2.py`, `tests/test_contextual_v2.py`, `data/experiments/contextual_issuer_pilot_v2/venue_feasibility.json`, `data/experiments/contextual_issuer_pilot_v2/input_snapshot`, `data/experiments/contextual_issuer_pilot_v2/protocol.json`, `data/experiments/contextual_issuer_pilot_v2/freeze.json`, `data/experiments/contextual_issuer_pilot_v2/cohort_counts.json`, `data/experiments/contextual_issuer_pilot_v2/report.md`

## R000205: Does the separately registered V2 XASE source-association experiment preserve native labels, unseen target families, gold-independent blocking and isolated train/development/test preparation?

**verified** · 2026-11-15 · Codex / independent V2 preparation and anti-leak audit · live

Action: Reviewed V2 code and protocol before fitting. Independently verified frozen source/code/preparation hashes,221priorV1raw-source anchors and baseline catalogue bytes; checked every native raw query tuple/CIK/date and every pair label, reconstructed all known alias/family component hashes and whole-query purges, verified all1838V1query/candidateCIK exclusions and expanded alias closure, rebuilt20bounded K10/K30 candidate rosters/features and checked all NULL rows for both registered K options. All478XASEqueries exactly match the registered source-blind pool. No model,DEV or final-score artifacts opened; no fits or predictions. Independently rebuilt the complete487row score-blind venue pool from96raw vendor files and the executed hash/stratification recipe; every native field/order/hash matches.

Outcome: Preparation audit passes:478native XASE queries/261CIKs,22421real pairs and66956component assignments havezero mismatches. No consumedV1 target or alias overlap. Train240queries/132groups,DEV107/56,TEST65/40;54train and12DEVqueries are purged whole, withzero protected candidate endpoints remaining andall65testqueries retained.20bounded retrieval/featurechecks pass; all57features are finite. Both K10/K30 have478correctly constructed NULL hypotheses; each query has exactlyone positive source-association label. NULL is an abstention, never a correct issuer assignment.

Evidence: {"NULL_checks_per_K": 478, "V1_consumed_CIKs_blocked": 1838, "all_features_finite": true, "audit": "data/validation/contextual_v2_independent_preparation_20261115.json", "audit_bookkeeping_note": "An optional first hash check assumed the V1 prefix and stopped before saving. After the worker supplied the executed V2 recipe, an independent full raw-metadata rebuild reproduced every pool field/order/hash exactly. No experiment data/code changed.", "auditor_fits": 0, "auditor_predictions": 0, "bounded_retrieval_feature_pairs": 20, "code_files_checked": 12, "expanded_alias_keys": 128475, "expanded_blocked_CIKs": 30366, "feature_dimensions": 57, "freeze_sha256": "418dde86a2a47e5c6aa862841c2a813f0995dea4a2fdf231e0087179c3c7d086", "independent_raw_pool_reconstruction": {"all_pool_native_fields_order_and_hashes_identical": true, "frozen_pool_rows": 487, "independently_rebuilt_pool_rows": 487, "pool_is_rebuilt_not_just_read": true, "prepared_query_hash_mismatches": 0, "raw_files": 96, "recipe": "SHA256(context-v2-venue-audit|CIK|ticker|date|name|primary_exchange); sorted native files, fixed CS/ADRC/bare1–5letter/CIK/alias exclusions; lowest SHA perCIK/era/venue. Preparation selects XASE and expanded exclusions before cap1200.", "verified_at_utc": "2026-11-15T02:55:40.219909+00:00"}, "known_component_CIKs_checked": 66956, "model_DEV_final_score_files_opened": false, "native_queries_checked": 478, "old_score_files_opened": false, "prepared_artifacts_checked": 11, "preserved_score_files_not_rehashed_per_instruction": 257, "prior_V1_raw_source_anchors": 221, "protected_endpoint_leaks": 0, "raw_source_anchor_mismatches": 0, "real_pair_labels_checked": 22421, "registered_pool_selection": {"every_XASE_pool_query_retained_before_partition_purges": true, "frozen_pool_rows": 487, "pool_hash_recipe": "Pending exact source-generation recipe; no V1-prefix assumption used for verification.", "prepared_queries": 478, "query_values_order_and_hashes_match_frozen_pool": true, "registered_XASE_pool_rows": 478}, "source_files_checked": 229}

Limitations: ["Prepared-source hashes are checked against prior V1 raw anchors; snapshot profiles match archived preintegration baseline. This supports unchanged inputs but does not prove every initial code import time.", "Twenty pair/retrieval checks do not reconstruct all fuzzy candidates; every native query label, real pair label, split, purge and NULL construction is checked.", "Native Massive CS/ADRC labels are not independently adjudicated legal/security truth or operating-company eligibility. No post-outcome fund filtering.", "Known CIK/name-family closure is not complete ultimate-parent independence; catalogue distractors can be familiar.", "The XASE cohort differs from V1 NYSE/Nasdaq, so it cannot establish direct V1-to-V2 accuracy improvement.", "Original earlier name/reassignment exclusion seeds remain registered cache inputs; every V1 participant, expanded family/alias closure and full raw-metadata pool reconstruction is independently checked without score access."]

Next step: Integrator may append this contribution and authorize the registered four-option development stage. Inspect DEV decision separately before one final batch; preserve source-CIK scope, all misses/abstentions and all consumed V1 results.

Sources:

- <https://www.sec.gov/search-filings/edgar-application-programming-interfaces>
- <https://massive.com/docs/rest/stocks/tickers/all-tickers>

Artifacts: `data/validation/contextual_v2_independent_preparation_20261115.json`, `data/experiments/contextual_issuer_pilot_v2/freeze.json`, `data/experiments/contextual_issuer_pilot_v2/protocol.json`

## R000206: Does a fixed contextual issuer ranker with distinct-issuer retrieval and explicit unknown abstention outperform a stronger normalized-name rule on untouched XASE target families?

**implemented** · 2026-11-15 · Codex / contextual V2 registered experiment · live

Action: After independent preparation audit and integrator authorizations, fitted exactly the four registered K/C options on training, selected the model/baselines/review policies on development, then executed one final batch. Replayed saved arithmetic without fitting or rescoring, generated the saved-data report/graph, visually checked the graph, and preserved the worse audit-ranking result and all-REVIEW policy. No frozen code, inputs, old models or prior finals were edited.

Outcome: On 65 untouched XASE queries in 40 target groups, ML agrees with the heldout source CIK on 61 rows (93.85%) versus 59 (90.77%) for both the strong same-K and overall DEV-selected normalized-name rules. Wrong assignments fall from six to two, with two abstentions. One abstention correctly rejects an absent reference, while one rejects a best real candidate that would have matched the source. The two-row gain has a descriptive family-bootstrap interval crossing zero. Source-mismatch audit ranking is worse for ML: zero of 20 versus four for the rule, also worse on DEV. No threshold passed the registered development requirements, so all 65 rows remain REVIEW and there is no operational adoption.

Evidence: {"candidate_coverage": {"development_both_K": 0.9252336448598131, "test_both_K": 0.9846153846153847, "train_both_K": 0.9708333333333333}, "cohort": {"development_groups": 56, "development_queries": 107, "development_whole_query_purges": 12, "scope": "Prospectively registered XASE-only external-exchange stress study", "test_groups": 40, "test_queries": 65, "test_rows_removed": 0, "train_groups": 132, "train_queries": 240, "train_whole_query_purges": 54}, "completed_sha256": "b5074df2be2fc2ff368c5fcec360428c73006855a860784595e6cf8a749e19ff", "decision_sha256": "d79819c09ff23d629cf1004b32c37736a71e64968d64823e64cf8a8ddd04aec3", "development": {"ML_abstained": 5, "ML_audit_mismatches_at20": 1, "ML_correct": 95, "ML_rejected_best_real_correct": 3, "ML_wrong_assigned": 7, "all_policies_accept_none": true, "finite_C": [0.1, 1.0], "finite_K": [10, 30], "real_fits": 4, "rule_audit_mismatches_at20": 7, "same_K_rule_correct": 92, "same_K_rule_wrong_assigned": 15, "selected_C": 1.0, "selected_K": 30}, "final": {"ML_abstained": 2, "ML_audit_mismatches_at20": 0, "ML_correct": 61, "ML_correct_unknown_abstentions": 1, "ML_rejected_best_real_correct": 1, "ML_wrong_assigned": 2, "all_methods_REVIEW": 65, "all_methods_autoaccept": 0, "all_queries": 65, "one_batch": true, "overall_rule_correct": 59, "overall_rule_wrong_assigned": 6, "rule_audit_mismatches_at20": 4, "same_K_rule_correct": 59, "same_K_rule_wrong_assigned": 6}, "freeze_sha256": "418dde86a2a47e5c6aa862841c2a813f0995dea4a2fdf231e0087179c3c7d086", "graph_sha256": "c7f8723308f7a35850ad59f0f65e0bede14824962b9109a3b817352630ce3b28", "paired_same_K_difference": {"bootstrap_family_resamples": 500, "descriptive_95pct": [-0.03076923076923077, 0.10606060606060606], "point": 0.03076923076923077, "unit": "fractional agreement difference; multiply by 100 for percentage points"}, "recipe_provenance_sha256": "f78d1cf3dc038b5f9c4f96b9dfb2280aad00a19707c1347b4dc2ffefdf7a0e44", "reporting_note": "The frozen report driver remains byte-identical. A separate saved-data development_review_addendum.md records DEV audit regression, all-REVIEW and rejected correct links. The unfrozen report includes that addendum and clarifies percentage-point units; report_addendum_provenance.json describes reproduction.", "selected_model_sha256": "5caac74b7449af0b7994a31a307d8d746db31a9712c57a57da2a43e6e4756d3f", "summary_sha256": "9581a41c72991705632006e4ac7580c9019a55a18c9fed8082524449c02e7a57", "verification": {"frozen_code_files_unchanged": 12, "graph_visually_inspected": true, "new_focused_tests_passed": 12, "new_target_overlap_V1": 0, "portable_selected_model_max_error": 1.1102230246251565e-16, "prior_experiment_files_unchanged": 257, "replay_fits": 0, "replay_new_scores": 0, "saved_replay_passed": true}}

Limitations: ["The 65-query, 40-group final is small; the paired descriptive interval includes zero. Two additional source agreements do not prove general ML superiority.", "This is a new XASE cohort because the old NYSE/Nasdaq fresh pool was exhausted. V1 versus V2 accuracy is not an apples-to-apples before/after comparison.", "The reference is vendor-native CIK, not independently adjudicated legal issuer or security identity. No financial returns or backtest benefit were measured.", "Source-mismatch audit prioritization regressed on both DEV and final; improved identity ranking did not improve this review objective.", "All methods automatically accept zero rows. Zero false automatic acceptances cannot be interpreted as a safety guarantee or successful deployment.", "NULL abstention rejects one otherwise correct final link, and three otherwise correct DEV links. All abstentions count as incorrect for issuer agreement.", "Current SEC aliases and retrospective native observations do not establish investor-time knowledge, listing lifetimes or complete ultimate-parent independence."]

Next step: Integrator may append the preparation and completed contributions after the source-integration pipeline passes and publish the bounded results/report. Preserve all model choices and this final. Any further learning needs a new preregistered untouched cohort and independent primary identity/error labels; do not retune on these results.

Sources:

- <https://massive.com/docs/rest/stocks/tickers/all-tickers>
- <https://www.sec.gov/search-filings/edgar-application-programming-interfaces>

Artifacts: `data/experiments/contextual_issuer_pilot_v2/protocol.json`, `data/experiments/contextual_issuer_pilot_v2/freeze.json`, `data/experiments/contextual_issuer_pilot_v2/decision.json`, `data/experiments/contextual_issuer_pilot_v2/model_K30_C1.json`, `data/experiments/contextual_issuer_pilot_v2/summary.json`, `data/experiments/contextual_issuer_pilot_v2/completed.json`, `data/experiments/contextual_issuer_pilot_v2/final_contextual_ML.parquet`, `data/experiments/contextual_issuer_pilot_v2/report.md`, `data/experiments/contextual_issuer_pilot_v2/development_review_addendum.md`, `data/experiments/contextual_issuer_pilot_v2/report_addendum_provenance.json`, `data/experiments/contextual_issuer_pilot_v2/figures/contextual_v2_results.png`, `data/experiments/contextual_issuer_pilot_v2/score_blind_venue_recipe_provenance.json`

## R000207: Do saved V2 final outputs support the reported source-agreement, abstention, review and uncertainty results without rescoring or retuning?

**verified** · 2026-11-15 · Codex / independent V2 saved-results arithmetic audit · live

Action: Independently recomputed all overall andby-era metrics from saved final query rows; checked proposed-CIK/NULL semantics, frozen test membership and fixed20assigned-case audit queues; reproduced the500paired-family bootstrap using aggregated family sums/counts andseed0. Read saved final tables/summary/decision after explicit post-final authorization. No model files loaded, prediction or fitting.

Outcome: All arithmetic matches. ML61/65source agreements versus59/65forbothrules; ML2wrong assignments+2abstentions versusrules6wrong+0abstentions. One NULLwin correctly rejects a missing reference,one rejects an available best-real-correct reference. Allselected policies acceptnone; all65rows REVIEW, sozero falseautoaccepts cannotestablish safety. Fixed20assigned audits detect0MLmismatches versus4rulemismatches. Paired descriptive interval[-3.0769,+10.6061]percentagepoints includeszero.

Evidence: {"all_by_era_metrics_match_saved": true, "all_metrics_match_saved": true, "audit": "data/validation/contextual_v2_saved_results_audit_20261115.json", "input_sha256": {"data/experiments/contextual_issuer_pilot_v2/decision.json": "d79819c09ff23d629cf1004b32c37736a71e64968d64823e64cf8a8ddd04aec3", "data/experiments/contextual_issuer_pilot_v2/final_contextual_ML.parquet": "4b506ac36d07fea4bba3f09c23993ac28261fa379a5809d3c7d1a988f786fde1", "data/experiments/contextual_issuer_pilot_v2/final_overall_rule.parquet": "10f2e973cfe247aee73b05489eba8ac5e157c4164781070e1e0df6a07cd12140", "data/experiments/contextual_issuer_pilot_v2/final_same_K_rule.parquet": "3fd5dc68ff39c5198065a218205327f0d67456810e72812d8444bfe1e8612d14", "data/experiments/contextual_issuer_pilot_v2/freeze.json": "418dde86a2a47e5c6aa862841c2a813f0995dea4a2fdf231e0087179c3c7d086", "data/experiments/contextual_issuer_pilot_v2/queries.parquet": "411d777885c21a055f8ef5c5bb139719e2f6ca384bfcad239aa9405ce087af5b", "data/experiments/contextual_issuer_pilot_v2/summary.json": "9581a41c72991705632006e4ac7580c9019a55a18c9fed8082524449c02e7a57"}, "inputs_unchanged": true, "model_files_opened": false, "new_fits_or_predictions": 0, "paired_details": {"ML_correct_rule_wrong": 3, "ML_wrong_or_abstained_rule_correct": 1, "groups": 40, "includes_zero": true, "interval_percentage_points": [-3.076923076923077, 10.606060606060606], "net_additional_correct": 2, "resamples": 500, "seed": 0}, "paired_family_bootstrap_matches_saved": true, "selected_ML_C": 1.0, "selected_ML_K": 30}

Limitations: ["ML agrees with native source CIK on61/65 queries versus59/65 for both saved rules. This is+2net assignments on a small selected XASE cohort, not direct improvement over V1.", "ML makes2wrong assigned source links and2abstentions; rules make6wrong links and0abstentions. Of the2NULLwins,one correctly rejects a missing reference andone rejects an available best-real-correct reference.", "All65cases remain REVIEW for every method. Zero false autoaccepts is vacuous atzero acceptance coverage and doesnot demonstrate safe automation.", "The fixed20assigned-case audit queue finds0MLsource disagreements versus4rule disagreements; improved audit yield isnot established.", "The descriptive paired-family95% interval includeszero; no confirmed population improvement, legal identity accuracy or trading-return gain follows.", "The earlier independent source-blind construction audit remains separate; arithmetic doesnot readjudicate native source labels."]

Next step: Integrator may append this contribution and cite it in the final report. Preserve the once-used final; no operational-adoption, legal-truth, improved-review-yield or population-gain claim.

Artifacts: `data/validation/contextual_v2_saved_results_audit_20261115.json`

## R000208: Does the post-launch helper patch excluding undated OpenFIGI claims change the current candidate coverage-floor outcome?

**verified** · 2026-11-15 · Codex / independent coverage-floor helper branch review · live

Action: Independently inspected all baseline OpenFIGI claims for QUIT/XGPU and their candidate native SEC observations. Called only the pure upstream trim_undated_claims on these targeted rows, and checked the archived/executed versus current trim-function AST. No full claim loading, build, model or production modification.

Outcome: Baseline source runs contain one undated QUIT/949858 row and one XGPU/1812727 row even though neither appears in baseline canonical identity. Each is removed by the unchanged trim rule because actual dated same-CIK SEC observations are present; every native row survives. The later helper filter therefore has no effect for these two actual post-trim inputs. Final all-seven floor and FB checks remain required before promotion.

Evidence: {"audit": "data/validation/start_constraints_trim_independent_20261115.json", "checks": {"QUIT": {"all_same_CIK_dated_native_rows_preserved": true, "baseline_undated_rows": 1, "cik": "949858", "dated_native_SEC_rows": 2, "new_native_claims": [{"cik": "949858", "first_seen": "2026-11-15", "last_seen": "2026-11-15", "source": "sec_verified_additions", "ticker": "QUIT"}, {"cik": "949858", "first_seen": "2026-11-10", "last_seen": "2026-11-10", "source": "sec_primary_additions", "ticker": "QUIT"}], "raw_baseline_openfigi_claims": [{"cik": "949858", "first_seen": "2025-10-06", "last_seen": "2026-10-06", "source": "openfigi_last", "ticker": "QUIT"}], "undated_rows_after_trim": 0}, "XGPU": {"all_same_CIK_dated_native_rows_preserved": true, "baseline_undated_rows": 1, "cik": "1812727", "dated_native_SEC_rows": 1, "new_native_claims": [{"cik": "1812727", "first_seen": "2026-11-15", "last_seen": "2026-11-15", "source": "sec_verified_additions", "ticker": "XGPU"}], "raw_baseline_openfigi_claims": [{"cik": "1812727", "first_seen": "2025-10-23", "last_seen": "2026-10-23", "source": "openfigi_last", "ticker": "XGPU"}], "undated_rows_after_trim": 0}}, "executed_and_current_trim_AST_identical": true, "helper_current_sha256": "6b3d57f8eb1b83aa526b19ce46814e81f69c953ad14795423847b46b656e3fa6", "helper_executed_sha256": "55a28be9df1e437f4e4e1ff41a565168618acd2a45c1d53df54774557932ce0b", "model_or_full_build_calls": 0}

Limitations: ["This verifies the specific upstream filter path, not the final candidate tables. All seven coverage floors and FB May18 must still be checked after candidate completion.", "Dated native filing/current observations constrain observed coverage; they are not proof of exact first trading dates.", "No claim that baseline source files lacked the symbols; the distinction between source runs and canonical identity is preserved."]

Next step: After candidate completion, integrator must assert all seven observed-coverage starts and primary FB May18 before promotion; preserve executed-helper provenance and this source-versus-identity clarification.

Artifacts: `data/validation/start_constraints_trim_independent_20261115.json`

## R000209: Quelle part de la base décrit une référence actuelle, des observations historiques ou des bornes reconstruites, et quelles dates peuvent être trompeuses ?

**verified** · 2026-11-15 · Codex / independent historical coverage and source-clock diagnostic · live

Action: Audited SEC/profile/run/build clock semantics read-only; computed release era/uncertainty/source diagnostics and regenerated a French report/scientific graph. Collected a primary issuer FY2012 10-K PDF and pricing press release with verified TLS to distinguish FB pricing/registration from first trading; retained SEC HTML403. No canonical/model modifications or new ML evaluation.

Outcome: Diagnostic generated from 70880periods and390578supplemental evidence rows. Current-source comparison and allquality/source/era counts derive from hashed inputs. FB first-trading reference is2012-05-18, distinct fromMay17pricing/registration. inferreddays=0doesnotmean daily observations; GOROcorporate tags are not whole-period verification; unresolvedSfiche extraction candidates remain explicit.

Evidence: {"FB_first_trading_diagnostic": {"issuer_10K_stated_first_trading_date": "2012-05-18", "pricing_registration_day": "2012-05-17", "primary_stage": "data/validation/history_coverage_primary_20261115", "release_start_matches_primary": true, "stored_FB_CIK1326801_starts": ["2012-05-18"]}, "GORO_existing_adjudication": {"contrary_filing_retained": true, "draft_correction": "An initial diagnostic draft overread the contrary issuer paragraph without the existing exchange/execution adjudication. Corrected before integration; no canonical data or references changed.", "first_successor_session_events": [{"cik": "1515964", "cusip": "", "effective_date": "2026-07-20", "effective_time": "", "effective_timezone": "", "event_id": "GORO-new-trading-start-20260720", "event_type": "trading_start", "fact_summary": "Named Goldgroup Mining Inc. GORO New Listing became effective before the open. The exchange execution file independently records July20 GORO venue trades; exact first-print time is unknown.", "issuer_name": "Goldgroup Mining Inc.", "new_ticker": "", "publication_basis": "Original public availability not established. updated_at July17 is a source-record update timestamp, not assumed publication.", "published_date": "", "related_security_line_id": "", "reviewed_on": "2026-11-14", "security_class": "common_shares_without_par_value", "security_line_id": "local:1515964-common-consolidated-20260710", "source_id": "goro_nyse_corpax_20260720", "source_locator": "market_event 60a2f58c-f96d-4074-bee1-2c5539b35c89; corroboration Amexshvol20260720 Date20260720 SymbolGORO MarketA total572162", "source_url": "https://www.nyse.com/api/nyseservice/v1/corpax/?action_date__gte=2026-07-17&action_date__lte=2026-07-22&page=1&page_size=100", "ticker": "GORO", "time_basis": "before_market_open_not_exact_first_print_time", "venue": "NYSE American"}], "interpretation": "July17 corporate end-of-day succession differs from July20 NYSEAmerican first session, established by named exchange actions plus venue executions. Contrary issuer filing cannot overturn that adjudication in isolation.", "prior_adjudication": "docs/ROUND3_GORO_ADJUDICATION.md"}, "all_category_and_era_totals_reconcile": true, "current_SEC_comparison": {"CIKs": 7997, "listing_rows": 10404, "meaning": "Accord avec un répertoire SEC courant, sans garantie de stock commun, de continuité passée ou de vérité indépendante.", "observation_at_utc": ["2026-11-15T02:04:29.828719+00:00"], "pairs_in_active_release_period": 9831, "pairs_in_any_release_period": 9866, "pairs_not_in_any_release_period": 538, "symbols": 10404}, "identity": {"boundary_basis_counts": {"filing_coverage_heuristic": 275, "observation_bounds": 16154, "observation_bounds;event_adjusted_end": 13981, "observed_with_inferred_continuity": 10383, "observed_with_inferred_continuity;event_adjusted_end": 2863, "primary_verified_corporate_effective_date": 23, "primary_verified_corporate_effective_date|primary_verified_symbol_gap": 2, "sec_fiche_report_period": 2297, "sec_filing_window_of_undated_ticker": 6010, "symbol_list_snapshots": 8471, "tenk_report_year": 7785, "trading_days_finra_regsho": 2636}, "category_counts": {"Bornes d’observations": 32704, "Continuité supplémentaire inférée": 13338, "Heuristique de dépôts SEC": 275, "Rapport annuel / fiche / liste": 18553, "Ticker non daté, date placée": 6010}, "corporate_tag_not_adjacent_to_this_period_boundary": 4, "corporate_transition_tagged_periods": 25, "current_open_periods": 15882, "in_scope_issuer_ids": 20513, "in_scope_native_or_enriched_nonblank_CIKs": 17085, "in_scope_periods": 26318, "issuer_ids": 41990, "name_matched_CIK_periods": 3388, "periods": 70880, "periods_with_nontrivial_boundary_window": 19677, "periods_with_positive_inferred_days_counter": 20040, "source_family_count_distribution": {"1": 44177, "2": 15355, "3": 9095, "4": 2246, "5": 7}, "symbols": 56096, "undated_placed_periods": 6010}, "inputs_unchanged_during_diagnostic": true, "new_model_fits": 0, "release_input_sha256": "161018e0ff13b5a9eeb87976a54c9503a439fcc8d8033587f9dc83cbdc411084"}

Limitations: ["No denominator of the true historical exchange universe: no completeness percentage computed.", "Stored first/last dates and report years are not all exact listing/delisting dates.", "inferred_days counts additional bridges/extensions, not all unobserved days inside sampled run envelopes.", "Publisher-family counts are not proof of independent corroboration; current SEC aliases are retrospective.", "Corporate transition metadata validates a specific handoff, not an entire older period or security continuity.", "CIK identifies an SEC filer, not necessarily an immutable economic company or individual share class.", "S fiche examples include unresolved extraction candidates, retained and not adjudicated by this diagnostic."]

Next step: Integrator should rerun this script after final canonical rebuild, inspect the graph, then append the current contribution. Keep precise primary issuer/security constraints separate from observation-only current additions; preserve prior consumed ML finals.

Sources:

- <https://www.sec.gov/search-filings/edgar-application-programming-interfaces>
- <https://www.sec.gov/Archives/edgar/data/1326801/000132680113000003/fb-12312012x10k.htm>
- <https://s21.q4cdn.com/399680738/files/doc_financials/annual_reports/FB_2012_10K.pdf>
- <https://about.fb.com/news/2012/05/facebook-announces-pricing-of-initial-public-offering/>
- <https://investor.atmeta.com/investor-news/press-release-details/2022/Meta-Platforms-Inc.-to-Change-Ticker-Symbol-to-META-on-June-9/default.aspx>
- <https://www.sec.gov/Archives/edgar/data/1515964/000110465926085075/tm2620533d1_8k12b.htm>
- <https://www.nyse.com/api/nyseservice/v1/corpax/?action_date__gte=2026-07-17&action_date__lte=2026-07-22&page=1&page_size=100>
- <https://ftp.nyse.com/ShortData/Amexshvol/Amexshvol2026/Amexshvol202607/Amexshvol20260720.txt>

Artifacts: `scripts/audit_history_coverage_20261115.py`, `data/validation/history_coverage_20261115.json`, `docs/HISTORICAL_COVERAGE_EXPLAINED.md`, `docs/figures/historical_coverage_20261115.png`, `data/validation/history_coverage_primary_20261115`

## R000210: What actually changed in the promoted canonical release after the verified SEC intake, and how can the evidence be graphed without inflating company counts or inventing trading history?

**verified** · 2026-11-15 · Codex / promoted SEC integration report and scientific figure · live

Action: Implemented a promotion-gated report generator, independently compared main release tables with the archived baseline, checked earlier model/experiment and complete-SEC-run hashes, separated source and publisher-family support, and rendered a scientific two-panel figure. Added four focused guard/diff/date-point tests, performed visual QA, corrected a minor annotation overlap, and enforced strict JSON output. Recorded the concurrent event-snapshot reconciliation and deferred raw actions explicitly.

Outcome: Final promoted release contains 70,880 ticker–issuer periods and 56,096 symbols, both seven above baseline. All 70,873 prior segment/issuer anchors remain, with seven additions; 89 temporal keys were added and 82 replaced, and 93 retained anchors changed a temporal window or active flag. Profiles rise by two and former-name rows by eleven. FB starts on 18 rather than 17 May 2012. The final figure shows493/7/42 intake outcomes and nine primary observation points plus seven current points without connecting them into continuous histories. All266 archived earlier model/experiment files and the original complete SEC run remain unchanged. The153 concurrent raw actions are excluded pending separate verification.

Evidence: {"FB_start": {"after": "2012-05-18", "before": "2012-05-17"}, "core_data_writes_by_worker": 0, "event_snapshot_reconciliation": {"at_utc": "2026-11-15T03:52:23.449938+00:00", "baseline_event_rows": 354444, "candidate_identity_changed": false, "candidate_identity_recomputed": false, "candidate_identity_snapshot": "_event_index constructed before name enrichment; enrichment observed03:08:51UTC, before raw-event write03:31:50UTC", "candidate_release_event_strategy": "Use the explicit archived event snapshot consistently with reconstructed boundaries; preserve all newer raw events as pending separate verification.", "live_raw_event_path": "data/events/change_pages.parquet", "live_raw_event_sha256": "1a59d75eb3b97a3eb78cbb981ad3213025561c10d6fdf89ade45f5c5314941ea", "live_raw_event_sha256_at_report": "1a59d75eb3b97a3eb78cbb981ad3213025561c10d6fdf89ade45f5c5314941ea", "live_raw_file_must_remain_unchanged": true, "live_raw_matches_reviewed_archive_at_report": true, "mixed_final_event_rows_before": 354597, "pending_external_event_rows": 153, "pending_max_date": "2016-04-21", "pending_min_date": "2007-07-30", "quality_errors": 0, "quality_warnings": 140408, "reason": "Promotion preflight detected one unrelated concurrent raw-event append; no production release writes occurred."}, "figure_visual_review": {"at_utc": "2026-11-15T04:00:39.483598+00:00", "figure_path": "docs/figures/verified_sec_integration_20261115.png", "figure_sha256": "ed29e44cbcbe9141dc75b43e28166b8b2d09337f882c13e0fd3bd497d3362b77", "findings": "Both panels and every ticker/date label are legible. Footer/annotations separated after a small layout correction. Nine documentary points and seven current markers remain unconnected. Zero-based bars retain the493/7/42 scale.", "report_sha256": "1b0fa3fa974bc771d076701df13b21817a15c6e71f54a614aa36827f69add68c", "strict_metrics_JSON_passed": true, "visually_inspected": true}, "focused_tests_passed": 4, "identity_diff_summary": {"anchor_key_columns": ["ticker", "segment", "issuer_id"], "anchor_keys_added": 7, "anchor_keys_removed": 0, "anchor_keys_retained": 70873, "matched_anchor_field_changes": {"confidence": 115, "is_active": 28, "issuer_name": 89, "n_source_families": 3, "n_sources": 496, "scope": 54, "sec_type": 108, "sources": 496, "valid_from": 36, "valid_from_min": 38, "valid_to": 46, "valid_to_max": 55}, "matched_anchors_with_temporal_changes": 93, "period_key_columns": ["ticker", "issuer_id", "valid_from", "valid_to", "is_active"], "period_keys_added": 89, "period_keys_removed": 82, "period_keys_retained": 70791}, "new_model_fits_by_worker": 0, "preservation": {"baseline_files": 360, "changed": 0, "earlier_model_experiment_files_checked": 266, "original_complete_SEC_run_unchanged": true}, "quality": {"errors": 0, "generated_at": null, "passed": true, "warnings": 140408}, "strict_metrics_JSON": true, "support_counts": {"after": {"periods_by_family_count": {"1": 44177, "2": 15355, "3": 9095, "4": 2246, "5": 7}, "publisher_family_support_occurrences": 111191, "source_support_occurrences": 122186}, "before": {"periods_by_family_count": {"1": 44173, "2": 15352, "3": 9095, "4": 2246, "5": 7}, "publisher_family_support_occurrences": 111181, "source_support_occurrences": 121674}}, "totals": {"events": {"after": 354444, "before": 354058, "delta": 386}, "historical_evidence": {"after": 390578, "before": 390578, "delta": 0}, "identity": {"after": 70880, "before": 70873, "delta": 7}, "in_scope_issuer_ids": {"after": 20513, "before": 20508, "delta": 5}, "in_scope_symbols": {"after": 21136, "before": 21130, "delta": 6}, "nyse_nasdaq_stocks": {"after": 26318, "before": 26310, "delta": 8}, "sec_issuers": {"after": 66950, "before": 66948, "delta": 2}, "sec_name_history": {"after": 30545, "before": 30534, "delta": 11}, "tickers": {"after": 56096, "before": 56089, "delta": 7}}, "verification": {"accepted_by_primary_adjudication": 7, "accepted_by_profile": 493, "accepted_current_rows": 500, "changed_or_new_profile_rows": 237, "lead_rows": 542, "primary_filing_observation_points": 9, "quarantined_rows": 42}}

Limitations: ["Stored historical issuer IDs and mechanical scope changes are not a census of independent companies.", "Source-support occurrences overlap across periods; repeated SEC publications are not independent publisher votes.", "The seven additions have documentary/current observations, not independently authenticated first-trade dates or continuous security histories.", "The386-row stored-event difference is an export-snapshot alignment;153 separately captured raw actions remain unverified and outside this release.", "Transferred comparator rows cannot later be claimed as untouched external test cases.", "The figure/report concern data integration; new ML performance belongs to its separate registered experiment."]

Next step: Integrator should append this contribution and link the final report/figure with the separately reported ML results. Keep the pending153actions outside the promoted release until reviewed. A future pre-sorted name-index optimization requires explicit score/candidate-tie parity checks; do not change the completed reconstruction or consumed final evaluations.

Sources:

- <https://www.sec.gov/Archives/edgar/data/1326801/000132680113000003/fb-12312012x10k.htm>

Artifacts: `scripts/report_verified_sec_integration_20261115.py`, `tests/test_verified_sec_integration_report.py`, `docs/VERIFIED_SEC_INTEGRATION_20261115.md`, `docs/figures/verified_sec_integration_20261115.png`, `data/validation/verified_sec_integration_20261115/report_metrics.json`, `data/validation/verified_sec_integration_20261115/report_visual_review.json`, `data/validation/verified_sec_integration_20261115/report_tests.xml`

## R000211: Can the candidate remain scientifically coherent after a concurrent153row external event append without repeating the full issuer reconstruction?

**verified** · 2026-11-15 · Codex / independent concurrent-event snapshot reconciliation review · live

Action: Read-only review of archived/runtime/source hashes, append-only event differences and executed build ordering. Independently loaded the archived baseline event stores and reserialized normalized events using the release Parquet contract; checked exactcandidate hash parity, archived mixed-table binding, unchanged identity/ticker outputs and all8registered start constraints. No fullbuild, models, prediction or production-file mutation.

Outcome: Reviewed snapshot repair passes all12checks. Reconciled candidate events exactly match independent archived-baseline serialization (354444rows), while the original354597row mixed table remains archived against its completed receipt. Identity70880/tickers56096are byte-unchanged; all7observed-coverage floors and FBMay18pass, withno baseline ticker removed. The newer live change_pages file is153append-only symbol-change rows at exactSHA1a59d75..., retained pending separately. These events can enter boundary indexes, so no claim ofzerofutureeffect or latest-all-workspace ingestion is made.

Evidence: {"all8floors": [{"candidate_start_dates": ["2012-05-18"], "cik": "1326801", "kind": "primary_first_trading_day", "passes": true, "registered_date": "2012-05-18", "ticker": "FB"}, {"candidate_start_dates": ["2026-11-10"], "cik": "949858", "kind": "primary_filing_observation_start", "passes": true, "registered_date": "2026-11-10", "ticker": "QUIT"}, {"candidate_start_dates": ["2026-11-15"], "cik": "1812727", "kind": "current_observation_only", "passes": true, "registered_date": "2026-11-15", "ticker": "XGPU"}, {"candidate_start_dates": ["2026-11-12"], "cik": "2031009", "kind": "primary_filing_observation_start", "passes": true, "registered_date": "2026-11-12", "ticker": "CRMN"}, {"candidate_start_dates": ["2026-11-12"], "cik": "1462120", "kind": "primary_filing_observation_start", "passes": true, "registered_date": "2026-11-12", "ticker": "LOB.PRB"}, {"candidate_start_dates": ["2026-09-30"], "cik": "2115191", "kind": "primary_filing_observation_start", "passes": true, "registered_date": "2026-09-30", "ticker": "LOVIW"}, {"candidate_start_dates": ["2026-11-03"], "cik": "2131303", "kind": "primary_filing_observation_start", "passes": true, "registered_date": "2026-11-03", "ticker": "SCQCR"}, {"candidate_start_dates": ["2026-11-03"], "cik": "2131303", "kind": "primary_filing_observation_start", "passes": true, "registered_date": "2026-11-03", "ticker": "SCQCW"}], "checks": {"all8start_constraints_pass": true, "all_added_symbol_changes": true, "archived_original_mixed_events_bound_to_original_completed_receipt": true, "identity_unchanged_from_pre_reconciliation_completed_receipt": true, "new_live_raw_hash_matches_reconciliation_receipt": true, "no_baseline_tickers_removed": true, "old_event_hash_matches_initial_runtime_receipt": true, "only_live_event_file_changed": true, "quality_errors_zero_recorded": true, "raw_append_only_153": true, "reconciled_candidate_parquet_exact_serialized_SHA_matches_baseline_load_all": true, "tickers_unchanged_from_pre_reconciliation_completed_receipt": true}, "counts": {"added_records": 153, "affected_raw_symbols": 292, "affected_symbols_present_in_candidate": 206, "archived_mixed_event_rows": 354597, "baseline_normalized_all_event_rows": 354444, "baseline_raw_change_pages_rows": 9737, "identity_rows": 70880, "live_raw_change_pages_rows": 9890, "new_source_index_insertions_not_independent_facts": 306, "removed_records": 0, "ticker_rows": 56096}, "execution_timing_limit": "Progress log has no internal per-line timestamps. Exact execution-time bound relies on the integrator tool observation plus code ordering and filesystem metadata, not log timestamp reconstruction.", "full_builds_or_model_calls": 0, "production_writes": 0, "review": "data/validation/verified_sec_integration_20261115/event_snapshot_independent_review.json", "snapshot_hashes": {"archived_mixed_events": "98ef475fd84e5bc2903ed2e179ac47d7ecd8852b92bbe29a553a6e2e95824e47", "baseline_change_pages": "0d8f4ceffeedce0e77f92d7721c866024a96775949884674401991fd4a96bec1", "executed_build_code": "0fb773e1f3894262f876814a63fb7726c3660ee37e9b47ecae476af9ff91b34b", "independently_serialized_archived_normalized_events": "46d5bc3cae01cfa2562b731f4f8cbfcd5a9ab347265ac93b557c93699925a16b", "pending_live_change_pages": "1a59d75eb3b97a3eb78cbb981ad3213025561c10d6fdf89ade45f5c5314941ea", "reconciled_candidate_events": "46d5bc3cae01cfa2562b731f4f8cbfcd5a9ab347265ac93b557c93699925a16b", "unchanged_candidate_identity": "161018e0ff13b5a9eeb87976a54c9503a439fcc8d8033587f9dc83cbdc411084", "unchanged_candidate_tickers": "1b039e05b4fd5aafea7f56e74cde84d2b14da2bdafa0696302ffe5245b495077"}}

Limitations: ["Untimestamped progress log cannot alone establish exactreadtime; timing relies on recorded integrator tool observation before the external modification, executedcode order and filesystem metadata.", "153pending rows haveunknown external origin and are not independently primary-adjudicated or integrated into this identity snapshot.", "306source-level index insertions are not independent confirmations;206affected symbols appear in the candidate, and future boundary effects are not ruled out.", "Observed-coverage floors do not establish first trading dates; only the narrow FB first-trading constraint has that source meaning."]

Next step: Integrator may append this contribution and promote only the explicit archived-event snapshot after remaining checks. Keep the newer live event source at the exactwhitelistedhash, neveroverwrite it fromcandidateevents, and stop on any further unexpected input change.

Artifacts: `data/validation/verified_sec_integration_20261115/event_snapshot_independent_review.json`, `data/validation/verified_sec_integration_20261115/event_snapshot_reconciliation.json`, `data/validation/verified_sec_integration_20261115/event_snapshot_reconciliation_before/events.parquet`

## R000212: Can the 542 raw-symbol leads be verified and integrated while preserving historical uncertainty and consumed ML tests?

**implemented** · 2026-11-15 · Codex / verified integration and final publication · live

Action: Archived 360 preintegration files; verified native transfers; rebuilt an isolated candidate with partial SEC-family sources, profile/name updates, debt classification and explicit ticker/issuer start constraints. Added API start metadata, promotion guards, regression tests and saved-score reporting. Preserved a concurrent raw-event update and independently reconciled the candidate event export to its archived input snapshot before promotion. Ran the full release/report/test/package pipeline and reviewed three figures.

Outcome: Promoted 18 checked files. Main release: 70,880 ticker-issuer periods / 56,096 symbols. Admitted 500 current associations, including seven actually new canonical symbols, plus nine filing-date observations; 42 leads remain unresolved. Corrected FB first trading from 17 to 18 May 2012. All 649 tests pass, release invariants report 0 errors, and 266 old model/experiment files remain unchanged. The separate new XASE ML final remains immutable; no automatic model adoption or complete historical coverage is claimed.

Evidence: {"already_known_after_canonicalization": 530, "clarifies_prior_record": "R000202", "current_associations": 500, "executed_code_note": "Executed candidate code was archived. A later helper filter excludes undated OpenFIGI placements; independent upstream trimming removes the actual QUIT/XGPU undated rows in both versions, so that branch does not change admitted outputs. The event snapshot repair is explicit and does not claim latest all-workspace coverage.", "existing_deprecation_warnings": 20, "former_name_rows_added": 11, "full_original_sec_daily_runs_unchanged": true, "new_security_classes": {"common_share_names": 3, "preferred": 1, "right": 1, "warrants": 2}, "new_symbols": ["CRMN", "LOB.PRB", "LOVIW", "QUIT", "SCQCR", "SCQCW", "XGPU"], "offline_wheel_build_install": "PASS", "old_models_experiment_files_unchanged": 266, "preserved_failures": ["First preparation used Windows cp1252 for a UTF8 primary excerpt. Archived the partial unpromoted candidate, fixed explicit UTF8 reads and reran. No production writes or model fits occurred.", "Promotion guard detected one concurrent raw change_pages append of 153 actions. Live newer bytes and the original mixed candidate export were preserved. Independently serialized archived event snapshot now exactly matches the reconciled 354,444-row candidate export; identity/tickers remained unchanged. All eight date constraints pass. The exact newer raw hash was whitelisted against overwriting; 153 actions remain pending, with future boundary impact not ruled out."], "primary_filing_points": 9, "profiles_added": 2, "raw_spelling_leads": 542, "release_invariant_errors": 0, "release_warning_occurrences": 140408, "routine_checks_new_final_scores": 0, "routine_checks_real_model_fits": 0, "start_constraints_checked": 8, "synthetic_interval_cases": 300, "test_failures_errors": 0, "tests_passed": 649, "unresolved_leads": 42, "visual_QA": "Three scientific figures checked; initial publication review found 0 broken links among 69 local links."}

Limitations: ["History is reconstructed from sparse observations, filing-year proxies and uncertain placements; it is not exhaustive security history or investor-time availability.", "CIKs identify filers rather than every immutable security or economic continuity. Current rows do not inherit company IPO dates or former-name periods.", "Repeated SEC routes use the maximum family vote, not independent extra votes. Source agreement and internal invariants do not certify legal identity.", "The 153 concurrent raw actions remain pending and distinct from 42 unresolved ticker leads; the release uses its documented archived event snapshot.", "The XASE study is a different cohort from V1: 61 versus 59 source agreements on 65 rows is modest, its gain interval includes zero, the audit queue worsens and all rows remain REVIEW.", "Retrospective class/venue/name metadata and suspicious older OCR labels remain documented for future primary review; no trading-profit or automatic production reliability claim."]

Next step: Preserve consumed finals. Verify the 42 unresolved leads and 153 pending actions with attributed primary documents; review pre-EDGAR extraction artifacts and obtain fresh independently adjudicated cases before further model/policy selection.

Sources:

- <https://www.sec.gov/files/company_tickers_exchange.json>
- <https://www.sec.gov/search-filings/edgar-application-programming-interfaces>
- <https://www.nasdaqtrader.com/dynamic/symdir/nasdaqlisted.txt>
- <https://www.nasdaqtrader.com/dynamic/symdir/otherlisted.txt>
- <https://www.sec.gov/Archives/edgar/data/1326801/000132680113000003/fb-12312012x10k.htm>

Artifacts: `scripts/rebuild_verified_sec_20261115.py`, `scripts/run_verified_update_checks_20261115.py`, `scripts/verify_prior_experiments_20261115.py`, `scripts/refresh_verified_results_20261115.py`, `src/ticker_afterlife/start_constraints.py`, `src/ticker_afterlife/build.py`, `src/ticker_afterlife/api.py`, `src/ticker_afterlife/scope.py`, `tests/test_start_constraints.py`, `docs/RESULTS.md`, `docs/STATUS.md`, `docs/DATA_QUALITY.md`, `docs/AUDIT.md`, `docs/METHOD.md`, `docs/HISTORICAL_COVERAGE_EXPLAINED.md`, `docs/VERIFIED_SEC_INTEGRATION_20261115.md`, `data/validation/verified_sec_integration_20261115/baseline_manifest.json`, `data/validation/verified_sec_integration_20261115/prepare_failure_1.json`, `data/validation/verified_sec_integration_20261115/candidate_executed_code`, `data/validation/verified_sec_integration_20261115/promoted.json`, `data/validation/verified_sec_integration_20261115/event_snapshot_reconciliation.json`, `data/validation/verified_sec_integration_20261115/event_snapshot_independent_review.json`, `data/validation/verified_sec_integration_20261115/concurrent_event_update`, `data/validation/verified_sec_integration_20261115/latest_checks.json`, `data/validation/verified_sec_integration_20261115/prior_experiment_integrity.json`, `data/validation/verified_sec_integration_20261115/publication_review.json`, `data/release/verified_current_observations.csv`, `data/release/ticker_spelling_aliases.csv`, `data/release/primary_symbol_observation_points.csv`, `data/release/current_symbol_quarantine.csv`

## R000213: Can further live workspace updates be preserved without confusing them with the completed fixed release?

**verified** · 2026-11-15 · Codex / final snapshot boundary check · live

Action: A final raw-file hash check observed another append after the completed validation pipeline. Preserved a second full raw snapshot and compared exact row sets with the archived baseline and first concurrent version. Refreshed the integration report and added a dated observation note to the current results/audit.

Outcome: The raw action file grew from 9,890 to 9,895 rows, five additional rows and no removals. At the recorded observation there are 158 pending actions relative to the 9,737-row archived raw baseline: 153 originally detected plus five later. Both versions are preserved. The live file was never overwritten, and the promoted 354,444-row event snapshot, 70,880 identity periods, 500 current associations, 42 unresolved ticker leads, consumed ML scores and completed 649-test result remain unchanged.

Evidence: {"canonical_release_changes": 0, "initial_concurrent_snapshot_sha256": "1a59d75eb3b97a3eb78cbb981ad3213025561c10d6fdf89ade45f5c5314941ea", "later_file_mtime_utc": "2026-11-15T04:06:09.287736+00:00", "later_observed_at_utc": "2026-11-15T04:12:05.643710+00:00", "later_snapshot_sha256": "69fa7211eb5185ee972f97c9439d4a19893b7a4d77e9c5a513012b34e5c9b99e", "model_fits_or_scores": 0, "new_since_first_concurrent_snapshot": 5, "pending_at_observation": 158, "pipeline_finished_at_utc": "2026-11-15T04:05:50.113466+00:00", "removed_rows": 0}

Limitations: ["The producer is unattributed; file modification/retrieval clocks are not source-publication dates.", "Live inputs can continue changing. The release claims its explicitly validated snapshot, not every latest workspace input. Pending actions require separate verification and may affect future boundaries."]

Next step: Verify the separately preserved pending action claims in a new snapshot/version; do not silently fold them into this consumed release or refit its finals.

Artifacts: `data/validation/verified_sec_integration_20261115/latest_pending_raw_observation.json`, `data/validation/verified_sec_integration_20261115/concurrent_event_update/later_observed/manifest.json`, `data/validation/verified_sec_integration_20261115/concurrent_event_update/later_observed/change_pages.parquet`, `data/validation/verified_sec_integration_20261115/concurrent_event_update/later_observed/pending_vs_baseline.csv`, `docs/RESULTS.md`, `docs/VERIFIED_SEC_INTEGRATION_20261115.md`, `docs/AUDIT.md`

## R000214: Which of the exact158 pending historical secondary actions have primary support, and can their effective dates safely constrain identity history?

**verified** · 2026-11-15 · Codex / independent pending historical events audit · live

Action: Audited the fixed continuation snapshot and consumed release; traced every pending action to parsed archive receipts; re-fetched bounded public sources with standard-library verified TLS; independently parsed original FINRA fields; compared literal archived StockAnalysis JSON; adjudicated issuer, fund, venue and when-issued cases; wrote separate transfers, constraints, source-policy proposal and evidence-gate tests. No canonical ingestion, model fit, prediction or new ML score inspection.

Outcome: All158 have dispositions.44 downloadable-primary actions comprise42 FINRA actions and2 issuer-filing corrections;42 action triples already exist in the consumed release and only LRW/TBI2007-12-18 and APAT/CLFD2008-01-02 are new triples. Native FINRA corrects HECC/HECCQ fromApr18 toApr15,2016. All100 pending StockAnalysis triples reproduce literal archived provider fields; primary examples expose later-symbol substitution and date errors. Proposed narrow quarantine covers1944 consumed-release/2044 raw StockAnalysis actions while preserving discovery evidence and other routes. Eight browser-primary adjudications remain separately qualified;93 StockAnalysis and13 other secondary rows remain unresolved after explicit decisions.

Evidence: {"all7_integrity_checks_pass": true, "artifact_manifest": "data/validation/pending_events_round2_20261115/artifact_manifest.json", "download_attempts": 37, "downloaded_payload_bytes": 2312298, "exchange_authored_syndicated_copies": 1, "focused_tests_passed": 5, "input_sha256": "1bbc9fede436dee96771ae68de3f46f7b4f9bc391a3d79b10760d7fc44ac5cc4", "primary_browser_access_is_not_raw_native_file_download": true, "primary_payloads_publisher_hosted": 20, "secondary_payloads": 2, "summary": {"accepted_primary_transfer_rows": 44, "canonical_writes": 0, "failed_downloads": 14, "history_constraints": 2, "issuer_filing_transfer_rows": 2, "model_fits_or_scores": 0, "native_finra_transfer_rows": 42, "pending_literal_secondary_reproduced": 100, "pending_rows": 158, "primary_download_successes": 23, "recorded_at_utc": "2026-11-15T04:43:27.184686+00:00", "registry_status_counts": {"primary_browsed_exact_fund_outside_operating_stock_scope": 1, "primary_browsed_exact_when_issued_to_regular_way": 1, "primary_browsed_supported_schedule_plus_current_symbol_observation": 1, "primary_contradicted_destination_and_date": 3, "primary_contradicted_destination_and_unsettled_trading_clock": 1, "primary_exact_browsed_common_stock_venue_change": 1, "primary_exact_redundant": 41, "secondary_date_contradicted_primary_corrected": 3, "secondary_only_unresolved": 13, "secondary_provider_action_unconfirmed": 93}, "transfer_exact_actions_already_in_consumed_release": 42}}

Limitations: ["All158 are structurally audited; many individual histories still lack primary adjudication. A primary policy quarantine is not a claim that every provider row is false.", "42/44 accepted actions are already exact triples in the consumed release; repeated source routes do not constitute independent ground truth or new companies.", "CIKs bind filers, not every immutable security or fund series. FINRA suffix/status actions are not unrelated-issuer reassignment labels.", "SEC direct-byte403 and DTCC404 failures retained; eight primary browser fact records have no full-native-file SHA and no automatic exact transfer.", "CIPH legal name and trading clocks remain distinct and unresolved in this batch; no exact trading boundary emitted.", "The downloaded NYSE Arca DWPP document establishes unlisted trading privileges, not the primary listing venue.", "No new authenticated S fiche scan obtained; suspicious older labels remain unresolved.", "Initial PDF text display failed under Windows default encoding after extraction; corrected explicit UTF8 read, with no data or source modification."]

Next step: Integrator may intake only the explicit primary transfer and narrow common-stock constraints; keep source-level StockAnalysis action uncertainty and exact pending EOD quarantines separate, preserve raw bytes and consumed experiments, and rerun release invariants/reports after isolated integration.

Sources:

- <https://otce.finra.org/otce/assets/archives/otcDailyList/Daily_List_2011.zip>
- <https://otce.finra.org/otce/assets/archives/otcDailyList/DL_04142016.txt>
- <https://investor.trueblue.com/sec-filings/all-sec-filings/content/0001104659-07-089827/0001104659-07-089827.pdf>
- <https://ir.seeclearfield.com/sec-filings/all-sec-filings/content/0001157523-08-010045/0001157523-08-010045.pdf>
- <https://web.archive.org/web/20211027173033id_/https://stockanalysis.com/actions/changes/2007/>
- <https://www.sec.gov/Archives/edgar/data/841071/000106299313002153/exhibit99-5.htm>
- <https://www.nasdaqtrader.com/TraderNews.aspx?id=ETA2017-155>
- <https://www.nyse.com/publicdocs/nyse/markets/nyse-arca/rule-interpretations/2017/RB-17-107.pdf>

Artifacts: `scripts/verify_pending_events_round2_20261115.py`, `tests/test_pending_events_round2_20261115.py`, `data/validation/pending_events_round2_20261115/report.md`, `data/validation/pending_events_round2_20261115/event_registry.csv`, `data/validation/pending_events_round2_20261115/accepted_primary_event_transfer.csv`, `data/validation/pending_events_round2_20261115/narrow_history_constraints.json`, `data/validation/pending_events_round2_20261115/primary_browsed_adjudications.json`, `data/validation/pending_events_round2_20261115/source_policy_proposal.json`, `data/validation/pending_events_round2_20261115/literal_secondary_claim_audit.json`, `data/validation/pending_events_round2_20261115/public_source_manifest.json`, `data/validation/pending_events_round2_20261115/artifact_manifest.json`

## R000215: Can the42 remaining SEC symbol leads be resolved with primary issuer/security/venue evidence without turning scheduled actions or current metadata into historical trading truth?

**verified** · 2026-11-15 · Codex / quarantine round-two primary verification · live

Action: Reviewed all42 leads/31nativefilers; reused hashed native profiles and6prior filings; collected73bounded new primary/reference responses; parsed registered-security tables and own-fund listing statements; separated current observations, isolated dated symbol points, scheduled and completed listing claims; fixed explicit unit composition classification with regression tests.

Outcome: Staged39current associations (37known symbols plusTORXF/GLLD),64isolated primary symbol points and13document-level listing/action claims. KPTIQ,KNRXF,ABGC remain unresolved. No canonical ingestion or model fits/scores occurred.

Evidence: {"HTTP200": 77, "TexasCapital_transfer_publication_date": "2026-11-09", "accepted_current": 39, "accepted_security_types": {"CS": 1, "NOTE": 1, "PFD": 21, "UNIT": 3, "WARRANT": 13}, "accepted_unique_native_CIKs": 28, "accepted_venues": {"NYSE American": 34, "NYSE Arca": 1, "OTC": 1, "TXSE": 3}, "audited": 42, "canonical_mutations": 0, "completed_CFR_transfer_date": "2026-11-12", "completed_TexasCapital_symbol_change_date": "2026-11-09", "completed_TexasCapital_transfer_date": "2026-10-08", "contrary_native_cover": "TexasCapital13NovemberSECcoverretainsTCBIPRB; rawclaimnotrewritten", "directory_creation_line_original_timezone_unspecified": "File Creation Time: 1113202621:31||||||", "download_receipts": 79, "downloaded_bytes": 84326179, "focused_tests_passed": 19, "model_fits_scores": 0, "native_CIKs": 31, "new_network_responses": 73, "new_symbols": ["TORXF", "GLLD"], "primary_listing_action_claims": 13, "primary_observation_points": 64, "reused_native_profiles": 31, "reused_original_primary_filings": 6, "same_SEC_family_not_independent_gold": true, "same_publisher_note": "SECcurrentfeed/profile/filing routes are same-publisher provenance. Exchange listing claims do not supply independentCIK labels.", "source_failures": ["OCC60193direct403", "EnergyTransferpreferred-distributionpage403"], "stage_invariants_passed": 11, "symbols_with_primary_points": 39, "unresolved": ["KPTIQ", "KNRXF", "ABGC"]}

Limitations: ["Current source observations are not exact first trading dates or full continuous historical intervals. All dated symbol rows are isolated points.", "TORXFplannedNYSEmove17Novemberisfutureasof15November; do notbackdateNYSETXR. GLLD2023notesettlementdoesnotdateitsnewticker.", "FcodeTXSEmeaningonlyscopedtoNovember2026sources; NYSETexasisdistinctM. GenericdirectorydocumentationomitsF.", "CFRcalendar-dateexecutionhasprimaryexchangeevidence; issuer/exchangeoperationaltimingwordingdifferssointradaytimeunresolved. ETSeriesIexactcompletedOct5dateisnotforced.", "KPTIQandKNRXFOTCassociationsremainunconfirmed; ABGCisprospectiveIPO. Two403responsesarepreservedaccessfailures.", "Thirteenactionclaimsincludeoverlappingsourcesandproposals; noneautomaticallyingested. NativeCIKsourceagreementisnotindependentlegal/securitygold."]

Next step: Integrator can promote the39current rows and64separate primary observations through a guarded partial-source rebuild, retaining three unknowns and dated listing/action provenance. Preserve old500 observations and consumed ML experiments; fresh review-prioritization ML must use its own prospectively frozen protocol.

Sources:

- <https://www.sec.gov/search-filings/edgar-application-programming-interfaces>
- <https://www.nasdaqtrader.com/dynamic/symdir/otherlisted.txt>
- <https://www.txse.com/press/texas-stock-exchange-celebrates-transfer-of-cullen-frost-s-primary-listing>
- <https://www.txse.com/press/texas-stock-exchange-celebrates-transfer-of-texas-capital-s-primary-listing>
- <https://www.sec.gov/Archives/edgar/data/927971/000121465926013956/i114262424b2.htm>
- <https://www.sec.gov/Archives/edgar/data/1561540/000106299326005869/exhibit99-1.htm>
- <https://www.sec.gov/Archives/edgar/data/1982960/000149315226051607/ex99-1.htm>

Artifacts: `scripts/verify_quarantine_round2_20261115.py`, `src/ticker_afterlife/quarantine_review.py`, `src/ticker_afterlife/sec_additions.py`, `tests/test_quarantine_review.py`, `data/validation/quarantine_round2_20261115/report.md`, `data/validation/quarantine_round2_20261115/transfer_manifest.json`, `data/validation/quarantine_round2_20261115/collection_manifest.json`, `data/validation/quarantine_round2_20261115/per42_audit.csv`, `data/validation/quarantine_round2_20261115/accepted_current_observations.csv`, `data/validation/quarantine_round2_20261115/primary_symbol_observation_points.csv`, `data/validation/quarantine_round2_20261115/dated_listing_observations.csv`, `data/validation/quarantine_round2_20261115/primary_listing_actions.csv`, `data/validation/quarantine_round2_20261115/unresolved_leads.csv`

## R000216: How can primary additions and secondary-source corrections be integrated without backdating identities, counting repeated publishers as independent, or modifying consumed ML tests?

**implemented** · 2026-11-15 · Codex / root integration · live

Action: Captured a414-file immutable baseline and exact158-event pending snapshot; built an isolated candidate from those event/raw inputs. Added source-family aliases for two partial SEC observation sources, a narrow StockAnalysis retrospective-action uncertainty policy, exact58pending-EOD uncertainty keys, separate primary-action transfer, dated venue observations and announcement/execution clocks. Inspected two stored microfiche disclosure covers and excluded fiscal-year/SIC headers from both issuer-claim and historical-sighting paths while retaining original extractions. Optimized deterministic name search by presorting tokens and caching only unfiltered lexical results; compared candidate ordering and scores to saved original implementation.

Outcome: All42 and158 input rows have explicit audit outcomes. Candidate preparation binds39 accepted current associations,64 isolated filing observations,44primary actions,3unresolved leads,2new symbols and2quarantined OCR header rows. Current SEC daily universe and prior experiment bytes remain protected. NameIndex parity audit passes10830current-signature cached cases plus40native ordered-candidate comparisons and300random score checks; sampled40-query cold lookup improved8.995fold without a changed match. No new ML reviewer fit or old final rescoring in this root work.

Limitations: ["The two fiche records were inspected from stored OCR cover bytes, not newly authenticated scans; their issuer/ticker text is not silently corrected.", "Unknown secondary claims remain discovery evidence. Quarantine is not a claim that all2044StockAnalysis rows are false.", "Current/filing observations do not establish full security lifetimes, first executions, uninterrupted trading or investor-time availability. Issuer identity and dated venue evidence remain distinct.", "The name-search timing is a small deterministic performance sample, not an ML accuracy claim."]

Next step: Finish isolated quality and independent review before guarded promotion; complete the prospectively registered new review-priority experiment, full tests and saved-results reporting.

Sources:

- <https://archive.org/details/micro_IA41159612_0338>
- <https://archive.org/details/micro_IA41159612_0406>

Artifacts: `scripts/rebuild_round2_20261115.py`, `src/ticker_afterlife/build.py`, `src/ticker_afterlife/events.py`, `tests/test_fiche_header_quality.py`, `tests/test_secondary_event_policy.py`, `tests/test_name_index_parity.py`, `data/validation/continuation_round2_20261115/baseline_manifest.json`, `data/validation/continuation_round2_20261115/prepared.json`, `data/validation/continuation_round2_20261115/performance/name_index_parity.json`

## R000217: Can the isolated round-two integration preserve immutable inputs and consumed experiments while admitting only bounded primary observations and verified action dates?

**verified** · 2026-11-15 · Codex / independent round-two integration review and targeted boundary guard · live

Action: Independently reviewed the root driver, event normalization, family voting, all414 archived input hashes, transfer/native-document hashes, precise pending-source quarantine, source clocks and guarded promotion. Found early current-ticker back-projection; at integrator request implemented a narrow primary_symbol_transition lower-bound kind and15 meaningful parameterized regression cases. Integrator stopped the initial unpromoted candidate, preserved the old prepared receipt, added two bound action observations/floors and restarted. Captured50 Python code files after restart and explicitly recorded timing/attestation, then bound the omitted immutable release/state read inputs.

Outcome: All28 preparation/policy checks pass. Exactly2044 StockAnalysis claims plus58 exact pending EOD claims become unconfirmed and produce no boundary-index entries;7793 other change_pages rows retain event type.44 primary actions remain exact and source-byte-bound, without issuer voting.39accepted/3unresolved current leads and64 filing-point receipts reconcile. FullSECdaily state and archived profiles remain unchanged; repeated SEC routes are one publisher vote. CLFD/796505 and TBI/768899 now receive strict primary transition floors plus two exact action observations before reconstruction. Final quality,12floor results and candidate counts remain required before promotion.

Evidence: {"archived_input_files": 414, "canonical_writes_by_reviewer": 0, "captured_code_files": 50, "focused_constraint_event_fiche_tests_passed": 34, "independent_review_sha256": "c2519af7c06e2d74d565e78ec72150eceb19c100dddf1ecd445ecde21d35d5ee", "model_fits_predictions_or_new_score_reads": 0, "new_transition_guard_parameterized_cases": 15, "preparation_policy_checks_passed": 28, "prepared_sha256": "ef2a480b45d493e811a429ac7503a6ddceb45f55f6095284f0d98d3bd1c158f7", "total_checks": 28}

Limitations: ["The code snapshot is post-launch and tied to the integrator statement that it matches the restarted process; it is not a fabricated pre-launch timestamp.", "The independent review establishes preparation, provenance and policy behavior, not completed candidate quality or complete historical accuracy.", "A mutable name-to-CIK cache may be extended by the builder and is separated from immutable primary source inputs.", "CIKs identify filers; event routes do not create additional issuer votes or certify immutable security identity.", "Promotion still requires passing quality, all12date floors, the exact expected new-symbol set and unchanged immutable inputs/old experiments."]

Next step: Finish the restarted isolated reconstruction, compare final outputs to the registered floors and quality guards, preserve raw concurrent stores, then promote only guarded outputs and rerun publication/tests.

Sources:

- <https://investor.trueblue.com/sec-filings/all-sec-filings/content/0001104659-07-089827/0001104659-07-089827.pdf>
- <https://ir.seeclearfield.com/sec-filings/all-sec-filings/content/0001157523-08-010045/0001157523-08-010045.pdf>

Artifacts: `src/ticker_afterlife/start_constraints.py`, `tests/test_primary_symbol_transition_constraints.py`, `data/validation/continuation_round2_20261115/independent_review.json`, `data/validation/continuation_round2_20261115/executed_code_inputs.json`, `data/validation/continuation_round2_20261115/code_snapshot`, `data/validation/continuation_round2_20261115/prepared_before_primary_transition_floors.json`

## R000218: Are45 old current security types wrong because component warrants/rights were mistaken for the unit package?

**verified** · 2026-11-15 · Codex / independent unit security classification audit · live

Action: Read-only join of the frozen old500-association table to the stored native NasdaqTrader otherlisted payload, using explicit Units-each-consisting security titles; independently rechecked every ticker/CIK against original native SEC submissions JSON and source hashes. Saved a new bounded correction transfer, source manifest and reproducible script without editing old sources, models or candidate files.

Outcome: Exactly45 current associations are units:30 previously labeled WARRANT and15 RIGHT. All45 native directory rows have ETF=N and TestIssue=N, all native filer CIKs/ticker arrays match, all7 source-integrity checks pass, and every observation date/ticker/CIK remains unchanged. These are45 type corrections, not45 new firms or newly established listing dates.

Evidence: {"checks": {"all_corrected_to_UNIT": true, "all_explicit_unit_titles": true, "all_native_CIKs_match": true, "every_frozen_input_hash_still_matches": true, "exact45_rows": true, "not_ETF_or_test_issue": true, "old_labels_only_warrant_or_right": true}, "model_fit_predict_score_calls": 0, "native_CIKs": 44, "network_requests": 0, "old_files_rewritten": 0, "old_types": {"RIGHT": 15, "WARRANT": 30}, "preserved_implementation_failure": "Initial independent merge used default suffixes and failed before emitting any correction. Explicit native-field suffix handling fixed the merge; no source bytes changed.", "rows": 45, "source_counts": {"otherlisted": 45}, "source_manifest": "data/validation/unit_classification_round2_20261115/independent_unit_audit.json", "transfer_sha256": "c3752257e189c0a7cf62a328eb261085446f36d74bb89593d6f0539adcfd8c18"}

Limitations: ["Directory titles establish security packaging in this observation, not exact issuance/trading dates or immutable security identity.", "The original493/500-row source files and consumed experiments remain unchanged. Corrections are a new versioned transfer.", "SEC and Nasdaq are attributed native sources, not independent legal ground truth for every economic continuity question.", "Native directory snapshot and retrieval dates are observations, not first trading dates. Corrections apply only to named old current-observation rows; historical raw source types are preserved."]

Next step: Integrator may apply these exact45 type corrections to a versioned isolated candidate and rerun reconstruction, then independently verify final latest metadata, scope and unchanged ticker/CIK/date fields before promotion.

Sources:

- <https://www.nasdaqtrader.com/dynamic/symdir/otherlisted.txt>
- <https://www.sec.gov/search-filings/edgar-application-programming-interfaces>

Artifacts: `scripts/audit_unit_classification_round2_20261115.py`, `data/validation/unit_classification_round2_20261115/primarydatedcorrections.csv`, `data/validation/unit_classification_round2_20261115/independent_unit_audit.json`, `data/validation/unit_classification_round2_20261115/report.md`

## R000219: Can a dedicated supervised reviewer improve source-disagreement discovery at a fixed record-check budget on untouched historical target families?

**implemented** · 2026-11-15 · Codex / registered audit-priority V3 experiment · live

Action: After independent protocol review and explicit integrator authorizations, fitted exactly three registered reviewers, selected the tree and ambiguity comparator on DEV, and evaluated the locked final with all three predeclared baselines. Disclosed and preserved a first-attempt NumPy-evidence CSV export failure; performed one explicitly authorized exact deterministic recovery with score checkpoint first. Replayed saved arithmetic, rendered/visually inspected the graph and preserved all frozen code and prior finals.

Outcome: On 345 new historical underspecified queries in 239 families, the ML reviewer finds10of31source-CIK mismatches in20record checks, versus8for the DEV-selected ambiguity rule,9for low-confidence and8for composite conflict. Its queue spans14families. The primary two-record gain has a descriptive family-bootstrap interval[-1,+9], including zero; low-confidence has higher AP than ML. This is a modest source-check result without legal-error proof or operational adoption.

Evidence: {"DEV_baselines": [{"metrics": {"all_queries": 242, "assigned": 242, "assigned_review_slots": 20, "average_precision_assigned": 0.37252004383555554, "candidate_coverage": 0.9214876033057852, "distinct_families_reviewed": 16, "mandatory_review_slots": 0, "mandatory_unassigned": 0, "random_expected_mismatches_same_mandatory_cost": 1.9834710743801653, "review_budget": 20, "source_mismatch_recall_at20": 0.2916666666666667, "source_mismatches": 24, "source_mismatches_found": 7, "target_families": 185}, "name": "low_confidence"}, {"metrics": {"all_queries": 242, "assigned": 242, "assigned_review_slots": 20, "average_precision_assigned": 0.28862662041853854, "candidate_coverage": 0.9214876033057852, "distinct_families_reviewed": 16, "mandatory_review_slots": 0, "mandatory_unassigned": 0, "random_expected_mismatches_same_mandatory_cost": 1.9834710743801653, "review_budget": 20, "source_mismatch_recall_at20": 0.375, "source_mismatches": 24, "source_mismatches_found": 9, "target_families": 185}, "name": "ambiguity"}, {"metrics": {"all_queries": 242, "assigned": 242, "assigned_review_slots": 20, "average_precision_assigned": 0.3000558475791263, "candidate_coverage": 0.9214876033057852, "distinct_families_reviewed": 18, "mandatory_review_slots": 0, "mandatory_unassigned": 0, "random_expected_mismatches_same_mandatory_cost": 1.9834710743801653, "review_budget": 20, "source_mismatch_recall_at20": 0.20833333333333334, "source_mismatches": 24, "source_mismatches_found": 5, "target_families": 185}, "name": "composite_conflict"}], "DEV_options": [{"metrics": {"all_queries": 242, "assigned": 242, "assigned_review_slots": 20, "average_precision_assigned": 0.32794534116360663, "candidate_coverage": 0.9214876033057852, "distinct_families_reviewed": 18, "mandatory_review_slots": 0, "mandatory_unassigned": 0, "random_expected_mismatches_same_mandatory_cost": 1.9834710743801653, "review_budget": 20, "source_mismatch_recall_at20": 0.2916666666666667, "source_mismatches": 24, "source_mismatches_found": 7, "target_families": 185}, "model": "model_LR_C0.1.json", "option": "LR_C0.1", "parity": 1.1102230246251565e-16}, {"metrics": {"all_queries": 242, "assigned": 242, "assigned_review_slots": 20, "average_precision_assigned": 0.2885070248213115, "candidate_coverage": 0.9214876033057852, "distinct_families_reviewed": 18, "mandatory_review_slots": 0, "mandatory_unassigned": 0, "random_expected_mismatches_same_mandatory_cost": 1.9834710743801653, "review_budget": 20, "source_mismatch_recall_at20": 0.2916666666666667, "source_mismatches": 24, "source_mismatches_found": 7, "target_families": 185}, "model": "model_LR_C1.json", "option": "LR_C1", "parity": 1.1102230246251565e-16}, {"metrics": {"all_queries": 242, "assigned": 242, "assigned_review_slots": 20, "average_precision_assigned": 0.3303036090469246, "candidate_coverage": 0.9214876033057852, "distinct_families_reviewed": 17, "mandatory_review_slots": 0, "mandatory_unassigned": 0, "random_expected_mismatches_same_mandatory_cost": 1.9834710743801653, "review_budget": 20, "source_mismatch_recall_at20": 0.4166666666666667, "source_mismatches": 24, "source_mismatches_found": 10, "target_families": 185}, "model": "model_TREE_D3_L10.json", "option": "TREE_D3_L10", "parity": 0.0}], "cohort_counts": {"development": {"CIKs": 186, "assigned": 242, "by_era": {"2003-2009": 168, "2010-2016": 74}, "candidate_coverage": 0.9214876033057852, "families": 185, "queries": 242, "source_errors": 24, "unassigned": 0}, "purged_development": {"CIKs": 35, "assigned": 50, "by_era": {"2003-2009": 29, "2010-2016": 21}, "candidate_coverage": 1.0, "families": 35, "queries": 50, "source_errors": 1, "unassigned": 0}, "purged_train": {"CIKs": 273, "assigned": 374, "by_era": {"2003-2009": 251, "2010-2016": 123}, "candidate_coverage": 0.9572192513368984, "families": 273, "queries": 374, "source_errors": 23, "unassigned": 0}, "test": {"CIKs": 242, "assigned": 345, "by_era": {"2003-2009": 215, "2010-2016": 130}, "candidate_coverage": 0.9478260869565217, "families": 239, "queries": 345, "unassigned": 0}, "train": {"CIKs": 405, "assigned": 543, "by_era": {"2003-2009": 350, "2010-2016": 193}, "candidate_coverage": 0.9208103130755064, "families": 404, "queries": 543, "source_errors": 58, "unassigned": 0}}, "final_metrics": {"ambiguity": {"all_queries": 345, "assigned": 345, "assigned_review_slots": 20, "average_precision_assigned": 0.328313197214105, "candidate_coverage": 0.9478260869565217, "distinct_families_reviewed": 13, "mandatory_review_slots": 0, "mandatory_unassigned": 0, "random_expected_mismatches_same_mandatory_cost": 1.7971014492753623, "review_budget": 20, "source_mismatch_recall_at20": 0.25806451612903225, "source_mismatches": 31, "source_mismatches_found": 8, "target_families": 239}, "composite_conflict": {"all_queries": 345, "assigned": 345, "assigned_review_slots": 20, "average_precision_assigned": 0.26022335819883896, "candidate_coverage": 0.9478260869565217, "distinct_families_reviewed": 15, "mandatory_review_slots": 0, "mandatory_unassigned": 0, "random_expected_mismatches_same_mandatory_cost": 1.7971014492753623, "review_budget": 20, "source_mismatch_recall_at20": 0.25806451612903225, "source_mismatches": 31, "source_mismatches_found": 8, "target_families": 239}, "low_confidence": {"all_queries": 345, "assigned": 345, "assigned_review_slots": 20, "average_precision_assigned": 0.4294103207289285, "candidate_coverage": 0.9478260869565217, "distinct_families_reviewed": 16, "mandatory_review_slots": 0, "mandatory_unassigned": 0, "random_expected_mismatches_same_mandatory_cost": 1.7971014492753623, "review_budget": 20, "source_mismatch_recall_at20": 0.2903225806451613, "source_mismatches": 31, "source_mismatches_found": 9, "target_families": 239}, "review_ML": {"all_queries": 345, "assigned": 345, "assigned_review_slots": 20, "average_precision_assigned": 0.37336393749621766, "candidate_coverage": 0.9478260869565217, "distinct_families_reviewed": 14, "mandatory_review_slots": 0, "mandatory_unassigned": 0, "random_expected_mismatches_same_mandatory_cost": 1.7971014492753623, "review_budget": 20, "source_mismatch_recall_at20": 0.3225806451612903, "source_mismatches": 31, "source_mismatches_found": 10, "target_families": 239}}, "final_prediction_attempts": 2, "fixed_linker_fits": 0, "frozen_name_pair_feature_inferences": 111964, "hashes": {"completed.json": "e4f162dc209a8f2c3fcabe58a837239602816b0eb3c865bc78a315c950c02fe9", "decision.json": "4f6a2672ea7d5f8bb748110166be4db803b5491bbc7d486d141c3c6e66514c34", "execution_recovery_addendum.md": "109fe034bba25e75e36ea3593d02ab86c510585de42836c29c705d33ff4a78a3", "figures/audit_priority_v3_results.png": "eb40ab8e3f5dd277f81f6c6d5cc70b19a26cab64a3c8b12759635e1131b0dbfc", "final_saved_scores.parquet": "d7c0ce2f5962cfc3324711db0357ec5a968f30602831092384a332aa7516a80e", "freeze.json": "de9e96d93d64bf4187144f28936c0148cb39843cc3a8d72d311ac1bd3fc24fb3", "model_TREE_D3_L10.json": "210e011f36963902f0295cf3bd26e5309e3d461d8cfd25d1b6d611d2a0f29ad3", "recover_final_export.py": "e0605a4a34ceb3d6cc8647af52f1bb20a3b904d5f114ccec7f663059aaa5fc56", "recovery_prediction_receipt.json": "e15d9207dfd1e496e1de1b4d2e481540e342ce7ee2fec527a2dffab47e4693ce", "recovery_started.json": "f2f45be9f1b05f07b412b52f9d051bef20d04a2c4e6aa1070b869100f24cea3c", "summary.json": "f2a2a93f5a2839060054fda291c2ff35c6f66ded6b5de2e438d3e08ec20aab4b"}, "lost_prediction_attempts": 1, "no_outcomes_surfaced_before_recovery": true, "paired_review_yield_difference": {"descriptive95pct": [-1.0, 9.0], "family_resamples": 500, "point": 2}, "recovery_prediction_receipt": {"at": "2026-11-15T05:02:59.483781+00:00", "completed_score_checkpoints": 1, "decision_sha256": "4f6a2672ea7d5f8bb748110166be4db803b5491bbc7d486d141c3c6e66514c34", "final_prediction_attempts": 2, "freeze_sha256": "de9e96d93d64bf4187144f28936c0148cb39843cc3a8d72d311ac1bd3fc24fb3", "lost_attempts": 1, "model_or_option_changes": 0, "model_sha256": "210e011f36963902f0295cf3bd26e5309e3d461d8cfd25d1b6d611d2a0f29ad3", "reviewer_refits": 0, "score_checkpoint_sha256": "d7c0ce2f5962cfc3324711db0357ec5a968f30602831092384a332aa7516a80e", "score_vector_sha256": {"ambiguity": "fe273b66ae830b10e66b00a872e007907fa58426c2e087bd58b9ec5c292d54d3", "composite_conflict": "adc5666126deb18458eced9b7487c7dee1e488e28fea9e83cf0d4c749b38ec1a", "low_confidence": "1982f8e940ac2b5e975f5232e07e7d00a7843c7de85022456e7745d3d718313e", "review_ML": "b493ce6a7c4559cd8df7d3bd070811fc33b472d28606ec0a71e26697b7fdbc6b"}, "statistically_distinct_final_experiments": 1, "test_feature_matrix_sha256": "cc3e46d2410c01fbfbbaea2c88c2899d9e681cf6a95de8f85d4fcf04b81dd219", "test_query_order_sha256": "c6fa519462d9a01ceec142e9a9f1092df7783bd09c5a2704363acbc332014fef", "test_rows": 345}, "refits_or_selection_changes_after_DEV": 0, "registered_reviewer_fits": 3, "review_budget_unit": "20 records; distinct families reported separately; mandatory unassigned reviews consume the same slots with no error credit. No unassigned rows occur in this final.", "scope": "Native market stocks; type and venue blank; only 2003-2016 era rows. No CS/ADR/OTC or operating-company census inference.", "selected_baseline": "ambiguity", "selected_reviewer": "TREE_D3_L10", "statistically_distinct_final_experiments": 1, "verification": {"canonical_mutations_by_this_worker": 0, "focused_tests_passed_without_fitting": 12, "frozen_code_files_unchanged": 13, "graph_visually_inspected": true, "preserved_prior_files": 303, "replay_new_scores": 0, "saved_replay_passed": true}}

Limitations: ["Source-CIK disagreement is weaker than independent primary legal/security-error adjudication. Ten records found do not mean ten proven legal errors.", "Twenty checked records cover14ML families, not20independentcompanies. Known cached alias/family closure does not prove complete ultimate-parent independence.", "The gain interval includes zero, and low-confidence AP is higher than ML AP. No broad superiority or adoption is established.", "The historical blank-type/venue population differs from consumed V1/V2 cohorts; their review yields are not before/after comparators.", "Native vendor date lookups and current/former SEC names are retrospective context, not original publication or exchange-effective history.", "The first final execution lost unsaved predictions at CSV export; recovery required a second identical computational prediction attempt. Both attempts and the authorization are retained rather than claiming a single computation.", "Pending events, quarantined leads and evolving canonical updates were not automatic ML labels or additions to the frozen source inputs."]

Next step: Integrator may append preparation/completed records after final checks and publish the bounded source-check findings. Preserve this final and all model choices. Further improvements require new independent primary error labels and a newly registered untouched cohort; no retuning on these queues.

Sources:

- <https://massive.com/docs/rest/stocks/tickers/all-tickers>
- <https://www.sec.gov/search-filings/edgar-application-programming-interfaces>

Artifacts: `src/ticker_afterlife/research_audit_priority_v3.py`, `scripts/evaluate_audit_priority_v3.py`, `scripts/report_audit_priority_v3.py`, `tests/test_audit_priority_v3.py`, `data\experiments\audit_priority_pilot_v3\protocol.json`, `data\experiments\audit_priority_pilot_v3\freeze.json`, `data\experiments\audit_priority_pilot_v3\decision.json`, `data\experiments\audit_priority_pilot_v3\summary.json`, `data\experiments\audit_priority_pilot_v3\completed.json`, `data\experiments\audit_priority_pilot_v3\final_saved_scores.parquet`, `data\experiments\audit_priority_pilot_v3\final_queue_review_ML.csv`, `data\experiments\audit_priority_pilot_v3\report.md`, `data\experiments\audit_priority_pilot_v3\figures\audit_priority_v3_results.png`, `data\experiments\audit_priority_pilot_v3\execution_recovery_addendum.md`, `data\experiments\audit_priority_pilot_v3\report_addendum_provenance.json`, `data\experiments\audit_priority_pilot_v3\original_final_export_trace.txt`, `data\experiments\audit_priority_pilot_v3\aborted_final_export_receipt.json`, `data\experiments\audit_priority_pilot_v3\final_export_recovery_authorized.json`, `data\experiments\audit_priority_pilot_v3\recovery_started.json`, `data\experiments\audit_priority_pilot_v3\recovery_prediction_receipt.json`, `data\experiments\audit_priority_pilot_v3\recover_final_export.py`

## R000220: Does the new source-review prioritization study isolate target families and reference labels, and can its final result be reproduced from saved scores and original query records without new inference?

**verified** · 2026-11-15 · Codex / independent V3 protocol and saved-result review · live

Action: Before development, independently inspected the frozen driver, method and record-budget logic; projected only split/candidate/query metadata and verified15protocol checks. After root explicitly unsealed the final, recomputed all four saved metric sets, era diagnostics, exact20-record queues and500paired-family bootstrap samples; checked all345native historical query rows and recovery provenance without fitting or predictor calls.

Outcome: All protocol and saved-arithmetic/provenance checks pass. The ML queue finds10source-CIK disagreements in20record checks across14families versus8for the DEV-selected ambiguity rule,9for lowconfidence and8for compositeconflict. ItsAP0.37336 is lower than lowconfidence0.42941; the paired gain interval[-1,+9]includeszero. This supports a modest descriptive review-budget result, not broad ranking superiority or legal/financial accuracy.

Evidence: {"MLreviewed_families": 14, "bootstrap": {"descriptive95pct": [-1.0, 9.0], "point": 2, "resamples": 500}, "final_prediction_attempts": 2, "frozen_sha256": "de9e96d93d64bf4187144f28936c0148cb39843cc3a8d72d311ac1bd3fc24fb3", "independent_fits": 0, "independent_predictor_calls": 0, "native_query_records_verified": 345, "primary_metric": {"ambiguity": 8, "composite_conflict": 8, "low_confidence": 9, "review_ML": 10}, "protocol_checks_passed": 15, "recovery_option_changes": 0, "recovery_refits": 0, "retained_split_counts": {"development": 242, "test": 345, "train": 543}, "saved_result_checks_passed": 10, "source_disagreements": 31, "statistically_distinct_final_experiments": 1}

Limitations: ["Native publisherCIK disagreement is not independently primary-adjudicated legal/security error.", "The cohort is historical2003–2016 with retrospectiveSECnames/dateevidence; it is not a temporal financialforecast or live-market test.", "Twenty record reviews need not represent20independentcompanies. The MLqueue spans14families.", "The first final prediction attempt failed during ndarrayCSVserialization before scores/queues/metrics were saved. Original vectors are unavailable for a bytecomparison; same frozen model,matrix,order,code and explicit deterministic recovery authorization are verified.", "Known cached alias/component closure is not a complete ultimate-parent map. QueryCIKs absent fromSECcatalogue were outside the cached family table in this cohort; future grouping should addallqueryCIKs before cachedcomponentunions or assert the same condition."]

Next step: Preserve this consumed final and the original failed-attempt receipts. Replays may compute saved arithmetic only. Operational adoption remains deferred; any method change requires a new untouched cohort and separately adjudicated error labels.

Artifacts: `data/validation/continuation_round2_20261115/independent_protocol_review.json`, `data/validation/continuation_round2_20261115/audit_priority_v3_saved_results_independent.json`, `data/validation/continuation_round2_20261115/independent_audit_v3_saved.py`

## R000221: Why did six unrelated ticker/CIK scope classifications change during reconstruction despite unchanged source facts, and can venue metadata be stabilized without changing ownership timelines?

**verified** · 2026-11-15 · Codex / independent observed-venue clock review · live

Action: Independently fingerprinted all native run rows for the six exact ticker/CIK pairs across baseline and candidate; reproduced default-sort equal-key reversal after adding unrelated rows; inspected latest actual nonblank venue observation endpoints. Coordinated an exchange-only post-finalization follow-up using the existing effective-CIK filter and explicit sidecar provenance.

Outcome: All six source-row fingerprints are unchanged. Actual last-observed venue clocks selectAAII/MCEL/UCBH OTC andHOFF/NVIV/DMPI NASDAQ. Synthetic widening of ownership support must not date venue observations. RegSHO CIKs in compiled runs are name-linked; Massive supplies native vendorCIK fields. Neither establishes an executed venue lifetime or independent legal identity. No canonical/model/source-code edits were made by this investigation.

Evidence: {"canonical_writes": 0, "model_calls": 0, "policy_note": "Initial baseline-venue retention was proposed as a conservative fallback. Once original source clocks were traced, latest raw observation dates could order all six cases; arbitrary baseline retention was unnecessary. Full global meta-sort replacement is avoided because it also selects names/FIGIs/types and may affect identity processing.", "selected_observation_clocks": [{"CIK_link_basis": "compiled/name-linked RegSHO association on existing identity CIK", "cik": "1013243", "native_last_seen": "2005-05-10", "observation_not_execution": true, "raw_exchange_values": ["OTC"], "selected_group": "OTC", "source_rows_at_latest": [{"exchange": "OTC", "first_seen": "2005-04-26", "last_seen": "2005-05-10", "source": "regsho"}], "ticker": "AAII"}, {"CIK_link_basis": "native vendor CIK; source historical lookup metadata", "cik": "1498382", "native_last_seen": "2020-07-02", "observation_not_execution": true, "raw_exchange_values": ["XNAS"], "selected_group": "NASDAQ", "source_rows_at_latest": [{"exchange": "XNAS", "first_seen": "2019-07-02", "last_seen": "2020-07-02", "source": "massive_hist"}], "ticker": "DMPI"}, {"CIK_link_basis": "compiled/name-linked RegSHO association on existing identity CIK", "cik": "1051431", "native_last_seen": "2006-07-20", "observation_not_execution": true, "raw_exchange_values": ["NASDAQ"], "selected_group": "NASDAQ", "source_rows_at_latest": [{"exchange": "NASDAQ", "first_seen": "2006-07-11", "last_seen": "2006-07-20", "source": "regsho"}], "ticker": "HOFF"}, {"CIK_link_basis": "compiled/name-linked RegSHO association on existing identity CIK", "cik": "1114872", "native_last_seen": "2008-07-24", "observation_not_execution": true, "raw_exchange_values": ["OTC"], "selected_group": "OTC", "source_rows_at_latest": [{"exchange": "OTC", "first_seen": "2008-06-25", "last_seen": "2008-07-24", "source": "regsho"}], "ticker": "MCEL"}, {"CIK_link_basis": "native vendor CIK; source historical lookup metadata", "cik": "1292519", "native_last_seen": "2024-01-02", "observation_not_execution": true, "raw_exchange_values": ["XNAS"], "selected_group": "NASDAQ", "source_rows_at_latest": [{"exchange": "XNAS", "first_seen": "2022-04-04", "last_seen": "2024-01-02", "source": "massive_hist"}], "ticker": "NVIV"}, {"CIK_link_basis": "compiled/name-linked RegSHO association on existing identity CIK", "cik": "1061580", "native_last_seen": "2009-11-18", "observation_not_execution": true, "raw_exchange_values": ["OTC"], "selected_group": "OTC", "source_rows_at_latest": [{"exchange": "OTC", "first_seen": "2009-11-17", "last_seen": "2009-11-18", "source": "regsho"}], "ticker": "UCBH"}], "six_pair_source_fingerprints_identical": true, "sort_instability_reproduced": {"added_unrelated_rows": 3, "default_sorted_order_after": ["OTC", "NASDAQ"], "default_sorted_order_before": ["NASDAQ", "OTC"], "original_end_values": [0, 1, 0, 0, 2, 2, 1, 2, 0, 1], "original_rows": 10, "stable_mergesort_target_order_after": ["NASDAQ", "OTC"], "stable_mergesort_target_order_before": ["NASDAQ", "OTC"], "target_input_order": ["NASDAQ", "OTC"], "target_original_positions": [4, 5]}}

Limitations: ["Venue observation endpoints are source/list/lookup clocks, not authenticated listing or delisting execution dates.", "RegSHO ticker/name/date/venue records do not carry native SEC CIKs; the compiled CIK link remains an existing name-based association.", "A whole ownership period may span different venues. Latest-observed metadata and derived scope do not establish daily historical venue coverage.", "Equal-date conflicting canonical venues should remain ambiguous. Source changes must invalidate the bounded six-pair contract rather than silently retain old decisions."]

Next step: Integrator may apply and verify a narrowly fingerprinted venue-only follow-up, preserving original promotion receipts and all dates/CIKs/names/model fields. Regenerate only exchange-derived scope/exports and check effective output hashes before publication.

Artifacts: `data/validation/continuation_round2_20261115/exchange_only_readonly_evidence.json`, `data/validation/continuation_round2_20261115/exchange_only_native_run_rows.csv`, `data/validation/continuation_round2_20261115/exchange_only_expected_native_clock_choices.csv`

## R000222: Can all42 remaining symbol leads and158 pending events be audited and the historical release corrected while a fresh ML reviewer improves early error discovery without reusing prior finals?

**verified** · 2026-11-15 · Codex / root completed integration and reporting · live

Action: Integrated independently reviewed native filings/directories and44 primary action receipts in an isolated immutable-input reconstruction; enforced two exact transition floors, quarantined unsupported secondary boundary claims and two OCR headers. Corrected45 uniquely latest unit labels with a separately archived metadata-only restatement and full equality proof for other identity fields. Promoted27 guarded local outputs, rebuilt derived exports, ran full checks, regenerated saved-result reports and scientific figures, and checked their local links. Traced6 unrelated venue flips to synthetically widened issuer clocks; a fingerprint-guarded original-observation-clock followup corrected only2 actual venue/group/scope rows and preserves all other identity fields. Standard local rebuilds reapply this bounded policy. Exported one current542-row review table. Independently audited the new registered three-option review-priority experiment, its native query provenance, family separation and saved metrics.

Outcome: 42/42 leads have outcomes:39 accepted,3 unresolved;2 genuinely new symbols TORXF/GLLD.64 isolated filing observations plus2 exact symbol-action observations.158/158 pending rows audited;44 primary receipts include42 already-known triples and2 corrected new triples. Current release:70888periods/56098symbols/354646events. 702regression tests pass with0failures/errors, release invariants0errors/142510warning occurrences,32independent completed-candidate checks pass. All312 earlier model/experiment files unchanged. New locked345-row/239-family ML test finds10source disagreements in20reviews versus8for DEV-selectedambiguity and9lowconfidence;14reviewedfamilies,31total source disagreements, descriptive paired95% gain range[-1,+9] includes0; MLAP.373 belowlowconfidence.429. No identity-model adoption or automatic acceptance.

Evidence: {"release_checks": {"earlier_experiment_files_guarded": 312, "finished_at_utc": "2026-11-15T13:22:11.835641+00:00", "new_final_reviewer_predictions_during_checks": 0, "note": "Unit tests exercise synthetic fitting fixtures; release reporting/replay never refits consumed research.", "old_experiment_files_changed": 0, "operational_model_files_refitted": 0, "passed": true, "reuse_reason": "Only exchange/exchange_group/scope changed; every other identity field and all other derived Parquet files are equal. Discovery inventory and curated security plots use no changed fields. Frozen ML saved artifacts and figures are unchanged. Quality, source diagnostics, all tests, ML replay, interval probe, wheel and current history report rerun.", "reused_from_run": "data/validation/continuation_round2_20261115/checks/20261115T052504Z", "reused_steps": [{"exit_code": 0, "log": "data/validation/continuation_round2_20261115/checks/20261115T052504Z/review_ML_report.log", "name": "review_ML_report"}, {"exit_code": 0, "log": "data/validation/continuation_round2_20261115/checks/20261115T052504Z/review_tradeoff_graph.log", "name": "review_tradeoff_graph"}, {"exit_code": 0, "log": "data/validation/continuation_round2_20261115/checks/20261115T052504Z/security.log", "name": "security"}, {"exit_code": 0, "log": "data/validation/continuation_round2_20261115/checks/20261115T052504Z/security_graph.log", "name": "security_graph"}, {"exit_code": 0, "log": "data/validation/continuation_round2_20261115/checks/20261115T052504Z/universe.log", "name": "universe"}], "run_directory": "data/validation/continuation_round2_20261115/checks/20261115T131703Z", "started_at_utc": "2026-11-15T13:17:03.665406+00:00", "steps": [{"exit_code": 0, "log": "data/validation/continuation_round2_20261115/checks/20261115T131703Z/quality.log", "name": "quality"}, {"exit_code": 0, "log": "data/validation/continuation_round2_20261115/checks/20261115T131703Z/delisting_boundary_diagnostic.log", "name": "delisting_boundary_diagnostic"}, {"exit_code": 0, "log": "data/validation/continuation_round2_20261115/checks/20261115T131703Z/source_diagnostics.log", "name": "source_diagnostics"}, {"exit_code": 0, "log": "data/validation/continuation_round2_20261115/checks/20261115T131703Z/review_ML_saved_replay.log", "name": "review_ML_saved_replay"}, {"exit_code": 0, "log": "data/validation/continuation_round2_20261115/checks/20261115T131703Z/primary_history_report.log", "name": "primary_history_report"}, {"exit_code": 0, "log": "data/validation/continuation_round2_20261115/checks/20261115T131703Z/tests.log", "name": "tests"}, {"exit_code": 0, "log": "data/validation/continuation_round2_20261115/checks/20261115T131703Z/interval_probe.log", "name": "interval_probe"}, {"exit_code": 0, "log": "data/validation/continuation_round2_20261115/checks/20261115T131703Z/wheel.log", "name": "wheel"}, {"exit_code": 0, "log": "data/validation/continuation_round2_20261115/checks/20261115T131703Z/research_journal.log", "name": "research_journal"}], "test_failures": 0, "tests": 702, "venue_followup_receipt_sha256": "78f55c143ed11a70b9226cba02ec99df3657bea46ed636cb8f8aa445cdbeae1d"}, "report_links": {"broken_links": [], "documents": 12, "local_links": 64, "passed": true}, "source_counts_are_not_independent_firm_counts": true}

Limitations: ["KPTIQ/KNRXF/ABGC remain unsupported current symbols;106 pending secondary cases remain secondary-only. Every row is audited, not every history resolved.", "2044StockAnalysis plus58 exact pending EOD claims are unconfirmed, not asserted universally false. Current name/type/venue metadata is not a complete as-of security history.", "The fixed historical vendor cohort has unknown security types/venues and actual dates2003–2016; native-CIK disagreement is not legal identity proof or a forecast.", "MLfinal required2 computational attempts after an unsaved export error. Same frozen model, decision, inputs and options;0refits/retuning; one statistically distinct final experiment. Original volatile vectors cannot be independently byte-compared.", "A concurrent live source rewrite changed only2044StockAnalysis event-type fields; preserved exact9895claim keys and both raw versions. Candidate used frozen original bytes; promotion never overwrote the live event store.", "Warning counts remain large and explicit. Software consistency checks do not establish full market coverage, historical accuracy or measured investment benefit."]

Next step: Preserve the consumed experiments. Obtain fresh independently adjudicated historical errors and test candidate-retrieval improvements in a new prospective protocol; continue primary verification of the three current-symbol leads and secondary-only actions.

Sources:

- <https://www.nasdaqtrader.com/dynamic/symdir/otherlisted.txt>
- <https://investor.trueblue.com/sec-filings/all-sec-filings/content/0001104659-07-089827/0001104659-07-089827.pdf>
- <https://ir.seeclearfield.com/sec-filings/all-sec-filings/content/0001157523-08-010045/0001157523-08-010045.pdf>

Artifacts: `docs/RESULTS.md`, `docs/ROUND2_PRIMARY_HISTORY_20261115.md`, `docs/figures/round2_primary_history_20261115.png`, `docs/figures/review_tradeoffs_20261115.png`, `data/validation/continuation_round2_20261115/promoted.json`, `data/validation/continuation_round2_20261115/latest_checks.json`, `data/validation/continuation_round2_20261115/independent_completed_candidate_review.json`, `data/validation/continuation_round2_20261115/unit_metadata_restatement.json`, `data/validation/continuation_round2_20261115/live_event_policy_reconciliation.json`, `data/validation/continuation_round2_20261115/audit_priority_v3_saved_results_independent.json`, `data/experiments/audit_priority_pilot_v3/report.md`, `data/experiments/audit_priority_pilot_v3/recovery_prediction_receipt.json`, `data/validation/latest_venue_round2_20261115/followup_restatement.json`, `data/release/current_symbol_audit_542.csv`, `scripts/build_release.py`

## R000223: Did further feed arrivals appear after the immutable158-event audit and final release checks?

**verified** · 2026-11-15 · Codex / root final source observation · live

Action: Compared the final preserved live snapshot with the frozen9895-row source, separating event-type policy rewrites from genuinely new claims. Compared new triples with the released event table and registered precise uncertainty keys for unmatched actions. Replayed all frozen event stores under the updated reference.

Outcome: After the original158-row pending audit froze,15 later feed claims arrived:11 match existing released action triples and4 need primary effective-clock verification. All15 remain outside this release. Four precise keys are quarantined for future rebuilds; no new boundary is allowed solely from them. Frozen released events replay exactly; core database, ML models/scores and original audit input remain unchanged.

Limitations: ["The4 postfreeze action claims have no new primary effective-date adjudication in this release. An exact released triple for11 others is corroboration, not validation of the new route/parser.", "The158 original pending actions remain the fixed audited batch; later arrivals do not silently expand its evaluation or the consumed ML test."]

Next step: Verify AMSUE/AMSU, ALEX.WI/ALEX, AGFL/GDFI andALNSD/AWEB from primary dated records in a separately frozen update before any new boundary ingestion.

Artifacts: `data/validation/continuation_round2_20261115/postfreeze_15_action_registry.csv`, `data/validation/continuation_round2_20261115/live_event_policy_reconciliation_final.json`, `data/reference/secondary_event_quarantine.csv`

## R000224: Which published financial-database matching paper directly grounds the project's small supervised matching component?

**verified** · 2026-11-16 · Codex / financial matching paper review · live

Action: Read the publisher article and complete publisher PDF for Rodriguez-Lujan and Huerta's FASD study; checked the publication header, learned objective and temporal aggregation.

Outcome: Verified Irene Rodriguez-Lujan and Ramon Huerta, An Algorithm for Matching Heterogeneous Financial Databases: A Case Study for COMPUSTAT/CRSP and I/B/E/S Databases, Applied Economics and Finance 3(1), 161-172, 2016, DOI 10.11114/aef.v3i1.1164. The journal year is 2016: 2015 is receipt/acceptance. FASD combines schema matching, learned field/string/numeric distances, aggregation over intersecting timestamps, and an F-score-selected threshold using a genetic algorithm. This is directly relevant prior work, not evidence of Ticker Afterlife's novelty or performance.

Evidence: {"code_availability": "No author-linked FASD implementation was verified in the inspected publisher page/PDF. This is not proof that none exists.", "free_pdf": "Publisher PDF successfully retrieved and parsed, 12 pages.", "method_location": "Sections 2.1 and 2.2; page 163 lists the four company-distance levels and genetic optimization.", "publication_header": "Publisher PDF page 161: available online February 1, 2016; received October 26, 2015; accepted November 12, 2015."}

Limitations: ["Its reported Compustat/CRSP-to-IBES performance concerns another task, attributes and labelled sample; it cannot be transferred to historical ticker legal-identity decisions.", "The paper requires temporal observations and usable linked attributes. First/last observed dates are not authenticated legal lifetimes.", "A full schema-matching and genetic-algorithm reproduction exceeds a small classroom addition."]

Next step: Cite FASD as domain-specific prior work. Explain the existing small similarity classifier as a simpler adaptation; only propose contextual/date features after separately verifying the source clocks.

Sources:

- <https://redfame.com/journal/index.php/aef/article/view/1164>
- <https://redfame.com/journal/index.php/aef/article/download/1164/1331>

Artifacts: `docs/research_contributions/academic_financial_papers_20261116.md`

## R000225: Does similarity encoding offer a reusable approach to noisy historical financial company names, with available R or Python software?

**verified** · 2026-11-16 · Codex / financial matching paper review · live

Action: Verified the SAFE institute record and author research page for Karapanagiotis and Liebald (2023); followed author-linked NeerMatch documentation and both source repositories, including license information.

Outcome: Verified Pantelis Karapanagiotis and Marius Liebald, Entity Matching with Similarity Encoding: A Supervised Learning Recommendation Framework for Linking (Big) Data, SAFE Working Paper 398, August 2023, DOI 10.2139/ssrn.4541376. It feeds edit-distance-based similarity representations to supervised neural matching and includes dirty historical financial firm data. Current author-linked Python and R NeerMatch repositories exist and indicate MIT licensing. Current software includes later neural-symbolic capabilities and is not a verified frozen reproduction of the 2023 experiment.

Evidence: {"full_pdf_access": "Public EconStor PDF link located; this run received an Anubis access page. SSRN delivery request returned HTTP 403. No local full-paper download verified. Method claims here rely on the institute/author abstracts and official software documentation, not an unobserved full-text reading.", "publication_status": "SAFE explicitly lists Working Paper No. 398, August 2023; author BibTeX agrees.", "python_code": "Official documentation links pi-kappa-devel/py-neer-match, gives installation instructions and MIT license; current training uses TensorFlow/Keras.", "r_code": "Author-linked pi-kappa-devel/r-neer-match repository includes R sources, package DESCRIPTION, tests/vignettes and MIT license indicators."}

Limitations: ["This is a working paper, not a verified peer-reviewed journal publication.", "Code existence and licensing were checked; installation, API compatibility and published-result reproduction were not tested.", "String distances avoid vocabulary lookup failures but cannot establish that a merger, rename or similarly named company has the same legal identity."]

Next step: Reuse the modest idea of several explicit similarity features with a supervised classifier. For an R lesson, glm or a small tree is simpler than adopting the entire current neural-symbolic framework.

Sources:

- <https://safe-frankfurt.de/publications/working-papers/details/publicationname/entity-matching-with-similarity-encoding-a-supervised-learning-recommendation-framework-for-linking-big-data.html>
- <https://www.marius-liebald.de/papers/similarity.html>
- <https://py-neer-match.pikappa.eu/>
- <https://github.com/pi-kappa-devel/py-neer-match>
- <https://github.com/pi-kappa-devel/r-neer-match>

Artifacts: `docs/research_contributions/academic_financial_papers_20261116.md`

## R000226: What is the smallest defensible paper-guided ML story given the experiments already completed?

**planned** · 2026-11-16 · Codex / financial matching paper review · live

Action: Compared the two papers with current RESULTS, OPEN_QUESTIONS Q024/Q029/Q030/Q043 and the prior financial-ML feasibility contribution; checked that existing experiments already use 38 lexical features and supervised classifiers.

Outcome: The existing similarity classifier already supplies the small ML component. The papers provide academic grounding, not a new fitted result. A future contextual ablation could ask whether independently documented date/venue context reduces false matches at a fixed recall requirement, but only after fresh labels and valid source clocks exist. A new name-only classifier or a fresh threshold sweep over consumed finals would repeat already tested ideas.

Evidence: {"already_attempted": "Round five compares three fixed learners and validation thresholds on the same 38 name features; its joint false-match/recall criterion fails. Earlier active-review and lexical pilots also have material limits.", "local_references": ["docs/RESULTS.md", "docs/OPEN_QUESTIONS.md", "docs/research_contributions/useful_financial_ml_proposal.json"], "new_final_predictions": 0, "new_model_fits": 0, "production_changes": 0}

Limitations: ["Proposed context features have not been constructed or evaluated here.", "Neither fitted model scores nor generated resolver identities are independent legal-identity labels.", "Family separation, a fresh heldout publisher/time cohort and primary adjudication may leave too few cases; infeasibility must remain a reported result."]

Next step: Present one existing frozen classifier, rule baseline, confusion counts and failed criteria honestly. If an extension is needed, register one context ablation with training-only transformations, family separation, fresh adjudication, and precision/recall plus review coverage before scores.

Sources:

- <https://redfame.com/journal/index.php/aef/article/download/1164/1331>
- <https://py-neer-match.pikappa.eu/>

Artifacts: `docs/research_contributions/academic_financial_papers_20261116.md`

## R000227: Which access failures and newer-paper leads remain unresolved after this literature search?

**partial** · 2026-11-16 · Codex / financial matching paper review · live

Action: Tried the university FASD mirror before following the working publisher PDF; tried EconStor and SSRN full text, raw GitHub package manifests, and an author-hosted 2026 paper page.

Outcome: The FASD university mirror timed out, but the publisher PDF succeeded. EconStor served an anti-bot page, SSRN returned 403 and raw.githubusercontent.com was disabled in this browsing route. Normal GitHub and official documentation confirmed current code and licenses. The author lists Hellberg, Karapanagiotis and Liebald (2026), It's a Match! Feature Optimization for Entity Matching in Economic History, as a working paper; its page exposed metadata but only a Loading paper placeholder to the text reader. It remains an unreviewed lead, not a fully assessed recommendation.

Evidence: Access failures were route-specific. The 2026 author BibTeX names Erik Hellberg, Pantelis Karapanagiotis and Marius Liebald and labels the item Working Paper, year 2026. No full text was successfully read for that item.

Limitations: ["A blocked request does not demonstrate that a paper or code is unavailable to a person using an ordinary browser.", "An author's short description alone does not verify the newer paper's evaluation design or detailed findings."]

Next step: Read the complete 2026 manuscript if later made accessible before relying on its experimental conclusions; keep its status separate from the verified 2016 paper and 2023 institutional record.

Sources:

- <https://www.dit.unitn.it/~pavel/OM/articles/1164-6735-1-PB.pdf>
- <https://www.econstor.eu/bitstream/10419/274537/1/185636643X.pdf>
- <https://papers.ssrn.com/sol3/Delivery.cfm/SSRN_ID4541376_code1661302.pdf?abstractid=4541376&mirid=1>
- <https://www.marius-liebald.de/papers/neermatch.html>
- <https://www.marius-liebald.de/>

Artifacts: `docs/research_contributions/academic_financial_papers_20261116.md`

## R000228: Is there a directly relevant academic paper for a small ML extension beyond another name-similarity classifier?

**verified** · 2026-11-16 · Codex academic small-ML review · live

Action: Verified GraLMatch against the EDBT proceedings, author preprint and author code, and inspected the graph-cleanup assumptions.

Outcome: GraLMatch studies company and financial-security matching across asynchronously updated providers. It motivates evaluating erroneous transitive group merges. Its cleanup is heuristic; the learned component is the pair matcher. The maximum-group-size rule assumes at most one record per source and cannot be applied directly to repeated historical observations.

Evidence: ["docs/research_contributions/academic_small_ml_20261116.md: verified shortlist and bounded experiment"]

Next step: Use a time-sliced issuer-only graph audit before considering any automatic graph cleanup; retain separate security and acquisition relations.

Sources:

- <https://openproceedings.org/2025/conf/edbt/paper-10.pdf>
- <https://www.openproceedings.org/html/pages/2025_edbt.html>
- <https://arxiv.org/abs/2406.15015>
- <https://github.com/FernandoDeMeer/GraLMatch>

## R000229: Which accessible papers supply a credible small classical model and an optional modern entity-matching comparator?

**verified** · 2026-11-16 · Codex academic small-ML review · live

Action: Verified IBM's Fast Record Linkage for Company Entities and Ditto using primary author/publisher pages and free PDFs; checked Ditto's author repository.

Outcome: The IBM paper uses a two-label CRF for short-name extraction, rather than making all matching ML-based. Ditto fine-tunes a pretrained transformer on serialized record pairs and supplies Apache-2.0 code. IBM family-level names are not legal-issuer truth; Ditto's benchmark scores are not transferable project accuracy. No IBM author implementation was verified.

Evidence: ["docs/research_contributions/academic_small_ml_20261116.md: verified shortlist"]

Next step: Prefer reusing the project's existing small pair classifier; reserve CRF retrieval or Ditto for separately registered later experiments with suitable independent labels.

Sources:

- <https://research.ibm.com/publications/fast-record-linkage-for-company-entities>
- <https://arxiv.org/pdf/1907.08667>
- <https://www.vldb.org/pvldb/vol14/p50-li.pdf>
- <https://arxiv.org/abs/2004.00584>
- <https://github.com/megagonlabs/ditto>

## R000230: Can an existing public matching benchmark serve as independently verified financial-history labels?

**rejected** · 2026-11-16 · Codex academic small-ML review · live

Action: Checked WDC Products and GraLMatch's description of its released versus licensed datasets.

Outcome: Rejected WDC Products as financial training truth because its entities are products. GraLMatch's original vendor records cannot be openly distributed; its synthetic company/security benchmarks can demonstrate mechanics but do not independently establish real ticker histories. This bounded review did not verify a public temporal ticker/security gold benchmark.

Evidence: ["docs/research_contributions/academic_small_ml_20261116.md: scope and benchmark limitations"]

Next step: Use such benchmarks only as external software demonstrations; collect independent primary-source identity/effective-date evidence for project validation.

Sources:

- <https://webdatacommons.org/largescaleproductcorpus/wdc-products/index.html>
- <https://arxiv.org/html/2406.15015v1>
- <https://github.com/FernandoDeMeer/GraLMatch>

## R000231: How can the teacher-facing ML extension be evaluated without repeating the project's consumed lexical benchmarks?

**planned** · 2026-11-16 · Codex academic small-ML review · live

Action: Designed a prospective 2-by-2 comparison of strongest frozen rule versus existing small ML scorer, each with and without frozen graph diagnostics/cleanup.

Outcome: The proposed experiment measures pair quality and false merged groups at equal accepted-link coverage on newly labeled time-sliced issuer groups. All issuer-family/alias closures must be split before fitting, candidate misses stay in the denominator, and graph cleanup itself is not described as ML. No experiment was run and no gain is claimed.

Evidence: ["docs/OPEN_QUESTIONS.md: Q024, Q029, Q030, Q033, Q036", "docs/RESULTS.md", "docs/research_contributions/academic_small_ml_20261116.md: recommended bounded experiment"]

Next step: First determine whether fresh independent group labels and multiple source records exist. Otherwise deliver only a descriptive graph audit and the already completed ML evidence.

Sources:

- <https://openproceedings.org/2025/conf/edbt/paper-10.pdf>

## R000232: Which small academic ML addition is appropriate for Ticker Afterlife given its existing experiments?

**verified** · 2026-11-16 · Codex / academic ML review integration · live

Action: Reviewed current project results and instructions, delegated two complementary primary-literature searches, personally opened FASD's publisher article/PDF, the SAFE398 institutional page, GraLMatch's EDBT paper and authors' repositories, and compared their methods with src/ticker_afterlife/ml.py.

Outcome: Recommend presenting the existing supervised financial entity matcher with FASD2016 and similarity-encoding2023 academic grounding. An optional fresh experiment can study GraLMatch-inspired false transitive group links using a fixed small pair classifier and graph review flags. The graph step itself is heuristic. No classifier was trained, benchmark reopened or canonical identity modified in this task.

Evidence: ["FASD journal PDF identifies Applied Economics and Finance3(1), February2016, DOI10.11114/aef.v3i1.1164; its earlier receipt/acceptance year is2015.", "SAFE's institutional record identifies Working Paper398, August2023; current author-linked R/Python implementations show MIT licensing and later neural-symbolic extensions.", "GraLMatch EDBT2025 explicitly covers companies and financial securities, asynchronously updated providers, learned pair matching and heuristic minimum-cut/betweenness cleanup.", "The current project already implements logit/boosting pair matching and has later failed/limited matching and review experiments documented in RESULTS.md. These are not replaced by literature scores."]

Limitations: ["SAFE398 full PDF access encountered an anti-bot page; primary institutional abstract, metadata and current code were checked, not a complete full-text experimental review.", "GraLMatch vendor data are not openly redistributable; synthetic benchmarks do not validate real US ticker history. A permissive root code licence was not visible in the inspected GraLMatch repository.", "Source-derived CIK labels are weak legal-identity labels; issuer and security equivalence and succession must remain distinct.", "There is no claim of improved accuracy, novelty, calibrated probabilities or guaranteed course acceptance."]

Next step: Use the literature review to explain the existing ML component to the teacher; only a separately frozen fresh-data experiment can establish benefit from optional graph review flags.

Sources:

- <https://redfame.com/journal/index.php/aef/article/download/1164/1331>
- <https://safe-frankfurt.de/publications/working-papers/details/publicationname/entity-matching-with-similarity-encoding-a-supervised-learning-recommendation-framework-for-linking-big-data.html>
- <https://openproceedings.org/2025/conf/edbt/paper-10.pdf>
- <https://github.com/pi-kappa-devel/r-neer-match>
- <https://github.com/pi-kappa-devel/py-neer-match>
- <https://github.com/FernandoDeMeer/GraLMatch>

Artifacts: `docs/ACADEMIC_ML_RECOMMENDATIONS_20261116.md`, `docs/IDEAS.md`, `docs/OPEN_QUESTIONS.md`, `docs/research_contributions/academic_financial_papers_20261116.md`, `docs/research_contributions/academic_small_ml_20261116.md`

## R000233: How could a future GraLMatch-inspired experiment stay small and avoid overstating improvement?

**planned** · 2026-11-16 · Codex / academic ML review integration · live

Action: Wrote a prospective rule/ML and graph/no-graph comparison with candidate coverage, issuer-family exclusion, fixed review budget, accepted-link coverage, primary labels and explicit source-clock requirements; added idea and open-question Q044.

Outcome: A feasible additional study would flag potentially damaging bridge edges for review while keeping the canonical database unchanged. The existing ML scorer remains the learned component. The experiment is planned only; label availability is a feasibility gate and insufficient labels lead to a descriptive audit.

Evidence: ["The paper's group-size rule relies on at most one record per source, which does not directly apply to repeated historical observations.", "A real rename may be a graph bridge; acquisition and successor relations must not be collapsed into same-registrant edges.", "Existing consumed test cases may illustrate results but cannot choose or certify a new graph policy."]

Limitations: ["No new group labels, graph policies, fitted models or measured gains were produced."]

Next step: If this extension is pursued, freeze its eligibility, fresh group labels, development choices and heldout evaluation before scoring; retain candidate misses and false splits in the results.

Sources:

- <https://openproceedings.org/2025/conf/edbt/paper-10.pdf>

Artifacts: `docs/ACADEMIC_ML_RECOMMENDATIONS_20261116.md`, `docs/OPEN_QUESTIONS.md`, `docs/IDEAS.md`

## R000234: Can a fresh real-record cohort support the proposed small-ML and graph experiment without reusing prior experiment endpoints?

**verified** · 2026-11-16 · Codex / graph cohort audit · live

Action: Read current instructions, registers, source review and consumed-experiment protocols. Expanded the latest V3 cached exclusions with all V3 native-query CIK/name endpoints and candidate CIKs, then recomputed raw/core/sorted-core SEC-name and known-family closure. Counted actual current/former-name groups without model scores or target-driven row selection.

Outcome: The final closure blocks46255CIKs and200472alias keys. The inherited historical-stock pool retains766CIKs/764known-family components and815actual literal-name nodes. Name counts are725singletons,33two-name and8three-name CIKs, implying57same-CIK pairs among331705possible unordered pairs. Only41CIKs have multiple names. This is a feasible small source-association fallback; no fresh independently adjudicated historical group gold was established.

Evidence: ["data/experiments/audit_priority_pilot_v3/score_blind_exclusion_cache.json begins with35544CIKs/155164alias keys but does not by itself include V3consumption.", "data/experiments/audit_priority_pilot_v3/observations.parquet consulted only reference_cik/name; candidate_membership.parquet consulted only candidate_cik.", "data/release/sec_issuers.parquet and sec_name_history.parquet supply actual source names; existing family_components.parquet supplies known-family separation.", "Full exclusion closure converged after2iterations before any new model scoring."]

Limitations: ["Equal SEC CIK labels describe native source-name family association, not primary-adjudicated legal continuity or financial-security identity.", "Historical-stock screening is inherited derived evidence and known family/alias closure may miss undocumented relations.", "Small multi-name and three-name group counts limit transitive-graph inference. Broader unselected SEC eligibility counts must not be presented as the selected stock cohort."]

Next step: Freeze the integrator's all-pairs scoring and graph-policy protocol; retain all nodes and report false splits as well as false merges, without claiming population or point-in-time security accuracy.

Artifacts: `docs/research_contributions/graph_cohort_audit_20261116.md`, `data/experiments/graph_review_pilot_20261116/input/feasibility.json`, `data/experiments/graph_review_pilot_20261116/input/exclusion_manifest.json`

## R000235: Can the prospective graph inputs be made reproducible while preserving prior models, experiments and unavailable source clocks?

**implemented** · 2026-11-16 · Codex / graph cohort preparation · live

Action: Implemented and executed preparation-only scripts/prepare_graph_pilot_20261116.py. Saved all eligible source-name nodes, issuer metadata, consulted source-column snapshots and exclusion manifests. Captured source/script/protocol hashes and359prior experiment/model hashes; verified saved inputs, full issuer retention, uniqueness, exclusion membership, blank unavailable clocks and overwrite refusal.

Outcome: Prepared input/nodes.csv contains815unique(CIK,literal-name) nodes with opaque node IDs, weak labels, family metadata and attributed native former-name dates. Current-name validity, publication and retrieval dates remain unavailable/blank. No model fit, prediction, graph-edge selection, old experiment mutation or canonical identity change occurred. A concurrent protocol-file coordination stop was handled by allowing only protocol.json before preparation and checking its hash; input/scoring overwrite remains prohibited.

Evidence: ["input/source/model/prior-experiment hash checks passed; all359protected prior artifacts remained unchanged.", "Re-running the preparation script fails before writes with Refuse to overwrite existing graph pilot input directory.", "Native former-name from/to metadata remain explicitly distinct from legal, listing and publication clocks.", "Only consulted V3 endpoint columns were snapshotted; source_error and model scores were not copied."]

Limitations: ["weak_cik_label/component_id/CIK-bearing source URLs/node hashes/provenance are excluded from model features and candidate-edge selection.", "The SEC URL is a native source locator, not evidence of a new retrieval; this task performed local preparation only.", "Saved labels and counts are preparation metadata, not measured ML results or evidence that graph checks help."]

Next step: Integrator validates the frozen preparation and performs the separately registered comparison; this worker does not append to the central journal.

Artifacts: `scripts/prepare_graph_pilot_20261116.py`, `data/experiments/graph_review_pilot_20261116/input/nodes.csv`, `data/experiments/graph_review_pilot_20261116/input/eligible_issuers.csv`, `data/experiments/graph_review_pilot_20261116/input/exclusion_manifest.json`, `docs/research_contributions/graph_cohort_audit_20261116.md`

## R000236: Can the proposed graph experiment reuse GraLMatch's source-count group-size rule on historical ticker observations?

**verified** · 2026-11-16 · Codex / independent graph protocol review · live

Action: Read the primary EDBT2025 PDF, especially section4.2 and Algorithm1, and compared the rule with repeated dated source records in this project's design.

Outcome: The paper explicitly assumes at most one record per source in each target group when setting maximum group size to the source count, and warns about heterogeneous group sizes. A bridge-review diagnostic without this cap is an adaptation, not a reproduction. Graph cleanup is heuristic; the learned pair matcher provides ML.

Evidence: ["Paper section4.2, page6, lines corresponding to desired maximum group size and one-record-per-source assumption.", "The paper allows pairwise matching methods beyond language-model matchers."]

Limitations: ["No paper benchmark was reproduced and no new model was fitted or scored."]

Next step: Freeze a clearly identified adapted graph diagnostic before evaluating its outcomes.

Sources:

- <https://openproceedings.org/2025/conf/edbt/paper-10.pdf>

Artifacts: `docs/research_contributions/graph_protocol_review_20261116.md`

## R000237: Do the existing primary pair labels already permit a fresh independent legal-issuer graph accuracy claim?

**verified** · 2026-11-16 · Codex / independent graph protocol review · live

Action: Read current results, open questions and cohort/protocol manifests without opening new locked labels; checked the role of the consumed strict primary sample and latest fixed-model comparisons.

Outcome: The strict primary manifest contains only7development units/7pairs and7test units/10pairs, already consumed; sampled pair labels do not automatically establish every implied within-component relation. A fresh source-CIK cohort can test retrospective weak-label mechanics, but cannot become primary legal-identity truth or population accuracy.

Evidence: ["data/experiments/round4_unseen/primary_cohort/cohort_manifest.json", "docs/RESULTS.md latest round-five criterion was not passed.", "docs/OPEN_QUESTIONS.md Q028 and Q044"]

Limitations: ["This worker did not acquire a new primary group benchmark or independently audit every source-CIK association.", "Another worker owns the current cohort feasibility search."]

Next step: Use fresh independent primary group labels if available; otherwise label the run explicitly as a weak-label or descriptive mechanics study.

Artifacts: `docs/research_contributions/graph_protocol_review_20261116.md`

## R000238: Which small comparison can distinguish useful graph review from trivial rejection or oracle-assisted improvement?

**planned** · 2026-11-16 · Codex / independent graph protocol review · live

Action: Specified a proposed frozen rule/ML comparison with confidence-only, graph-only and fixed combined queues; equal review budgets; candidate/family/source-clock controls; direct-pair and closure metrics; and separate review versus blind-withdrawal outcomes.

Outcome: The experiment owner should freeze input/code/model hashes before new scoring. Report unknown labels as budget-consuming, count lost true links and retained coverage, and call removing only known-false edges a perfect-review oracle rather than autonomous repair. Keep both endpoint families out of training and count blocking misses. No final score, gain or acceptance is claimed by this protocol review.

Evidence: ["docs/research_contributions/graph_protocol_review_20261116.md contains the proposed freeze, queues, metrics, failure modes and decision framework."]

Limitations: ["This note is a protocol recommendation, not a hash-bound preregistration of the final selected implementation.", "Any source-derived labels remain limited by source consistency and incomplete corporate genealogy."]

Next step: Integrator records actual frozen choices and feasibility before scoring, then reports negative, mixed or positive results without retuning consumed tests.

Sources:

- <https://openproceedings.org/2025/conf/edbt/paper-10.pdf>

Artifacts: `docs/research_contributions/graph_protocol_review_20261116.md`

## R000239: Is the integrator's concrete new all-pairs SEC-name graph pilot an honest test of the proposed small ML extension?

**planned** · 2026-11-16 · Codex / independent graph protocol review · live

Action: Reviewed the integrator's pre-score plan: reported815name records, exact source-CIK reference equality, all331705unordered pairs, fixed current11-feature logit and rule, static common20-edge review queues and blind withdrawal with a joint false-link/true-link criterion. No records were scored by this worker.

Outcome: Accepted the design as a weak-label retrospective SEC-name grouping pilot, conditional on freezing ties and zero-bridge fallback, retaining isolated nodes, showing positive prevalence/bridge count/density and both rule/ML outcomes. Family components must remain purge units rather than same-issuer labels. The proposed joint gate is descriptive and cannot establish legal-identity accuracy or production adoption.

Evidence: ["Integrator's pre-score design message on16November2026; raw cohort count reconstruction is owned by the cohort worker and integrator.", "docs/research_contributions/graph_protocol_review_20261116.md addendum"]

Limitations: ["This worker did not independently rebuild the cohort or see new results.", "All-pair coverage is limited to the selected records; source-CIK labels remain weak and historical publication clocks are not validated by this task."]

Next step: Freeze the concrete protocol and hashes before scoring, then retain negative or mixed outcomes without policy changes.

Artifacts: `docs/research_contributions/graph_protocol_review_20261116.md`

## R000240: Does the concrete graph evaluator enforce label-blind ranking, equal budgets and scoreless replay before its real-data execution?

**verified** · 2026-11-16 · Codex / independent graph evaluator code review · live

Action: Read evaluator/preparation/graph code and concrete protocol, reported pre-freeze family-count and empty-queue issues, observed fixes, and ran only a synthetic two-node no-accepted-edge evaluation fixture. Recommended a start/end registration-manifest digest guard.

Outcome: Names-only prediction, exact-CIK reference labels joined afterward, common budgets, static queues, label-blind withdrawal, both-scorer joint gate, all-node retention and replay without new scoring were confirmed by code inspection. Synthetic B0 returns a false gate and a fixed header-only CSV queue after the fix. No real scores or fresh labels were inspected by this reviewer.

Evidence: ["scripts/evaluate_graph_pilot_20261116.py", "scripts/prepare_graph_pilot_20261116.py", "src/ticker_afterlife/research_graph_review.py", "Synthetic two-node fixture: B0, joint gate false, fixed queue columns serialized."]

Limitations: ["Full run/replay and hash-drift tests are owned by the integrator; this worker performed no real-data scoring.", "The bridge queue uses confidence ties and is not a pure score-independent graph arm.", "Registration-digest recommendation was sent before freeze; final implementation must be verified by the integrator."]

Next step: Finish meaningful runner tests and freeze code/model/input hashes before the single actual score execution.

Artifacts: `docs/research_contributions/graph_protocol_review_20261116.md`

## R000241: Can a small label-blind graph diagnostic quantify the potential damage of accepted matching edges without imposing one record per source?

**implemented** · 2026-11-16 · Codex / graph diagnostic implementation · live

Action: Independently implemented deterministic bridge-impact, confidence, impact-times-one-minus-score, graph-only and optional edge-betweenness queues. Used iterative bridge traversal and kept truth labels outside the ranking API.

Outcome: The new research-only module ranks accepted undirected equivalence proposals by their original-graph impact or confidence. No production identity records or fitted matchers are changed. Graph ranking is heuristic, not newly trained ML.

Evidence: ["Bridge impact is s*(n-s), counting all separated record pairs rather than claiming all are errors.", "Queues are static and deterministic; no group-size cap tied to source count is used.", "Truth mapping is supplied only to closure_metrics, never rank_review_edges."]

Limitations: ["This is GraLMatch-inspired graph review, not its complete algorithm or a new learned model.", "A correct historical rename can also form a high-impact bridge.", "All queue impacts refer to one edge removed from the original graph, not an iteratively rebuilt queue.", "No real data or test labels were scored by this worker."]

Next step: Root integrates the frozen real-data experiment and compares errors found and closure tradeoffs at a fixed review budget.

Sources:

- <https://openproceedings.org/2025/conf/edbt/paper-10.pdf>

Artifacts: `src/ticker_afterlife/research_graph_review.py`, `docs/research_contributions/graph_method_20261116.md`

## R000242: Do graph closure metrics reveal false splits and unknown-label attrition as carefully as false merges?

**verified** · 2026-11-16 · Codex / graph diagnostic implementation · live

Action: Implemented combinatorial all-known-pair TP/FP/FN/TN accounting, component purity/impurity, split-group counts, direct-edge precision, coverage and unknown-path reporting; validated against brute-force pairwise oracles and deep-graph fixtures.

Outcome: Sixteen focused tests passed. The tests demonstrate both a useful false-bridge removal and a harmful true-bridge removal, and preserve unknown-node path effects without assigning truth to unknown records. Undefined precision/recall denominators return null-compatible None.

Evidence: ["python -m pytest -q tests/test_research_graph_review.py:16 passed.", "Thirty seeded small random graph fixtures reproduce explicit pair confusion and single-edge-removal impacts.", "A2500-node chain passes without recursive DFS.", "All-isolate predictions retain false-negative pairs despite perfect cluster purity."]

Limitations: ["Synthetic software tests do not measure real financial-history accuracy or calibration.", "Group labels must independently represent the chosen issuer/security equivalence target; the metric cannot repair misdefined labels."]

Next step: Retain the full confusion, coverage and unknown-label accounting in the experimental report.

Artifacts: `src/ticker_afterlife/research_graph_review.py`, `tests/test_research_graph_review.py`, `docs/research_contributions/graph_method_20261116.md`

## R000243: Can the proposed small learned matcher and GraLMatch-inspired graph review be tried on genuinely unused local records?

**implemented** · 2026-11-16 · Codex / graph pilot integrator · live

Action: After user authorization, audited previous experiments and alias/family exclusions, selected every remaining historical-stock-pool SEC current/former literal name, fixed the all-pairs experiment and three graph review queues, added a deterministic graph implementation and scoreless replay, and hash-froze the protocol/code/inputs/model before a single score run.

Outcome: Prepared 815 nodes from766CIKs/764known family components after excluding46255CIKs and200472alias keys. All331705unordered pairs were scored once using the unchanged11feature logistic model at0.5 and existing rule at0.8. Exact source CIK equality yields57weak positive pairs across41multinameCIKs, with only8three-name groups. No independent primary equivalence-labelled group cohort was available; the primary-accuracy feasibility gate failed and the run was explicitly limited to weak SEC-name-family association.

Evidence: {"ciks": 766, "execution_receipt": "data/experiments/graph_review_pilot_20261116/execution_completed.json", "fixed_review_budget": 20, "frozen_artifacts_unchanged_at_completion": 385, "new_fits": 0, "nodes": 815, "pairs": 331705, "positive_pairs": 57, "registered_manifest": "data/experiments/graph_review_pilot_20261116/registered_manifest.json", "score_runs": 1}

Limitations: ["Native SEC CIK/name-family labels are not independently adjudicated legal or security identity truth.", "Retrospective name records have unavailable publication/retrieval clocks; no point-in-time claim is made.", "Historical-stock-pool membership is derived scope screening, not new primary verification of common-stock eligibility.", "Only known aliases/family relationships can be excluded; the ancestry is not exhaustive."]

Next step: Preserve the single fixed run and report its direct and transitive results, including failure and coverage costs; this cohort is now consumed.

Sources:

- <https://openproceedings.org/2025/conf/edbt/paper-10.pdf>

Artifacts: `src/ticker_afterlife/research_graph_review.py`, `scripts/prepare_graph_pilot_20261116.py`, `scripts/evaluate_graph_pilot_20261116.py`, `scripts/report_graph_pilot_20261116.py`, `tests/test_research_graph_review.py`, `tests/test_graph_pilot_20261116.py`, `data/experiments/graph_review_pilot_20261116/protocol.json`, `data/experiments/graph_review_pilot_20261116/input/exclusion_manifest.json`

## R000244: Did the existing small ML matcher and graph review produce good results on the fresh SEC-name cohort?

**failed** · 2026-11-16 · Codex / graph pilot integrator · live

Action: Compared fixed rule and logistic predictions on all331705pairs, computed complete connected-component closure metrics, and evaluated confidence, bridge and combined bridge-confidence rankings at the same static20-edge budget. Withdrew every selected edge without consulting labels and applied the predeclared joint criterion.

Outcome: Results are poor overall. Logistic finds21of57source matches with1984false direct links (precision1.0474%,recall36.8421%); the rule finds19with629false links (precision2.9321%,recall33.3333%). Rule combined withdrawal reduces false implied pairs5513to3472 without losing true implied pairs, versus5407false pairs under confidence-only. ML combined reduces60948to43990 but loses3of27true implied pairs; confidence-only keeps all27and leaves57880false implied pairs. The rule graph gate passes, ML graph gate fails and registered joint gate FAILS. No automatic adoption is supported.

Evidence: {"logistic": {"accepted_edges": 2005, "combined_closure_fp": 43990, "combined_closure_tp": 24, "fn": 36, "fp": 1984, "initial_closure_fp": 60948, "initial_closure_tp": 27, "tp": 21}, "metric_file": "data/experiments/graph_review_pilot_20261116/output/metrics.json", "registered_joint_graph_gate": false, "review_disagreements_found": "20/20 for every scorer/ranking; no review-yield advantage", "rule": {"accepted_edges": 648, "combined_closure_fp": 3472, "combined_closure_tp": 23, "fn": 38, "fp": 629, "initial_closure_fp": 5513, "initial_closure_tp": 23, "tp": 19}}

Limitations: ["Positive prevalence is only57/331705=.0172%; many easy negatives and source-label ambiguity constrain deployment interpretation.", "Existing scorer thresholds accept different coverage, so the cross-scorer comparison is not equal-coverage. Graph comparisons are within-scorer at equal review budget.", "All20withdrawn direct edges are source-disagreeing; the3lost true ML relations are implied paths, not true direct edges selected for deletion.", "Splitting large impure components reduces wrong implied pairs but can increase the number of impure components. Do not call the result fewer wrong groups.", "No policy or threshold was retuned on these results; no statistical or population legal-identity accuracy claim is supported."]

Next step: Keep the negative result in the academic project; retain the rule-side graph effect as a bounded diagnostic. Any future adoption requires a separately designed test with new primary group labels and controlled candidate scope.

Artifacts: `docs/GRAPH_ML_PILOT_20261116.md`, `docs/figures/graph_ml_pilot_20261116.png`, `data/experiments/graph_review_pilot_20261116/output/metrics.json`, `data/experiments/graph_review_pilot_20261116/output/review_queues.csv`, `data/experiments/graph_review_pilot_20261116/output/pair_scores.parquet`, `docs/RESULTS.md`, `docs/IDEAS.md`, `docs/OPEN_QUESTIONS.md`

## R000245: Do the graph pilot's calculations reproduce and preserve prior work?

**verified** · 2026-11-16 · Codex / graph pilot integrator · live

Action: Added meaningful module/runner tests, obtained separate pre-score protocol/code review and post-score BFS/confusion audit, replayed saved predictions without invoking scoring, checked hashes and visually inspected the generated comparison figure.

Outcome: Thirty focused tests pass, including deep-graph traversal, brute-force random closure checks, name-only scalar/vector score parity, label-blind queue invariance, complete pair validation, source-label path loss, zero-budget queues and no-fit/no-predict replay. Independent direct/closure/ranking/gate recalculation agrees with saved metrics. Replay verifies331705saved pairs and385unchanged frozen artifacts. No canonical records or existing model artifacts changed.

Evidence: ["python -m pytest -q tests/test_research_graph_review.py tests/test_graph_pilot_20261116.py:30passed", "python scripts/evaluate_graph_pilot_20261116.py replay:PASS,0newfits/predictions,385guardedartifactsunchanged", "Independent result review recomputes confusion and closure from saved score vectors without using the experiment's metric implementation."]

Limitations: ["Passing software tests validates the implementation and reproducibility, not the legal truth of source-derived labels."]

Next step: Complete the full project regression run and append its actual result separately; preserve this experiment for saved-score replay only.

Artifacts: `docs/research_contributions/graph_result_review_20261116.md`, `docs/research_contributions/graph_protocol_review_20261116.md`, `docs/GRAPH_ML_PILOT_20261116.md`

## R000246: Do the graph pilot's saved direct, closure and review metrics reproduce independently without another model execution?

**verified** · 2026-11-16 · Codex / independent graph result audit · live

Action: After the completion marker existed, ran saved-score replay and independently recomputed direct confusion, component closure via breadth-first traversal/group counters, every20-edge blind withdrawal and registered gates from saved vectors/queues only.

Outcome: All independently recomputed counts matched. Replay passed331705saved pairs with385guarded artifacts unchanged and no new fitting/prediction. All815nodes and57same-CIK reference pairs were retained. No frozen artifact was modified.

Evidence: ["python scripts/evaluate_graph_pilot_20261116.py replay: PASS", "Independent saved-output audit: direct/closure/budget/gate PASS", "data/experiments/graph_review_pilot_20261116/execution_completed.json"]

Limitations: ["Saved-score verification checks reproduction and implementation consistency, not the historical truth of SEC-name/CIK labels."]

Next step: Report the measured tradeoffs and failed joint criterion without retuning this consumed pilot.

Artifacts: `docs/research_contributions/graph_result_review_20261116.md`, `data/experiments/graph_review_pilot_20261116/output/metrics.json`

## R000247: Did the existing small learned matcher improve the new all-pairs SEC-name grouping result?

**failed** · 2026-11-16 · Codex / independent graph result audit · live

Action: Compared both frozen scorer outputs on the identical331705candidate pairs and815nodes, using exact source-CIK reference equality and no new threshold selection.

Outcome: No useful matching improvement: logistic has21true/1984false direct links, precision1.05%, recall36.84%, versus rule19true/629false, precision2.93%, recall33.33%. Logistic transitive closure produces60948false implied pairs versus5513for the rule. The extra2true direct links cost1355extra false links on this rare-positive sample.

Evidence: ["data/experiments/graph_review_pilot_20261116/output/metrics.json scorer direct_pairs and before sections", "Only57positive pairs among331705;41multi-name CIKs."]

Limitations: ["All-pairs weak-label prevalence differs from deployment blocking; these precision values are not production/population accuracy estimates.", "Current/former SEC-name association is not independently adjudicated legal/security truth or a point-in-time identity model."]

Next step: Keep existing production data unchanged and preserve this negative out-of-cohort result.

Artifacts: `docs/research_contributions/graph_result_review_20261116.md`

## R000248: Did bridge-confidence review meet the preregistered joint improvement criterion without losing more true implied links?

**failed** · 2026-11-16 · Codex / independent graph result audit · live

Action: Audited static equal20-edge confidence, bridge and bridge-confidence queues and blind withdrawal, keeping all nodes. Recomputed separate and joint acceptance conditions from saved outcomes.

Outcome: Joint gate fails. Rule combined queue removes2041false implied pairs versus106confidence, loses0true pairs in both and passes its gate. ML combined removes16958versus3068but loses3true implied pairs versus0, reducing recall27/57to24/57; its gate fails. All queues find20/20source-disagreeing direct edges, so no direct review-yield gain is demonstrated. Lost true relations are indirect closure pairs; no true direct edge was withdrawn.

Evidence: ["output/metrics.json registered_joint_graph_pilot_gate=false", "Rule per-scorer gate=true; logistic per-scorer gate=false.", "Combined queue family reach: rule28versus26confidence; logistic33versus37confidence.", "Impure components increase44to48(rule) and40to50(logistic) as large mixed components split, despite fewer false implied pairs."]

Limitations: ["The graph-only ML arm removes17837false pairs at the same3true-pair cost; choosing it afterward would not rescue the frozen joint gate.", "Weak-label descriptive gains do not justify automatic database correction or general graph superiority."]

Next step: Describe the graph idea as useful impact diagnostics with mixed/negative overall results; primary group adjudication remains necessary before adoption.

Artifacts: `docs/research_contributions/graph_result_review_20261116.md`, `data/experiments/graph_review_pilot_20261116/output/review_queues.csv`

## R000249: Did the completed graph experiment pass full regression checks while preserving the negative scientific result?

**verified** · 2026-11-16 · Codex / graph pilot release verification · live

Action: Ran the full project pytest suite after the 30 focused graph/runner tests, verified the shared journal, rechecked saved-score replay after tests, checked report links and retained the failed preregistered joint criterion.

Outcome: Full project suite passes:769tests,18warnings,252.09seconds. Warnings concern existing Windows core-count discovery, pandas empty/all-NA concatenation in contextual_v2 and sklearn penalty deprecation in earlier ML tests. They do not change the graph result. The new graph/runner focused suite has30passing tests. Scientific result remains negative: no adoption; no model refit or retuning of the consumed815-node cohort.

Evidence: {"elapsed_seconds": 252.09, "failed": 0, "focused_tests_passed": 30, "full_suite_command": "python -m pytest -q", "joint_scientific_gate": false, "passed": 769, "warnings": 18}

Limitations: ["Software regression success does not validate the source-derived CIK labels as legal truth or turn the failed scientific criterion into a positive result."]

Next step: Deliver the actual comparison and failed criterion; leave canonical resolver/models unchanged and replay saved scores for future reporting.

Artifacts: `data/experiments/graph_review_pilot_20261116/checks/verification.json`, `docs/GRAPH_ML_PILOT_20261116.md`, `docs/research_log.jsonl`, `docs/RESEARCH_JOURNAL.md`

## R000250: Is there academic prior art for learning organizational-change evidence rather than matching company names?

**verified** · 2026-11-16 · Codex / alternative corporate-event ML literature review · live

Action: Read the JaCorpTrack ACL primary publication record/PDF text and inspected its authors' public repository and dataset licence statement.

Outcome: Verified Sawada et al., JaCorpTrack, EMNLP Industry2025, DOI10.18653/v1/2025.emnlp-industry.177. It models organizational changes with company roles before/after and event dates. The Japanese corpus makes its schema/method relevant but not a ready English US ticker training set. Proposed small adaptation is a TFIDF/logit English evidence classifier, not full neural event-table filling.

Evidence: ["ACL publisher metadata and organizational-change schema were checked.", "Repository exposes dataset/original, metadata.csv and src, with dataset PDL1.0/EDINET licence statement."]

Limitations: ["Japanese data do not validate English SEC/exchange extraction.", "No dataset/model was downloaded or executed; code licence scope not fully established."]

Next step: If selected, freeze a small English event-evidence task and manual reference labels, with document/issuer-family separation before training.

Sources:

- <https://aclanthology.org/2025.emnlp-industry.177/>
- <https://aclanthology.org/2025.emnlp-industry.177.pdf>
- <https://github.com/naist-nlp/JaCorpTrack>

Artifacts: `docs/research_contributions/alternative_event_ml_20261116.md`

## R000251: Are there human-labelled English financial-event resources for a small classifier?

**verified** · 2026-11-16 · Codex / alternative corporate-event ML literature review · live

Action: Read primary TradeTheEvent ACL PDF and SENTiVENT publisher text, then checked authors' repositories/current dataset card and licence notice.

Outcome: TradeTheEvent (Zhou,Ma,Liu2021) has ELEVEN types and9721English annotated articles, including acquisition and stock/reverse-split announcements, but no ticker-change/delisting classes. SENTiVENT (Jacobs,Hoste2022,online2021) supplies English company-event annotations with modality/negation; author release preserves288documents and228/30/30train/dev/test membership. These support event classification and factuality-aware triage, not historical ticker/legal identity truth.

Evidence: ["Full TradeTheEvent paper corrected an initial unverified17-type lead to11types; no17-type claim is retained as a verified result.", "TradeTheEvent original random80/20split is not an issuer-disjoint temporal validation.", "SENTiVENT current licence distinguishes original CC BY4 materials, Apache2software and excluded third-party news rights."]

Limitations: ["No task-specific ticker-change or legal-delisting gold labels were verified in these corpora.", "TradeTheEvent root licence was not visible and a data-subdirectory request was blocked.", "A source announcement or a textual factuality label does not prove trading/legal execution."]

Next step: Prefer a declared small public-event reproduction or annotate fresh English notices; compare a fixed keyword rule and TFIDF linear model using macroF1 and class-specific precision/recall.

Sources:

- <https://aclanthology.org/2021.findings-acl.186/>
- <https://aclanthology.org/2021.findings-acl.186.pdf>
- <https://github.com/Zhihan1996/TradeTheEvent>
- <https://link.springer.com/article/10.1007/s10579-021-09562-4>
- <https://huggingface.co/datasets/GillesJacobs/sentivent>
- <https://huggingface.co/datasets/GillesJacobs/sentivent/blob/main/LICENSE>

Artifacts: `docs/research_contributions/alternative_event_ml_20261116.md`

## R000252: Which corporate-event ML directions remain only proposed or blocked?

**planned** · 2026-11-16 · Codex / alternative corporate-event ML literature review · live

Action: Separated a tiny evidence/status classifier proposal from full argument/date extraction, reviewed a direct2026 SEC8K preprint lead and Chinese event-extraction alternatives, and checked local source-review notes.

Outcome: Recommend a bounded identity-relevant-event classifier or proposed/asserted-completed statement classifier. Local notices/filings are available starting documents, not independent labels. The direct SEC8K2026preprint is a useful lead, but arXiv access was blocked and free availability of its Massive-linked dataset was not established. Doc2EDAG's Chinese schema is not a ready US solution. No predictor was trained and no good-result promise is made.

Evidence: ["Current project docs already preserve different legal/trading/publication/retrieval clocks and distinguish announced actions from execution.", "The user requested other ideas; this task remains literature/feasibility work, not authorization to claim new measured performance."]

Limitations: ["Fresh independent labels, per-class minimums and domain transfer are feasibility gates.", "FinBERT sentiment is not a substitute for event labels; parser-labelled training rows are weak supervision."]

Next step: Select one narrow event or statement-status task and freeze source/issuer/document-separated development/final evaluation before fitting.

Sources:

- <https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7087858>
- <https://arxiv.org/abs/2607.08346>
- <https://aclanthology.org/D19-1032/>

Artifacts: `docs/research_contributions/alternative_event_ml_20261116.md`

## R000253: Is there an academic ML task directly about ticker ambiguity that differs from the failed company-name pair matcher?

**verified** · 2026-11-16 · Codex / alternative ticker-text literature review · live

Action: Searched primary academic and author-university sources for cashtag collision classification, checked the Evans et al2019 bibliographic record and methodological abstract, and attempted the institutional PDF and publisher article.

Outcome: Verified Evans, Owda, Crockett and Fernandez Vilas2019, A methodology for the resolution of cashtag collisions on Twitter – A natural language processing & data fusion approach, Expert Systems with Applications127:353–369. It learns exchange-specific tweet association using count vectors with/without company-context corpora. A small dated-context ticker mention classifier is a plausible different prediction task. The original labelled corpus and author code were not verified open.

Evidence: ["Author university record supplies authors, journal, volume127, pages353–369 and count-vector/company-corpus method.", "Institutional PDF redirected to an inaccessible handle; publisher request returned403. Indexed abstract was readable; a full replication was not reviewed."]

Limitations: ["The original study covers LSE Twitter collisions, not verified US historical ticker ownership.", "A new local target needs manually labelled permitted context; new labels and candidate/date coverage are feasibility gates."]

Next step: If selected, freeze a new document/issuer/time-separated context corpus and compare a ticker dictionary/rule against one TFIDF-logit or SVM, keeping retrieval misses and abstentions visible.

Sources:

- <https://www.aaup.edu/about-university/faculty-members/majdi-owda/publications/methodology-resolution-cashtag-collisions>
- <https://www.sciencedirect.com/science/article/pii/S0957417419301812>
- <https://e-space.mmu.ac.uk/622767/8/1-s2.0-S0957417419301812-main.pdf>

Artifacts: `docs/research_contributions/alternative_ticker_text_20261116.md`

## R000254: Can historical OCR entity-recognition research ground a useful small model for collecting older ticker evidence?

**planned** · 2026-11-16 · Codex / alternative ticker-text literature review · live

Action: Read the primary HIPE2022 extended overview and official benchmark/data/evaluation resources; distinguished its historical NER labels from securities labels.

Outcome: Verified Ehrmann, Romanello, Najem-Meyer, Doucet and Clematide2022, Extended Overview of HIPE-2022: Named Entity Recognition and Linking in Multilingual Historical Documents, CLEF2022 working notes. Historical OCR row/token recognition is a prospective adaptation: detect ticker-bearing rows versus headers/other financial text using a small text/shape classifier. HIPE provides methodological precedent and public resources, not ready ticker labels.

Evidence: ["The primary paper describes noisy historical NER/linking and transfer across document types, languages and periods.", "Its neural baseline uses XLM-R; a small CRF/logit would be an adaptation, not an exact reproduction."]

Limitations: ["No model or local annotations were produced.", "Public HIPE entity tags are not ticker, security-type or legal-issuer labels.", "Existing parser claims cannot be recycled as independent extraction gold truth."]

Next step: Annotate original scan rows against page images, include headers/options/warrants as negatives, and freeze whole publication/page/year holdouts before evaluating against the existing parser.

Sources:

- <https://ceur-ws.org/Vol-3180/paper-83.pdf>
- <https://github.com/hipe-eval/HIPE-2022-data>
- <https://github.com/hipe-eval/HIPE-2022-eval>

Artifacts: `docs/research_contributions/alternative_ticker_text_20261116.md`

## R000255: Do FiNER-ORD or FinEntity provide ready public historical ticker/CIK identity labels?

**verified** · 2026-11-16 · Codex / alternative ticker-text literature review · live

Action: Read current primary FiNER-ORDv2 text and author repository, and FinEntity's EMNLP paper/repository; checked actual tag sets, release sizes and version dates rather than relying on secondary dataset descriptions.

Outcome: FiNER-ORDv2 is a2024 arXiv version (first2023) by Shah, Gullapalli, Vithani, Galarnyk and Chava. It releases201 annotated English news articles with PER/LOC/ORG/O tags and code/data under stated CC BY-NC4.0. FinEntityEMNLP2023 ends with979paragraphs/2131entity-sentiment labels, not its4000-sequence initial pool. Neither supplies historical ticker ownership or CIK labels. A small issuer-mention extractor is feasible as a separate upstream component; FinEntity sentiment does not validate ticker disambiguation.

Evidence: ["FiNER-ORD author paper reports135train/24validation/42test articles and separate organization-span labels, not ticker/entity IDs.", "FinEntity final sample is979paragraphs containing2131sentiment-labelled entities; its release states ODC-BY."]

Limitations: ["FiNER-ORD peer-reviewed acceptance was not verified; current author citation is2024 preprint.", "Financial-news NER performance cannot be assumed to transfer to old OCR/notices or legal-identity resolution.", "No package installation, training or accuracy test was performed."]

Next step: If a ready-data teaching module is preferred, compare a dictionary with a small organization-span classifier on the author split and report a separately annotated historical-domain transfer test; keep extraction and identity accuracy separate.

Sources:

- <https://arxiv.org/abs/2302.11157>
- <https://arxiv.org/html/2302.11157v2>
- <https://github.com/gtfintechlab/FiNER-ORD>
- <https://aclanthology.org/2023.emnlp-main.956/>
- <https://github.com/yixuantt/FinEntity>

Artifacts: `docs/research_contributions/alternative_ticker_text_20261116.md`

## R000256: Is learned temporal source reliability a different small ML task from the failed ticker name-matching experiment?

**verified** · 2026-11-16 · Codex / alternative lifecycle and source-quality literature · live

Action: Read current project instructions, ideas, source review, bankruptcy/reassignment reports and source_diagnostics.py; opened the primary VLDB2009 and KDD2015 papers and checked their targets and methods.

Outcome: Verified Dong, Berti-Equille and Srivastava2009 Truth Discovery and Copying Detection in a Dynamic World, and Li et al.2015 On the Discovery of Evolving Truth (DOI10.1145/2783258.2783277). Both motivate learning source quality over time rather than equating majority agreement with truth. KDD2015 includes stock data, but a continuous market attribute rather than ticker identities. A small source-claim staleness/validity classifier is a proposed adaptation, not a reproduced or measured result.

Evidence: ["VLDB2009 primary PDF abstract explicitly models coverage, exactness and freshness, HMM source copying and Bayesian truth histories.", "KDD2015 primary PDF identifies authors/year/DOI and a Stock Record experiment with1000stocks/55sources duringJuly2011; it assumes a continuous information type.", "The current repository has empirical count-based source diagnostics, not a validated learned source-claim truth model."]

Limitations: ["Fresh primary-adjudicated label classes and valid publication/observation clocks remain prerequisites; already inspected examples cannot supply a new independent test.", "Publisher dependence and source-family overlap prevent treating copied sources as independent evidence.", "No reusable author code was verified and no model was trained."]

Next step: If selected, first freeze a bounded new primary-labelled claim cohort, then compare one small classifier with current source rules/family-majority at equal coverage and review budget.

Sources:

- <https://www.vldb.org/pvldb/vol2/vldb09-335.pdf>
- <https://engineering.purdue.edu/~lusu/papers/KDD2015Yaliang.pdf>
- <https://doi.org/10.1145/2783258.2783277>

Artifacts: `docs/research_contributions/alternative_lifecycle_ml_20261116.md`

## R000257: Does a direct US delisting-ML paper supply an easy free lifecycle prediction dataset?

**partial** · 2026-11-16 · Codex / alternative lifecycle and source-quality literature · live

Action: Verified the publisher abstract/DOI for Neuhausler et al.2025, attempted its PDF, checked the primary SDSU author-project profile, and reviewed the JFE voluntary-delisting paper metadata and data discussion.

Outcome: Verified Prediction of Delisting Using a Machine Learning Ensemble, International Journal of Statistics and Probability14(3),2025, DOI10.5539/ijsp.v14n3p58. It is directly relevant to US delistings but the associated author project used subscription WRDS company/market/delisting data and Bloomberg. No free replication dataset or independent public US exit-cause benchmark was verified. The tempting idea is lower priority for a small no-price/free-data addition.

Evidence: ["Publisher abstract specifies8870USfirms1970–2022, quarterly ratios, economic indices and five learners plus ensemble.", "Primary SDSU2024 author-project statement explicitly identifies WRDS subscription and Bloomberg inputs.", "Publisher PDF reader rejected malformed application/pdf' content type; JFE university PDF route encountered anti-bot access denial."]

Limitations: ["An absent source ticker is not an independently identified delisting or failure event.", "Exchange transfers, acquisitions, voluntary exits and bankruptcy require different target labels.", "No full replication or public dataset download was completed."]

Next step: Prefer source-quality or document tasks for a small addition; if delisting risk is chosen, audit independent event labels and historical accounting availability before modelling.

Sources:

- <https://ccsenet.org/journal/index.php/ijsp/article/view/0/52132>
- <https://ccsenet.org/journal/index.php/ijsp/article/download/0/0/52132/56762>
- <https://library.sdsu.edu/news/2024/s3-library-awards>
- <https://doi.org/10.1016/j.jfineco.2024.103832>

Artifacts: `docs/research_contributions/alternative_lifecycle_ml_20261116.md`

## R000258: Does a newly located2026bankruptcy preprint remove the project's existing predictor-collection barrier?

**partial** · 2026-11-16 · Codex / alternative lifecycle and source-quality literature · live

Action: Compared the existing ECL feasibility report with a newly indexed primary arXiv abstract, attempted direct full-text routes and inspected a search-indexed author repository link.

Outcome: Located Zhang et al.2026 Bankruptcy Prediction from10-K Narratives: Evidence from Interpretable Text Scores and Accounting Baselines, arXiv2606.05623, describing a distress dictionary and SEC accounting baselines. Bankruptcy was already a documented project idea. Direct arXiv routes were disabled after the primary abstract appeared in search, and the indexed GitHub repository returned404. Full methods, usable code and actual predictor data were not verified, so this remains a supporting lead rather than an implementation-ready recommendation.

Evidence: ["Primary search result dates preprint4June2026 and identifies Zhen Zhang,Moxuan Zheng,Tongchen Zhang,Luyun Lin,Yiqing Wang,Lixing Lin.", "Repository404 contradicts any claim that a working public implementation was verified this session.", "Existing project audit already obtained ECL metadata but explicitly found no narrative/accounting predictors."]

Limitations: ["Search metadata and an abstract do not verify the detailed experimental design or repository availability; the paper's performance does not transfer to this project."]

Next step: Keep the lead separate from fully reviewed papers; require accessible full text, dated predictor collection and proper eligibility/time/CIK controls before recommending a new bankruptcy run.

Sources:

- <https://arxiv.org/abs/2606.05623>
- <https://github.com/BillZhenZhang/10k-bankruptcy-prediction-open-access>

Artifacts: `docs/research_contributions/alternative_lifecycle_ml_20261116.md`, `docs/BANKRUPTCY_ML_FEASIBILITY.md`

## R000259: Which other academically grounded small ML tasks fit Ticker Afterlife after the failed name/graph experiment?

**verified** · 2026-11-16 · Codex / alternative ML literature integration · live

Action: Reviewed current journals, ideas, source and experiment reports; delegated event-extraction, ticker-text and lifecycle/source-quality searches; personally checked primary conference/journal/author records for SENTiVENT, TradeTheEvent, JaCorpTrack, cashtag collision resolution, HIPE2022 and temporal truth discovery.

Outcome: Ranked corporate-action text classification first because relevant English human event annotation resources are published and the output directly enriches source evidence. Additional proposed targets are historical OCR ticker-row recognition, contextual ticker/cashtag disambiguation and dated source-claim staleness. These are new target/adaptation recommendations, not new fitted results. The previous negative graph result and consumed cohorts are preserved.

Evidence: ["TradeTheEvent2021 EDT has eleven event types and9721Englisharticles, including acquisition and forward/reverse splits, not ready ticker-change/delisting classes.", "SENTiVENT LRE2022 online2021 supplies human event/argument/factuality annotations; current author card documents288articles and228/30/30splits. No payload was downloaded or model run in this review.", "JaCorpTrack EMNLPIndustry2025 directly extracts organizational history before/after names and dates, but the data are Japanese.", "Evans etal2019 directly studies colliding cashtags with text/context classifiers; author-university metadata/abstract were accessible but original open training data/code and full-text access were not verified.", "HIPE2022 concerns noisy historical NER/linking, not stock ticker labels. Dynamic truth-discovery papers support source freshness/copying methods, not direct legal ticker accuracy."]

Limitations: ["A public paper or dataset card is not a completed data download, installation or verified reproduction.", "General event/NER labels do not provide historical ticker ownership, legal event execution or first-trade truth.", "Current corpus terms retain third-party content rights; original cashtag data and free delisting replication data were not established.", "Newer blocked preprints and indexed404repositories remain leads rather than implementation-ready recommendations.", "No teacher acceptance, originality, future performance or superiority over keywords is guaranteed."]

Next step: If the event-classification direction is pursued, first verify the chosen English corpus payload/terms and supported labels, then freeze a narrow task, keyword comparator and untouched document/issuer/event-separated evaluation plus a local transfer sample.

Sources:

- <https://aclanthology.org/2021.findings-acl.186/>
- <https://link.springer.com/article/10.1007/s10579-021-09562-4>
- <https://huggingface.co/datasets/GillesJacobs/sentivent>
- <https://aclanthology.org/2025.emnlp-industry.177/>
- <https://ceur-ws.org/Vol-3180/paper-83.pdf>
- <https://www.aaup.edu/about-university/faculty-members/majdi-owda/publications/methodology-resolution-cashtag-collisions>
- <https://www.vldb.org/pvldb/vol2/vldb09-335.pdf>
- <https://engineering.purdue.edu/~lusu/papers/KDD2015Yaliang.pdf>

Artifacts: `docs/OTHER_ML_IDEAS_20261116.md`, `docs/IDEAS.md`, `docs/OPEN_QUESTIONS.md`, `docs/research_contributions/alternative_event_ml_20261116.md`, `docs/research_contributions/alternative_ticker_text_20261116.md`, `docs/research_contributions/alternative_lifecycle_ml_20261116.md`

## R000260: What would make the recommended event-reader experiment small, useful and honestly evaluated?

**planned** · 2026-11-16 · Codex / alternative ML literature integration · live

Action: Wrote a prospective narrow event-classification plan, with train-only TF-IDF, one logit/SVM candidate, strong keyword and majority baselines, preserved source labels, multilabel support, provenance-backed evidence and explicit local notice-domain transfer checks; added Q045.

Outcome: Recommend classifying supported corporate-event evidence before attempting full names/dates extraction. Dates and before/after roles require separate labels. Pending/completed statement-status classification is an optional adaptation, not a direct interpretation of existing modality labels. No new training, scoring or canonical changes were performed.

Evidence: ["The original SENTiVENT paper distinguishes epistemic certainty and negation, notes modality-agreement limits, and does not make these labels proof of actual legal completion.", "The published event/NER corpora do not justify a hypothetical ticker-change/delisting class without additional annotation.", "Historical OCR and source-validity alternatives require genuinely new manual scan/primary-evidence labels rather than parser/resolver outputs as gold truth."]

Limitations: ["There are no new measured results for any proposed alternative."]

Next step: Use a separately registered experiment and genuinely untouched final data if the user chooses implementation; do not retune consumed name/graph/reassignment tests.

Artifacts: `docs/OTHER_ML_IDEAS_20261116.md`, `docs/OPEN_QUESTIONS.md`

## R000261: Do the current local slides and speech match the project's current evidence and completed experiments?

**verified** · 2026-11-17 · Codex / independent slides factual audit · live

Action: Read the current status, quality, results, journals and source registers; extracted all local slide/speech PDF text and HTML; compared the older deliverables with revision-three narrative and current measured ML reports.

Outcome: The local PDFs and HTML are older, materially overclaiming artifacts. Identified unsupported completeness/free-public/daily-service/uniqueness claims, provider comparison simplifications, source-agreement certainty, a conflation of ticker-link errors with survivorship bias, and proposed survival models presented as if completed. Revision three is safer but its20508issuer-ID count is stale; current in-scope count is23372storedissuerIDs. Proposed correction wording is documented; this worker did not edit the deck or certify its native state.

Evidence: ["presentation/Ticker_Afterlife_slides.pdf:3pages, including 'Full history. Free. Every day.', allNYSE+NASDAQ and outdated proposed model list.", "presentation/Ticker_Afterlife_speech.pdf asserts nobody gives free full history, certainty from agreeing sources and future Cox/forest/C-index plans.", "docs/STATUS.md latest audited scope30985periods25451symbols23372issuerIDs; DATA_QUALITY auditPASS0errors142435warnings.", "docs/SOURCE_REVIEW.md already documents existing symbology alternatives and source-dependent/date-quality limits."]

Limitations: ["This worker reviewed local deliverables and source files, not the live native deck.", "Current provider products were not independently browsed; recommend removing unsupported comparison claims rather than replacing them with new categorical claims.", "Stored coverage counts are not market completeness or independently verified legal/security history."]

Next step: Parent should revise authoritative deck and regenerate synchronized slides/speech/HTML, preserving current factual scope and uncertainty.

Artifacts: `docs/research_contributions/slides_fact_audit_20261117.md`, `presentation/session7/revision3_narrative.json`

## R000262: Which dated ticker examples and ML findings can be presented without overstating historical accuracy?

**verified** · 2026-11-17 · Codex / independent slides factual audit · live

Action: Rechecked current scalar API results for three S/date snapshots and compared measured ticker-first-return and name/graph experiments with the old presentation proposals.

Outcome: Current read-only lookup gives SearsCIK319256on2004-06-01, SprintCIK101830on2010-06-01 andSentinelOneCIK1583708on2024-06-03. These are query snapshots, not exact boundary adjudications. Recommended one clearly named measured pilot: ticker first-return model finds7of49known targets among189priorities with182non-events, so precision3.70% and recall14.29%; target is observed vendor-CIK change, not confirmed legal reuse. Separate latest name/graph pilot also fails; no improvement or new event-reader model should be claimed.

Evidence: ["ticker_afterlife.api.resolve('S','2004-06-01'),('S','2010-06-01'),('S','2024-06-03) reproduced stored issuer results.", "Sears output has start_from_magazine_list flag and Sprint uses observation bounds; period endpoints must not become exact exchange handoff dates.", "TICKER_REASSIGNMENT_ML_PILOT.md:1883resolvedtestepisodes,4unknown,49targets,7in189prioritycases; measured fixed competing-risk logistic hazard.", "GRAPH_ML_PILOT_20261116.md:logit21true1984false versusrule19true629false; combined graph withdrawal loses3trueimpliedpairs and failsjointgate."]

Limitations: ["API OK status does not independently verify all daily legal/security boundaries; both ML tasks use source-derived retrospective associations."]

Next step: Use one measured ML result in the core and reserve other failed experiments and proposed extensions for notes/Q&A; retain false-alert denominators on the chart.

Artifacts: `docs/research_contributions/slides_fact_audit_20261117.md`, `docs/TICKER_REASSIGNMENT_ML_PILOT.md`, `docs/GRAPH_ML_PILOT_20261116.md`

## R000263: Does the old speech fit the requested under-four-minute delivery?

**verified** · 2026-11-17 · Codex / independent slides factual audit · live

Action: Counted approximate spoken words in the speech PDF after removing visible headings/cues, compared revision-three speech length, and estimated conservative timing at slow English speaking rates with pauses.

Outcome: Old PDF has approximately618spokenwords, about5m57s at110wpm plus20seconds pauses, so its four-minute label is unreliable. Revision three has approximately319words. Recommended350–370spokenwords with around20seconds pauses and actual rehearsal;370words at105wpm plus20seconds is about3m51s. Suggested a three-slide problem→datedlookup/evidence→measuredML/deliverable arc with one main claim per slide.

Evidence: ["PDF text extraction plus regex word count:618approximate spoken words.", "Revision3speech word counts99,108,112 by the audit tokenizer.", "Timing formula is words*60/wpm+pause_seconds; no actual rehearsal was observed."]

Limitations: ["Tokenizer and spoken number expansion affect word counts; timing estimates do not guarantee delivery speed."]

Next step: Parent should finish the revised exact speech, count its actual spoken words, allocate slide timings and verify through rehearsal or explicitly label estimated timing.

Artifacts: `docs/research_contributions/slides_fact_audit_20261117.md`, `presentation/Ticker_Afterlife_speech.pdf`, `presentation/session7/revision3_narrative.json`

## R000264: Do the revised revision-four slides, speech and PowerPoint exports resolve the factual and timing issues?

**verified** · 2026-11-17 · Codex / independent final slides audit · live

Action: Read all revision-four slide/speech PDF text, narrative fields and PowerPoint text/speaker notes; compared the dated examples, current count, measured pilot denominators, status language and graph-note caveat with the audited project reports. Rechecked exact speech parity and chart proportion using exported files.

Outcome: Final factual audit passes on the local revision-four artifacts. The misleading full-history/provider/uniqueness guarantees and uncompleted-model claims are removed. Current scope count is labelled23372storedhistoricalissuerIDs and incomplete; publicreleaseisplanned. S examples remain datedlookups. The measured pilot correctly reports7of49targetevents among189priorities with182non-events, weakprediction andnotdeployed. PowerPointnotes contain the exact core speech and separate graphfailure caveat. No material remaining factual issue was found.

Evidence: ["presentation/Ticker_Afterlife_slides.pdf:3pages; presentation/Ticker_Afterlife_speech.pdf:1page; presentation/Ticker_Afterlife_slides.pptx:3slides.", "Exact narrative speech substring matches all three PowerPoint speaker-note fields.", "ML bar width ratio19.26/(19.26+500.74)=.03703846, matching7/189=.03703704 within rendering rounding.", "Whitespace word counts92+106+118=316. Hyphen-expanded spoken-token count94+108+123=325.", "Conservative timing325words at90wpm plus20seconds pauses=236.67seconds;316-count estimate=230.67seconds."]

Limitations: ["This worker checked local exports and text, not the final live nativePage or a PowerPointapplication rendering.", "Timing is estimated from word counts, not an observed rehearsal; hyphen treatment affects counts and a slowdelivery has little sparemargin.", "Presentation accuracy does not establish population legal/security identity accuracy or ML predictiveusefulness.", "No claim of an additional Librarycopy was verified by this worker."]

Next step: Deliver the audited synchronized artifacts, describe timing as an estimate and advise one rehearsal; parent may integrate this contribution once.

Artifacts: `presentation/session7/revision4_narrative.json`, `presentation/Ticker_Afterlife_slides.pdf`, `presentation/Ticker_Afterlife_speech.pdf`, `presentation/Ticker_Afterlife_slides.pptx`

## R000265: Can the presentation explain the identity problem, actual deliverable and measured ML result in under four minutes without overstating scope or performance?

**implemented** · 2026-11-17 · Codex / slide speech editor · live

Action: Reviewed the current status, prior native-deck narrative, failed graph report, ticker-return pilot and research registers; drafted three concise English slide speeches and optional Q&A. After integrator steering, retained the measured ticker-return study in the core and moved the later graph failure into Q&A.

Outcome: Prepared revision4_story_draft.md with 336 spoken words ([99, 117, 120]), counting written-out numbers. At100words/minute plus20seconds of pauses the estimate is 221.6seconds. Core claims retain incomplete coverage, current scoped issuer-ID count, planned public release, observed identifier-change target,7events/189priorities/182non-events, weak prediction and no deployment. The separate graph pilot failure remains explicit in optional Q&A.

Evidence: ["docs/STATUS.md:23,372in-scope stored issuerIDs, latest audit16November2026.", "docs/TICKER_REASSIGNMENT_ML_PILOT.md:7of49known targetevents among189prioritycases,182non-events,4unknowncases.", "docs/GRAPH_ML_PILOT_20261116.md:separate failed name/graph pilot remains in optional Q&A.", "Timing is a word-count estimate, not an actual timed recording."]

Limitations: ["No slide deck or exports were edited by this worker. Integrator chooses final slide wording/layout.", "The English delivery must be rehearsed; actual duration depends on speaking rate and pauses.", "The return forecast is retrospective vendor-observation prediction, not verified legal reuse, an exact return date or a deployed service."]

Next step: Integrator should match speaker notes and PDFs to the final approved wording, visually review slide hierarchy, and verify actual rehearsal timing.

Artifacts: `presentation/session7/revision4_story_draft.md`

## R000266: Were the current slides and spoken text accurate, synchronized and short enough for a four-minute presentation?

**corrected** · 2026-11-17 · Codex / presentation revision4 integrator · live

Action: Compared the local slide/speech PDFs and HTML with the saved native deck and revision3content; read current source/results registers; delegated fact and story audits; preserved superseded files and rebuilt the three-slide narrative from shared content/layout JSON.

Outcome: Local PDF/HTML/speech were an older misleading revision, while the saved deck was safer but had an obsolete20508issuer count. Removed completeness/uniqueness/provider and certainty claims, clarified ticker identity versus survivorship bias, replaced handoff assumptions with checked lookup snapshots, updated to23372storedin-scopeissuerIDs, and presented the actually measured weak ticker-return pilot. The separate failed graph study remains in optional Q&A.

Evidence: ["Old local speech approximately618words exceeded a slow four-minute delivery; new core316spokenwords includes written-out numbers.", "Current scoped count is23372storedhistoricalissuerIDs, not verified independent businesses or complete market coverage.", "Measured ticker-return study:7of49events found among189priorities,182prioritynon-events,42eventsmissed;4unresolvedepisodes remain separate in notes.", "Native deck page6461a7b826a88191b8abbe878bf3e9cc was sequence12 before edit and sequence13 after successful commit."]

Limitations: ["The talk presents one study for coherence; it does not imply other matching experiments succeeded.", "Source-derived identifier changes are not proof of unrelated-company reuse, released symbols, bankruptcy or legal event execution.", "A public permitted-source release remains planned; no return improvement, complete history or live service is promised."]

Next step: Use the synchronized revision4deck and one-page speech, rehearse once and preserve the optional caveats for questions.

Artifacts: `presentation/Ticker_Afterlife_slides.pptx`, `presentation/Ticker_Afterlife_slides.pdf`, `presentation/Ticker_Afterlife_speech.pdf`, `presentation/ticker_afterlife_talk.html`, `presentation/session7/revision4_narrative.json`, `presentation/session7/Speech_EN_under4min_v4.txt`, `presentation/session7/revision4_audit_20261117.md`, `presentation/session7/superseded_before_revision4`

## R000267: Do the saved deck, editable PowerPoint, PDF and speech retain the same checked content without layout errors?

**verified** · 2026-11-17 · Codex / presentation revision4 integrator · live

Action: Rendered and visually reviewed all three saved-deck/PDF slides and the one-page speech, checked every layout box and font-measured text width, reopened the PowerPoint programmatically, verified exact speech notes and metric labels, and confirmed native commit persistence and preserved slide IDs.

Outcome: Checks pass:3slides in each deck format,1speechPDFpage,316spokenwords, exactcore notes, visible7/49and189/182denominators, bounds/width checks and no outdated provider/model claims. Timing with20seconds pauses is3:51at90wpm,3:40at95wpm and3:30at100wpm. Native sequence13 is committed and the original3slideIDs are retained. The quantitative bar uses editable vector shapes.

Evidence: {"estimated_seconds_at_100wpm": 209.6, "estimated_seconds_at_90wpm": 230.6666666667, "estimated_seconds_at_95wpm": 219.5789473684, "layout_checks": "PASS", "native_commit_sequence": 13, "pause_seconds": 20, "pdf_and_native_visual_review": "PASS", "powerpoint_notes_parity": "PASS", "slides": 3, "speech_pdf_pages": 1, "spoken_words": 316}

Limitations: ["Timing is estimated, not an observed rehearsal; a substantially slower delivery can exceed the target.", "The editable PowerPoint was reopened with python-pptx and compared structurally; no inspection inside the PowerPoint application is claimed.", "No scientific data, model or prior experimental outcome was changed for the presentation."]

Next step: Deliver the revised saved deck and local export links; keep exact speech and optional evidence notes together.

Artifacts: `presentation/session7/build_revision4.py`, `presentation/session7/delivery_manifest_v4.json`, `presentation/session7/audit_20261117/revision4_montage.png`, `presentation/session7/audit_20261117/revised_speech_page1.png`

## R000268: Could additional standalone persistent export copies be saved after the existing native deck was updated?

**blocked** · 2026-11-17 · Codex / presentation delivery · live

Action: Fetched the current file-transfer helpers, moved helper staging into the project after outside-project patch restrictions, and attempted the required ordered prepared-upload helper on the PowerPoint and two PDFs. Kept the successfully committed native deck and all validated local exports.

Outcome: Additional standalone upload stopped before transfer because the local helper bridge reported prepare_uploads unavailable. No completed additional upload or Library file IDs are claimed. The existing saved native presentation, including its full speech notes, is committed atsequence13 and local PowerPoint/PDF/speech exports exist.

Evidence: ["Helper exited1with message: library upload failed: Library prepare_uploads is not available.", "Native edit independently returned committed_sequence13 and read-only render/content inspection confirmed the update.", "Local formats passed page-count, content, note and layout verification."]

Limitations: ["Standalone local export existence is not evidence of a successful extra persistent upload."]

Next step: Use the updated existing saved deck and its notes as the persistent presentation; provide the checked local download exports without claiming an extra upload.

Artifacts: `presentation/session7/delivery_manifest_v4.json`, `presentation/session7/revision4_audit_20261117.md`
