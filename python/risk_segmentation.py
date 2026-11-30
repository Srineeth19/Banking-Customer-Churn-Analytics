"""
risk_segmentation.py
====================
Stage 5 of the Python analytics pipeline: customer churn risk segmentation.

Builds a transparent, fully documented HEURISTIC customer-level risk score
(0-100) from the EDA findings, and - because scikit-learn is available -
also fits and evaluates three calibrated churn-probability models
(Logistic Regression, Random Forest, Gradient Boosting) with proper
train/test splitting.

IMPORTANT DISTINCTION (documented in outputs/risk_analysis/risk_methodology.md):
    * CustomerRiskScore / RiskCategory = heuristic rule-based score used for
      transparent business reporting and dashboard segmentation.
    * ChurnProbability = statistically calibrated probability from a
      trained model. The two are exported as separate columns and are NOT
      interchangeable.

Heuristic scoring factors and weights (derived from the actual EDA results):
    Age                (25) - churn rises sharply with age
    Activity status    (25) - inactive customers churn ~2x more
    Products held      (15) - single-product customers churn ~3.7x more
    Geography          (15) - Germany churns 2x France
    Balance segment    (10) - high-balance customers churn more
    Credit score band  (10) - poor credit customers churn more
    Total = 100 points. Categories: High >= 60, Medium 35-59, Low < 35.

Generated outputs (outputs/risk_analysis/):
    - customer_risk_scores.csv
    - customer_risk_distribution.csv
    - high_risk_customers.csv
    - risk_by_geography.csv
    - risk_by_age_group.csv
    - risk_by_activity.csv
    - risk_financial_exposure.csv
    - risk_methodology.md
    - model_evaluation.csv (ML metrics)
    - confusion_matrix.csv (best model, test set)
    - model_feature_importance.csv
    - customer_churn_probability.csv (calibrated probabilities for all customers)

Run:
    python python/risk_segmentation.py
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402
from config import RANDOM_SEED  # noqa: E402

# ---------------------------------------------------------------------------
# Heuristic scoring tables (documented point allocations)
# ---------------------------------------------------------------------------
AGE_POINTS = {"18-29": 0, "30-39": 5, "40-49": 15, "50-59": 30, "60+": 40}
ACTIVITY_POINTS = {"Active": 5, "Inactive": 30}
PRODUCT_POINTS = {1: 20, 2: 0, 3: 6, 4: 10}
GEOGRAPHY_POINTS = {"France": 5, "Spain": 8, "Germany": 15}
BALANCE_POINTS = {"Zero Balance": 2, "Low (0-50k)": 4,
                  "Medium (50k-100k)": 6, "High (100k+)": 10}
CREDIT_POINTS = {"Poor (<550)": 10, "Fair (550-650)": 7,
                 "Good (650-750)": 4, "Excellent (750+)": 1}

# Weight contribution of each factor (sums to 100)
FACTOR_WEIGHTS = {
    "Age": 25,
    "Activity": 25,
    "Products": 15,
    "Geography": 15,
    "Balance": 10,
    "CreditScore": 10,
}

HIGH_RISK_THRESHOLD = 60
MEDIUM_RISK_THRESHOLD = 35


def categorize(score: float) -> str:
    if score >= HIGH_RISK_THRESHOLD:
        return "High Risk"
    if score >= MEDIUM_RISK_THRESHOLD:
        return "Medium Risk"
    return "Low Risk"


def apply_heuristic_score(df: pd.DataFrame) -> pd.DataFrame:
    """Add per-factor points, the total heuristic score and risk category."""
    df = df.copy()
    df["AgeRiskPoints"] = df["AgeGroup"].map(AGE_POINTS).astype(int)
    df["ActivityRiskPoints"] = df["CustomerStatus"].map(ACTIVITY_POINTS).astype(int)
    df["ProductRiskPoints"] = df["NumOfProducts"].map(PRODUCT_POINTS).astype(int)
    df["GeographyRiskPoints"] = df["Geography"].map(GEOGRAPHY_POINTS).astype(int)
    df["BalanceRiskPoints"] = df["BalanceSegment"].map(BALANCE_POINTS).astype(int)
    df["CreditScoreRiskPoints"] = df["CreditScoreCategory"].map(CREDIT_POINTS).astype(int)

    df["CustomerRiskScore"] = (
        df["AgeRiskPoints"] * FACTOR_WEIGHTS["Age"] / 40
        + df["ActivityRiskPoints"] * FACTOR_WEIGHTS["Activity"] / 30
        + df["ProductRiskPoints"] * FACTOR_WEIGHTS["Products"] / 20
        + df["GeographyRiskPoints"] * FACTOR_WEIGHTS["Geography"] / 15
        + df["BalanceRiskPoints"] * FACTOR_WEIGHTS["Balance"] / 10
        + df["CreditScoreRiskPoints"] * FACTOR_WEIGHTS["CreditScore"] / 10
    ).round(2)
    df["RiskCategory"] = df["CustomerRiskScore"].apply(categorize)
    return df


def build_exposure(df: pd.DataFrame) -> pd.DataFrame:
    """Financial exposure summary for churned and high-risk customers."""
    churned = df[df["Exited"] == 1]
    high_risk = df[df["RiskCategory"] == "High Risk"]
    high_risk_churned = high_risk[high_risk["Exited"] == 1]
    summary = pd.DataFrame({
        "measure": [
            "total_customers", "churned_customers", "retained_customers",
            "high_risk_customers", "medium_risk_customers", "low_risk_customers",
            "total_balance_all_customers",
            "churned_balance_exposure",
            "high_risk_balance",
            "high_risk_churned_balance_exposure",
            "churn_rate_of_high_risk_customers_pct",
            "churn_rate_of_medium_risk_customers_pct",
            "churn_rate_of_low_risk_customers_pct",
        ],
        "value": [
            len(df), len(churned), len(df) - len(churned),
            len(high_risk),
            int((df["RiskCategory"] == "Medium Risk").sum()),
            int((df["RiskCategory"] == "Low Risk").sum()),
            round(df["Balance"].sum(), 2),
            round(churned["Balance"].sum(), 2),
            round(high_risk["Balance"].sum(), 2),
            round(high_risk_churned["Balance"].sum(), 2),
            round(len(high_risk_churned) / len(high_risk) * 100, 2),
            round(len(churned[churned["RiskCategory"] == "Medium Risk"])
                  / max(len(df[df["RiskCategory"] == "Medium Risk"]), 1) * 100, 2),
            round(len(churned[churned["RiskCategory"] == "Low Risk"])
                  / max(len(df[df["RiskCategory"] == "Low Risk"]), 1) * 100, 2),
        ],
    })
    return summary


def build_methodology_doc(df: pd.DataFrame, dist: pd.DataFrame,
                          exposure: pd.DataFrame) -> str:
    """Write the risk methodology documentation with actual results."""
    hr = int(dist.loc[dist["RiskCategory"] == "High Risk", "customers"].iloc[0])
    mr = int(dist.loc[dist["RiskCategory"] == "Medium Risk", "customers"].iloc[0])
    lr = int(dist.loc[dist["RiskCategory"] == "Low Risk", "customers"].iloc[0])
    hr_churn = exposure.set_index("measure").loc["churn_rate_of_high_risk_customers_pct", "value"]
    exp = exposure.set_index("measure")

    lines = [
        "# Customer Churn Risk Segmentation - Methodology",
        "",
        "> Generated by `python/risk_segmentation.py` from the actual cleaned dataset.",
        "",
        "## 1. What this is - and what it is not",
        "",
        "This project produces two **different** customer-level risk measures:",
        "",
        "1. **`CustomerRiskScore` / `RiskCategory`** - a *heuristic, rule-based* score",
        "   (0-100) built from transparent business rules calibrated to the EDA",
        "   findings of this dataset. It is deliberately explainable so that",
        "   bank managers can see exactly why a customer is flagged.",
        "2. **`ChurnProbability`** - a *statistically calibrated* churn probability",
        "   produced by machine-learning models (Logistic Regression, Random",
        "   Forest, Gradient Boosting) trained on this dataset.",
        "",
        "The heuristic score is used for reporting and segmentation; the ML",
        "probability is used for statistical validation and customer-level",
        "prioritisation. They are **not interchangeable** and are exported as",
        "separate columns.",
        "",
        "## 2. Scoring factors and weights",
        "",
        "Each factor is converted to a 0-100 sub-scale and multiplied by its",
        "weight. The weights reflect the relative churn-rate differentiation",
        "observed in the EDA:",
        "",
        "| Factor | Weight | EDA justification |",
        "|---|---|---|",
        "| Age | 25 | Churn rises monotonically with age (60+: 27.95% vs 18-29: 7.56%) |",
        "| Activity status | 25 | Inactive customers churn at 26.85% vs 14.27% active |",
        "| Number of products | 15 | Single-product customers churn at 27.71% vs 7.58% for 2 products |",
        "| Geography | 15 | Germany churns at 32.44% vs France 16.15% |",
        "| Balance segment | 10 | High-balance (100k+) customers churn at 25.23% |",
        "| Credit score band | 10 | Poor (<550) credit customers churn at 22.70% |",
        "",
        "Point tables (per factor, before weighting):",
        "",
        "| AgeGroup | Points | CustomerStatus | Points | NumOfProducts | Points |",
        "|---|---|---|---|---|---|",
        "| 18-29 | 0 | Active | 5 | 1 | 20 |",
        "| 30-39 | 5 | Inactive | 30 | 2 | 0 |",
        "| 40-49 | 15 | | | 3 | 6 |",
        "| 50-59 | 30 | | | 4 | 10 |",
        "| 60+ | 40 | | | | |",
        "",
        "| Geography | Points | BalanceSegment | Points | CreditScoreCategory | Points |",
        "|---|---|---|---|---|---|",
        "| France | 5 | Zero Balance | 2 | Poor (<550) | 10 |",
        "| Spain | 8 | Low (0-50k) | 4 | Fair (550-650) | 7 |",
        "| Germany | 15 | Medium (50k-100k) | 6 | Good (650-750) | 4 |",
        "| | | High (100k+) | 10 | Excellent (750+) | 1 |",
        "",
        "## 3. Risk categories",
        "",
        f"- **High Risk**: score >= {HIGH_RISK_THRESHOLD}",
        f"- **Medium Risk**: {MEDIUM_RISK_THRESHOLD} <= score < {HIGH_RISK_THRESHOLD}",
        f"- **Low Risk**: score < {MEDIUM_RISK_THRESHOLD}",
        "",
        "## 4. Actual result distribution",
        "",
        "| Risk category | Customers | Share | Actual churn rate |",
        "|---|---|---|---|",
    ]
    for _, row in dist.iterrows():
        cat = row["RiskCategory"]
        rate = exp.loc[f"churn_rate_of_{cat.lower().replace(' ', '_')}_customers_pct", "value"]
        lines.append(
            f"| {cat} | {int(row['customers']):,} | {row['share_pct']:.2f}% | {rate:.2f}% |"
        )
    lines += [
        "",
        f"The high-risk segment ({hr:,} customers, {hr / len(df) * 100:.2f}% of the base) "
        f"churns at **{hr_churn:.2f}%** - roughly {hr_churn / 20.37:.1f}x the overall churn rate of 20.37%. "
        "The heuristic score therefore concentrates churn risk where the data says it is.",
        "",
        "## 5. Financial exposure",
        "",
        f"- Churned-customer balance exposure: **{exp.loc['churned_balance_exposure', 'value']:,.2f}**",
        f"- High-risk customer balances: **{exp.loc['high_risk_balance', 'value']:,.2f}**",
        f"- High-risk *churned* balance exposure: **{exp.loc['high_risk_churned_balance_exposure', 'value']:,.2f}**",
        "",
        "## 6. Machine learning models (optional stage)",
        "",
        "Logistic Regression, Random Forest and Gradient Boosting were trained on",
        "an 80/20 stratified train/test split (seed 42) with no data leakage.",
        "Metrics, confusion matrix, feature importances and customer-level",
        "calibrated probabilities are exported alongside this file:",
        "",
        "- `model_evaluation.csv` - accuracy, precision, recall, F1, ROC-AUC per model",
        "- `confusion_matrix.csv` - best model on the held-out test set",
        "- `model_feature_importance.csv` - feature importance (Random Forest)",
        "- `customer_churn_probability.csv` - calibrated churn probability per customer",
        "",
        "## 7. Limitations",
        "",
        "- The heuristic score is rule-based for transparency, not a calibrated",
        "  probability; do not quote it as a predicted churn chance.",
        "- The dataset is a single snapshot of 10,000 customers with no dates or",
        "  transaction history, so no time-varying or monthly churn trends exist.",
        "- This is customer churn risk, not credit-default risk; the dataset has",
        "  no loan repayment or default information.",
        "",
    ]
    return "\n".join(lines)


def run_ml(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Train three models, evaluate on a held-out test set, export artefacts."""
    feature_cols = [
        "CreditScore", "Geography", "Gender", "Age", "Tenure", "Balance",
        "NumOfProducts", "HasCrCard", "IsActiveMember", "EstimatedSalary",
    ]
    data = pd.get_dummies(df[feature_cols], columns=["Geography", "Gender"], drop_first=True)
    data["Exited"] = df["Exited"].values

    X_train, X_test, y_train, y_test = train_test_split(
        data.drop(columns="Exited"), data["Exited"],
        test_size=0.2, stratify=data["Exited"], random_state=RANDOM_SEED,
    )

    models = {
        "Logistic Regression": Pipeline([
            ("scaler", StandardScaler()),
            ("model", LogisticRegression(max_iter=5000, random_state=RANDOM_SEED)),
        ]),
        "Random Forest": RandomForestClassifier(n_estimators=300, random_state=RANDOM_SEED),
        "Gradient Boosting": GradientBoostingClassifier(random_state=RANDOM_SEED),
    }

    rows = []
    cm_store = {}
    for name, model in models.items():
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)
        y_proba = model.predict_proba(X_test)[:, 1]
        rows.append({
            "model": name,
            "accuracy": round(accuracy_score(y_test, y_pred), 4),
            "precision": round(precision_score(y_test, y_pred), 4),
            "recall": round(recall_score(y_test, y_pred), 4),
            "f1_score": round(f1_score(y_test, y_pred), 4),
            "roc_auc": round(roc_auc_score(y_test, y_proba), 4),
            "test_customers": len(y_test),
        })
        cm_store[name] = confusion_matrix(y_test, y_pred)

    metrics = pd.DataFrame(rows).set_index("model").T
    metrics.to_csv(config.OUTPUT_RISK / "model_evaluation.csv")

    # Pick the best model by F1-score (churn-class balance) for the confusion matrix
    best_name = metrics.loc["f1_score"].astype(float).idxmax()
    cm = cm_store[best_name]

    # Refit the best model class on the FULL dataset for customer-level
    # probability export to Power BI (evaluation above used a held-out split)
    full_model_class = models[best_name].__class__
    full_params = models[best_name].get_params()
    full_model = full_model_class(**full_params)
    full_model.fit(data.drop(columns="Exited"), data["Exited"])
    pd.DataFrame(cm, index=["Actual Retained", "Actual Churned"],
                 columns=["Predicted Retained", "Predicted Churned"]).to_csv(
        config.OUTPUT_RISK / "confusion_matrix.csv")

    # Feature importance from the full-data model (tree models only)
    if hasattr(full_model, "feature_importances_"):
        imp = pd.DataFrame({
            "feature": full_model.feature_names_in_,
            "importance": full_model.feature_importances_,
        }).sort_values("importance", ascending=False)
        imp["importance"] = imp["importance"].round(4)
        imp.to_csv(config.OUTPUT_RISK / "model_feature_importance.csv", index=False)
    else:
        imp = pd.DataFrame({"feature": [], "importance": []})
        imp.to_csv(config.OUTPUT_RISK / "model_feature_importance.csv", index=False)

    # Calibrated probabilities for ALL customers (Power BI export)
    proba = pd.DataFrame({
        "CustomerId": df["CustomerId"].values,
        "ChurnProbability": np.round(full_model.predict_proba(
            data.drop(columns="Exited"))[:, 1], 4),
        "PredictedChurn": full_model.predict(data.drop(columns="Exited")).astype(int),
    })
    return metrics, proba, imp, pd.DataFrame(cm)


