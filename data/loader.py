"""
TELLAR — Upload Loader & Validator (Step 7)

Turns an uploaded CSV/Excel file into the exact same clean, validated
DataFrame shape that engine/calculations.py already expects from the
synthetic dataset. This module does no financial math and makes no
judgment calls about what's "notable" — it only answers one question:
"is this file safe to hand to the calculation engine?"

Pipeline: uploaded file -> read -> normalize column names -> validate
-> (if valid) normalize types -> clean DataFrame

Nothing here silently fixes bad data. If validation fails, the caller
gets a list of plain-language reasons and the original data is discarded
— it is the caller's job (app.py) to show those reasons and refuse to
fall back to any other dataset.
"""

from dataclasses import dataclass, field

import pandas as pd

SUPPORTED_EXTENSIONS = {".csv", ".xlsx"}

# The data contract: every column engine/calculations.py and
# rules/rules_engine.py actually read from the raw data, taken directly
# from data/synthetic_portfolio.csv's schema (see README.md for what each
# field means). "text"/"date"/"numeric" drive which validation checks run.
REQUIRED_COLUMNS = {
    "fund": "text",
    "property": "text",
    "asset_type": "text",
    "reporting_period": "date",
    "total_revenue": "numeric",
    "property_management": "numeric",
    "repairs_maintenance": "numeric",
    "utilities": "numeric",
    "insurance": "numeric",
    "taxes": "numeric",
    "other_operating_expenses": "numeric",
    "total_operating_expenses": "numeric",
    "noi": "numeric",
    "budget_noi": "numeric",
    "forecast_noi": "numeric",
    "occupancy": "numeric",
    "total_ar": "numeric",
    "ar_90": "numeric",
    "capex": "numeric",
}

# Enrich the UI's finding drill-down tables when present, but the pipeline
# runs fine without them — not required.
OPTIONAL_COLUMNS = ["location", "rental_income", "other_income", "ar_30", "ar_60"]

TEXT_COLUMNS = [c for c, kind in REQUIRED_COLUMNS.items() if kind == "text"]
NUMERIC_COLUMNS = [c for c, kind in REQUIRED_COLUMNS.items() if kind == "numeric"]

# These financial fields can never legitimately be negative. NOI, budget,
# and forecast are excluded on purpose — a struggling property can have a
# genuinely negative NOI, so a negative value there isn't "impossible."
NON_NEGATIVE_COLUMNS = [
    "total_revenue", "property_management", "repairs_maintenance", "utilities",
    "insurance", "taxes", "other_operating_expenses", "total_operating_expenses",
    "total_ar", "ar_90", "capex",
]

_EXPENSE_COMPONENTS = [
    "property_management", "repairs_maintenance", "utilities", "insurance",
    "taxes", "other_operating_expenses",
]

_TOLERANCE_DOLLARS = 1.00


@dataclass
class LoadResult:
    dataframe: "pd.DataFrame | None"
    errors: list = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return self.dataframe is not None and not self.errors


def _normalize_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """Tolerate incidental formatting differences (extra spaces, mixed
    case, hyphens) without changing what column is required — 'Total
    Revenue' and 'total_revenue' are the same field."""
    df = df.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_").replace("-", "_") for c in df.columns]
    return df


def read_uploaded_file(uploaded_file) -> pd.DataFrame:
    """Read a CSV or XLSX file-like object into a raw DataFrame. Raises
    ValueError with a plain-language message for anything else."""
    name = getattr(uploaded_file, "name", "")
    ext = "." + name.rsplit(".", 1)[-1].lower() if "." in name else ""

    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{ext or 'unknown'}'. TELLAR accepts CSV (.csv) "
            f"or Excel (.xlsx) files only."
        )
    try:
        if ext == ".csv":
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)
    except Exception as exc:
        raise ValueError(f"The file could not be read as a valid {ext} file ({exc}).")

    return _normalize_column_names(df)


