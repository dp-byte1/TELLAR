"""
TELLAR — Verify the Streamlit UI's data (Step 6)

The UI (ui/data.py) recomputes findings live from the raw CSV using the
same engine/rules modules as scripts/run_rules.py, rather than reading
data/findings.csv directly. This script proves those two paths agree, and
spot-checks the portfolio-level numbers shown in the "Portfolio Health"
cards against the aggregations file.

Run:
    python3 scripts/verify_ui.py
"""

import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ui.data import DATA_PATH, build_portfolio_bundle

print("=" * 70)
print("UI DATA PATH vs. data/findings.csv")
print("=" * 70)

ui_data = build_portfolio_bundle(pd.read_csv(DATA_PATH))
ui_findings = ui_data["findings"]
csv_findings = pd.read_csv("data/findings.csv")

print(f"UI-computed findings:  {len(ui_findings)}")
print(f"data/findings.csv:     {len(csv_findings)}")

compare_cols = ["property", "rule_id", "severity", "months_active", "title"]
ui_key = ui_findings[compare_cols].reset_index(drop=True).astype(str)
csv_key = csv_findings[compare_cols].reset_index(drop=True).astype(str)
match = ui_key.equals(csv_key)
print(f"Row-for-row identical (property, rule, severity, months_active, title): "
      f"{'OK' if match else 'FAIL'}")

print()
print("=" * 70)
print("PORTFOLIO HEALTH CARDS vs. data/portfolio_aggregations.csv")
print("=" * 70)
agg = pd.read_csv("data/portfolio_aggregations.csv")
portfolio = agg[agg["level"] == "portfolio"].sort_values("reporting_period")
latest, first = portfolio.iloc[-1], portfolio.iloc[0]

checks = {
    "Total Revenue (latest)": (latest["total_revenue"], 4_091_840.98),
    "NOI (latest)": (latest["noi"], 2_697_783.10),
    "NOI Margin (latest)": (round(latest["noi_margin"] * 100, 1), 65.9),
    "Budget Variance (latest)": (round(latest["budget_variance_pct"] * 100, 1), -2.6),
    "Occupancy (latest)": (round(latest["occupancy"] * 100, 1), 92.6),
}
for label, (actual, shown_on_screen) in checks.items():
    ok = abs(actual - shown_on_screen) < 0.05
    print(f"[{'OK' if ok else 'FAIL'}] {label}: file={actual}  UI screenshot={shown_on_screen}")

print()
print("=" * 70)
print("SUPPORTING-NUMBERS TABLE — Harbor Point Industrial NOI Decline finding")
print("=" * 70)
metrics = ui_data["metrics"]
hp = metrics[metrics["property"] == "Harbor Point Industrial"].sort_values("reporting_period")
jan_noi, dec_noi = hp["noi"].iloc[0], hp["noi"].iloc[-1]
print(f"Jan 2024 NOI: {jan_noi:.2f}  (UI table showed 259056.75)  -> "
      f"{'OK' if abs(jan_noi - 259056.75) < 0.01 else 'FAIL'}")
print(f"Dec 2024 NOI: {dec_noi:.2f}  (UI table showed 219505.26)  -> "
      f"{'OK' if abs(dec_noi - 219505.26) < 0.01 else 'FAIL'}")

print()
print("DONE")
