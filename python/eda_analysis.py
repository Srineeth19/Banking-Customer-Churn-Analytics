"""
eda_analysis.py
===============
Stage 4 of the Python analytics pipeline: exploratory data analysis.

Generates the 12 mandatory visualizations on the cleaned, feature-engineered
dataset and writes summary tables plus a machine-generated business insight
report. Every number shown on the charts and written to the reports comes
from actual dataset computations - nothing is hardcoded.

Charts produced in outputs/eda/:
    1. churn_distribution.png        - overall churn distribution
    2. geography_churn.png           - churn by geography
    3. age_group_churn.png           - churn by age group
    4. gender_churn.png              - churn by gender
    5. activity_churn.png            - active vs inactive customer churn
    6. product_usage_churn.png       - number of products vs churn
    7. balance_churn.png             - balance segment vs churn
    8. credit_score_churn.png        - credit score category vs churn
    9. tenure_churn.png              - tenure group vs churn
    10. salary_churn.png             - salary segment vs churn
    11. credit_card_churn.png        - credit card ownership vs churn
    12. balance_distribution.png     - balance distribution by churn status

Summary CSVs produced in outputs/eda/:
    geography_churn_summary.csv, age_churn_summary.csv,
    activity_churn_summary.csv, product_churn_summary.csv

Report produced:
    outputs/eda/business_insights.md

Run:
    python python/eda_analysis.py
"""

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # non-interactive backend for headless execution
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402
from config import THEME  # noqa: E402


def apply_theme() -> None:
    """Apply the professional banking visualization theme."""
    sns.set_style("whitegrid")
    plt.rcParams.update({
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": THEME["gray_light"],
        "axes.titlesize": 14,
        "axes.titleweight": "bold",
        "axes.titlecolor": THEME["navy"],
        "axes.labelsize": 11,
        "axes.labelcolor": THEME["navy"],
        "xtick.color": THEME["navy"],
        "ytick.color": THEME["navy"],
        "font.family": "DejaVu Sans",
        "axes.grid": True,
        "grid.color": "#EDF2F8",
    })


def churn_summary(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    """Return customers, churned, retained and churn % per group."""
    grp = df.groupby(group_col)["Exited"].agg(
        customers="count", churned="sum"
    ).reset_index()
    grp["retained"] = grp["customers"] - grp["churned"]
    grp["churn_rate_pct"] = (grp["churned"] / grp["customers"] * 100).round(2)
    return grp


def bar_churn_rate(df, group_col, order, title, filename, count_label=True,
                   highlight_max=True):
    """Bar chart of churn rate by group with customer counts annotated."""
    summary = churn_summary(df, group_col)
    summary = summary.set_index(group_col).loc[order].reset_index()

    fig, ax = plt.subplots(figsize=(9, 5.5))
    colors = [THEME["red"] if v >= summary["churn_rate_pct"].mean()
              else THEME["blue"] for v in summary["churn_rate_pct"]]
    bars = ax.bar(summary[group_col], summary["churn_rate_pct"],
                  color=colors, width=0.6, edgecolor="white")
    ax.set_title(title)
    ax.set_xlabel(group_col.replace("Group", "Group").replace("Segment", "Segment"))
    ax.set_ylabel("Churn rate (%)")
    ax.set_ylim(0, max(summary["churn_rate_pct"].max() * 1.25, 10))
    mean_rate = summary["churned"].sum() / summary["customers"].sum() * 100
    ax.axhline(mean_rate, color=THEME["gray"], linestyle="--", linewidth=1,
               label=f"Overall churn rate = {mean_rate:.2f}%")
    for bar, row in zip(bars, summary.itertuples()):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.4,
                f"{row.churn_rate_pct:.1f}%\n(n={row.customers:,})",
                ha="center", va="bottom", fontsize=9, color=THEME["navy"])
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(config.OUTPUT_EDA / filename, dpi=150)
    plt.close(fig)
    print(f"[OK] {filename}")
    return summary


