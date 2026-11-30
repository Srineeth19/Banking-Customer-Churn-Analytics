"""
data_cleaning.py
================
Stage 2 of the Python analytics pipeline: data cleaning and validation.

Takes the raw Kaggle dataset and performs a professional cleaning / validation
pass WITHOUT removing customer records unnecessarily:

    - Missing value handling (reported; imputed with documented strategy if present)
    - Duplicate validation
    - Data type validation (safe coercion of numeric columns)
    - Invalid value detection (domain checks on categorical & flag columns)
    - Categorical data validation (whitespace trimming, standardised domains)
    - Numerical range validation (business-rule bounds)
    - Data consistency checks (CustomerId uniqueness & positivity)

Every check is recorded in the data quality report. Records are only removed
when they are exact duplicates; no legitimate customer is dropped.

Generated outputs:
    - outputs/python/data_quality_report.csv
    - outputs/logs/data_cleaning_log.txt

Run:
    python python/data_cleaning.py
"""

import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402

# Business-rule validation rules (documented, industry-standard bounds for this dataset)
NUMERIC_RULES = {
    "CreditScore": (300, 850),
    "Age": (18, 100),
    "Tenure": (0, 10),
    "Balance": (0, None),
    "NumOfProducts": (1, 4),
    "HasCrCard": (0, 1),
    "IsActiveMember": (0, 1),
    "EstimatedSalary": (0, None),
}
CATEGORICAL_DOMAINS = {
    "Geography": {"France", "Germany", "Spain"},
    "Gender": {"Male", "Female"},
}
FLAG_COLUMNS = ["HasCrCard", "IsActiveMember", "Exited"]


