-- =====================================================================
-- views.sql
-- Banking Customer Churn & Risk Analytics
-- Purpose: create the customer retention analysis view and run the final
--          report query (query 25) against it.
--
-- The view v_customer_retention_analysis encapsulates the customer-level
-- retention model used by business users and the Power BI data model:
-- it exposes the analytical attributes plus the balance at risk for
-- churned customers, so downstream queries never repeat the CASE logic.
--
-- Query blocks are delimited by:
--     -- @QUERY <output_csv_filename> :: <query title>
-- =====================================================================

USE banking_analytics;

-- =====================================================================
-- Retention analysis view (idempotent - recreated if the schema changes)
-- =====================================================================
CREATE OR REPLACE VIEW v_customer_retention_analysis AS
SELECT
    CustomerId,
    Geography,
    Gender,
    Age,
    AgeGroup,
    Tenure,
    TenureGroup,
    Balance,
    BalanceSegment,
    NumOfProducts,
    HasCrCard,
    IsActiveMember,
    CustomerStatus,
    Exited,
    -- Financial exposure contributed by each customer if they churn
    CASE WHEN Exited = 1 THEN Balance ELSE 0 END AS churned_balance
FROM customers;

-- =====================================================================
-- @QUERY query_25_retention_view.csv :: Customer retention analysis (from view)
-- Purpose  : Window/aggregate analysis - retention KPIs computed from the
--            retention view: overall KPIs plus per-age-group retention.
-- Business : Validates that the view reproduces the headline KPIs
--            (customer counts, churn/retention rates, churned balance
--            exposure) used on Power BI dashboard Page 1.
-- =====================================================================
SELECT
    'Overall' AS dimension,
    COUNT(*)                                        AS total_customers,
    SUM(CASE WHEN Exited = 1 THEN 1 ELSE 0 END)     AS churned_customers,
    SUM(CASE WHEN Exited = 0 THEN 1 ELSE 0 END)     AS retained_customers,
    ROUND(AVG(CASE WHEN Exited = 1 THEN 1 ELSE 0 END) * 100, 2) AS churn_rate_pct,
    ROUND(AVG(CASE WHEN Exited = 0 THEN 1 ELSE 0 END) * 100, 2) AS retention_rate_pct,
    ROUND(SUM(churned_balance), 2)                  AS churned_balance_exposure,
    ROUND(AVG(Age), 2)                              AS avg_age,
    ROUND(AVG(Balance), 2)                          AS avg_balance
FROM v_customer_retention_analysis
UNION ALL
SELECT
    AgeGroup AS dimension,
    COUNT(*)                                        AS total_customers,
    SUM(CASE WHEN Exited = 1 THEN 1 ELSE 0 END)     AS churned_customers,
    SUM(CASE WHEN Exited = 0 THEN 1 ELSE 0 END)     AS retained_customers,
    ROUND(AVG(CASE WHEN Exited = 1 THEN 1 ELSE 0 END) * 100, 2) AS churn_rate_pct,
    ROUND(AVG(CASE WHEN Exited = 0 THEN 1 ELSE 0 END) * 100, 2) AS retention_rate_pct,
    ROUND(SUM(churned_balance), 2)                  AS churned_balance_exposure,
    ROUND(AVG(Age), 2)                              AS avg_age,
    ROUND(AVG(Balance), 2)                          AS avg_balance
FROM v_customer_retention_analysis
GROUP BY AgeGroup
ORDER BY dimension, churn_rate_pct DESC;
