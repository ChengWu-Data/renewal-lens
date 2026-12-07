# Data Dictionary

**SYNTHETIC DATA — generated case study.** All names, identifiers, domains, dates, prices, transaction records, and validation labels are generated. The `.example` domain is reserved for documentation and does not identify a live customer or organization.

## Transaction export

| Field | Type | Definition and use |
|---|---|---|
| `Transaction Number` | Text | Unique identifier for a generated transaction term. |
| `Register` | Text | Generated register label. |
| `Customer` | Text | Generated account or individual name. |
| `Contract Number` | Text | Synthetic contract identifier used to group related transaction terms. |
| `Order Number` | Text | Synthetic order identifier. It may repeat when multiple rows belong to the same generated order. |
| `Order Date` | Date | Generated order date. |
| `Item` | Text | Subscription product, plan, fee, discount, or other line description. |
| `Item Code` | Text | Generated item category code. |
| `Start Date` | Date | Start of the service term. |
| `End Date` | Date | End of the service term. |
| `Amount` | Numeric | Amount for the transaction term, before any separate line-level adjustment. |
| `MRR` | Numeric | Monthly recurring amount, calculated from `Amount` and the term length. |
| `ARR` | Numeric | Annualized recurring amount, calculated as `MRR × 12`. |
| `Renews` | Text | Transaction number of the prior term in the renewal chain, when present. |
| `Renewed By` | Text | Transaction number of the next term in the renewal chain, when present. |
| `Class` | Text | Generated transaction class, such as a new term or renewal. |
| `Term Number` | Integer | Position of the term in its generated contract history. Imported first terms may not have a value. |
| `Quantity` | Numeric | Generated quantity. The standard scenario uses one unit per line. |
| `Rate` | Numeric | Generated line rate. With quantity set to one, it equals the term amount. |
| `Invoiced` | Numeric | Amount invoiced for the term. |
| `% Invoiced` | Numeric | Share of the term amount invoiced, from 0 to 100. |
| `Duration` | Text | Service-term length label. Some imported synthetic rows intentionally have no duration label. |
| `Canceled` | Boolean | Generated cancellation flag. It is not a substitute for contract or customer status. |
| `Renewal Factor` | Text | Generated renewal adjustment label, when a standard or reduced factor is configured. |
| `Renewal Amount` | Numeric | Amount planned for the next term under the generated renewal settings. |
| `Renewal Duration` | Text | Generated duration setting for the next term. |
| `Active` | Boolean | Whether the service dates overlap the selected snapshot date. This date-based flag is not a complete account-status field. |
| `Auto-Renewed` | Boolean | Whether the term was generated through the automatic-renewal path. |
| `Auto-Renew Profile` | Text | Generated renewal workflow setting. |
| `Billing Method` | Text | Generated billing schedule label. |
| `Notes` | Text | Optional generated note; most rows are blank. |
| `Sales Rep` | Text | Generated sales-representative name. |
| `CRM Deal ID` | Text / Numeric | Sparse synthetic reference. No CRM records are included. |
| `Created` | Timestamp | Generated creation timestamp for the transaction row. |
| `Created By` | Text | Generated creator label, such as an administrator, representative, or automated process. |
| `Modified` | Date / Timestamp | Optional modification timestamp; blank in most generated rows. |
| `Recurring` | Boolean | Generated recurring-line flag. |
| `Customer Number` | Text | Synthetic customer identifier. A small set of deliberately non-numeric IDs tests ID-handling logic. |
| `Customer Country` | Text | Generated country label. |
| `Customer Business or Individual` | Text | Generated account-type label. It is a scenario field, not verified legal or tax status. |
| `Customer Created Date` | Date | Optional generated customer creation date. It is not populated on every row. |
| `Customer Deal Source` | Text | Generated acquisition-source category. |
| `Customer Domain` | Text | Generated domain in the reserved `.example` namespace. |
| `Customer Industry` | Text | Generated industry category. |
| `Customer Sales Rep` | Text | Generated account-owner label. |
| `Payment Customer ID` | Text | Synthetic payment-customer token. No card, bank, or payment credentials are included. |

## Ground-truth file

`synthetic_ground_truth.csv` is used only in the validation section. It is not joined into the review-priority features or used to rank accounts.

| Field | Definition |
|---|---|
| `customer_number` | Synthetic customer identifier linking the label to the generated export. |
| `archetype` | Generator category used to create a known scenario. |
| `expected_bucket` | Planted review bucket for implementation checks. |
| `expected_review_group` | Planted review-group label. |
| `planted_legacy` | Whether the generator assigned the account to the long-standing cohort. |
| `planted_signals` | Pipe-separated scenario signals intentionally created by the generator. |
| `notes` | Short description of the generated scenario. |

## Interpretation notes

- `Active` is based on service dates and must not be read as a verified customer-status field.
- Cancellation applies to an individual transaction term. A cancelled future renewal does not cancel a separate current term that is not cancelled and whose service dates overlap the snapshot.
- `Renewal Factor` describes the generated setting; it does not establish that a contract permits a price change.
- `Renewal Amount` is a generated next-term amount. A manual amount may have several possible explanations.
- `CRM Deal ID` and `Payment Customer ID` are synthetic references only. No connected CRM or payment data is present.
- The planted ground truth is a software-test aid. Recovery against it is not independent business validation.
