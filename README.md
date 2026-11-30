# Banking Customer Churn & Risk Analytics Dashboard

A complete, end-to-end **Data Analytics portfolio project**: Python data
pipeline → MySQL database → 25 advanced SQL business queries → customer
churn risk segmentation → machine learning → interactive **three-page
Power BI dashboard** with DAX.

Built with Python, SQL, MySQL, MySQL Workbench, Power BI Desktop, Pandas,
NumPy, Matplotlib, Seaborn, Scikit-learn, DAX, Git and GitHub.

> **Source code and generated outputs are stored separately.** The
> repository contains both the executable code (`python/`, `sql/`,
> `powerbi/`) and the actual results it produced (`outputs/`,
> `screenshots/`, `dataset/processed/`), each linked in the docs so every
> number can be traced to the script that produced it.

---

## 1. Project overview

Banks lose revenue when account holders discontinue their banking
relationships. This project builds an analytics solution that helps
banking management understand churn patterns, identify high-churn
segments, find at-risk customers, measure financial exposure, and
prioritise retention actions - through a single interactive dashboard.

## 2. Business problem

- **Who is leaving?** - churn by demographics, geography, activity,
  products, balance and credit quality.
- **What does churn cost?** - balance exposure of churned customers.
- **Who is at risk next?** - customer-level risk scoring and calibrated
  churn probabilities.
- **What should we do?** - segment-specific retention recommendations.

**Important:** this project studies **customer churn risk**, not
credit-default risk. The dataset contains no loan repayment or default
information, and no such claims are made anywhere.

## 3. Project objectives

- Understand customer churn patterns and demographic influences.
- Identify customer segments with high churn and the customers at risk.
- Analyze account balances, inactive customers and product usage.
- Quantify financial exposure associated with churned customers.
- Support data-driven retention decisions with an interactive dashboard.

## 4. Dataset source

