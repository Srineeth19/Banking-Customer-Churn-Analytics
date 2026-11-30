# Data Exploration & Cleaning - Documentation

> Banking Customer Churn & Risk Analytics
> Source code: `python/data_exploration.py`, `python/data_cleaning.py`
> Generated outputs: `outputs/python/*`

## 1. Purpose

Profile and validate the raw Kaggle dataset before any analysis: confirm
the dataset shape, detect missing values, duplicates, invalid values and
range violations, then produce a clean, MySQL/Power BI-ready dataset with
documented segmentation features.

## 2. Input files

| Input | Path |
|---|---|
| Raw dataset (Kaggle - Bank Customer Churn Modelling) | `dataset/raw/Churn_Modelling.csv` |

The raw file contains **10,000 rows × 14 columns** (RowNumber, CustomerId,
Surname, CreditScore, Geography, Gender, Age, Tenure, Balance,
NumOfProducts, HasCrCard, IsActiveMember, EstimatedSalary, Exited).

## 3. Processing steps

### `python/data_exploration.py` (Stage 1)

1. Read the raw CSV and record dataset dimensions.
2. Build a column information table (dtype, non-null count, unique counts).
3. Missing-value analysis per column.
4. Duplicate detection on all 14 columns and on the `CustomerId` key.
5. Unique-value (domain) analysis for categorical columns.
6. Descriptive statistics for all numeric columns.
7. Churn distribution (Exited = 0/1 with counts and percentages).

### `python/data_cleaning.py` (Stage 2)

Seven documented checks, executed in order (each recorded in the data
quality report):

| ID | Check | Rule |
|---|---|---|
| C01 | Missing values | Report per column; impute (median for numeric, mode for categorical) if present - no records removed |
| C02 | Duplicate records | Remove only exact duplicates (none found) |
| C03 | Data types | Coerce numeric columns, ensure text columns are strings |
| C04 | Categorical domains | Geography ∈ {France, Germany, Spain}; Gender ∈ {Male, Female}; trim whitespace |
| C05 | Binary flags | HasCrCard, IsActiveMember, Exited ∈ {0, 1} |
| C06 | Numerical ranges | CreditScore 300-850; Age 18-100; Tenure 0-10; Balance/EstimatedSalary ≥ 0; NumOfProducts 1-4 |
| C07 | CustomerId consistency | Unique, positive across all records |

The cleaning stage deliberately **does not remove records** unless they
are exact duplicates; no legitimate customer was dropped.

## 4. Key functions

- `data_exploration.main()` - orchestrates exploration and writes the
  text/CSV reports.
- `data_cleaning.log()` - timestamped logger writing to
  `outputs/logs/data_cleaning_log.txt`.
- `data_cleaning.NUMERIC_RULES` / `CATEGORICAL_DOMAINS` - the documented
  business-rule tables used for validation.

## 5. Output files generated

| Output | Contents |
|---|---|
| `outputs/python/dataset_information.txt` | Dimensions, column dtypes, non-null counts, target definition, categorical domain counts |
| `outputs/python/missing_values_report.csv` | Missing count & % per column, status flag |
| `outputs/python/duplicate_analysis.txt` | Exact-duplicate count, CustomerId duplicate count, action taken |
| `outputs/python/descriptive_statistics.csv` | Full `describe()` statistics for all numeric columns |
| `outputs/python/churn_distribution.csv` | Churned/retained counts and percentages |
| `outputs/python/data_quality_report.csv` | All 7 cleaning checks with status |
| `outputs/logs/data_cleaning_log.txt` | Timestamped execution log |
| `dataset/processed/Banking_Customer_Churn_Cleaned_base.csv` | Cleaned base dataset, 14 columns (12 analytical + RowNumber + Surname); the feature-engineering stage (`docs/eda_documentation.md`) appends the 6 segmentation columns and writes the final 18-column dataset |

## 6. Actual results

- Dataset: **10,000 rows × 14 columns**.
- Missing values: **0** across all columns.
- Duplicates: **0** exact duplicate rows; **0** duplicate CustomerIds.
- All categorical domains valid; all binary flags valid; all numeric
  values within documented ranges.
- Churn distribution: **2,037 churned (20.37%)** vs **7,963 retained
  (79.63%)**.
- All 7 cleaning checks returned **PASS** (0 actions required).

## 7. Validation performed

- Row count preserved through cleaning: 10,000 → 10,000.
- `CustomerId` remains unique after cleaning.
- Data quality report written and verified (all statuses `PASS`).
- Values in `churn_distribution.csv` match the raw dataset's `Exited`
  counts exactly.
