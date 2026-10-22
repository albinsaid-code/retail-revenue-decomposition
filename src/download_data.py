"""
Download and prepare raw datasets for retail revenue decomposition analysis.

This script:
1. Downloads UCI Online Retail II dataset (id=502)
2. Generates synthetic store traffic data
3. Creates product catalog from transactions
"""

import argparse
from pathlib import Path
import pandas as pd
import numpy as np
from typing import Tuple

# Set random seed for reproducibility
RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)


def get_project_root() -> Path:
    """Get project root directory."""
    return Path(__file__).parent.parent


def download_transactions(force: bool = False) -> pd.DataFrame:
    """
    Download UCI Online Retail II dataset.
    
    Args:
        force: If True, re-download even if file exists
        
    Returns:
        DataFrame with standardized column names
    """
    raw_dir = get_project_root() / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    
    transactions_path = raw_dir / "transactions.csv"
    
    if transactions_path.exists() and not force:
        print(f"✓ {transactions_path} already exists (use --force to re-download)")
        df = pd.read_csv(transactions_path)
        if len(df) == 0:
            print("  File is empty, re-downloading...")
        else:
            return df
    
    print("Downloading Online Retail II dataset from UCI...")
    print("Note: Using Online Retail I dataset (UCI ID 352) as Online Retail II is not available via API")
    
    # Try ucimlrepo first (Online Retail I, id=352)
    try:
        from ucimlrepo import fetch_ucirepo
        print("  Attempting fetch from ucimlrepo...")
        online_retail = fetch_ucirepo(id=352)
        
        # Combine IDs and features
        ids_df = online_retail.data.ids
        features_df = online_retail.data.features
        
        # Reset index to ensure proper concatenation
        ids_df = ids_df.reset_index(drop=True)
        features_df = features_df.reset_index(drop=True)
        
        df = pd.concat([ids_df, features_df], axis=1)
        print("  ✓ Downloaded via ucimlrepo")
    except Exception as e:
        print(f"  ucimlrepo failed: {e}")
        print("  Attempting direct download from UCI archive...")
        
        # Fallback: Direct download from UCI
        url = "https://archive.ics.uci.edu/ml/machine-learning-databases/00352/Online%20Retail.xlsx"
        try:
            print(f"  Downloading from {url}...")
            df = pd.read_excel(url)
            print("  ✓ Downloaded via direct URL")
        except Exception as e2:
            print(f"  Direct download failed: {e2}")
            raise RuntimeError(
                "Could not download dataset. Please manually download from:\n"
                "https://archive.ics.uci.edu/ml/datasets/online+retail\n"
                "and save as data/raw/transactions.csv"
            )
    
    # Standardize column names
    # Handle different possible column names
    rename_map = {}
    for col in df.columns:
        col_lower = col.lower().strip()
        if col == 'InvoiceNo' or (col_lower == 'invoiceno'):
            rename_map[col] = 'Invoice'
        elif 'invoice' in col_lower and 'date' not in col_lower and col not in rename_map:
            rename_map[col] = 'Invoice'
        elif 'stock' in col_lower and 'code' in col_lower:
            rename_map[col] = 'StockCode'
        elif col == 'StockCode':
            rename_map[col] = 'StockCode'
        elif 'description' in col_lower:
            rename_map[col] = 'Description'
        elif 'quantity' in col_lower:
            rename_map[col] = 'Quantity'
        elif 'invoice' in col_lower and 'date' in col_lower:
            rename_map[col] = 'InvoiceDate'
        elif 'price' in col_lower and 'unit' in col_lower:
            rename_map[col] = 'UnitPrice'
        elif col_lower == 'price':
            rename_map[col] = 'UnitPrice'
        elif 'customer' in col_lower:
            rename_map[col] = 'CustomerID'
        elif 'country' in col_lower:
            rename_map[col] = 'Country'
    
    df = df.rename(columns=rename_map)
    
    # Ensure all expected columns exist
    expected_cols = ['Invoice', 'StockCode', 'Description', 'Quantity', 
                     'InvoiceDate', 'UnitPrice', 'CustomerID', 'Country']
    
    missing_cols = set(expected_cols) - set(df.columns)
    if missing_cols:
        raise ValueError(f"Missing expected columns: {missing_cols}")
    
    df = df[expected_cols]
    
    # Save to CSV
    df.to_csv(transactions_path, index=False)
    print(f"✓ Saved {len(df):,} transactions to {transactions_path}")
    
    return df


