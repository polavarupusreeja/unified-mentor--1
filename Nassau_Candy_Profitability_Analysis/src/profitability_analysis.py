"""
profitability_analysis.py
-------------------------
Computes all KPIs, product profitability rankings, division comparisons,
Pareto (80/20) concentration, regional/state breakdowns, and cost-margin
diagnostic flags for the Nassau Candy Distributor dataset.

All aggregated margins use weighted calculation:
    Weighted Gross Margin (%) = (Sum of Gross Profit / Sum of Sales) * 100
This is explicitly distinguished from simple average row-level margin.
"""

from pathlib import Path
from typing import Dict, Any
import numpy as np
import pandas as pd


FACTORIES = pd.DataFrame(
    [
        {"Factory": "Lot's O' Nuts", "Latitude": 32.881893, "Longitude": -111.768036},
        {"Factory": "Wicked Choccy's", "Latitude": 32.076176, "Longitude": -81.088371},
        {"Factory": "Sugar Shack", "Latitude": 48.119140, "Longitude": -96.181150},
        {"Factory": "Secret Factory", "Latitude": 41.446333, "Longitude": -90.565487},
        {"Factory": "The Other Factory", "Latitude": 35.117500, "Longitude": -89.971107},
    ]
)


def safe_div(numerator: float, denominator: float) -> float:
    """Safely divide two numbers, returning 0.0 when denominator is 0 or NaN."""
    if denominator is None or pd.isna(denominator) or denominator == 0:
        return 0.0
    return float(numerator / denominator)


def compute_overall_kpis(df: pd.DataFrame) -> Dict[str, Any]:
    """Compute portfolio-level KPIs from the cleaned transaction DataFrame."""
    total_revenue = float(df["Sales"].sum())
    total_cost = float(df["Cost"].sum())
    total_profit = float(df["Gross Profit"].sum())
    total_units = int(df["Units"].sum())
    total_orders = int(df["Order ID"].nunique())
    total_rows = int(len(df))

    weighted_margin = safe_div(total_profit, total_revenue) * 100.0
    avg_row_margin = float(df["Row_Gross_Margin_Pct"].mean()) if total_rows > 0 else 0.0
    profit_per_unit = safe_div(total_profit, total_units)

    # Monthly margin volatility = std dev of monthly weighted gross margin (%)
    monthly = (
        df.groupby("Order_YearMonth", as_index=False)
        .agg(Sales=("Sales", "sum"), Profit=("Gross Profit", "sum"))
    )
    monthly["Weighted_Margin_Pct"] = np.where(
        monthly["Sales"] > 0, (monthly["Profit"] / monthly["Sales"]) * 100.0, 0.0
    )
    margin_volatility = float(monthly["Weighted_Margin_Pct"].std(ddof=1)) if len(monthly) > 1 else 0.0

    return {
        "Total_Revenue": total_revenue,
        "Total_Cost": total_cost,
        "Total_Gross_Profit": total_profit,
        "Total_Units": total_units,
        "Total_Orders": total_orders,
        "Total_Line_Items": total_rows,
        "Weighted_Gross_Margin_Pct": weighted_margin,
        "Avg_Row_Gross_Margin_Pct": avg_row_margin,
        "Profit_per_Unit": profit_per_unit,
        "Monthly_Margin_Volatility_Pct": margin_volatility,
    }


