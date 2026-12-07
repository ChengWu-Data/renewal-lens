# RenewalLens
### Subscription Renewal Intelligence

**An explainable analytics pipeline for subscription renewal review, pricing-gap detection, and evidence-based prioritization.**

[Decision Brief (PDF)](outputs/decision_review/Pricing_Gap_Decision_Review.pdf) ·
[Editable Decision Brief (PPTX)](outputs/decision_review/Pricing_Gap_Decision_Review.pptx) ·
[Review Workbook (XLSX)](outputs/decision_review/Subscription_Pricing_Review.xlsx) ·
[QA Report](docs/QA_REPORT.md) ·
[SQL Cross-Check](docs/SQL_CROSS_CHECK.md) ·
[Review Economics](docs/REVIEW_ECONOMICS.md) ·
[Pilot Design](docs/PILOT_DESIGN.md) ·
[Data Dictionary](DATA_DICTIONARY.md)

> **Synthetic-data project.** Every account name, customer identifier, transaction ID, contract ID, domain, product label, price, date, renewal setting, and validation label in this repository is generated. The project does not contain live customer records and does not connect to a production billing, CRM, or payment system.

**Author:** Cheng Wu  
**Implementation:** Independently designed, implemented, validated, and documented by Cheng Wu.  
**Academic context:** Developed in the context of Columbia University's capstone. The public portfolio version is generalized and does not include sponsor-identifying materials or institutional / sponsor logos.

---

## Table of contents