def generate_product_catalog(df_transactions: pd.DataFrame, force: bool = False) -> pd.DataFrame:
    """
    Generate product catalog from transactions (one row per StockCode).
    
    Args:
        df_transactions: Transactions DataFrame
        force: If True, regenerate even if file exists
        
    Returns:
        Product catalog DataFrame
    """
    raw_dir = get_project_root() / "data" / "raw"
    catalog_path = raw_dir / "product_catalog.csv"
    
    if catalog_path.exists() and not force:
        print(f"✓ {catalog_path} already exists (use --force to regenerate)")
        return pd.read_csv(catalog_path)
    
    print("Generating product catalog...")
    
    # Get most frequent description per StockCode
    catalog = (
        df_transactions
        .groupby('StockCode')['Description']
        .agg(lambda x: x.mode()[0] if len(x.mode()) > 0 else x.iloc[0])
        .reset_index()
    )
    
    catalog.columns = ['StockCode', 'Description']
    
    # Save
    catalog.to_csv(catalog_path, index=False)
    print(f"✓ Saved {len(catalog):,} products to {catalog_path}")
    
    return catalog


def generate_synthetic_traffic(
    df_transactions: pd.DataFrame, 
    force: bool = False
) -> pd.DataFrame:
    """
    Generate SYNTHETIC store traffic data per Country per day.
    
    This is NOT real data - it's generated for illustration purposes only.
    Traffic is calibrated so conversion rate (unique customers / traffic) 
    is in the 2-8% range.
    
    Args:
        df_transactions: Transactions DataFrame
        force: If True, regenerate even if file exists
        
    Returns:
        Synthetic traffic DataFrame
    """
    raw_dir = get_project_root() / "data" / "raw"
    traffic_path = raw_dir / "store_traffic.csv"
    
    if traffic_path.exists() and not force:
        print(f"✓ {traffic_path} already exists (use --force to regenerate)")
        print("  ⚠️  WARNING: This is SYNTHETIC data, not real traffic")
        return pd.read_csv(traffic_path)
    
    print("Generating SYNTHETIC store traffic data...")
    print("⚠️  WARNING: This is NOT real data - for illustration only")
    
    # Parse dates
    df = df_transactions.copy()
    df['InvoiceDate'] = pd.to_datetime(df['InvoiceDate'])
    df['Date'] = df['InvoiceDate'].dt.date
    
    # Get actual unique customers per country per day
    actual_customers = (
        df.groupby(['Date', 'Country'])['CustomerID']
        .nunique()
        .reset_index()
        .rename(columns={'CustomerID': 'UniqueCustomers'})
    )
    
    # Generate synthetic traffic
    # Target conversion rate: 2-8%
    np.random.seed(RANDOM_SEED)
    
    def generate_traffic_for_customers(n_customers: int) -> int:
        """Generate traffic based on target conversion rate."""
        conversion_rate = np.random.uniform(0.02, 0.08)
        traffic = int(n_customers / conversion_rate)
        
        # Add weekly seasonality and noise
        weekday_factor = np.random.uniform(0.8, 1.2)
        noise = np.random.normal(0, 0.1)
        
        traffic = int(traffic * weekday_factor * (1 + noise))
        return max(traffic, n_customers)  # Traffic must be >= customers
    
    actual_customers['Traffic'] = actual_customers['UniqueCustomers'].apply(
        generate_traffic_for_customers
    )
    
    # Create final traffic dataset
    traffic = actual_customers[['Date', 'Country', 'Traffic']].copy()
    
    # Save
    traffic.to_csv(traffic_path, index=False)
    print(f"✓ Saved {len(traffic):,} traffic records to {traffic_path}")
    print("  ⚠️  REMINDER: This is SYNTHETIC data for illustration purposes only")
    
    return traffic


def main():
    """Main download script."""
    parser = argparse.ArgumentParser(
        description="Download and prepare data for retail revenue decomposition"
    )
    parser.add_argument(
        '--force',
        action='store_true',
        help='Force re-download/regenerate even if files exist'
    )
    
    args = parser.parse_args()
    
    print("=" * 70)
    print("RETAIL REVENUE DECOMPOSITION - DATA DOWNLOAD")
    print("=" * 70)
    print()
    
    # 1. Download transactions
    print("[1/3] Downloading transactions...")
    df_transactions = download_transactions(force=args.force)
    print()
    
    # 2. Generate product catalog
    print("[2/3] Generating product catalog...")
    df_catalog = generate_product_catalog(df_transactions, force=args.force)
    print()
    
    # 3. Generate synthetic traffic
    print("[3/3] Generating synthetic traffic...")
    df_traffic = generate_synthetic_traffic(df_transactions, force=args.force)
    print()
    
    print("=" * 70)
    print("✓ DATA DOWNLOAD COMPLETE")
    print("=" * 70)
    print()
    print("Summary:")
    print(f"  - Transactions: {len(df_transactions):,} rows")
    print(f"  - Products:     {len(df_catalog):,} unique")
    print(f"  - Traffic:      {len(df_traffic):,} records (SYNTHETIC)")
    print()
    print("Next steps:")
    print("  1. Run data cleaning: python src/data_loader.py")
    print("  2. Run tests: make test")
    print("  3. Run analysis: make notebooks")


if __name__ == '__main__':
    main()
