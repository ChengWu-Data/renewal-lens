# Decision log and open questions (as of 2026-11-10)

> Synthetic case study. All account records and values are generated.

## Scenario assumptions used in this run

| Scenario assumption | How this run applies it |
|---|---|
| Long-standing accounts first | Cohort = first transaction record in or before 2020, recalculated: 119 core-review customers (prior-run reference: 124). |
| Self-serve deferred | 150 Self-serve-only customers, $219,600 ARR without uplift, listed separately; not in the first batch. |
| 2.5% is a valid exception | 65 product lines ($504,961 ARR) are on 2.5% and are never counted as gaps. |
| Manual renewal prices still reviewed | 26 product lines ($198,480 ARR) stay in review with their change % and whether a future factor is still needed. |
| Locked history is not a permanent lock | Not used to exclude anyone. The raw export cannot show manual locks at all (limitation below). |
| Find each account's story | Price history with transaction numbers, signals and a 'Why this account needs review' line for every review row. |
| One test case first; no price is assumed | 4 cases selected for first review from 8 candidates; contract records are not included and no live action is part of this package. |

## Decisions needed now

| # | Decision needed | Detail / why | Suggested owner |
|---|---|---|---|
| 1 | First review case: which account should be checked first? | Choose one of the shortlisted cases or suggest a different case. The workflow matters more than the dollar amount: the theoretical 4% scenario for the shortlisted cases is $889 a year. | Commercial lead, Account operations lead |
| 2 | If applied to a live platform, who would own the update and which controls would apply? | The generated export does not represent a live system and cannot establish edit permissions. | Commercial lead |
| 3 | Which accounts count as business, and what happens to possible individual / self-serve accounts? (18 'Individual' + 9 'type to confirm' of the 119 long-standing review customers; $69,955 ARR) | Individual accounts are small monthly / yearly plans, mostly on personal e-mail addresses. They are not named as Self-serve plans, so the Self-serve rule does not catch them. 'Type to confirm' = labelled Business but with a personal e-mail domain. They are listed after the business accounts and not used as first cases until the scope is decided: review, defer like self-serve, or exclude? Account operations lead can classify the 'type to confirm' accounts. | Commercial lead, Account operations lead |
| 4 | Renewals already generated at the old price (25 review customers; 6 already partly invoiced) | If a live next term already exists, can it be updated through the approved process or should the next cycle be used? Not-yet-invoiced does not prove editability; confirm the invoice schedule with Finance. | Account operations lead, Finance |
| 5 | 'Don't Auto-Renew' lines (101 review lines, 92 customers) | If a renewal is created manually in a live workflow, who owns the price check and approval? | Account operations lead |
| 6 | Customer message | Define whether notice is required, who sends it, when it is sent, and what wording applies. The reduced-rate scenario is illustrative, not an offer. | Commercial lead, Account operations lead |
| 7 | Fees, discounts and revenue share | Should they follow the product's uplift or be ignored? 0 review customers have such lines without a factor, and a fixed discount makes the change on the net bill larger than 4%. | Commercial lead |
| 8 | New subscription starts in this snapshot without an adjustment (11 of 11 new product lines) | In the generated data, Sales Rep 4 is associated with 2 of the 11 new lines; 0 have an adjustment. The reason is not represented in the dataset. | Commercial lead |
| 9 | Fixed-price or override fields | If the workflow were applied to a live platform, confirm whether a separate lock or override field exists. It could help distinguish an intentional fixed price from a missing adjustment. | Commercial lead |
| 10 | Historical 5x renewal amounts | 4 generated transactions carry a factor but a Renewal Amount about 5 times the Amount (0 current). Check whether these are intentional or data-entry artifacts. | Account operations lead |
| 11 | Accounts that may no longer be open | The generated export has no customer or contract status field. A live workflow would need a separate status check before any contact. | Account operations lead |
| 12 | Automation | If implemented on a live platform, add a periodic exception report or alert for lines with no renewal factor. | Commercial lead |


## Validation correction — current term vs cancelled next renewal

Twelve customers were previously labelled `recently_lapsed` and `Not current` in the answer key. The raw export shows a non-cancelled current service term for each customer, with service dates covering the 2026-11-10 snapshot. A separate, later renewal row is marked cancelled. The cancellation applies to that following term, not to the current term.

The answer key now labels these customers `active_term_cancelled_next_renewal`, expected bucket `A`, and review group `Core review`. Their long-standing flag remains false. The raw billing exports and transaction-level values were not changed; the correction aligns the generated labels with the rows already present in the export.

Bucket and review-group recovery is **702/702** across **23 scenario archetypes**. The ranking evaluation covers **231 core-review customers** (AUC 0.709 vs 0.462 for ARR-only sorting; top-25 clean share 64% vs 62.8% base rate). These 12 remain in the core-review group and existing P2/P3 tiers, but are not part of the long-standing cohort or the first-case pool. The ground-truth file remains excluded from ranking features.
