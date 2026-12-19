"""
visualizations.py
-----------------
Generates publication-ready Matplotlib/Seaborn charts and a Folium factory map
saved to outputs/charts/.
"""

from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import seaborn as sns
import pandas as pd
import folium

from profitability_analysis import (
    FACTORIES,
    compute_product_kpis,
    compute_division_kpis,
    compute_pareto,
    compute_geo_kpis,
    compute_monthly_trends,
)

# Consistent corporate blue/purple theme
BLUE = "#2563EB"
PURPLE = "#7C3AED"
TEAL = "#0D9488"
AMBER = "#D97706"
RED = "#DC2626"
SLATE = "#475569"

sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams["figure.facecolor"] = "white"
plt.rcParams["axes.facecolor"] = "white"


def plot_distributions(df: pd.DataFrame, out_dir: Path) -> None:
    """Plot Sales, Gross Profit, and Cost distributions."""
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))
    specs = [
        ("Sales", BLUE, "Transaction Sales ($)"),
        ("Gross Profit", PURPLE, "Transaction Gross Profit ($)"),
        ("Cost", SLATE, "Transaction Cost ($)"),
    ]
    for ax, (col, color, xlabel) in zip(axes, specs):
        sns.histplot(df[col], bins=35, kde=True, color=color, ax=ax, alpha=0.75)
        ax.axvline(df[col].median(), color=RED, linestyle="--", linewidth=1.4, label=f"Median: ${df[col].median():.2f}")
        ax.set_title(f"{col} Distribution", fontsize=12, fontweight="bold")
        ax.set_xlabel(xlabel)
        ax.set_ylabel("Order Line Count")
        ax.legend()

    plt.suptitle("Nassau Candy Distributor: Sales, Profit & Cost Distributions", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(out_dir / "01_distributions_sales_profit_cost.png", dpi=180, bbox_inches="tight")
    plt.close()


def plot_product_sales_profit(prod_df: pd.DataFrame, out_dir: Path) -> None:
    """Plot product-wise Sales and Gross Profit side-by-side."""
    df_sorted = prod_df.sort_values("Total_Sales", ascending=True)
    fig, axes = plt.subplots(1, 2, figsize=(16, 7), sharey=True)

    axes[0].barh(df_sorted["Product Name"], df_sorted["Total_Sales"], color=BLUE)
    axes[0].set_title("Product-Wise Total Sales ($)", fontsize=12, fontweight="bold")
    axes[0].set_xlabel("Total Sales ($)")
    axes[0].xaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))

    axes[1].barh(df_sorted["Product Name"], df_sorted["Total_Profit"], color=PURPLE)
    axes[1].set_title("Product-Wise Total Gross Profit ($)", fontsize=12, fontweight="bold")
    axes[1].set_xlabel("Total Gross Profit ($)")
    axes[1].xaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))

    plt.suptitle("Product-Wise Revenue & Gross Profit Performance", fontsize=14, fontweight="bold", y=1.01)
    plt.tight_layout()
    plt.savefig(out_dir / "02_product_sales_and_profit.png", dpi=180, bbox_inches="tight")
    plt.close()