def log(message: str) -> None:
    """Print and append a message to the cleaning log."""
    line = f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | {message}"
    print(line)
    with open(config.OUTPUT_LOGS / "data_cleaning_log.txt", "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def main() -> None:
    config.ensure_output_dirs()
    log("=" * 70)
    log("DATA CLEANING LOG - Banking Customer Churn Analytics")
    log("=" * 70)

    df = pd.read_csv(config.RAW_DATA_PATH)
    n_rows = len(df)
    log(f"Loaded raw dataset: {n_rows} rows x {df.shape[1]} columns")

    checks: list[dict] = []

    def record(check_id: str, check_name: str, status: str, details: str) -> None:
        checks.append({"check_id": check_id, "check_name": check_name,
                       "status": status, "details": details})
        log(f"[{status}] {check_id} {check_name}: {details}")

    # ------------------------------------------------------------------
    # 1. Missing values
    # ------------------------------------------------------------------
    missing_total = int(df.isna().sum().sum())
    if missing_total == 0:
        record("C01", "Missing values", "PASS",
               f"No missing values in any of the {df.shape[1]} columns.")
    else:
        miss_cols = df.columns[df.isna().any()].tolist()
        # Documented strategy: median imputation for numerics, mode for categoricals
        for col in miss_cols:
            if df[col].dtype in (np.number,):
                df[col] = df[col].fillna(df[col].median())
            else:
                df[col] = df[col].fillna(df[col].mode().iloc[0])
        record("C01", "Missing values", "ACTION",
               f"{missing_total} missing values found in {miss_cols}; imputed "
               "(median for numeric, mode for categorical). No records removed.")

    # ------------------------------------------------------------------
    # 2. Duplicates
    # ------------------------------------------------------------------
    dup_mask = df.duplicated()
    n_dupes = int(dup_mask.sum())
    if n_dupes == 0:
        record("C02", "Duplicate records", "PASS",
               "No exact duplicate rows. All customer records retained.")
    else:
        df = df.loc[~dup_mask].reset_index(drop=True)
        record("C02", "Duplicate records", "ACTION",
               f"{n_dupes} exact duplicate rows removed; {len(df)} rows remain.")

    # ------------------------------------------------------------------
    # 3. Data type validation
    # ------------------------------------------------------------------
    type_issues: list[str] = []
    for col in ["CreditScore", "Age", "Tenure", "NumOfProducts", "HasCrCard",
                "IsActiveMember", "Exited", "RowNumber", "CustomerId"]:
        if not pd.api.types.is_numeric_dtype(df[col]):
            df[col] = pd.to_numeric(df[col], errors="coerce")
            type_issues.append(col)
    for col in ["Balance", "EstimatedSalary"]:
        if not pd.api.types.is_float_dtype(df[col]):
            df[col] = pd.to_numeric(df[col], errors="coerce")
            type_issues.append(col)
    for col in CATEGORICAL_DOMAINS:
        if df[col].dtype != object:
            df[col] = df[col].astype(str)
    record("C03", "Data types", "PASS" if not type_issues else "ACTION",
           "All columns validated and coerced to expected types."
           if not type_issues else f"Coerced numeric dtypes for: {type_issues}")

    # ------------------------------------------------------------------
    # 4. Categorical domain validation
    # ------------------------------------------------------------------
    # Trim whitespace in text columns so domains match exactly
    for col in ["Geography", "Gender"]:
        df[col] = df[col].astype(str).str.strip()
    domain_issues = []
    for col, allowed in CATEGORICAL_DOMAINS.items():
        invalid = sorted(set(df[col].unique()) - allowed)
        if invalid:
            domain_issues.append(f"{col}: invalid values {invalid}")
    record("C04", "Categorical domain validation",
           "PASS" if not domain_issues else "ACTION",
           "Geography and Gender domains match the expected business values."
           if not domain_issues else "; ".join(domain_issues))

    # ------------------------------------------------------------------
    # 5. Flag column validation (binary 0/1 columns)
    # ------------------------------------------------------------------
    flag_issues = []
    for col in FLAG_COLUMNS:
        invalid = sorted(set(df[col].dropna().unique()) - {0, 1})
        if invalid:
            flag_issues.append(f"{col}: values outside {{0,1}} = {invalid}")
    record("C05", "Binary flag validation",
           "PASS" if not flag_issues else "ACTION",
           "HasCrCard, IsActiveMember and Exited contain only binary 0/1 values."
           if not flag_issues else "; ".join(flag_issues))

    # ------------------------------------------------------------------
    # 6. Numerical range validation
    # ------------------------------------------------------------------
    range_issues = []
    for col, (low, high) in NUMERIC_RULES.items():
        bad = df[(df[col] < low) | (df[col] > high)] if high else df[df[col] < low]
        if len(bad) > 0:
            range_issues.append(
                f"{col}: {len(bad)} values outside range [{low}, {high}]"
            )
    record("C06", "Numerical range validation",
           "PASS" if not range_issues else "ACTION",
           "All numeric columns fall within documented business-rule bounds."
           if not range_issues else "; ".join(range_issues))

    # ------------------------------------------------------------------
    # 7. Business key consistency (CustomerId)
    # ------------------------------------------------------------------
    cust_dupes = int(df["CustomerId"].duplicated().sum())
    negative_ids = int((df["CustomerId"] <= 0).sum())
    record("C07", "CustomerId consistency",
           "PASS" if (cust_dupes == 0 and negative_ids == 0) else "ACTION",
           f"CustomerId is unique across all records ({len(df)} distinct ids), "
           "no non-positive ids." if (cust_dupes == 0 and negative_ids == 0)
           else f"duplicates={cust_dupes}, non-positive={negative_ids}")

    # ------------------------------------------------------------------
    # 8. Final validation summary
    # ------------------------------------------------------------------
    actions = [c for c in checks if c["status"] == "ACTION"]
    record("C08", "Cleaning summary", "PASS",
           f"Cleaning finished. Rows before={n_rows}, rows after={len(df)}, "
           f"checks executed={len(checks)}, actions taken={len(actions)}.")

    # ------------------------------------------------------------------
    # Write data quality report
    # ------------------------------------------------------------------
    quality_report = pd.DataFrame(checks)
    quality_report.to_csv(config.OUTPUT_PYTHON / "data_quality_report.csv", index=False)
    log(f"Data quality report written to {config.OUTPUT_PYTHON / 'data_quality_report.csv'}")

    # Save the cleaned base dataset (before feature engineering) for traceability
    cleaned_path = config.PROJECT_ROOT / "dataset" / "processed" / "Banking_Customer_Churn_Cleaned_base.csv"
    df.to_csv(cleaned_path, index=False)
    log(f"Cleaned base dataset written to {cleaned_path.name} ({len(df)} rows)")
    log("DATA CLEANING COMPLETE")


if __name__ == "__main__":
    main()
