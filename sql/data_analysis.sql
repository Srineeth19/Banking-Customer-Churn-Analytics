-- =====================================================================
-- data_analysis.sql
-- Banking Customer Churn & Risk Analytics
-- Purpose: Basic and aggregate business-analysis queries (query set 01-15).
--
-- Query blocks are delimited by:
--     -- @QUERY <output_csv_filename> :: <query title>
-- The Python exporter (python/export_analysis_results.py) parses these
-- markers, executes each block against the MySQL database and saves the
-- actual result set as a CSV under outputs/sql/.
--
-- MySQL dialect: MySQL 8.x / MariaDB 10.2+ compatible (CTEs, window
-- functions, CASE expressions).
-- =====================================================================

USE banking_analytics;

-- =====================================================================
-- @QUERY query_01_customer_count.csv :: Total customers
-- Purpose  : Basic SQL - count all customer records in the bank.
-- Business : Establishes the total customer base used as the denominator
--            for every churn percentage in the project.
-- =====================================================================
SELECT COUNT(*) AS total_customers
FROM customers;

-- =====================================================================
-- @QUERY query_02_churn_count.csv :: Total churned customers
-- Purpose  : Basic SQL - count customers who left the bank (Exited = 1).
-- Business : The absolute number of lost customers; the numerator of the
--            churn rate and the population at risk.
-- =====================================================================
SELECT COUNT(*) AS churned_customers
FROM customers
WHERE Exited = 1;

-- =====================================================================
-- @QUERY query_03_retained_customers.csv :: Total retained customers
-- Purpose  : Basic SQL - count customers who stayed (Exited = 0).
-- Business : The surviving customer base; the starting point for
--            retention programmes.
-- =====================================================================
SELECT COUNT(*) AS retained_customers
FROM customers
WHERE Exited = 0;

-- =====================================================================
-- @QUERY query_04_overall_churn_rate.csv :: Overall churn percentage
-- Purpose  : Basic SQL - overall churn rate using a CASE expression.
-- Business : The headline KPI for management. Compare against industry
--            benchmarks to assess retention performance.
-- =====================================================================
SELECT
    COUNT(*)                                                        AS total_customers,
    SUM(CASE WHEN Exited = 1 THEN 1 ELSE 0 END)                    AS churned_customers,
    SUM(CASE WHEN Exited = 0 THEN 1 ELSE 0 END)                    AS retained_customers,
    ROUND(SUM(CASE WHEN Exited = 1 THEN 1 ELSE 0 END) * 100.0
          / COUNT(*), 2)                                           AS churn_rate_pct,
    ROUND(SUM(CASE WHEN Exited = 0 THEN 1 ELSE 0 END) * 100.0
          / COUNT(*), 2)                                           AS retention_rate_pct
FROM customers;

-- =====================================================================
-- @QUERY query_05_geography_analysis.csv :: Customer distribution by geography
-- Purpose  : Basic SQL - customers, churned, retained and churn rate per country.
-- Business : Reveals which markets drive churn; Spain and Germany are
--            expected to churn above France in this dataset.
-- =====================================================================
SELECT
    Geography,
    COUNT(*)                                        AS customers,
    SUM(CASE WHEN Exited = 1 THEN 1 ELSE 0 END)     AS churned,
    SUM(CASE WHEN Exited = 0 THEN 1 ELSE 0 END)     AS retained,
    ROUND(AVG(CASE WHEN Exited = 1 THEN 1 ELSE 0 END) * 100, 2) AS churn_rate_pct
FROM customers
GROUP BY Geography
ORDER BY customers DESC;

-- =====================================================================
-- @QUERY query_06_gender_analysis.csv :: Churn percentage by gender
-- Purpose  : Aggregation - churn rate per gender using an aggregate + CASE.
-- Business : Shows whether retention programmes should be tailored by
--            gender; used on dashboard Page 1 and Page 2.
-- =====================================================================
SELECT
    Gender,
    COUNT(*)                                        AS customers,
    SUM(CASE WHEN Exited = 1 THEN 1 ELSE 0 END)     AS churned,
    ROUND(AVG(CASE WHEN Exited = 1 THEN 1 ELSE 0 END) * 100, 2) AS churn_rate_pct
