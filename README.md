# TELLAR: Portfolio Intelligence

TELLAR is a decision-support tool for real estate investment teams. It
doesn't just report numbers. It tells you what changed, why it matters,
and what to check next.

It compares each property with its own past, its own budget and similar
properties in the portfolio, so a problem is judged against that property's
own numbers. The alert limits are fixed rules and are the same for every property.

This is a V0 prototype built with synthetic data only. No real client data,
AI, database, or authentication is involved yet.

## Running it

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app opens on a built-in demo portfolio by default, with nothing to upload,
nothing to configure. You can also upload your own CSV or Excel file (see
`data/loader.py` for the required columns); an invalid file is rejected
with a clear explanation rather than silently falling back to the demo.

## How it's organized

```
data/synthetic_portfolio.csv   the demo dataset (see below)
data/loader.py                 validates an uploaded file before anything else touches it
engine/calculations.py         turns raw numbers into margins, variances, trends, peer comparisons
rules/rules_engine.py          decides which calculated numbers are worth flagging as a "finding"
ui/                            Streamlit presentation code (styling, formatting, data wiring)
app.py                         the Streamlit app itself
scripts/                       one-off generation scripts and verification/test scripts
```

The pipeline is always: **raw data → loader (if uploaded) → calculations →
rules → findings → UI**. Every step is plain, explainable Python, with no
machine learning, no opaque logic.

## The demo dataset

A fictional US real estate investment portfolio, used only for building and
testing TELLAR. Nothing in this dataset refers to a real fund, property, or
client.

- **3 fictional funds**: Meridian Growth Fund I, Meridian Income Fund II, Meridian Value Fund III
- **9 fictional properties** across Multifamily, Office, Industrial, and Retail
- **12 months of history**: January 2024 to December 2024
- **108 total records** (9 properties x 12 months)

### Files

- `data/synthetic_portfolio.csv`: the dataset, one row per property per month
- `data/synthetic_portfolio.xlsx`: the same dataset as an Excel workbook
- `scripts/generate_synthetic_data.py`: regenerates the dataset from scratch (fixed random seed, so it always produces the same numbers)
- `scripts/verify_synthetic_data.py`: checks the dataset for consistency and prints diagnostics

### Field reference

| Field | Meaning |
|---|---|
| `fund` | Which fund owns the property |
| `property` | Property name |
| `asset_type` | Multifamily, Office, Industrial, or Retail |
| `location` | City, state |
| `reporting_period` | Month-end date this row covers |
| `rental_income` | Rent collected from tenants that month |
| `other_income` | Non-rent income (parking, fees, etc.) |
| `total_revenue` | `rental_income + other_income` |
| `property_management` | Fee paid to manage the property |
| `repairs_maintenance` | Upkeep and repair costs |
| `utilities` | Electricity, water, gas, etc. |
| `insurance` | Property insurance premiums |
| `taxes` | Property taxes |
| `other_operating_expenses` | Any other running cost |
| `total_operating_expenses` | Sum of the six expense lines above |
| `noi` | **Net Operating Income** = `total_revenue - total_operating_expenses`. The core profitability number for a property. |
| `budget_noi` | The NOI that was budgeted/planned for that month, set at the start of the year |
| `forecast_noi` | The most recent re-forecast of that month's NOI |
| `occupancy` | Share of the property that is leased (0–1, e.g. 0.93 = 93%) |
| `total_ar` | Total overdue rent owed by tenants ("accounts receivable") |
| `ar_30` / `ar_60` / `ar_90` | That overdue rent broken into how late it is: 1-30 days, 31-60 days, 61-90+ days late. `total_ar = ar_30 + ar_60 + ar_90`. |
| `capex` | Capital expenditure that month (larger, one-off improvement projects, separate from day-to-day operating expenses, and not part of the NOI calculation) |

### A note on the planted problems

This dataset was deliberately built to contain about ten realistic
performance issues: a property with worsening collections, one that's
quietly underperforming its peers, an expense that creeps up all year, and
so on. There is no column that labels them. That's intentional: TELLAR's
job is to find these on its own by analyzing the numbers, not to read a
flag someone already set. `scripts/verify_synthetic_data.py` prints
diagnostics confirming the problems exist in the data, but it does not
label them inside the dataset itself.
