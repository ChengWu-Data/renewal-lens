#!/usr/bin/env python3
"""
Synthetic subscription-billing export generator
================================================
Produces a fully fictional, seeded, transaction-level billing export with the same *structure* a SaaS billing
system produces (one row per subscription term, renewal chains via `Renews` / `Renewed By`, renewal-factor
labels, manual renewal prices, ancillary fee / discount / revenue-share lines, self-serve plans, imported
legacy rows, cancelled terms, dirty labels, duplicate names ...).

Nothing here is derived from any real customer: names, numbers, domains, prices and dates are generated.

Every customer is created from a named *archetype* whose pricing behaviour is planted on purpose. The generator
therefore also writes a ground-truth file, so the analysis pipeline can be tested for recovery:
"does the pipeline put each planted situation into the review bucket and raise the signals it should?"

Usage:  python generate_synthetic_export.py [--out DIR] [--seed N]
"""
import argparse
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

ASOF = pd.Timestamp("2026-11-10")
MONTHS_OF = {"One Month": 1, "One Quarter": 3, "Six Months": 6, "One Year": 12, "Two Years": 24}
LABEL_OF = {v: k for k, v in MONTHS_OF.items()}
FACTOR_LABEL = {"standard": "Standard Uplift (1.0400)", "reduced": "Reduced Uplift (1.0250)"}
FACTOR_PCT = {"standard": 0.04, "reduced": 0.025}
PERSONAL_DOMAINS = ["mail.example", "webmail.example", "personal.example", "inbox.example", "account.example"]

PRODUCTS = [("Data Product A - Core", "P-A"), ("Data Product B - Prices", "P-B"), ("Data Product C - Fundamentals", "P-C"),
            ("Data Product D - Premium Bundle", "P-D"), ("Data Product E - Real-Time", "P-E"), ("Data Product F - Estimates", "P-F")]
PLAN_ITEMS = [("Self-Serve Plan - Starter (plan_{})", "S-ST"), ("Self-Serve Plan - Pro (plan_{})", "S-PR"), ("Self-Serve Plan - Team (plan_{})", "S-TM")]
ADMINS = ["Billing Admin 1", "Billing Admin 2", "Billing Admin 3"]
REPS = ["Sales Rep 1", "Sales Rep 2", "Sales Rep 3", "Sales Rep 4"]
INDUSTRIES = ["ASSET_MANAGEMENT", "CAPITAL_MARKETS", "SOFTWARE", "FINTECH", "BANKING", "CONSULTING", "EDUCATION", "MEDIA", "INSURANCE", "Startup"]
COUNTRIES = ["US"] * 14 + ["CA", "GB", "DE", "AU", "SG", "IN", "FR", "NL"]
SOURCES = ["Web chat", "Inbound form", "Account management", "Partner referral", "Event", "Outbound"]

STEMS = ["Alder", "Brightwater", "Cobalt", "Dunmore", "Elmstead", "Fairhaven", "Granite", "Harlow", "Ironbridge", "Juniper", "Kestrel", "Larkspur",
         "Meridian", "Northgate", "Oakhurst", "Pinecrest", "Quillon", "Redfern", "Stonebrook", "Thistle", "Umber", "Valewood", "Westmark", "Yarrow",
         "Zephyr", "Ashgrove", "Bexley", "Caldera", "Driftwood", "Everly", "Foxglove", "Glenmoor", "Halcyon", "Ivory", "Jasper", "Kingsley", "Lowell",
         "Marlow", "Nettle", "Orchard", "Penrose", "Rowan", "Sable", "Tamarack", "Upland", "Verdant", "Wren", "Yorke"]
SUFFIX = ["Capital", "Analytics", "Partners", "Labs", "Systems", "Research", "Advisors", "Holdings", "Technologies", "Data", "Markets", "Group",
          "Investments", "Quant", "Insights", "Software", "Ventures", "Financial"]
FIRST = ["Ada", "Ben", "Cara", "Dev", "Elena", "Femi", "Gus", "Hana", "Ivo", "June", "Kofi", "Lena", "Milo", "Nora", "Omar", "Pia", "Quinn", "Rhea", "Sven",
         "Tara", "Uri", "Vera", "Wes", "Xia", "Yusuf", "Zoe", "Arlo", "Bria", "Cyrus", "Dara", "Emil", "Faye", "Hugo", "Iris", "Joel", "Kira"]
LAST = ["Abbott", "Barlow", "Castellan", "Dunleavy", "Eskridge", "Fontaine", "Garrity", "Hollis", "Iverson", "Jarrett", "Kessler", "Lindqvist", "Marchetti",
        "Novak", "Okonkwo", "Pennington", "Quarles", "Rasmussen", "Sandoval", "Thackeray", "Ulrich", "Vasquez", "Whitlock", "Yamada", "Zelinski", "Ashby",
        "Brennan", "Calloway", "Delacroix", "Ellington", "Faulkner", "Gallagher"]