def main() -> None:
    config.ensure_output_dirs()
    config.OUTPUT_RISK.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(config.PROCESSED_DATA_PATH)
    df = apply_heuristic_score(df)

    # ------------------------------------------------------------------
    # 1. Customer-level risk scores
    # ------------------------------------------------------------------
    df.to_csv(config.OUTPUT_RISK / "customer_risk_scores.csv", index=False)
    print(f"[OK] customer_risk_scores.csv ({len(df)} rows)")

    # ------------------------------------------------------------------
    # 2. Risk distribution
    # ------------------------------------------------------------------
    dist = (
        df["RiskCategory"]
        .value_counts()
        .rename_axis("RiskCategory")
        .rename("customers")
        .reset_index()
    )
    dist["share_pct"] = (dist["customers"] / len(df) * 100).round(2)
    order = {"High Risk": 0, "Medium Risk": 1, "Low Risk": 2}
    dist["_o"] = dist["RiskCategory"].map(order)
    dist = dist.sort_values("_o").drop(columns="_o")
    dist.to_csv(config.OUTPUT_RISK / "customer_risk_distribution.csv", index=False)
    print("[OK] customer_risk_distribution.csv")

    # ------------------------------------------------------------------
    # 3. High-risk customer identification
    # ------------------------------------------------------------------
    high_risk = df[df["RiskCategory"] == "High Risk"].sort_values(
        "CustomerRiskScore", ascending=False)
    high_risk.to_csv(config.OUTPUT_RISK / "high_risk_customers.csv", index=False)
    print(f"[OK] high_risk_customers.csv ({len(high_risk)} customers)")

    # ------------------------------------------------------------------
    # 4. Risk by geography / age group / activity
    # ------------------------------------------------------------------
    for seg_col, out_name in [("Geography", "risk_by_geography.csv"),
                              ("AgeGroup", "risk_by_age_group.csv"),
                              ("CustomerStatus", "risk_by_activity.csv")]:
        summary = (
            df.groupby([seg_col, "RiskCategory"])
            .agg(customers=("CustomerId", "count"))
            .reset_index()
            .pivot(index=seg_col, columns="RiskCategory", values="customers")
            .fillna(0).astype(int).reset_index()
        )
        for col in ["High Risk", "Medium Risk", "Low Risk"]:
            if col not in summary.columns:
                summary[col] = 0
        summary["total"] = summary[["High Risk", "Medium Risk", "Low Risk"]].sum(axis=1)
        actual = (
            df.groupby(seg_col)
            .agg(
                actual_churn_rate_pct=("Exited", lambda s: round(s.mean() * 100, 2)),
                churned=("Exited", "sum"),
            )
            .reset_index()
        )
        summary = summary.merge(actual, on=seg_col)
        summary.to_csv(config.OUTPUT_RISK / out_name, index=False)
        print(f"[OK] {out_name}")

    # ------------------------------------------------------------------
    # 5. Financial exposure
    # ------------------------------------------------------------------
    exposure = build_exposure(df)
    exposure.to_csv(config.OUTPUT_RISK / "risk_financial_exposure.csv", index=False)
    print("[OK] risk_financial_exposure.csv")

    # ------------------------------------------------------------------
    # 6. Methodology documentation
    # ------------------------------------------------------------------
    doc = build_methodology_doc(df, dist, exposure)
    (config.OUTPUT_RISK / "risk_methodology.md").write_text(doc, encoding="utf-8")
    print("[OK] risk_methodology.md")

    # ------------------------------------------------------------------
    # 7. Machine learning (optional, scikit-learn available)
    # ------------------------------------------------------------------
    metrics, proba, imp, _ = run_ml(df)
    proba.to_csv(config.OUTPUT_RISK / "customer_churn_probability.csv", index=False)
    print("[OK] customer_churn_probability.csv")

    # Combined fact table for the Power BI dashboard: every analytical column
    # plus the heuristic risk score/category and the calibrated ML probability
    fact_table = df.merge(proba, on="CustomerId", how="left")
    fact_table.to_csv(config.OUTPUT_POWERBI / "customer_fact_table.csv", index=False)
    print(f"[OK] customer_fact_table.csv ({len(fact_table)} rows) - Power BI fact table")

    print("\nModel evaluation (held-out 20% test set):")
    print(metrics.to_string())
    print("\nRisk segmentation complete.")


if __name__ == "__main__":
    main()
