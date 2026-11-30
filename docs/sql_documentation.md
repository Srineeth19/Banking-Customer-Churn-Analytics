# MySQL Database & SQL Business Analysis - Documentation

> Banking Customer Churn & Risk Analytics
> Source code: `sql/database_setup.sql`, `sql/data_validation.sql`,
> `sql/data_analysis.sql`, `sql/advanced_queries.sql`,
> `sql/risk_analysis.sql`, `sql/views.sql`, `python/import_customers.py`,
> `python/export_analysis_results.py`
> Generated outputs: `outputs/sql/*`, `outputs/logs/database_import_log.txt`,
> `outputs/logs/sql_execution_log.txt`

## 1. Purpose

Store the cleaned dataset in MySQL and run 25 business-analysis queries
that answer the bank's churn questions, using joins, CTEs, subqueries,
CASE statements, aggregates, window functions and views.

## 2. Database setup (`sql/database_setup.sql`)

- Creates the existing database `banking_analytics` (utf8mb4).
- Creates the `customers` table with all **18 analytical columns** and
  `CustomerId` as the **primary key**.
- Adds business-rule `CHECK` constraints (Exited ∈ (0,1), NumOfProducts
  1-4, binary flags, age/tenure/balance/salary ranges).
- Adds supporting indexes (defined inline so the script is idempotent).
- All statements use `IF NOT EXISTS` - re-running never deletes records.

## 3. Data import (`python/import_customers.py`)

Professional loading safeguards (see `outputs/logs/database_import_log.txt`):

- Connects to the local MySQL Server; **credentials come only from
  environment variables** (`DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`,
  `DB_PASSWORD`) - never hardcoded.
- Creates database/table from `database_setup.sql` if missing.
- Imports in **batches of 1,000** with typed row conversion (Decimal for
  monetary values, NULL-safe).
- Uses `INSERT ... ON DUPLICATE KEY UPDATE` so re-runs **cannot create
  duplicates** and cannot lose records.
- Full **transaction with rollback** on any failure.
- Verifies imported counts against the CSV.

**Actual import result:** 10,000 rows loaded; verification PASS -
CSV rows = DB rows = 10,000; distinct CustomerIds = 10,000; churned = 2,037.

## 4. Data validation (`sql/data_validation.sql`)

Seven checks executed against the loaded table - all PASS:

| Check | Expected | Actual |
|---|---|---|
| V1 row count | 10,000 | 10,000 |
| V2 nulls across all columns | 0 | 0 |
| V3 duplicate CustomerId | 0 | 0 |
| V4 categorical domains | all valid | all valid |
| V5 numeric ranges | all valid | all valid |
| V6 Exited integrity | 0 invalid | 0 invalid |
| V7 segment consistency | Active 5,151 / Inactive 4,849 | matches |

## 5. The 25 business queries

Each query is marked in its SQL file with `-- @QUERY <output.csv> :: <title>`.
`python/export_analysis_results.py` parses these markers, executes each
block and saves the **actual result set** as a CSV.

### Basic SQL (queries 01-05)

| # | Query / output file | Purpose & business interpretation |
|---|---|---|
| 01 | `query_01_customer_count.csv` | Total customers = 10,000. The denominator for every churn metric. |
| 02 | `query_02_churn_count.csv` | Churned customers = 2,037. The absolute customer loss. |
| 03 | `query_03_retained_customers.csv` | Retained customers = 7,963. The surviving base. |
| 04 | `query_04_overall_churn_rate.csv` | Overall churn rate **20.37%** (retention 79.63%) via CASE. |
| 05 | `query_05_geography_analysis.csv` | France 16.15%, Germany 32.44%, Spain 16.67% - Germany is the churn hotspot. |

### Aggregations (queries 06-10)

