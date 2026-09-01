"""
TELLAR — Rule-Based Intelligence Engine (Step 5)

Looks at the metrics produced by engine/calculations.py and decides which
ones deserve attention. This is the layer that turns numbers into Findings:
plain-language statements of what changed, why it matters, and what to
check next — each one traceable back to the exact calculated metric and
threshold that triggered it.

No AI is used here. Every rule is a plain, explainable threshold on a
calculated metric. Thresholds were chosen by checking them against the
full portfolio's actual month-to-month noise, so ordinary variation does
not trip an alert (see scripts/verify_rules.py).

Pipeline for every finding: Data -> Calculation -> Rule -> Finding -> Explanation.
"""

import numpy as np
import pandas as pd

RULES = {}


def register(rule_id, name, category):
    def deco(fn):
        RULES[rule_id] = dict(id=rule_id, name=name, category=category, fn=fn)
        return fn
    return deco


def _since_start_pct(df, col, group_col="property"):
    """(value_t / value_at_first_month - 1) * 100, per property."""
    return df.groupby(group_col)[col].transform(lambda s: s / s.iloc[0] - 1) * 100


def _diff_since_start(df, col, group_col="property"):
    """value_t - value_at_first_month, per property (for point-based metrics)."""
    return df.groupby(group_col)[col].transform(lambda s: s - s.iloc[0])


def _severity(value, medium_at, high_at, direction="below"):
    """direction='below': more negative is worse. 'above': larger is worse."""
    if pd.isna(value):
        return None
    if direction == "below":
        if value <= high_at:
            return "High"
        if value <= medium_at:
            return "Medium"
        return None
    else:
        if value >= high_at:
            return "High"
        if value >= medium_at:
            return "Medium"
        return None


# ---------------------------------------------------------------------------
# Rules
# ---------------------------------------------------------------------------

@register("noi_decline", "NOI Decline Since Start of Period", "NOI Deterioration")
def rule_noi_decline(df):
    value = _since_start_pct(df, "noi")
    trigger = value <= -8
    severity = value.apply(lambda v: _severity(v, medium_at=-8, high_at=-15))
    return trigger, value, severity


@register("revenue_decline", "Revenue Decline Since Start of Period", "Revenue Deterioration")
def rule_revenue_decline(df):
    value = _since_start_pct(df, "total_revenue")
    trigger = value <= -8
    severity = value.apply(lambda v: _severity(v, medium_at=-8, high_at=-15))
    return trigger, value, severity


@register("budget_variance", "Actual NOI Below Budget", "Budget Variance")
def rule_budget_variance(df):
    value = df["budget_variance_pct"] * 100
    trigger = value <= -10
    severity = value.apply(lambda v: _severity(v, medium_at=-10, high_at=-15))
    return trigger, value, severity


@register("rm_spike", "Repairs & Maintenance Spike", "Expense Spike")
def rule_rm_spike(df):
    value = df["mom_rm_growth"] * 100
    trigger = value >= 25
    severity = value.apply(lambda v: _severity(v, medium_at=25, high_at=40, direction="above"))
    return trigger, value, severity


@register("occupancy_decline", "Occupancy Decline Since Start of Period", "Occupancy Deterioration")
def rule_occupancy_decline(df):
    value = _diff_since_start(df, "occupancy") * 100  # percentage points
    trigger = value <= -4
    severity = value.apply(lambda v: _severity(v, medium_at=-4, high_at=-8))
    return trigger, value, severity


@register("ar90_deterioration", "90+ Day Receivables Growing", "AR Aging")
def rule_ar90_deterioration(df):
    value = _since_start_pct(df, "ar_90")
    trigger = value >= 100
    severity = value.apply(lambda v: _severity(v, medium_at=100, high_at=200, direction="above"))
    return trigger, value, severity


@register("peer_underperformance", "Underperforming Asset-Type Peers", "Peer Comparison")
def rule_peer_underperformance(df):
    value = df["noi_margin_vs_peer_pts"]
    trigger = value <= -8
    severity = value.apply(lambda v: _severity(v, medium_at=-8, high_at=-15))
    return trigger, value, severity


EXPENSE_CREEP_COLUMNS = {
    "pm_ratio": "Property management",
    "rm_ratio": "Repairs & maintenance",
    "utilities_ratio": "Utilities",
    "insurance_ratio": "Insurance",
    "taxes_ratio": "Taxes",
    "other_opex_ratio": "Other operating expenses",
}


