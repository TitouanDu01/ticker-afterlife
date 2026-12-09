# Ticker Afterlife project instructions

This repository is the ticker_afterlife research and software project.

## Shared research record — all assistants

At the start of every research or implementation session, read:

1. `docs/RESEARCH_JOURNAL.md` and the latest `docs/research_log.jsonl` records.
2. `docs/OPEN_QUESTIONS.md`, `docs/IDEAS.md` and `docs/SOURCE_REVIEW.md`.
3. Current `docs/STATUS.md` and `docs/DATA_QUALITY.md` before quoting counts.

The user needs an honest account of how this project was developed. Before
finishing a substantial task, append meaningful research questions, source
attempts, dead ends, experiments, findings, corrections, decisions and next steps
to the same journal. Record failures and limitations as carefully as successes.
Trivial navigation and repeated polls do not need separate entries.

Create a JSON object/list in `docs/research_contributions/`, then run:

```text
python scripts/log_research.py append --input docs/research_contributions/YOUR_FILE.json
python scripts/log_research.py verify
```

Required fields: `question`, `action`, `outcome`, `status`. Also include `actor`,
`event_date`, `source_urls`, concrete `evidence`, `artifacts`, `limitations`,
`next_step` and `tags` where useful. Allowed statuses: verified, implemented,
blocked, rejected, open, partial, corrected, failed, planned, superseded.
Use `record_origin=retrospective` when reconstructing earlier work from reports.
Preserve the real recording time; do not invent exact historical timestamps.

Never edit old JSONL entries to conceal an error. Append a correction with
`supersedes` referring to the old entry ID. Rendered Markdown is generated, so
use the script to update it. Check whether a contribution was already imported
before appending it. Parallel workers write separate contribution files; one
integrator appends them to the central journal.

Keep notes factual and concise: public questions, evidence, experiment results
and decision summaries, not hidden reasoning transcripts. Never log secrets,
credential URLs, user-agent contact details or private configuration contents.
Separate a verified source from a proposed collector, a downloaded file from an
untested link, and an access blocker from proof that data does not exist.

## Research and data quality

- Do not claim complete US history or novelty without evidence.
- Keep issuer, security and exchange identities distinct.
- Price coverage, IPO, index membership, filing, publication and retrieval dates
  have different meanings. A source's filename or government origin is not proof
  of time accuracy. Preserve contrary evidence and provenance.
- Preserve held-out reference datasets outside ingestion/training.
- Quarantine disputed claims; do not silently overwrite raw source evidence.
- Run meaningful regression tests and release invariants for relevant changes.
- Update the open questions and ideas registers after material findings.

Claude-specific entry instructions are in `CLAUDE.md`; both files point to the
same record. Do not claim another assistant has read the journal unless observed.