FROM customers
GROUP BY Gender
ORDER BY churn_rate_pct DESC;

-- =====================================================================
-- @QUERY query_07_age_analysis.csv :: Churn percentage by age group
-- Purpose  : Aggregation - churn rate per age band.
-- Business : Older customers are the most churn-prone segment; this
--            drives the age weight in the risk scoring methodology.
-- =====================================================================
SELECT
    AgeGroup,
    COUNT(*)                                        AS customers,
    SUM(CASE WHEN Exited = 1 THEN 1 ELSE 0 END)     AS churned,
    ROUND(AVG(CASE WHEN Exited = 1 THEN 1 ELSE 0 END) * 100, 2) AS churn_rate_pct,
    ROUND(AVG(Age), 2)                              AS avg_age
FROM customers
GROUP BY AgeGroup
ORDER BY AgeGroup;

-- =====================================================================
-- @QUERY query_08_tenure_analysis.csv :: Churn percentage by tenure group
-- Purpose  : Aggregation - churn rate per tenure band.
-- Business : Shows whether relationship age protects against churn.
--            In this dataset tenure is a weak churn driver (flat rates).
-- =====================================================================
SELECT
    TenureGroup,
    COUNT(*)                                        AS customers,
    SUM(CASE WHEN Exited = 1 THEN 1 ELSE 0 END)     AS churned,
    ROUND(AVG(CASE WHEN Exited = 1 THEN 1 ELSE 0 END) * 100, 2) AS churn_rate_pct,
    ROUND(AVG(Tenure), 2)                           AS avg_tenure
FROM customers
GROUP BY TenureGroup
ORDER BY TenureGroup;

-- =====================================================================
-- @QUERY query_09_activity_analysis.csv :: Churn percentage by customer activity
-- Purpose  : Aggregation - churn rate for Active vs Inactive customers.
-- Business : Inactivity is the strongest early-warning churn signal;
--            drives retention outreach prioritisation.
-- =====================================================================
SELECT
    CustomerStatus,
    COUNT(*)                                        AS customers,
    SUM(CASE WHEN Exited = 1 THEN 1 ELSE 0 END)     AS churned,
    ROUND(AVG(CASE WHEN Exited = 1 THEN 1 ELSE 0 END) * 100, 2) AS churn_rate_pct
FROM customers
GROUP BY CustomerStatus
ORDER BY churn_rate_pct DESC;

-- =====================================================================
-- @QUERY query_10_product_analysis.csv :: Churn by number of products
-- Purpose  : Aggregation - churn rate per product-count band.
-- Business : Multi-product customers churn far less than single-product
--            customers; evidence that cross-sell reduces churn.
-- =====================================================================
SELECT
    NumOfProducts,
    COUNT(*)                                        AS customers,
    SUM(CASE WHEN Exited = 1 THEN 1 ELSE 0 END)     AS churned,
    ROUND(AVG(CASE WHEN Exited = 1 THEN 1 ELSE 0 END) * 100, 2) AS churn_rate_pct
FROM customers
GROUP BY NumOfProducts
ORDER BY NumOfProducts;

-- =====================================================================
-- @QUERY query_11_balance_analysis.csv :: Customer segmentation by balance
-- Purpose  : Financial analysis - balance segments with balances and churn.
-- Business : Identifies which balance tiers are most valuable and most
--            at risk; high-balance churners carry the largest exposure.
-- =====================================================================
SELECT
    BalanceSegment,
    COUNT(*)                                        AS customers,
    ROUND(AVG(Balance), 2)                          AS avg_balance,
    ROUND(SUM(Balance), 2)                          AS total_balance,
    SUM(CASE WHEN Exited = 1 THEN 1 ELSE 0 END)     AS churned,
    ROUND(AVG(CASE WHEN Exited = 1 THEN 1 ELSE 0 END) * 100, 2) AS churn_rate_pct
FROM customers
GROUP BY BalanceSegment
ORDER BY avg_balance DESC;

