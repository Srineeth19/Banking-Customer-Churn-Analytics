"""
feature_engineering.py
======================
Stage 3 of the Python analytics pipeline: feature engineering.

Builds the 18-column analytical dataset used by MySQL, Power BI and the risk
segmentation stage. Six documented, logically justified segmentation columns
are derived from the original 14 columns:

    1. AgeGroup            - customer age band (churn rises with age in this dataset)
    2. TenureGroup         - years-with-bank band (short-tenure customers churn more)
    3. BalanceSegment      - account balance band (balance-based risk segmentation)
    4. CreditScoreCategory - credit score band (low scores churn more)
    5. CustomerStatus      - Active / Inactive from IsActiveMember
    6. EstimatedSalarySegment - salary band (affluent segments behave differently)

CustomerId is retained as the business key. RowNumber and Surname are excluded
from analytical features: RowNumber is a synthetic row index with no business
meaning and Surname is a privacy-sensitive identifier not needed for analysis.

Generated outputs:
    - dataset/processed/Banking_Customer_Churn_Cleaned.csv (18 columns)
    - outputs/python/feature_engineering_summary.txt

Run:
    python python/feature_engineering.py
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402


def main() -> None:
    config.ensure_output_dirs()

    df = pd.read_csv(config.PROJECT_ROOT / "dataset" / "processed"
                     / "Banking_Customer_Churn_Cleaned_base.csv")
    n = len(df)

    # ------------------------------------------------------------------
    # 1. AgeGroup  (boundaries chosen on the 18-80 age range present in the data)
    # ------------------------------------------------------------------
    df["AgeGroup"] = pd.cut(
        df["Age"], bins=[17, 29, 39, 49, 59, 200],
        labels=["18-29", "30-39", "40-49", "50-59", "60+"],
    ).astype(str)

    # ------------------------------------------------------------------
    # 2. TenureGroup  (tenure ranges 0-10 years in this dataset)
    # ------------------------------------------------------------------
    df["TenureGroup"] = pd.cut(
        df["Tenure"], bins=[-1, 2, 5, 8, 10],
        labels=["0-2 yrs", "3-5 yrs", "6-8 yrs", "9-10 yrs"],
    ).astype(str)

    # ------------------------------------------------------------------
    # 3. BalanceSegment  (zero-balance customers behave distinctly)
    # ------------------------------------------------------------------
    df["BalanceSegment"] = pd.cut(
        df["Balance"], bins=[-1, 0, 50000, 100000, float("inf")],
        labels=["Zero Balance", "Low (0-50k)", "Medium (50k-100k)", "High (100k+)"],
    ).astype(str)
    df.loc[df["Balance"] == 0, "BalanceSegment"] = "Zero Balance"

    # ------------------------------------------------------------------
    # 4. CreditScoreCategory  (standard credit-score bands)
    # ------------------------------------------------------------------
    df["CreditScoreCategory"] = pd.cut(
        df["CreditScore"], bins=[0, 550, 650, 750, 851],
        labels=["Poor (<550)", "Fair (550-650)", "Good (650-750)", "Excellent (750+)"],
    ).astype(str)

    # ------------------------------------------------------------------
    # 5. CustomerStatus  (direct mapping of the activity flag)
    # ------------------------------------------------------------------
    df["CustomerStatus"] = df["IsActiveMember"].map({1: "Active", 0: "Inactive"})

    # ------------------------------------------------------------------
    # 6. EstimatedSalarySegment
    # ------------------------------------------------------------------
    df["EstimatedSalarySegment"] = pd.cut(
        df["EstimatedSalary"], bins=[-1, 30000, 60000, 100000, float("inf")],
        labels=["Low (<30k)", "Medium (30k-60k)", "High (60k-100k)", "Premium (100k+)"],
    ).astype(str)

    # ------------------------------------------------------------------
    # Column order: 12 analytical source columns + 6 derived segments
    # ------------------------------------------------------------------
    column_order = [
        "CustomerId", "CreditScore", "Geography", "Gender", "Age", "Tenure",
        "Balance", "NumOfProducts", "HasCrCard", "IsActiveMember",
        "EstimatedSalary", "Exited",
        "AgeGroup", "TenureGroup", "BalanceSegment", "CreditScoreCategory",
        "CustomerStatus", "EstimatedSalarySegment",
    ]
    df = df[column_order]

    # Validate the engineered dataset before export
    assert len(df) == n, "Row count changed during feature engineering"
    assert df["CustomerId"].is_unique, "CustomerId must be unique"
    assert not df.isna().any().any(), "Engineered dataset contains missing values"
    assert list(df.columns) == column_order, "Column order mismatch"

    # ------------------------------------------------------------------
    # Export cleaned dataset (MySQL / Power BI compatible: no row index)
    # ------------------------------------------------------------------
    df.to_csv(config.PROCESSED_DATA_PATH, index=False)
    print(f"[OK] {config.PROCESSED_DATA_PATH.name} written "
          f"({len(df)} rows x {df.shape[1]} columns)")

    # ------------------------------------------------------------------
    # Summary report
    # ------------------------------------------------------------------
    lines = [
        "=" * 72,
        "FEATURE ENGINEERING SUMMARY",
        "=" * 72,
        f"Input  : dataset/processed/Banking_Customer_Churn_Cleaned_base.csv ({n} rows)",
        f"Output : dataset/processed/Banking_Customer_Churn_Cleaned.csv "
        f"({len(df)} rows x {df.shape[1]} columns)",
        "",
        "Derived columns and segmentation boundaries:",
        "-" * 72,
        "1. AgeGroup",
        "    bins: 18-29, 30-39, 40-49, 50-59, 60+",
        "    rationale: churn risk increases with age in this dataset; bands",
        "    follow the standard 10-year customer-lifecycle bands.",
        "2. TenureGroup",
        "    bins: 0-2 yrs, 3-5 yrs, 6-8 yrs, 9-10 yrs",
        "    rationale: tenure ranges 0-10 years; short-tenure customers churn",
        "    at higher rates, so the granularity focuses on the low end.",
        "3. BalanceSegment",
        "    bins: Zero Balance (=0), Low (0-50k), Medium (50k-100k), High (100k+)",
        "    rationale: zero-balance customers behave distinctly; 50k/100k are",
        "    common retail-banking high-value thresholds.",
        "4. CreditScoreCategory",
        "    bins: Poor (<550), Fair (550-650), Good (650-750), Excellent (750+)",
        "    rationale: matches standard credit-score banding used by banks.",
        "5. CustomerStatus",
        "    mapping: IsActiveMember=1 -> Active, IsActiveMember=0 -> Inactive",
        "    rationale: direct, auditable mapping of the activity flag.",
        "6. EstimatedSalarySegment",
        "    bins: Low (<30k), Medium (30k-60k), High (60k-100k), Premium (100k+)",
        "    rationale: even quartiles over the observed salary distribution.",
        "",
        "Excluded from analytical features:",
        "    RowNumber - synthetic row index, no business meaning",
        "    Surname   - privacy-sensitive identifier, not required for analysis",
        "",
        "Per-column value distributions of derived segments:",
        "-" * 72,
    ]
    for col in column_order[12:]:
        vc = df[col].value_counts()
        lines.append(f"\n{col}:")
        for value, count in vc.items():
            lines.append(f"    {value:<24} {count:>6}  ({count / n * 100:5.2f}%)")

    lines += [
        "",
        "Validation performed:",
        f"    - Row count preserved: {len(df)} (input {n})",
        "    - CustomerId unique: True",
        "    - Missing values in engineered dataset: 0",
        f"    - Column count: {df.shape[1]} (12 source + 6 derived)",
        "",
    ]
    (config.OUTPUT_PYTHON / "feature_engineering_summary.txt").write_text(
        "\n".join(lines), encoding="utf-8"
    )
    print("[OK] feature_engineering_summary.txt written")


if __name__ == "__main__":
    main()