def validate(df: pd.DataFrame) -> list:
    """Returns a list of plain-language problems. An empty list means the
    file is safe to hand to the calculation engine."""
    errors = []

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        errors.append(
            "Missing required column(s): " + ", ".join(sorted(missing)) + "."
        )
        return errors  # further checks would just be noise without these

    if len(df) == 0:
        errors.append("The file has no data rows.")
        return errors

    # blank identification fields
    for col in TEXT_COLUMNS:
        blank = df[col].isna() | (df[col].astype(str).str.strip() == "")
        if blank.any():
            errors.append(f"{blank.sum()} row(s) have a blank '{col}' value. Every row needs one.")

    # invalid dates
    parsed_dates = pd.to_datetime(df["reporting_period"], errors="coerce")
    bad_dates = parsed_dates.isna()
    if bad_dates.any():
        errors.append(
            f"{bad_dates.sum()} row(s) have a 'reporting_period' that isn't a valid date."
        )

    # non-numeric financial fields
    numeric_coerced = {}
    for col in NUMERIC_COLUMNS:
        coerced = pd.to_numeric(df[col], errors="coerce")
        numeric_coerced[col] = coerced
        bad = coerced.isna() & df[col].notna()
        if bad.any():
            errors.append(f"Column '{col}' has {bad.sum()} value(s) that aren't numbers.")

    # only run value-level checks once we know the numbers actually parsed
    numeric_clean = not any(
        (numeric_coerced[c].isna() & df[c].notna()).any() for c in NUMERIC_COLUMNS
    )

    if numeric_clean:
        for col in NON_NEGATIVE_COLUMNS:
            if (numeric_coerced[col] < 0).any():
                errors.append(f"Column '{col}' has negative value(s), which isn't valid for this field.")

        occ = numeric_coerced["occupancy"]
        if (occ > 1).any():
            errors.append(
                "Column 'occupancy' should be a fraction between 0 and 1 (e.g. 0.93 for 93%) "
                "— found value(s) above 1."
            )

        rev = numeric_coerced["total_revenue"]
        opex = numeric_coerced["total_operating_expenses"]
        noi = numeric_coerced["noi"]
        noi_mismatch = (noi - (rev - opex)).abs() > _TOLERANCE_DOLLARS
        if noi_mismatch.any():
            errors.append(
                f"{noi_mismatch.sum()} row(s) have 'noi' that doesn't equal "
                f"'total_revenue' minus 'total_operating_expenses'."
            )

        expense_sum = sum(numeric_coerced[c] for c in _EXPENSE_COMPONENTS)
        opex_mismatch = (opex - expense_sum).abs() > _TOLERANCE_DOLLARS
        if opex_mismatch.any():
            errors.append(
                f"{opex_mismatch.sum()} row(s) have 'total_operating_expenses' that doesn't "
                f"equal the sum of its expense line items."
            )

    # duplicate property-month records
    if not bad_dates.any() and not df["property"].isna().any():
        key = pd.DataFrame({"property": df["property"], "period": parsed_dates})
        dupes = key.duplicated(keep=False)
        if dupes.any():
            n_props = key.loc[dupes, "property"].nunique()
            errors.append(
                f"Found duplicate property-month records for {n_props} propert"
                f"{'y' if n_props == 1 else 'ies'}. Each property should appear once per month."
            )

    return errors


def _normalize_types(df: pd.DataFrame) -> pd.DataFrame:
    """Only called once validation has already passed — converts columns
    to the types engine/calculations.py expects."""
    df = df.copy()
    df["reporting_period"] = pd.to_datetime(df["reporting_period"])
    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col])
    for col in TEXT_COLUMNS:
        df[col] = df[col].astype(str).str.strip()
    return df.reset_index(drop=True)


def load_and_validate(uploaded_file) -> LoadResult:
    """Full pipeline for an uploaded file: read -> normalize -> validate.
    Returns a LoadResult; check `.is_valid` before using `.dataframe`."""
    try:
        raw = read_uploaded_file(uploaded_file)
    except ValueError as exc:
        return LoadResult(None, [str(exc)])

    errors = validate(raw)
    if errors:
        return LoadResult(None, errors)

    return LoadResult(_normalize_types(raw), [])
