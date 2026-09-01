"""
TELLAR — Synthetic Portfolio Data Verification (Step 3)

Programmatically checks the generated dataset for structural integrity,
financial consistency, and the presence/plausibility of planted problems.

Run:
    python3 scripts/verify_synthetic_data.py
"""

import pandas as pd

df = pd.read_csv("data/synthetic_portfolio.csv")

print("=" * 70)
print("STRUCTURE")
print("=" * 70)
print(f"Total records:        {len(df)}")
print(f"Properties:           {df['property'].nunique()}")
print(f"Funds:                {df['fund'].nunique()}")
print(f"Reporting periods:    {df['reporting_period'].nunique()}")
print(f"Asset types:          {sorted(df['asset_type'].unique())}")
print(f"Date range:           {df['reporting_period'].min()} to {df['reporting_period'].max()}")

expected_rows = df["property"].nunique() * df["reporting_period"].nunique()
print(f"Expected rows (properties x months): {expected_rows}  ->  {'OK' if expected_rows == len(df) else 'MISMATCH'}")

print()
print("=" * 70)
print("DATA QUALITY")
print("=" * 70)
missing = df.isna().sum().sum()
print(f"Missing values:       {missing}  ->  {'OK' if missing == 0 else 'FAIL'}")

dupes = df.duplicated(subset=["property", "reporting_period"]).sum()
print(f"Duplicate property/month rows: {dupes}  ->  {'OK' if dupes == 0 else 'FAIL'}")

dates_valid = pd.to_datetime(df["reporting_period"], errors="coerce").notna().all()
print(f"All dates valid:      {dates_valid}  ->  {'OK' if dates_valid else 'FAIL'}")

occ_ok = df["occupancy"].between(0.5, 1.0).all()
print(f"Occupancy in [0.5, 1.0]: {occ_ok}  ->  {'OK' if occ_ok else 'FAIL'}")

ar_ok = (df["ar_30"] >= 0).all() and (df["ar_60"] >= 0).all() and (df["ar_90"] >= 0).all()
print(f"AR aging buckets non-negative: {ar_ok}  ->  {'OK' if ar_ok else 'FAIL'}")

print()
print("=" * 70)
print("FINANCIAL CONSISTENCY (tolerance 1 cent for rounding)")
print("=" * 70)
tol = 0.01

chk_rev = (df["total_revenue"] - (df["rental_income"] + df["other_income"])).abs()
print(f"total_revenue = rental_income + other_income  ->  "
      f"max diff {chk_rev.max():.4f}  ->  {'OK' if (chk_rev <= tol).all() else 'FAIL'}")

opex_components = (df["property_management"] + df["repairs_maintenance"] + df["utilities"]
                    + df["insurance"] + df["taxes"] + df["other_operating_expenses"])
chk_opex = (df["total_operating_expenses"] - opex_components).abs()
print(f"total_operating_expenses = sum of expense lines  ->  "
      f"max diff {chk_opex.max():.4f}  ->  {'OK' if (chk_opex <= tol).all() else 'FAIL'}")

chk_noi = (df["noi"] - (df["total_revenue"] - df["total_operating_expenses"])).abs()
print(f"noi = total_revenue - total_operating_expenses  ->  "
      f"max diff {chk_noi.max():.4f}  ->  {'OK' if (chk_noi <= tol).all() else 'FAIL'}")

chk_ar = (df["total_ar"] - (df["ar_30"] + df["ar_60"] + df["ar_90"])).abs()
print(f"total_ar = ar_30 + ar_60 + ar_90  ->  "
      f"max diff {chk_ar.max():.4f}  ->  {'OK' if (chk_ar <= tol).all() else 'FAIL'}")

print()
print("=" * 70)
print("PLANTED PROBLEM DIAGNOSTICS (Jan vs Dec / peer comparisons)")
print("=" * 70)


def jan_dec(prop, col):
    s = df[df["property"] == prop].sort_values("reporting_period")[col]
    return s.iloc[0], s.iloc[-1]


def pct_change(a, b):
    return (b - a) / a * 100


j, d = jan_dec("Willow Creek Apartments", "noi")
print(f"1. Willow Creek NOI deterioration:      Jan {j:,.0f} -> Dec {d:,.0f}  ({pct_change(j, d):+.1f}%)")

cr = df[df["property"] == "Cedar Ridge Office Park"].sort_values("reporting_period")
h1 = cr["repairs_maintenance"].iloc[:6].mean()
h2 = cr["repairs_maintenance"].iloc[6:].mean()
print(f"2. Cedar Ridge R&M step change:          H1 avg {h1:,.0f} -> H2 avg {h2:,.0f}  ({pct_change(h1, h2):+.1f}%)")

j, d = jan_dec("Parkview Apartments", "ar_90")
print(f"3. Parkview 90+ AR deterioration:        Jan {j:,.0f} -> Dec {d:,.0f}  ({pct_change(j, d):+.1f}%)")

j, d = jan_dec("Lakeside Retail Plaza", "occupancy")
print(f"4. Lakeside occupancy deterioration:     Jan {j:.1%} -> Dec {d:.1%}  ({(d - j) * 100:+.1f} pts)")

gl = df[df["property"] == "Granite Logistics Center"]
var = pct_change(gl["budget_noi"], gl["noi"]).mean()
print(f"5. Granite actual vs budget NOI:         avg variance {var:+.1f}% (actual vs budget)")

retail = df[df["asset_type"] == "Retail"].groupby("property").apply(
    lambda g: (g["noi"].sum() / g["total_revenue"].sum()) * 100, include_groups=False
)
print(f"6. Retail NOI margin by property (peer comparison):")
for name, margin in retail.items():
    print(f"      {name}: {margin:.1f}%")

j, d = jan_dec("Sunstone Apartments", "insurance")
print(f"7. Sunstone insurance creep:             Jan {j:,.0f} -> Dec {d:,.0f}  ({pct_change(j, d):+.1f}%)")

j, d = jan_dec("Riverside Office Tower", "rental_income")
print(f"8. Riverside revenue decline:            Jan {j:,.0f} -> Dec {d:,.0f}  ({pct_change(j, d):+.1f}%)")

hp = df[df["property"] == "Harbor Point Industrial"].sort_values("reporting_period")
mom = hp["noi"].pct_change().dropna() * 100
j, d = jan_dec("Harbor Point Industrial", "noi")
print(f"9. Harbor Point compounding decline:     Jan {j:,.0f} -> Dec {d:,.0f}  ({pct_change(j, d):+.1f}% cumulative, "
      f"worst single MoM move {mom.min():+.1f}%)")

cf = df[df["property"] == "Copperfield Marketplace"].sort_values("reporting_period")
print(f"10. Copperfield capex false-alarm:       capex by month -> "
      f"{[f'{v:,.0f}' for v in cf['capex'].tolist()]}")
print(f"    Copperfield NOI margin stayed flat despite capex spike: "
      f"{(cf['noi'] / cf['total_revenue'] * 100).round(1).tolist()}")

print()
print("=" * 70)
print("DONE")
print("=" * 70)
