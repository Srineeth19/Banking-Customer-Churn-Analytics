# Feature Engineering & Exploratory Data Analysis - Documentation

> Banking Customer Churn & Risk Analytics
> Source code: `python/feature_engineering.py`, `python/eda_analysis.py`
> Generated outputs: `dataset/processed/Banking_Customer_Churn_Cleaned.csv`,
> `outputs/eda/*`

## 1. Purpose

Transform the cleaned base dataset into the 18-column analytical dataset
used by MySQL, Power BI and the risk segmentation, then explore churn
patterns across 12 visualizations to ground every business finding and
risk-scoring rule in actual data.

## 2. Input files

| Input | Path |
|---|---|
| Cleaned base dataset (14 columns) | `dataset/processed/Banking_Customer_Churn_Cleaned_base.csv` |

## 3. Feature engineering (`python/feature_engineering.py`)

Six documented segmentation columns derived from the raw attributes:

| Feature | Boundaries / mapping | Justification |
|---|---|---|
| `AgeGroup` | 18-29, 30-39, 40-49, 50-59, 60+ | 10-year lifecycle bands; churn rises monotonically with age |
| `TenureGroup` | 0-2 yrs, 3-5 yrs, 6-8 yrs, 9-10 yrs | Tenure spans 0-10; granularity focuses on the short-tenure risk zone |
| `BalanceSegment` | Zero Balance, Low (0-50k), Medium (50k-100k), High (100k+) | Zero-balance customers behave distinctly; 50k/100k are standard high-value thresholds |
| `CreditScoreCategory` | Poor (<550), Fair (550-650), Good (650-750), Excellent (750+) | Standard credit-score banding |
| `CustomerStatus` | Active / Inactive from `IsActiveMember` | Direct, auditable mapping |
| `EstimatedSalarySegment` | Low (<30k), Medium (30k-60k), High (60k-100k), Premium (100k+) | Even bands over the observed salary range |

- `CustomerId` is retained as the business key.
- `RowNumber` (synthetic index) and `Surname` (privacy-sensitive) are
  excluded from analytical features.
- Final export: `dataset/processed/Banking_Customer_Churn_Cleaned.csv`
  - **10,000 rows × 18 columns**, validated for row count, unique keys and
  zero missing values before export.

## 4. EDA (`python/eda_analysis.py`)

A professional banking theme (navy/white, red for churn, green for
retained) is applied via `config.THEME`. Twelve visualizations are
generated, each titled, labelled, annotated with counts and percentages,
and followed by a business interpretation:

| # | Chart file | Insight |
|---|---|---|
| 1 | `churn_distribution.png` | 20.37% overall churn |
| 2 | `geography_churn.png` | Germany 32.44% >> France 16.15% |
| 3 | `age_group_churn.png` | Churn rises with age: 7.56% (18-29) → 27.95% (60+) |
| 4 | `gender_churn.png` | Gender shows a small churn difference |
| 5 | `activity_churn.png` | Inactive 26.85% vs Active 14.27% |
| 6 | `product_usage_churn.png` | Single-product 27.71% vs 2-product 7.58% |
| 7 | `balance_churn.png` | High-balance (100k+) churns at 25.23% |
| 8 | `credit_score_churn.png` | Poor (<550) churns at 22.70% |
| 9 | `tenure_churn.png` | Tenure is a weak driver (~21% flat) |
| 10 | `salary_churn.png` | Salary band churn range 19.08%-20.84% |
| 11 | `credit_card_churn.png` | Card holders 20.18% vs non-holders 20.81% |
| 12 | `balance_distribution.png` | Churned customers' balances skew higher |

## 5. Output files generated

| Output | Contents |
|---|---|
| `dataset/processed/Banking_Customer_Churn_Cleaned.csv` | Final 18-column analytical dataset (MySQL & Power BI source) |
| `outputs/python/feature_engineering_summary.txt` | Segmentation boundaries, rationale, per-segment distributions, validation |
| `outputs/eda/*.png` (12 files) | All visualizations at 150 dpi |
| `outputs/eda/geography_churn_summary.csv` | Geography-wise counts & churn rates |
| `outputs/eda/age_churn_summary.csv` | Age-group-wise counts & churn rates |
| `outputs/eda/activity_churn_summary.csv` | Activity-wise counts & churn rates |
| `outputs/eda/product_churn_summary.csv` | Product-count-wise counts & churn rates |
| `outputs/eda/business_insights.md` | Auto-generated findings report with actual values |

## 6. Business interpretation highlights

1. **Churn is strongly age-driven** - the 60+ band churns at
   ~3.7x the 18-29 band; aging customers are the top retention priority.
2. **Inactivity is the strongest behavioural signal** - inactive
   customers churn at almost double the rate of active members.
3. **Product attachment protects the relationship** - single-product
   customers churn at ~3.7x the rate of 2-product customers.
4. **Geography matters** - Germany's churn (32.44%) is double France's
   (16.15%), warranting market-specific retention campaigns.
5. **High-balance churn is expensive** - churned customers hold
   185,588,094.63 in balances (24.26% of total balance).
6. **Tenure and salary are weak churn drivers** in this dataset and are
   weighted accordingly in the risk score.

## 7. Validation performed

- Engineered dataset assertions: row count preserved (10,000), CustomerId
  unique, zero missing values, exact column order.
- Chart generation verified: all 12 PNGs written and non-empty.
- Summary CSVs cross-checked against the cleaned dataset (counts and
  churn rates match the raw aggregates).
- No time-series or monthly trends are claimed: the dataset has no
  transaction dates.