-- =====================================================================
-- @QUERY query_12_high_balance_churn.csv :: High-balance churned customers
-- Purpose  : Financial analysis - top churned customers by balance
--            (Balance >= 100,000), ranked with a window function.
-- Business : The highest-priority retention list: each lost customer
--            here represents a large balance leaving the bank.
-- =====================================================================
SELECT
    RANK() OVER (ORDER BY Balance DESC)             AS balance_rank,
    CustomerId,
    Geography,
    Gender,
    Age,
    CreditScore,
    Balance,
    Tenure,
    NumOfProducts,
    CustomerStatus,
    EstimatedSalarySegment
FROM customers
WHERE Exited = 1
  AND Balance >= 100000
ORDER BY Balance DESC
LIMIT 50;

-- =====================================================================
-- @QUERY query_13_salary_analysis.csv :: Salary analysis by churn status & segment
-- Purpose  : Financial analysis - average estimated salary by churn status
--            plus churn per salary segment (UNION ALL of two summaries).
-- Business : Checks whether affluent customers churn differently;
--            feeds the salary weight in risk scoring.
-- =====================================================================
SELECT 'Churn Status' AS dimension,
       CASE WHEN Exited = 1 THEN 'Churned' ELSE 'Retained' END AS segment,
       COUNT(*) AS customers,
       ROUND(AVG(EstimatedSalary), 2) AS avg_estimated_salary,
       ROUND(SUM(Balance), 2)         AS total_balance
FROM customers
GROUP BY Exited
UNION ALL
SELECT 'Salary Segment' AS dimension,
       EstimatedSalarySegment AS segment,
       COUNT(*) AS customers,
       ROUND(AVG(EstimatedSalary), 2) AS avg_estimated_salary,
       ROUND(SUM(Balance), 2)         AS total_balance
FROM customers
GROUP BY EstimatedSalarySegment
ORDER BY dimension, avg_estimated_salary DESC;

-- =====================================================================
-- @QUERY query_14_credit_score_analysis.csv :: Credit score analysis
-- Purpose  : Financial analysis - churn per credit-score category.
-- Business : Lower credit-score customers churn more; informs the
--            credit-score weight in risk scoring and targeted support.
-- =====================================================================
SELECT
    CreditScoreCategory,
    COUNT(*)                                        AS customers,
    ROUND(AVG(CreditScore), 2)                      AS avg_credit_score,
    SUM(CASE WHEN Exited = 1 THEN 1 ELSE 0 END)     AS churned,
    ROUND(AVG(CASE WHEN Exited = 1 THEN 1 ELSE 0 END) * 100, 2) AS churn_rate_pct
FROM customers
GROUP BY CreditScoreCategory
ORDER BY avg_credit_score DESC;

-- =====================================================================
-- @QUERY query_15_customer_segments.csv :: Customer segmentation using a CTE
-- Purpose  : Advanced SQL - Geography x AgeGroup segments compared against
--            the overall churn rate using a CTE and a window function.
-- Business : Ranks customer segments by churn "lift" versus the bank
--            average, highlighting where retention effort pays most.
-- =====================================================================
WITH segment_stats AS (
    SELECT
        Geography,
        AgeGroup,
        COUNT(*)                                        AS customers,
        SUM(CASE WHEN Exited = 1 THEN 1 ELSE 0 END)     AS churned,
        ROUND(AVG(CASE WHEN Exited = 1 THEN 1 ELSE 0 END) * 100, 2)
                                                         AS churn_rate_pct,
        ROUND(SUM(Balance), 2)                          AS total_balance
    FROM customers
    GROUP BY Geography, AgeGroup
),
overall AS (
    SELECT AVG(churn_rate_pct) AS overall_churn_rate_pct
    FROM segment_stats
)
SELECT
    s.Geography,
    s.AgeGroup,
    s.customers,
    s.churned,
    s.churn_rate_pct,
    ROUND(o.overall_churn_rate_pct, 2)                  AS overall_churn_rate_pct,
    ROUND(s.churn_rate_pct / o.overall_churn_rate_pct, 2) AS churn_lift_vs_overall,
    s.total_balance
FROM segment_stats s
CROSS JOIN overall o
ORDER BY s.churn_rate_pct DESC;
