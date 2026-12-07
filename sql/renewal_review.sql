-- RenewalLens: the core review logic in SQL (DuckDB dialect).
--
-- Rebuilds, from the raw billing export alone, the same objects as the Python notebook:
--   current lines, line types, pricing mode, next-term links, effective configuration,
--   price-history chains, review buckets and the ARR scenario base.
-- Parameters are filled in by code/sql_cross_check.py:
--   {{CSV}}     path to the billing export
--   {{AS_OF}}   snapshot date, e.g. 2026-11-10
--
-- Run:  python code/sql_cross_check.py

------------------------------------------------------------------------------------------
-- 1. Transactions: typed columns, factor kind, billing months, line type, pricing mode
------------------------------------------------------------------------------------------
CREATE OR REPLACE TABLE tx_raw AS
SELECT
    "Transaction Number"                         AS transaction_id,
    "Contract Number"                            AS contract_id,
    "Customer Number"                            AS customer_id,
    "Customer"                                   AS customer_name,
    "Item"                                       AS item_name,
    CAST("Start Date" AS DATE)                   AS start_date,
    CAST("End Date"   AS DATE)                   AS end_date,
    lower("Canceled") = 'true'                   AS cancelled,
    TRY_CAST("Amount" AS DOUBLE)                 AS amount,
    TRY_CAST("MRR" AS DOUBLE)                    AS mrr,
    "Duration"                                   AS duration,
    "Renewal Factor"                             AS renewal_factor,
    TRY_CAST("Renewal Amount" AS DOUBLE)         AS renewal_amount,
    "Renewal Duration"                           AS renewal_duration,
    "Renews"                                     AS renews,
    "Renewed By"                                 AS renewed_by,
    "Auto-Renew Profile"                         AS auto_renew_profile,
    TRY_CAST("% Invoiced" AS DOUBLE)             AS pct_invoiced
FROM read_csv('{{CSV}}', header = true, all_varchar = true);

CREATE OR REPLACE MACRO months_of(d) AS
    CASE d WHEN 'One Month' THEN 1 WHEN 'One Quarter' THEN 3 WHEN 'Four Months' THEN 4
           WHEN 'Six Months' THEN 6 WHEN 'One Year' THEN 12 WHEN '18 Months' THEN 18
           WHEN 'Two Years' THEN 24 END;

CREATE OR REPLACE TABLE tx AS
WITH typed AS (
    SELECT *,
        TRY_CAST(regexp_extract(renewal_factor, '\(([0-9.]+)\)', 1) AS DOUBLE)  AS factor_mult,
        months_of(duration)                                                     AS cur_m,
        coalesce(months_of(renewal_duration), months_of(duration))              AS ren_m,
        CASE
            WHEN regexp_matches(lower(item_name), '\(plan_[a-z0-9]+\)')          THEN 'Self-serve plan'
            WHEN regexp_matches(lower(item_name), 'credit card fee')             THEN 'Credit card fee'
            WHEN regexp_matches(lower(item_name), 'discount')                    THEN 'Discount'
            WHEN regexp_matches(lower(item_name), 'revenue share|rev(enue)? recognition') THEN 'Revenue share'
            WHEN coalesce(amount, 0) <= 0                                        THEN 'Zero / negative adjustment'
            ELSE 'Product / data feed'
        END AS line_type
    FROM tx_raw
),
kinds AS (
    SELECT *,
        CASE WHEN factor_mult IS NULL THEN ''
             WHEN abs(factor_mult - 1.04)  < 1e-6 THEN '4%'
             WHEN abs(factor_mult - 1.025) < 1e-6 THEN '2.5%'
             ELSE 'other' END AS factor_kind,
        CASE WHEN amount <> 0 AND cur_m IS NOT NULL AND renewal_amount IS NOT NULL
             THEN (renewal_amount / ren_m) / (amount / cur_m) END AS ratio_month
    FROM typed
)
SELECT *,
    CASE
        WHEN factor_kind = '4%'    THEN '4% standard factor'
        WHEN factor_kind = '2.5%'  THEN '2.5% reduced factor'
        WHEN factor_kind = 'other' THEN 'Other factor (review)'
        WHEN ren_m <> cur_m AND ratio_month IS NOT NULL AND abs(ratio_month - 1) > 0.001
                                   THEN 'Renewal set up differently (term / amount)'
        WHEN ratio_month > 1 + 0.001 THEN 'Manual renewal increase'
        WHEN ratio_month < 1 - 0.001 THEN 'Manual renewal decrease'
        ELSE 'No uplift configured'
    END AS pricing_mode
FROM kinds;

