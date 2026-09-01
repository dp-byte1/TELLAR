"""
TELLAR — Run the Calculation Engine (Step 4)

Reads the synthetic portfolio data, runs it through engine/calculations.py,
and writes out the derived metrics.

Run (from the Tellar folder):
    python3 scripts/run_calculations.py

Outputs:
    data/calculated_metrics.csv        — one row per property per month, with
                                          margins, variances, growth rates,
                                          trailing trends, and peer comparisons
    data/portfolio_aggregations.csv    — fund-level and portfolio-level
                                          monthly rollups
"""

import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine.calculations import add_property_metrics, build_aggregations

df = pd.read_csv("data/synthetic_portfolio.csv")

metrics = add_property_metrics(df)
aggregations = build_aggregations(df)

metrics.to_csv("data/calculated_metrics.csv", index=False)
aggregations.to_csv("data/portfolio_aggregations.csv", index=False)

print(f"data/calculated_metrics.csv:     {len(metrics)} rows, {len(metrics.columns)} columns")
print(f"data/portfolio_aggregations.csv: {len(aggregations)} rows "
      f"({aggregations['level'].value_counts().to_dict()})")
