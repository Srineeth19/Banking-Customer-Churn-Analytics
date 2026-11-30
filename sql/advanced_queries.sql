-- =====================================================================
-- advanced_queries.sql
-- Banking Customer Churn & Risk Analytics
-- Purpose: Advanced business-analysis queries (query set 16-22) using
--          subqueries, CTEs, CASE statements and window functions.
--
-- Query blocks are delimited by:
--     -- @QUERY <output_csv_filename> :: <query title>
-- Executed and exported by python/export_analysis_results.py.
-- =====================================================================

USE banking_analytics;

-- =====================================================================
-- @QUERY query_16_above_average_balance.csv :: Customers with above-average balances
-- Purpose  : Advanced SQL - subquery returning every customer whose balance
--            is above the bank-wide average, ranked by balance.
-- Business : Identifies the affluent customer base; these accounts carry
--            the majority of deposits and deserve premium retention care.
-- =====================================================================
SELECT
    RANK() OVER (ORDER BY Balance DESC) AS balance_rank,
    CustomerId,
    Geography,
    Gender,
    Age,
    Balance,
    Tenure,
    NumOfProducts,
    CustomerStatus,
    ROUND(Balance - (SELECT AVG(Balance) FROM customers), 2) AS balance_above_avg
FROM customers
WHERE Balance > (SELECT AVG(Balance) FROM customers)
ORDER BY Balance DESC;

-- =====================================================================
-- @QUERY query_17_below_average_credit.csv :: Customers with below-average credit scores
-- Purpose  : Advanced SQL - subquery returning every customer whose
--            CreditScore is below the bank-wide average.
-- Business : Lower-credit customers churn at higher rates; this list is
--            used for financial-health support campaigns and feeds the
--            credit-score factor of the risk score.
-- =====================================================================
SELECT
    CustomerId,
    Geography,
    Gender,
    Age,
    CreditScore,
    CreditScoreCategory,
    Balance,
    Tenure,
    NumOfProducts,
    CustomerStatus,
    Exited,
    ROUND(CreditScore - (SELECT AVG(CreditScore) FROM customers), 2) AS score_below_avg
FROM customers
WHERE CreditScore < (SELECT AVG(CreditScore) FROM customers)
ORDER BY CreditScore ASC;

-- =====================================================================
-- @QUERY query_18_geography_ranking.csv :: Geography-wise customer ranking
-- Purpose  : Advanced SQL - rank markets (geographies) by churn rate and
--            by customer count using window functions.
-- Business : Gives management a league table of markets; the top-ranked
--            geography is the priority market for retention intervention.
-- =====================================================================
SELECT
    Geography,
    customers,
    churned,
    churn_rate_pct,
    RANK() OVER (ORDER BY churn_rate_pct DESC) AS churn_rate_rank,
    RANK() OVER (ORDER BY customers DESC)      AS customer_count_rank
FROM (
    SELECT
        Geography,
        COUNT(*)                                     AS customers,
        SUM(CASE WHEN Exited = 1 THEN 1 ELSE 0 END) AS churned,
        ROUND(AVG(CASE WHEN Exited = 1 THEN 1 ELSE 0 END) * 100, 2) AS churn_rate_pct
    FROM customers
    GROUP BY Geography
) t
ORDER BY churn_rate_rank;

-- =====================================================================
-- @QUERY query_19_segment_ranking.csv :: Rank segments by churn percentage
-- Purpose  : Advanced SQL - UNION ALL across four segment dimensions
--            (age, balance, tenure, credit score), each ranked by churn %.
-- Business : A single ranked table of every customer segment so the bank
--            can see which segment is the worst performer regardless of
--            the dimension used to define it.
-- =====================================================================
SELECT * FROM (
    SELECT 'AgeGroup' AS segment_dimension, AgeGroup AS segment,
           COUNT(*) AS customers, churn_rate_pct
    FROM (SELECT AgeGroup, Exited,
                 AVG(CASE WHEN Exited = 1 THEN 1 ELSE 0 END) OVER (PARTITION BY AgeGroup) AS churn_rate_pct
          FROM customers) t
    GROUP BY AgeGroup, churn_rate_pct
) a
UNION ALL
SELECT * FROM (
    SELECT 'BalanceSegment' AS segment_dimension, BalanceSegment AS segment,
           COUNT(*) AS customers, churn_rate_pct
    FROM (SELECT BalanceSegment, Exited,
                 AVG(CASE WHEN Exited = 1 THEN 1 ELSE 0 END) OVER (PARTITION BY BalanceSegment) AS churn_rate_pct
          FROM customers) t
    GROUP BY BalanceSegment, churn_rate_pct
) b
UNION ALL
SELECT * FROM (
    SELECT 'TenureGroup' AS segment_dimension, TenureGroup AS segment,
           COUNT(*) AS customers, churn_rate_pct
    FROM (SELECT TenureGroup, Exited,
                 AVG(CASE WHEN Exited = 1 THEN 1 ELSE 0 END) OVER (PARTITION BY TenureGroup) AS churn_rate_pct
          FROM customers) t
    GROUP BY TenureGroup, churn_rate_pct
) c
UNION ALL
SELECT * FROM (
    SELECT 'CreditScoreCategory' AS segment_dimension, CreditScoreCategory AS segment,
           COUNT(*) AS customers, churn_rate_pct
    FROM (SELECT CreditScoreCategory, Exited,
                 AVG(CASE WHEN Exited = 1 THEN 1 ELSE 0 END) OVER (PARTITION BY CreditScoreCategory) AS churn_rate_pct
          FROM customers) t
    GROUP BY CreditScoreCategory, churn_rate_pct
) d
ORDER BY churn_rate_pct DESC;