- [Overview](#overview)
- [Individual contribution](#individual-contribution)
- [Business problem](#business-problem)
- [What the project does](#what-the-project-does)
- [Results at a glance](#results-at-a-glance)
- [Methodology](#methodology)
- [Validation and robustness](#validation-and-robustness)
- [SQL implementation](#sql-implementation)
- [Review economics](#review-economics)
- [Pilot design](#pilot-design)
- [Visual results](#visual-results)
- [Repository contents](#repository-contents)
- [Run the project](#run-the-project)
- [Data files](#data-files)
- [Key assumptions](#key-assumptions)
- [Limitations](#limitations)
- [Technology](#technology)
- [Authorship and license](#authorship-and-license)

## Overview

RenewalLens is a reproducible Python analytics project that turns transaction-level subscription billing records into a customer-level renewal review queue.

The pipeline reconstructs which subscription lines are current, links successive renewal terms, compares prices on a monthly basis, identifies patterns that may explain a missing renewal adjustment, and ranks accounts for human review. It then produces supporting evidence, scenario sizing, sensitivity analysis, an Excel review workbook, case reviews, and a decision brief.

The goal is not to automate price increases. A missing renewal adjustment is treated as a **signal to investigate**, not proof that a customer should be charged more. The output is designed to help a commercial or account-operations team decide what needs checking, what evidence is available, and what remains unknown.

The repository includes the synthetic input data, a seeded data generator, the source analysis notebook, an executed notebook, supporting documentation, figures, and reproducible report outputs.

## Individual contribution

I independently completed the implementation and project deliverables, including:

- Designed the synthetic billing-data structure and seeded scenario generator.
- Built the transaction audit, current-subscription logic, renewal-chain reconstruction, and monthly price-history comparisons.
- Defined the review buckets, nine evidence signals, seven-component priority score, and separate first-case suitability screen.
- Implemented ground-truth recovery checks, ranking evaluation, and sensitivity analysis.
- Built the Jupyter analysis workflow, Excel review workbook, account-level case reviews, analytical figures, and decision brief.
- Reimplemented the core logic in SQL (DuckDB) and cross-checked it against the Python pipeline.
- Built a review-economics model (break-even churn, review order and capacity) under stated assumptions.
- Designed the first-wave pilot: metrics, control group, sample size and analysis plan.
- Wrote the documentation, QA checks, and reproducible run pipeline.

The course context was a capstone registered under a group designation. This repository describes the work I personally designed and implemented.

## Business problem

Subscription billing exports are transaction-oriented, while renewal decisions are usually customer- and contract-oriented. A single customer may have:

- Several products with different renewal settings.
- Multiple historical terms connected through renewal references.
- A future term that has already been generated.
- A manual renewal amount instead of an automatic adjustment.
- Discounts, fees, revenue-share lines, or self-service plans that should not be treated like standard product subscriptions.
- A long price history in which the latest transaction alone does not explain the current configuration.

A simple filter for rows with no renewal factor can therefore create a misleading review list. It may include valid exceptions, recently repriced accounts, manual agreements, or non-product lines.

RenewalLens addresses this by reconstructing the subscription history first, then separating the evidence into mutually exclusive customer buckets and overlapping review signals.

## What the project does

### 1. Audits the billing export

The data-quality pass checks row counts, field completeness, identifier uniqueness, customer-to-name consistency, contract linkage, date validity, renewal references, amount fields, and agreement between the export's `Active` flag and the snapshot-date rule.

### 2. Classifies transaction lines

Each transaction is assigned a line type, including:

- Product / data feed
- Self-serve plan
- Credit card fee
- Discount
- Revenue share
- Zero / negative adjustment

Fees and other ancillary items are not treated as ordinary product subscriptions.

### 3. Reconstructs current subscriptions and renewal chains

A current line is defined as a non-cancelled transaction whose start and end dates include the snapshot date:

`Start Date <= as-of date <= End Date`

The pipeline links current terms to an already-generated next term using renewal references and, where needed, same-contract / same-item / consecutive-date logic. When a next term exists, its renewal configuration is used to assess the effective setting.

### 4. Normalizes prices before comparing terms

The analysis compares monthly recurring revenue (MRR), not just the transaction's face amount. This helps avoid interpreting a change from monthly to annual billing as a price change when the monthly economics are unchanged.

### 5. Builds a customer-level evidence profile

The pipeline traces renewal history and identifies nine overlapping signals. These include historical periods without an automatic uplift, manual pricing, recent repricing, mixed configurations across products, large non-standard increases, previously configured factors that are now missing, ended discounts, and price decreases in the recorded history.

Signals are reasons to inspect the account. They are not contractual findings.

### 6. Creates review buckets and a priority queue

Current customers are assigned to seven mutually exclusive buckets:

| Bucket | Meaning | Review treatment |
|---|---|---|
| A | No uplift on any product line | Core review |
| B | Some product lines without uplift | Core review |
| C | Manual renewal price | Core review |
| D | Self-serve plan only | Deferred / separate program |
| E | Next term already has an uplift | No action in this review |
| F | Only fee, discount, or revenue-share lines lack a factor | No action in this review |
| G | Fully configured | No action in this review |

The core-review priority score uses seven components:

1. **Gap type:** product-level gaps receive more weight than manual-price-only cases.
2. **Years without an increase:** longer flat-price histories receive more weight.
3. **Next-term status:** a generated next term without an invoice receives additional review priority.
4. **Timing:** nearer planning dates receive more weight; the date is an estimate, not a deadline.
5. **Exceptions:** recent repricing, large non-standard increases, and manual pricing reduce priority.
6. **Long-standing cohort:** accounts whose first transaction record is in or before 2020 receive an adjustment.
7. **Account type:** possible individual accounts and accounts whose type needs confirmation receive a penalty pending scope review.

**ARR is not a component of the review-priority score.** The score is a transparent, judgement-based screening heuristic, not a trained machine-learning model and not an approval to change a price.

### 7. Separates review priority from first-case suitability

The project answers two different questions:

- **Review priority:** Which accounts deserve attention first?
- **First-case suitability:** Which account is easiest to trace through an end-to-end review process?

The first-case shortlist is intentionally not just the highest-ARR or highest-priority accounts. It favors cases with a simpler history and fewer exceptions so a reviewer can test the workflow with clear evidence.

### 8. Sizes scenarios without presenting them as forecasts

The project calculates illustrative annual scenarios using the synthetic data's current MRR base. The 4.0% scenario is a theoretical sizing ceiling, not a revenue forecast or a recommended rate. A 2.5% reduced-rate setting is treated as a valid configuration rather than a missing adjustment.

### 9. Produces decision-support outputs

The analysis generates:

- A customer-level review workbook.
- Transaction and renewal-chain evidence.
- Selected case reviews.
- Findings and decision logs.
- Six analytical figures.
- An eight-slide decision brief in editable PowerPoint and PDF formats.

No price is changed and no customer communication is initiated.

## Results at a glance

**Latest synthetic snapshot: November 10, 2026**

| Measure | Result |
|---|---:|
| Transaction records | 21,936 |
| Fields in raw export | 46 |
| Distinct synthetic customer identifiers in the export | 1,602 |
| Current subscription lines | 859 |
| Current customers | 702 |
| Customers in the core review group | 231 |
| Long-standing core-review customers | 119 |
| Product lines without an automatic uplift | 227 |
| ARR associated with those no-uplift product lines | $1,632,973 |
| Theoretical 4.0% annual scenario on that base | $65,319 |
| Current product lines configured at 4.0% | 283 |
| Current product lines configured at 2.5% | 65 |
| Self-serve-only customers deferred to a separate program | 150 |

The first-case process is also kept distinct:

| Stage | Accounts |
|---|---:|
| Eligible first-case pool | 61 |
| Evidence prepared | 8 |
| Proposed first-review cases | 4 |

The 4.0% scenario is a mathematical upper-bound illustration on the selected synthetic ARR base. It is **not** a forecast, a contractual entitlement, or a recommendation to apply a price change.

## Methodology

The end-to-end workflow is:

```mermaid
flowchart TD
    A[Generated billing export] --> B[Data-quality audit]
    B --> C[Classify transaction lines]
    C --> D[Rebuild current subscriptions]
    D --> E[Link renewal terms]
    E --> F[Reconstruct monthly price history]
    F --> G[Detect review signals]
    G --> H[Assign customer buckets]
    H --> I[Explainable priority score]
    I --> J[Case shortlist and scenario sizing]
    J --> K[Validation and sensitivity analysis]
    K --> L[Workbook, case reviews, figures and decision brief]
```

### Current-line definition

A transaction is considered current for the November 10, 2026 snapshot when it is not cancelled and its start and end dates include the snapshot date. The export's `Active` flag is checked against this date rule; it is not treated as a substitute for customer or contract status.

### Renewal-factor interpretation

The generated scenario uses two illustrative renewal settings:

- 4.0% standard adjustment.
- 2.5% reduced adjustment.

These settings are read from the generated renewal-factor text labels. The 2.5% setting is considered a valid exception and is not counted as a missing adjustment.

### Long-standing cohort

The long-standing cohort is defined as a first transaction record in or before 2020. This is a tenure proxy based on the generated export, not a contract-signing date or CRM deal date.

### Priority score

The priority score is deliberately explainable. It combines gap type, time since increase, next-term / invoice status, timing, exception signals, long-standing status, and account-type handling. It excludes ARR so that account size does not mechanically determine review order.

The first-case suitability score is separate and is used only to identify a small number of straightforward cases for an initial workflow test.

## Validation and robustness

The generator creates known synthetic scenarios and writes an answer-key file. The answer key is used only for validation; it is not passed into the ranking features.

### Recovery checks

- **702 / 702** current customers recover the expected bucket and review group.
- The bucket-recovery test covers **23 scenario archetypes**.
- Eight of nine planted signals have 100% recall.
- The large non-standard-increase signal is recovered in 7 of 8 planted cases (87.5%).

### Ranking evaluation

On the 231 synthetic core-review customers:

| Evaluation | Priority score | ARR-only sorting |
|---|---:|---:|
| Pairwise ranking AUC | 0.709 | 0.462 |

The top 25 contains 16 clean cases (64%), compared with a 62.8% base rate. This is a modest lift of 1.2 percentage points; it should not be described as a large predictive improvement.

### Sensitivity analysis

The seven priority-score components were perturbed independently by up to ±50% across 2,000 weight draws.

| Stability measure | Result |
|---|---:|
| Median rank correlation | 0.981 |
| Fifth-percentile rank correlation | 0.949 |
| Top-25 overlap | 88% |
| P1-tier overlap | 95.5% |

### Validation boundary case

Twelve generated customers have a non-cancelled current service term that overlaps the November 10, 2026 snapshot, while a separate later renewal transaction is marked cancelled. The answer key therefore labels the current term as active and places the customers in bucket A / Core review. This correction aligns the labels with the transaction records; the raw billing exports were not changed.

### Interpretation

These checks demonstrate that the pipeline behaves consistently on its own controlled synthetic scenarios. They are **not external validation** and do not establish that the signals or score predict outcomes in a live subscription business. The generator and analysis share the same scenario definitions.

The latest full QA run passed **47 of 47 checks**. The earlier October 28 snapshot passed **5 of 5 baseline checks**.

## SQL implementation

`sql/renewal_review.sql` rebuilds the core logic from the raw CSV in DuckDB: current lines, line types, pricing mode, next-term links, effective configuration, price-history chains with a recursive CTE, and the seven review buckets. `code/sql_cross_check.py` runs it and compares it with the Python pipeline.

| Measure | SQL result | Python pipeline |
|---|---:|---:|
| Current lines / customers | 859 / 702 | 859 / 702 |
| Lines with a linked next term | 62 | 62 |
| Renewal terms traced | 10,107 | 10,107 |
| Product lines: 4% / 2.5% / no uplift / manual | 283 / 65 / 227 / 26 | 283 / 65 / 227 / 26 |
| Review buckets A to G | 183 / 22 / 26 / 150 / 16 / 16 / 289 | 183 / 22 / 26 / 150 / 16 / 16 / 289 |
| Years since last increase, 227 no-uplift lines | identical | identical |

The two implementations are written independently from the same rules, so a mismatch points to a logic or data-handling error in one of them. Details: [`docs/SQL_CROSS_CHECK.md`](docs/SQL_CROSS_CHECK.md).

```bash
python code/sql_cross_check.py
```

## Review economics

The 4% scenario says what the price gap is worth if every account allowed the change and nobody left. [`docs/REVIEW_ECONOMICS.md`](docs/REVIEW_ECONOMICS.md) adds what the scenario leaves out: the cost of a review, the chance a contract allows the change, the churn it might cause, and how many accounts are worth reviewing. Every economic input is an assumption, listed at the top of `code/review_economics.py`.

Under the stated assumptions:

- An increase of 4% pays only while it adds less than about 4.8 points to an account's churn probability (at 80% gross margin). The break-even for a 2.5% step is 3.0 points.
- Of the $65,319 scenario, about $23,200 is the expected first-year gain after the chance that contracts allow the change and expected churn, before review cost.
- Reviewing all 231 core-review accounts by hand has a negative expected net value over three years. About 50 reviews in the right order capture almost all of the value.
- Order matters. Sorting by the priority score alone is near break-even once review time has a cost; sorting by ARR adjusted for the chance of an exception comes close to the best possible order. The score is a filter for which accounts need a look, not a value ranking.

![Expected net value by review order](outputs/economics/fig_net_value_by_review_order.png)

```bash
python code/review_economics.py
```

## Pilot design

[`docs/PILOT_DESIGN.md`](docs/PILOT_DESIGN.md) sets out how the first four proposed cases would be run and measured: the decision the pilot informs, metrics and their timing, a control group for the second wave, sample sizes, a pre-set analysis plan and stop rule, and the biases to state. Its main point is that four accounts test whether the process can run, not what acceptance or churn rates are, and that a controlled churn test is out of reach for a population of this size.

## Visual results

### Review funnel

![Review funnel](outputs/asof_2026-11-10/figures/fig1_review_funnel.png)

### Long-standing customer signals

![Long-standing signals](outputs/asof_2026-11-10/figures/fig2_legacy_signals.png)

### ARR exposure

![ARR exposure](outputs/asof_2026-11-10/figures/fig3_arr_exposure.png)

### Review timing

![Decision timing](outputs/asof_2026-11-10/figures/fig4_decision_timing.png)

### First-case shortlist

![First-case candidates](outputs/asof_2026-11-10/figures/fig5_poc_candidates.png)

### Sensitivity analysis

![Sensitivity analysis](outputs/asof_2026-11-10/figures/fig6_sensitivity.png)

## Repository contents

```text
renewal-lens/
├── README.md
├── DATA_DICTIONARY.md
├── requirements.txt
├── run_pipeline.sh
├── .gitignore
│
├── code/
│   ├── generate_synthetic_export.py
│   ├── run_notebook.py
│   ├── finalize_public_metadata.py
│   ├── sql_cross_check.py
│   ├── review_economics.py
│   ├── uplift_review_pipeline.ipynb
│   └── uplift_review_pipeline_executed.ipynb
│
├── sql/
│   └── renewal_review.sql
│
├── data/
│   ├── README.md
│   ├── synthetic_billing_export_2026-10-28.csv
│   ├── synthetic_billing_export_2026-11-10.csv
│   └── synthetic_ground_truth.csv
│
├── docs/
│   ├── README.md
│   ├── DATA_DEFINITIONS_AND_LIMITS.md
│   ├── DECISION_LOG.md
│   ├── FINDINGS_SUMMARY.md
│   ├── QA_REPORT.md
│   ├── SQL_CROSS_CHECK.md
│   ├── REVIEW_ECONOMICS.md
│   └── PILOT_DESIGN.md
│
└── outputs/
    ├── economics/
    ├── asof_2026-11-10/
    │   ├── figures/
    │   ├── case reviews
    │   ├── data definitions
    │   ├── findings
    │   └── decision log
    └── decision_review/
        ├── Pricing_Gap_Decision_Review.pdf
        ├── Pricing_Gap_Decision_Review.pptx
        └── Subscription_Pricing_Review.xlsx
```

The `processed/` directory is generated by the pipeline and is not committed. It contains intermediate tables that can be recreated from the raw synthetic exports.

The public repository intentionally excludes the classroom presentation that contains institutional and sponsor logos. The included decision brief is the generalized, synthetic-data version intended for portfolio review.

## Run the project

### Requirements

- Python 3.13 (reference environment used for the final run).
- Bash (macOS / Linux, or Git Bash / WSL on Windows).
- LibreOffice is optional; it is used to render the PowerPoint decision brief to PDF during a full run when available.

### 1. Clone the repository

```bash
git clone https://github.com/ChengWu-Data/renewal-lens.git
cd renewal-lens
```

### 2. Create and activate a virtual environment

macOS / Linux:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Run the full pipeline

macOS / Linux / Git Bash / WSL:

```bash
./run_pipeline.sh
```

If dependencies are already installed:

```bash
SKIP_DEPENDENCY_INSTALL=1 ./run_pipeline.sh
```

The script regenerates the synthetic billing exports, runs the October 28 baseline pass, executes the full November 10 analysis, rebuilds the figures, workbook, case reviews, and decision brief, then runs the SQL cross-check and the review-economics model.

**Important:** `run_pipeline.sh` removes and recreates the generated `processed/` and `outputs/` directories before running. Keep any personal edits or additional files outside those directories.

### Run only the latest analysis

After installing dependencies and generating the input data:

```bash
python code/generate_synthetic_export.py --out data --seed 20261110
python code/run_notebook.py --as-of 2026-11-10
```

The executed notebook is saved to `code/uplift_review_pipeline_executed.ipynb`.

## Data files

| File | Description |
|---|---|
| `synthetic_billing_export_2026-11-10.csv` | Main synthetic transaction-level export used for the final analysis |
| `synthetic_billing_export_2026-10-28.csv` | Earlier generated snapshot used for a continuity / baseline comparison |
| `synthetic_ground_truth.csv` | Planted scenario labels used only to test bucket and signal recovery |

All generated customer domains use the reserved `.example` namespace. The generator uses a fixed seed by default (`20261110`) so the data can be recreated consistently.

The field-level definitions are documented in [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md).

## Key assumptions

The analysis uses the following fictional case-study settings:

| Setting | Value | Use |
|---|---:|---|
| Standard renewal adjustment | 4.0% | Theoretical scenario sizing |
| Reduced renewal adjustment | 2.5% | Valid reduced-rate configuration in the synthetic export |
| Long-standing cutoff | First transaction in or before 2020 | Cohort definition |
| Historical flat-price signal | At least 2.5 years | Review signal |
| Recent repricing window | 15 months | Priority-score exception |
| Planning window | 45 days | Review ordering estimate, not a deadline |

These are illustrative parameters created for this synthetic case study. They are not a company's pricing policy or a recommendation for a live customer.

## Limitations

The synthetic export does not contain:

- Signed contract terms or amendment history.
- CRM notes, customer communications, or negotiation history.
- Current list prices or a complete product catalogue.
- An authoritative customer or contract status field.
- A reliable contractual price-lock / override indicator.
- Churn risk, customer satisfaction, or willingness-to-pay data.
- Legal notice requirements or approval records.
- Confirmation that a generated next term can be edited in a live billing system.

A manual renewal amount can have several explanations. A missing adjustment may be intentional. A change in MRR may also reflect quantity, billing duration, proration, or another operational event.

For these reasons, the output is a **review queue**, not a price-change recommendation. Any live use would require contract review, account-status checks, owner approval, and an appropriate customer-communication process.

## Technology

- **Python**
- **Pandas / NumPy** for data preparation and feature construction
- **SciPy** for ranking and sensitivity analysis
- **DuckDB** for the SQL implementation of the core logic
- **Matplotlib** for analytical figures
- **Jupyter Notebook** for the documented workflow
- **openpyxl** for the review workbook
- **python-pptx** for the decision brief
- **python-docx** for case-review documents
- **pypdf** for PDF metadata

## Authorship and license

This repository documents an implementation independently designed, built, tested, and written by **Cheng Wu**. The course context is Columbia University's IEOR E4511 capstone; the public repository describes the work personally completed by the author.

No sponsor name, sponsor logo, institutional logo, live customer data, or production-system credentials are included in this public version.

No open-source license is included at this time. Unless a license is added, the repository is publicly viewable but reuse, redistribution, and modification are not granted by default.
