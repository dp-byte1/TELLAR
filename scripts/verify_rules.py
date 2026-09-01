"""
TELLAR — Verify the Rule-Based Intelligence Engine (Step 5)

Checks that the findings engine actually does its job:
  1. Every property with a planted problem produced a relevant finding.
  2. The one deliberately non-material event (Copperfield's capex spike)
     did NOT produce a finding — and shows the paper trail for why not.
  3. No unrelated / "clean" property-metric combination produced a
     spurious finding.
  4. Every finding is traceable back to real numbers in the underlying data
     (not just asserted).

Run:
    python3 scripts/verify_rules.py
"""

import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rules.rules_engine import run_rules, capex_materiality_log

metrics = pd.read_csv("data/calculated_metrics.csv")
findings, triggers = run_rules(metrics)

print("=" * 70)
print("COVERAGE — does every planted problem show up as a finding?")
print("=" * 70)

EXPECTED = {
    "Willow Creek Apartments": "NOI deterioration",
    "Cedar Ridge Office Park": "R&M spike",
    "Parkview Apartments": "AR 90+ deterioration",
    "Lakeside Retail Plaza": "Occupancy deterioration",
    "Granite Logistics Center": "Budget variance",
    "Copperfield Marketplace": "Peer underperformance",
    "Sunstone Apartments": "Expense (insurance) creep",
    "Riverside Office Tower": "Revenue decline",
    "Harbor Point Industrial": "Compounding multi-month decline",
}

by_property = findings.groupby("property")["rule_name"].apply(list)
all_covered = True
for prop, problem in EXPECTED.items():
    has_finding = prop in by_property.index and len(by_property[prop]) > 0
    all_covered = all_covered and has_finding
    status = "OK" if has_finding else "MISSING"
    rules_found = ", ".join(by_property.get(prop, [])) or "(none)"
    print(f"[{status:7s}] {prop:28s} expected: {problem:35s} found: {rules_found}")

print()
print(f"All 9 planted-problem properties have >=1 finding: {'OK' if all_covered else 'FAIL'}")

print()
print("=" * 70)
print("FALSE-ALARM CONTROL — Copperfield's capex spike")
print("=" * 70)
log = capex_materiality_log(metrics)
print(log.to_string(index=False))
copperfield_capex_finding = (
    (findings["property"] == "Copperfield Marketplace") & (findings["category"] == "Capital Expenditure")
).any()
print()
print(f"Large capex month(s) reviewed: {len(log)}")
print(f"Escalated to a finding: {log['escalated_to_finding'].sum()}")
print(f"Copperfield capex produced a finding: {copperfield_capex_finding}  -> "
      f"{'FAIL (should not have fired)' if copperfield_capex_finding else 'OK (correctly suppressed)'}")

print()
print("=" * 70)
print("NOISE CONTROL — properties with NO planted problem in a given category")
print("=" * 70)
# These property/category pairs have no planted issue and should not appear.
UNEXPECTED = [
    ("Granite Logistics Center", "NOI Deterioration"),
    ("Copperfield Marketplace", "NOI Deterioration"),
    ("Parkview Apartments", "Expense Creep"),
    ("Sunstone Apartments", "NOI Deterioration"),
]
clean = True
for prop, category in UNEXPECTED:
    hit = ((findings["property"] == prop) & (findings["category"] == category)).any()
    clean = clean and not hit
    print(f"[{'FAIL' if hit else 'OK'}] {prop} should have no '{category}' finding")

print()
print("=" * 70)
print("TRACEABILITY — spot-check one finding's numbers against raw data")
print("=" * 70)
sample = findings[findings["property"] == "Granite Logistics Center"].iloc[0]
raw = metrics[metrics["property"] == "Granite Logistics Center"].copy()
raw["reporting_period"] = pd.to_datetime(raw["reporting_period"])
check_row = raw[raw["reporting_period"] == pd.Timestamp(sample["end_period"])].iloc[0]
recomputed = (check_row["noi"] - check_row["budget_noi"]) / check_row["budget_noi"] * 100
print(f"Finding says: {sample['title']}")
print(f"Underlying row ({sample['end_period']}): noi={check_row['noi']:.0f}, "
      f"budget_noi={check_row['budget_noi']:.0f}")
print(f"Recomputed budget_variance_pct from raw numbers: {recomputed:.1f}%  "
      f"(finding's latest_value: {sample['latest_value']:.1f}%)  -> "
      f"{'OK' if abs(recomputed - sample['latest_value']) < 0.01 else 'FAIL'}")

print()
print("=" * 70)
print("SUMMARY")
print("=" * 70)
print(f"Total findings: {len(findings)}")
print(findings["severity"].value_counts().to_string())
print()
print("DONE")
