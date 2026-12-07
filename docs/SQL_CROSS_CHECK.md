# SQL cross-check (snapshot 2026-11-10)

`sql/renewal_review.sql` rebuilds the core logic from the raw CSV in DuckDB: current lines, line types, pricing mode, next-term links, effective configuration, price-history chains (recursive CTE) and the seven review buckets. `code/sql_cross_check.py` runs it and compares it with the Python pipeline.

| Measure | SQL result |
|---|---:|
| Transactions | 21,936 |
| Current lines | 859 |
| Current customers | 702 |
| Product lines | 601 |
| Lines with a linked next term | 62 |
| Renewal terms traced | 10,107 |
| Standard 4% / reduced 2.5% / no uplift / manual | 283 / 65 / 227 / 26 |
| Product ARR with no uplift | $1,632,973 |
| 4% scenario on that ARR | $65,319 |
| Buckets A to G | 183 / 22 / 26 / 150 / 16 / 16 / 289 |
| Core review customers (A+B+C) | 231 |
| Historical-omission lines | 150 |

## Comparison with the Python pipeline

| Check | Result |
|---|---|
| line type, all current lines (859 lines) | identical |
| pricing mode of the current term  | identical |
| linked next term (62 lines with a next term) | identical |
| effective configuration  | identical |
| years since last increase, no-uplift lines (227 lines, max abs diff 0.00) | identical |
| chain length, no-uplift lines  | identical |
| historical-omission signal (150 lines) | identical |
| review bucket, all customers (702 customers) | identical |
| no-uplift ARR (SQL 1,632,973, Python 1,632,973) | identical |

## Notes

- Both implementations read the same raw file and use the same rules; they are written independently, so a mismatch points to a logic or data-handling error in one of them.
- The predecessor of a consolidated renewal (one term that renews two lines) is chosen as the same item first, then the first listed reference.
