"""
generate_dashboard_mockups.py
=============================
Renders design mockups of the three Power BI dashboard pages from the ACTUAL
computed analytics results.

IMPORTANT: these are layout mockups that show exactly what the Power BI
dashboard will display and are built from the real KPI values. They are NOT
Power BI Desktop exports - the real screenshots must be captured from the
built .pbix (see powerbi/build_instructions.md, section 8) and replace
these files.

Generated outputs (screenshots/):
    - executive_overview.png     (dashboard page 1 layout)
    - customer_segmentation.png  (dashboard page 2 layout)
    - risk_analysis.png          (dashboard page 3 layout)

Run:
    python python/generate_dashboard_mockups.py
"""

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402
from config import THEME  # noqa: E402

NAVY = THEME["navy"]
BLUE = THEME["blue"]
TEAL = THEME["teal"]
RED = THEME["red"]
GREEN = THEME["green"]
AMBER = THEME["amber"]


def add_title(fig, text):
    fig.suptitle(text, fontsize=18, fontweight="bold", color=NAVY, y=0.97)


def add_kpi_card(fig, x, y, w, h, label, value, fmt, color):
    card = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.02",
                          linewidth=1.5, edgecolor=color,
                          facecolor="#F4F7FB", transform=fig.transFigure)
    fig.add_artist(card)
    fig.text(x + w / 2, y + h * 0.68, label, ha="center", fontsize=10,
             color=THEME["gray"])
    fig.text(x + w / 2, y + h * 0.30, value.format(**fmt), ha="center",
             fontsize=15, fontweight="bold", color=color)


def style_ax(ax, title, ylabel=None):
    ax.set_title(title, fontsize=11, fontweight="bold", color=NAVY, pad=8)
    ax.set_facecolor("#FFFFFF")
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=9, color=NAVY)
    ax.tick_params(labelsize=8, colors=NAVY)
    for spine in ax.spines.values():
        spine.set_color(THEME["gray_light"])