| # | Query / output file | Purpose & business interpretation |
|---|---|---|
| 06 | `query_06_gender_analysis.csv` | Churn by gender - gender is a minor differentiator. |
| 07 | `query_07_age_analysis.csv` | Churn climbs from 7.56% (18-29) to 27.95% (60+). Age is a top risk factor. |
| 08 | `query_08_tenure_analysis.csv` | Churn ~21% across tenure bands - tenure is a weak driver. |
| 09 | `query_09_activity_analysis.csv` | Inactive 26.85% vs Active 14.27% - inactivity is the key behavioural signal. |
| 10 | `query_10_product_analysis.csv` | 1 product: 27.71%; 2 products: 7.58% - multi-product relationships protect retention. |

### Financial analysis (queries 11-14)

| # | Query / output file | Purpose & business interpretation |
|---|---|---|
| 11 | `query_11_balance_analysis.csv` | Balance segments with average/total balance and churn - High (100k+) churns at 25.23%. |
| 12 | `query_12_high_balance_churn.csv` | Top 50 churned customers with balance ≥ 100k, ranked by balance - the priority retention list. |
| 13 | `query_13_salary_analysis.csv` | Average salary by churn status + churn per salary segment - affluent churn is visible per band. |
| 14 | `query_14_credit_score_analysis.csv` | Poor (<550) credit churns at 22.70% - lowest credit quality needs support. |

### Advanced SQL (queries 15-20)

| # | Query / output file | Purpose & business interpretation |
|---|---|---|
| 15 | `query_15_customer_segments.csv` | CTE + window function: Geography × AgeGroup segments ranked by churn "lift" vs the overall rate. |
| 16 | `query_16_above_average_balance.csv` | 5,919 customers above the average balance, ranked - the affluent base. |
| 17 | `query_17_below_average_credit.csv` | 4,937 customers below-average credit score - financial-health campaign list. |
| 18 | `query_18_geography_ranking.csv` | Market league table ranked by churn rate and customer count. |
| 19 | `query_19_segment_ranking.csv` | UNION ALL of age/balance/tenure/credit segments ranked by churn - one worst-segment table. |
| 20 | `query_20_customer_cte_analysis.csv` | CTE engagement segments (Single/Multi-product × Active/Inactive) with churn - defines retention playbooks. |

### Window functions & risk analysis (queries 21-25)

| # | Query / output file | Purpose & business interpretation |
|---|---|---|
| 21 | `query_21_balance_ranking.csv` | RANK + PERCENT_RANK of all 10,000 customers by balance - deposit concentration. |
| 22 | `query_22_cumulative_balance.csv` | Running total & cumulative share of balances - concentration quantifiable. |
| 23 | `query_23_inactive_high_balance.csv` | 3,070 inactive customers with balance ≥ 50k, ranked with cumulative exposure - the "silent high-value" list. |
| 24 | `query_24_risk_analysis.csv` | CASE-based risk banding of CustomerStatus × AgeGroup vs the overall rate - mirrors the Python risk logic. |
| 25 | `query_25_retention_view.csv` | Retention KPIs computed **from the view** `v_customer_retention_analysis` - validates the view reproduces headline KPIs. |

## 6. View (`sql/views.sql`)

`v_customer_retention_analysis` exposes all customer-level retention
attributes plus `churned_balance` (balance at risk if the customer
churned). Business users and Power BI consume this view so the CASE logic
lives in one auditable place.

## 7. Output files generated

- 25 CSV files in `outputs/sql/` - **actual query results** (1-row
  summaries to 10,000-row rankings), exported by
  `python/export_analysis_results.py`.
- `outputs/logs/sql_execution_log.txt` - execution log with row counts
  and timings for every query.
- `outputs/logs/database_import_log.txt` - import and verification log.

## 8. Validation performed

- Import verification: DB rows = CSV rows = 10,000; distinct CustomerIds =
  10,000.
- SQL vs Python KPI consistency (via `python/validate_report.py`):
  total customers, churned count and churn rate match the Python EDA
  outputs exactly; geography churn rates identical between EDA summaries
  and SQL query 05.
- All 25 queries executed successfully on the MySQL-compatible server
  (MariaDB 11.8, MySQL dialect); no empty result files exist.
