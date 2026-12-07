#!/usr/bin/env python3
"""Run sql/renewal_review.sql on the raw export with DuckDB and compare it with the Python pipeline.

    python code/sql_cross_check.py [--as-of 2026-11-10] [--write-report]

The SQL uses only the raw CSV. If the notebook has been run (processed/asof_<date>/ exists), the
line-level and customer-level results are compared row by row with the Python output; otherwise the
script prints the SQL results only.
"""
import argparse
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def run(as_of: str):
    csv = ROOT / "data" / f"synthetic_billing_export_{as_of}.csv"
    sql = (ROOT / "sql" / "renewal_review.sql").read_text().replace("{{CSV}}", str(csv)).replace("{{AS_OF}}", as_of)
    con = duckdb.connect()
    con.execute(sql)
    return con


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", default="2026-11-10")
    ap.add_argument("--write-report", action="store_true", help="write docs/SQL_CROSS_CHECK.md")
    args = ap.parse_args()
    con = run(args.as_of)
    q = lambda s: con.execute(s).fetchdf()

    headline = q("""
        SELECT (SELECT count(*) FROM tx)                                                        AS transactions,
               (SELECT count(*) FROM cur)                                                       AS current_lines,
               (SELECT count(DISTINCT customer_id) FROM cur)                                    AS current_customers,
               (SELECT count(*) FROM lines WHERE is_product)                                    AS product_lines,
               (SELECT count(*) FROM next_link)                                                 AS lines_with_next_term,
               (SELECT count(*) FROM chain)                                                     AS chain_terms_traced,
               (SELECT sum(cfg_standard::INT) FROM lines)                                       AS cfg_standard,
               (SELECT sum(cfg_reduced::INT)  FROM lines)                                       AS cfg_reduced,
               (SELECT sum(cfg_none::INT)     FROM lines)                                       AS cfg_none,
               (SELECT sum(cfg_manual::INT)   FROM lines)                                       AS cfg_manual,
               (SELECT round(sum(mrr) * 12) FROM lines WHERE cfg_none)                          AS arr_no_uplift,
               (SELECT round(sum(mrr) * 12 * 0.04) FROM lines WHERE cfg_none)                   AS scenario_4pct""")
    buckets = q("SELECT bucket, count(*) AS customers FROM customer_buckets GROUP BY 1 ORDER BY 1")
    core = int(buckets.loc[buckets.bucket.isin(list("ABC")), "customers"].sum())
    omission = q("SELECT count(*) AS n FROM line_evidence WHERE sig_historical_omission").n[0]
    print(headline.T.to_string(header=False))
    print(buckets.set_index("bucket").T.to_string())
    print(f"core review customers (A+B+C): {core}   historical-omission lines: {omission}")

    results = {"headline": headline.iloc[0].to_dict(), "buckets": dict(zip(buckets.bucket, buckets.customers)), "core": core,
               "omission_lines": int(omission), "checks": []}
    proc = ROOT / "processed" / f"asof_{args.as_of}"
    if (proc / "current_transactions.csv").exists() and (proc / "customer_summary.csv").exists():
        py_lines = pd.read_csv(proc / "current_transactions.csv", low_memory=False)
        py_cust = pd.read_csv(proc / "customer_summary.csv", low_memory=False, dtype={"customer_id": str})
        sq_lines = q("SELECT * FROM line_evidence").set_index("transaction_id")
        py_lines = py_lines.set_index("transaction_id").loc[sq_lines.index]

        def check(name, ok, detail=""):
            results["checks"].append((name, bool(ok), detail))
            print(f"[{'OK ' if ok else 'DIFF'}] {name} {detail}")

        check("line type, all current lines", (sq_lines.line_type == py_lines.line_type).all(), f"({len(sq_lines)} lines)")
        check("pricing mode of the current term", (sq_lines.pricing_mode == py_lines.pricing_mode).all())
        both = sq_lines.next_id.fillna("") == py_lines.next_transaction_id.fillna("")
        check("linked next term", both.all(), f"({int(sq_lines.has_next_term.sum())} lines with a next term)")
        check("effective configuration", (sq_lines.effective_mode == py_lines.effective_pricing_mode).all())
        gap_ids = sq_lines.index[sq_lines.cfg_none]
        a = sq_lines.loc[gap_ids, "years_since_last_increase"].astype(float)
        b = py_lines.loc[gap_ids, "years_since_last_increase"].astype(float)
        check("years since last increase, no-uplift lines", ((a - b).abs() < 0.05).all(), f"({len(gap_ids)} lines, max abs diff {float((a - b).abs().max()):.2f})")
        check("chain length, no-uplift lines", (sq_lines.loc[gap_ids, "chain_terms"] == py_lines.loc[gap_ids, "chain_terms"]).all())
        check("historical-omission signal", (sq_lines.sig_historical_omission.astype(bool) == py_lines.sig_historical_omission.astype(bool)).all(),
              f"({int(sq_lines.sig_historical_omission.sum())} lines)")
        sq_b = q("SELECT customer_id, bucket FROM customer_buckets").set_index("customer_id").bucket
        py_b = py_cust.set_index("customer_id").bucket_letter
        sq_b.index = sq_b.index.astype(str)
        check("review bucket, all customers", (sq_b.sort_index() == py_b.reindex(sq_b.index).sort_index()).all(), f"({len(sq_b)} customers)")
        py_arr = float(py_lines.loc[py_lines.cfg_none.astype(bool), "mrr"].sum() * 12)
        check("no-uplift ARR", abs(py_arr - float(headline.arr_no_uplift[0])) < 1, f"(SQL {headline.arr_no_uplift[0]:,.0f}, Python {py_arr:,.0f})")
    else:
        print("processed/ not found: run the notebook first to compare with the Python output.")

    if args.write_report:
        write_report(results, args.as_of)


