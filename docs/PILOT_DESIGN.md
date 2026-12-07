# Pilot design: first review wave

Synthetic case study. The design describes how the first four proposed cases would be run and measured if the review process were piloted. No pilot has been run and no result is reported.

## Decision the pilot informs

Whether a contract-and-evidence review of accounts with a missing renewal adjustment is worth scaling from 4 accounts to the wider queue, and at what size and order (`docs/REVIEW_ECONOMICS.md` shows the break-even inputs). The pilot is built to answer three questions, in order:

1. **Can the process run?** Contract found, owner assigned, decision made, change applied or not, within a set time.
2. **How often does a review end in a permitted change?** The share of reviewed accounts where the contract allows it.
3. **What happens after the change?** Whether customers accept, renew and pay.

## What four accounts can and cannot show

Four accounts test question 1 and give a first, very wide read on question 2. They cannot estimate an acceptance or churn rate. If none of the four leaves, the exact 95% upper bound on the churn rate is still 60%. If all four accept, the 95% lower bound on acceptance is 40%. The first wave is also hand-picked as the cleanest cases, so its results will overstate what the wider queue would show. Reports on it must say so.

## Unit, treatment and control

- **Unit:** the customer, not the line. Products of one customer are decided together, so analysing them separately would overstate the sample.
- **Treatment:** review, then apply the standard adjustment where the contract allows it.
- **Wave 1 (4 accounts):** no control. Compare against the account's own history and against the baseline below.
- **Wave 2 (about 30 accounts):** randomise the eligible queue within strata (priority tier × ARR band × annual or shorter term × next term created or not). Half are reviewed now; half are reviewed one renewal cycle later. The later group is the concurrent control: it renews at the old price in the same period, and nothing is withheld permanently.
- **Natural control for churn:** the billing export holds the past renewals of comparable accounts (same flat-price age, ARR band, term). Their non-renewal rate in the previous 24 months is the baseline against which post-change churn is read.
- **Contamination:** customers that share a domain, parent or contract are assigned together.

## Metrics

| Metric | Definition | When known |
|---|---|---|
| Review completed | Contract located and decision recorded within 10 working days | Weeks |
| Permitted-change rate (primary for wave 2) | Reviewed accounts where the contract allows the change ÷ reviewed | Weeks |
| Review effort | Hours per account, by role | Weeks |
| Acceptance rate | Customers who renew at the new price without a renegotiation ÷ customers where a change was applied | At renewal |
| Churn and downgrade | Non-renewal, or a reduction in seats, products or term, at the next renewal | At renewal |
| Realised price change | New monthly price ÷ old monthly price − 1, and the ARR difference | At renewal |
| Collections | Share of the new invoices paid within terms, days to pay, disputes opened | 30 to 90 days after invoice |
| Guardrails | Formal complaint, escalation to the account owner, discount request, support-ticket spike | Continuous |

Annual terms mean the renewal outcome arrives up to a year later. Review completion, permitted-change rate and the customer's first response to notice are the leading indicators and are read within 60 days.

## Sample size

Two-sided α = 0.05, power 80%, normal approximation. Churn baselines are assumptions to be replaced by the export's own history.

| Question | Setting | Accounts needed |
|---|---|---:|
| Acceptance rate to ±15 points | expected 80% | 28 |
| Acceptance rate to ±10 points | expected 80% | 62 |
| Churn higher by 3 points, treated vs control | 3% vs 6% | 749 per arm |
| Churn higher by 5 points | 5% vs 10% | 435 per arm |
| Churn higher by 10 points | 5% vs 15% | 141 per arm |
| Churn higher by 20 points | 10% vs 30% | 62 per arm |

The whole queue holds 205 accounts with a no-uplift gap, so a controlled test can only detect a large churn effect. The break-even in the economics note is a rise of about 4.8 points; a test cannot confirm or rule that out with this population. The design therefore treats churn as a guardrail with a pre-set stop rule, not as a hypothesis test, and uses the acceptance and permitted-change rates, which are measurable at 30 to 60 accounts, to decide whether to scale.

## Analysis plan, fixed before wave 1

- Primary readout for wave 2: permitted-change rate and acceptance rate, each with an exact (Clopper-Pearson) 95% interval and the difference between the early and delayed groups.
- Report all four wave-1 accounts individually. Do not report percentages for n = 4.
- Bayesian summary as a cross-check: Beta(1, 1) prior on each rate, posterior interval reported next to the exact one.
- One primary metric per wave, so no multiple-testing adjustment is needed for it. Other metrics are descriptive.
- Pre-stated thresholds: scale to wave 2 if at least 3 of 4 accounts complete review within 10 working days and no guardrail trips. Scale beyond wave 2 only if the lower interval bound on the permitted-change rate and the observed review hours keep expected value positive in the economics model.
- Stop rule: pause on any formal escalation or non-renewal notice from a treated account, review it, and restart only with a written reason.

## Biases to state in the readout

Hand-picked first cases, a small sample, a long outcome delay, the effect of reviewers knowing which accounts are treated, seasonality in renewal months, and customers noticing the change at renewal but acting months later. None of these is removed by the design; each is named so the result is not over-read.

## Data to record for each account

Customer number, contracts, products, ARR before and after, renewal date, review start and end, hours by role, contract finding (allowed, not allowed, unclear), approver, change applied and effective date, notice sent and date, customer response, renewal outcome, invoice and payment dates, any complaint or escalation.
