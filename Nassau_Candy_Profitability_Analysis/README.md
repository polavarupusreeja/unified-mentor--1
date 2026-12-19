# Nassau Candy Distributor — Product Line Profitability & Margin Performance Analysis

An end-to-end Python Data Analytics & Streamlit Business Intelligence project analyzing product-level profitability, division performance, cost structures, and 80/20 profit concentration for Nassau Candy Distributor.

## Project Structure

```text
Nassau_Candy_Profitability_Analysis/
├── .streamlit/
│   └── config.toml                 # Corporate light theme configuration
├── dataset/
│   ├── original_dataset.csv        # Unmodified copy of Nassau Candy Distributor.csv
│   └── cleaned_dataset.csv         # Validated dataset with derived metrics
├── notebooks/
│   └── exploratory_data_analysis.ipynb
├── src/
│   ├── data_cleaning.py            # Data validation, cleaning & derived features
│   ├── profitability_analysis.py   # KPIs, Pareto, division & diagnostic flags
│   └── visualizations.py           # Matplotlib/Seaborn charts & Folium factory map
├── dashboard/
│   └── app.py                      # 4-module interactive Streamlit BI dashboard
├── outputs/
│   └── charts/                     # Saved PNG charts & factory_locations_map.html
├── reports/
│   ├── research_paper.md
│   ├── executive_summary.md
│   └── business_recommendations.md
├── requirements.txt
└── README.md
```

## Setup & Exact Execution Commands

1. **Navigate to the project directory:**
   ```powershell
   cd "Nassau_Candy_Profitability_Analysis"
   ```

2. **Install dependencies (if not already installed):**
   ```powershell
   pip install -r requirements.txt
   ```

3. **Run Data Cleaning & Validation:**
   ```powershell
   python src/data_cleaning.py
   ```

4. **Run Profitability & KPI Analysis:**
   ```powershell
   python src/profitability_analysis.py
   ```

5. **Generate All EDA Charts & Factory Map:**
   ```powershell
   python src/visualizations.py
   ```

6. **Launch the Interactive Streamlit Dashboard:**
   ```powershell
   streamlit run dashboard/app.py
   ```

## Dashboard Modules
1. **Product Profitability Overview:** KPI cards, top profitable products, revenue vs. profit contribution, and product margin leaderboard.
2. **Division Performance:** Revenue, cost, and profit comparison across `Chocolate`, `Other`, and `Sugar`, plus monthly trends.
3. **Cost vs Margin Diagnostics:** Cost vs. sales scatter plot, margin risk bars, and rule-based action flags (`Healthy Product`, `Repricing Review`, `Cost Optimization`, `Discontinuation Review`).
4. **Profit Concentration & Geography:** Revenue & Profit 80/20 Pareto charts, regional/state breakdowns, and the 5-factory reference map.
