# Product Line Profitability & Margin Performance Analysis for Nassau Candy Distributor

## 1. Introduction
Nassau Candy Distributor operates across the United States and Canada, distributing confectionery products across three divisions (`Chocolate`, `Other`, and `Sugar`) and four sales regions (`Pacific`, `Atlantic`, `Interior`, and `Gulf`). While top-line sales growth is important, sustainable distributor performance depends on gross profit, unit economics, and margin stability across product lines.

## 2. Problem Statement
Management needs a rigorous, data-driven evaluation of its 15-product catalog to answer five core questions:
1. Which products and divisions generate the majority of revenue and gross profit?
2. Which high-revenue products suffer from compressed gross margins?
3. Which products carry disproportionate cost structures?
4. How concentrated is the business across products and geographies (80/20 risk)?
5. What concrete pricing, cost-optimization, or SKU-rationalization actions should be taken?

## 3. Dataset & Methodology
- **Source Dataset:** `Nassau Candy Distributor.csv` (`10,194` transaction rows, `18` columns).
- **Order Date Range:** `2024-01-02` to `2025-12-31` (`8,549` unique orders, `38,654` units sold).
- **Data Quality & Validation:**
  - Zero missing values across all 18 columns.
  - Zero exact full-row duplicates and zero duplicate `Row ID`s. `313` rows were identical across all columns except `Row ID`; these were preserved as distinct transaction line items and flagged in `is_identical_line_item`.
  - All `Sales`, `Units`, `Gross Profit`, and `Cost` values were strictly positive (`> 0`).
  - `Gross Profit` matched `Sales - Cost` on 100% of rows (maximum absolute discrepancy `7.11e-15`).
  - Note on `Ship Date`: `Ship Date` values span `2026-06-30` to `2030-06-28`, consistently after `Order Date` (`0` rows with `Ship Date < Order Date`).
- **KPI Policy:** All portfolio, division, and product margins are computed as **Weighted Gross Margin (%)** = `(Sum of Gross Profit / Sum of Sales) * 100`, explicitly distinguished from simple row-level mean margin (`66.51%`).

## 4. Exploratory Data Analysis & Key Findings
- **Portfolio Totals:**
  - Total Revenue: **$141,783.63**
  - Total Cost: **$48,340.83**
  - Total Gross Profit: **$93,442.80**
  - Weighted Gross Margin: **65.91%**
  - Profit per Unit: **$2.42**
  - Monthly Margin Volatility (std dev): **0.53%**
- **Division Performance:**
  - `Chocolate` (5 SKUs): **$131,692.90** revenue (**92.88%** share), **$88,824.62** gross profit (**95.06%** share), **67.45%** weighted margin.
  - `Other` (3 SKUs): **$9,663.25** revenue (**6.82%** share), **$4,333.45** gross profit (**4.64%** share), **44.84%** weighted margin.
  - `Sugar` (7 SKUs): **$427.48** revenue (**0.30%** share), **$284.73** gross profit (**0.30%** share), **66.61%** weighted margin.
- **Pareto (80/20) Concentration:**
  - **5 of 15 products** (the 5 Chocolate Wonka Bars) account for **92.88%** of revenue and **95.06%** of gross profit, surpassing the 80% threshold within one-third of the catalog.
- **Geographic Concentration:**
  - `Pacific` leads with **$46,301.53** revenue (**32.66%**) and **$30,485.94** profit (**32.63%**), followed by `Atlantic` (**$41,197.24** revenue, **29.06%**).
  - **California** is the single largest state market (**$27,917.40** revenue, **$18,479.42** profit, **19.78%** profit share), followed by **New York** (**$10,222.44** profit) and **Texas** (**$8,909.53** profit).
- **Cost & Margin Diagnostics:**
  - **Kazookles** (`Other`) has the lowest weighted margin at **7.69%** ($1,205.75 sales vs. $1,113.00 cost, yielding only $92.75 profit).
  - **Lickable Wallpaper** (`Other`) generates **$7,860.00** in sales at a **50.00%** margin ($3,930.00 cost), representing the largest non-chocolate cost pool.
  - **Wonka Bar - Triple Dazzle Caramel** ($28,485.00 sales, **65.33%** margin) and **Wonka Bar - Milk Chocolate** ($26,867.75 sales, **64.92%** margin) are top-3 revenue drivers but sit slightly below the 65.91% portfolio weighted margin.
  - **Everlasting Gobstopper** (**80.00%** margin) and **Hair Toffee** (**77.78%** margin) exhibit the highest margins in the catalog but negligible sales volume ($130.00 and $76.50, respectively).

## 5. Factory Network Note
Five manufacturing coordinates were provided (`Lot's O' Nuts`, `Wicked Choccy's`, `Sugar Shack`, `Secret Factory`, `The Other Factory`) and mapped in `outputs/charts/factory_locations_map.html` and the Streamlit dashboard. Because no product-to-factory mapping table was supplied in the workspace, no product-factory assignments were fabricated.

## 6. Conclusion
Nassau Candy Distributor enjoys a strong overall gross margin (**65.91%**) and low monthly margin volatility (**0.53%**), but faces severe **product concentration risk** (95.06% of profit from 5 Chocolate SKUs) and **margin drag** in the `Other` division—most acutely from `Kazookles` (7.69% margin). Targeted SKU rationalization, cost renegotiation on `Lickable Wallpaper`, and modest repricing on high-volume Chocolate bars can meaningfully expand portfolio profitability.