class Builder:
    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)
        self.rows, self.truth = [], []
        self.next_txn, self.next_contract, self.next_order = 100000, 410000, 520000
        self.used_names, self.used_ids, self.im_counter = set(), set(), 1000
        self.shared_name_pool = []

    # ---------------------------------------------------------------- identities
    def new_customer_number(self):
        while True:
            n = str(int(self.rng.integers(700000, 799999)))
            if n not in self.used_ids:
                self.used_ids.add(n)
                return n

    def company_name(self):
        tries = 0
        while True:
            tries += 1
            nm = f"{self.rng.choice(STEMS)} {self.rng.choice(SUFFIX)}"
            if tries > 20:                                                  # name space exhausted: add a second stem
                nm = f"{self.rng.choice(STEMS)} {self.rng.choice(STEMS)} {self.rng.choice(SUFFIX)}"
            if nm not in self.used_names:
                self.used_names.add(nm)
                return nm

    def person_name(self):
        tries = 0
        while True:
            tries += 1
            nm = f"{self.rng.choice(FIRST)} {self.rng.choice(LAST)}"
            if tries > 20:
                nm = f"{self.rng.choice(FIRST)} {self.rng.choice(list('ABCDEFGHJKLMNPRSTW'))}. {self.rng.choice(LAST)}"
            if nm not in self.used_names:
                self.used_names.add(nm)
                return nm

    def domain_for(self, name, personal):
        if personal:
            return str(self.rng.choice(PERSONAL_DOMAINS, p=[.62, .12, .12, .08, .06]))
        return name.lower().replace(" ", "").replace("-", "")[:24] + ".example"

    def tid(self):
        self.next_txn += 1
        return f"T{self.next_txn}"

    def cid(self):
        self.next_contract += 1
        return f"C-{self.next_contract}"

    def oid(self):
        self.next_order += 1
        return f"O-{self.next_order}"

    # ---------------------------------------------------------------- lines
    def build_line(self, cust, contract, item, code, start0, months, price0, *, profile="1 Month in Advance", factor=None, factor_from=None,
                   factor_until=None, events=(), cur_manual_pct=None, ren_duration_cur=None, last_end=None, imported_first=False, created_by_first=None,
                   cancel_phantom=False, five_x_at=None, plan_line=False, line_class_first="New", dup_term=None):
        """One subscription line = a chain of terms. Returns the list of transaction ids in order.

        events: list of (term_index, pct): the term with that index starts at a price changed by pct (a manual repricing).
        factor: 'standard' / 'reduced' = the renewal-factor label carried by terms in [factor_from, factor_until).
        cur_manual_pct: the CURRENT term carries a manual renewal price (no factor label) of price*(1+pct).
        """
        rng, m = self.rng, months
        ev = {int(i): float(p) for i, p in events}
        terms, k, price = [], 0, float(price0)
        while True:
            s = start0 + pd.DateOffset(months=k * m)
            e = start0 + pd.DateOffset(months=(k + 1) * m) - pd.Timedelta(days=1)
            if last_end is not None and s > last_end:
                break
            future = last_end is None and s > ASOF
            if future:
                # a generated next term exists only for auto-renewing lines whose renewal is within the creation lead time
                if not (profile == "1 Month in Advance" and (s - ASOF).days <= 29 and k > 0 and not plan_line):
                    break
            has_f = (factor is not None and factor_from is not None and s >= factor_from and (factor_until is None or s < factor_until))
            if k > 0:                                              # price of this term is decided by the previous term's renewal setting
                prev = terms[-1]
                price = prev["ren"]
            if k in ev and k > 0:
                price = round(price * (1 + ev[k]), 2)              # manual repricing, effective at this term's start
                terms[-1]["ren"] = price                           # the previous term's renewal amount carried that manual price
                terms[-1]["manual_ren"] = True
            ren = round(price * (1 + FACTOR_PCT[factor]), 2) if has_f else price
            terms.append(dict(k=k, s=s, e=e, price=price, ren=ren, has_f=has_f, future=future, manual_ren=False))
            if future:
                break
            k += 1
            if len(terms) > 400:
                break
        # the factor changes the price that the NEXT term starts at; manual repricing replaces the planned price
        last_real = [t for t in terms if not t["future"]][-1] if any(not t["future"] for t in terms) else None
        if last_real is not None and cur_manual_pct is not None:
            last_real["ren"] = round(last_real["price"] * (1 + cur_manual_pct), 2)
            last_real["manual_ren"] = True
        if five_x_at is not None:
            for t in terms:
                if t["k"] == five_x_at and t["has_f"]:
                    t["ren"] = round(t["price"] * 5.25, 2)
        ids = [self.tid() for _ in terms]
        order_ids = [self.oid() for _ in terms]
        if imported_first:
            self.im_counter += 1
            ids[0] = f"IMP-{self.im_counter}"
        for i, t in enumerate(terms):
            s, e, price_i = t["s"], t["e"], t["price"]
            k_i = t["k"]
            has_f = t["has_f"]
            ren = t["ren"]
            ren_dur = "Use Renewal Item Default Duration"
            if ren_duration_cur is not None and i == len(terms) - 1 - (1 if t["future"] else 0) and not t["future"]:
                ren_dur = ren_duration_cur
            if rng.random() < 0.18 and s.year <= 2020:
                ren_dur = np.nan
            first = (i == 0)
            auto = (not first) and (profile == "1 Month in Advance") and not plan_line
            if plan_line:
                created = s + pd.Timedelta(hours=int(rng.integers(0, 20)), minutes=int(rng.integers(0, 59)))
                by = "Payment Processor"
            elif first:
                created = s - pd.Timedelta(days=int(rng.integers(0, 14)), hours=int(rng.integers(0, 20)))
                by = created_by_first or str(rng.choice(ADMINS + REPS))
            elif auto:
                created = s - pd.Timedelta(days=int(rng.choice([27, 28, 28, 28, 29])), hours=int(rng.integers(0, 12)))
                by = "Auto-renewal"
            else:
                created = s - pd.Timedelta(days=int(rng.integers(0, 12)))
                by = str(rng.choice(ADMINS))
            if imported_first and first:
                by = "Data Import"
            dur_label = LABEL_OF[m] if not (imported_first and first) else np.nan
            amount = price_i
            inv_pct = 100.0 if (s <= ASOF) else (100.0 if (s - ASOF).days <= 14 and rng.random() < 0.35 else 0.0)
            if (s - ASOF).days > 45 and not t["future"]:
                inv_pct = 0.0
            rec = {
                "Transaction Number": ids[i], "Register": "Main", "Customer": cust["name"], "Contract Number": contract, "Order Number": order_ids[i],
                "Order Date": (s - pd.Timedelta(days=int(rng.integers(0, 10)))).strftime("%Y-%m-%d"), "Item": item, "Item Code": code,
                "Start Date": s.strftime("%Y-%m-%d"), "End Date": e.strftime("%Y-%m-%d"), "Amount": round(amount, 2),
                "MRR": round(amount / m, 2), "ARR": round(amount / m * 12, 2),
                "Renews": ids[i - 1] if i > 0 else np.nan, "Renewed By": ids[i + 1] if i + 1 < len(ids) else np.nan,
                "Class": line_class_first if first else "Renewal", "Term Number": np.nan if (imported_first and first) else k_i + 1,
                "Quantity": 1, "Rate": round(amount, 2), "Invoiced": round(amount * inv_pct / 100, 2), "% Invoiced": inv_pct,
                "Duration": dur_label, "Canceled": False,
                "Renewal Factor": FACTOR_LABEL[factor] if has_f else np.nan, "Renewal Amount": ren, "Renewal Duration": ren_dur,
                "Active": bool(s <= ASOF <= e), "Auto-Renewed": bool(auto), "Auto-Renew Profile": profile,
                "Billing Method": str(rng.choice(["Monthly from Invoice Start Date", "Annually from Invoice Start Date", "All on Invoice Start Date"])),
                "Notes": np.nan, "Sales Rep": cust["rep"], "CRM Deal ID": np.nan,
                "Created": created.strftime("%Y-%m-%d %H:%M:%S"), "Created By": by, "Modified": np.nan, "Recurring": True,
                "Customer Number": cust["id"], "Customer Country": cust["country"], "Customer Business or Individual": cust["market"],
                "Customer Created Date": cust["created_date"] if first and rng.random() < 0.3 else np.nan, "Customer Deal Source": cust["source"],
                "Customer Domain": cust["domain"], "Customer Industry": cust["industry"], "Customer Sales Rep": cust["rep"], "Payment Customer ID": cust["pay_id"],
            }
            if rng.random() < 0.015 and k_i > 0:
                rec["CRM Deal ID"] = int(rng.integers(30_000_000_000, 39_999_999_999))
            if m == 1 and plan_line and rng.random() < 0.02:
                rec["Notes"] = "1 x plan (at $%.2f / month)" % amount
            self.rows.append(rec)
        if dup_term is not None:                                   # same contract, item, dates and amount entered twice
            self.rows.append({**self.rows[-1 - dup_term], "Transaction Number": self.tid(), "Renews": np.nan, "Renewed By": np.nan})
        if cancel_phantom and terms:
            t = terms[-1]
            s = t["e"] + pd.Timedelta(days=1)
            e = s + pd.DateOffset(months=m) - pd.Timedelta(days=1)
            base = dict(self.rows[len(self.rows) - 1 - (1 if dup_term is not None else 0)])
            self.rows.append({**base, "Transaction Number": self.tid(), "Start Date": s.strftime("%Y-%m-%d"), "End Date": e.strftime("%Y-%m-%d"),
                              "Canceled": True, "Active": bool(s <= ASOF <= e), "Renews": ids[-1], "Renewed By": np.nan, "Class": "Renewal",
                              "Term Number": t["k"] + 2, "Auto-Renewed": True, "Created By": "Auto-renewal", "Invoiced": 0.0, "% Invoiced": 0.0,
                              "Created": (s - pd.Timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S")})
        return ids


def make_customer(b, kind, market, personal_domain=False, name=None):
    rng = b.rng
    nm = name or (b.person_name() if market == "Individual" else b.company_name())
    cust = dict(name=nm, id=b.new_customer_number(), market=market, domain=b.domain_for(nm, personal_domain or market == "Individual"),
                industry=str(rng.choice(INDUSTRIES)) if market == "Business" else np.nan, country=str(rng.choice(COUNTRIES)),
                source=str(rng.choice(SOURCES)), rep=str(rng.choice(REPS)), pay_id=np.nan,
                created_date=(ASOF - pd.Timedelta(days=int(rng.integers(100, 3000)))).strftime("%Y-%m-%d"))
    return cust


def rand_start(b, lo, hi):
    lo, hi = pd.Timestamp(lo), pd.Timestamp(hi)
    return lo + pd.Timedelta(days=int(b.rng.integers(0, (hi - lo).days)))


def annual_price(b, small=False):
    if small:
        return float(np.round(b.rng.choice([300, 360, 420, 480, 540, 600, 720, 900]) * b.rng.choice([1, 1, 1.1]), 2))
    return float(np.round(np.exp(b.rng.normal(8.7, 0.75)) / 10) * 10)          # median about $6k, long right tail


def add_truth(b, cust, archetype, bucket, group, legacy, signals="", notes=""):
    b.truth.append(dict(customer_number=cust["id"], archetype=archetype, expected_bucket=bucket, expected_review_group=group,
                        planted_legacy=bool(legacy), planted_signals=signals, notes=notes))


def k_cur(s0, m):
    """Index of the term that covers the export date."""
    k = ((ASOF.year - s0.year) * 12 + ASOF.month - s0.month) // m
    while s0 + pd.DateOffset(months=(k + 1) * m) <= ASOF:
        k += 1
    while k > 0 and s0 + pd.DateOffset(months=k * m) > ASOF:
        k -= 1
    return k


def start_with_renewal_in(b, years, lo=2, hi=29):
    """A start date whose annual renewal falls `lo..hi` days after the export date (so the renewal term has already been generated)."""
    return ASOF + pd.Timedelta(days=int(b.rng.integers(lo, hi + 1))) - pd.DateOffset(years=years)


def current_customer(b, arch, n):
    """Create n current customers of one archetype (a planted pricing situation each)."""
    rng = b.rng
    for _ in range(n):
        a = arch
        market = "Individual" if a == "gap_individual_legacy" else "Business"
        legacy_flag = a in ("gap_legacy", "gap_legacy_multi", "gap_individual_legacy")
        if legacy_flag:
            first_date = rand_start(b, "2016-03-01", "2019-12-01")
            if rng.random() < 0.25:
                first_date = pd.Timestamp("2018-07-01")                    # a shared migration-style date
        elif a == "gap_recent":
            first_date = rand_start(b, "2024-12-15", "2026-09-15")             # a young account: no price history to speak of yet
        else:
            first_date = rand_start(b, "2020-03-01", "2025-09-15")
        personal = market == "Business" and rng.random() < 0.05            # a few Business labels sit on personal e-mail domains
        cust = make_customer(b, a, market, personal)
        if market == "Business" and rng.random() < 0.04:
            cust["market"] = np.nan                                       # a few have no label at all
        elif market == "Business" and rng.random() < 0.03:
            cust["market"] = str(rng.choice(["business", "Buesiness", "Busness"]))   # dirty labels
        elif market == "Individual" and rng.random() < 0.1:
            cust["market"] = "individual"
        contract = b.cid()
        sig, bucket, group = "", "G", "No action"
        m = int(rng.choice([12, 12, 12, 12, 6, 3, 1], p=[.45, .2, .1, .05, .06, .06, .08]))
        if legacy_flag:
            m = int(rng.choice([12, 12, 12, 6, 1], p=[.6, .15, .1, .07, .08]))
        price = annual_price(b, small=(market == "Individual")) / 12 * m
        p12 = price / m * 12
        item, code = PRODUCTS[int(rng.integers(0, len(PRODUCTS)))]
        profile = str(rng.choice(["1 Month in Advance", "Don't Auto-Renew", "Upon Expiration"], p=[.72, .26, .02]))
        kw = dict(profile=profile, imported_first=(legacy_flag and rng.random() < 0.4))
        soon = rng.random() < 0.18                                         # renewal already generated for some lines
        if a in ("gap_legacy", "gap_individual_legacy", "gap_recent") and soon:
            m, kw["profile"] = 12, "1 Month in Advance"
            first_date = start_with_renewal_in(b, int(rng.integers(8, 11)) if legacy_flag else 1)
            price = p12
            kw["imported_first"] = False
        if a in ("gap_legacy", "gap_individual_legacy"):
            bucket, group = "A", "Core review"
            sig = "historical_omission"
            if rng.random() < 0.3 and m == 12:
                kc = k_cur(first_date, m)
                kw["events"] = [(int(rng.integers(1, max(2, kc))), float(rng.choice([0.04, 0.06, 0.08])))]
                sig = "manual_adjustment"
            b.build_line(cust, contract, item, code, first_date, m, price, **kw)
        elif a == "gap_legacy_multi":
            bucket, group, sig = "A", "Core review", "historical_omission"
            for j in range(int(rng.integers(2, 4))):
                it, cd = PRODUCTS[(j + int(rng.integers(0, 3))) % len(PRODUCTS)]
                b.build_line(cust, contract if j < 2 else b.cid(), it, cd, first_date, m, price * float(rng.uniform(.5, 1.4)), **kw)
        elif a == "gap_recent":
            bucket, group, sig = "A", "Core review", "first_term_or_recent"
            b.build_line(cust, contract, item, code, first_date, m, price, **kw)
        elif a == "gap_recently_repriced":
            bucket, group, sig = "A", "Core review", "recently_repriced;manual_adjustment"
            s0 = rand_start(b, "2019-01-01", "2022-06-30")
            kc = k_cur(s0, 12)
            idx = kc if (ASOF - (s0 + pd.DateOffset(months=12 * kc))).days >= 60 else kc - 1
            b.build_line(cust, contract, item, code, s0, 12, p12, events=[(idx, float(rng.choice([0.09, 0.12, 0.15])))], profile=profile)
        elif a == "gap_large_increase":
            bucket, group, sig = "A", "Core review", "large_nonstandard_increase;manual_adjustment"
            s0 = rand_start(b, "2016-06-01", "2021-06-30")
            kc = k_cur(s0, 12)
            b.build_line(cust, contract, item, code, s0, 12, p12, events=[(max(1, kc - int(rng.integers(2, 5))), float(rng.choice([0.12, 0.2, 0.25])))], profile=profile)
        elif a == "gap_discount_ended":
            bucket, group, sig = "A", "Core review", "discount_ended;manual_adjustment"
            s0 = rand_start(b, "2021-01-01", "2023-06-30")
            n_disc = int(rng.integers(1, 3))
            b.build_line(cust, contract, item, code, s0, 12, p12, events=[(n_disc, 0.18)], profile="1 Month in Advance")
            b.build_line(cust, contract, "Discount - Introductory", "D-1", s0, 12, -round(p12 * 0.15, 2),
                         last_end=s0 + pd.DateOffset(years=n_disc - 1), profile="Don't Auto-Renew")
        elif a == "gap_price_decrease":
            bucket, group, sig = "A", "Core review", "price_decrease_in_history"
            b.build_line(cust, contract, item, code, rand_start(b, "2018-01-01", "2022-06-30"), 12, p12, events=[(2, -0.10)], profile=profile)
        elif a == "gap_previously_configured":
            bucket, group, sig = "A", "Core review", "previously_configured"
            s0 = rand_start(b, "2017-01-01", "2020-06-30")
            b.build_line(cust, contract, item, code, s0, 12, p12, factor="standard", factor_from=s0 + pd.DateOffset(years=1),
                         factor_until=s0 + pd.DateOffset(years=3, days=5), profile=profile)
            legacy_flag = s0.year <= 2020
        elif a == "partial_mixed":
            bucket, group, sig = "B", "Core review", "mixed_configuration"
            s0 = rand_start(b, "2018-01-01", "2023-06-30")
            f_from = max(s0, pd.Timestamp("2022-01-01"))
            b.build_line(cust, contract, PRODUCTS[0][0], PRODUCTS[0][1], s0, 12, p12, factor="standard", factor_from=f_from, profile="1 Month in Advance")
            b.build_line(cust, contract if rng.random() < .5 else b.cid(), PRODUCTS[2][0], PRODUCTS[2][1], s0, 12, p12 * .7, profile="1 Month in Advance")
            legacy_flag = s0.year <= 2020
        elif a == "manual_up":
            bucket, group, sig = "C", "Core review", "manual_adjustment"
            s0 = rand_start(b, "2017-06-01", "2024-01-01")
            b.build_line(cust, contract, item, code, s0, 12, p12, cur_manual_pct=float(rng.choice([0.04, 0.06, 0.07, 0.1])), profile="Don't Auto-Renew")
            legacy_flag = s0.year <= 2020
        elif a == "manual_down":
            bucket, group, sig = "C", "Core review", "manual_adjustment"
            b.build_line(cust, contract, item, code, rand_start(b, "2019-06-01", "2024-01-01"), 12, p12, cur_manual_pct=-0.06, profile="Don't Auto-Renew")
        elif a == "term_differs":
            bucket, group, sig = "C", "Core review", "manual_adjustment"
            b.build_line(cust, contract, item, code, rand_start(b, "2019-06-01", "2024-01-01"), 12, p12, ren_duration_cur="One Month", profile="Don't Auto-Renew")
        elif a == "next_has_uplift":
            bucket, group = "E", "No action"
            s0 = start_with_renewal_in(b, int(rng.integers(2, 7)), 3, 27)
            # the current term has no factor; the already-generated next term does
            b.build_line(cust, contract, item, code, s0, 12, p12, factor="standard", factor_from=s0 + pd.DateOffset(years=k_cur(s0, 12) + 1), profile="1 Month in Advance")
            legacy_flag = s0.year <= 2020
        elif a == "ancillary_only":
            bucket, group, sig = "F", "No action", "ancillary_without_factor"
            s0 = rand_start(b, "2021-01-01", "2024-06-01")
            b.build_line(cust, contract, item, code, s0, 12, p12, factor="standard", factor_from=s0, profile=profile)
            b.build_line(cust, contract, "Credit Card Fee", "FEE", s0, 12, round(p12 * 0.027, 2), profile=profile)
            if rng.random() < .5:
                b.build_line(cust, contract, "Revenue Share - Partner", "RS", s0, 12, round(p12 * 0.1, 2), profile=profile)
        elif a == "fully_configured":
            bucket, group = "G", "No action"
            s0 = rand_start(b, "2016-06-01", "2019-12-01") if rng.random() < 0.25 else rand_start(b, "2020-01-01", "2025-06-01")
            fk = "reduced" if rng.random() < 0.25 else "standard"
            f_from = max(s0, pd.Timestamp("2022-01-01"))
            b.build_line(cust, contract, item, code, s0, 12, p12, factor=fk, factor_from=f_from, profile=profile)
            if rng.random() < 0.3:
                b.build_line(cust, contract, "Credit Card Fee", "FEE", s0, 12, round(p12 * 0.027, 2), factor=fk, factor_from=f_from, profile=profile)
            legacy_flag = s0.year <= 2020
        add_truth(b, cust, a, bucket, group, legacy_flag, sig)


def selfserve_customer(b, n):
    rng = b.rng
    for _ in range(n):
        market = str(rng.choice(["Individual", "Business"], p=[.7, .3]))
        cust = make_customer(b, "selfserve", market, personal_domain=(market == "Business" and rng.random() < .5))
        cust["pay_id"] = "pc_" + "".join(rng.choice(list("abcdefghijklmnopqrstuvwxyz0123456789"), 12))
        plan, code = PLAN_ITEMS[int(rng.integers(0, 3))]
        plan = plan.format("".join(rng.choice(list("abcdefghijklmnopqrstuvwxyz0123456789"), 10)))
        s0 = rand_start(b, "2022-01-01", "2026-09-30")
        b.build_line(cust, b.cid(), plan, code, s0, 1, float(rng.choice([49.0, 99.0, 149.0, 199.0])), profile="Don't Auto-Renew", plan_line=True, created_by_first="Payment Processor")
        add_truth(b, cust, "selfserve_plan", "D", "Deferred (Self-serve)", False, "")


def churned_customer(b, n):
    rng = b.rng
    for _ in range(n):
        market = str(rng.choice(["Individual", "Business"], p=[.45, .55]))
        cust = make_customer(b, "churned", market, personal_domain=(market == "Business" and rng.random() < .15))
        for j in range(int(rng.choice([1, 1, 2, 3], p=[.55, .2, .15, .1]))):
            item, code = PRODUCTS[int(rng.integers(0, len(PRODUCTS)))]
            m = int(rng.choice([12, 1, 3, 6], p=[.5, .3, .1, .1]))
            s0 = rand_start(b, "2016-01-15", "2025-03-01")
            # churned = the last term has already ended before the export date (so it can never be a current line)
            n_max = max(1, int(((ASOF - pd.Timedelta(days=8)).year - s0.year) * 12 + (ASOF - pd.Timedelta(days=8)).month - s0.month) // m - 1)
            n_terms = int(rng.integers(1, min(n_max, 6 if m == 12 else 40) + 1))
            last_end = s0 + pd.DateOffset(months=(n_terms - 1) * m)          # start of the last generated term
            fac = ("standard" if rng.random() < .2 else None)
            b.build_line(cust, b.cid(), item, code, s0, m, annual_price(b, small=(market == "Individual")) / 12 * m, factor=fac,
                         factor_from=(s0 + pd.DateOffset(years=1)) if fac else None, last_end=last_end, cancel_phantom=rng.random() < 0.4,
                         profile=str(rng.choice(["1 Month in Advance", "Don't Auto-Renew"], p=[.6, .4])))
        add_truth(b, cust, "churned", "", "Not current", False, "")


def active_term_cancelled_next_renewal(b, n):
    """Current terms remain active; only the following auto-renewal term is cancelled.

    The current, non-cancelled term overlaps the as-of date. `cancel_phantom=True`
    adds a separate cancelled next-term row after that current term. The customer
    therefore remains current and belongs in bucket A when no uplift is configured.
    """
    for _ in range(n):
        cust = make_customer(b, "active_term_cancelled_next_renewal", "Business")
        s0 = ASOF - pd.DateOffset(months=12 * int(b.rng.integers(1, 5))) - pd.Timedelta(days=int(b.rng.integers(5, 25)))
        item, code = PRODUCTS[int(b.rng.integers(0, len(PRODUCTS)))]
        b.build_line(cust, b.cid(), item, code, s0, 12, annual_price(b), last_end=ASOF - pd.Timedelta(days=2),
                     cancel_phantom=True, profile="1 Month in Advance")
        add_truth(
            b, cust, "active_term_cancelled_next_renewal", "A", "Core review", False, "",
            "Current non-cancelled term overlaps the snapshot; only the following renewal term is cancelled."
        )


def consolidated_renewals(b, n):
    """Two lines that renew into one shared next term (a 'consolidated renewal')."""
    rng = b.rng
    for _ in range(n):
        cust = make_customer(b, "consolidated", "Business")
        s0 = rand_start(b, "2019-02-01", "2021-12-01")
        while s0 + pd.DateOffset(years=1) <= ASOF - pd.Timedelta(days=330):
            s0 += pd.DateOffset(years=1)
        contract = b.cid()
        pa = annual_price(b)
        ia = b.build_line(cust, contract, PRODUCTS[0][0], PRODUCTS[0][1], s0, 12, pa, profile="Don't Auto-Renew")
        ib = b.build_line(cust, contract, PRODUCTS[1][0], PRODUCTS[1][1], s0, 12, pa * .6, profile="Don't Auto-Renew")
        # shared next term
        last_a = [r for r in b.rows if r["Transaction Number"] == ia[-1]][0]
        last_b = [r for r in b.rows if r["Transaction Number"] == ib[-1]][0]
        s_next = pd.Timestamp(last_a["End Date"]) + pd.Timedelta(days=1)
        if s_next <= ASOF + pd.Timedelta(days=45):
            nid = b.tid()
            amt = last_a["Amount"] + last_b["Amount"]
            nxt = {**last_a, "Transaction Number": nid, "Start Date": s_next.strftime("%Y-%m-%d"), "End Date": (s_next + pd.DateOffset(years=1) - pd.Timedelta(days=1)).strftime("%Y-%m-%d"),
                   "Amount": amt, "MRR": round(amt / 12, 2), "ARR": amt, "Renews": f"{ia[-1]}|{ib[-1]}", "Renewed By": np.nan, "Class": "Renewal", "Active": bool(s_next <= ASOF),
                   "Term Number": last_a["Term Number"] + 1, "Renewal Amount": amt, "Invoiced": 0.0, "% Invoiced": 0.0, "Created By": "Billing Admin 1"}
            b.rows.append(nxt)
            last_a["Renewed By"] = nid
            last_b["Renewed By"] = nid
        add_truth(b, cust, "consolidated_renewal", "A", "Core review", s0.year <= 2020, "consolidated_renewal")


def dirty_edge_cases(b):
    """Same name under two Customer Numbers; non-numeric Customer IDs; a few duplicate terms; one-time items; 'same as start' durations."""
    rng = b.rng
    # same-name pairs
    for _ in range(10):
        nm = b.company_name()
        for _j in range(2):
            c = make_customer(b, "name_shared", "Business", name=nm)
            s0 = rand_start(b, "2019-03-01", "2024-06-01")
            it, cd = PRODUCTS[int(rng.integers(0, len(PRODUCTS)))]
            b.build_line(c, b.cid(), it, cd, s0, 12, annual_price(b), profile="Don't Auto-Renew")
            add_truth(b, c, "name_shared_pair", "A", "Core review", s0.year <= 2020, "name_used_by_two_customer_numbers")
    # non-numeric customer IDs
    for j in range(14):
        c = make_customer(b, "odd_id", "Business")
        c["id"] = f"SYN-ID-{j + 1:03d}"
        s0 = rand_start(b, "2020-01-01", "2024-06-01")
        it, cd = PRODUCTS[int(rng.integers(0, len(PRODUCTS)))]
        b.build_line(c, b.cid(), it, cd, s0, 12, annual_price(b), profile="Don't Auto-Renew")
        add_truth(b, c, "non_numeric_id", "A", "Core review", False, "non_numeric_customer_number")
    # duplicates, 5x renewal artifact
    for j in range(5):
        c = make_customer(b, "duplicate_term", "Business")
        s0 = rand_start(b, "2021-01-01", "2024-06-01")
        it, cd = PRODUCTS[int(rng.integers(0, len(PRODUCTS)))]
        b.build_line(c, b.cid(), it, cd, s0, 12, annual_price(b), factor="standard", factor_from=s0, dup_term=0, profile="Don't Auto-Renew")
        add_truth(b, c, "duplicate_term", "G", "No action", False, "possible_duplicate_term")
    for j in range(4):
        c = make_customer(b, "five_x", "Business")
        s0 = rand_start(b, "2020-01-01", "2023-01-01")
        it, cd = PRODUCTS[int(rng.integers(0, len(PRODUCTS)))]
        b.build_line(c, b.cid(), it, cd, s0, 12, annual_price(b), factor="standard", factor_from=s0, five_x_at=0, profile="Don't Auto-Renew")
        add_truth(b, c, "five_x_artifact", "G", "No action", False, "renewal_amount_5x")


def finish(b):
    df = pd.DataFrame(b.rows)
    rng = b.rng
    # Modified: not earlier than Created; a share of rows touched in the last days before the export
    created = pd.to_datetime(df["Created"])
    mod = created + pd.to_timedelta(rng.integers(0, 200, len(df)), unit="D")
    mod = mod.clip(upper=ASOF + pd.Timedelta(hours=8))
    recent = rng.random(len(df)) < 0.02
    mod[recent] = ASOF - pd.to_timedelta(rng.integers(0, 40, int(recent.sum())), unit="h")
    df["Modified"] = mod.dt.strftime("%Y-%m-%d %H:%M:%S")
    # Active must follow the date rule on the export date
    s, e = pd.to_datetime(df["Start Date"]), pd.to_datetime(df["End Date"])
    df["Active"] = (s <= ASOF) & (e >= ASOF)
    # blank 'End Date Same as Start Date' style one-time rows are not simulated; keep Recurring True except a few one-time items
    one_time = (df["Item"].str.contains("Fee") & (rng.random(len(df)) < 0.01))
    df.loc[one_time, "Recurring"] = False
    df = df.sample(frac=1.0, random_state=7).reset_index(drop=True)          # export order is arbitrary
    return df


PRIOR_ASOF = pd.Timestamp("2026-10-28")


def prior_snapshot(df):
    """An earlier snapshot of the same system (used for the continuity check): only rows that existed on the earlier date."""
    d = df[pd.to_datetime(df["Created"]) <= PRIOR_ASOF + pd.Timedelta(hours=23, minutes=59)].copy()
    ids = set(d["Transaction Number"])
    d["Renewed By"] = d["Renewed By"].map(lambda v: v if (isinstance(v, str) and all(x in ids for x in v.split("|"))) else np.nan)
    s_, e_ = pd.to_datetime(d["Start Date"]), pd.to_datetime(d["End Date"])
    d["Active"] = (s_ <= PRIOR_ASOF) & (e_ >= PRIOR_ASOF)
    mod = pd.to_datetime(d["Modified"]).clip(upper=PRIOR_ASOF + pd.Timedelta(hours=8))
    d["Modified"] = mod.dt.strftime("%Y-%m-%d %H:%M:%S")
    return d


def generate(seed=20261110):
    b = Builder(seed)
    plan = [("gap_legacy", 30), ("gap_individual_legacy", 18), ("gap_legacy_multi", 10), ("gap_recent", 28), ("gap_recently_repriced", 14), ("gap_large_increase", 8),
            ("gap_discount_ended", 7), ("gap_price_decrease", 6), ("gap_previously_configured", 10), ("partial_mixed", 22), ("manual_up", 16), ("manual_down", 4),
            ("term_differs", 6), ("next_has_uplift", 16), ("ancillary_only", 16), ("fully_configured", 280)]
    for arch, n in plan:
        current_customer(b, arch, n)
    selfserve_customer(b, 150)
    consolidated_renewals(b, 6)
    dirty_edge_cases(b)
    active_term_cancelled_next_renewal(b, 12)
    churned_customer(b, 900)
    df = finish(b)
    truth = pd.DataFrame(b.truth)
    first_year = pd.to_datetime(df["Start Date"]).groupby(df["Customer Number"]).min().dt.year           # tenure as the pipeline defines it: first term of any kind
    truth["planted_legacy"] = truth["customer_number"].map(first_year).le(2020)
    return df, truth


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="../data")
    ap.add_argument("--seed", type=int, default=20261110)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    df, truth = generate(a.seed)
    f = out / "synthetic_billing_export_2026-11-10.csv"
    df.to_csv(f, index=False)
    truth.to_csv(out / "synthetic_ground_truth.csv", index=False)
    prior_snapshot(df).to_csv(out / "synthetic_billing_export_2026-10-28.csv", index=False)
    print(f"{len(df):,} rows x {df.shape[1]} columns, {df['Customer Number'].nunique():,} customers -> {f}")
    print("sha256", hashlib.sha256(f.read_bytes()).hexdigest())