------------------------------------------------------------------------------------------
-- 2. Current lines: not cancelled, and the snapshot date falls inside the term
------------------------------------------------------------------------------------------
CREATE OR REPLACE TABLE cur AS
SELECT * FROM tx
WHERE NOT cancelled
  AND start_date <= DATE '{{AS_OF}}' AND end_date >= DATE '{{AS_OF}}';

------------------------------------------------------------------------------------------
-- 3. Next-term link: Renewed By reference, or same contract + item starting the next day.
--    If several candidates remain, take the one whose amount is closest to the Renewal Amount.
------------------------------------------------------------------------------------------
CREATE OR REPLACE TABLE live AS SELECT * FROM tx WHERE NOT cancelled;

CREATE OR REPLACE TABLE link_candidates AS
WITH by_ref AS (
    SELECT transaction_id, unnest(string_split(renewed_by, '|')) AS next_id
    FROM cur WHERE renewed_by IS NOT NULL
)
SELECT c.transaction_id, n.transaction_id AS next_id
FROM by_ref r
JOIN cur  c ON c.transaction_id = r.transaction_id
JOIN live n ON n.transaction_id = r.next_id AND n.start_date = c.end_date + 1
UNION
SELECT c.transaction_id, n.transaction_id
FROM cur c
JOIN live n ON n.contract_id = c.contract_id AND n.item_name = c.item_name
           AND n.start_date = c.end_date + 1;

CREATE OR REPLACE TABLE next_link AS
SELECT transaction_id, next_id
FROM (
    SELECT k.transaction_id, k.next_id,
           row_number() OVER (
               PARTITION BY k.transaction_id
               ORDER BY abs(n.amount - c.renewal_amount) NULLS LAST, k.next_id) AS rn
    FROM link_candidates k
    JOIN cur  c ON c.transaction_id = k.transaction_id
    JOIN live n ON n.transaction_id = k.next_id
    WHERE k.next_id <> k.transaction_id
)
WHERE rn = 1;

------------------------------------------------------------------------------------------
-- 4. Effective configuration: the linked next term's mode when it exists, else the current one
------------------------------------------------------------------------------------------
CREATE OR REPLACE TABLE cur_eff AS
SELECT c.*,
       l.next_id,
       l.next_id IS NOT NULL                                  AS has_next_term,
       n.factor_kind                                          AS next_factor_kind,
       coalesce(n.pricing_mode, c.pricing_mode)               AS effective_mode,
       c.line_type = 'Product / data feed'                    AS is_product,
       c.line_type = 'Self-serve plan'                        AS is_selfserve,
       c.line_type IN ('Credit card fee', 'Discount', 'Revenue share',
                       'Zero / negative adjustment')          AS is_ancillary
FROM cur c
LEFT JOIN next_link l ON l.transaction_id = c.transaction_id
LEFT JOIN live n      ON n.transaction_id = l.next_id;

CREATE OR REPLACE TABLE lines AS
SELECT *,
    effective_mode IN ('4% standard factor', '2.5% reduced factor', 'Other factor (review)') AS has_factor,
    is_product AND effective_mode = '4% standard factor'                                       AS cfg_standard,
    is_product AND effective_mode = '2.5% reduced factor'                                      AS cfg_reduced,
    is_product AND effective_mode = 'No uplift configured'                                     AS cfg_none,
    is_product AND effective_mode IN ('Manual renewal increase', 'Manual renewal decrease',
                                      'Renewal set up differently (term / amount)')            AS cfg_manual
FROM cur_eff;

------------------------------------------------------------------------------------------
-- 5. Price history: walk the Renews references back from every current line
--    (recursive CTE), then compare monthly prices term to term.
------------------------------------------------------------------------------------------
CREATE OR REPLACE TABLE prev_edges AS
SELECT transaction_id, u.prev_id AS prev_id,
       row_number() OVER (PARTITION BY transaction_id ORDER BY u.ord) AS pref
FROM (
    SELECT transaction_id,
           unnest(list_transform(range(len(string_split(renews, '|'))),
                  lambda i: {'prev_id': string_split(renews, '|')[i + 1], 'ord': i})) AS u
    FROM tx WHERE renews IS NOT NULL
)
WHERE u.prev_id IN (SELECT transaction_id FROM tx);

-- one predecessor per term: prefer the same item, then the first listed
CREATE OR REPLACE TABLE prev_one AS
SELECT e.transaction_id, e.prev_id
FROM (
    SELECT e.*, row_number() OVER (
               PARTITION BY e.transaction_id
               ORDER BY (a.item_name = b.item_name) DESC, e.pref) AS rn
    FROM prev_edges e
    JOIN tx a ON a.transaction_id = e.transaction_id
    JOIN tx b ON b.transaction_id = e.prev_id
) e
WHERE rn = 1;

