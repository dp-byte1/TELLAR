"""
TELLAR — Synthetic Portfolio Data Generator (Step 3)

Generates a fictional, internally-consistent 12-month real estate portfolio
dataset with realistic financial relationships and deliberately planted
performance problems for the analysis engine to discover later.

Run:
    python3 scripts/generate_synthetic_data.py

Outputs:
    data/synthetic_portfolio.csv
    data/synthetic_portfolio.xlsx
"""

import numpy as np
import pandas as pd

RNG = np.random.default_rng(42)

MONTHS = pd.date_range("2024-01-31", "2024-12-31", freq="ME")
N_MONTHS = len(MONTHS)


def linspace_trend(start, end, n=N_MONTHS):
    return np.linspace(start, end, n)


def noise(n, sd, rng=RNG):
    return rng.normal(1.0, sd, n)


# ---------------------------------------------------------------------------
# Property roster
# ---------------------------------------------------------------------------
# Baseline monthly rental income / other income are for a stabilized month
# with the property at its "base_occ" occupancy. Expense ratios are baseline
# shares of total_revenue for that asset type.

PROPERTIES = [
    dict(property="Sunstone Apartments", fund="Meridian Growth Fund I",
         asset_type="Multifamily", location="Austin, TX",
         base_rent=850_000, base_other=25_000, base_occ=0.94,
         pm=0.040, rm=0.100, util=0.070, ins=0.030, tax=0.100, other=0.040),
    dict(property="Harbor Point Industrial", fund="Meridian Growth Fund I",
         asset_type="Industrial", location="Savannah, GA",
         base_rent=310_000, base_other=5_000, base_occ=0.96,
         pm=0.025, rm=0.030, util=0.020, ins=0.015, tax=0.070, other=0.015),
    dict(property="Cedar Ridge Office Park", fund="Meridian Growth Fund I",
         asset_type="Office", location="Denver, CO",
         base_rent=420_000, base_other=10_000, base_occ=0.91,
         pm=0.035, rm=0.060, util=0.080, ins=0.025, tax=0.120, other=0.030),
    dict(property="Willow Creek Apartments", fund="Meridian Income Fund II",
         asset_type="Multifamily", location="Charlotte, NC",
         base_rent=620_000, base_other=18_000, base_occ=0.93,
         pm=0.040, rm=0.100, util=0.070, ins=0.030, tax=0.100, other=0.040),
    dict(property="Lakeside Retail Plaza", fund="Meridian Income Fund II",
         asset_type="Retail", location="Tampa, FL",
         base_rent=280_000, base_other=8_000, base_occ=0.94,
         pm=0.030, rm=0.050, util=0.040, ins=0.020, tax=0.090, other=0.025),
    dict(property="Granite Logistics Center", fund="Meridian Income Fund II",
         asset_type="Industrial", location="Columbus, OH",
         base_rent=390_000, base_other=6_000, base_occ=0.97,
         pm=0.025, rm=0.030, util=0.020, ins=0.015, tax=0.070, other=0.015),
    dict(property="Parkview Apartments", fund="Meridian Value Fund III",
         asset_type="Multifamily", location="Phoenix, AZ",
         base_rent=540_000, base_other=15_000, base_occ=0.92,
         pm=0.040, rm=0.100, util=0.070, ins=0.030, tax=0.100, other=0.040),
    dict(property="Riverside Office Tower", fund="Meridian Value Fund III",
         asset_type="Office", location="Nashville, TN",
         base_rent=510_000, base_other=12_000, base_occ=0.90,
         pm=0.035, rm=0.060, util=0.080, ins=0.025, tax=0.120, other=0.030),
    dict(property="Copperfield Marketplace", fund="Meridian Value Fund III",
         asset_type="Retail", location="Raleigh, NC",
         base_rent=245_000, base_other=7_000, base_occ=0.93,
         pm=0.030, rm=0.050, util=0.040, ins=0.020, tax=0.090, other=0.025),
]