def mockup_page1(df):
    fig = plt.figure(figsize=(13.3, 7.5), dpi=110)
    fig.patch.set_facecolor("white")
    add_title(fig, "Page 1  |  Executive Overview - Banking Customer Churn")

    n = len(df)
    churned = int(df["Exited"].sum())
    churn_rate = churned / n * 100
    total_bal = df["Balance"].sum()
    active = int((df["CustomerStatus"] == "Active").sum())
    inactive = n - active

    # KPI cards
    cards = [
        ("Total Customers", n, {"v": f"{n:,}"}, NAVY),
        ("Churned Customers", churned, {"v": f"{churned:,}"}, RED),
        ("Retained Customers", n - churned, {"v": f"{n - churned:,}"}, GREEN),
        ("Churn Percentage", churn_rate, {"v": f"{churn_rate:.1f}%"}, RED),
        ("Retention Percentage", 100 - churn_rate, {"v": f"{100 - churn_rate:.1f}%"}, GREEN),
        ("Total Customer Balance", total_bal, {"v": f"{total_bal:,.0f}"}, NAVY),
    ]
    w, h, gap = 0.135, 0.10, 0.012
    x0 = 0.035
    for i, (label, _, fmt, color) in enumerate(cards):
        add_kpi_card(fig, x0 + i * (w + gap), 0.85, w, h, label,
                     "{v}", fmt, color)

    # Donut: churn distribution
    ax1 = fig.add_axes([0.04, 0.42, 0.20, 0.36])
    wedges, _ = ax1.pie(
        [churned, n - churned], colors=[RED, GREEN],
        startangle=90, counterclock=False,
        wedgeprops=dict(width=0.42, edgecolor="white"))
    ax1.text(0, 0.1, f"{churn_rate:.1f}%", ha="center", fontsize=15,
             fontweight="bold", color=RED)
    ax1.text(0, -0.18, "churn", ha="center", fontsize=9, color=THEME["gray"])
    style_ax(ax1, "Churn Distribution")
    ax1.legend(wedges, [f"Churned ({churned:,})", f"Retained ({n - churned:,})"],
               loc="lower center", fontsize=8, frameon=False,
               bbox_to_anchor=(0.5, -0.18))

    # Churn by geography
    ax2 = fig.add_axes([0.29, 0.42, 0.24, 0.36])
    geo = (df.groupby("Geography")["Exited"]
           .agg(["count", "sum"]).reset_index())
    geo["rate"] = geo["sum"] / geo["count"] * 100
    bars = ax2.bar(geo["Geography"], geo["rate"],
                   color=[RED if r >= churn_rate else BLUE for r in geo["rate"]],
                   width=0.55, edgecolor="white")
    for b, r, c in zip(bars, geo["rate"], geo["count"]):
        ax2.text(b.get_x() + b.get_width() / 2, r + 0.6,
                 f"{r:.1f}%\n(n={c:,})", ha="center", fontsize=8, color=NAVY)
    ax2.set_ylim(0, geo["rate"].max() * 1.28)
    style_ax(ax2, "Churn by Geography", "Churn rate (%)")

    # Churn by gender
    ax3 = fig.add_axes([0.58, 0.42, 0.20, 0.36])
    gen = df.groupby("Gender")["Exited"].agg(["count", "sum"]).reset_index()
    x = range(len(gen))
    ax3.bar([i - 0.19 for i in x], gen["sum"], width=0.36, color=RED,
            edgecolor="white", label="Churned")
    ax3.bar([i + 0.19 for i in x], gen["count"] - gen["sum"], width=0.36,
            color=GREEN, edgecolor="white", label="Retained")
    ax3.set_xticks(list(x))
    ax3.set_xticklabels(gen["Gender"])
    for i, row in gen.iterrows():
        ax3.text(i - 0.19, row["sum"] + 40, f"{int(row['sum']):,}",
                 ha="center", fontsize=8, color=NAVY)
        ax3.text(i + 0.19, row["count"] - row["sum"] + 40,
                 f"{int(row['count'] - row['sum']):,}", ha="center",
                 fontsize=8, color=NAVY)
    ax3.set_ylim(0, gen["count"].max() * 1.25)
    style_ax(ax3, "Churn by Gender", "Customers")
    ax3.legend(fontsize=8, frameon=False)

    # Activity distribution
    ax4 = fig.add_axes([0.83, 0.42, 0.125, 0.36])
    act = df.groupby("CustomerStatus")["Exited"].agg(["count", "sum"]).reset_index()
    ax4.bar(act["CustomerStatus"], act["count"],
            color=[GREEN if s == "Active" else RED for s in act["CustomerStatus"]],
            width=0.5, edgecolor="white")
    for _, row in act.iterrows():
        ax4.text(row.name if hasattr(row, "name") else 0, row["count"] + 80,
                 f"{int(row['count']):,}", ha="center", fontsize=8, color=NAVY)
    ax4.set_ylim(0, act["count"].max() * 1.25)
    style_ax(ax4, "Customer\nActivity", "Customers")

    # Churned vs retained comparison (bottom strip)
    ax5 = fig.add_axes([0.04, 0.06, 0.915, 0.28])
    comp = df.groupby("Geography")["Exited"].agg(["count", "sum"]).reset_index()
    x = range(len(comp))
    ax5.bar([i - 0.19 for i in x], comp["sum"], width=0.36, color=RED,
            edgecolor="white", label="Churned")
    ax5.bar([i + 0.19 for i in x], comp["count"] - comp["sum"], width=0.36,
            color=GREEN, edgecolor="white", label="Retained")
    ax5.set_xticks(list(x))
    ax5.set_xticklabels(comp["Geography"])
    for i, row in comp.iterrows():
        ax5.text(i - 0.19, row["sum"] + 40, f"{int(row['sum']):,}",
                 ha="center", fontsize=8, color=NAVY)
        ax5.text(i + 0.19, row["count"] - row["sum"] + 40,
                 f"{int(row['count'] - row['sum']):,}", ha="center",
                 fontsize=8, color=NAVY)
    ax5.set_ylim(0, comp["count"].max() * 1.2)
    style_ax(ax5, "Churned vs Retained Comparison", "Customers")
    ax5.legend(fontsize=9, frameon=False, loc="upper right")

    fig.text(0.5, 0.015,
             "DESIGN MOCKUP generated from actual project data - not a Power BI "
             "export. Build the .pbix per powerbi/build_instructions.md, then "
             "replace this image with a real screenshot.",
             ha="center", fontsize=7.5, color=THEME["gray"], style="italic")
    fig.savefig(config.PROJECT_ROOT / "screenshots" / "executive_overview.png",
                dpi=110, facecolor="white")
    plt.close(fig)
    print("[OK] screenshots/executive_overview.png")


