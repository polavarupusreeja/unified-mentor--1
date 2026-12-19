"""
app.py
------
Interactive Streamlit Business Intelligence Dashboard for
Nassau Candy Distributor: Product Line Profitability & Margin Performance.

Run from the project root:
    streamlit run dashboard/app.py
"""

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
import folium
from streamlit_folium import st_folium

# Add src/ to Python path so we can reuse our clean analysis functions
PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from profitability_analysis import (
    FACTORIES,
    compute_overall_kpis,
    compute_product_kpis,
    compute_division_kpis,
    compute_pareto,
    compute_geo_kpis,
    compute_monthly_trends,
)

# -----------------------------------------------------------------------------
# Page Configuration & Corporate Light Styling
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Nassau Candy | Profitability & Margin BI",
    page_icon="🍬",
    layout="wide",
    initial_sidebar_state="expanded",
)

BLUE = "#2563EB"
PURPLE = "#7C3AED"
TEAL = "#0D9488"
AMBER = "#D97706"
RED = "#DC2626"
SLATE = "#64748B"

st.markdown(
    """
    <style>
    .main {
        background-color: #FFFFFF;
    }
    .kpi-card {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-top: 4px solid #2563EB;
        border-radius: 10px;
        padding: 16px 18px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
    }
    .kpi-card.purple {
        border-top-color: #7C3AED;
    }
    .kpi-label {
        font-size: 0.82rem;
        font-weight: 600;
        color: #475569;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-bottom: 6px;
    }
    .kpi-value {
        font-size: 1.75rem;
        font-weight: 700;
        color: #0F172A;
        line-height: 1.2;
    }
    .kpi-sub {
        font-size: 0.78rem;
        color: #64748B;
        margin-top: 4px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_data() -> pd.DataFrame:
    """Load the cleaned dataset with parsed dates."""
    data_path = PROJECT_ROOT / "dataset" / "cleaned_dataset.csv"
    df = pd.read_csv(data_path, parse_dates=["Order Date", "Ship Date"])
    return df


def render_kpi_card(label: str, value: str, subtitle: str = "", purple: bool = False) -> None:
    """Render a clean, corporate-style KPI card."""
    cls = "kpi-card purple" if purple else "kpi-card"
    st.markdown(
        f"""
        <div class="{cls}">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-sub">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    df_raw = load_data()

    # -------------------------------------------------------------------------
    # Sidebar: Navigation & Interactive Filters
    # -------------------------------------------------------------------------
    st.sidebar.title("Nassau Candy BI")
    st.sidebar.caption("Product Line Profitability & Margin Analytics")

    module = st.sidebar.radio(
        "Dashboard Module",
        [
            "1. Product Profitability Overview",
            "2. Division Performance",
            "3. Cost vs Margin Diagnostics",
            "4. Profit Concentration & Geography",
        ],
    )

    st.sidebar.markdown("---")
    st.sidebar.subheader("Filters")

    min_date = df_raw["Order Date"].min().date()
    max_date = df_raw["Order Date"].max().date()
    date_range = st.sidebar.date_input(
        "Order Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )

    divisions = sorted(df_raw["Division"].unique().tolist())
    selected_division = st.sidebar.selectbox(
        "Division",
        options=["All Divisions"] + divisions,
        index=0,
    )

    regions = sorted(df_raw["Region"].unique().tolist())
    selected_regions = st.sidebar.multiselect(
        "Region",
        options=regions,
        default=regions,
    )

    product_search = st.sidebar.text_input(
        "Product Search",
        placeholder="e.g. Wonka Bar, Kazookles...",
    ).strip()

    margin_threshold = st.sidebar.slider(
        "Minimum Product Gross Margin (%)",
        min_value=0,
        max_value=85,
        value=0,
        step=1,
        help="Filters products whose weighted gross margin meets or exceeds this threshold.",
    )

    # Apply transaction-level filters
    df = df_raw.copy()
    if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
        start_d, end_d = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
        df = df[(df["Order Date"] >= start_d) & (df["Order Date"] <= end_d)]

    if selected_division != "All Divisions":
        df = df[df["Division"] == selected_division]

    if selected_regions:
        df = df[df["Region"].isin(selected_regions)]
    else:
        df = df.iloc[0:0]

    if product_search:
        df = df[df["Product Name"].str.contains(product_search, case=False, na=False)]

    # Apply product-level margin threshold filter
    if len(df) > 0 and margin_threshold > 0:
        prod_temp = compute_product_kpis(df)
        qualifying_ids = prod_temp[prod_temp["Weighted_Margin_Pct"] >= margin_threshold]["Product ID"]
        df = df[df["Product ID"].isin(qualifying_ids)]

    st.sidebar.markdown("---")
    st.sidebar.download_button(
        label="Download Filtered Data (CSV)",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name="nassau_candy_filtered.csv",
        mime="text/csv",
        disabled=len(df) == 0,
    )

    # -------------------------------------------------------------------------
    # Header
    # -------------------------------------------------------------------------
    st.title("Nassau Candy Distributor — Profitability & Margin Intelligence")
    st.caption(
        "Interactive executive analytics built on validated transaction records "
        "(weighted margins use aggregate Gross Profit / aggregate Sales)."
    )

    if len(df) == 0:
        st.warning("No records match the current filter selection. Please adjust the sidebar filters.")
        return

    kpis = compute_overall_kpis(df)
    prod_df = compute_product_kpis(df)
    div_df = compute_division_kpis(df)

    # -------------------------------------------------------------------------
    # Module 1: Product Profitability Overview
    # -------------------------------------------------------------------------
    if module == "1. Product Profitability Overview":
        c1, c2, c3, c4, c5 = st.columns(5)
        with c1:
            render_kpi_card("Total Revenue", f"${kpis['Total_Revenue']:,.2f}", f"{kpis['Total_Orders']:,} orders")
        with c2:
            render_kpi_card("Gross Profit", f"${kpis['Total_Gross_Profit']:,.2f}", f"${kpis['Profit_per_Unit']:.2f} profit/unit", purple=True)
        with c3:
            render_kpi_card("Weighted Margin", f"{kpis['Weighted_Gross_Margin_Pct']:.2f}%", f"Row avg: {kpis['Avg_Row_Gross_Margin_Pct']:.2f}%")
        with c4:
            render_kpi_card("Total Cost", f"${kpis['Total_Cost']:,.2f}", f"{kpis['Total_Units']:,} units sold", purple=True)
        with c5:
            render_kpi_card("Margin Volatility", f"{kpis['Monthly_Margin_Volatility_Pct']:.2f}%", "Monthly std dev")

        st.markdown("### Top Profitable Products & Profit Contribution")
        col_a, col_b = st.columns(2)

        with col_a:
            fig_top = px.bar(
                prod_df.sort_values("Total_Profit", ascending=True),
                x="Total_Profit",
                y="Product Name",
                color="Division",
                orientation="h",
                title="Product Gross Profit Ranking ($)",
                color_discrete_map={"Chocolate": BLUE, "Other": PURPLE, "Sugar": TEAL},
                text_auto="$.2s",
            )
            fig_top.update_layout(plot_bgcolor="white", paper_bgcolor="white", height=480, margin=dict(l=10, r=10, t=45, b=10))
            st.plotly_chart(fig_top, width='stretch')

        with col_b:
            fig_contrib = px.bar(
                prod_df.sort_values("Profit_Contribution_Pct", ascending=False),
                x="Product Name",
                y=["Revenue_Contribution_Pct", "Profit_Contribution_Pct"],
                barmode="group",
                title="Revenue vs. Profit Contribution Share (%)",
                color_discrete_map={"Revenue_Contribution_Pct": BLUE, "Profit_Contribution_Pct": PURPLE},
            )
            fig_contrib.update_layout(
                plot_bgcolor="white",
                paper_bgcolor="white",
                height=480,
                xaxis_tickangle=-45,
                yaxis_title="Share (%)",
                legend_title="Metric",
                margin=dict(l=10, r=10, t=45, b=10),
            )
            st.plotly_chart(fig_contrib, width='stretch')

        st.markdown("### Product Margin Leaderboard")
        display_cols = [
            "Profit_Rank",
            "Product Name",
            "Division",
            "Total_Sales",
            "Total_Cost",
            "Total_Profit",
            "Total_Units",
            "Weighted_Margin_Pct",
            "Profit_per_Unit",
            "Profit_Contribution_Pct",
            "Quadrant",
        ]
        st.dataframe(
            prod_df[display_cols].style.format(
                {
                    "Total_Sales": "${:,.2f}",
                    "Total_Cost": "${:,.2f}",
                    "Total_Profit": "${:,.2f}",
                    "Total_Units": "{:,}",
                    "Weighted_Margin_Pct": "{:.2f}%",
                    "Profit_per_Unit": "${:.2f}",
                    "Profit_Contribution_Pct": "{:.2f}%",
                }
            ),
            width='stretch',
            hide_index=True,
        )

    # -------------------------------------------------------------------------
    # Module 2: Division Performance
    # -------------------------------------------------------------------------
    elif module == "2. Division Performance":
        st.markdown("### Division Financial Comparison")
        col1, col2 = st.columns(2)

        with col1:
            div_melted = div_df.melt(
                id_vars="Division",
                value_vars=["Total_Sales", "Total_Cost", "Total_Profit"],
                var_name="Metric",
                value_name="Amount",
            )
            div_melted["Metric"] = div_melted["Metric"].map(
                {"Total_Sales": "Revenue", "Total_Cost": "Cost", "Total_Profit": "Gross Profit"}
            )
            fig_div = px.bar(
                div_melted,
                x="Division",
                y="Amount",
                color="Metric",
                barmode="group",
                title="Revenue, Cost & Gross Profit by Division",
                color_discrete_map={"Revenue": BLUE, "Cost": SLATE, "Gross Profit": PURPLE},
            )
            fig_div.update_layout(plot_bgcolor="white", paper_bgcolor="white", height=420)
            st.plotly_chart(fig_div, width='stretch')

        with col2:
            fig_margin = px.bar(
                div_df,
                x="Division",
                y="Weighted_Margin_Pct",
                color="Division",
                title="Weighted Gross Margin (%) by Division",
                text_auto=".2f",
                color_discrete_map={"Chocolate": BLUE, "Other": PURPLE, "Sugar": TEAL},
            )
            fig_margin.update_layout(plot_bgcolor="white", paper_bgcolor="white", height=420, yaxis_range=[0, 85], showlegend=False)
            st.plotly_chart(fig_margin, width='stretch')

        st.markdown("### Monthly Sales & Profit Trend")
        monthly_df = compute_monthly_trends(df)
        fig_trend = px.line(
            monthly_df,
            x="Order_YearMonth",
            y=["Total_Sales", "Total_Profit"],
            markers=True,
            title="Monthly Revenue & Gross Profit Trend",
            color_discrete_map={"Total_Sales": BLUE, "Total_Profit": PURPLE},
        )
        fig_trend.update_layout(plot_bgcolor="white", paper_bgcolor="white", height=380, xaxis_title="Month", yaxis_title="Amount ($)")
        st.plotly_chart(fig_trend, width='stretch')

        st.markdown("### Division Summary Table")
        st.dataframe(
            div_df.style.format(
                {
                    "Total_Sales": "${:,.2f}",
                    "Total_Cost": "${:,.2f}",
                    "Total_Profit": "${:,.2f}",
                    "Total_Units": "{:,}",
                    "Weighted_Margin_Pct": "{:.2f}%",
                    "Avg_Row_Margin_Pct": "{:.2f}%",
                    "Profit_per_Unit": "${:.2f}",
                    "Revenue_Contribution_Pct": "{:.2f}%",
                    "Profit_Contribution_Pct": "{:.2f}%",
                }
            ),
            width='stretch',
            hide_index=True,
        )

    # -------------------------------------------------------------------------
    # Module 3: Cost vs Margin Diagnostics
    # -------------------------------------------------------------------------
    elif module == "3. Cost vs Margin Diagnostics":
        st.markdown("### Cost Structure & Margin Risk Diagnostics")
        flag_colors = {
            "Healthy Product": TEAL,
            "Repricing Review": BLUE,
            "Cost Optimization": AMBER,
            "Discontinuation Review": RED,
        }

        col1, col2 = st.columns(2)
        with col1:
            fig_scatter = px.scatter(
                prod_df,
                x="Total_Cost",
                y="Total_Sales",
                size="Total_Profit",
                color="Recommendation_Flag",
                hover_name="Product Name",
                hover_data=["Division", "Weighted_Margin_Pct", "Cost_Ratio_Pct"],
                title="Cost vs. Sales (Bubble Size = Gross Profit)",
                color_discrete_map=flag_colors,
            )
            fig_scatter.update_layout(plot_bgcolor="white", paper_bgcolor="white", height=460)
            st.plotly_chart(fig_scatter, width='stretch')

        with col2:
            fig_risk = px.bar(
                prod_df.sort_values("Weighted_Margin_Pct", ascending=True),
                x="Weighted_Margin_Pct",
                y="Product Name",
                color="Recommendation_Flag",
                orientation="h",
                title="Weighted Gross Margin (%) & Action Flag",
                color_discrete_map=flag_colors,
            )
            fig_risk.add_vline(
                x=kpis["Weighted_Gross_Margin_Pct"],
                line_dash="dash",
                line_color=SLATE,
                annotation_text=f"Portfolio Avg ({kpis['Weighted_Gross_Margin_Pct']:.1f}%)",
            )
            fig_risk.update_layout(plot_bgcolor="white", paper_bgcolor="white", height=460)
            st.plotly_chart(fig_risk, width='stretch')

        st.markdown("### Actionable Product Recommendations")
        st.info(
            "**Decision Rules:** `Discontinuation Review` = Margin < 25% or (Margin < 50% & Sales < $100) | "
            "`Cost Optimization` = Cost Ratio ≥ 45% | `Repricing Review` = High Sales (≥ median) & Margin < Portfolio Avg | "
            "`Healthy Product` = Meets margin and cost benchmarks."
        )
        rec_cols = [
            "Product Name",
            "Division",
            "Total_Sales",
            "Total_Cost",
            "Total_Profit",
            "Weighted_Margin_Pct",
            "Cost_Ratio_Pct",
            "Margin_Volatility_Pct",
            "Recommendation_Flag",
        ]
        st.dataframe(
            prod_df[rec_cols].style.format(
                {
                    "Total_Sales": "${:,.2f}",
                    "Total_Cost": "${:,.2f}",
                    "Total_Profit": "${:,.2f}",
                    "Weighted_Margin_Pct": "{:.2f}%",
                    "Cost_Ratio_Pct": "{:.2f}%",
                    "Margin_Volatility_Pct": "{:.2f}%",
                }
            ),
            width='stretch',
            hide_index=True,
        )

    # -------------------------------------------------------------------------
    # Module 4: Profit Concentration & Geography
    # -------------------------------------------------------------------------
    elif module == "4. Profit Concentration & Geography":
        rev_pareto = compute_pareto(prod_df, "Total_Sales")
        prof_pareto = compute_pareto(prod_df, "Total_Profit")

        rev_80 = min(int((rev_pareto["Cumulative_Pct"] <= 80.0).sum()) + 1, len(prod_df))
        prof_80 = min(int((prof_pareto["Cumulative_Pct"] <= 80.0).sum()) + 1, len(prod_df))

        c1, c2, c3 = st.columns(3)
        with c1:
            render_kpi_card("80% Revenue Drivers", f"{rev_80} of {len(prod_df)} products", "Core revenue concentration")
        with c2:
            render_kpi_card("80% Profit Drivers", f"{prof_80} of {len(prod_df)} products", "Core profit concentration", purple=True)
        with c3:
            top_state = compute_geo_kpis(df, "State/Province").iloc[0]
            render_kpi_card("Top Profit State", f"{top_state['State/Province']}", f"${top_state['Total_Profit']:,.2f} ({top_state['Profit_Contribution_Pct']:.1f}%)")

        col_p1, col_p2 = st.columns(2)
        for col_target, df_p, val_col, title, bar_col in [
            (col_p1, rev_pareto, "Total_Sales", "Revenue Pareto (80/20)", BLUE),
            (col_p2, prof_pareto, "Total_Profit", "Gross Profit Pareto (80/20)", PURPLE),
        ]:
            with col_target:
                fig_p = make_subplots(specs=[[{"secondary_y": True}]])
                fig_p.add_trace(
                    go.Bar(x=df_p["Product Name"], y=df_p[val_col], name=val_col.replace("_", " "), marker_color=bar_col),
                    secondary_y=False,
                )
                fig_p.add_trace(
                    go.Scatter(x=df_p["Product Name"], y=df_p["Cumulative_Pct"], name="Cumulative %", mode="lines+markers", line=dict(color=RED, width=2.5)),
                    secondary_y=True,
                )
                fig_p.add_hline(y=80, line_dash="dash", line_color=AMBER, secondary_y=True)
                fig_p.update_layout(title=title, plot_bgcolor="white", paper_bgcolor="white", height=440, xaxis_tickangle=-45)
                fig_p.update_yaxes(title_text="Amount ($)", secondary_y=False)
                fig_p.update_yaxes(title_text="Cumulative %", range=[0, 108], secondary_y=True)
                st.plotly_chart(fig_p, width='stretch')

        st.markdown("### Regional & State-Wise Performance")
        reg_df = compute_geo_kpis(df, "Region")
        state_df = compute_geo_kpis(df, "State/Province")

        col_g1, col_g2 = st.columns(2)
        with col_g1:
            fig_reg = px.bar(
                reg_df,
                x="Region",
                y=["Total_Sales", "Total_Profit"],
                barmode="group",
                title="Revenue & Gross Profit by Region",
                color_discrete_map={"Total_Sales": BLUE, "Total_Profit": PURPLE},
            )
            fig_reg.update_layout(plot_bgcolor="white", paper_bgcolor="white", height=400)
            st.plotly_chart(fig_reg, width='stretch')

        with col_g2:
            fig_st = px.bar(
                state_df.head(10).sort_values("Total_Profit", ascending=True),
                x="Total_Profit",
                y="State/Province",
                orientation="h",
                title="Top 10 States/Provinces by Gross Profit",
                color_discrete_sequence=[PURPLE],
            )
            fig_st.update_layout(plot_bgcolor="white", paper_bgcolor="white", height=400)
            st.plotly_chart(fig_st, width='stretch')

        with st.expander("Manufacturing Factory Network (Reference Coordinates)"):
            st.caption(
                "Note: The 5 factory coordinates below were provided in the project brief. "
                "Because a product-to-factory mapping table was not included in the workspace files, "
                "no product-factory links have been inferred or fabricated."
            )
            fmap = folium.Map(
                location=[FACTORIES["Latitude"].mean(), FACTORIES["Longitude"].mean()],
                zoom_start=4,
                tiles="CartoDB positron",
            )
            for _, row in FACTORIES.iterrows():
                folium.Marker(
                    location=[row["Latitude"], row["Longitude"]],
                    popup=row["Factory"],
                    tooltip=row["Factory"],
                    icon=folium.Icon(color="blue", icon="industry", prefix="fa"),
                ).add_to(fmap)
            st_folium(fmap, width=900, height=380)


if __name__ == "__main__":
    main()
