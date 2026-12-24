# Data status

Most recent listing in the table: 2026-12-18. Sources last read on 2026-12-24. Not refreshed in that run: nasdaq_symbol_changes.

NYSE and NASDAQ common stocks and ADRs, the tables shown on the site.

| | |
|---|---:|
| Stocks, dead or alive (one permanent ID each) | 26,630 |
| Stocks no longer listed | 21,331 (80%) |
| Ticker periods (one stock, one ticker, two dates) | 31,504 |
| Different tickers | 25,707 |
| Tickers held by at least two different stocks | 3,822 |
| Free tickers ranked by the model | 16,147 |

## Weak points

| | |
|---|---:|
| Periods starting before 1993 | 7,963 |
| Periods known from one source only | 15,570 (49%) |
| Ended periods without a known reason | 13,184 (50%) |

## Model

| | AUC (95% interval) | Average precision | Taken in the first 100 | Taken in the first 400 |
|---|---:|---:|---:|---:|
| **This model** | 0.76 (0.75 to 0.78) | 0.014 | 3.0 | 8.5 |
| Shortest tickers first | 0.59 | 0.005 | 1.3 | 3.3 |
| Most common in English texts first | 0.65 | 0.008 | 1.4 | 5.6 |
| Freed most recently first | 0.48 | 0.003 | 0.1 | 0.5 |
| Logistic regression, same variables | 0.74 | 0.013 | 2.9 | 6.8 |
| Random order | 0.50 | 0.004 | 0.4 | 1.5 |

Test: 2023-01-01 to 2026-06-30. 198,695 rows, of which 748 were followed by a new holder within three months. Taken in the first 100: tickers really taken among the 100 ranked first, average per quarter. AUC: how often a ticker that was taken is ranked above one that was not (0.50 is a coin flip). Average precision: high when the tickers really taken are near the top of the list.

This page is written by `scripts/write_status.py`.
