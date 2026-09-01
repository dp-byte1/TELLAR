"""
TELLAR — Financial Calculation Engine (Step 4)

Turns the raw property-month data into the derived metrics later steps
build on: margins, variances vs. plan, growth rates, trailing trends, and
peer comparisons.

This module only calculates. It does not decide what counts as "notable" —
that judgment (thresholds, alerts) belongs to Step 5 (rule-based
intelligence), which will be built on top of these numbers.
"""

import numpy as np
import pandas as pd


def add_property_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of df with one row per property-month, unchanged, plus
    calculated metric columns appended."""

    df = df.copy()
    df["reporting_period"] = pd.to_datetime(df["reporting_period"])
    df = df.sort_values(["property", "reporting_period"]).reset_index(drop=True)

    # --- profitability & expense ratios (share of total_revenue) ---
    df["noi_margin"] = df["noi"] / df["total_revenue"]
    df["opex_ratio"] = df["total_operating_expenses"] / df["total_revenue"]
    df["pm_ratio"] = df["property_management"] / df["total_revenue"]
    df["rm_ratio"] = df["repairs_maintenance"] / df["total_revenue"]
    df["utilities_ratio"] = df["utilities"] / df["total_revenue"]
    df["insurance_ratio"] = df["insurance"] / df["total_revenue"]
    df["taxes_ratio"] = df["taxes"] / df["total_revenue"]
    df["other_opex_ratio"] = df["other_operating_expenses"] / df["total_revenue"]

    # --- variance vs. plan ---
    df["budget_variance_dollar"] = df["noi"] - df["budget_noi"]
    df["budget_variance_pct"] = df["budget_variance_dollar"] / df["budget_noi"]
    df["forecast_variance_dollar"] = df["noi"] - df["forecast_noi"]
    df["forecast_variance_pct"] = df["forecast_variance_dollar"] / df["forecast_noi"]

    # --- receivables & capex as a share of revenue ---
    df["ar_pct_revenue"] = df["total_ar"] / df["total_revenue"]
    df["ar_90_share"] = np.where(df["total_ar"] > 0, df["ar_90"] / df["total_ar"], 0.0)
    df["capex_pct_revenue"] = df["capex"] / df["total_revenue"]

    # --- month-over-month change, per property ---
    grp = df.groupby("property")
    df["mom_revenue_growth"] = grp["total_revenue"].pct_change()
    df["mom_noi_growth"] = grp["noi"].pct_change()
    df["mom_rm_growth"] = grp["repairs_maintenance"].pct_change()
    df["occupancy_change_pts"] = grp["occupancy"].diff()

    # --- trailing 3-month baseline, per property (prior 3 months, excludes current) ---
    df["trailing_3mo_avg_noi"] = grp["noi"].transform(
        lambda s: s.shift(1).rolling(window=3, min_periods=1).mean()
    )
    df["noi_vs_trailing_pct"] = (
        (df["noi"] - df["trailing_3mo_avg_noi"]) / df["trailing_3mo_avg_noi"]
    )

    # --- peer comparison: same asset type, same month, excluding self ---
    peer = df.groupby(["asset_type", "reporting_period"])["noi_margin"].transform(
        lambda s: (s.sum() - s) / (len(s) - 1) if len(s) > 1 else np.nan
    )
    df["peer_avg_noi_margin"] = peer
    df["noi_margin_vs_peer_pts"] = (df["noi_margin"] - df["peer_avg_noi_margin"]) * 100

    return df


def _rollup(df: pd.DataFrame, group_cols: list, level_name: str) -> pd.DataFrame:
    g = df.groupby(group_cols, as_index=False).agg(
        total_revenue=("total_revenue", "sum"),
        total_operating_expenses=("total_operating_expenses", "sum"),
        noi=("noi", "sum"),
        budget_noi=("budget_noi", "sum"),
        forecast_noi=("forecast_noi", "sum"),
        total_ar=("total_ar", "sum"),
        ar_90=("ar_90", "sum"),
        capex=("capex", "sum"),
        occupancy=("occupancy", "mean"),
        property_count=("property", "nunique"),
    )
    g["noi_margin"] = g["noi"] / g["total_revenue"]
    g["budget_variance_pct"] = (g["noi"] - g["budget_noi"]) / g["budget_noi"]
    g["forecast_variance_pct"] = (g["noi"] - g["forecast_noi"]) / g["forecast_noi"]
    g["ar_90_share"] = g["ar_90"] / g["total_ar"]
    g["level"] = level_name
    return g


def build_aggregations(df: pd.DataFrame) -> pd.DataFrame:
    """Roll the property-level data up to fund-level and whole-portfolio-level
    monthly totals, so later steps can compare a property against its fund
    or the fund against the whole portfolio."""

    df = df.copy()
    df["reporting_period"] = pd.to_datetime(df["reporting_period"])

    fund_level = _rollup(df, ["fund", "reporting_period"], "fund").rename(
        columns={"fund": "name"}
    )

    portfolio_df = df.copy()
    portfolio_df["portfolio"] = "TELLAR Demo Portfolio"
    portfolio_level = _rollup(
        portfolio_df, ["portfolio", "reporting_period"], "portfolio"
    ).rename(columns={"portfolio": "name"})

    cols = [
        "level", "name", "reporting_period", "property_count",
        "total_revenue", "total_operating_expenses", "noi", "noi_margin",
        "budget_noi", "budget_variance_pct", "forecast_noi", "forecast_variance_pct",
        "occupancy", "total_ar", "ar_90", "ar_90_share", "capex",
    ]
    combined = pd.concat([fund_level, portfolio_level], ignore_index=True)[cols]
    combined = combined.sort_values(["level", "name", "reporting_period"]).reset_index(drop=True)
    return combined
