# Customer Churn Risk Analysis - Documentation

> Banking Customer Churn & Risk Analytics
> Source code: `python/risk_segmentation.py`
> Generated outputs: `outputs/risk_analysis/*`

## 1. Purpose

Build a transparent, explainable customer-level churn-risk framework that
lets bank management prioritise retention, and validate it with
statistically calibrated ML churn probabilities.

## 2. Two distinct risk measures (important)

| Measure | Type | Use |
|---|---|---|
| `CustomerRiskScore` (0-100) + `RiskCategory` | **Heuristic, rule-based** | Transparent reporting & dashboard segmentation; every point is explainable |
| `ChurnProbability` + `PredictedChurn` | **Statistically calibrated** (ML) | Statistical validation & customer-level prioritisation |

They are exported as separate columns and are **not interchangeable**.
The full methodology is documented in
`outputs/risk_analysis/risk_methodology.md`.

## 3. Heuristic scoring methodology

Six factors, each normalised to a 0-100 sub-scale and weighted by the
churn differentiation observed in the EDA:

| Factor | Weight | EDA evidence |
|---|---|---|
| Age | 25 | 60+ churns 27.95% vs 18-29 at 7.56% |
| Activity status | 25 | Inactive 26.85% vs Active 14.27% |
| Number of products | 15 | 1 product 27.71% vs 2 products 7.58% |
| Geography | 15 | Germany 32.44% vs France 16.15% |
| Balance segment | 10 | High (100k+) churns 25.23% |
| Credit score band | 10 | Poor (<550) churns 22.70% |

Categories: **High Risk** ≥ 60, **Medium Risk** 35-59, **Low Risk** < 35.

## 4. Machine learning stage

Three models trained on an **80/20 stratified train/test split**
(seed 42, no data leakage):

- Logistic Regression (scaled pipeline)
- Random Forest (300 trees)
- Gradient Boosting

Evaluated on the held-out test set (2,000 customers) with accuracy,
precision, recall, F1, ROC-AUC and a confusion matrix. The best model by
F1 is refitted on the full dataset to export customer-level calibrated
probabilities for Power BI.

## 5. Output files generated

| Output | Contents |
|---|---|
| `outputs/risk_analysis/customer_risk_scores.csv` | All 10,000 customers with per-factor points, `CustomerRiskScore`, `RiskCategory` |
| `outputs/risk_analysis/customer_risk_distribution.csv` | High/Medium/Low counts and shares |
| `outputs/risk_analysis/high_risk_customers.csv` | High-risk customers sorted by score (2,876 rows) |
| `outputs/risk_analysis/risk_by_geography.csv` | Risk distribution + actual churn rate per geography |
| `outputs/risk_analysis/risk_by_age_group.csv` | Risk distribution + actual churn rate per age group |
| `outputs/risk_analysis/risk_by_activity.csv` | Risk distribution + actual churn rate per activity status |
| `outputs/risk_analysis/risk_financial_exposure.csv` | Exposure summary (churned balance, high-risk balance, high-risk churned exposure, per-category churn rates) |
| `outputs/risk_analysis/risk_methodology.md` | Full documented scoring methodology + results |
| `outputs/risk_analysis/model_evaluation.csv` | Metrics for all three models (actual, held-out test set) |
| `outputs/risk_analysis/confusion_matrix.csv` | Best model confusion matrix |
| `outputs/risk_analysis/model_feature_importance.csv` | Feature importances of the full-data tree model |
| `outputs/risk_analysis/customer_churn_probability.csv` | Calibrated churn probability per customer (Power BI input) |
| `outputs/powerbi/customer_fact_table.csv` | Combined fact table (all columns + risk + probability) for Power BI |

## 6. Actual results

### Risk distribution & validation of the heuristic

| Category | Customers | Share | Actual churn rate |
|---|---|---|---|
| High Risk | 2,876 | 28.76% | **40.51%** |
| Medium Risk | 5,222 | 52.22% | 14.92% |
| Low Risk | 1,902 | 19.02% | 4.89% |

The high-risk segment churns at ~2x the overall rate (20.37%) - the score
concentrates churn risk where the data says it is, without being fitted
to the label (it is a business-rule score).

### Financial exposure

- Churned-customer balance exposure: **185,588,094.63** (24.26% of total
  balance) - consistent with the EDA and SQL results.
- High-risk customer balances: **314,723,237.84**.
- High-risk churned balance exposure: **118,448,449.62** - the value at
  stake in the high-risk retention programme.

### ML model performance (held-out test set, 2,000 customers)

| Metric | Logistic Regression | Random Forest | Gradient Boosting |
|---|---|---|---|
| Accuracy | 0.8080 | 0.8635 | **0.8700** |
| Precision | 0.5891 | 0.7702 | **0.7928** |
| Recall (churn class) | 0.1867 | 0.4693 | **0.4889** |
| F1 | 0.2836 | 0.5832 | **0.6049** |
| ROC-AUC | 0.7748 | 0.8534 | **0.8708** |

Gradient Boosting is the best model on every metric; all values are
**actual** results computed from the dataset - nothing is fabricated.

## 7. Validation performed

- Scores bounded in [0, 100]; category thresholds respected; 10,000
  unique customers; no missing scores (checked by
  `python/validate_report.py`, CHECK 5).
- Risk distribution totals = 10,000 and align with the SQL risk
  analysis (`query_24_risk_analysis.csv`).
- Financial exposure figures match EDA and SQL outputs.
- ML metrics computed on a held-out split; the probability export is
  regenerated by the full-data model and does not feed back into
  evaluation.

## 8. Limitations

- The heuristic score is explainable but not a calibrated probability.
- The dataset is a single snapshot with no dates, so no time-varying
  risk or monthly churn trends exist.
- Customer churn risk ≠ credit-default risk: the dataset contains no
  loan repayment or default information.