def mockup_page2(df):
    fig = plt.figure(figsize=(13.3, 7.5), dpi=110)
    fig.patch.set_facecolor("white")
    add_title(fig, "Page 2  |  Customer Segmentation - Churn by Customer Group")

    panels = [
        ("AgeGroup", ["18-29", "30-39", "40-49", "50-59", "60+"], "Churn Rate by Age Group"),
        ("TenureGroup", ["0-2 yrs", "3-5 yrs", "6-8 yrs", "9-10 yrs"], "Churn Rate by Tenure Group"),
        ("BalanceSegment", ["Zero Balance", "Low (0-50k)", "Medium (50k-100k)", "High (100k+)"], "Churn Rate by Balance Segment"),
        ("CreditScoreCategory", ["Poor (<550)", "Fair (550-650)", "Good (650-750)", "Excellent (750+)"], "Churn Rate by Credit Score Category"),
        ("NumOfProducts", [1, 2, 3, 4], "Churn Rate by Number of Products"),
        ("EstimatedSalarySegment", ["Low (<30k)", "Medium (30k-60k)", "High (60k-100k)", "Premium (100k+)"], "Churn Rate by Salary Segment"),
    ]
    positions = [
        (0.05, 0.58), (0.355, 0.58), (0.66, 0.58),
        (0.05, 0.09), (0.355, 0.09), (0.66, 0.09),
    ]
    overall = df["Exited"].mean() * 100
    for (col, order, title), (x, y) in zip(panels, positions):
        ax = fig.add_axes([x, y, 0.26, 0.36])
        s = (df.groupby(col)["Exited"]
             .agg(["count", "sum"]).reset_index()
             .set_index(col).loc[order].reset_index())
        rates = s["sum"] / s["count"] * 100
        bars = ax.barh(s[col].astype(str), rates,
                       color=[RED if r >= overall else BLUE for r in rates],
                       height=0.6, edgecolor="white")
        for b, r, c in zip(bars, rates, s["count"]):
            ax.text(r + 0.3, b.get_y() + b.get_height() / 2,
                    f"{r:.1f}% (n={c:,})", va="center", fontsize=7.5, color=NAVY)
        ax.set_xlim(0, rates.max() * 1.45)
        ax.axvline(overall, color=THEME["gray"], linestyle="--", linewidth=1)
        ax.set_title(title, fontsize=10, fontweight="bold", color=NAVY, pad=6)
        ax.tick_params(labelsize=8, colors=NAVY)
        ax.set_facecolor("white")
        for spine in ax.spines.values():
            spine.set_color(THEME["gray_light"])

    fig.text(0.5, 0.015,
             "DESIGN MOCKUP generated from actual project data - not a Power BI "
             "export. Dashed line = overall churn rate.",
             ha="center", fontsize=7.5, color=THEME["gray"], style="italic")
    fig.savefig(config.PROJECT_ROOT / "screenshots" / "customer_segmentation.png",
                dpi=110, facecolor="white")
    plt.close(fig)
    print("[OK] screenshots/customer_segmentation.png")


