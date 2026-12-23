# Research

| Folder | Question | Result |
|---|---|---|
| [ticker_reuse](ticker_reuse) | Which free ticker is taken again within three months? | the model shown on the site |
| `ticker_change` | Which company changes its ticker within a year? | weak: test AUC of 0.58, against 0.50 at random |
| `delisting` | Which company leaves the exchange within a year? | weak: test AUC of 0.59 for all exits. Only 24 of the 106,236 test rows are failures (last price under USD 1), too few to conclude |

The two pilots are single scripts (`pilot.py`) with their scores in `results.json`.
`ticker_change` reads the full identity table. `delisting` also needs daily prices, which are not
in the repository (`DAILY_BARS` gives their folder).