CREATE OR REPLACE TABLE chain AS
WITH RECURSIVE walk(current_id, node_id, steps) AS (
    SELECT transaction_id, transaction_id, 0 FROM cur
    UNION ALL
    SELECT w.current_id, p.prev_id, w.steps + 1
    FROM walk w JOIN prev_one p ON p.transaction_id = w.node_id
    WHERE w.steps < 500
)
SELECT w.current_id,
       -- position 1 = oldest term
       row_number() OVER (PARTITION BY w.current_id ORDER BY w.steps DESC) AS pos,
       w.node_id, t.start_date, t.mrr, t.factor_kind
FROM walk w JOIN tx t ON t.transaction_id = w.node_id;

CREATE OR REPLACE TABLE chain_steps AS
SELECT *,
       count(*) OVER (PARTITION BY current_id) AS n_terms,
       CASE WHEN lag(mrr) OVER w > 0 THEN mrr / lag(mrr) OVER w - 1 END AS mrr_change
FROM chain
WINDOW w AS (PARTITION BY current_id ORDER BY pos);

CREATE OR REPLACE TABLE price_history AS
SELECT current_id AS transaction_id,
       max(n_terms)                                                         AS chain_terms,
       min(start_date)                                                      AS chain_start,
       max(start_date) FILTER (WHERE mrr_change >  0.005)                   AS last_increase_date,
       count(*)        FILTER (WHERE mrr_change >  0.005)                   AS price_increases,
       count(*)        FILTER (WHERE mrr_change < -0.005)                   AS price_decreases,
       bool_or(factor_kind IN ('4%', '2.5%') AND pos < n_terms)             AS earlier_term_had_factor,
       round(date_diff('day', coalesce(max(start_date) FILTER (WHERE mrr_change > 0.005), min(start_date)),
                       DATE '{{AS_OF}}') / 365.25, 1)                       AS years_since_last_increase
FROM chain_steps
GROUP BY current_id;

------------------------------------------------------------------------------------------
-- 6. Line-level evidence and the customer roll-up with the seven review buckets
------------------------------------------------------------------------------------------
CREATE OR REPLACE TABLE line_evidence AS
SELECT l.*, h.chain_terms, h.years_since_last_increase, h.price_increases,
       h.earlier_term_had_factor, h.price_decreases,
       (l.cfg_none AND h.chain_terms >= 2 AND h.years_since_last_increase >= 2.5
                   AND NOT h.earlier_term_had_factor)                       AS sig_historical_omission
FROM lines l LEFT JOIN price_history h USING (transaction_id);

CREATE OR REPLACE TABLE customers AS
SELECT customer_id,
       count(*)                                                                 AS current_lines,
       sum(cfg_none::INT)                                                       AS product_lines_no_uplift,
       sum((is_product AND has_factor)::INT)                                    AS product_lines_with_factor,
       sum(cfg_manual::INT)                                                     AS product_lines_manual_price,
       sum((is_selfserve AND NOT has_factor)::INT)                              AS selfserve_lines_no_uplift,
       sum((is_ancillary AND NOT has_factor)::INT)                              AS ancillary_lines_no_factor,
       sum((coalesce(factor_kind, '') = '')::INT)                               AS lines_no_factor_current_term,
       sum((coalesce(factor_kind, '') = '' AND has_next_term
            AND coalesce(next_factor_kind, '') <> '')::INT)                     AS lines_next_term_has_factor,
       sum(CASE WHEN cfg_none   THEN mrr ELSE 0 END)                            AS no_uplift_mrr,
       sum(CASE WHEN cfg_manual THEN mrr ELSE 0 END)                            AS manual_price_mrr
FROM line_evidence
GROUP BY customer_id;

CREATE OR REPLACE TABLE customer_buckets AS
SELECT *,
    CASE
        WHEN product_lines_no_uplift > 0 AND product_lines_with_factor = 0 THEN 'A'
        WHEN product_lines_no_uplift > 0                                   THEN 'B'
        WHEN product_lines_manual_price > 0                                THEN 'C'
        WHEN selfserve_lines_no_uplift > 0                                 THEN 'D'
        WHEN lines_next_term_has_factor > 0                                THEN 'E'
        WHEN ancillary_lines_no_factor > 0 OR lines_no_factor_current_term > 0 THEN 'F'
        ELSE 'G'
    END AS bucket
FROM customers;
