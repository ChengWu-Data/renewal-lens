# Review economics (synthetic data, illustrative assumptions)

The pipeline sizes a 4% scenario of $65,319 a year. That number says what the price gap is worth if every account allowed the change and nobody left. It does not say what a review costs, how much of the gap a review recovers, or how many accounts are worth reviewing. This note adds that layer. `code/review_economics.py` produces every number below.

> Every economic input is an assumption for the case study. None of it describes a real business, and the results are conditional on these inputs, not forecasts.

## Assumptions

| Input | Value | Meaning |
|---|---:|---|
| Uplift | 4.0% | Increase applied where a review shows it is allowed |
| Gross margin | 80% | A lost customer costs margin; a price rise is pure margin |
| Extra churn | 1.5% | Added chance a customer leaves because of the increase |
| Contract allows, no exception pattern | 70% | Chance a review finds the change is permitted |
| Contract allows, exception pattern | 15% | Same, where the history shows a repricing, manual price or similar |
| Review effort | 4 hours at $100 | = $400 per account |
| Horizon | 3 years | The corrected price persists; churn risk is counted over the same period |

Exception patterns come from the generator's planted labels. In real data they would only be known after a review, so the ordering results show how much a better queue could add, not what an analyst could know in advance.

## 1. How much extra churn wipes out an increase

An increase of u pays only while (1 − d) × u > d × m, where d is extra churn and m is gross margin. The break-even is d* = u / (u + m).

| Uplift | Margin 100% | Margin 80% | Margin 60% |
|---|---:|---:|---:|
| 2.5% | 2.4% | 3.0% | 4.0% |
| 4.0% | 3.8% | 4.8% | 6.2% |
| 6.0% | 5.7% | 7.0% | 9.1% |

At 4% and 80% margin, an account is worth increasing only if the increase adds less than 4.8% to its churn probability. The smaller the increase, the smaller the churn it can absorb, so a reduced 2.5% step has the least room.

## 2. How large an account must be to repay one review

One review costs $400. The break-even gap ARR is cost / (chance the contract allows × net rate × years), at the base churn and margin.

| Horizon | Contract allows 30% | 50% | 70% |
|---|---:|---:|---:|
| 1 year | $48,662 | $29,197 | $20,855 |
| 3 years | $16,221 | $9,732 | $6,952 |
| 5 years | $9,732 | $5,839 | $4,171 |

The average no-uplift ARR per account with a gap is $7,966. At these inputs a one-year horizon is not enough for a typical account to repay a manual review; at three years the typical account is near break-even and the larger accounts clear it. This is the economic reason to automate the exception report and to fix the setup of new subscriptions, instead of reviewing every account by hand.

## 3. From the scenario headline to expected value

| Step | Amount |
|---|---:|
| Scenario: 4% on all 205 accounts with a no-uplift gap, per year | $65,319 |
| Weighted by the chance the contract allows the change | $33,864 |
| After expected churn at 1.5% extra (margin-adjusted) | $23,197 |
| Review cost for all 231 core-review accounts | -$92,400 |
| Net over 3 years, after review cost | -$22,810 |

Under these inputs the realistic first-year gain from the $65,319 headline is about $23,197, roughly 36% of it, before review cost.

## 4. Which accounts to review first, and how many

Five review orders are compared on the same synthetic queue. Each account's expected net value is the chance the contract allows the change × gap ARR × net rate × horizon, minus the review cost. Bucket C accounts (manual renewal price) have no no-uplift base, so reviewing them costs time and adds nothing to this uplift scenario.

![Expected net value by review order](../outputs/economics/fig_net_value_by_review_order.png)

Cumulative expected net value after reviewing the first N accounts, in dollars:

