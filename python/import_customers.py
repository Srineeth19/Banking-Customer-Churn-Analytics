"""
import_customers.py
===================
Stage 6 of the Python analytics pipeline: load the cleaned dataset into MySQL.

Loads dataset/processed/Banking_Customer_Churn_Cleaned.csv into the
banking_analytics.customers table with professional ETL safeguards:

    - Connects to the local MySQL Server (config from environment variables)
    - Creates the database and table from sql/database_setup.sql if missing
    - Imports records in batches (executemany, 1,000 rows per batch)
    - Handles NULL values explicitly
    - Validates data types before insert (typed row conversion)
    - Prevents duplicate imports via INSERT ... ON DUPLICATE KEY UPDATE
      (CustomerId is the primary key, so re-runs are idempotent)
    - Uses transactions with rollback on any failure
    - Verifies imported record counts against the CSV
    - Never exposes credentials: password only from the DB_PASSWORD env var

Generated outputs:
    - outputs/logs/database_import_log.txt

Run:
    export DB_PASSWORD='your-password'        # Linux/macOS
    python python/import_customers.py
    (or: $env:DB_PASSWORD='your-password'  ; python python/import_customers.py)
"""

import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402

BATCH_SIZE = 1000

# Columns inserted, in table order
INSERT_COLUMNS = [
    "CustomerId", "CreditScore", "Geography", "Gender", "Age", "Tenure",
    "Balance", "NumOfProducts", "HasCrCard", "IsActiveMember",
    "EstimatedSalary", "Exited", "AgeGroup", "TenureGroup", "BalanceSegment",
    "CreditScoreCategory", "CustomerStatus", "EstimatedSalarySegment",
]