rows = []

for p in PROPERTIES:
    n = N_MONTHS
    name = p["property"]

    # ---- baseline trends (flat, with small realistic noise) ----
    rent_mult = noise(n, 0.010)
    occ_mult = noise(n, 0.006)
    pm_ratio = np.full(n, p["pm"]) * noise(n, 0.03)
    rm_ratio = np.full(n, p["rm"]) * noise(n, 0.04)
    util_ratio = np.full(n, p["util"]) * noise(n, 0.04)
    ins_ratio = np.full(n, p["ins"]) * noise(n, 0.02)
    tax_ratio = np.full(n, p["tax"]) * noise(n, 0.01)
    other_ratio = np.full(n, p["other"]) * noise(n, 0.05)
    occ_level = np.full(n, p["base_occ"])
    extra_other_opex_pct = np.zeros(n)
    capex_pct = np.abs(RNG.normal(0.010, 0.006, n))
    ar_total_pct = np.full(n, 0.030) * noise(n, 0.08)
    ar90_share = np.full(n, 0.15) * noise(n, 0.10)
    ar60_share = np.full(n, 0.30) * noise(n, 0.08)

    # ---- planted problems ----

    if name == "Willow Creek Apartments":
        # Problem 1: clear NOI deterioration (softening rent + rising R&M/utilities)
        rent_mult *= linspace_trend(1.00, 0.965, n)
        rm_ratio = linspace_trend(p["rm"], p["rm"] * 1.28, n) * noise(n, 0.03)
        util_ratio = linspace_trend(p["util"], p["util"] * 1.12, n) * noise(n, 0.03)

    if name == "Cedar Ridge Office Park":
        # Problem 2: step-change repairs & maintenance increase (roof/HVAC failure, month 7+)
        rm_step = np.array([p["rm"]] * 6 + [p["rm"] * 1.32] * 6)
        rm_ratio = rm_step * noise(n, 0.04)

    if name == "Parkview Apartments":
        # Problem 3: material deterioration in 90+ day AR, concentrated in H2
        ar90_share = np.array([0.14, 0.15, 0.15, 0.16, 0.17, 0.22,
                                0.28, 0.33, 0.38, 0.42, 0.45, 0.47]) * noise(n, 0.05)
        ar_total_pct = linspace_trend(0.030, 0.037, n) * noise(n, 0.05)

    if name == "Lakeside Retail Plaza":
        # Problem 4: occupancy deterioration (anchor tenant departure around mid-year)
        occ_level = np.array([0.940, 0.938, 0.935, 0.930, 0.925, 0.910,
                               0.895, 0.885, 0.880, 0.877, 0.875, 0.873])
        rent_mult *= (occ_level / p["base_occ"])

    if name == "Granite Logistics Center":
        # Problem 5: actual NOI materially below an optimistic, unrevised budget
        # (handled below when computing budget_noi)
        pass

    if name == "Copperfield Marketplace":
        # Problem 6: chronic underperformance vs. retail peer (legacy ground-lease load)
        extra_other_opex_pct = np.full(n, 0.14) * noise(n, 0.05)
        # Problem 10: one-off, non-material capex spike (planned parking lot repaving)
        capex_pct = capex_pct.copy()
        capex_pct[5] = 0.55  # June: large capex dollars, but capex sits outside NOI

    if name == "Sunstone Apartments":
        # Problem 7: recurring expense (insurance) creeping up steadily all year
        ins_ratio = linspace_trend(p["ins"], p["ins"] * 1.15, n) * noise(n, 0.02)

    if name == "Riverside Office Tower":
        # Problem 8: revenue decline that becomes significant only over time
        rent_mult *= linspace_trend(1.00, 0.89, n)

    if name == "Harbor Point Industrial":
        # Problem 9: small, easy-to-dismiss monthly declines that compound badly
        decay = np.array([0.984 ** i for i in range(n)])
        rent_mult *= decay

    # ---- assemble financials ----
    rental_income = p["base_rent"] * (occ_level / p["base_occ"]) * rent_mult
    other_income = p["base_other"] * noise(n, 0.06)
    total_revenue = rental_income + other_income

    property_management = total_revenue * pm_ratio
    repairs_maintenance = total_revenue * rm_ratio
    utilities = total_revenue * util_ratio
    insurance = total_revenue * ins_ratio
    taxes = total_revenue * tax_ratio
    other_operating_expenses = total_revenue * (other_ratio + extra_other_opex_pct)
    total_operating_expenses = (property_management + repairs_maintenance + utilities
                                 + insurance + taxes + other_operating_expenses)

    noi = total_revenue - total_operating_expenses

    if name == "Granite Logistics Center":
        # Budget built on rosier occupancy/expense assumptions, fixed at start of year
        optimistic_revenue = p["base_rent"] * 1.08 + p["base_other"] * 1.15
        optimistic_opex_ratio = (p["pm"] + p["rm"] + p["util"] + p["ins"] + p["tax"] + p["other"]) * 0.72
        budget_noi = np.full(n, optimistic_revenue * (1 - optimistic_opex_ratio))
    else:
        budget_noi = noi * noise(n, 0.035)

    forecast_noi = noi * noise(n, 0.025)

    total_ar = total_revenue * ar_total_pct
    ar_90 = total_ar * ar90_share
    ar_60 = total_ar * ar60_share
    ar_30 = total_ar - ar_60 - ar_90

    capex = total_revenue * capex_pct

    for i in range(n):
        rows.append(dict(
            fund=p["fund"],
            property=name,
            asset_type=p["asset_type"],
            location=p["location"],
            reporting_period=MONTHS[i].strftime("%Y-%m-%d"),
            rental_income=round(rental_income[i], 2),
            other_income=round(other_income[i], 2),
            total_revenue=round(total_revenue[i], 2),
            property_management=round(property_management[i], 2),
            repairs_maintenance=round(repairs_maintenance[i], 2),
            utilities=round(utilities[i], 2),
            insurance=round(insurance[i], 2),
            taxes=round(taxes[i], 2),
            other_operating_expenses=round(other_operating_expenses[i], 2),
            total_operating_expenses=round(total_operating_expenses[i], 2),
            noi=round(noi[i], 2),
            budget_noi=round(budget_noi[i], 2),
            forecast_noi=round(forecast_noi[i], 2),
            occupancy=round(occ_level[i], 4),
            total_ar=round(total_ar[i], 2),
            ar_30=round(ar_30[i], 2),
            ar_60=round(ar_60[i], 2),
            ar_90=round(ar_90[i], 2),
            capex=round(capex[i], 2),
        ))

df = pd.DataFrame(rows)

# ---------------------------------------------------------------------------
# Enforce exact consistency after rounding (rounding can introduce
# penny-level drift — recompute the derived totals from the rounded inputs
# so the dataset is exactly internally consistent, not just approximately).
# ---------------------------------------------------------------------------
df["total_revenue"] = (df["rental_income"] + df["other_income"]).round(2)
df["total_operating_expenses"] = (
    df["property_management"] + df["repairs_maintenance"] + df["utilities"]
    + df["insurance"] + df["taxes"] + df["other_operating_expenses"]
).round(2)
df["noi"] = (df["total_revenue"] - df["total_operating_expenses"]).round(2)
df["total_ar"] = (df["ar_30"] + df["ar_60"] + df["ar_90"]).round(2)

df = df.sort_values(["fund", "property", "reporting_period"]).reset_index(drop=True)

df.to_csv("data/synthetic_portfolio.csv", index=False)
df.to_excel("data/synthetic_portfolio.xlsx", index=False, sheet_name="portfolio_data")

print(f"Generated {len(df)} rows across {df['property'].nunique()} properties, "
      f"{df['fund'].nunique()} funds, {df['reporting_period'].nunique()} months.")
