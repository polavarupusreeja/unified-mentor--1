"""
data_cleaning.py
----------------
Cleans and validates the Nassau Candy Distributor dataset.
Designed to be beginner-friendly, transparent, and reproducible:
- Never modifies the original dataset.
- Documents every check and cleaning decision in the console output.
- Saves the cleaned dataset to dataset/cleaned_dataset.csv.
"""

from pathlib import Path
import numpy as np
import pandas as pd


def safe_divide(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    """Safely divide two pandas Series, returning 0.0 where denominator is 0 or NaN."""
    denom = denominator.replace(0, np.nan)
    result = numerator / denom
    return result.fillna(0.0)


def clean_dataset(
    input_path: Path,
    output_path: Path,
) -> pd.DataFrame:
    """
    Load, inspect, validate, and clean the Nassau Candy Distributor dataset.

    Parameters
    ----------
    input_path : Path
        Path to the original CSV file.
    output_path : Path
        Path where the cleaned CSV file will be saved.

    Returns
    -------
    pd.DataFrame
        The cleaned DataFrame ready for analysis.
    """
    print("=" * 70)
    print("NASSAU CANDY DISTRIBUTOR - DATA CLEANING & VALIDATION REPORT")
    print("=" * 70)

    # 1. Load original dataset
    df = pd.read_csv(input_path, dtype={"Postal Code": str})
    print(f"[1] Loaded dataset: {input_path.name}")
    print(f"    Rows: {df.shape[0]:,} | Columns: {df.shape[1]}")

    # 2. Strip leading/trailing whitespace from text columns
    text_cols = df.select_dtypes(include="object").columns.tolist()
    for col in text_cols:
        df[col] = df[col].astype(str).str.strip()
    print(f"[2] Trimmed whitespace on {len(text_cols)} text columns.")

    # 3. Missing values check
    missing_counts = df.isnull().sum()
    total_missing = int(missing_counts.sum())
    print(f"[3] Total missing values across all columns: {total_missing}")
    if total_missing > 0:
        print(missing_counts[missing_counts > 0])

    # 4. Duplicate records check
    exact_dups = int(df.duplicated().sum())
    row_id_dups = int(df["Row ID"].duplicated().sum())
    non_id_cols = [c for c in df.columns if c != "Row ID"]
    identical_line_items = df.duplicated(subset=non_id_cols, keep="first")
    identical_count = int(identical_line_items.sum())

    print(f"[4] Duplicate check:")
    print(f"    - Exact full-row duplicates: {exact_dups}")
    print(f"    - Duplicate Row IDs: {row_id_dups}")
    print(
        f"    - Rows identical on all columns except Row ID: {identical_count} "
        "(kept as distinct Row IDs and flagged in 'is_identical_line_item')"
    )
    df["is_identical_line_item"] = identical_line_items

    # 5. Date parsing & validation (DD-MM-YYYY format in raw CSV)
    df["Order Date"] = pd.to_datetime(df["Order Date"], format="%d-%m-%Y", errors="coerce")
    df["Ship Date"] = pd.to_datetime(df["Ship Date"], format="%d-%m-%Y", errors="coerce")

    order_na = int(df["Order Date"].isnull().sum())
    ship_na = int(df["Ship Date"].isnull().sum())
    ship_before_order = int((df["Ship Date"] < df["Order Date"]).sum())

    print(f"[5] Date validation (format DD-MM-YYYY):")
    print(f"    - Order Date parse failures: {order_na} | Range: {df['Order Date'].min().date()} to {df['Order Date'].max().date()}")
    print(f"    - Ship Date parse failures:  {ship_na} | Range: {df['Ship Date'].min().date()} to {df['Ship Date'].max().date()}")
    print(f"    - Records with Ship Date < Order Date: {ship_before_order}")

    # 6. Numeric validation (Sales, Units, Gross Profit, Cost)
    numeric_cols = ["Sales", "Units", "Gross Profit", "Cost"]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        invalid_le_zero = int((df[col] <= 0).sum())
        na_count = int(df[col].isnull().sum())
        print(f"[6] Numeric check '{col}': NaN={na_count}, <=0={invalid_le_zero}")

    # Drop rows only if critical numeric or date fields are missing/invalid (none in this dataset)
    before_drop = len(df)
    df = df.dropna(subset=["Order Date", "Sales", "Units", "Cost"]).copy()
    df = df[(df["Sales"] > 0) & (df["Units"] > 0) & (df["Cost"] >= 0)].copy()
    dropped = before_drop - len(df)
    print(f"    - Rows removed due to invalid/missing critical values: {dropped}")

    # 7. Validate Gross Profit against (Sales - Cost)
    expected_profit = df["Sales"] - df["Cost"]
    profit_diff = (df["Gross Profit"] - expected_profit).abs()
    inconsistent_profit = int((profit_diff > 0.01).sum())
    print(f"[7] Gross Profit consistency check (|Gross Profit - (Sales - Cost)| > 0.01):")
    print(f"    - Inconsistent rows found: {inconsistent_profit} (max diff: {profit_diff.max():.2e})")
    if inconsistent_profit > 0:
        # Policy: recalculate Gross Profit as Sales - Cost when discrepancy > $0.01
        df.loc[profit_diff > 0.01, "Gross Profit"] = expected_profit[profit_diff > 0.01]
        print("    - Applied policy: recalculated inconsistent Gross Profit as (Sales - Cost).")

    # 8. Add clean derived columns for downstream analysis
    df["Order_Year"] = df["Order Date"].dt.year
    df["Order_Month"] = df["Order Date"].dt.month
    df["Order_YearMonth"] = df["Order Date"].dt.to_period("M").astype(str)

    # Row-level metrics (note: aggregated KPIs must use sum(Gross Profit)/sum(Sales), not mean of row margins)
    df["Row_Gross_Margin_Pct"] = safe_divide(df["Gross Profit"], df["Sales"]) * 100.0
    df["Unit_Price"] = safe_divide(df["Sales"], df["Units"])
    df["Unit_Cost"] = safe_divide(df["Cost"], df["Units"])
    df["Profit_per_Unit"] = safe_divide(df["Gross Profit"], df["Units"])

    # 9. Save cleaned dataset
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"[8] Saved cleaned dataset to: {output_path}")
    print(f"    Final shape: {df.shape[0]:,} rows x {df.shape[1]} columns")
    print("=" * 70)

    return df


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parent.parent
    raw_file = project_root / "dataset" / "original_dataset.csv"
    clean_file = project_root / "dataset" / "cleaned_dataset.csv"
    clean_dataset(raw_file, clean_file)