def log(message: str) -> None:
    line = f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | {message}"
    print(line)
    with open(config.OUTPUT_LOGS / "database_import_log.txt", "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def split_statements(sql_text: str) -> list[str]:
    """Split a SQL script into executable statements.

    Comment lines are removed first so that semicolons inside comments do
    not create bogus statements; the remaining text is split on ';'.
    """
    code_lines = [
        line for line in sql_text.splitlines()
        if not line.strip().startswith("--")
    ]
    return [stmt.strip() for stmt in "\n".join(code_lines).split(";") if stmt.strip()]


def ensure_database_and_table(conn) -> None:
    """Create the database and table from sql/database_setup.sql (idempotent)."""
    log("Ensuring database 'banking_analytics' and table 'customers' exist...")
    setup_sql = (config.SQL_DIR / "database_setup.sql").read_text(encoding="utf-8")
    with conn.cursor() as cur:
        for stmt in split_statements(setup_sql):
            cur.execute(stmt)
            if cur.description:  # drain result sets from SHOW/information statements
                cur.fetchall()
    conn.commit()
    log("Database and table schema verified (CREATE DATABASE/TABLE IF NOT EXISTS).")


def convert_row(record) -> tuple:
    """Convert a raw CSV record to typed values for the MySQL table."""
    CustomerId, CreditScore, Geography, Gender, Age, Tenure, Balance, \
        NumOfProducts, HasCrCard, IsActiveMember, EstimatedSalary, Exited, \
        AgeGroup, TenureGroup, BalanceSegment, CreditScoreCategory, \
        CustomerStatus, EstimatedSalarySegment = record
    return (
        int(CustomerId),
        int(CreditScore) if pd.notna(CreditScore) else None,
        str(Geography) if pd.notna(Geography) else None,
        str(Gender) if pd.notna(Gender) else None,
        int(Age) if pd.notna(Age) else None,
        int(Tenure) if pd.notna(Tenure) else None,
        Decimal(str(Balance)).quantize(Decimal("0.00")) if pd.notna(Balance) else None,
        int(NumOfProducts) if pd.notna(NumOfProducts) else None,
        int(HasCrCard) if pd.notna(HasCrCard) else None,
        int(IsActiveMember) if pd.notna(IsActiveMember) else None,
        Decimal(str(EstimatedSalary)).quantize(Decimal("0.00")) if pd.notna(EstimatedSalary) else None,
        int(Exited) if pd.notna(Exited) else None,
        str(AgeGroup) if pd.notna(AgeGroup) else None,
        str(TenureGroup) if pd.notna(TenureGroup) else None,
        str(BalanceSegment) if pd.notna(BalanceSegment) else None,
        str(CreditScoreCategory) if pd.notna(CreditScoreCategory) else None,
        str(CustomerStatus) if pd.notna(CustomerStatus) else None,
        str(EstimatedSalarySegment) if pd.notna(EstimatedSalarySegment) else None,
    )


def main() -> None:
    config.ensure_output_dirs()
    config.OUTPUT_LOGS.mkdir(parents=True, exist_ok=True)

    log("=" * 70)
    log("DATABASE IMPORT LOG - Banking Customer Churn Analytics")
    log("=" * 70)

    # ------------------------------------------------------------------
    # 1. Load cleaned CSV and validate
    # ------------------------------------------------------------------
    df = pd.read_csv(config.PROCESSED_DATA_PATH)
    csv_rows = len(df)
    log(f"Loaded cleaned dataset: {csv_rows} rows x {df.shape[1]} columns")

    missing_cols = [c for c in INSERT_COLUMNS if c not in df.columns]
    if missing_cols:
        log(f"ERROR: cleaned dataset missing columns: {missing_cols}")
        sys.exit(1)

    # ------------------------------------------------------------------
    # 2. Connect (server-level connection first to create the database)
    # ------------------------------------------------------------------
    server_cfg = config.get_db_config(use_database=False)
    import mysql.connector
    try:
        conn = mysql.connector.connect(**server_cfg)
    except mysql.connector.Error as exc:
        log(f"ERROR: cannot connect to MySQL Server at "
            f"{config.DB_HOST}:{config.DB_PORT} as {config.DB_USER}: {exc}")
        sys.exit(1)
    log(f"Connected to MySQL Server at {config.DB_HOST}:{config.DB_PORT}")

    try:
        ensure_database_and_table(conn)

        # ------------------------------------------------------------------
        # 3. Prepare the typed records
        # ------------------------------------------------------------------
        records = [tuple(df.loc[i, INSERT_COLUMNS]) for i in range(csv_rows)]
        typed_records = [convert_row(r) for r in records]
        log(f"Converted {len(typed_records)} records to typed row tuples (NULL-safe).")

        # ------------------------------------------------------------------
        # 4. Batched, transactional import (idempotent)
        # ------------------------------------------------------------------
        col_list = ", ".join(f"`{c}`" for c in INSERT_COLUMNS)
        insert_sql = (
            f"INSERT INTO customers ({col_list}) VALUES ("
            + ", ".join(["%s"] * len(INSERT_COLUMNS))
            + ") ON DUPLICATE KEY UPDATE "
            + ", ".join(
                f"`{c}` = VALUES(`{c}`)"
                for c in INSERT_COLUMNS if c != "CustomerId"
            )
        )
        log(f"Starting batched import (batch size {BATCH_SIZE})...")
        imported = 0
        try:
            with conn.cursor() as cur:
                for start in range(0, len(typed_records), BATCH_SIZE):
                    batch = typed_records[start:start + BATCH_SIZE]
                    cur.executemany(insert_sql, batch)
                    imported += len(batch)
                    log(f"  batch {start // BATCH_SIZE + 1}: "
                        f"{len(batch)} rows written (total {imported})")
            conn.commit()
            log(f"Import committed: {imported} rows written.")
        except mysql.connector.Error as exc:
            conn.rollback()
            log(f"ERROR: import failed, transaction rolled back: {exc}")
            sys.exit(1)

        # ------------------------------------------------------------------
        # 5. Verify imported record counts
        # ------------------------------------------------------------------
        db_cfg = config.get_db_config()
        verify_conn = mysql.connector.connect(**db_cfg)
        with verify_conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM customers")
            db_count = cur.fetchone()[0]
            cur.execute("SELECT COUNT(DISTINCT CustomerId) FROM customers")
            distinct_ids = cur.fetchone()[0]
            cur.execute("SELECT SUM(Exited = 1) FROM customers")
            churned_db = cur.fetchone()[0]
        verify_conn.close()

        if db_count == csv_rows and distinct_ids == csv_rows:
            log(f"VERIFICATION PASS: CSV rows={csv_rows}, DB rows={db_count}, "
                f"distinct CustomerIds={distinct_ids}")
        else:
            log(f"VERIFICATION FAIL: CSV rows={csv_rows}, DB rows={db_count}, "
                f"distinct CustomerIds={distinct_ids}")
            sys.exit(1)
        log(f"Churned customers in database: {churned_db}")
        log("DATABASE IMPORT COMPLETE")
    finally:
        conn.close()
        log("MySQL connection closed.")


if __name__ == "__main__":
    main()
