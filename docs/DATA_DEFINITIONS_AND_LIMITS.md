# Data definitions and limits (synthetic export as of 2026-11-10)

> Synthetic case study. All account records and values are generated.

## Definitions

| Term | Definition | Evidence level |
|---|---|---|
| Current line | Transaction that is not cancelled and whose Start Date <= as-of date <= End Date. The generated export's Active flag agrees with this date rule on the snapshot date. | Observed in the synthetic export |
| Product line | Current line whose item name is not a Self-serve plan (price_...), credit card fee, discount, revenue share, or a zero / negative adjustment. | Rule in this notebook |
| Effective configuration | Pricing mode of the already-generated next term if one exists, otherwise of the current term. | Observed in the synthetic export |
| Renewal Factor | Standard Uplift (1.0400) = 4%; Reduced Uplift (1.0250) = 2.5%. Read from the generated text label, not inferred from an identifier. | Observed in the synthetic export |
| No uplift configured (C) | Product line without a factor whose renewal price per month equals today's. 'Renewal Amount = Amount' alone is NOT evidence of a lock. | Observed in the synthetic export; reason unknown |
| Manual renewal price (D) | No factor, but Renewal Amount or Renewal Duration differs from the current term (compared per month). | Observed in the synthetic export |
| Long-standing cohort | First transaction record (any term, including cancelled) in or before 2020. A tenure proxy in the generated data, not the signing date or CRM deal date. | Inferred |
| Price history | Walk back through Renews from the current line; compares MRR (normalizes billing duration) term to term. Amount and Duration kept beside it. | Observed in the synthetic export |
| Years Without Increase | Time from the last observed price increase (or, if none, from the start of the product's first term in the synthetic export) to the export date, in years with one decimal. For a customer with several no-uplift lines it is the shortest of them (every such line has been flat at least that long). It is a duration, not a count of terms: 94 monthly renewal periods are about 7.8 years, not 94 years. Renewal periods are described by their recorded billing period (a history can start monthly and switch to annual billing); for generated legacy rows (IM-...) the export has no billing-duration label, so the length comes from their start and end dates. Needs at least two terms to be called a signal. | Inferred |
| Historical omission signal | No automatic uplift, 2+ terms, no increase for >= 2 years. A reason to look, not proof. | Inferred |
| Planning date (scenario estimate) | Used only to order the review; decision materials show the facts instead (renewal date, existing next term, invoice status). It is a scenario estimate, not a data field or action date. No next term: renewal date minus 28 days (synthetic export creates the next term ~29 days ahead). Next term already created, not invoiced: renewal date minus 14 days (the longest invoicing lead seen in this export), never before the export date. Next term already invoiced: the export date. Whether a generated term can be changed, the notice period and the invoicing schedule are to be confirmed. | Rule in this notebook |
| Implementation Review Required | A next term already exists (created, and possibly invoiced). Not invoiced does not mean editable: edit permission is unconfirmed. Nothing is changed automatically. | Flag |
| Account type | Business account = account-type label in the export Business with a company e-mail domain. Possible individual / self-serve = account-type label in the export Individual. Type to confirm = Business label with a personal e-mail domain, or no label. Used to group the list; nobody is excluded. | Rule in this notebook |
| Review Priority vs first-case suitability | Review Priority (priority score): which accounts should be looked at first (size of the gap, years without an increase, timing, exception signals, long-standing, account type). First-case suitability score: which account is easiest to carry through an end-to-end review (simple history, no exception signals, simple renewal, business account). They rank differently on purpose. | Rule in this notebook |
| ARR | MRR x 12 of current lines. 4% scenario = ARR of product lines without an uplift x 4%: theoretical, not a forecast. | Observed in the synthetic export / scenario |
| ARR in review (per customer) | ARR of the product lines that put the customer in review: lines without an uplift (or, for a customer whose only issue is a manual renewal price, those manual lines). A manual-price line of a customer who also has no-uplift lines is listed in the detail sheet but is not added to this figure. | Rule in this notebook |
| Self-serve ARR: three different scopes | All current Self-serve plan lines: 150 lines, $219,600. Of those, lines without an uplift (all customers): 150 lines, $219,600. Of those, customers whose only reason for review is Self-serve (deferred list): 150 customers, $219,600. No additional self-service lines are assigned to another review bucket. | Observed in the synthetic export |
| Scope status (small plan) | A business-labelled account with a company e-mail whose review lines cost at most $60 a month in total is flagged 'scope to confirm': it may overlap with the self-serve business kept in a separate review group. A screen to raise a question, not a classification; the account stays on the list. | Rule in this notebook |
| Priority score | See section 7: gap type, years flat, next term not yet invoiced, timing, exception signals, long-standing, account-type penalty. ARR is not a ranking factor. | Rule in this notebook |
| First-case suitability score | See section 8: suitability of an account as the first simple, traceable test case. | Rule in this notebook |

## Limits: what synthetic export cannot tell us

| Limitation | What it means | Evidence level |
|---|---|---|
| Fixed renewal prices cannot be explained from this data | The generated export includes a renewal amount on each line but no separate lock or override indicator. A fixed amount can have several explanations, so the line remains in manual review. | Needs human review |
| No customer or contract status fields | The synthetic export does not show whether an account or contract is still open. A live workflow would need a separate status check before any action. | Needs human review |
| No contract terms, CRM history or list prices | The generated export does not include adjustment clauses, negotiated prices, refusals, churn risk, or current list prices. The analysis leaves these questions open rather than inferring an answer. | Needs human review |
| Tenure is the first transaction record | Migrated, merged or renumbered accounts can look older or younger than they are. Same-name accounts under different Customer Numbers are flagged, not merged. | Inferred |
| Price history stops where the renewal chain stops | If a customer re-signed on a new contract or item, earlier history sits in a different chain. The earliest appearance of the product for the customer is shown to reveal such gaps. | Inferred |
| MRR changes can have other causes | A change in quantity, term or proration also moves MRR; a 'price decrease' signal is a reason to look, not a finding. | Inferred |
| Individual and unclear account types | 18 long-standing review customers are labelled 'Individual' (small plans) and 9 are labelled Business but use a personal e-mail domain. The label and the e-mail domain are proxies, not a business-type field. They are grouped after the business accounts and raised as a scope question. | Inferred |
| Snapshot | This is a fixed synthetic snapshot as of 2026-11-10. A live dataset would need to be refreshed before any action. | Synthetic-data note |
| Invoice status | Taken from the next term's '% Invoiced' column. It says whether an invoice was issued, not whether it was paid or can be re-issued. | Observed in the synthetic export |

## Raw data audit

| check | result | status | note |
|---|---|---|---|
| Rows and columns | 21,936 rows x 46 columns | OK | file: synthetic_billing_export_2026-11-10.csv |
| Input file fingerprint (SHA-256) | 6c8d6fd9ef805a6b... | OK | 9,896,674 bytes. Anyone re-running this notebook can compare the full hash (see QA sheet) to confirm the same file was used. |
| Transaction Number unique | True | OK |  |
| Export freshness | last record modified 2026-11-10 08:00; as-of date used 2026-11-10 | OK | The generated file is a fixed snapshot; no live source is connected. |
| Date range of terms | 2016-01-15 to 2028-11-04 | OK |  |
| Terms where End Date < Start Date | 0 | OK |  |
| Customer Numbers that carry more than one name | 0 | OK |  |
| Customer names used by more than one Customer Number | 10 | Note | Possible duplicate accounts or same-name different customers: flagged on the customer rows, not merged. |
| Contracts linked to more than one customer | 0 | OK |  |
| Missing Customer | 0 | OK |  |
| Missing Customer Number | 0 | OK |  |
| Missing Contract Number | 0 | OK |  |
| Missing Item | 0 | OK |  |
| Missing Start Date | 0 | OK |  |
| Missing End Date | 0 | OK |  |
| Missing Amount | 0 | OK |  |
| Missing MRR | 0 | OK |  |
| Zero or negative Amount (all rows) | 11 | Note | Mostly discounts and adjustments: handled by line type. |
| ARR = MRR x 12 (rows within $1) | 100.0% | OK |  |
| synthetic export 'Active' flag vs date rule (start <= as-of <= end) | 0 rows disagree | OK | Active equals the date rule on the export date; it does NOT say the customer or contract is still open. |
| Canceled rows | 487 | Note | 13 of them are still flagged Active: removed by the Canceled rule. |
| Terms starting after the as-of date (not cancelled) | 60 | Note | Already-created next terms. |
| Recurring = False rows among current, not-cancelled lines | 1 | Note | One-time items; kept in the universe and classified by line type. |
| Renewal Factor values | (empty): 19,032; Standard Uplift (1.0400): 2,564; Reduced Uplift (1.0250): 340 | OK | Generated labels: 1.0400 = 4% standard scenario, 1.0250 = 2.5% reduced scenario. Parsed from the generated text label, not inferred from an identifier. |
| 'Renewed By' links that exist in the file | 100.0% | OK |  |
| 'Renewed By' links confirmed by 'Renews' on the other side | 100.0% | OK |  |
| Possible duplicate terms (same contract, item, dates, amount; not cancelled) | 10 | Note | Could be legitimate (two seats) or entered twice: listed in the processed data, not removed. |
| Renewal Factor parsed as 4% or 2.5% | 2,904 lines; other factor values: 0 | OK |  |

Input file SHA-256: `6c8d6fd9ef805a6b5fc2386968d7d2368543c68a43939fe369a54990ddc2b23f`


## Validation boundary case

Twelve generated customers have a non-cancelled current term that overlaps the 2026-11-10 snapshot. Their following auto-renewal transaction is separately marked cancelled. The current term therefore remains current and is classified in bucket A; the cancellation flag on the later row does not change the status of the earlier current row.
