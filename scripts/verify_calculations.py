"""
TELLAR — Verify the Calculation Engine (Step 4)

Independently recomputes a sample of the calculated metrics by hand (using
plain pandas, not the engine module) and checks they match. Also prints the
calculated metrics for the properties with known planted problems, so we can
see the engine actually surfaces them in the numbers.

Run:
    python3 scripts/verify_calculations.py
"""

import pandas as pd

raw = pd.read_csv("data/synthetic_portfolio.csv")
m = pd.read_csv("data/calculated_metrics.csv")
m["reporting_period"] = pd.to_datetime(m["reporting_period"])

print("=" * 70)
print("STRUCTURE")
print("=" * 70)
print(f"Rows in calculated_metrics.csv:  {len(m)}  (raw had {len(raw)})  -> "
      f"{'OK' if len(m) == len(raw) else 'MISMATCH'}")
print(f"Columns: {len(m.columns)}")

print()
print("=" * 70)
print("INDEPENDENT RECOMPUTATION CHECKS (tolerance 1e-6)")
print("=" * 70)
tol = 1e-6

chk = (m["noi_margin"] - m["noi"] / m["total_revenue"]).abs()
print(f"noi_margin = noi / total_revenue          -> max diff {chk.max():.2e}  "
      f"-> {'OK' if (chk <= tol).all() else 'FAIL'}")

chk = (m["opex_ratio"] - m["total_operating_expenses"] / m["total_revenue"]).abs()
print(f"opex_ratio = opex / total_revenue         -> max diff {chk.max():.2e}  "
      f"-> {'OK' if (chk <= tol).all() else 'FAIL'}")

chk = (m["budget_variance_pct"] - (m["noi"] - m["budget_noi"]) / m["budget_noi"]).abs()
print(f"budget_variance_pct = (noi-budget)/budget -> max diff {chk.max():.2e}  "
      f"-> {'OK' if (chk <= tol).all() else 'FAIL'}")

# recompute month-over-month NOI growth independently, per property, and compare
m_sorted = m.sort_values(["property", "reporting_period"])
expected_mom = m_sorted.groupby("property")["noi"].pct_change()
chk = (m_sorted["mom_noi_growth"].reset_index(drop=True)
       - expected_mom.reset_index(drop=True)).abs()
chk_non_na = chk.dropna()
print(f"mom_noi_growth matches independent pct_change() -> max diff "
      f"{chk_non_na.max():.2e}  -> {'OK' if (chk_non_na <= tol).all() else 'FAIL'}")

first_rows = m_sorted.groupby("property", as_index=False).nth(0)
first_month_na = first_rows["mom_noi_growth"].isna().all()
print(f"First month per property has no prior month (NaN growth) -> "
      f"{'OK' if first_month_na else 'FAIL'}")

print()
print("=" * 70)
print("PLANTED-PROBLEM CHECK — do the calculated metrics surface them?")
print("=" * 70)


def show(prop, cols):
    sub = m[m["property"] == prop].sort_values("reporting_period")
    print(f"\n{prop}:")
    print(sub[["reporting_period"] + cols].to_string(index=False))


show("Granite Logistics Center", ["budget_variance_pct"])
show("Cedar Ridge Office Park", ["rm_ratio", "mom_rm_growth"])
show("Harbor Point Industrial", ["noi", "mom_noi_growth", "noi_vs_trailing_pct"])

cop = m[m["property"] == "Copperfield Marketplace"][["reporting_period", "noi_margin_vs_peer_pts"]]
print(f"\nCopperfield Marketplace noi_margin_vs_peer_pts (negative = below its retail peer):")
print(cop.to_string(index=False))

print()
print("=" * 70)
print("AGGREGATIONS SAMPLE")
print("=" * 70)
agg = pd.read_csv("data/portfolio_aggregations.csv")
print(agg[agg["level"] == "portfolio"][
    ["name", "reporting_period", "total_revenue", "noi", "noi_margin", "budget_variance_pct"]
].to_string(index=False))

print()
print("=" * 70)
print("DONE")
print("=" * 70)