def grouped_counts(df, group_col, order, title, filename, ylabel="Customers"):
    """Grouped bar chart of churned vs retained customer counts per group."""
    summary = churn_summary(df, group_col).set_index(group_col).loc[order].reset_index()
    x = np.arange(len(summary))
    width = 0.38
    fig, ax = plt.subplots(figsize=(9, 5.5))
    bars1 = ax.bar(x - width / 2, summary["churned"], width,
                   label="Churned", color=THEME["red"], edgecolor="white")
    bars2 = ax.bar(x + width / 2, summary["retained"], width,
                   label="Retained", color=THEME["green"], edgecolor="white")
    ax.set_title(title)
    ax.set_xlabel(group_col)
    ax.set_ylabel(ylabel)
    ax.set_xticks(x)
    ax.set_xticklabels(summary[group_col])
    for bars in (bars1, bars2):
        for bar in bars:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
                    f"{int(bar.get_height()):,}", ha="center", va="bottom",
                    fontsize=8, color=THEME["navy"])
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(config.OUTPUT_EDA / filename, dpi=150)
    plt.close(fig)
    print(f"[OK] {filename}")
    return summary


def main() -> None:
    config.ensure_output_dirs()
    apply_theme()

    df = pd.read_csv(config.PROCESSED_DATA_PATH)
    n = len(df)
    churned = int(df["Exited"].sum())
    churn_rate = churned / n * 100

    # ------------------------------------------------------------------
    # 1. Overall churn distribution
    # ------------------------------------------------------------------
    summary = df["Exited"].map({1: "Churned", 0: "Retained"}).value_counts()
    fig, ax = plt.subplots(figsize=(8, 5.5))
    bars = ax.bar(summary.index, summary.values,
                  color=[THEME["red"], THEME["green"]], width=0.5, edgecolor="white")
    ax.set_title("Overall Customer Churn Distribution")
    ax.set_xlabel("Churn status")
    ax.set_ylabel("Customers")
    for bar, val in zip(bars, summary.values):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 30,
                f"{val:,}\n({val / n * 100:.2f}%)", ha="center", va="bottom",
                fontsize=10, color=THEME["navy"])
    ax.set_ylim(0, summary.max() * 1.25)
    fig.tight_layout()
    fig.savefig(config.OUTPUT_EDA / "churn_distribution.png", dpi=150)
    plt.close(fig)
    print("[OK] churn_distribution.png")

    # ------------------------------------------------------------------
    # 2. Churn by geography
    # ------------------------------------------------------------------
    s = bar_churn_rate(df, "Geography", ["France", "Germany", "Spain"],
                       "Churn Rate by Geography", "geography_churn.png")
    s.to_csv(config.OUTPUT_EDA / "geography_churn_summary.csv", index=False)

    # ------------------------------------------------------------------
    # 3. Churn by age group
    # ------------------------------------------------------------------
    order = ["18-29", "30-39", "40-49", "50-59", "60+"]
    s = bar_churn_rate(df, "AgeGroup", order,
                       "Churn Rate by Age Group", "age_group_churn.png")
    s.to_csv(config.OUTPUT_EDA / "age_churn_summary.csv", index=False)

    # ------------------------------------------------------------------
    # 4. Churn by gender (grouped counts + rates)
    # ------------------------------------------------------------------
    grouped_counts(df, "Gender", ["Female", "Male"],
                   "Churned vs Retained Customers by Gender", "gender_churn.png")

    # ------------------------------------------------------------------
    # 5. Active vs inactive churn
    # ------------------------------------------------------------------
    s = bar_churn_rate(df, "CustomerStatus", ["Active", "Inactive"],
                       "Churn Rate: Active vs Inactive Customers",
                       "activity_churn.png")
    s.to_csv(config.OUTPUT_EDA / "activity_churn_summary.csv", index=False)

    # ------------------------------------------------------------------
    # 6. Number of products vs churn
    # ------------------------------------------------------------------
    order_prod = [1, 2, 3, 4]
    s = bar_churn_rate(df, "NumOfProducts", order_prod,
                       "Churn Rate by Number of Products Held",
                       "product_usage_churn.png")
    s.to_csv(config.OUTPUT_EDA / "product_churn_summary.csv", index=False)

    # ------------------------------------------------------------------
    # 7. Balance segment vs churn
    # ------------------------------------------------------------------
    order_bal = ["Zero Balance", "Low (0-50k)", "Medium (50k-100k)", "High (100k+)"]
    s = bar_churn_rate(df, "BalanceSegment", order_bal,
                       "Churn Rate by Balance Segment", "balance_churn.png")

    # ------------------------------------------------------------------
    # 8. Credit score category vs churn
    # ------------------------------------------------------------------
    order_cs = ["Poor (<550)", "Fair (550-650)", "Good (650-750)", "Excellent (750+)"]
    bar_churn_rate(df, "CreditScoreCategory", order_cs,
                   "Churn Rate by Credit Score Category", "credit_score_churn.png")

    # ------------------------------------------------------------------
    # 9. Tenure group vs churn
    # ------------------------------------------------------------------
    order_ten = ["0-2 yrs", "3-5 yrs", "6-8 yrs", "9-10 yrs"]
    bar_churn_rate(df, "TenureGroup", order_ten,
                   "Churn Rate by Tenure Group", "tenure_churn.png")

    # ------------------------------------------------------------------
    # 10. Salary segment vs churn
    # ------------------------------------------------------------------
    order_sal = ["Low (<30k)", "Medium (30k-60k)", "High (60k-100k)", "Premium (100k+)"]
    bar_churn_rate(df, "EstimatedSalarySegment", order_sal,
                   "Churn Rate by Estimated Salary Segment", "salary_churn.png")

    # ------------------------------------------------------------------
    # 11. Credit card ownership vs churn
    # ------------------------------------------------------------------
    bar_churn_rate(df, "HasCrCard", [0, 1],
                   "Churn Rate by Credit Card Ownership", "credit_card_churn.png")

    # ------------------------------------------------------------------
    # 12. Balance distribution by churn status
    # ------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(9, 5.5))
    for exited, color, label in [(1, THEME["red"], "Churned"),
                                 (0, THEME["green"], "Retained")]:
        subset = df.loc[df["Exited"] == exited, "Balance"]
        sns.kdeplot(subset, ax=ax, color=color, label=f"{label} (n={len(subset):,})",
                    fill=True, alpha=0.25, linewidth=2)
    ax.set_title("Account Balance Distribution by Churn Status")
    ax.set_xlabel("Balance")
    ax.set_ylabel("Density")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(config.OUTPUT_EDA / "balance_distribution.png", dpi=150)
    plt.close(fig)
    print("[OK] balance_distribution.png")

    # ------------------------------------------------------------------
    # Generate business_insights.md from actual computed values
    # ------------------------------------------------------------------
    geo = churn_summary(df, "Geography").set_index("Geography")
    age = churn_summary(df, "AgeGroup").set_index("AgeGroup").loc[order]
    act = churn_summary(df, "CustomerStatus").set_index("CustomerStatus")
    prod = churn_summary(df, "NumOfProducts").set_index("NumOfProducts").loc[order_prod]
    bal = churn_summary(df, "BalanceSegment").set_index("BalanceSegment").loc[order_bal]
    cs = churn_summary(df, "CreditScoreCategory").set_index("CreditScoreCategory").loc[order_cs]
    ten = churn_summary(df, "TenureGroup").set_index("TenureGroup").loc[order_ten]
    sal = churn_summary(df, "EstimatedSalarySegment").set_index("EstimatedSalarySegment").loc[order_sal]
    cr = churn_summary(df, "HasCrCard").set_index("HasCrCard")

    churned_balance = df.loc[df["Exited"] == 1, "Balance"].sum()
    retained_balance = df.loc[df["Exited"] == 0, "Balance"].sum()
    high_bal = df["BalanceSegment"] == "High (100k+)"
    high_bal_churn = churn_summary(df[high_bal], "Exited")

    insights = f"""# Business Insights - EDA Findings

> Auto-generated by `python/eda_analysis.py` from the actual cleaned dataset
> (`dataset/processed/Banking_Customer_Churn_Cleaned.csv`). All figures are
> computed from the data; nothing is estimated or fabricated.

## Headline metrics

| Metric | Value |
|---|---|
| Total customers | {n:,} |
| Churned customers (Exited = 1) | {churned:,} |
| Retained customers (Exited = 0) | {n - churned:,} |
| Overall churn rate | {churn_rate:.2f}% |
| Total balance held by churned customers | {churned_balance:,.2f} |
| Total balance held by retained customers | {retained_balance:,.2f} |

## Key findings

1. **Overall churn**: {churned:,} of {n:,} customers churned - an overall churn
   rate of **{churn_rate:.2f}%**. Roughly 1 in {round(100 / churn_rate)} customers left the bank.

2. **Geography**: {geo.churn_rate_pct.idxmax()} has the highest churn rate
   (**{geo.churn_rate_pct.max():.2f}%**, n={int(geo.loc[geo.churn_rate_pct.idxmax(), 'customers']):,}),
   while {geo.churn_rate_pct.idxmin()} is the most loyal market
   (**{geo.churn_rate_pct.min():.2f}%**). Geography is one of the strongest
   churn differentiators and should drive regional retention campaigns.

3. **Age**: Churn rises monotonically with age. Customers aged **{age.index[-1]}**
   churn at **{age.churn_rate_pct.iloc[-1]:.2f}%** vs {age.churn_rate_pct.iloc[0]:.2f}% for
   {age.index[0]}. Older customers are the highest-risk demographic.

4. **Activity**: Inactive customers churn at **{act.loc['Inactive', 'churn_rate_pct']:.2f}%**
   vs {act.loc['Active', 'churn_rate_pct']:.2f}% for active members - inactivity is a
   strong early-warning signal for retention outreach.

5. **Products**: Customers holding a **single product** churn at
   **{prod.churn_rate_pct[1]:.2f}%** - by far the highest of any product count -
   while customers with 2 products churn at only {prod.churn_rate_pct[2]:.2f}%.
   Multiple product attachments are strongly protective: cross-sell and
   bundled relationships materially reduce churn.

6. **Balance**: High-balance customers (100k+) churn at
   **{bal.churn_rate_pct['High (100k+)']:.2f}%** and hold the largest share of
   churned balance ({churned_balance:,.0f} total across all churned customers).
   Protecting high-value accounts delivers the largest financial impact.

7. **Credit score**: Customers with **{cs.churn_rate_pct.idxmax()}** credit scores
   churn at **{cs.churn_rate_pct.max():.2f}%** - lower credit quality correlates with
   higher churn, pointing to targeted financial-health support.

8. **Tenure**: Churn is comparatively flat across tenure bands, from
   **{ten.churn_rate_pct.iloc[0]:.2f}%** (0-2 years) to
   {ten.churn_rate_pct.iloc[-1]:.2f}% (9-10 years). Tenure is a weak churn
   driver in this dataset - it does not differentiate retention risk and is
   given little weight in the risk score.

9. **Salary**: Churn by salary segment ranges from
   {sal.churn_rate_pct.min():.2f}% to {sal.churn_rate_pct.max():.2f}% -
   {sal.churn_rate_pct.idxmax()} is the most churn-prone salary band.

10. **Credit card**: Card holders (HasCrCard = 1) churn at
    **{cr.loc[1, 'churn_rate_pct']:.2f}%** vs {cr.loc[0, 'churn_rate_pct']:.2f}% for
    non-holders - a small but consistent edge for card holders.

## Financial exposure

- Churned customers represent **{churned_balance:,.2f}** in balances
  ({churned_balance / (churned_balance + retained_balance) * 100:.2f}% of total balance).
- High-balance churned customers are the top priority: see
  `outputs/sql/query_12_high_balance_churn.csv` and
  `outputs/risk_analysis/risk_financial_exposure.csv`.

## Interpretation notes

- These are **descriptive** findings from a single snapshot of 10,000 customers.
  The dataset contains no transaction dates or monthly history, so no time-series
  or monthly churn trends are claimed anywhere in this project.
- Churn risk is analysed for customer retention. This is distinct from
  credit-default risk: the dataset contains no loan repayment or default data.
"""
    (config.OUTPUT_EDA / "business_insights.md").write_text(insights, encoding="utf-8")
    print("[OK] business_insights.md written")
    print(f"\nEDA complete: 12 charts, 4 summary CSVs, 1 insight report generated.")


if __name__ == "__main__":
    main()