def compute_product_kpis(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate transactions to the product level and compute KPIs,
    quadrant classifications, and diagnostic recommendation flags.
    """
    total_sales = float(df["Sales"].sum())
    total_profit = float(df["Gross Profit"].sum())
    portfolio_margin = safe_div(total_profit, total_sales) * 100.0

    prod = (
        df.groupby(["Product ID", "Product Name", "Division"], as_index=False)
        .agg(
            Total_Sales=("Sales", "sum"),
            Total_Cost=("Cost", "sum"),
            Total_Profit=("Gross Profit", "sum"),
            Total_Units=("Units", "sum"),
            Order_Lines=("Row ID", "count"),
            Avg_Row_Margin_Pct=("Row_Gross_Margin_Pct", "mean"),
        )
    )

    prod["Weighted_Margin_Pct"] = np.where(
        prod["Total_Sales"] > 0, (prod["Total_Profit"] / prod["Total_Sales"]) * 100.0, 0.0
    )
    prod["Cost_Ratio_Pct"] = np.where(
        prod["Total_Sales"] > 0, (prod["Total_Cost"] / prod["Total_Sales"]) * 100.0, 0.0
    )
    prod["Profit_per_Unit"] = np.where(
        prod["Total_Units"] > 0, prod["Total_Profit"] / prod["Total_Units"], 0.0
    )
    prod["Revenue_Contribution_Pct"] = (
        (prod["Total_Sales"] / total_sales) * 100.0 if total_sales > 0 else 0.0
    )
    prod["Profit_Contribution_Pct"] = (
        (prod["Total_Profit"] / total_profit) * 100.0 if total_profit > 0 else 0.0
    )

    # Monthly margin volatility per product
    prod_monthly = (
        df.groupby(["Product ID", "Order_YearMonth"], as_index=False)
        .agg(Sales=("Sales", "sum"), Profit=("Gross Profit", "sum"))
    )
    prod_monthly["Monthly_Margin"] = np.where(
        prod_monthly["Sales"] > 0,
        (prod_monthly["Profit"] / prod_monthly["Sales"]) * 100.0,
        0.0,
    )
    vol = (
        prod_monthly.groupby("Product ID")["Monthly_Margin"]
        .std(ddof=1)
        .fillna(0.0)
        .reset_index()
        .rename(columns={"Monthly_Margin": "Margin_Volatility_Pct"})
    )
    prod = prod.merge(vol, on="Product ID", how="left")

    # Quadrant classification using median Sales & median Weighted Margin
    median_sales = float(prod["Total_Sales"].median())
    median_margin = float(prod["Weighted_Margin_Pct"].median())

    def classify_quadrant(row: pd.Series) -> str:
        high_sales = row["Total_Sales"] >= median_sales
        high_margin = row["Weighted_Margin_Pct"] >= median_margin
        if high_sales and high_margin:
            return "High Sales / High Margin"
        if high_sales and not high_margin:
            return "High Sales / Low Margin"
        if not high_sales and high_margin:
            return "Low Sales / High Margin"
        return "Low Sales / Low Margin"

    prod["Quadrant"] = prod.apply(classify_quadrant, axis=1)

    # Documented recommendation flags based on actual portfolio thresholds:
    # 1. Discontinuation Review: Margin < 25% OR (Margin < 50% and Sales < $100)
    # 2. Cost Optimization: Cost Ratio >= 45% (Margin <= 55%)
    # 3. Repricing Review: High Sales (>= median) with Margin < portfolio weighted margin
    # 4. Healthy Product: Meets or exceeds margin and cost benchmarks
    def assign_flag(row: pd.Series) -> str:
        margin = row["Weighted_Margin_Pct"]
        cost_ratio = row["Cost_Ratio_Pct"]
        sales = row["Total_Sales"]
        if margin < 25.0 or (margin < 50.0 and sales < 100.0):
            return "Discontinuation Review"
        if cost_ratio >= 45.0:
            return "Cost Optimization"
        if sales >= median_sales and margin < portfolio_margin:
            return "Repricing Review"
        return "Healthy Product"

    prod["Recommendation_Flag"] = prod.apply(assign_flag, axis=1)

    prod = prod.sort_values("Total_Profit", ascending=False).reset_index(drop=True)
    prod["Profit_Rank"] = prod.index + 1
    return prod


def compute_division_kpis(df: pd.DataFrame) -> pd.DataFrame:
    """Compute aggregated KPIs for each product division (Chocolate, Sugar, Other)."""
    total_sales = float(df["Sales"].sum())
    total_profit = float(df["Gross Profit"].sum())

    div = (
        df.groupby("Division", as_index=False)
        .agg(
            Total_Sales=("Sales", "sum"),
            Total_Cost=("Cost", "sum"),
            Total_Profit=("Gross Profit", "sum"),
            Total_Units=("Units", "sum"),
            Order_Lines=("Row ID", "count"),
            Product_Count=("Product ID", "nunique"),
            Avg_Row_Margin_Pct=("Row_Gross_Margin_Pct", "mean"),
        )
    )
    div["Weighted_Margin_Pct"] = np.where(
        div["Total_Sales"] > 0, (div["Total_Profit"] / div["Total_Sales"]) * 100.0, 0.0
    )
    div["Profit_per_Unit"] = np.where(
        div["Total_Units"] > 0, div["Total_Profit"] / div["Total_Units"], 0.0
    )
    div["Revenue_Contribution_Pct"] = (
        (div["Total_Sales"] / total_sales) * 100.0 if total_sales > 0 else 0.0
    )
    div["Profit_Contribution_Pct"] = (
        (div["Total_Profit"] / total_profit) * 100.0 if total_profit > 0 else 0.0
    )
    return div.sort_values("Total_Profit", ascending=False).reset_index(drop=True)


def compute_pareto(product_df: pd.DataFrame, metric_col: str) -> pd.DataFrame:
    """
    Compute Pareto cumulative contribution for a product-level metric
    ('Total_Sales' or 'Total_Profit').
    """
    pareto = product_df[["Product ID", "Product Name", "Division", metric_col]].copy()
    pareto = pareto.sort_values(metric_col, ascending=False).reset_index(drop=True)
    total_val = float(pareto[metric_col].sum())
    pareto["Share_Pct"] = (pareto[metric_col] / total_val) * 100.0 if total_val > 0 else 0.0
    pareto["Cumulative_Pct"] = pareto["Share_Pct"].cumsum()
    pareto["Rank"] = pareto.index + 1
    return pareto


def compute_geo_kpis(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    """Compute revenue, profit, margin, and contribution by Region or State/Province."""
    total_sales = float(df["Sales"].sum())
    total_profit = float(df["Gross Profit"].sum())

    geo = (
        df.groupby(group_col, as_index=False)
        .agg(
            Total_Sales=("Sales", "sum"),
            Total_Cost=("Cost", "sum"),
            Total_Profit=("Gross Profit", "sum"),
            Total_Units=("Units", "sum"),
            Order_Count=("Order ID", "nunique"),
        )
    )
    geo["Weighted_Margin_Pct"] = np.where(
        geo["Total_Sales"] > 0, (geo["Total_Profit"] / geo["Total_Sales"]) * 100.0, 0.0
    )
    geo["Revenue_Contribution_Pct"] = (
        (geo["Total_Sales"] / total_sales) * 100.0 if total_sales > 0 else 0.0
    )
    geo["Profit_Contribution_Pct"] = (
        (geo["Total_Profit"] / total_profit) * 100.0 if total_profit > 0 else 0.0
    )
    return geo.sort_values("Total_Profit", ascending=False).reset_index(drop=True)


def compute_monthly_trends(df: pd.DataFrame) -> pd.DataFrame:
    """Compute monthly revenue, cost, gross profit, units, and weighted margin."""
    monthly = (
        df.groupby("Order_YearMonth", as_index=False)
        .agg(
            Total_Sales=("Sales", "sum"),
            Total_Cost=("Cost", "sum"),
            Total_Profit=("Gross Profit", "sum"),
            Total_Units=("Units", "sum"),
            Order_Count=("Order ID", "nunique"),
        )
        .sort_values("Order_YearMonth")
        .reset_index(drop=True)
    )
    monthly["Weighted_Margin_Pct"] = np.where(
        monthly["Total_Sales"] > 0,
        (monthly["Total_Profit"] / monthly["Total_Sales"]) * 100.0,
        0.0,
    )
    return monthly


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    clean_path = root / "dataset" / "cleaned_dataset.csv"
    df_clean = pd.read_csv(clean_path, parse_dates=["Order Date", "Ship Date"])

    kpis = compute_overall_kpis(df_clean)
    prod_df = compute_product_kpis(df_clean)
    div_df = compute_division_kpis(df_clean)
    rev_pareto = compute_pareto(prod_df, "Total_Sales")
    prof_pareto = compute_pareto(prod_df, "Total_Profit")
    reg_df = compute_geo_kpis(df_clean, "Region")
    state_df = compute_geo_kpis(df_clean, "State/Province")

    print("=" * 70)
    print("OVERALL PORTFOLIO KPIs")
    print("=" * 70)
    for k, v in kpis.items():
        print(f"{k:32s}: {v:,.2f}" if isinstance(v, float) else f"{k:32s}: {v:,}")

    print("\n" + "=" * 70)
    print("DIVISION PERFORMANCE")
    print("=" * 70)
    print(
        div_df[
            [
                "Division",
                "Total_Sales",
                "Total_Cost",
                "Total_Profit",
                "Weighted_Margin_Pct",
                "Revenue_Contribution_Pct",
                "Profit_Contribution_Pct",
            ]
        ].to_string(index=False)
    )

    print("\n" + "=" * 70)
    print("PRODUCT PROFITABILITY LEADERBOARD & RECOMMENDATIONS")
    print("=" * 70)
    print(
        prod_df[
            [
                "Profit_Rank",
                "Product Name",
                "Division",
                "Total_Sales",
                "Total_Profit",
                "Weighted_Margin_Pct",
                "Profit_Contribution_Pct",
                "Quadrant",
                "Recommendation_Flag",
            ]
        ].to_string(index=False)
    )

    rev_80_count = int((rev_pareto["Cumulative_Pct"] <= 80.0).sum()) + 1
    prof_80_count = int((prof_pareto["Cumulative_Pct"] <= 80.0).sum()) + 1
    print("\n" + "=" * 70)
    print("PARETO 80/20 CONCENTRATION")
    print("=" * 70)
    print(f"Products needed to reach 80% of Revenue: {min(rev_80_count, len(prod_df))} of {len(prod_df)}")
    print(f"Products needed to reach 80% of Profit:  {min(prof_80_count, len(prod_df))} of {len(prod_df)}")

    print("\n" + "=" * 70)
    print("REGIONAL PERFORMANCE")
    print("=" * 70)
    print(reg_df.to_string(index=False))

    print("\n" + "=" * 70)
    print("TOP 10 STATES BY GROSS PROFIT")
    print("=" * 70)
    print(state_df.head(10).to_string(index=False))