| Order | N = 10 | N = 25 | N = 50 | N = 67 | N = 100 | N = 231 |
|---|---:|---:|---:|---:|---:|---:|
| Priority score (current) | -$1,523 | -$3 | $268 | -$3,995 | -$4,729 | -$22,810 |
| ARR only | $8,537 | $15,331 | $21,748 | $20,968 | $16,374 | -$22,810 |
| Signal-adjusted ARR | $12,677 | $20,226 | $23,861 | $22,832 | $17,374 | -$22,810 |
| Random order (average of 500) | -$1,032 | -$2,496 | -$4,968 | -$6,531 | -$9,923 | -$22,810 |
| Oracle (sees the exception label) | $12,677 | $20,226 | $24,246 | $23,362 | $18,308 | -$22,810 |

Best stopping point for each order:

| Order | Reviews at the maximum | Expected net value |
|---|---:|---:|
| Priority score (current) | 39 | $1,913 |
| ARR only | 51 | $21,907 |
| Signal-adjusted ARR | 53 | $23,895 |
| Random order (average of 500) | 1 | -$73 |
| Oracle (sees the exception label) | 54 | $24,281 |

Reading the result:

- The best order that needs no labels is **Signal-adjusted ARR**: $23,895 after 53 reviews. Priority score (current) reaches $1,913 after 39; ARR only reaches $21,907 after 51. Signal-adjusted ARR ranks by the chance the contract allows the change × ARR, using the pipeline's own exception signals.
- The priority score answers a different question: which accounts need a closer look because the pattern is unexplained. It leaves ARR out on purpose. Once review time has a cost, account size matters too, so the score is the right filter for who should be looked at and a poor sorter for who should be looked at first.
- The oracle, which knows which accounts hold an exception, reaches $24,281. It is an upper bound; the gap to it is what a better score could still add.
- Reviewing all 231 accounts by hand has an expected net value of -$22,810 over 3 years. Past the best stopping point every extra review lowers the total, so the queue needs a cut-off set by review capacity and account size, not only by tier.

Tier summary (core-review accounts):

| Tier | Accounts | Gap ARR | Mean gap ARR | Share with an exception pattern | Expected net value, all accounts |
|---|---:|---:|---:|---:|---:|
| P1 | 67 | $491,153 | $7,331 | 24% | -$3,995 |
| P2 | 83 | $629,667 | $7,586 | 20% | -$3,464 |
| P3 | 81 | $512,153 | $6,323 | 65% | -$15,351 |

## 5. What moves the answer

Expected net value of reviewing the first 50 accounts in signal-adjusted ARR order is $23,861 in the base case. Each input is moved alone between the values shown.

![Sensitivity of the net value of the first accounts reviewed](../outputs/economics/fig_sensitivity_tier1.png)

| Input | Low | High | Net at low | Net at high |
|---|---:|---:|---:|---:|
| Horizon (years) | 1 | 5 | -$5,380 | $53,101 |
| Uplift rate | 0.025 | 0.06 | $210 | $55,396 |
| Extra churn | 0.005 | 0.03 | $37,307 | $3,691 |
| Review hours | 2 | 8 | $33,861 | $3,861 |
| Contract allows, no exception | 0.5 | 0.9 | $11,894 | $35,827 |
| Gross margin | 0.6 | 1 | $28,663 | $19,059 |
| Contract allows, exception | 0.05 | 0.3 | $22,542 | $25,838 |

The largest swings come from the horizon, the uplift rate and extra churn; the chance the contract allows the change (exception) matters least. The sign of the result flips within the tested range for the horizon. A pilot should measure the share of reviewed accounts where the change is allowed, the churn that follows, and the real review time (see `docs/PILOT_DESIGN.md`), before any capacity decision.

## Limits

- The model is a decision framework with assumed inputs. No input is estimated from data, because the synthetic export has no outcomes.
- Churn is modelled as a single extra probability. Real churn depends on contract term, product, notice and the customer relationship.
- Value is measured on the gap ARR only. Reviews can also find errors that are not price gaps.
- The oracle and the exception labels exist only because the data are generated.
- Signal-adjusted ARR comes close to the oracle because the pipeline's signals recover the planted exceptions almost perfectly on this synthetic data (see the validation section of the README). On real data the signals would be noisier and the gap to the oracle larger.
