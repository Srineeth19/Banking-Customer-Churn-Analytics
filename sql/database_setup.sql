-- =====================================================================
-- database_setup.sql
-- Banking Customer Churn & Risk Analytics
-- Purpose: create the banking_analytics database and the customers table.
--
-- Notes:
--   * CustomerId is the primary key (business key, unique per customer).
--   * The table matches the 18-column analytical dataset produced by
--     python/feature_engineering.py (12 source columns + 6 derived segments).
--   * CREATE TABLE IF NOT EXISTS is used so re-running this script never
--     drops or deletes existing records.
--   * No credentials are stored in this script.
--
-- How to run (MySQL Workbench or CLI):
--   mysql -u root -p < sql/database_setup.sql
-- =====================================================================

CREATE DATABASE IF NOT EXISTS banking_analytics
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE banking_analytics;

CREATE TABLE IF NOT EXISTS customers (
    -- ---- business key -------------------------------------------------
    CustomerId            BIGINT       NOT NULL,

    -- ---- original analytical columns --------------------------------
    CreditScore           INT          NOT NULL,
    Geography             VARCHAR(20)  NOT NULL,
    Gender                VARCHAR(10)  NOT NULL,
    Age                   INT          NOT NULL,
    Tenure                INT          NOT NULL,
    Balance               DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    NumOfProducts         TINYINT      NOT NULL,
    HasCrCard             TINYINT      NOT NULL,
    IsActiveMember        TINYINT      NOT NULL,
    EstimatedSalary       DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    Exited                TINYINT      NOT NULL,

    -- ---- derived segmentation columns (from feature engineering) ----
    AgeGroup              VARCHAR(10)  NOT NULL,
    TenureGroup           VARCHAR(10)  NOT NULL,
    BalanceSegment        VARCHAR(20)  NOT NULL,
    CreditScoreCategory   VARCHAR(20)  NOT NULL,
    CustomerStatus        VARCHAR(10)  NOT NULL,
    EstimatedSalarySegment VARCHAR(20) NOT NULL,

    -- ---- constraints --------------------------------------------------
    PRIMARY KEY (CustomerId),
    CONSTRAINT chk_exited    CHECK (Exited IN (0, 1)),
    CONSTRAINT chk_products  CHECK (NumOfProducts BETWEEN 1 AND 4),
    CONSTRAINT chk_flags     CHECK (HasCrCard IN (0, 1) AND IsActiveMember IN (0, 1)),
    CONSTRAINT chk_age       CHECK (Age BETWEEN 18 AND 100),
    CONSTRAINT chk_tenure    CHECK (Tenure BETWEEN 0 AND 10),
    CONSTRAINT chk_balance   CHECK (Balance >= 0),
    CONSTRAINT chk_salary    CHECK (EstimatedSalary >= 0),
    -- ---- indexes (defined inline so CREATE TABLE IF NOT EXISTS is idempotent)
    KEY idx_customers_geography     (Geography),
    KEY idx_customers_age_group     (AgeGroup),
    KEY idx_customers_exited        (Exited),
    KEY idx_customers_balance_seg   (BalanceSegment)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COMMENT = 'Cleaned bank customer records with churn flag and segmentation attributes';

-- ---------------------------------------------------------------------
-- Optional: create a dedicated application user (run once, locally).
-- Replace <PASSWORD> with a strong password and keep it in an environment
-- variable - never commit it to the repository.
-- ---------------------------------------------------------------------
-- CREATE USER IF NOT EXISTS 'analytics'@'localhost' IDENTIFIED BY '<PASSWORD>';
-- GRANT SELECT, INSERT, UPDATE, DELETE, CREATE VIEW, SHOW VIEW
--     ON banking_analytics.* TO 'analytics'@'localhost';
-- FLUSH PRIVILEGES;

-- Show the resulting schema
SHOW TABLES;
SHOW CREATE TABLE customers;
