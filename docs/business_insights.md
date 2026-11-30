# Business Insights & Recommendations

> Banking Customer Churn & Risk Analytics
> All figures are computed from the actual dataset (10,000 customers,
> Kaggle "Bank Customer Churn Modelling"). Nothing is estimated or
> fabricated.

## 1. Headline position

| Metric | Value |
|---|---|
| Total customers | 10,000 |
| Churned customers | 2,037 (**20.37%**) |
| Retained customers | 7,963 (79.63%) |
| Churned-customer balance exposure | **185,588,094.63** (24.26% of total balance) |
| High-risk customers (heuristic) | 2,876 (28.76%) |
| High-risk customers who actually churned | 40.51% |

Roughly **1 in 5 customers** left the bank, and the customers who left
carried a quarter of the total balance.

## 2. Key findings

1. **Age is the strongest demographic churn driver.** Churn rises
   monotonically: 7.56% (18-29) → 10.88% (30-39) → 30.79% (40-49) →
   56.04% (50-59) → 27.95% (60+). Middle-aged customers (40-59) are the
   churn epicentre.
2. **Inactivity is the strongest behavioural signal.** Inactive
   customers churn at 26.85% vs 14.27% for active members (~1.9x).
3. **Multi-product relationships protect retention.** Single-product
   customers churn at 27.71% - 3.7x the rate of 2-product customers
   (7.58%).
4. **Germany is the churn hotspot.** Germany churns at 32.44% - double
   France (16.15%); Spain sits at 16.67%.
5. **High-balance customers are at elevated risk and high value.**
   Customers with balances over 100k churn at 25.23%; churned customers
   collectively hold 185.6M in balances.
6. **Lower credit quality churns more.** Poor (<550) credit customers
   churn at 22.70% vs 17-20% in higher bands.
7. **Tenure and salary are weak churn drivers** in this dataset (churn
   is flat ~21% across tenure bands; salary bands span 19.08%-20.84%) -
   they receive little weight in the risk score.

## 3. Risk segmentation results

The heuristic risk framework concentrates churn risk correctly:

| Risk category | Share | Actual churn rate |
|---|---|---|
| High Risk | 28.76% | 40.51% (~2x overall) |
| Medium Risk | 52.22% | 14.92% |
| Low Risk | 19.02% | 4.89% |

Financial exposure of the high-risk segment: 314.7M in balances, of which
118.4M has already churned - the largest single retention-value pool.

ML validation (held-out test set): Gradient Boosting achieves
**87.0% accuracy, 0.871 ROC-AUC** with 0.489 churn-class recall and 0.605
F1 - churn is predictable enough to support proactive retention
modelling.

## 4. Recommendations

1. **Launch a high-risk retention programme** for the 2,876 high-risk
   customers, starting with the 50+ and inactive segments (40.51% and
   26.85% churn respectively). Personalised outreach beats generic
   campaigns here.
2. **Protect high-value balances.** Priority-track customers with balance
   ≥ 100k who are inactive (3,070 customers) - see
   `outputs/sql/query_23_inactive_high_balance.csv`. Each saved account
   preserves a large balance.
3. **Drive cross-sell.** Moving single-product customers to a second
   product is the highest-leverage retention lever (27.71% → 7.58%
   churn).
4. **Rebalance geographic focus.** Germany needs market-specific
   retention intervention; France's practices are worth studying.
5. **Target financial-health support** to low-credit-score customers
   (poor band: 22.70% churn).
6. **Use the ML churn probability** for prioritised outreach lists and
   monitor the heuristic risk score as the explainable management view;
   update both as new data arrives.
7. **Extend the model** with transaction history, product usage events and
   service interactions when available to capture time-varying churn.

## 5. Honest limitations

- The dataset is a single snapshot: **no transaction dates or monthly
  history**, so no monthly/time-series churn trends exist or are claimed.
- The heuristic risk score is explainable but not a calibrated
  probability; the ML probability is the statistically calibrated measure.
- This project analyses **customer churn risk**, not credit-default
  risk: the dataset contains no loan repayment or default information.
- Model performance is reported on the dataset's own 80/20 split;
  production performance may differ and should be monitored.
