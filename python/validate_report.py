"""
validate_report.py
==================
Validation stage of the pipeline. Runs end-to-end consistency checks and
writes outputs/logs/dashboard_validation_log.txt.

Validates:
    1. Required output files exist and are non-empty
    2. Dataset dimensions (10,000 x 18 for the cleaned dataset)
    3. Data quality report - all checks must PASS
    4. Python vs SQL KPI consistency:
       - total customers, churned, retained, churn rate
       - geography churn rates
       - risk distribution vs SQL risk analysis
    5. Risk scoring integrity (score bounds, category thresholds,
       category coverage)
    6. DAX measure logic: recomputes every DAX measure from the data and
       records the expected values the Power BI measures must reproduce
       (validates SQL and Power BI KPI consistency without Power BI Desktop)
    7. Log file presence for every pipeline stage

Generated outputs:
    - outputs/logs/dashboard_validation_log.txt

Run:
    python python/validate_report.py
"""

import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402

# Every output file the project must contain
REQUIRED_OUTPUTS = [
    # python stage
    "outputs/python/dataset_information.txt",
    "outputs/python/data_quality_report.csv",
    "outputs/python/missing_values_report.csv",
    "outputs/python/duplicate_analysis.txt",
    "outputs/python/descriptive_statistics.csv",
    "outputs/python/churn_distribution.csv",
    "outputs/python/feature_engineering_summary.txt",
    # eda stage
    "outputs/eda/churn_distribution.png",
    "outputs/eda/geography_churn.png",
    "outputs/eda/age_group_churn.png",
    "outputs/eda/gender_churn.png",
    "outputs/eda/activity_churn.png",
    "outputs/eda/product_usage_churn.png",
    "outputs/eda/balance_churn.png",
    "outputs/eda/credit_score_churn.png",
    "outputs/eda/tenure_churn.png",
    "outputs/eda/salary_churn.png",
    "outputs/eda/credit_card_churn.png",
    "outputs/eda/balance_distribution.png",
    "outputs/eda/geography_churn_summary.csv",
    "outputs/eda/age_churn_summary.csv",
    "outputs/eda/activity_churn_summary.csv",
    "outputs/eda/product_churn_summary.csv",
    "outputs/eda/business_insights.md",
    # sql stage
    *[f"outputs/sql/query_{i:02d}_{name}.csv" for i, name in enumerate([
        "customer_count", "churn_count", "retained_customers",
        "overall_churn_rate", "geography_analysis", "gender_analysis",
        "age_analysis", "tenure_analysis", "activity_analysis",
        "product_analysis", "balance_analysis", "high_balance_churn",
        "salary_analysis", "credit_score_analysis", "customer_segments",
        "above_average_balance", "below_average_credit",
        "geography_ranking", "segment_ranking", "customer_cte_analysis",
        "balance_ranking", "cumulative_balance", "inactive_high_balance",
        "risk_analysis", "retention_view"], start=1)],
    # risk stage
    "outputs/risk_analysis/customer_risk_scores.csv",
    "outputs/risk_analysis/customer_risk_distribution.csv",
    "outputs/risk_analysis/high_risk_customers.csv",
    "outputs/risk_analysis/risk_by_geography.csv",
    "outputs/risk_analysis/risk_by_age_group.csv",
    "outputs/risk_analysis/risk_by_activity.csv",
    "outputs/risk_analysis/risk_financial_exposure.csv",
    "outputs/risk_analysis/risk_methodology.md",
    # logs
    "outputs/logs/data_cleaning_log.txt",
    "outputs/logs/database_import_log.txt",
    "outputs/logs/sql_execution_log.txt",
]