def plot_division_performance(div_df: pd.DataFrame, out_dir: Path) -> None:
    """Plot division-wise Sales, Cost, Profit, and Weighted Gross Margin."""
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))

    melted = div_df.melt(
        id_vars="Division",
        value_vars=["Total_Sales", "Total_Cost", "Total_Profit"],
        var_name="Metric",
        value_name="Amount",
    )
    metric_map = {
        "Total_Sales": "Revenue",
        "Total_Cost": "Cost",
        "Total_Profit": "Gross Profit",
    }
    melted["Metric"] = melted["Metric"].map(metric_map)

    sns.barplot(
        data=melted,
        x="Division",
        y="Amount",
        hue="Metric",
        palette=[BLUE, SLATE, PURPLE],
        ax=axes[0],
    )
    axes[0].set_title("Division Revenue, Cost & Gross Profit", fontsize=12, fontweight="bold")
    axes[0].set_ylabel("Amount ($)")
    axes[0].yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))

    sns.barplot(
        data=div_df,
        x="Division",
        y="Weighted_Margin_Pct",
        hue="Division",
        palette=[BLUE, PURPLE, TEAL],
        legend=False,
        ax=axes[1],
    )
    axes[1].set_title("Division Weighted Gross Margin (%)", fontsize=12, fontweight="bold")
    axes[1].set_ylabel("Weighted Gross Margin (%)")
    axes[1].set_ylim(0, 85)
    for bar in axes[1].patches:
        h = bar.get_height()
        axes[1].annotate(
            f"{h:.1f}%",
            (bar.get_x() + bar.get_width() / 2, h),
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
        )

    plt.suptitle("Division-Level Financial Performance", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(out_dir / "03_division_performance.png", dpi=180, bbox_inches="tight")
    plt.close()


def plot_monthly_trends(monthly_df: pd.DataFrame, out_dir: Path) -> None:
    """Plot monthly Sales and Gross Profit trends."""
    fig, ax1 = plt.subplots(figsize=(14, 5.5))

    ax1.plot(monthly_df["Order_YearMonth"], monthly_df["Total_Sales"], marker="o", color=BLUE, linewidth=2.2, label="Total Sales ($)")
    ax1.plot(monthly_df["Order_YearMonth"], monthly_df["Total_Profit"], marker="s", color=PURPLE, linewidth=2.2, label="Total Gross Profit ($)")
    ax1.set_title("Monthly Sales & Gross Profit Trends (2024–2025)", fontsize=14, fontweight="bold")
    ax1.set_xlabel("Order Month")
    ax1.set_ylabel("Amount ($)")
    ax1.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax1.tick_params(axis="x", rotation=45)
    ax1.legend(loc="upper left")

    plt.tight_layout()
    plt.savefig(out_dir / "04_monthly_sales_profit_trends.png", dpi=180, bbox_inches="tight")
    plt.close()


def plot_geo_performance(reg_df: pd.DataFrame, state_df: pd.DataFrame, out_dir: Path) -> None:
    """Plot Regional performance and Top 10 States by Gross Profit."""
    fig, axes = plt.subplots(1, 2, figsize=(16, 6))

    reg_melted = reg_df.melt(
        id_vars="Region",
        value_vars=["Total_Sales", "Total_Profit"],
        var_name="Metric",
        value_name="Amount",
    )
    reg_melted["Metric"] = reg_melted["Metric"].map({"Total_Sales": "Revenue", "Total_Profit": "Gross Profit"})
    sns.barplot(data=reg_melted, x="Region", y="Amount", hue="Metric", palette=[BLUE, PURPLE], ax=axes[0])
    axes[0].set_title("Regional Revenue & Gross Profit", fontsize=12, fontweight="bold")
    axes[0].yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))

    top10 = state_df.head(10).sort_values("Total_Profit", ascending=True)
    axes[1].barh(top10["State/Province"], top10["Total_Profit"], color=PURPLE)
    axes[1].set_title("Top 10 States/Provinces by Gross Profit", fontsize=12, fontweight="bold")
    axes[1].set_xlabel("Total Gross Profit ($)")
    axes[1].xaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))

    plt.suptitle("Geographic Revenue & Profit Concentration", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(out_dir / "05_regional_and_top_states.png", dpi=180, bbox_inches="tight")
    plt.close()


def plot_cost_diagnostics(prod_df: pd.DataFrame, out_dir: Path) -> None:
    """Plot Cost vs Sales scatter and Product Weighted Margin by recommendation flag."""
    fig, axes = plt.subplots(1, 2, figsize=(16, 6.5))

    flag_palette = {
        "Healthy Product": TEAL,
        "Repricing Review": BLUE,
        "Cost Optimization": AMBER,
        "Discontinuation Review": RED,
    }

    sns.scatterplot(
        data=prod_df,
        x="Total_Cost",
        y="Total_Sales",
        hue="Recommendation_Flag",
        size="Total_Profit",
        sizes=(80, 500),
        palette=flag_palette,
        ax=axes[0],
    )
    axes[0].set_title("Product Cost vs. Sales (Sized by Gross Profit)", fontsize=12, fontweight="bold")
    axes[0].set_xlabel("Total Cost ($)")
    axes[0].set_ylabel("Total Sales ($)")
    axes[0].xaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    axes[0].yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))

    df_m = prod_df.sort_values("Weighted_Margin_Pct", ascending=True)
    colors = [flag_palette[f] for f in df_m["Recommendation_Flag"]]
    axes[1].barh(df_m["Product Name"], df_m["Weighted_Margin_Pct"], color=colors)
    axes[1].axvline(65.91, color=SLATE, linestyle="--", linewidth=1.3, label="Portfolio Avg (65.91%)")
    axes[1].set_title("Product Weighted Gross Margin (%) & Risk Flag", fontsize=12, fontweight="bold")
    axes[1].set_xlabel("Weighted Gross Margin (%)")
    axes[1].legend()

    plt.suptitle("Cost Structure & Margin Risk Diagnostics", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(out_dir / "06_cost_vs_sales_and_margin_risk.png", dpi=180, bbox_inches="tight")
    plt.close()


def plot_pareto_charts(rev_pareto: pd.DataFrame, prof_pareto: pd.DataFrame, out_dir: Path) -> None:
    """Plot Revenue and Profit Pareto charts with 80% cumulative line."""
    fig, axes = plt.subplots(1, 2, figsize=(16, 6))

    for ax, df_p, col, title, bar_color in [
        (axes[0], rev_pareto, "Total_Sales", "Revenue Pareto (80/20 Analysis)", BLUE),
        (axes[1], prof_pareto, "Total_Profit", "Gross Profit Pareto (80/20 Analysis)", PURPLE),
    ]:
        ax.bar(df_p["Product Name"], df_p[col], color=bar_color, alpha=0.85)
        ax.set_title(title, fontsize=12, fontweight="bold")
        ax.set_ylabel(f"{col.replace('_', ' ')} ($)")
        ax.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
        ax.tick_params(axis="x", rotation=75)

        ax2 = ax.twinx()
        ax2.plot(df_p["Product Name"], df_p["Cumulative_Pct"], color=RED, marker="o", linewidth=2, label="Cumulative %")
        ax2.axhline(80, color=AMBER, linestyle="--", linewidth=1.4, label="80% Threshold")
        ax2.set_ylabel("Cumulative Share (%)")
        ax2.set_ylim(0, 108)
        ax2.legend(loc="center right")

    plt.suptitle("Product Portfolio Pareto Concentration (80/20 Rule)", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(out_dir / "07_pareto_revenue_and_profit.png", dpi=180, bbox_inches="tight")
    plt.close()


def generate_factory_map(out_dir: Path) -> None:
    """Create an interactive Folium map of the 5 Nassau Candy Distributor factories."""
    center_lat = FACTORIES["Latitude"].mean()
    center_lon = FACTORIES["Longitude"].mean()
    fmap = folium.Map(location=[center_lat, center_lon], zoom_start=4, tiles="CartoDB positron")

    for _, row in FACTORIES.iterrows():
        folium.Marker(
            location=[row["Latitude"], row["Longitude"]],
            popup=f"<b>{row['Factory']}</b><br>Lat: {row['Latitude']:.4f}, Lon: {row['Longitude']:.4f}",
            tooltip=row["Factory"],
            icon=folium.Icon(color="blue", icon="industry", prefix="fa"),
        ).add_to(fmap)

    fmap.save(str(out_dir / "factory_locations_map.html"))


def generate_all_visualizations(clean_csv: Path, out_dir: Path) -> None:
    """Run all chart generators and save outputs to out_dir."""
    out_dir.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(clean_csv, parse_dates=["Order Date", "Ship Date"])

    prod_df = compute_product_kpis(df)
    div_df = compute_division_kpis(df)
    monthly_df = compute_monthly_trends(df)
    reg_df = compute_geo_kpis(df, "Region")
    state_df = compute_geo_kpis(df, "State/Province")
    rev_pareto = compute_pareto(prod_df, "Total_Sales")
    prof_pareto = compute_pareto(prod_df, "Total_Profit")

    plot_distributions(df, out_dir)
    plot_product_sales_profit(prod_df, out_dir)
    plot_division_performance(div_df, out_dir)
    plot_monthly_trends(monthly_df, out_dir)
    plot_geo_performance(reg_df, state_df, out_dir)
    plot_cost_diagnostics(prod_df, out_dir)
    plot_pareto_charts(rev_pareto, prof_pareto, out_dir)
    generate_factory_map(out_dir)

    print(f"Successfully generated all 7 charts + factory map in: {out_dir}")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    generate_all_visualizations(
        root / "dataset" / "cleaned_dataset.csv",
        root / "outputs" / "charts",
    )