def write_report(res, as_of):
    h = res["headline"]
    lines = [f"# SQL cross-check (snapshot {as_of})", "",
             "`sql/renewal_review.sql` rebuilds the core logic from the raw CSV in DuckDB: current lines, line types, pricing mode, "
             "next-term links, effective configuration, price-history chains (recursive CTE) and the seven review buckets. "
             "`code/sql_cross_check.py` runs it and compares it with the Python pipeline.", "",
             "| Measure | SQL result |", "|---|---:|",
             f"| Transactions | {int(h['transactions']):,} |", f"| Current lines | {int(h['current_lines']):,} |",
             f"| Current customers | {int(h['current_customers']):,} |", f"| Product lines | {int(h['product_lines']):,} |",
             f"| Lines with a linked next term | {int(h['lines_with_next_term']):,} |", f"| Renewal terms traced | {int(h['chain_terms_traced']):,} |",
             f"| Standard 4% / reduced 2.5% / no uplift / manual | {int(h['cfg_standard'])} / {int(h['cfg_reduced'])} / {int(h['cfg_none'])} / {int(h['cfg_manual'])} |",
             f"| Product ARR with no uplift | ${h['arr_no_uplift']:,.0f} |", f"| 4% scenario on that ARR | ${h['scenario_4pct']:,.0f} |",
             f"| Buckets A to G | {' / '.join(str(res['buckets'].get(k, 0)) for k in 'ABCDEFG')} |",
             f"| Core review customers (A+B+C) | {res['core']} |", f"| Historical-omission lines | {res['omission_lines']} |", ""]
    if res["checks"]:
        lines += ["## Comparison with the Python pipeline", "", "| Check | Result |", "|---|---|"]
        lines += [f"| {n} {d} | {'identical' if ok else 'differs'} |" for n, ok, d in res["checks"]]
        lines.append("")
    lines += ["## Notes", "",
              "- Both implementations read the same raw file and use the same rules; they are written independently, so a mismatch points to a logic or data-handling error in one of them.",
              "- The predecessor of a consolidated renewal (one term that renews two lines) is chosen as the same item first, then the first listed reference.", ""]
    (ROOT / "docs" / "SQL_CROSS_CHECK.md").write_text("\n".join(lines))
    print("wrote docs/SQL_CROSS_CHECK.md")


if __name__ == "__main__":
    main()