def _make_expense_creep_rule(col):
    def rule_fn(df):
        since_start = _since_start_pct(df, col)
        # A step-change spike (one big jump) is a different problem from a
        # gradual creep — exclude it here so it isn't double-counted with
        # a dedicated spike rule (e.g. rm_spike).
        max_single_month_move = df.groupby("property")[col].transform(
            lambda s: s.pct_change().abs().max()
        )
        is_gradual = max_single_month_move < 0.20
        trigger = (since_start >= 12) & is_gradual
        severity = since_start.apply(lambda v: _severity(v, medium_at=12, high_at=25, direction="above"))
        return trigger, since_start, severity
    return rule_fn


for _col, _label in EXPENSE_CREEP_COLUMNS.items():
    register(f"{_col}_creep", f"{_label} Cost Creep", "Expense Creep")(_make_expense_creep_rule(_col))


def _capex_materiality(df):
    """Shared logic for the capex rule and its transparency log: a large
    capex month is only material if it coincides with a real margin hit,
    not just a large dollar figure."""
    trailing_margin = df.groupby("property")["noi_margin"].transform(
        lambda s: s.shift(1).rolling(window=3, min_periods=1).mean()
    )
    margin_change_pts = (df["noi_margin"] - trailing_margin) * 100
    candidate = df["capex_pct_revenue"] >= 0.25
    material = margin_change_pts <= -5
    return candidate, material, margin_change_pts


@register("large_capex_event", "Large Capex Coinciding With Margin Drop", "Capital Expenditure")
def rule_large_capex(df):
    candidate, material, _ = _capex_materiality(df)
    trigger = candidate & material
    value = (df["capex_pct_revenue"] * 100).where(candidate, np.nan)
    severity = trigger.map(lambda t: "Medium" if t else None)
    return trigger, value, severity


def capex_materiality_log(metrics_df):
    """Every month where capex was unusually large, and whether it was
    escalated to a finding — for transparency into why a large dollar
    figure did or didn't get flagged."""
    df = metrics_df.copy()
    df["reporting_period"] = pd.to_datetime(df["reporting_period"])
    df = df.sort_values(["property", "reporting_period"]).reset_index(drop=True)
    candidate, material, margin_change_pts = _capex_materiality(df)
    log = df.loc[candidate, ["property", "reporting_period", "capex_pct_revenue"]].copy()
    log["capex_pct_revenue"] = (log["capex_pct_revenue"] * 100).round(1)
    log["margin_change_vs_trailing_pts"] = margin_change_pts[candidate].round(1)
    log["escalated_to_finding"] = material[candidate]
    return log.reset_index(drop=True)


# ---------------------------------------------------------------------------
# Evaluation and consolidation
# ---------------------------------------------------------------------------

def evaluate_all_rules(metrics_df):
    """Run every registered rule against every property-month. Returns one
    row per (property, month, rule) where that rule fired."""
    df = metrics_df.copy()
    df["reporting_period"] = pd.to_datetime(df["reporting_period"])
    df = df.sort_values(["property", "reporting_period"]).reset_index(drop=True)

    hits = []
    for rule_id, spec in RULES.items():
        trigger, value, severity = spec["fn"](df)
        if not trigger.any():
            continue
        h = df.loc[trigger, ["fund", "property", "asset_type", "reporting_period"]].copy()
        h["rule_id"] = rule_id
        h["rule_name"] = spec["name"]
        h["category"] = spec["category"]
        h["value"] = value[trigger]
        h["severity"] = severity[trigger]
        hits.append(h)

    if not hits:
        return pd.DataFrame(columns=["fund", "property", "asset_type", "reporting_period",
                                      "rule_id", "rule_name", "category", "value", "severity"])
    return pd.concat(hits, ignore_index=True)


# For metrics that describe a *trend* (not a single-event spike), a single
# isolated month crossing the threshold is more likely to be noise bouncing
# around the line than a real, sustained problem — require it to hold for
# at least this many consecutive months before it becomes a finding.
MIN_MONTHS_ACTIVE = {
    "NOI Deterioration": 2,
    "Revenue Deterioration": 2,
    "Occupancy Deterioration": 2,
    "AR Aging": 2,
    "Expense Creep": 2,
}


