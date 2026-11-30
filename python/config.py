"""
config.py
=========
Shared configuration for the Banking Customer Churn & Risk Analytics project.

All scripts import paths, database connection settings and the visualization
theme from this module so the pipeline stays consistent and credentials never
get hardcoded.

Database credentials are read from environment variables only:
    DB_HOST     - MySQL/MariaDB host (default: 127.0.0.1 / localhost)
    DB_PORT     - MySQL/MariaDB port (default: 3306)
    DB_NAME     - database name (default: banking_analytics)
    DB_USER     - database user (default: root)
    DB_PASSWORD - database password (MUST be supplied via environment variable)

Example (Linux / macOS):
    export DB_PASSWORD='your-password'
    python python/import_customers.py

Example (Windows PowerShell):
    $env:DB_PASSWORD = 'your-password'
    python python/import_customers.py
"""

from pathlib import Path
import os

# ---------------------------------------------------------------------------
# Project paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_DATA_PATH = PROJECT_ROOT / "dataset" / "raw" / "Churn_Modelling.csv"
PROCESSED_DATA_PATH = PROJECT_ROOT / "dataset" / "processed" / "Banking_Customer_Churn_Cleaned.csv"

OUTPUT_PYTHON = PROJECT_ROOT / "outputs" / "python"
OUTPUT_EDA = PROJECT_ROOT / "outputs" / "eda"
OUTPUT_SQL = PROJECT_ROOT / "outputs" / "sql"
OUTPUT_RISK = PROJECT_ROOT / "outputs" / "risk_analysis"
OUTPUT_POWERBI = PROJECT_ROOT / "outputs" / "powerbi"
OUTPUT_LOGS = PROJECT_ROOT / "outputs" / "logs"

SQL_DIR = PROJECT_ROOT / "sql"

# ---------------------------------------------------------------------------
# Database configuration (credentials come from environment variables only)
# ---------------------------------------------------------------------------
DB_HOST = os.environ.get("DB_HOST", "127.0.0.1")
DB_PORT = int(os.environ.get("DB_PORT", "3306"))
DB_NAME = os.environ.get("DB_NAME", "banking_analytics")
DB_USER = os.environ.get("DB_USER", "root")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")


def get_db_config(database: str | None = None, use_database: bool = True) -> dict:
    """Return a mysql-connector-python connection config.

    The password is only ever read from the DB_PASSWORD environment variable;
    it is never written to source code or logs.

    use_database=False creates a server-level connection with no default
    database (needed to run CREATE DATABASE during setup).
    """
    if not DB_PASSWORD and DB_USER.lower() != "root":
        raise RuntimeError(
            "DB_PASSWORD environment variable is required for non-root users. "
            "Set it before running database scripts."
        )
    cfg = {
        "host": DB_HOST,
        "port": DB_PORT,
        "user": DB_USER,
        "password": DB_PASSWORD,
        "charset": "utf8mb4",
    }
    if use_database:
        cfg["database"] = database or DB_NAME
    return cfg


# ---------------------------------------------------------------------------
# Professional banking visualization theme
# Navy blue / white palette with blue, teal, red (churn) and green (retained)
# ---------------------------------------------------------------------------
THEME = {
    "navy": "#1F3864",
    "navy_light": "#2E5395",
    "blue": "#2E75B6",
    "blue_light": "#9DC3E6",
    "teal": "#2BA6A6",
    "red": "#C00000",
    "red_light": "#E06666",
    "green": "#2E7D32",
    "green_light": "#7FBA7F",
    "gray": "#7F7F7F",
    "gray_light": "#D9D9D9",
    "white": "#FFFFFF",
    "amber": "#E8A33D",
}

# Churn status colors used consistently across all charts
STATUS_COLORS = {"Churned": THEME["red"], "Retained": THEME["green"]}

RANDOM_SEED = 42  # global seed for reproducibility (train/test splits, models)


def ensure_output_dirs() -> None:
    """Create every output directory required by the project structure."""
    for directory in (
        OUTPUT_PYTHON,
        OUTPUT_EDA,
        OUTPUT_SQL,
        OUTPUT_RISK,
        OUTPUT_POWERBI,
        OUTPUT_LOGS,
    ):
        directory.mkdir(parents=True, exist_ok=True)
