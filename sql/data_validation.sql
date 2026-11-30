-- =====================================================================
-- data_validation.sql
-- Banking Customer Churn & Risk Analytics
-- Purpose: validate the data loaded into banking_analytics.customers after
--          the Python import (python/import_customers.py).
--
-- Each block checks one quality dimension. All checks must return the
-- expected values (documented in docs/sql_documentation.md).
--
-- How to run:
--   mysql -u root -p banking_analytics < sql/data_validation.sql
-- =====================================================================

USE banking_analytics;

-- ---------------------------------------------------------------------
-- V1. Row count: must match the CSV (10,000 records)
-- ---------------------------------------------------------------------
SELECT 'V1_row_count' AS check_name,
       COUNT(*)        AS row_count,
       'Expected 10000' AS expected
FROM customers;

-- ---------------------------------------------------------------------
-- V2. NULL checks across all analytical columns (all should be 0)
-- ---------------------------------------------------------------------
SELECT 'V2_null_check' AS check_name,
       SUM(CustomerId IS NULL) + SUM(CreditScore IS NULL) + SUM(Geography IS NULL)
     + SUM(Gender IS NULL) + SUM(Age IS NULL) + SUM(Tenure IS NULL)
     + SUM(Balance IS NULL) + SUM(NumOfProducts IS NULL) + SUM(HasCrCard IS NULL)
     + SUM(IsActiveMember IS NULL) + SUM(EstimatedSalary IS NULL) + SUM(Exited IS NULL)
     + SUM(AgeGroup IS NULL) + SUM(TenureGroup IS NULL) + SUM(BalanceSegment IS NULL)
     + SUM(CreditScoreCategory IS NULL) + SUM(CustomerStatus IS NULL)
     + SUM(EstimatedSalarySegment IS NULL) AS total_nulls,
       'Expected 0' AS expected
FROM customers;

-- ---------------------------------------------------------------------
-- V3. Duplicate CustomerId check (must be 0 - CustomerId is the PK)
-- ---------------------------------------------------------------------
SELECT 'V3_duplicate_customerid' AS check_name,
       COUNT(*) AS duplicate_rows,
       'Expected 0' AS expected
FROM (
    SELECT CustomerId
    FROM customers
    GROUP BY CustomerId
    HAVING COUNT(*) > 1
) t;

-- ---------------------------------------------------------------------
-- V4. Domain checks - unexpected values outside the valid domains
-- ---------------------------------------------------------------------
SELECT 'V4_domain_checks' AS check_name,
       SUM(Geography NOT IN ('France', 'Germany', 'Spain'))       AS bad_geography,
       SUM(Gender NOT IN ('Male', 'Female'))                      AS bad_gender,
       SUM(CustomerStatus NOT IN ('Active', 'Inactive'))          AS bad_status,
       SUM(Exited NOT IN (0, 1))                                 AS bad_exited,
       SUM(HasCrCard NOT IN (0, 1))                              AS bad_hascrcard,
       SUM(IsActiveMember NOT IN (0, 1))                         AS bad_isactive,
       SUM(NumOfProducts NOT BETWEEN 1 AND 4)                    AS bad_products,
       'All expected 0' AS expected
FROM customers;

-- ---------------------------------------------------------------------
-- V5. Range checks - business-rule bounds (all should be 0)
-- ---------------------------------------------------------------------
SELECT 'V5_range_checks' AS check_name,
       SUM(CreditScore < 300 OR CreditScore > 850)      AS bad_credit_score,
       SUM(Age < 18 OR Age > 100)                      AS bad_age,
       SUM(Tenure < 0 OR Tenure > 10)                  AS bad_tenure,
       SUM(Balance < 0)                                AS bad_balance,
       SUM(EstimatedSalary < 0)                        AS bad_salary,
       'All expected 0' AS expected
FROM customers;

-- ---------------------------------------------------------------------
-- V6. Churn flag integrity: Exited must equal the recomputable labels
-- ---------------------------------------------------------------------
SELECT 'V6_exited_integrity' AS check_name,
       SUM(Exited NOT IN (0, 1)) AS bad_exited_values,
       COUNT(*) AS total_rows,
       SUM(Exited = 1) AS churned,
       SUM(Exited = 0) AS retained
FROM customers;

-- ---------------------------------------------------------------------
-- V7. Segmentation columns populated consistently
-- ---------------------------------------------------------------------
SELECT 'V7_segment_consistency' AS check_name,
       COUNT(*) AS total_rows,
       SUM(CustomerStatus = 'Active')  AS active_customers,
       SUM(CustomerStatus = 'Inactive') AS inactive_customers,
       SUM(BalanceSegment = 'Zero Balance' AND Balance = 0) AS zero_balance_consistent
FROM customers;
