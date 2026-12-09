# Claude: continue Ticker Afterlife with its shared research journal

Read `AGENTS.md` first and follow its shared logging protocol. The user explicitly
wants Claude and Codex to maintain one factual project history.

Before working, read `docs/RESEARCH_JOURNAL.md`, the latest
`docs/research_log.jsonl`, `docs/OPEN_QUESTIONS.md` and `docs/IDEAS.md`.
Before quoting results, read the current status and quality reports.

After meaningful research or implementation, write a contribution with
`actor: "Claude"`, including questions investigated, sources attempted, failed
paths, results, corrections, decisions and next steps. Append and regenerate:

```text
python scripts/log_research.py append --input docs/research_contributions/claude_SESSION.json
python scripts/log_research.py verify
```

Do not rewrite prior records or label an access failure as proof of nonexistence.
Mark retrospective reconstructions, hypotheses and unverified novelty clearly.
Append corrections with `supersedes` when older conclusions turn out wrong.
Update `docs/OPEN_QUESTIONS.md` and `docs/IDEAS.md` as appropriate.

If these files are unavailable in a different Claude interface, ask the user to
attach them or provide repository access. A standalone Claude chat does not
automatically see this workspace. Never claim logging or shared access happened
without actually reading/writing the files.