-- =====================================================================
-- @QUERY query_20_customer_cte_analysis.csv :: Customer segmentation using CTEs
-- Purpose  : Advanced SQL - engagement segments built from a CTE that
--            combines product count and activity into retention segments,
--            then aggregated with churn rates and balances.
-- Business : Cross-product engagement is the strongest churn shield;
--            these segments define retention playbooks (e.g. convert
--            single-product inactive customers to multi-product active).
-- =====================================================================
WITH customer_engagement AS (
    SELECT
        CustomerId,
        Geography,
        CASE
            WHEN NumOfProducts > 1 AND IsActiveMember = 1 THEN 'Multi-product Active'
            WHEN NumOfProducts > 1 AND IsActiveMember = 0 THEN 'Multi-product Inactive'
            WHEN NumOfProducts = 1 AND IsActiveMember = 1 THEN 'Single-product Active'
            ELSE 'Single-product Inactive'
        END AS engagement_segment,
        Exited,
        Balance
    FROM customers
),
engagement_stats AS (
    SELECT
        engagement_segment,
        COUNT(*)                                        AS customers,
        SUM(CASE WHEN Exited = 1 THEN 1 ELSE 0 END)     AS churned,
        ROUND(AVG(CASE WHEN Exited = 1 THEN 1 ELSE 0 END) * 100, 2) AS churn_rate_pct,
        ROUND(SUM(Balance), 2)                          AS total_balance,
        ROUND(AVG(Balance), 2)                          AS avg_balance
    FROM customer_engagement
    GROUP BY engagement_segment
)
SELECT
    engagement_segment,
    customers,
    churned,
    churn_rate_pct,
    total_balance,
    avg_balance,
    ROUND(churn_rate_pct - (SELECT AVG(churn_rate_pct) FROM engagement_stats), 2)
        AS churn_rate_diff_vs_avg
FROM engagement_stats
ORDER BY churn_rate_pct DESC;

-- =====================================================================
-- @QUERY query_21_balance_ranking.csv :: Rank customers based on account balance
-- Purpose  : Window function analysis - RANK and PERCENT_RANK of every
--            customer by account balance.
-- Business : Shows the deposit concentration of the bank; customers at
--            the top of the ranking are the highest-value retention targets.
-- =====================================================================
SELECT
    RANK() OVER (ORDER BY Balance DESC)    AS balance_rank,
    PERCENT_RANK() OVER (ORDER BY Balance DESC) AS balance_percent_rank,
    CustomerId,
    Geography,
    Age,
    Balance,
    CustomerStatus,
    NumOfProducts,
    Exited
FROM customers
ORDER BY balance_rank;

-- =====================================================================
-- @QUERY query_22_cumulative_balance.csv :: Cumulative customer balances
-- Purpose  : Window function analysis - running total and running share
--            of customer balances ordered from largest to smallest.
-- Business : Quantifies deposit concentration; e.g. the share of total
--            balance held by the top N customers informs risk-exposure
--            reporting and retention prioritisation.
-- =====================================================================
SELECT
    balance_rank,
    CustomerId,
    Geography,
    Balance,
    RunningTotalBalance,
    ROUND(RunningTotalBalance / (SELECT SUM(Balance) FROM customers) * 100, 4)
        AS cumulative_balance_pct,
    ROUND((SELECT SUM(Balance) FROM customers) / COUNT(*) OVER (), 2)
        AS total_balance
FROM (
    SELECT
        RANK() OVER (ORDER BY Balance DESC) AS balance_rank,
        CustomerId,
        Geography,
        Balance,
        SUM(Balance) OVER (ORDER BY Balance DESC
                           ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
            AS RunningTotalBalance
    FROM customers
) t
ORDER BY balance_rank;