def consolidate_findings(triggers_df, all_periods):
    """Collapse consecutive-month triggers of the same rule on the same
    property into a single Finding spanning the episode, rather than one
    row per month. Drops isolated single-month episodes for trend-style
    rules (see MIN_MONTHS_ACTIVE) so ordinary noise doesn't read as a
    sustained problem."""
    if triggers_df.empty:
        return pd.DataFrame(columns=[
            "fund", "property", "asset_type", "rule_id", "rule_name", "category",
            "start_period", "end_period", "months_active", "latest_value",
            "peak_value", "severity", "ongoing",
        ])

    period_index = {p: i for i, p in enumerate(sorted(pd.to_datetime(pd.Series(all_periods)).unique()))}
    last_idx = max(period_index.values())

    df = triggers_df.copy()
    df["period_idx"] = df["reporting_period"].map(period_index)

    findings = []
    for (_, _), g in df.groupby(["property", "rule_id"]):
        g = g.sort_values("period_idx").reset_index(drop=True)
        run_id = (g["period_idx"].diff() != 1).cumsum()
        for _, run in g.groupby(run_id):
            run = run.sort_values("period_idx")
            peak_row = run.loc[run["value"].abs().idxmax()]
            findings.append(dict(
                fund=run["fund"].iloc[0],
                property=run["property"].iloc[0],
                asset_type=run["asset_type"].iloc[0],
                rule_id=run["rule_id"].iloc[0],
                rule_name=run["rule_name"].iloc[0],
                category=run["category"].iloc[0],
                start_period=run["reporting_period"].iloc[0],
                end_period=run["reporting_period"].iloc[-1],
                months_active=len(run),
                latest_value=run["value"].iloc[-1],
                peak_value=peak_row["value"],
                severity=run["severity"].iloc[-1],
                ongoing=bool(run["period_idx"].iloc[-1] == last_idx),
            ))
    result = pd.DataFrame(findings)
    min_required = result["category"].map(lambda c: MIN_MONTHS_ACTIVE.get(c, 1))
    return result[result["months_active"] >= min_required].reset_index(drop=True)


# ---------------------------------------------------------------------------
# Plain-language explanations
# ---------------------------------------------------------------------------

TEMPLATES = {
    "noi_decline": dict(
        what_changed=lambda r: (
            f"NOI has fallen {abs(r['latest_value']):.1f}% since the start of the period "
            f"({r['start_period']:%b %Y}–{r['end_period']:%b %Y})."
        ),
        why_it_matters=(
            "NOI is the core profitability measure for a property. A sustained decline "
            "reduces distributable cash flow and can affect the property's valuation."
        ),
        what_to_investigate=(
            "Check whether the decline is driven by lower revenue, rising expenses, or "
            "both, and whether it is isolated to this property or part of a broader trend."
        ),
    ),
    "revenue_decline": dict(
        what_changed=lambda r: (
            f"Total revenue has fallen {abs(r['latest_value']):.1f}% since the start of the "
            f"period ({r['start_period']:%b %Y}–{r['end_period']:%b %Y})."
        ),
        why_it_matters=(
            "A gradual revenue decline is easy to miss month-to-month but compounds into a "
            "material loss of income over time."
        ),
        what_to_investigate=(
            "Review leasing activity, tenant turnover, and rent roll changes at this "
            "property over the affected months."
        ),
    ),
    "budget_variance": dict(
        what_changed=lambda r: (
            f"Actual NOI has run {abs(r['latest_value']):.1f}% below budget every month from "
            f"{r['start_period']:%b %Y} to {r['end_period']:%b %Y}."
        ),
        why_it_matters=(
            "A persistent budget miss suggests the original plan was unrealistic, or that "
            "something changed that the budget never accounted for."
        ),
        what_to_investigate=(
            "Compare the original budget assumptions to actual performance and determine "
            "whether the budget, the property, or both need attention."
        ),
    ),
    "rm_spike": dict(
        what_changed=lambda r: (
            f"Repairs & maintenance costs jumped {r['latest_value']:.1f}% month-over-month "
            f"in {r['end_period']:%b %Y}."
        ),
        why_it_matters=(
            "A sudden expense spike can be a one-time event (e.g. a major repair) or the "
            "start of a recurring cost increase — the distinction matters for forecasting."
        ),
        what_to_investigate=(
            "Confirm what drove the spike and whether the higher cost level will continue "
            "in future months."
        ),
    ),
    "occupancy_decline": dict(
        what_changed=lambda r: (
            f"Occupancy has fallen {abs(r['latest_value']):.1f} percentage points since the "
            f"start of the period ({r['start_period']:%b %Y}–{r['end_period']:%b %Y})."
        ),
        why_it_matters=(
            "Occupancy drives revenue directly. A sustained decline signals a leasing or "
            "retention problem that will show up in future NOI if not addressed."
        ),
        what_to_investigate=(
            "Identify which units or tenants left, whether it was planned, and what the "
            "leasing plan is to backfill the vacancy."
        ),
    ),
    "ar90_deterioration": dict(
        what_changed=lambda r: (
            f"Severely overdue (90+ day) receivables have grown {r['latest_value']:.0f}% "
            f"since the start of the period ({r['start_period']:%b %Y}–{r['end_period']:%b %Y})."
        ),
        why_it_matters=(
            "Receivables that age past 90 days are increasingly unlikely to be collected. "
            "Rapid growth in this bucket is an early warning of a collections problem."
        ),
        what_to_investigate=(
            "Review which tenants make up the 90+ day balance and the status of collections "
            "efforts."
        ),
    ),
    "peer_underperformance": dict(
        what_changed=lambda r: (
            f"NOI margin has run {abs(r['latest_value']):.1f} percentage points below other "
            f"{r['asset_type'].lower()} properties in the portfolio, consistently, from "
            f"{r['start_period']:%b %Y} to {r['end_period']:%b %Y}."
        ),
        why_it_matters=(
            "Chronic underperformance versus similar assets suggests a structural issue at "
            "this property rather than a one-off event."
        ),
        what_to_investigate=(
            "Compare this property's expense structure and lease terms against its "
            "higher-performing peers to identify the source of the margin gap."
        ),
    ),
    "large_capex_event": dict(
        what_changed=lambda r: (
            f"A large one-time capital expenditure in {r['end_period']:%b %Y} "
            f"({r['latest_value']:.1f}% of that month's revenue) coincided with a drop in "
            f"NOI margin."
        ),
        why_it_matters=(
            "Most large capex events are planned and don't affect profitability. This one "
            "is flagged because it happened alongside a real margin decline, not just a "
            "large dollar figure."
        ),
        what_to_investigate=(
            "Confirm whether the capex project itself is connected to the margin decline."
        ),
    ),
}

