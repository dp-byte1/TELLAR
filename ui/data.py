"""
TELLAR UI — data loading

Deliberately thin: it hands a raw property-month DataFrame straight to the
Step 4 calculation engine and Step 5 rules engine. The UI does not compute
any financial metric or threshold itself — see engine/calculations.py and
rules/rules_engine.py for that.

`build_portfolio_bundle` is the one function that actually runs the
pipeline, and it doesn't care where the DataFrame came from — the demo CSV
(via `load_demo_portfolio`) and an uploaded file (via data/loader.py,
called from app.py) both end up here. That's the whole point of Step 7:
one engine, two possible sources.
"""

import os
import sys

import pandas as pd
import streamlit as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.calculations import add_property_metrics, build_aggregations  # noqa: E402
from rules.rules_engine import run_rules  # noqa: E402

DATA_PATH = os.path.join(ROOT, "data", "synthetic_portfolio.csv")


@st.cache_data
def build_portfolio_bundle(raw: pd.DataFrame) -> dict:
    """raw -> calculations -> rules -> findings. The single pipeline both
    the demo dataset and any validated upload flow through."""
    metrics = add_property_metrics(raw)
    aggregations = build_aggregations(raw)
    findings, triggers = run_rules(metrics)
    return dict(raw=raw, metrics=metrics, aggregations=aggregations,
                findings=findings, triggers=triggers)


def load_demo_portfolio(data_path=DATA_PATH) -> dict:
    raw = pd.read_csv(data_path)
    return build_portfolio_bundle(raw)
