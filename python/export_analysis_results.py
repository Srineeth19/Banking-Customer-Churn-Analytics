"""
export_analysis_results.py
==========================
Stage 7 of the Python analytics pipeline: execute the SQL business-analysis
suite and export every query result to CSV.

Parses the query blocks marked with `-- @QUERY <filename> :: <title>` inside
the SQL scripts under sql/, executes them against the MySQL database and
saves the actual result sets under outputs/sql/. Setup statements (CREATE
VIEW, USE, ...) that are not part of a query block are executed first so
the queries run against a ready schema.

Files processed (in execution order):
    sql/data_analysis.sql      -> queries 01-15
    sql/advanced_queries.sql   -> queries 16-22
    sql/risk_analysis.sql      -> queries 23-24
    sql/views.sql              -> view creation + query 25

Generated outputs:
    - outputs/sql/query_01_customer_count.csv ... query_25_retention_view.csv
    - outputs/logs/sql_execution_log.txt

Run:
    export DB_PASSWORD='your-password'
    python python/export_analysis_results.py
"""

import csv
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402

SQL_FILES = [
    "data_analysis.sql",
    "advanced_queries.sql",
    "risk_analysis.sql",
    "views.sql",
]


def log(message: str) -> None:
    line = f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | {message}"
    print(line)
    with open(config.OUTPUT_LOGS / "sql_execution_log.txt", "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def parse_sql_file(path: Path) -> tuple[str, list[tuple[str, str]]]:
    """Split a SQL file into (setup_sql, [(output_filename, query_sql), ...]).

    Query blocks start with a line of the form:
        -- @QUERY <output_filename> :: <title>
    and continue until the next @QUERY marker or end of file.
    """
    setup_lines: list[str] = []
    queries: list[tuple[str, str]] = []
    current_name: str | None = None
    current_lines: list[str] = []

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.rstrip()
        if line.startswith("-- @QUERY "):
            if current_name is not None:
                queries.append((current_name, "\n".join(current_lines).strip()))
            body = line[len("-- @QUERY "):]
            current_name, _, title = body.partition(" :: ")
            current_lines = []
        else:
            if current_name is None:
                setup_lines.append(raw_line)
            elif not line.strip().startswith("--"):
                # keep only executable SQL inside query blocks
                current_lines.append(raw_line)
    if current_name is not None:
        queries.append((current_name, "\n".join(current_lines).strip()))
    return "\n".join(setup_lines), queries


def main() -> None:
    config.ensure_output_dirs()
    config.OUTPUT_LOGS.mkdir(parents=True, exist_ok=True)
    config.OUTPUT_SQL.mkdir(parents=True, exist_ok=True)

    log("=" * 70)
    log("SQL EXECUTION LOG - Banking Customer Churn Analytics")
    log("=" * 70)

    import mysql.connector

    db_cfg = config.get_db_config()
    try:
        conn = mysql.connector.connect(**db_cfg)
    except mysql.connector.Error as exc:
        log(f"ERROR: cannot connect to MySQL Server at "
            f"{config.DB_HOST}:{config.DB_PORT} as {config.DB_USER}: {exc}")
        sys.exit(1)
    log(f"Connected to {config.DB_HOST}:{config.DB_PORT}/{db_cfg['database']}")

    total_queries = 0
    try:
        with conn.cursor() as cur:
            for filename in SQL_FILES:
                sql_path = config.SQL_DIR / filename
                log(f"Processing {filename}...")
                setup_sql, queries = parse_sql_file(sql_path)

                # Run setup statements (USE, CREATE VIEW, ...) if present
                if setup_sql.strip():
                    code_lines = [
                        line for line in setup_sql.splitlines()
                        if not line.strip().startswith("--")
                    ]
                    for stmt in "\n".join(code_lines).split(";"):
                        stmt = stmt.strip()
                        if stmt:
                            cur.execute(stmt)
                            if cur.description:  # drain SHOW/CREATE VIEW results
                                cur.fetchall()
                    log(f"  setup statements executed from {filename}")

                for out_name, query_sql in queries:
                    total_queries += 1
                    start = time.time()
                    cur.execute(query_sql)
                    columns = [desc[0] for desc in cur.description]
                    rows = cur.fetchall()
                    elapsed = time.time() - start

                    out_path = config.OUTPUT_SQL / out_name
                    with open(out_path, "w", newline="", encoding="utf-8") as fh:
                        writer = csv.writer(fh)
                        writer.writerow(columns)
                        for row in rows:
                            writer.writerow(
                                ["" if v is None else v for v in row]
                            )
                    log(f"  [{total_queries:02d}] {out_name}: "
                        f"{len(rows)} rows, {elapsed:.3f}s")
        log(f"SQL suite complete: {total_queries} queries executed and exported.")
    except mysql.connector.Error as exc:
        log(f"ERROR: query execution failed: {exc}")
        sys.exit(1)
    finally:
        conn.close()
        log("MySQL connection closed.")


if __name__ == "__main__":
    main()
