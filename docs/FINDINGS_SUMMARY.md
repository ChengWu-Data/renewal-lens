# Subscription Pricing Review: findings (synthetic export as of 2026-11-10)

**Synthetic case study.** All account names, identifiers, dates, prices and transaction records are generated. This is a review list, not a list of accounts to reprice. A missing renewal factor is a signal to investigate, not proof that a price should change. No live source records were accessed or updated.

## Headline
- 859 current lines across 702 customers ($5,171,697 ARR). Source: synthetic_billing_export_2026-11-10.csv (21,936 transactions, SHA-256 6c8d6fd9ef805a6b...).
- **231 customers need a closer look** (product lines without an uplift, or a manual renewal price); **119 of them are long-standing** (first transaction record in or before 2020) and are the first batch.
- But the 119 are not one kind of customer: **92 are marked Business with a company e-mail, 9 need their type confirmed, and 18 look like individual / self-serve plans** (a preliminary split from the account-type label in the export and e-mail domain, not a contract fact). The business accounts come first; the other 27 wait for a scope decision. 0 of the 92 business accounts are small plans (at most $60 a month) whose scope is also to be confirmed.
- 227 product lines ($1,632,973 ARR) have no automatic uplift. Applying the 4% scenario rate to all of them would imply at most $65,319 a year: a theoretical upper bound, not a forecast.
- Already configured: 283 product lines on 4% ($2,582,539 ARR) and 65 on 2.5% ($504,961 ARR, a valid exception).
- Deferred (a separate program, outside every figure above): Self-serve plans. Three different scopes, kept apart: all current Self-serve plan lines $219,600 (150 lines, 150 customers); of which without an uplift, all customers $219,600 (150 lines, 150 customers); of which the Self-serve-only customers on the deferred list $219,600 (150 customers).
- 62 core customers have an internal planning date within 45 days (34 long-standing): an estimate used to order the review, not a deadline.

## Who the 119 long-standing review customers are
| Account type | Customers | ARR in review | Lines in review | P1 | Planning date within 45 days (scenario estimate) | Cases selected for first review |
|---|---|---|---|---|---|---|
| Business account | 92 | $806,936 | 104 | 56 | 26 | 4 |
| Type to confirm | 9 | $59,910 | 13 | 3 | 2 | 0 |
| Possible individual / self-serve | 18 | $10,045 | 18 | 5 | 6 | 0 |

All core-review customers by account type and priority tier:

| Account type (all core review) | P1 - review first | P2 - review next | P3 - review later | Customers |
|---|---|---|---|---|
| Business account | 59 | 67 | 69 | 195 |
| Possible individual / self-serve | 5 | 11 | 2 | 18 |
| Type to confirm | 3 | 5 | 10 | 18 |

Two rankings answer two different questions. **Review order** (priority score): which accounts deserve a look first. **First-case rank** (First-case suitability score): which account is the easiest to carry through one review case. A top-priority account can rank low for the first review case on purpose.

## What the evidence shows for the 119 long-standing review customers
These are signals (reasons to look), not conclusions. A customer can carry several.
- No automatic uplift and no increase for years (historical omission signal): **83**
- Increase within the last 15 months (recently repriced): **10**
- Manual pricing adjustment or manual renewal price: **44**
- A price decrease somewhere in the history: **5**
- Other products of the same customer carry an uplift (mixed configuration): **6**
- Next term already created at the old price: **19**
- An earlier term carried a factor that is missing now: **10**

## Shortlisted cases for first review (screened from generated data; no contract records are included)
| Rank | Customer | Customer No. | What synthetic export shows | Suitability score (max 11) | ARR without uplift | Years without increase | Renewal date |
|---|---|---|---|---|---|---|---|
| 1 | Nettle Systems | 729309 | No exception signal visible in the synthetic export | 10 | $4,540 | 10.0 | 2026-11-24 |
| 2 | Ashgrove Investments | 749179 | No exception signal visible in the synthetic export | 10 | $4,620 | 8.0 | 2026-11-13 |
| 3 | Ashgrove Financial | 751051 | No exception signal visible in the synthetic export | 10 | $7,130 | 9.9 | 2026-12-08 |
| 4 | Tamarack Quant | 775241 | No exception signal visible in the synthetic export | 10 | $5,930 | 10.2 | 2027-02-15 |

Cases with an exception signal are worth reviewing but are not the easiest first test case: for example, an account may have other products on 2.5% while one product has none, so the first question is why the contract treats them differently. Cases without an exception signal still need a contract and scope review before any recommendation. Other evidence-prepared cases: Cobalt Labs, Granite Partners, Glenmoor Advisors, Upland Advisors.
The theoretical 4% scenario for the 4 shortlisted cases is $889 a year: the first case tests the workflow, not the revenue.

