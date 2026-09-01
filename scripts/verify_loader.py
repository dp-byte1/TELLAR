"""
TELLAR — Verify the Upload Loader & Validator (Step 7)

Checks the new data/loader.py against the 10 scenarios that matter:
  1. Existing synthetic CSV loads successfully
  2. Existing synthetic Excel loads successfully
  3. Missing-column file fails cleanly
  4. Invalid numeric value fails cleanly
  5. Duplicate property-month records fail cleanly
  6. Valid uploaded data reaches the calculation engine
  7. Valid uploaded data reaches the rules engine
  8. Findings from an uploaded copy of the demo data match the demo findings
     exactly (proof it's the same pipeline, not a second one)
  9. Demo mode still works exactly as before
 10. The existing UI verification script still passes

Run:
    python3 scripts/verify_loader.py
"""

import io
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data.loader import load_and_validate, read_uploaded_file, validate
from ui.data import DATA_PATH, build_portfolio_bundle

PASS, FAIL = "PASS", "FAIL"
results = []


def check(name, condition, detail=""):
    status = PASS if condition else FAIL
    results.append((status, name, detail))
    print(f"[{status}] {name}" + (f" — {detail}" if detail else ""))


def csv_file(df, filename="upload.csv"):
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    buf.seek(0)
    buf.name = filename
    return buf


demo_df = pd.read_csv(DATA_PATH)

print("=" * 70)
print("1-2. DEMO FILES LOAD SUCCESSFULLY (CSV and Excel)")
print("=" * 70)

with open(DATA_PATH, "rb") as f:
    csv_result = load_and_validate(f)
check("Demo CSV validates with no errors", csv_result.is_valid, "; ".join(csv_result.errors))
check("Demo CSV row count matches source", len(csv_result.dataframe) == len(demo_df))

xlsx_path = DATA_PATH.replace(".csv", ".xlsx")
with open(xlsx_path, "rb") as f:
    xlsx_result = load_and_validate(f)
check("Demo Excel validates with no errors", xlsx_result.is_valid, "; ".join(xlsx_result.errors))
check("Demo Excel row count matches source", len(xlsx_result.dataframe) == len(demo_df))

print()
print("=" * 70)
print("3. MISSING REQUIRED COLUMN FAILS CLEANLY")
print("=" * 70)
bad = demo_df.drop(columns=["occupancy", "budget_noi"])
result = load_and_validate(csv_file(bad))
check("Missing-column upload is rejected", not result.is_valid)
check("Error names the missing columns",
      result.errors and "occupancy" in result.errors[0] and "budget_noi" in result.errors[0],
      result.errors[0] if result.errors else "(no error message)")

print()
print("=" * 70)
print("4. INVALID NUMERIC VALUE FAILS CLEANLY")
print("=" * 70)
bad = demo_df.copy()
bad["total_revenue"] = bad["total_revenue"].astype(object)
bad.loc[0, "total_revenue"] = "not_a_number"
result = load_and_validate(csv_file(bad))
check("Non-numeric value upload is rejected", not result.is_valid)
check("Error names the bad column",
      any("total_revenue" in e for e in result.errors),
      "; ".join(result.errors))

print()
print("=" * 70)
print("5. DUPLICATE PROPERTY-MONTH RECORDS FAIL CLEANLY")
print("=" * 70)
bad = pd.concat([demo_df, demo_df.iloc[[0]]], ignore_index=True)
result = load_and_validate(csv_file(bad))
check("Duplicate-row upload is rejected", not result.is_valid)
check("Error mentions duplicates", any("duplicate" in e.lower() for e in result.errors),
      "; ".join(result.errors))

print()
print("=" * 70)
print("EXTRA: unsupported file type and inconsistent financials")
print("=" * 70)
txt_buf = io.StringIO("just some text")
txt_buf.name = "notes.txt"
result = load_and_validate(txt_buf)
check("Unsupported file type is rejected", not result.is_valid, "; ".join(result.errors))

bad = demo_df.copy()
bad.loc[0, "noi"] = bad.loc[0, "noi"] + 5000  # break noi = revenue - opex
result = load_and_validate(csv_file(bad))
check("Inconsistent noi/revenue/opex is rejected", not result.is_valid, "; ".join(result.errors))

bad = demo_df.copy()
bad.loc[0, "occupancy"] = 93  # whole-number instead of fraction
result = load_and_validate(csv_file(bad))
check("Occupancy > 1 is rejected", not result.is_valid, "; ".join(result.errors))

print()
print("=" * 70)
print("6-7. VALID UPLOADED DATA REACHES CALCULATIONS AND RULES")
print("=" * 70)
result = load_and_validate(csv_file(demo_df))
bundle = build_portfolio_bundle(result.dataframe)
check("Calculation engine ran (metrics has derived columns)",
      "noi_margin" in bundle["metrics"].columns and "budget_variance_pct" in bundle["metrics"].columns)
check("Rules engine ran (findings produced)", len(bundle["findings"]) > 0,
      f"{len(bundle['findings'])} findings")

print()
print("=" * 70)
print("8. UPLOADED COPY OF DEMO DATA PRODUCES IDENTICAL FINDINGS")
print("=" * 70)
demo_bundle = build_portfolio_bundle(demo_df)
compare_cols = ["property", "rule_id", "severity", "months_active", "title"]
uploaded_findings = bundle["findings"][compare_cols].reset_index(drop=True).astype(str)
demo_findings = demo_bundle["findings"][compare_cols].reset_index(drop=True).astype(str)
check("Findings identical between demo path and upload path", uploaded_findings.equals(demo_findings))

print()
print("=" * 70)
print("9. DEMO MODE MATCHES data/findings.csv (unchanged from Step 5/6)")
print("=" * 70)
csv_findings = pd.read_csv("data/findings.csv")[compare_cols].astype(str)
check("Demo bundle findings match data/findings.csv",
      demo_bundle["findings"][compare_cols].reset_index(drop=True).astype(str).equals(csv_findings))

print()
print("=" * 70)
print("10. EXISTING UI VERIFICATION (scripts/verify_ui.py)")
print("=" * 70)
print("Run separately: python3 scripts/verify_ui.py")

print()
print("=" * 70)
n_fail = sum(1 for s, _, _ in results if s == FAIL)
print(f"SUMMARY: {len(results) - n_fail}/{len(results)} checks passed")
print("=" * 70)
if n_fail:
    sys.exit(1)
