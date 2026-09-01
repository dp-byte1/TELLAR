"""
TELLAR — Run the Rule-Based Intelligence Engine (Step 5)

Reads the calculated metrics from Step 4, runs every rule in
rules/rules_engine.py, and writes out the prioritized findings.

Run (from the Tellar folder):
    python3 scripts/run_rules.py

Outputs:
    data/findings.csv   — one row per finding, prioritized worst-first, with
                           the plain-language explanation and the numbers
                           that support it
"""

import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rules.rules_engine import run_rules

metrics = pd.read_csv("data/calculated_metrics.csv")

findings, triggers = run_rules(metrics)

findings.to_csv("data/findings.csv", index=False)

print(f"data/findings.csv: {len(findings)} findings "
      f"(from {len(triggers)} individual property-month rule triggers)")
print()
print(findings[["severity", "property", "rule_name", "start_period", "end_period", "title"]]
      .to_string(index=False))
