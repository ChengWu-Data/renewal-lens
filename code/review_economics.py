#!/usr/bin/env python3
"""Review economics for the renewal-review queue (synthetic data, explicit assumptions).

The pipeline sizes a 4% scenario but says nothing about what a review costs, how much of that
amount a review can recover, or how many accounts are worth reviewing. This script adds that layer.

Every economic input below is an ASSUMPTION for the case study, not an estimate for any real
business. Change ASSUMPTIONS and re-run to see how the answers move.

    python code/review_economics.py          # needs processed/asof_2026-11-10 (run the notebook first)

Writes outputs/economics/*.csv, two figures, and docs/REVIEW_ECONOMICS.md.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
AS_OF = "2026-11-10"
TOP_N = 50                  # size of the reviewed set used in the sensitivity analysis
OUT = ROOT / "outputs" / "economics"
OUT.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------------------------------------------------
# Assumptions (all illustrative)
# --------------------------------------------------------------------------------------------
ASSUMPTIONS = {
    "uplift": 0.04,             # price increase applied where a review confirms it is allowed
    "margin": 0.80,             # gross margin on subscription revenue: a lost customer costs margin, a price rise is pure margin
    "extra_churn": 0.015,       # extra probability that a customer leaves because of the increase
    "p_open_clean": 0.70,       # chance the contract allows the change, for an account with no exception pattern
    "p_open_exception": 0.15,   # same, for an account with an exception pattern (recent repricing, manual price, ...)
    "review_hours": 4.0,        # analyst + account-owner time per account, contract lookup included
    "hourly_cost": 100.0,       # loaded cost per hour
    "horizon_years": 3,         # the corrected price persists; the churn risk applies over the same horizon
}
EXCEPTION_SIGNALS = {"recently_repriced", "large_nonstandard_increase", "discount_ended",
                     "price_decrease_in_history", "previously_configured", "manual_adjustment"}
INK, INK2, BLUE, ORANGE, GREY, GRID = "#0b0b0b", "#52514e", "#2a78d6", "#eb6834", "#b9b8b2", "#e6e5e0"


def net_rate(a):
    """Net value per $1 of annual revenue on a reviewed account, per year, if the change is applied."""
    return (1 - a["extra_churn"]) * a["uplift"] - a["extra_churn"] * a["margin"]


def break_even_churn(uplift, margin):
    """Extra churn at which an increase stops paying: (1-d)*u = d*m  ->  d = u / (u + m)."""
    return uplift / (uplift + margin)


def load_queue():
    cs = pd.read_csv(ROOT / "processed" / f"asof_{AS_OF}" / "customer_summary.csv", low_memory=False, dtype={"customer_id": str})
    gt = pd.read_csv(ROOT / "data" / "synthetic_ground_truth.csv", dtype={"customer_number": str})
    q = cs[cs["review_group"] == "Core review"].merge(gt[["customer_number", "planted_signals"]], left_on="customer_id", right_on="customer_number", how="left")
    sets = q["planted_signals"].fillna("").str.split(";").map(lambda L: {x for x in L if x})
    q["has_exception"] = sets.map(lambda S: bool(EXCEPTION_SIGNALS & S))
    q["gap_arr"] = q["no_uplift_mrr"] * 12             # base of the uplift scenario; bucket C (manual price) has none
    q["tier"] = q["review_priority"].astype(str).str[:2]
    return q.reset_index(drop=True)


def account_value(q, a):
    p_open = np.where(q["has_exception"], a["p_open_exception"], a["p_open_clean"])
    cost = a["review_hours"] * a["hourly_cost"]
    gross = p_open * q["gap_arr"] * a["uplift"] * a["horizon_years"]                       # uplift gained if allowed, no churn
    net = p_open * q["gap_arr"] * net_rate(a) * a["horizon_years"] - cost
    return pd.DataFrame({"p_open": p_open, "gross_gain": gross, "net_value": net, "cost": cost})


def policies(q, a):
    """Review orders. Only 'Oracle' uses the planted exception label; the others use what the pipeline knows before a review."""
    rng = np.random.default_rng(7)
    detected = q["any_exception_signal"].astype(bool)
    p_hat = np.where(detected, a["p_open_exception"], a["p_open_clean"])
    q = q.assign(_value_rank=p_hat * q["gap_arr"], _clean=~q["has_exception"])
    return {
        "Priority score (current)": q.sort_values(["priority_score", "gap_arr"], ascending=False).index,
        "ARR only": q.sort_values("gap_arr", ascending=False).index,
        "Signal-adjusted ARR": q.sort_values("_value_rank", ascending=False).index,
        "Random order (average of 500)": None,
        "Oracle (sees the exception label)": q.sort_values(["_clean", "gap_arr"], ascending=False).index,
    }, rng


def cumulative(q, v, order):
    return np.cumsum(v.loc[order, "net_value"].to_numpy())


def main():
    A = ASSUMPTIONS
    q = load_queue()
    v = account_value(q, A)
    n = len(q)
    cost = A["review_hours"] * A["hourly_cost"]

    # 1. Break-even churn ---------------------------------------------------------------------
    be = pd.DataFrame([{"uplift": u, "margin": m, "break_even_extra_churn": break_even_churn(u, m)}
                       for u in (0.025, 0.04, 0.06) for m in (1.0, 0.8, 0.6)])
    be.to_csv(OUT / "break_even_churn.csv", index=False)

    # 2. Break-even account size for one review --------------------------------------------------
    rows = []
    for h in (1, 3, 5):
        for p in (0.3, 0.5, 0.7):
            a = {**A, "horizon_years": h}
            rows.append({"horizon_years": h, "p_contract_allows": p, "break_even_gap_arr": cost / (p * net_rate(a) * h)})
    bea = pd.DataFrame(rows)
    bea.to_csv(OUT / "break_even_account_arr.csv", index=False)

    # 3. Review order and capacity -------------------------------------------------------------
    pol, rng = policies(q, A)
    curves = {}
    for name, order in pol.items():
        if order is None:
            sims = [cumulative(q, v, rng.permutation(q.index.to_numpy())) for _ in range(500)]
            curves[name] = np.mean(sims, axis=0)
        else:
            curves[name] = cumulative(q, v, order)
    curve_df = pd.DataFrame(curves, index=np.arange(1, n + 1))
    curve_df.index.name = "accounts_reviewed"
    curve_df.round(0).to_csv(OUT / "cumulative_net_value_by_policy.csv")
    at = curve_df.loc[[10, 25, 50, 67, 100, n]].round(0)
    best = pd.DataFrame({"best_N": curve_df.idxmax(), "best_net_value": curve_df.max().round(0)})

    # 4. Realised value against the scenario headline ---------------------------------------------
    headline = float(q["gap_arr"].sum() * A["uplift"])
    one_year_gross = float((v["p_open"] * q["gap_arr"] * A["uplift"]).sum())
    one_year_net_of_churn = float((v["p_open"] * q["gap_arr"] * net_rate(A)).sum())
    total_cost = cost * n
    three_year_net = float(v["net_value"].sum())

    # 5. One-at-a-time sensitivity of the net value of reviewing the first TOP_N accounts, signal-adjusted ARR order ------
    order = pol["Signal-adjusted ARR"][:TOP_N]
    base_top = float(account_value(q, A).loc[order, "net_value"].sum())
    rows = []
    for key, lo, hi in [("p_open_clean", 0.5, 0.9), ("p_open_exception", 0.05, 0.30), ("extra_churn", 0.005, 0.03),
                        ("margin", 0.6, 1.0), ("review_hours", 2.0, 8.0), ("horizon_years", 1, 5), ("uplift", 0.025, 0.06)]:
        res = []
        for val in (lo, hi):
            a = {**A, key: val}
            res.append(float(account_value(q, a).loc[order, "net_value"].sum()))
        rows.append({"input": key, "low_value": lo, "high_value": hi, "net_at_low": res[0], "net_at_high": res[1]})
    tor = pd.DataFrame(rows)
    tor["swing"] = (tor[["net_at_low", "net_at_high"]].max(axis=1) - tor[["net_at_low", "net_at_high"]].min(axis=1))
    tor = tor.sort_values("swing", ascending=False)
    tor.to_csv(OUT / "sensitivity_top_tier.csv", index=False)

    tiers = q.assign(**v).groupby("tier").agg(accounts=("customer_id", "size"), gap_arr=("gap_arr", "sum"), mean_gap_arr=("gap_arr", "mean"),
                                              exception_share=("has_exception", "mean"), net_value=("net_value", "sum")).round(3)
    tiers.to_csv(OUT / "tier_summary.csv")

    figures(curve_df, tor, base_top, A)
    report(A, q, v, be, bea, at, best, headline, one_year_gross, one_year_net_of_churn, total_cost, three_year_net, tor, base_top, tiers, cost)
    print(at.to_string())
    print(best.to_string())
    print(f"scenario headline {headline:,.0f}; expected 1-yr gross {one_year_gross:,.0f}; net of churn {one_year_net_of_churn:,.0f}; "
          f"review cost {total_cost:,.0f}; {A['horizon_years']}-yr net after cost {three_year_net:,.0f}")


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GREY)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.tick_params(colors=INK2, labelsize=9)


def figures(curve_df, tor, base_top, A):
    fig, ax = plt.subplots(figsize=(8.6, 4.8), dpi=170)
    spec = {"Priority score (current)": (BLUE, "-", 2.4), "Signal-adjusted ARR": (BLUE, "--", 1.8), "ARR only": (ORANGE, "-", 1.8),
            "Random order (average of 500)": (GREY, "-", 1.6), "Oracle (sees the exception label)": (INK, ":", 1.6)}
    for name, (col, ls, lw) in spec.items():
        ax.plot(curve_df.index, curve_df[name] / 1000, color=col, ls=ls, lw=lw, label=name.replace(" (average of 500)", "").replace(" (sees the exception label)", " (upper bound)"))
    ax.legend(loc="lower left", frameon=False, fontsize=8.5, labelcolor=INK2)
    ax.axhline(0, color=GREY, lw=1)
    ax.set_xlim(0, curve_df.index[-1] + 5)
    ax.set_xlabel("Accounts reviewed, in queue order", color=INK2, fontsize=9.5)
    ax.set_ylabel(f"Expected net value, $ thousand ({A['horizon_years']}-year horizon)", color=INK2, fontsize=9.5)
    ax.set_title("Expected net value of the review queue, by review order\nIllustrative assumptions on synthetic data", loc="left", fontsize=11, color=INK)
    style(ax)
    fig.tight_layout()
    fig.savefig(OUT / "fig_net_value_by_review_order.png")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8.6, 3.9), dpi=170)
    t = tor.iloc[::-1]
    y = np.arange(len(t))
    lo, hi = t[["net_at_low", "net_at_high"]].min(axis=1), t[["net_at_low", "net_at_high"]].max(axis=1)
    ax.barh(y, (hi - lo) / 1000, left=lo / 1000, color=BLUE, height=0.55)
    ax.axvline(base_top / 1000, color=INK, lw=1.2)
    labels = {"p_open_clean": "Contract allows, no exception", "p_open_exception": "Contract allows, exception", "extra_churn": "Extra churn",
              "margin": "Gross margin", "review_hours": "Review hours", "horizon_years": "Horizon (years)", "uplift": "Uplift rate"}
    ax.set_yticks(y)
    ax.set_yticklabels([f"{labels[r.input]}  ({r.low_value:g} to {r.high_value:g})" for r in t.itertuples()], fontsize=8.5, color=INK2)
    ax.set_xlabel(f"Expected net value of reviewing the first {TOP_N} accounts (signal-adjusted ARR order), $ thousand", color=INK2, fontsize=9.5)
    ax.set_xlim(min(lo.min(), base_top) / 1000 - 3, max(hi.max(), base_top) / 1000 + 3)
    ax.set_title("What moves the answer most\nOne input at a time; vertical line is the base case", loc="left", fontsize=11, color=INK)
    style(ax)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    fig.savefig(OUT / "fig_sensitivity_tier1.png")
    plt.close(fig)


def money(x):
    return f"-${abs(x):,.0f}" if x < 0 else f"${x:,.0f}"


def report(A, q, v, be, bea, at, best, headline, gross1, net1, total_cost, net3, tor, base_top, tiers, cost):
    md = []
    md += ["# Review economics (synthetic data, illustrative assumptions)", "",
           "The pipeline sizes a 4% scenario of "
           f"{money(headline)} a year. That number says what the price gap is worth if every account allowed the change and nobody left. "
           "It does not say what a review costs, how much of the gap a review recovers, or how many accounts are worth reviewing. "
           "This note adds that layer. `code/review_economics.py` produces every number below.", "",
           "> Every economic input is an assumption for the case study. None of it describes a real business, and the results are conditional on these inputs, not forecasts.", "",
           "## Assumptions", "", "| Input | Value | Meaning |", "|---|---:|---|",
           f"| Uplift | {A['uplift']:.1%} | Increase applied where a review shows it is allowed |",
           f"| Gross margin | {A['margin']:.0%} | A lost customer costs margin; a price rise is pure margin |",
           f"| Extra churn | {A['extra_churn']:.1%} | Added chance a customer leaves because of the increase |",
           f"| Contract allows, no exception pattern | {A['p_open_clean']:.0%} | Chance a review finds the change is permitted |",
           f"| Contract allows, exception pattern | {A['p_open_exception']:.0%} | Same, where the history shows a repricing, manual price or similar |",
           f"| Review effort | {A['review_hours']:.0f} hours at ${A['hourly_cost']:.0f} | = {money(cost)} per account |",
           f"| Horizon | {A['horizon_years']} years | The corrected price persists; churn risk is counted over the same period |", "",
           "Exception patterns come from the generator's planted labels. In real data they would only be known after a review, so the ordering results show how much a better queue could add, not what an analyst could know in advance.", "",
           "## 1. How much extra churn wipes out an increase", "",
           f"An increase of u pays only while (1 − d) × u > d × m, where d is extra churn and m is gross margin. The break-even is d* = u / (u + m).", "",
           "| Uplift | Margin 100% | Margin 80% | Margin 60% |", "|---|---:|---:|---:|"]
    for u in (0.025, 0.04, 0.06):
        r = be[be.uplift == u].sort_values("margin", ascending=False)
        md.append(f"| {u:.1%} | " + " | ".join(f"{x:.1%}" for x in r.break_even_extra_churn) + " |")
    md += ["", f"At {A['uplift']:.0%} and {A['margin']:.0%} margin, an account is worth increasing only if the increase adds less than {break_even_churn(A['uplift'], A['margin']):.1%} to its churn probability. "
           "The smaller the increase, the smaller the churn it can absorb, so a reduced 2.5% step has the least room.", "",
           "## 2. How large an account must be to repay one review", "",
           f"One review costs {money(cost)}. The break-even gap ARR is cost / (chance the contract allows × net rate × years), at the base churn and margin.", "",
           "| Horizon | Contract allows 30% | 50% | 70% |", "|---|---:|---:|---:|"]
    for h in (1, 3, 5):
        r = bea[bea.horizon_years == h].sort_values("p_contract_allows")
        md.append(f"| {h} year{'s' if h > 1 else ''} | " + " | ".join(money(x) for x in r.break_even_gap_arr) + " |")
    md += ["", f"The average no-uplift ARR per account with a gap is {money(q['gap_arr'][q['gap_arr'] > 0].mean())}. "
           "At these inputs a one-year horizon is not enough for a typical account to repay a manual review; at three years the typical account is near break-even and the larger accounts clear it. "
           "This is the economic reason to automate the exception report and to fix the setup of new subscriptions, instead of reviewing every account by hand.", "",
           "## 3. From the scenario headline to expected value", "", "| Step | Amount |", "|---|---:|",
           f"| Scenario: {A['uplift']:.0%} on all {int((q['gap_arr'] > 0).sum())} accounts with a no-uplift gap, per year | {money(headline)} |",
           f"| Weighted by the chance the contract allows the change | {money(gross1)} |",
           f"| After expected churn at {A['extra_churn']:.1%} extra (margin-adjusted) | {money(net1)} |",
           f"| Review cost for all {len(q)} core-review accounts | {money(-total_cost)} |",
           f"| Net over {A['horizon_years']} years, after review cost | {money(net3)} |", "",
           f"Under these inputs the realistic first-year gain from the {money(headline)} headline is about {money(net1)}, "
           f"roughly {net1 / headline:.0%} of it, before review cost.", "",
           "## 4. Which accounts to review first, and how many", "",
           "Five review orders are compared on the same synthetic queue. Each account's expected net value is the chance the contract allows the change × gap ARR × net rate × horizon, minus the review cost. "
           "Bucket C accounts (manual renewal price) have no no-uplift base, so reviewing them costs time and adds nothing to this uplift scenario.", "",
           "![Expected net value by review order](../outputs/economics/fig_net_value_by_review_order.png)", "",
           "Cumulative expected net value after reviewing the first N accounts, in dollars:", "",
           "| Order | " + " | ".join(f"N = {i}" for i in at.index) + " |", "|---|" + "---:|" * len(at.index)]
    for name in at.columns:
        md.append(f"| {name} | " + " | ".join(money(x) for x in at[name]) + " |")
    md += ["", "Best stopping point for each order:", "", "| Order | Reviews at the maximum | Expected net value |", "|---|---:|---:|"]
    for name, r in best.iterrows():
        md.append(f"| {name} | {int(r.best_N)} | {money(r.best_net_value)} |")
    prio, arr_only, adj, orc = (best.loc[k] for k in ("Priority score (current)", "ARR only", "Signal-adjusted ARR", "Oracle (sees the exception label)"))
    label_free = {k: best.loc[k] for k in ("Priority score (current)", "ARR only", "Signal-adjusted ARR")}
    top = max(label_free, key=lambda k: label_free[k].best_net_value)
    md += ["", "Reading the result:", "",
           f"- The best order that needs no labels is **{top}**: {money(label_free[top].best_net_value)} after {int(label_free[top].best_N)} reviews. "
           + "; ".join(f"{k} reaches {money(label_free[k].best_net_value)} after {int(label_free[k].best_N)}" for k in label_free if k != top)
           + ". Signal-adjusted ARR ranks by the chance the contract allows the change × ARR, using the pipeline's own exception signals.",
           "- The priority score answers a different question: which accounts need a closer look because the pattern is unexplained. It leaves ARR out on purpose. "
           "Once review time has a cost, account size matters too, so the score is the right filter for who should be looked at and a poor sorter for who should be looked at first.",
           f"- The oracle, which knows which accounts hold an exception, reaches {money(orc.best_net_value)}. It is an upper bound; the gap to it is what a better score could still add.",
           f"- Reviewing all {len(q)} accounts by hand has an expected net value of {money(net3)} over {A['horizon_years']} years. Past the best stopping point every extra review lowers the total, "
           "so the queue needs a cut-off set by review capacity and account size, not only by tier.", "",
           "Tier summary (core-review accounts):", "", "| Tier | Accounts | Gap ARR | Mean gap ARR | Share with an exception pattern | Expected net value, all accounts |", "|---|---:|---:|---:|---:|---:|"]
    for t, r in tiers.iterrows():
        md.append(f"| {t} | {int(r.accounts)} | {money(r.gap_arr)} | {money(r.mean_gap_arr)} | {r.exception_share:.0%} | {money(r.net_value)} |")
    md += ["", "## 5. What moves the answer", "",
           f"Expected net value of reviewing the first {TOP_N} accounts in signal-adjusted ARR order is {money(base_top)} in the base case. Each input is moved alone between the values shown.", "",
           "![Sensitivity of the net value of the first accounts reviewed](../outputs/economics/fig_sensitivity_tier1.png)", "",
           "| Input | Low | High | Net at low | Net at high |", "|---|---:|---:|---:|---:|"]
    nice = {"p_open_clean": "Contract allows, no exception", "p_open_exception": "Contract allows, exception", "extra_churn": "Extra churn",
            "margin": "Gross margin", "review_hours": "Review hours", "horizon_years": "Horizon (years)", "uplift": "Uplift rate"}
    for r in tor.itertuples():
        md.append(f"| {nice[r.input]} | {r.low_value:g} | {r.high_value:g} | {money(r.net_at_low)} | {money(r.net_at_high)} |")
    names = {"p_open_clean": "the chance the contract allows the change (no exception)", "p_open_exception": "the chance the contract allows the change (exception)",
             "extra_churn": "extra churn", "margin": "gross margin", "review_hours": "review hours", "horizon_years": "the horizon", "uplift": "the uplift rate"}
    lead = [names[k] for k in tor["input"].iloc[:3]]; least = names[tor["input"].iloc[-1]]
    flips = [names[r.input] for r in tor.itertuples() if min(r.net_at_low, r.net_at_high) < 0 < max(r.net_at_low, r.net_at_high)]
    md += ["", f"The largest swings come from {lead[0]}, {lead[1]} and {lead[2]}; {least} matters least. "
           + (f"The sign of the result flips within the tested range for {', '.join(flips)}. " if flips else "")
           + "A pilot should measure the share of reviewed accounts where the change is allowed, the churn that follows, and the real review time (see `docs/PILOT_DESIGN.md`), before any capacity decision.", "",
           "## Limits", "",
           "- The model is a decision framework with assumed inputs. No input is estimated from data, because the synthetic export has no outcomes.",
           "- Churn is modelled as a single extra probability. Real churn depends on contract term, product, notice and the customer relationship.",
           "- Value is measured on the gap ARR only. Reviews can also find errors that are not price gaps.",
           "- The oracle and the exception labels exist only because the data are generated.",
           "- Signal-adjusted ARR comes close to the oracle because the pipeline's signals recover the planted exceptions almost perfectly on this synthetic data (see the validation section of the README). On real data the signals would be noisier and the gap to the oracle larger.", ""]
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "REVIEW_ECONOMICS.md").write_text("\n".join(md))


if __name__ == "__main__":
    main()