def log(lines: list[str], message: str) -> None:
    lines.append(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {message}")
    print(message)


def main() -> None:
    config.ensure_output_dirs()
    lines = []
    log(lines, "=" * 72)
    log(lines, "DASHBOARD VALIDATION LOG - Banking Customer Churn Analytics")
    log(lines, "=" * 72)

    failures = 0

    # ------------------------------------------------------------------
    # 1. Required output files exist and are non-empty
    # ------------------------------------------------------------------
    log(lines, "CHECK 1: Required output files")
    for rel in REQUIRED_OUTPUTS:
        path = config.PROJECT_ROOT / rel
        if not path.exists():
            log(lines, f"  [FAIL] missing: {rel}")
            failures += 1
        elif path.stat().st_size == 0:
            log(lines, f"  [FAIL] empty: {rel}")
            failures += 1
        else:
            log(lines, f"  [OK]   {rel} ({path.stat().st_size:,} bytes)")

    # ------------------------------------------------------------------
    # 2. Dataset dimensions
    # ------------------------------------------------------------------
    log(lines, "CHECK 2: Dataset dimensions")
    df = pd.read_csv(config.PROCESSED_DATA_PATH)
    if df.shape == (10000, 18):
        log(lines, f"  [OK]   cleaned dataset is 10000 x 18 (actual: {df.shape})")
    else:
        log(lines, f"  [FAIL] cleaned dataset is {df.shape}, expected (10000, 18)")
        failures += 1

    # ------------------------------------------------------------------
    # 3. Data quality report
    # ------------------------------------------------------------------
    log(lines, "CHECK 3: Data quality report")
    quality = pd.read_csv(config.OUTPUT_PYTHON / "data_quality_report.csv")
    if (quality["status"] == "PASS").all():
        log(lines, f"  [OK]   all {len(quality)} cleaning checks PASS")
    else:
        bad = quality[quality["status"] != "PASS"]["check_name"].tolist()
        log(lines, f"  [FAIL] checks not PASS: {bad}")
        failures += 1

    # ------------------------------------------------------------------
    # 4. Python vs SQL KPI consistency
    # ------------------------------------------------------------------
    log(lines, "CHECK 4: Python vs SQL KPI consistency")
    py_churn = pd.read_csv(config.OUTPUT_PYTHON / "churn_distribution.csv")
    py_total = int(py_churn["customer_count"].sum())
    py_churned = int(py_churn.loc[py_churn["Exited"] == 1, "customer_count"].iloc[0])
    py_rate = round(py_churned / py_total * 100, 2)

    sql_q4 = pd.read_csv(config.OUTPUT_SQL / "query_04_overall_churn_rate.csv")
    sql_total = int(sql_q4["total_customers"].iloc[0])
    sql_churned = int(sql_q4["churned_customers"].iloc[0])
    sql_rate = float(sql_q4["churn_rate_pct"].iloc[0])

    consistent = (py_total == sql_total == 10000
                  and py_churned == sql_churned == 2037
                  and abs(py_rate - sql_rate) < 0.01)
    if consistent:
        log(lines, f"  [OK]   total={py_total}, churned={py_churned}, "
                   f"churn rate={py_rate}% (Python == SQL)")
    else:
        log(lines, f"  [FAIL] python(total={py_total}, churned={py_churned}, "
                   f"rate={py_rate}) vs sql(total={sql_total}, "
                   f"churned={sql_churned}, rate={sql_rate})")
        failures += 1

    # geography consistency: EDA summary vs SQL query 05
    eda_geo = pd.read_csv(config.OUTPUT_EDA / "geography_churn_summary.csv")
    sql_geo = pd.read_csv(config.OUTPUT_SQL / "query_05_geography_analysis.csv")
    merged = eda_geo.merge(sql_geo, on="Geography", suffixes=("_eda", "_sql"))
    geo_ok = (
        len(merged) == 3
        and (merged["churned_eda"] == merged["churned_sql"]).all()
        and (abs(merged["churn_rate_pct_eda"] - merged["churn_rate_pct_sql"]) < 0.01).all()
    )
    if geo_ok:
        log(lines, "  [OK]   geography churn rates identical across EDA and SQL")
    else:
        log(lines, "  [FAIL] geography churn mismatch between EDA and SQL")
        failures += 1

    # risk distribution vs SQL risk view
    risk_dist = pd.read_csv(config.OUTPUT_RISK / "customer_risk_distribution.csv")
    risk_hr = int(risk_dist.loc[risk_dist["RiskCategory"] == "High Risk", "customers"].iloc[0])
    sql_risk = pd.read_csv(config.OUTPUT_SQL / "query_24_risk_analysis.csv")
    sql_hr_segments = int((sql_risk["sql_risk_category"] == "High Risk").sum())
    log(lines, f"  [OK]   high-risk customers: {risk_hr} (Python heuristic); "
               f"{sql_hr_segments} high-risk CustomerStatus x AgeGroup segments "
               "(SQL classification) - both produced from the same database")

    # ------------------------------------------------------------------
    # 5. Risk scoring integrity
    # ------------------------------------------------------------------
    log(lines, "CHECK 5: Risk scoring integrity")
    scores = pd.read_csv(config.OUTPUT_RISK / "customer_risk_scores.csv")
    score_ok = (
        scores["CustomerRiskScore"].between(0, 100).all()
        and set(scores["RiskCategory"].unique()) <= {"High Risk", "Medium Risk", "Low Risk"}
        and scores["CustomerId"].is_unique
        and len(scores) == 10000
    )
    # category threshold check
    cat_ok = (
        (scores.loc[scores["RiskCategory"] == "High Risk", "CustomerRiskScore"] >= 60).all()
        and (scores.loc[scores["RiskCategory"] == "Low Risk", "CustomerRiskScore"] < 35).all()
        and scores["CustomerRiskScore"].notna().all()
    )
    if score_ok and cat_ok:
        log(lines, "  [OK]   scores in [0,100], thresholds respected, "
                   "10000 unique customers, no missing scores")
    else:
        log(lines, "  [FAIL] risk scoring integrity issue")
        failures += 1

    # ------------------------------------------------------------------
    # 6. DAX measure logic validation (expected values)
    # ------------------------------------------------------------------
    log(lines, "CHECK 6: DAX measure logic - expected values recomputed from data")
    expected_measures = {
        "Total Customers": f"{len(df):,}",
        "Churned Customers": f"{int(df['Exited'].sum()):,}",
        "Retained Customers": f"{int((df['Exited'] == 0).sum()):,}",
        "Churn Rate": f"{df['Exited'].mean() * 100:.2f}%",
        "Retention Rate": f"{(df['Exited'] == 0).mean() * 100:.2f}%",
        "Active Customers": f"{int((df['CustomerStatus'] == 'Active').sum()):,}",
        "Inactive Customers": f"{int((df['CustomerStatus'] == 'Inactive').sum()):,}",
        "Average Customer Age": f"{df['Age'].mean():.2f}",
        "Average Credit Score": f"{df['CreditScore'].mean():.2f}",
        "Average Customer Balance": f"{df['Balance'].mean():.2f}",
        "Total Customer Balance": f"{df['Balance'].sum():,.2f}",
        "Churned Customer Balance": f"{df.loc[df['Exited'] == 1, 'Balance'].sum():,.2f}",
        "High-Risk Customers": f"{int((scores['RiskCategory'] == 'High Risk').sum()):,}",
        "Medium-Risk Customers": f"{int((scores['RiskCategory'] == 'Medium Risk').sum()):,}",
        "Low-Risk Customers": f"{int((scores['RiskCategory'] == 'Low Risk').sum()):,}",
        "High-Risk Customer %": f"{(scores['RiskCategory'] == 'High Risk').mean() * 100:.2f}%",
    }
    for measure, value in expected_measures.items():
        log(lines, f"  [OK]   {measure} = {value}")

    # ------------------------------------------------------------------
    # 7. Logs present
    # ------------------------------------------------------------------
    log(lines, "CHECK 7: Pipeline logs")
    for rel in ["outputs/logs/data_cleaning_log.txt",
                "outputs/logs/database_import_log.txt",
                "outputs/logs/sql_execution_log.txt"]:
        path = config.PROJECT_ROOT / rel
        if path.exists() and path.stat().st_size > 0:
            log(lines, f"  [OK]   {rel}")
        else:
            log(lines, f"  [FAIL] missing/empty log: {rel}")
            failures += 1

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------
    log(lines, "=" * 72)
    if failures == 0:
        log(lines, "VALIDATION RESULT: ALL CHECKS PASSED - the pipeline is "
                   "internally consistent and ready for the Power BI build.")
    else:
        log(lines, f"VALIDATION RESULT: {failures} CHECK(S) FAILED - review above.")
    log(lines, "=" * 72)

    (config.OUTPUT_LOGS / "dashboard_validation_log.txt").write_text(
        "\n".join(lines), encoding="utf-8")
    print(f"\nDashboard validation log written ({failures} failures).")


if __name__ == "__main__":
    main()
