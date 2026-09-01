"""
TELLAR — Portfolio Intelligence (Step 7: upload & data pipeline)

Presentation layer only. All financial calculation happens in
engine/calculations.py; all threshold/alert logic happens in
rules/rules_engine.py; all upload validation happens in data/loader.py.
This file just wires the chosen data source into that same pipeline and
renders the result.

Run:
    streamlit run app.py
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from data.loader import load_and_validate
from ui.data import build_portfolio_bundle, load_demo_portfolio
from ui.format import fmt_money, fmt_pct, fmt_pct_points, fmt_period_range, delta_class
from ui.styles import CUSTOM_CSS
from ui.support import supporting_columns_for, magnitude_label

st.set_page_config(page_title="TELLAR — Portfolio Intelligence", layout="wide", page_icon="◆")
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

ACCENT = "#29432F"      # Forest Green — actual
BUDGET_LINE = "#66785B"  # Olive Green — budget

if "expanded_findings" not in st.session_state:
    st.session_state.expanded_findings = set()


def section(eyebrow):
    st.markdown(
        f'<div class="tellar-section"><div class="tellar-section-eyebrow">{eyebrow}</div>'
        f'<hr class="tellar-section-rule"></div>',
        unsafe_allow_html=True,
    )


def trend_chart(df, height=260):
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["reporting_period"], y=df["noi"], name="Actual NOI",
        mode="lines", line=dict(color=ACCENT, width=2.5), hovertemplate="%{y:$,.0f}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=df["reporting_period"], y=df["budget_noi"], name="Budget NOI",
        mode="lines", line=dict(color=BUDGET_LINE, width=2, dash="dot"),
        hovertemplate="%{y:$,.0f}<extra></extra>",
    ))
    fig.update_layout(
        height=height,
        margin=dict(l=0, r=0, t=6, b=0),
        showlegend=False,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Manrope, sans-serif", color="#687068", size=12),
        hovermode="x unified",
        hoverlabel=dict(bgcolor="#FFFFFF", font_family="Manrope, sans-serif", font_color="#1E241F",
                         bordercolor="#D8D5CA"),
        xaxis=dict(showgrid=False, tickformat="%b", tickfont=dict(size=11, color="#687068")),
        yaxis=dict(showgrid=True, gridcolor="#E5E1D3", zeroline=False, tickprefix="$",
                    tickformat="~s", tickfont=dict(size=11, color="#687068")),
    )
    return fig


def legend_row():
    st.markdown(
        '<div class="tellar-legend">'
        f'<div class="tellar-legend-item"><span class="tellar-legend-swatch" style="background:{ACCENT};"></span>Actual NOI</div>'
        f'<div class="tellar-legend-item"><span class="tellar-legend-swatch" style="background:{BUDGET_LINE};border-top:2px dotted {BUDGET_LINE};height:0;"></span>Budget NOI</div>'
        "</div>",
        unsafe_allow_html=True,
    )


def render_overview_surface(hero_label, hero_value, hero_delta_class, hero_delta_text, metric_cells):
    """Hero metric + supporting metric grid on a single light-green surface
    panel. Built as ONE markdown call — see the note in render_finding for
    why that matters."""
    grid_cells = ""
    for label, value, delta, dclass in metric_cells:
        delta_html = f'<div class="tellar-metric-delta {dclass}">{delta}</div>' if delta else ""
        grid_cells += (
            f'<div><div class="tellar-metric-label">{label}</div>'
            f'<div class="tellar-metric-value">{value}</div>{delta_html}</div>'
        )
    html = (
        '<div class="tellar-surface">'
        '<div class="tellar-overview-hero">'
        f'<div class="tellar-hero-label">{hero_label}</div>'
        f'<div class="tellar-hero-value">{hero_value}</div>'
        f'<div class="tellar-hero-delta {hero_delta_class}">{hero_delta_text}</div>'
        "</div>"
        f'<div class="tellar-overview-grid">{grid_cells}</div>'
        "</div>"
    )
    st.markdown(html, unsafe_allow_html=True)


def render_table(history, cols, labels):
    rows_html = []
    for _, r in history.iterrows():
        cells = "".join(f"<td>{r[c]}</td>" for c in cols)
        rows_html.append(f"<tr><td>{r['reporting_period']}</td>{cells}</tr>")
    header = "".join(f"<th>{lbl}</th>" for lbl in labels)
    return (
        '<table class="tellar-table"><thead><tr><th>Month</th>' + header + "</tr></thead>"
        "<tbody>" + "".join(rows_html) + "</tbody></table>"
    )


def render_finding(i, f, metrics_df):
    sev = f["severity"]
    key = f"finding_{f['property']}_{f['rule_id']}_{i}"
    expanded = key in st.session_state.expanded_findings

    # Built and rendered as ONE markdown call so the severity-tinted card
    # actually wraps this content — Streamlit parses each markdown() call
    # as its own isolated HTML fragment, so a <div> opened here cannot be
    # closed by a later, separate markdown() call.
    period_line = (
        f'{fmt_period_range(f["start_period"], f["end_period"])}'
        f'{" · ongoing" if f["ongoing"] else ""}'
    )
    row_html = (
        f'<div class="finding-row sev-{sev}"><div class="finding-row-inner">'
        f'<div class="finding-main">'
        f'<span class="finding-tag sev-{sev}">{sev}</span>'
        f'<div class="finding-headline">{f["title"]}</div>'
        f'<div class="finding-identity">'
        f'<span class="finding-property">{f["property"]}</span>'
        f'<span class="finding-category">{f["category"]}</span>'
        f"</div>"
        f'<div class="finding-fund">{f["fund"]}</div>'
        f'<div class="finding-why">{f["why_it_matters"]}</div>'
        f'<div class="finding-period">{period_line}</div>'
        f"</div>"
        f'<div class="finding-magnitude sev-{sev}">{magnitude_label(f["category"], f["latest_value"])}</div>'
        f"</div></div>"
    )
    st.markdown(row_html, unsafe_allow_html=True)

    label = "Hide supporting numbers  ⌃" if expanded else "View supporting numbers  ⌄"
    if st.button(label, key=f"btn_{key}"):
        if expanded:
            st.session_state.expanded_findings.discard(key)
        else:
            st.session_state.expanded_findings.add(key)
        st.rerun()

    if expanded:
        cols, labels = supporting_columns_for(f["rule_id"])
        # Some supporting columns (e.g. rental_income, ar_30) are optional
        # in the data contract — an uploaded file may not have them.
        available = [(c, lbl) for c, lbl in zip(cols, labels) if c in metrics_df.columns]
        cols, labels = ([c for c, _ in available], [lbl for _, lbl in available]) if available else (["noi"], ["NOI"])
        history = (
            metrics_df[metrics_df["property"] == f["property"]]
            .sort_values("reporting_period")[["reporting_period"] + cols]
            .copy()
        )
        history["reporting_period"] = history["reporting_period"].dt.strftime("%b %Y")
        for c in cols:
            if c.endswith("_pts"):
                history[c] = history[c].map(lambda v: f"{v:+.1f} pts")
            elif history[c].abs().max() > 5:
                history[c] = history[c].map(lambda v: f"{v:,.0f}")
            else:
                history[c] = history[c].map(lambda v: f"{v:.1%}" if abs(v) < 1.5 else f"{v:,.2f}")
        table_html = render_table(history, cols, labels)
        st.markdown(
            f'<div class="finding-detail">'
            f'<div class="finding-detail-label">What to investigate</div>'
            f'<div class="finding-detail-text">{f["what_to_investigate"]}</div>'
            f"{table_html}</div>",
            unsafe_allow_html=True,
        )


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.markdown(
    '<div class="tellar-brand">'
    '<span class="tellar-word">TELLAR</span>'
    '<span class="tellar-tagline">Portfolio Intelligence</span>'
    "</div>",
    unsafe_allow_html=True,
)
st.markdown('<div class="tellar-mark"></div>', unsafe_allow_html=True)
st.markdown(
    '<div class="tellar-statement">Know what changed. Understand what matters.</div>',
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Portfolio source: demo dataset (default) or an uploaded file.
#
# Both paths end at the exact same build_portfolio_bundle() call — the
# calculation and rules engines never know or care which one was used.
# An invalid upload stops the page here rather than silently falling back
# to the demo data.
# ---------------------------------------------------------------------------
source = st.radio(
    "Portfolio source",
    ["Use Demo Portfolio", "Upload Portfolio"],
    horizontal=True,
    label_visibility="collapsed",
    key="portfolio_source_choice",
)

if source == "Upload Portfolio":
    uploaded = st.file_uploader(
        "Upload a portfolio file (CSV or Excel)", type=["csv", "xlsx"], key="portfolio_upload"
    )
    if uploaded is None:
        st.info(
            "Upload a CSV or Excel file with TELLAR's required fields — fund, property, "
            "asset type, reporting period, revenue, expense lines, NOI, budget, occupancy, "
            "receivables, and capex — to analyze your own portfolio."
        )
        st.stop()

    result = load_and_validate(uploaded)
    if not result.is_valid:
        error_list = "".join(f"<div style='margin-top:0.4rem;'>• {e}</div>" for e in result.errors)
        st.markdown(
            '<div class="finding-row sev-High">'
            '<span class="finding-tag sev-High">Upload Error</span>'
            '<div class="finding-headline">Upload could not be processed.</div>'
            f'<div class="finding-why">{error_list}</div>'
            '</div>',
            unsafe_allow_html=True,
        )
        st.stop()

    data = build_portfolio_bundle(result.dataframe)
    provenance_label = "UPLOADED PORTFOLIO"
    st.success(
        f"File validated successfully — {result.dataframe['property'].nunique()} properties, "
        f"{result.dataframe['reporting_period'].nunique()} months."
    )
else:
    data = load_demo_portfolio()
    provenance_label = "DEMO PORTFOLIO"

metrics = data["metrics"]
aggregations = data["aggregations"]
findings = data["findings"]

period_start, period_end = metrics["reporting_period"].min(), metrics["reporting_period"].max()
st.markdown(
    f'<div class="tellar-context">'
    f'<span style="font-weight:800;letter-spacing:0.08em;color:#29432F;">{provenance_label}</span>'
    f'&nbsp;&nbsp;·&nbsp;&nbsp;{metrics["property"].nunique()} properties · '
    f'{metrics["fund"].nunique()} funds · {fmt_period_range(period_start, period_end)}</div>',
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Portfolio Overview
# ---------------------------------------------------------------------------
section("Portfolio Overview")

portfolio = aggregations[aggregations["level"] == "portfolio"].sort_values("reporting_period")
latest, first = portfolio.iloc[-1], portfolio.iloc[0]

noi_delta = latest["noi"] / first["noi"] - 1
rev_delta = latest["total_revenue"] / first["total_revenue"] - 1
margin_delta = (latest["noi_margin"] - first["noi_margin"]) * 100
occ_delta = (latest["occupancy"] - first["occupancy"]) * 100

render_overview_surface(
    "Net Operating Income",
    fmt_money(latest["noi"], compact=True),
    delta_class(noi_delta),
    fmt_pct(noi_delta, signed=True) + " YTD",
    [
        ("Revenue", fmt_money(latest["total_revenue"], compact=True), fmt_pct(rev_delta, signed=True) + " YTD", delta_class(rev_delta)),
        ("NOI Margin", fmt_pct(latest["noi_margin"]), fmt_pct_points(margin_delta) + " YTD", delta_class(margin_delta)),
        ("Occupancy", fmt_pct(latest["occupancy"]), fmt_pct_points(occ_delta) + " YTD", delta_class(occ_delta)),
        ("Budget Variance", fmt_pct(latest["budget_variance_pct"], signed=True), None, delta_class(latest["budget_variance_pct"])),
    ],
)

# ---------------------------------------------------------------------------
# Portfolio Trend
# ---------------------------------------------------------------------------
section("Portfolio Trend")
legend_row()
st.plotly_chart(trend_chart(portfolio), use_container_width=True, config={"displayModeBar": False})

# ---------------------------------------------------------------------------
# Attention Required
# ---------------------------------------------------------------------------
section("Attention Required")

if findings.empty:
    st.markdown('<div class="tellar-no-findings">No findings crossed a materiality threshold this period.</div>',
                unsafe_allow_html=True)
else:
    high_count = (findings["severity"] == "High").sum()
    st.markdown(
        f'<div class="tellar-findings-summary">{len(findings)} findings, sorted by severity — '
        f'{high_count} require priority attention.</div>',
        unsafe_allow_html=True,
    )
    for i, f in findings.reset_index(drop=True).iterrows():
        render_finding(i, f, metrics)

# ---------------------------------------------------------------------------
# Property Detail
# ---------------------------------------------------------------------------
section("Property Detail")

property_names = sorted(metrics["property"].unique())
selected = st.selectbox("Select a property", property_names, label_visibility="collapsed")

prop_df = metrics[metrics["property"] == selected].sort_values("reporting_period")
prop_row = prop_df.iloc[-1]
prop_first = prop_df.iloc[0]

meta_parts = [prop_row["fund"]]
if "location" in prop_row.index and pd.notna(prop_row["location"]):
    meta_parts.append(str(prop_row["location"]))
st.markdown(
    f'<div class="tellar-property-name">{selected}</div>'
    f'<div class="tellar-property-subtitle">{prop_row["asset_type"]} Portfolio</div>'
    f'<div class="tellar-property-meta">{" · ".join(meta_parts)}</div>',
    unsafe_allow_html=True,
)
st.markdown("<div style='height:1.4rem'></div>", unsafe_allow_html=True)

p_noi_delta = prop_row["noi"] / prop_first["noi"] - 1
p_rev_delta = prop_row["total_revenue"] / prop_first["total_revenue"] - 1
p_occ_delta = (prop_row["occupancy"] - prop_first["occupancy"]) * 100

render_overview_surface(
    "Net Operating Income",
    fmt_money(prop_row["noi"], compact=True),
    delta_class(p_noi_delta),
    fmt_pct(p_noi_delta, signed=True) + " YTD",
    [
        ("Revenue", fmt_money(prop_row["total_revenue"], compact=True), fmt_pct(p_rev_delta, signed=True) + " YTD", delta_class(p_rev_delta)),
        ("Occupancy", fmt_pct(prop_row["occupancy"]), fmt_pct_points(p_occ_delta) + " YTD", delta_class(p_occ_delta)),
        ("Budget Variance", fmt_pct(prop_row["budget_variance_pct"], signed=True), None, delta_class(prop_row["budget_variance_pct"])),
    ],
)

st.markdown("<div style='height:2.2rem'></div>", unsafe_allow_html=True)
legend_row()
st.plotly_chart(trend_chart(prop_df, height=200), use_container_width=True, config={"displayModeBar": False})

prop_findings = findings[findings["property"] == selected].reset_index(drop=True)
st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)
if prop_findings.empty:
    st.markdown('<div class="tellar-no-findings">No findings for this property this period.</div>',
                unsafe_allow_html=True)
else:
    for i, f in prop_findings.iterrows():
        render_finding(f"prop_{i}", f, metrics)