for _col, _label in EXPENSE_CREEP_COLUMNS.items():
    TEMPLATES[f"{_col}_creep"] = dict(
        what_changed=(lambda r, label=_label: (
            f"{label} costs have crept up {abs(r['latest_value']):.1f}% since the start of "
            f"the period ({r['start_period']:%b %Y}–{r['end_period']:%b %Y}), gradually "
            f"rather than in a single jump."
        )),
        why_it_matters=(
            "A slow, steady rise in a single expense line is easy to miss month-to-month "
            "but adds up to a meaningful, recurring cost increase over the year."
        ),
        what_to_investigate=(lambda r, label=_label: (
            f"Check whether the increase in {label.lower()} reflects a market-wide cost "
            f"change (e.g. a rate hike) or something specific to this property."
        )),
    )

SEVERITY_RANK = {"High": 3, "Medium": 2, "Low": 1}


def describe_and_prioritize(findings_df):
    """Attach plain-language text to each finding and sort by severity,
    worst first."""
    if findings_df.empty:
        return findings_df.assign(title=[], why_it_matters=[], what_to_investigate=[])

    def render(row, field):
        template = TEMPLATES[row["rule_id"]][field]
        return template(row) if callable(template) else template

    df = findings_df.copy()
    df["title"] = df.apply(lambda r: render(r, "what_changed"), axis=1)
    df["why_it_matters"] = df.apply(lambda r: render(r, "why_it_matters"), axis=1)
    df["what_to_investigate"] = df.apply(lambda r: render(r, "what_to_investigate"), axis=1)
    df["severity_rank"] = df["severity"].map(SEVERITY_RANK)
    df = df.sort_values(
        ["severity_rank", "months_active"], ascending=[False, False]
    ).drop(columns="severity_rank").reset_index(drop=True)
    return df


def run_rules(metrics_df):
    """Full pipeline: raw metrics -> triggers -> consolidated findings ->
    prioritized, explained findings."""
    triggers = evaluate_all_rules(metrics_df)
    findings = consolidate_findings(triggers, metrics_df["reporting_period"].unique())
    findings = describe_and_prioritize(findings)
    return findings, triggers