## New subscription starts in this snapshot
11 of 11 product lines that started in 2026 have no uplift. In the generated data, Sales Rep 4 is associated with 2 of the 11 new lines; 0 have an adjustment. The reason is not represented in the dataset.

## What changed since the prior run
- Latest synthetic snapshot; 21,936 rows (prior run: 21,838).
- Scenario assumptions applied: long-standing first, Self-serve deferred, 2.5% valid, manual prices reviewed, no lock status inferred.
- Next terms already generated are judged by their own settings, with prices compared per month; 62 current lines have one (13 partly invoiced). Not invoiced does not mean editable.
- Timing is shown as facts (renewal date, existing next term, invoice status), not as deadlines. The scenario planning date is an estimate used to order the review (invoices were seen up to 14 days before a start date), not an action date.
- Price history with transaction numbers and signals for every review line.
- Numbers are recalculated, not copied: 119 long-standing review customers (prior run: 124), 231 core customers (prior run: 240), 702 current customers (prior run: 703).

## What this data cannot tell us
- **Fixed renewal prices cannot be explained from this data.** The generated export includes a renewal amount on each line but no separate lock or override indicator. A fixed amount can have several explanations, so the line remains in manual review.
- **No customer or contract status fields.** The synthetic export does not show whether an account or contract is still open. A live workflow would need a separate status check before any action.
- **No contract terms, CRM history or list prices.** The generated export does not include adjustment clauses, negotiated prices, refusals, churn risk, or current list prices. The analysis leaves these questions open rather than inferring an answer.
- **Tenure is the first transaction record.** Migrated, merged or renumbered accounts can look older or younger than they are. Same-name accounts under different Customer Numbers are flagged, not merged.
- **Price history stops where the renewal chain stops.** If a customer re-signed on a new contract or item, earlier history sits in a different chain. The earliest appearance of the product for the customer is shown to reveal such gaps.
- **MRR changes can have other causes.** A change in quantity, term or proration also moves MRR; a 'price decrease' signal is a reason to look, not a finding.
- **Individual and unclear account types.** 18 long-standing review customers are labelled 'Individual' (small plans) and 9 are labelled Business but use a personal e-mail domain. The label and the e-mail domain are proxies, not a business-type field. They are grouped after the business accounts and raised as a scope question.
- **Snapshot.** This is a fixed synthetic snapshot as of 2026-11-10. A live dataset would need to be refreshed before any action.
- **Invoice status.** Taken from the next term's '% Invoiced' column. It says whether an invoice was issued, not whether it was paid or can be re-issued.

## Decisions needed
- First review case: which account should be checked first? (Commercial lead, Account operations lead)
- If applied to a live platform, who would own the update and which controls would apply? (Commercial lead)
- Which accounts count as business, and what happens to possible individual / self-serve accounts? (18 'Individual' + 9 'type to confirm' of the 119 long-standing review customers; $69,955 ARR) (Commercial lead, Account operations lead)
- Renewals already generated at the old price (25 review customers; 6 already partly invoiced) (Account operations lead, Finance)
- 'Don't Auto-Renew' lines (101 review lines, 92 customers) (Account operations lead)
- Customer message (Commercial lead, Account operations lead)
- Fees, discounts and revenue share (Commercial lead)
- New subscription starts in this snapshot without an adjustment (11 of 11 new product lines) (Commercial lead)
- Fixed-price or override fields (Commercial lead)
- Historical 5x renewal amounts (Account operations lead)
- Accounts that may no longer be open (Account operations lead)
- Automation (Commercial lead)

## Files
Workbook: `Subscription_Pricing_Review.xlsx` (start with *2 Priority Customer Review*: one row per account) · One-page case reviews (Word) · Full-evidence case reviews (md) · Processed data: `processed/asof_2026-11-10/` · Figures: `outputs/asof_2026-11-10/figures/`.


## Validation correction — current term vs cancelled next renewal

Twelve customers were previously labelled `recently_lapsed` and `Not current` in the answer key. The raw export shows a non-cancelled current service term for each customer, with service dates covering the 2026-11-10 snapshot. A separate, later renewal row is marked cancelled. The cancellation applies to that following term, not to the current term.

The answer key now labels these customers `active_term_cancelled_next_renewal`, expected bucket `A`, and review group `Core review`. Their long-standing flag remains false. The raw billing exports and transaction-level values were not changed; the correction aligns the generated labels with the rows already present in the export.

Bucket and review-group recovery is **702/702** across **23 scenario archetypes**. The ranking evaluation covers **231 core-review customers** (AUC 0.709 vs 0.462 for ARR-only sorting; top-25 clean share 64% vs 62.8% base rate). These 12 remain in the core-review group and existing P2/P3 tiers, but are not part of the long-standing cohort or the first-case pool. The ground-truth file remains excluded from ranking features.
