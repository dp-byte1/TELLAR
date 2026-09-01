"""
TELLAR UI — design system (color-forward redesign)

Exact brand palette (all colors are used visibly, not as token accents):
  Forest Green   #29432F  — primary brand, hero numbers, headings
  Olive Green    #66785B  — secondary brand, budget/secondary chart line
  Light Green    #E5EBDD  — surface panels behind key sections
  Warm Ivory     #F7F4EC  — page background
  Dark Text      #1E241F
  Secondary Text #687068
  High severity  #B44A42 (text) / #F3E0DD (surface)
  Medium sev.    #B58A3A (text) / #F3EBD7 (surface)
  Positive       #3F7654 (text) / #E1EBDD (surface)
  Border         #D8D5CA

Typeface: Manrope, loaded via an explicit <link> tag (not just @import)
so it reliably wins the race against Streamlit's own stylesheet, plus an
aggressive !important override on Streamlit/BaseWeb's own component
classes — BaseWeb (the library behind st.selectbox/st.button) sets its
own font-family with fairly high specificity, so a body-level rule alone
does not reliably reach it.
"""

FONT_LINKS = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap" rel="stylesheet">
"""

CUSTOM_CSS = FONT_LINKS + """
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap');

:root {
    --forest: #29432F;
    --olive: #66785B;
    --surface-green: #E5EBDD;
    --ivory: #F7F4EC;
    --ink: #1E241F;
    --ink-muted: #687068;
    --high: #B44A42;
    --high-bg: #F3E0DD;
    --medium: #B58A3A;
    --medium-bg: #F3EBD7;
    --positive: #3F7654;
    --positive-bg: #E1EBDD;
    --border: #D8D5CA;
}

html, body, .stApp, [class*="st-emotion"], [data-testid], button, input, select,
textarea, [data-baseweb], [data-baseweb] * {
    font-family: 'Manrope', -apple-system, BlinkMacSystemFont, sans-serif !important;
}
* { font-variant-numeric: tabular-nums; }

#MainMenu, footer, header { visibility: hidden; }

.stApp { background: var(--ivory); }

.block-container {
    padding-top: 3rem;
    padding-bottom: 5rem;
    padding-left: 3rem;
    padding-right: 3rem;
    max-width: 1280px;
}
@media (max-width: 768px) {
    .block-container { padding-left: 1.1rem; padding-right: 1.1rem; }
}

/* ---------------------------------------------------------------- header */

.tellar-brand { display: flex; align-items: baseline; gap: 0.9rem; }
.tellar-word {
    font-size: 2.7rem;
    font-weight: 800;
    letter-spacing: -0.01em;
    color: var(--forest);
}
.tellar-tagline {
    font-size: 0.8rem;
    font-weight: 700;
    letter-spacing: 0.15em;
    text-transform: uppercase;
    color: var(--olive);
}
.tellar-statement {
    font-size: 1.2rem;
    font-weight: 500;
    color: var(--ink-muted);
    max-width: 40rem;
    line-height: 1.5;
    margin: 0.9rem 0 0.5rem 0;
}
.tellar-context { font-size: 0.85rem; color: var(--ink-muted); margin-top: 0.3rem; }

/* --------------------------------------------------------- section label */

.tellar-section { margin-top: 3.6rem; margin-bottom: 1.5rem; }
.tellar-section-eyebrow {
    font-size: 0.74rem;
    font-weight: 800;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--forest);
    margin-bottom: 0.6rem;
}
.tellar-section-rule { border: none; border-top: 1px solid var(--border); margin: 0; }

/* ------------------------------------------------------------ surfaces */

.tellar-surface {
    background: var(--surface-green);
    border-radius: 12px;
    padding: 2rem 2.2rem 1.7rem 2.2rem;
}
@media (max-width: 640px) { .tellar-surface { padding: 1.4rem 1.3rem; } }

.tellar-overview-hero { margin-bottom: 1.9rem; }
.tellar-hero-label {
    font-size: 0.76rem;
    font-weight: 700;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    color: var(--olive);
    margin-bottom: 0.5rem;
}
.tellar-hero-value {
    font-size: 3.3rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    color: var(--forest);
    line-height: 1.05;
}
.tellar-hero-delta { font-size: 0.98rem; font-weight: 700; margin-top: 0.5rem; }

.tellar-overview-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 1.8rem 2rem;
}
.tellar-metric-label {
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.07em;
    text-transform: uppercase;
    color: var(--ink-muted);
    margin-bottom: 0.4rem;
}
.tellar-metric-value { font-size: 1.55rem; font-weight: 800; color: var(--ink); white-space: nowrap; }
.tellar-metric-delta { font-size: 0.82rem; font-weight: 700; margin-top: 0.3rem; }

.delta-positive { color: var(--positive); }
.delta-negative { color: var(--high); }
.delta-neutral { color: var(--ink-muted); }

/* --------------------------------------------------------------- legend */

.tellar-legend { display: flex; gap: 1.6rem; margin-bottom: 0.5rem; }
.tellar-legend-item {
    display: flex; align-items: center; gap: 0.5rem;
    font-size: 0.8rem; font-weight: 700; color: var(--ink-muted);
}
.tellar-legend-swatch { width: 16px; height: 3px; border-radius: 1px; }

/* ------------------------------------------------------------- findings */

.tellar-findings-summary { font-size: 0.93rem; color: var(--ink-muted); margin-bottom: 1.1rem; }

