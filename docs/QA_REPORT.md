# Validation and QA Report

**Project:** RenewalLens — Subscription Renewal Intelligence  
**Snapshot:** 2026-11-10  
**Data status:** Fully synthetic

## Reproduction record

The source package's full clean run completed from fresh `processed/` and `outputs/` directories. It regenerated both synthetic snapshots, ran the October 28 baseline pass and the November 10 full analysis, and rebuilt the analysis outputs.

| Check | Result |
|---|---:|
| Earlier snapshot | 2026-10-28 — 21,838 rows; 703 current customers; 240 core-review customers |
| Earlier snapshot baseline checks | 5/5 passed |
| Latest snapshot | 2026-11-10 — 21,936 rows; 859 current lines; 702 current customers |
| Latest full QA | 47/47 passed; 0 failed |
| Core-review customers | 231 |
| Long-standing core-review customers | 119 |
| Bucket / review-group recovery | 702/702 across 23 scenario archetypes |

## Data integrity

- The latest export contains 21,936 rows and 46 fields.
- It contains 1,602 distinct synthetic customer identifiers.
- Transaction numbers are unique.
- Order numbers are unique at the generated-order level; multiple transaction rows may share an order number when they belong to the same order.
- Customer domains use the reserved `.example` namespace.
- Non-numeric customer identifiers use synthetic prefixes.
- The ground-truth file is used only for validation and is excluded from ranking features.
- The 2026-10-28 snapshot is a generated earlier view used for continuity checks.

## Ground-truth boundary correction

Twelve generated customers have a non-cancelled current service term overlapping the 2026-11-10 snapshot and a separately cancelled later renewal transaction. The answer key classifies the current term as active, bucket A, and Core review. This aligns the label with the underlying transaction dates and cancellation status. The transaction exports were not altered.

## Analysis validation

- Priority score excludes ARR.
- Monthly recurring revenue is used to compare terms with different billing durations.
- Renewal links, current-line logic, price-history signals, account grouping, case evidence, workbook fields, and scenario labels are covered by the notebook QA checks.
- Eight of nine planted signals have 100% recall; the large non-standard-increase signal is recovered in 7 of 8 cases (87.5%).
- Ranking evaluation on 231 core-review customers: priority-score AUC 0.709 versus 0.462 for ARR-only sorting.
- Top-25 clean share is 64%, compared with a 62.8% base rate. This is a modest 1.2 percentage-point lift.
- Sensitivity analysis across 2,000 weight draws: median rank correlation 0.981, fifth percentile 0.949, top-25 overlap 88%, and P1 overlap 95.5%.

## Validation boundary

The generator and analysis share the same planted scenario definitions. The recovery and ranking checks show that the pipeline behaves consistently on this controlled synthetic dataset; they are not independent or external validation and do not establish performance on live customer data.

## Reproduction

From the repository root:

```bash
./run_pipeline.sh
```

The script installs pinned dependencies unless `SKIP_DEPENDENCY_INSTALL=1` is set. It removes and recreates `processed/` and `outputs/`, regenerates the data, and rebuilds the analysis reports.

## Scope limitations

The synthetic export does not include signed contracts, CRM history, customer or contract status, current list prices, a reliable price-lock field, customer satisfaction, churn risk, or notice requirements. A missing adjustment is a review signal only. No live system is accessed or modified, and no price change is recommended or executed.
