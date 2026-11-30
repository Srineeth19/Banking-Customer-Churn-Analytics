# Power BI Dashboard - Summary & Validation

> Banking Customer Churn & Risk Analytics Dashboard

## 1. Dashboard structure

A professional, three-page interactive banking dashboard with a navy /
white theme, blue-teal accents, red for churn/risk and green for retained
customers:

| Page | Purpose | Contents |
|---|---|---|
| **Page 1 - Executive Overview** | Senior management summary of retention & churn | 6 KPI cards (Total Customers, Churned, Retained, Churn %, Retention %, Total Balance), churn distribution donut, churn by geography / gender / activity, churned vs retained comparison; slicers: Geography, Gender, Age group, Customer status |
| **Page 2 - Customer Segmentation** | Which customer groups churn most | Churn by age group, tenure group, balance segment, credit-score category, products, salary segment, gender; customer counts and churn percentages; interactive slicers |
| **Page 3 - Customer Risk Analytics** | Retention prioritisation | 6 KPI cards (High/Medium/Low-Risk customers, High-Risk %, churned balance exposure, average risk score), risk distribution, risk by geography/age/activity/balance, risk vs actual churn, high-risk detail table with conditional formatting and drill-through |

## 2. Data source for the report

The report is built on a single fact table `fCustomers` (10,000 rows,
21 columns) containing every analytical column, the heuristic
`CustomerRiskScore` / `RiskCategory`, and the calibrated
`ChurnProbability` from the ML models. It is available as:

- `outputs/powerbi/customer_fact_table.csv` (direct CSV import), or
- the MySQL table `banking_analytics.customers` (18 columns) enriched in
  Power Query with the risk columns from
  `outputs/risk_analysis/customer_risk_scores.csv` and
  `outputs/risk_analysis/customer_churn_probability.csv`.

The model uses a star schema with one 1-to-many relationship
(`dimGeography[GeographyKey]` → `fCustomers[Geography]`). See
`powerbi/data_model.md` for the full specification.

## 3. DAX measures

19 measures are documented in `powerbi/dax_measures.md` (a copy is kept in
this folder). All measures respond to slicers and filter context because
they aggregate `fCustomers` directly.

## 4. Expected KPI values (validated)

The expected values below were recomputed from the actual dataset by
`python/validate_report.py` (see
`outputs/logs/dashboard_validation_log.txt`, CHECK 6). After building the
report with no filters applied, every KPI card must show exactly these
values:

| Measure | Expected value |
|---|---|
| Total Customers | 10,000 |
| Churned Customers | 2,037 |
| Retained Customers | 7,963 |
| Churn Rate | 20.37% |
| Retention Rate | 79.63% |
| Active Customers | 5,151 |
| Inactive Customers | 4,849 |
| Average Customer Age | 38.92 |
| Average Credit Score | 650.53 |
| Average Customer Balance | 76,485.89 |
| Total Customer Balance | 764,858,892.88 |
| Churned Customer Balance | 185,588,094.63 |
| High-Risk Customers | 2,876 |
| Medium-Risk Customers | 5,222 |
| Low-Risk Customers | 1,902 |
| High-Risk Customer % | 28.76% |
| Average Risk Score | (mean of CustomerRiskScore) |
| High-Risk Churned Balance | 118,448,449.62 |

## 5. Status of the dashboard artefacts

- **Design mockups** in `screenshots/` (`executive_overview.png`,
  `customer_segmentation.png`, `risk_analysis.png`) are generated from the
  actual analytics results and show the exact layout of each page.
  They are **not** Power BI exports: Power BI Desktop is a Windows
  application and was not available in the build sandbox.
- **Build instructions** in `powerbi/build_instructions.md` specify every
  visual, KPI, slicer, relationship, format and drill-through step needed
  to produce the real `Banking_Churn_Risk_Dashboard.pbix` on a Windows
  machine. After building, replace the mockups in `screenshots/` with real
  Power BI screenshots (see build instructions, section 8).
- **No `.pbix` file is claimed** in this repository until it has actually
  been created on a machine with Power BI Desktop installed.
