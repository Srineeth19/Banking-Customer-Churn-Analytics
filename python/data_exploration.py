"""
data_exploration.py
===================
Stage 1 of the Python analytics pipeline: dataset exploration.

Reads the raw Kaggle dataset (dataset/raw/Churn_Modelling.csv) and produces a
complete first-pass profile of the data:

    - Dataset dimensions (rows x columns)
    - Column information (name, dtype, non-null count)
    - Data types
    - Missing value analysis
    - Duplicate detection
    - Unique value analysis (categorical domains)
    - Descriptive statistics (numeric columns)
    - Churn distribution (Exited = 1 / 0)

Generated outputs (all saved under outputs/python/):
    - dataset_information.txt
    - missing_values_report.csv
    - duplicate_analysis.txt
    - descriptive_statistics.csv
    - churn_distribution.csv

Run:
    python python/data_exploration.py
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402


def main() -> None:
    config.ensure_output_dirs()
    config.OUTPUT_PYTHON.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # 1. Load raw dataset
    # ------------------------------------------------------------------
    df = pd.read_csv(config.RAW_DATA_PATH)
    n_rows, n_cols = df.shape

    # ------------------------------------------------------------------
    # 2. Dataset information (text report)
    # ------------------------------------------------------------------
    info_lines = [
        "=" * 70,
        "BANK CUSTOMER CHURN - DATASET INFORMATION REPORT",
        "=" * 70,
        f"Source file            : {config.RAW_DATA_PATH.name}",
        f"Dataset dimensions     : {n_rows} rows x {n_cols} columns",
        "",
        "-" * 70,
        "COLUMN INFORMATION",
        "-" * 70,
    ]
    dtype_summary = df.dtypes.astype(str)
    for col in df.columns:
        non_null = df[col].notna().sum()
        info_lines.append(
            f"{col:<20} | dtype={dtype_summary[col]:<10} | non-null={non_null:>5} "
            f"| unique={df[col].nunique():>5}"
        )
    info_lines += [
        "",
        "-" * 70,
        "TARGET VARIABLE",
        "-" * 70,
        "Exited = 1 : customer churned (left the bank)",
        "Exited = 0 : customer retained (remained with the bank)",
    ]
    (config.OUTPUT_PYTHON / "dataset_information.txt").write_text(
        "\n".join(info_lines), encoding="utf-8"
    )
    print("[OK] dataset_information.txt written")

    # ------------------------------------------------------------------
    # 3. Missing values report
    # ------------------------------------------------------------------
    missing_report = (
        df.isna()
        .sum()
        .rename("missing_count")
        .to_frame()
        .assign(missing_percent=lambda d: (d["missing_count"] / n_rows * 100).round(4))
        .reset_index()
        .rename(columns={"index": "column"})
    )
    missing_report["status"] = (
        "OK" if (missing_report["missing_count"] == 0).all() else "NEEDS_ATTENTION"
    )
    missing_report.to_csv(
        config.OUTPUT_PYTHON / "missing_values_report.csv", index=False
    )
    print("[OK] missing_values_report.csv written")

    # ------------------------------------------------------------------
    # 4. Duplicate analysis
    # ------------------------------------------------------------------
    full_dupes = int(df.duplicated().sum())
    # RowNumber is a synthetic row index; duplicates on all 14 columns are true duplicates
    dup_lines = [
        "=" * 70,
        "DUPLICATE ANALYSIS REPORT",
        "=" * 70,
        f"Total rows in dataset            : {n_rows}",
        f"Exact duplicate rows (all 14 cols): {full_dupes}",
        f"Duplicate rate                    : {full_dupes / n_rows * 100:.4f}%",
        "",
    ]
    if full_dupes == 0:
        dup_lines.append("RESULT: No exact duplicate records found. No rows removed.")
    else:
        dup_lines.append(
            "RESULT: Duplicate records found. They will be removed in the cleaning stage."
        )
    # Check duplicates on the business key CustomerId
    cust_dupes = int(df["CustomerId"].duplicated().sum())
    dup_lines += [
        "",
        f"Duplicate CustomerId values       : {cust_dupes} "
        "(CustomerId is the intended business key)",
    ]
    (config.OUTPUT_PYTHON / "duplicate_analysis.txt").write_text(
        "\n".join(dup_lines), encoding="utf-8"
    )
    print("[OK] duplicate_analysis.txt written")

    # ------------------------------------------------------------------
    # 5. Unique value analysis (categorical domains)
    # ------------------------------------------------------------------
    categorical_cols = ["Geography", "Gender", "NumOfProducts", "HasCrCard",
                        "IsActiveMember", "Exited"]
    unique_lines = [
        "=" * 70,
        "UNIQUE VALUE ANALYSIS (CATEGORICAL DOMAINS)",
        "=" * 70,
    ]
    for col in categorical_cols:
        vc = df[col].value_counts(dropna=False)
        unique_lines.append(f"\n{col}  (unique values: {df[col].nunique()})")
        for value, count in vc.items():
            unique_lines.append(
                f"    {str(value):<12} : {count:>6}  ({count / n_rows * 100:.2f}%)"
            )
    (config.OUTPUT_PYTHON / "dataset_information.txt").write_text(
        open(config.OUTPUT_PYTHON / "dataset_information.txt", encoding="utf-8").read()
        + "\n"
        + "\n".join(unique_lines),
        encoding="utf-8",
    )
    print("[OK] unique value analysis appended to dataset_information.txt")

    # ------------------------------------------------------------------
    # 6. Descriptive statistics
    # ------------------------------------------------------------------
    numeric_cols = [
        "CreditScore", "Age", "Tenure", "Balance",
        "NumOfProducts", "HasCrCard", "IsActiveMember", "EstimatedSalary",
    ]
    stats = df[numeric_cols].describe().round(4)
    stats.to_csv(config.OUTPUT_PYTHON / "descriptive_statistics.csv")
    print("[OK] descriptive_statistics.csv written")

    # ------------------------------------------------------------------
    # 7. Churn distribution
    # ------------------------------------------------------------------
    churn = (
        df["Exited"]
        .value_counts()
        .sort_index()
        .rename_axis("Exited")
        .rename("customer_count")
        .reset_index()
    )
    churn["status"] = churn["Exited"].map({0: "Retained", 1: "Churned"})
    churn["percent"] = (churn["customer_count"] / n_rows * 100).round(4)
    churn["status_label"] = churn["status"]
    churn.to_csv(config.OUTPUT_PYTHON / "churn_distribution.csv", index=False)
    print("[OK] churn_distribution.csv written")

    churned = int(churn.loc[churn["Exited"] == 1, "customer_count"].iloc[0])
    print(
        f"\nExploration complete: {n_rows} customers, "
        f"{churned} churned ({churned / n_rows * 100:.2f}%), "
        f"{n_rows - churned} retained."
    )


if __name__ == "__main__":
    main()
