-- =====================================================================
-- risk_analysis.sql
-- Banking Customer Churn & Risk Analytics
-- Purpose: Window-function and CASE-based risk analysis queries
--          (query set 23-24). Complements the Python risk segmentation
--          (python/risk_segmentation.py) with SQL-side risk reporting.
--
-- Query blocks are delimited by:
--     -- @QUERY <output_csv_filename> :: <query title>
-- =====================================================================

USE banking_analytics;

-- =====================================================================
-- @QUERY query_23_inactive_high_balance.csv :: Inactive customers with high balances
-- Purpose  : Window function analysis - inactive customers whose balance
--            is at or above 50,000, ranked by balance with cumulative
--            exposure.
-- Business : The classic "silent high-value customer" retention list:
--            these accounts combine the strongest churn signal
--            (inactivity) with meaningful financial value.
-- =====================================================================
SELECT
    RANK() OVER (ORDER BY Balance DESC) AS balance_rank,
    CustomerId,
    Geography,
    Gender,
    Age,
    CreditScore,
    Balance,
    Tenure,
    NumOfProducts,
    EstimatedSalarySegment,
    SUM(Balance) OVER (ORDER BY Balance DESC
                       ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
        AS cumulative_exposure
FROM customers
WHERE IsActiveMember = 0
  AND Balance >= 50000
ORDER BY Balance DESC;

-- =====================================================================
-- @QUERY query_24_risk_analysis.csv :: High-risk customer segment identification
-- Purpose  : Advanced SQL - CASE-based risk banding of CustomerStatus x
--            AgeGroup segments, flagged against the overall churn rate.
-- Business : Segments whose churn rate exceeds the bank average by more
--            than 25% relative are classified High Risk in SQL; the output
--            mirrors the heuristic risk logic used in the Python pipeline
--            and validates the dashboard risk visuals.
-- =====================================================================
WITH segment_churn AS (
    SELECT
        CustomerStatus,
        AgeGroup,
        COUNT(*)                                        AS customers,
        SUM(CASE WHEN Exited = 1 THEN 1 ELSE 0 END)     AS churned,
        ROUND(AVG(CASE WHEN Exited = 1 THEN 1 ELSE 0 END) * 100, 2) AS churn_rate_pct,
        ROUND(SUM(Balance), 2)                          AS total_balance
    FROM customers
    GROUP BY CustomerStatus, AgeGroup
),
overall AS (
    SELECT ROUND(AVG(CASE WHEN Exited = 1 THEN 1 ELSE 0 END) * 100, 2) AS overall_churn_rate_pct
    FROM customers
)
SELECT
    s.CustomerStatus,
    s.AgeGroup,
    s.customers,
    s.churned,
    s.churn_rate_pct,
    o.overall_churn_rate_pct,
    ROUND(s.churn_rate_pct / o.overall_churn_rate_pct, 2) AS churn_multiple_vs_avg,
    CASE
        WHEN s.churn_rate_pct >= o.overall_churn_rate_pct * 1.25 THEN 'High Risk'
        WHEN s.churn_rate_pct <= o.overall_churn_rate_pct * 0.75 THEN 'Low Risk'
        ELSE 'Medium Risk'
    END AS sql_risk_category,
    s.total_balance
FROM segment_churn s
CROSS JOIN overall o
ORDER BY s.churn_rate_pct DESC;