**Kaggle - Bank Customer Churn Modelling**
[https://www.kaggle.com/datasets/shrutimechlearn/churn-modelling](https://www.kaggle.com/datasets/shrutimechlearn/churn-modelling)

- File: `Churn_Modelling.csv`
- **10,000 customer records × 14 columns**
- Target: `Exited` (1 = churned, 0 = retained)
- **2,037 churned (20.37%)**, no missing values, no duplicates

> **Download note:** Kaggle requires authentication. The identical
> `Churn_Modelling.csv` was sourced from a public mirror for execution in
> this environment. Place your own Kaggle download in
> `dataset/raw/Churn_Modelling.csv` to reproduce everything. The raw CSV
> is **not** committed to GitHub by default (see `.gitignore`) - provide
> the Kaggle link instead when publishing.

## 5. Technology stack

| Layer | Tools / libraries |
|---|---|
| Python | Pandas, NumPy, Matplotlib, Seaborn, Scikit-learn, MySQL Connector, SQLAlchemy |
| Database | MySQL Server (MySQL 8.x / MariaDB compatible), MySQL Workbench |
| BI | Microsoft Power BI Desktop, DAX |
| VCS | Git / GitHub |

## 6. Project architecture

```
Kaggle Dataset
      ↓
Python Data Ingestion
      ↓
Data Cleaning & Validation
      ↓
Feature Engineering
      ↓
Exploratory Data Analysis
      ↓
MySQL Database (banking_analytics.customers)
      ↓
Advanced SQL Analysis (25 queries)
      ↓
Customer Churn Risk Segmentation + ML
      ↓
Power BI Data Modeling
      ↓
DAX Measures
      ↓
Interactive 3-Page Dashboard
      ↓
Business Insights
      ↓
GitHub Publication
```

Every stage's output feeds the next stage: the cleaned CSV is loaded to
MySQL, SQL results and risk scores are exported as CSVs, and the Power
BI fact table is generated from the risk stage.

## 7. Data preprocessing

- **Exploration:** dimensions, dtypes, missing values, duplicates,
  domains, descriptive statistics, churn distribution.
- **Cleaning:** 7 documented quality checks (missing, duplicates, types,
  domains, flags, ranges, key integrity) - **no records removed**; the
  dataset was already clean.
- **Feature engineering:** 6 segmentation columns (`AgeGroup`,
  `TenureGroup`, `BalanceSegment`, `CreditScoreCategory`,
  `CustomerStatus`, `EstimatedSalarySegment`) with documented boundaries.

See `docs/data_cleaning_documentation.md`.

## 8. Exploratory data analysis

12 professional visualizations with counts, percentages and business
interpretations (churn distribution, geography, age, gender, activity,
products, balance, credit score, tenure, salary, credit card, balance
distribution). See `outputs/eda/` and `docs/eda_documentation.md`.

## 9. SQL business analysis

- `banking_analytics.customers` table with `CustomerId` primary key,
  constraints and indexes.
- Batched, transactional, idempotent Python-to-MySQL import (credentials
  from environment variables only).
- **25 business queries** (basic, aggregations, financial, advanced,
  window functions, risk) with **actual results** in `outputs/sql/`.
- One retention analysis view: `v_customer_retention_analysis`.

See `docs/sql_documentation.md`.

## 10. Risk segmentation methodology

A transparent **heuristic** risk score (0-100, six documented factors
weighted by EDA evidence) → High / Medium / Low categories, plus
**calibrated ML churn probabilities** (Logistic Regression, Random
Forest, Gradient Boosting; Gradient Boosting best: accuracy 0.870,
ROC-AUC 0.871, F1 0.605 on a held-out test set). The two measures are
distinguished throughout - see `docs/risk_analysis_documentation.md` and
`outputs/risk_analysis/risk_methodology.md`.

## 11. Power BI dashboard

Three-page interactive dashboard: **Executive Overview**, **Customer
Segmentation**, **Customer Risk Analytics** - navy/white banking theme,
19 DAX measures, star-schema data model, KPI cards, slicers,
conditional formatting and drill-through.

**Status (honest):** Power BI Desktop is a Windows application and was not
available in the build environment, so the **`.pbix` is not included**.
`screenshots/` contains **design mockups rendered from the actual
results** (clearly labelled, not Power BI exports). Follow
`powerbi/build_instructions.md` on Windows to produce the real report;
every visual, KPI, slicer and drill-through is fully specified there.

## 12. Key business findings

- **20.37% overall churn** - 2,037 of 10,000 customers left.
- **Germany churns at 32.44%** - double France (16.15%).
- **Churn rises with age:** 7.56% (18-29) → 56.04% (50-59).
- **Inactive customers churn at 26.85%** vs 14.27% active.
- **Single-product customers churn at 27.71%** - 3.7x the rate of
  2-product customers (7.58%).
- **Churned customers held 185.6M in balances** (24.26% of total).
- **High-risk segment (2,876 customers) churns at 40.51%** - priority
  retention list with 118.4M of churned-balance exposure.

Full analysis: `docs/business_insights.md` and
`outputs/eda/business_insights.md`.

## 13. Business recommendations

1. High-risk retention programme targeting 50+ and inactive customers.
2. Protect high-value balances (inactive + balance ≥ 100k).
3. Cross-sell to single-product customers (biggest churn shield).
4. Market-specific intervention in Germany.
5. Financial-health support for low credit-score customers.
6. Use ML churn probability for outreach prioritisation.

## 14. Project structure

```
Banking-Customer-Churn-Analytics/
├── dataset/
│   ├── raw/                      # Churn_Modelling.csv (Kaggle download)
│   └── processed/                # Banking_Customer_Churn_Cleaned.csv (18 cols)
├── notebooks/
│   └── banking_customer_analysis.ipynb
├── python/                       # SOURCE CODE
│   ├── config.py                 # shared config, DB env vars, theme
│   ├── data_exploration.py
│   ├── data_cleaning.py
│   ├── feature_engineering.py
│   ├── eda_analysis.py
│   ├── risk_segmentation.py
│   ├── import_customers.py       # CSV -> MySQL
│   ├── export_analysis_results.py # 25 SQL queries -> CSVs
│   ├── validate_report.py        # end-to-end KPI validation
│   └── generate_dashboard_mockups.py
├── sql/                          # SOURCE CODE
│   ├── database_setup.sql
│   ├── data_validation.sql
│   ├── data_analysis.sql         # queries 01-15
│   ├── advanced_queries.sql      # queries 16-22
│   ├── risk_analysis.sql         # queries 23-24
│   └── views.sql                 # view + query 25
├── powerbi/                      # SOURCE / SPEC
│   ├── dax_measures.md
│   ├── data_model.md
│   └── build_instructions.md
├── outputs/                      # ACTUAL GENERATED OUTPUTS
│   ├── python/                   # exploration & cleaning reports
│   ├── eda/                      # 12 charts + summaries + insights
│   ├── sql/                      # 25 query result CSVs
│   ├── risk_analysis/            # risk scores, distribution, ML results
│   ├── powerbi/                  # fact table, DAX/model docs, summary
│   └── logs/                     # cleaning / import / SQL / validation logs
├── docs/                         # stage documentation
├── screenshots/                  # dashboard mockups (see honesty note)
├── README.md
├── requirements.txt
└── .gitignore
```

## 15. Installation

```bash
# 1. Clone
git clone <your-repo-url>
cd Banking-Customer-Churn-Analytics

# 2. Python 3.13 environment
pip install -r requirements.txt

# 3. MySQL
#    - Ensure MySQL Server is running on localhost:3306
#    - Create a dedicated user (optional but recommended):
#      CREATE USER 'analytics'@'localhost' IDENTIFIED BY '<strong-password>';
#      GRANT ALL PRIVILEGES ON banking_analytics.* TO 'analytics'@'localhost';

# 4. Dataset
#    Place Churn_Modelling.csv in dataset/raw/ (Kaggle download)
```

## 16. Execution instructions

```bash
# Stages 1-4: Python pipeline (no DB needed)
python python/data_exploration.py
python python/data_cleaning.py
python python/feature_engineering.py
python python/eda_analysis.py
python python/risk_segmentation.py

# Stages 5-6: MySQL (credentials via environment variables only)
export DB_PASSWORD='your-password'      # Linux/macOS
python python/import_customers.py
python python/export_analysis_results.py

# Validation
python python/validate_report.py

# Dashboard mockups
python python/generate_dashboard_mockups.py
```

Windows PowerShell: set `$env:DB_PASSWORD = 'your-password'` instead of
`export`.

### Power BI

1. Install Power BI Desktop (Windows).
2. Follow `powerbi/build_instructions.md` (data connection → model →
   DAX → three pages → save as
   `powerbi/Banking_Churn_Risk_Dashboard.pbix`).
3. Capture real screenshots into `screenshots/`.

## 17. Output documentation

Every output folder has a corresponding doc explaining how it was
generated:

| Output folder | Documentation |
|---|---|
| `outputs/python/` | `docs/data_cleaning_documentation.md` |
| `outputs/eda/` | `docs/eda_documentation.md` |
| `outputs/sql/` | `docs/sql_documentation.md` |
| `outputs/risk_analysis/` | `docs/risk_analysis_documentation.md` |
| `outputs/powerbi/` + `screenshots/` | `docs/powerbi_documentation.md` |
| `outputs/logs/` | embedded execution logs (self-documenting) |

**Source vs results:** `python/`, `sql/`, `powerbi/` contain the code and
specifications; `outputs/`, `screenshots/` and `dataset/processed/`
contain the actual files those scripts produced when executed. No output
is manually authored, and no results are fabricated.

## 18. Validation

`python/validate_report.py` checks and logs:

- All required output files exist and are non-empty.
- Dataset dimensions (10,000 × 18).
- All cleaning checks PASS.
- **Python ↔ SQL KPI consistency** (totals, churn counts, rates,
  geography breakdowns).
- Risk scoring integrity (bounds, thresholds, uniqueness).
- **DAX measure expected values** recomputed from the data (SQL ↔ Power
  BI KPI consistency).
- Pipeline logs present.

Latest run: **ALL CHECKS PASSED** (see
`outputs/logs/dashboard_validation_log.txt`).

## 19. Project limitations

- No time-series data: the dataset has no transaction dates or monthly
  history, so no monthly/trend churn analysis is possible or claimed.
- Churn risk ≠ credit-default risk (no loan repayment data).
- Heuristic risk score is explainable but not calibrated; ML
  probabilities are the calibrated measure.
- The dashboard `.pbix` must be built in Power BI Desktop on Windows;
  mockups are labelled as such and no fabricated screenshots exist.

## 20. Future enhancements

- Add transaction/product-event history for time-varying churn models.
- Implement survival analysis and life-time value models.
- Build an automated alerting pipeline for new high-risk customers.
- Add a customer-level retention recommendation engine with offer
  simulation.
- Publish the dashboard to Power BI Service with row-level security.

## 21. License

Provided as-is for portfolio and learning purposes. The dataset is from
Kaggle - respect its license when redistributing.
