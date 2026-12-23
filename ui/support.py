"""
TELLAR UI: maps each rule to the raw/calculated columns that support it.

This is presentation logic only (which numbers to show for a given finding).
The numbers themselves come entirely from engine/calculations.py.
"""

_CREEP_DOLLAR_COLUMN = {
    "pm_ratio": ("property_management", "Property Management ($)"),
    "rm_ratio": ("repairs_maintenance", "Repairs & Maintenance ($)"),
    "utilities_ratio": ("utilities", "Utilities ($)"),
    "insurance_ratio": ("insurance", "Insurance ($)"),
    "taxes_ratio": ("taxes", "Taxes ($)"),
    "other_opex_ratio": ("other_operating_expenses", "Other Opex ($)"),
}

_RATIO_LABELS = {
    "pm_ratio": "Property Mgmt (% of revenue)",
    "rm_ratio": "R&M (% of revenue)",
    "utilities_ratio": "Utilities (% of revenue)",
    "insurance_ratio": "Insurance (% of revenue)",
    "taxes_ratio": "Taxes (% of revenue)",
    "other_opex_ratio": "Other Opex (% of revenue)",
}

SUPPORTING_COLUMNS = {
    "noi_decline": (["total_revenue", "total_operating_expenses", "noi"],
                     ["Total Revenue", "Total Opex", "NOI"]),
    "revenue_decline": (["rental_income", "other_income", "total_revenue"],
                         ["Rental Income", "Other Income", "Total Revenue"]),
    "budget_variance": (["noi", "budget_noi", "budget_variance_pct"],
                         ["Actual NOI", "Budget NOI", "Variance"]),
    "rm_spike": (["repairs_maintenance", "rm_ratio"],
                 ["Repairs & Maintenance ($)", "R&M (% of revenue)"]),
    "occupancy_decline": (["occupancy"], ["Occupancy"]),
    "ar90_deterioration": (["ar_30", "ar_60", "ar_90", "total_ar"],
                            ["30-Day AR", "60-Day AR", "90+ Day AR", "Total AR"]),
    "peer_underperformance": (["noi_margin", "peer_avg_noi_margin", "noi_margin_vs_peer_pts"],
                               ["NOI Margin", "Peer Avg NOI Margin", "Gap (pts)"]),
    "large_capex_event": (["capex", "capex_pct_revenue", "noi_margin"],
                           ["Capex ($)", "Capex (% of revenue)", "NOI Margin"]),
}

for _ratio_col, (_dollar_col, _dollar_label) in _CREEP_DOLLAR_COLUMN.items():
    SUPPORTING_COLUMNS[f"{_ratio_col}_creep"] = (
        [_dollar_col, _ratio_col],
        [_dollar_label, _RATIO_LABELS[_ratio_col]],
    )


def supporting_columns_for(rule_id):
    """Returns (columns, labels) for the given rule id, or a sensible default."""
    return SUPPORTING_COLUMNS.get(rule_id, (["noi"], ["NOI"]))


# Categories whose finding "value" is already in percentage points rather
# than a percent change.
POINTS_CATEGORIES = {"Occupancy Deterioration", "Peer Comparison"}


def magnitude_label(category, value):
    """A short, bold headline figure for a finding row, e.g. '-15.3%' or
    '-6.7 pts'. Purely a display transform of the rule's own `latest_value`."""
    if value is None or value != value:
        return "n/a"
    if category in POINTS_CATEGORIES:
        return f"{value:+.1f} pts"
    if abs(value) >= 100:
        return f"{value:+.0f}%"
    return f"{value:+.1f}%"