.finding-row {
    border-radius: 8px;
    border-left: 5px solid var(--border);
    padding: 1.25rem 1.4rem 1.1rem 1.3rem;
    margin-bottom: 0.85rem;
    background: var(--ivory);
}
.finding-row.sev-High { border-left-color: var(--high); background: var(--high-bg); }
.finding-row.sev-Medium { border-left-color: var(--medium); background: var(--medium-bg); }

.finding-row-inner { display: flex; justify-content: space-between; align-items: flex-start; gap: 1.6rem; }
.finding-main { flex: 1 1 auto; min-width: 0; }
@media (max-width: 640px) { .finding-row-inner { flex-direction: column; gap: 0.6rem; } }

.finding-tag {
    display: inline-block;
    font-size: 0.68rem;
    font-weight: 800;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 3px 10px;
    border-radius: 4px;
    margin-bottom: 0.6rem;
}
.finding-tag.sev-High { background: var(--high); color: #FCEDEA; }
.finding-tag.sev-Medium { background: var(--medium); color: #FCF4E3; }

.finding-headline {
    color: var(--ink);
    font-size: 1.02rem;
    font-weight: 700;
    line-height: 1.4;
    margin-bottom: 0.45rem;
}
.finding-identity { font-size: 0.87rem; margin-bottom: 0.5rem; }
.finding-property { font-weight: 700; color: var(--ink); }
.finding-category { color: var(--ink-muted); margin-left: 0.55rem; }
.finding-fund { color: var(--ink-muted); font-size: 0.8rem; margin-bottom: 0.6rem; }

.finding-why { color: var(--ink-muted); font-size: 0.89rem; line-height: 1.55; max-width: 40rem; }
.finding-period { color: var(--ink-muted); font-size: 0.76rem; margin-top: 0.5rem; opacity: 0.85; }

.finding-magnitude {
    flex: 0 0 auto;
    font-size: 2rem;
    font-weight: 800;
    letter-spacing: -0.01em;
    white-space: nowrap;
    padding-top: 0.15rem;
}
.finding-magnitude.sev-High { color: var(--high); }
.finding-magnitude.sev-Medium { color: var(--medium); }

.finding-detail {
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 1.1rem 1.3rem;
    margin: 0.5rem 0 1.3rem 0;
}
.finding-detail-label {
    font-size: 0.68rem;
    font-weight: 800;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--forest);
    margin-bottom: 0.4rem;
}
.finding-detail-text { color: var(--ink); font-size: 0.9rem; line-height: 1.55; margin-bottom: 0.9rem; }

/* toggle buttons styled as forest-green inline text links, not boxes */
div[data-testid="stButton"] button, .stButton button {
    background: transparent !important;
    border: none !important;
    color: var(--forest) !important;
    font-size: 0.82rem !important;
    font-weight: 800 !important;
    padding: 0 0 1.1rem 0.05rem !important;
    box-shadow: none !important;
}
div[data-testid="stButton"] button:hover, .stButton button:hover {
    color: var(--olive) !important;
    text-decoration: underline;
}
div[data-testid="stButton"] button:focus:not(:active) {
    box-shadow: none !important;
    color: var(--forest) !important;
}

/* -------------------------------------------------------------- tables */

.tellar-table { width: 100%; border-collapse: collapse; font-size: 0.87rem; margin-top: 0.2rem; }
.tellar-table th {
    text-align: right;
    font-weight: 700;
    color: var(--ink-muted);
    text-transform: uppercase;
    letter-spacing: 0.05em;
    font-size: 0.65rem;
    padding: 0 0.7rem 0.5rem 0.7rem;
    border-bottom: 1px solid var(--border);
}
.tellar-table td {
    text-align: right;
    padding: 0.4rem 0.7rem;
    border-bottom: 1px solid #EFEBE0;
    color: var(--ink);
}
.tellar-table th:first-child, .tellar-table td:first-child {
    text-align: left;
    color: var(--ink-muted);
    font-weight: 500;
    padding-left: 0;
}
.tellar-table th:last-child, .tellar-table td:last-child { padding-right: 0; }
.tellar-table tr:last-child td { border-bottom: none; }

/* ------------------------------------------------------- property detail */

.tellar-property-name {
    font-size: 1.7rem;
    font-weight: 800;
    letter-spacing: -0.01em;
    color: var(--forest);
    text-transform: uppercase;
}
.tellar-property-subtitle { color: var(--olive); font-size: 0.95rem; font-weight: 700; margin-top: 0.15rem; }
.tellar-property-meta { color: var(--ink-muted); font-size: 0.85rem; margin-top: 0.3rem; }

.tellar-no-findings {
    color: var(--ink-muted);
    font-size: 0.9rem;
    font-style: italic;
    background: var(--surface-green);
    border-radius: 8px;
    padding: 1rem 1.2rem;
}

/* --------------------------------------------------------- widget resets */

[data-baseweb="select"] > div {
    background: #FFFFFF !important;
    border-color: var(--olive) !important;
    border-width: 1.5px !important;
    border-radius: 8px !important;
}
[data-baseweb="select"] > div:hover { border-color: var(--forest) !important; }
[data-baseweb="popover"] li { font-family: 'Manrope', sans-serif !important; }
[data-baseweb="popover"] li:hover { background: var(--surface-green) !important; }
label[data-testid="stWidgetLabel"] p {
    font-size: 0.72rem !important;
    font-weight: 800 !important;
    letter-spacing: 0.07em !important;
    text-transform: uppercase !important;
    color: var(--olive) !important;
}
</style>
"""