def mockup_page3(df):
    fig = plt.figure(figsize=(13.3, 7.5), dpi=110)
    fig.patch.set_facecolor("white")
    add_title(fig, "Page 3  |  Customer Risk Analytics - Retention Prioritisation")

    hr = int((df["RiskCategory"] == "High Risk").sum())
    mr = int((df["RiskCategory"] == "Medium Risk").sum())
    lr = int((df["RiskCategory"] == "Low Risk").sum())
    churned_bal = df.loc[df["Exited"] == 1, "Balance"].sum()
    avg_score = df["CustomerRiskScore"].mean()

    cards = [
        ("High-Risk Customers", hr, {"v": f"{hr:,}"}, RED),
        ("Medium-Risk Customers", mr, {"v": f"{mr:,}"}, AMBER),
        ("Low-Risk Customers", lr, {"v": f"{lr:,}"}, GREEN),
        ("High-Risk Customer %", hr / len(df) * 100, {"v": f"{hr / len(df) * 100:.1f}%"}, RED),
        ("Financial Exposure (Churned)", churned_bal, {"v": f"{churned_bal:,.0f}"}, NAVY),
        ("Average Risk Score", avg_score, {"v": f"{avg_score:.1f}"}, NAVY),
    ]
    w, h, gap = 0.135, 0.10, 0.012
    x0 = 0.035
    for i, (label, _, fmt, color) in enumerate(cards):
        add_kpi_card(fig, x0 + i * (w + gap), 0.85, w, h, label,
                     "{v}", fmt, color)

    # Risk distribution donut
    ax1 = fig.add_axes([0.04, 0.42, 0.20, 0.36])
    vals = [hr, mr, lr]
    wedges, _ = ax1.pie(vals, colors=[RED, AMBER, GREEN], startangle=90,
                        counterclock=False,
                        wedgeprops=dict(width=0.42, edgecolor="white"))
    ax1.text(0, 0.1, f"{len(df):,}", ha="center", fontsize=14,
             fontweight="bold", color=NAVY)
    ax1.text(0, -0.18, "customers", ha="center", fontsize=8, color=THEME["gray"])
    style_ax(ax1, "Risk Category Distribution")
    ax1.legend(wedges, [f"High ({hr:,})", f"Medium ({mr:,})", f"Low ({lr:,})"],
               loc="lower center", fontsize=8, frameon=False,
               bbox_to_anchor=(0.5, -0.18))

    # Risk by geography
    ax2 = fig.add_axes([0.29, 0.42, 0.24, 0.36])
    piv = (df.groupby(["Geography", "RiskCategory"]).size()
           .unstack(fill_value=0).reindex(columns=["High Risk", "Medium Risk", "Low Risk"]))
    ax2.bar(piv.index, piv["High Risk"], color=RED, label="High", width=0.55,
            edgecolor="white")
    ax2.bar(piv.index, piv["Medium Risk"], bottom=piv["High Risk"], color=AMBER,
            label="Medium", width=0.55, edgecolor="white")
    ax2.bar(piv.index, piv["Low Risk"], bottom=piv["High Risk"] + piv["Medium Risk"],
            color=GREEN, label="Low", width=0.55, edgecolor="white")
    for g in piv.index:
        tot = piv.loc[g].sum()
        ax2.text(g, tot + 40, f"{tot:,}", ha="center", fontsize=8, color=NAVY)
    ax2.set_ylim(0, piv.sum(axis=1).max() * 1.15)
    style_ax(ax2, "Risk by Geography", "Customers")
    ax2.legend(fontsize=8, frameon=False)

    # Risk by age group
    ax3 = fig.add_axes([0.58, 0.42, 0.20, 0.36])
    piv_age = (df.groupby(["AgeGroup", "RiskCategory"]).size()
               .unstack(fill_value=0)
               .reindex(["18-29", "30-39", "40-49", "50-59", "60+"])
               .reindex(columns=["High Risk", "Medium Risk", "Low Risk"]))
    ax3.bar(piv_age.index, piv_age["High Risk"], color=RED, label="High",
            width=0.6, edgecolor="white")
    ax3.bar(piv_age.index, piv_age["Medium Risk"], bottom=piv_age["High Risk"],
            color=AMBER, label="Medium", width=0.6, edgecolor="white")
    ax3.bar(piv_age.index, piv_age["Low Risk"],
            bottom=piv_age["High Risk"] + piv_age["Medium Risk"],
            color=GREEN, label="Low", width=0.6, edgecolor="white")
    style_ax(ax3, "Risk by Age Group", "Customers")
    ax3.legend(fontsize=8, frameon=False)

    # Risk vs actual churn
    ax4 = fig.add_axes([0.83, 0.42, 0.125, 0.36])
    comp = df.groupby("RiskCategory")["Exited"].agg(["count", "mean"]).reset_index()
    comp = comp.set_index("RiskCategory").loc[["High Risk", "Medium Risk", "Low Risk"]]
    x = range(3)
    ax4.bar([i - 0.19 for i in x], comp["mean"] * 100, width=0.36, color=RED,
            edgecolor="white", label="Actual churn %")
    ax4.bar([i + 0.19 for i in x], df.groupby("RiskCategory")["ChurnProbability"]
            .mean().reindex(["High Risk", "Medium Risk", "Low Risk"]) * 100,
            width=0.36, color=TEAL, edgecolor="white", label="ML probability %")
    for idx, (_, row) in enumerate(comp.iterrows()):
        ax4.text(idx - 0.19, row["mean"] * 100 + 0.7, f"{row['mean'] * 100:.0f}%",
                 ha="center", fontsize=7.5, color=NAVY)
    ax4.set_xticks(list(x))
    ax4.set_xticklabels(["High", "Medium", "Low"], fontsize=8)
    ax4.set_ylim(0, 55)
    style_ax(ax4, "Risk vs\nActual Churn", "%")
    ax4.legend(fontsize=7, frameon=False, loc="upper right")

    # Detail table (top-right rows of a table mock)
    ax5 = fig.add_axes([0.04, 0.05, 0.915, 0.28])
    ax5.axis("off")
    detail = df.sort_values("CustomerRiskScore", ascending=False).head(8)
    cols = ["CustomerId", "Geography", "Age", "CreditScore", "Balance",
            "NumOfProducts", "CustomerStatus", "Exited",
            "CustomerRiskScore", "RiskCategory"]
    headers = ["Customer ID", "Geography", "Age", "Credit Score", "Balance",
               "Products", "Status", "Exited", "Risk Score", "Risk Category"]
    table = ax5.table(
        cellText=[[int(r[c]) if c in ("CustomerId", "Age", "CreditScore",
                                       "NumOfProducts", "Exited")
                   else (f"{r[c]:,.0f}" if c == "Balance"
                         else str(r[c])) for c in cols]
                  for _, r in detail.iterrows()],
        colLabels=headers, loc="upper center", cellLoc="center",
        colWidths=[0.11, 0.10, 0.06, 0.11, 0.12, 0.08, 0.10, 0.07, 0.10, 0.12])
    table.auto_set_font_size(False)
    table.set_fontsize(7.5)
    table.scale(1, 1.5)
    for j in range(len(headers)):
        table[0, j].set_facecolor(NAVY)
        table[0, j].set_text_props(color="white", fontweight="bold")
    style_ax(ax5, "High-Risk Customer Detail (top 8 by risk score) - drill-through table",
             ylabel="")

    fig.text(0.5, 0.012,
             "DESIGN MOCKUP generated from actual project data - not a Power BI "
             "export. Detail table shows 8 sample rows; the real Power BI table "
             "lists all customers with drill-through.",
             ha="center", fontsize=7.5, color=THEME["gray"], style="italic")
    fig.savefig(config.PROJECT_ROOT / "screenshots" / "risk_analysis.png",
                dpi=110, facecolor="white")
    plt.close(fig)
    print("[OK] screenshots/risk_analysis.png")


def main() -> None:
    config.ensure_output_dirs()
    (config.PROJECT_ROOT / "screenshots").mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(config.OUTPUT_RISK / "customer_risk_scores.csv")
    proba = pd.read_csv(config.OUTPUT_RISK / "customer_churn_probability.csv")
    df = df.merge(proba, on="CustomerId", how="left")

    mockup_page1(df)
    mockup_page2(df)
    mockup_page3(df)
    print("Dashboard mockups generated in screenshots/.")


if __name__ == "__main__":
    main()
