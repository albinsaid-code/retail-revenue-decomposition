"""
Data loading and cleaning utilities for retail revenue decomposition.

This module handles:
- Loading raw data from data/raw/
- Cleaning and validation
- Writing processed data to data/interim/ and data/processed/
- Logging data quality metrics
"""

from pathlib import Path
from typing import Dict, Tuple
import pandas as pd
import numpy as np


def get_project_root() -> Path:
    """Get project root directory."""
    return Path(__file__).parent.parent


def load_raw_transactions() -> pd.DataFrame:
    """
    Load raw transactions from data/raw/transactions.csv
    
    Returns:
        Raw transactions DataFrame
        
    Raises:
        FileNotFoundError: If transactions.csv doesn't exist
    """
    raw_path = get_project_root() / "data" / "raw" / "transactions.csv"
    
    if not raw_path.exists():
        raise FileNotFoundError(
            f"transactions.csv not found at {raw_path}. "
            "Run 'python src/download_data.py' first."
        )
    
    df = pd.read_csv(raw_path)
    return df


def clean_transactions(df: pd.DataFrame, verbose: bool = True) -> Tuple[pd.DataFrame, Dict[str, int]]:
    """
    Clean transactions data with documented filtering steps.
    
    Cleaning rules:
    1. Remove invoices starting with 'C' (cancellations)
    2. Remove rows with missing CustomerID
    3. Remove rows with Quantity <= 0
    4. Remove rows with UnitPrice <= 0
    5. Add Revenue column (Quantity * UnitPrice)
    
    Args:
        df: Raw transactions DataFrame
        verbose: If True, print cleaning statistics
        
    Returns:
        Tuple of (cleaned DataFrame, dict of rows removed per step)
    """
    stats = {}
    initial_rows = len(df)
    stats['initial'] = initial_rows
    
    df = df.copy()
    
    # Step 1: Remove cancellations (Invoice starts with 'C')
    df['Invoice'] = df['Invoice'].astype(str)
    mask_cancel = df['Invoice'].str.startswith('C')
    stats['cancelled_invoices'] = mask_cancel.sum()
    df = df[~mask_cancel].copy()
    
    # Step 2: Remove missing CustomerID
    mask_no_customer = df['CustomerID'].isna()
    stats['missing_customer_id'] = mask_no_customer.sum()
    df = df[~mask_no_customer].copy()
    
    # Step 3: Remove Quantity <= 0
    mask_bad_qty = df['Quantity'] <= 0
    stats['quantity_lte_0'] = mask_bad_qty.sum()
    df = df[~mask_bad_qty].copy()
    
    # Step 4: Remove UnitPrice <= 0
    mask_bad_price = df['UnitPrice'] <= 0
    stats['unit_price_lte_0'] = mask_bad_price.sum()
    df = df[~mask_bad_price].copy()
    
    # Step 5: Add Revenue column
    df['Revenue'] = df['Quantity'] * df['UnitPrice']
    
    # Parse InvoiceDate (if exists)
    if 'InvoiceDate' in df.columns:
        df['InvoiceDate'] = pd.to_datetime(df['InvoiceDate'])
    
    stats['final'] = len(df)
    stats['total_removed'] = initial_rows - stats['final']
    stats['pct_kept'] = 100 * stats['final'] / initial_rows
    
    if verbose:
        print("Data Cleaning Summary:")
        print(f"  Initial rows:              {stats['initial']:>10,}")
        print(f"  - Cancelled invoices:      {stats['cancelled_invoices']:>10,}")
        print(f"  - Missing CustomerID:      {stats['missing_customer_id']:>10,}")
        print(f"  - Quantity <= 0:           {stats['quantity_lte_0']:>10,}")
        print(f"  - UnitPrice <= 0:          {stats['unit_price_lte_0']:>10,}")
        print(f"  {'=' * 45}")
        print(f"  Total removed:             {stats['total_removed']:>10,}")
        print(f"  Final rows:                {stats['final']:>10,} ({stats['pct_kept']:.1f}%)")
    
    return df, stats


def add_rfm_segments(df: pd.DataFrame, quantiles: int = 4) -> pd.DataFrame:
    """
    Add RFM (Recency, Frequency, Monetary) segments to customer data.
    
    Args:
        df: Cleaned transactions DataFrame
        quantiles: Number of quantiles for segmentation (default: 4 for quartiles)
        
    Returns:
        DataFrame with RFM segment columns added
    """
    df = df.copy()
    
    # Calculate reference date (last date in dataset + 1 day)
    reference_date = df['InvoiceDate'].max() + pd.Timedelta(days=1)
    
    # Calculate RFM metrics per customer
    rfm = df.groupby('CustomerID').agg({
        'InvoiceDate': lambda x: (reference_date - x.max()).days,  # Recency
        'Invoice': 'nunique',  # Frequency
        'Revenue': 'sum'  # Monetary
    }).reset_index()
    
    rfm.columns = ['CustomerID', 'Recency', 'Frequency', 'Monetary']
    
    # Create segments (lower recency = better, higher frequency/monetary = better)
    # Use labels=False to get integer bins, then convert
    # Handle cases where all values are the same (qcut returns NaN with duplicates='drop')
    
    rfm['R_Bin'] = pd.qcut(rfm['Recency'], q=quantiles, labels=False, duplicates='drop')
    if rfm['R_Bin'].isna().all():
        rfm['R_Bin'] = 0
    rfm['R_Score'] = quantiles - rfm['R_Bin']  # Invert so higher is better
    
    rfm['F_Bin'] = pd.qcut(rfm['Frequency'], q=quantiles, labels=False, duplicates='drop')
    if rfm['F_Bin'].isna().all():
        rfm['F_Bin'] = 0
    rfm['F_Score'] = rfm['F_Bin'] + 1
    
    rfm['M_Bin'] = pd.qcut(rfm['Monetary'], q=quantiles, labels=False, duplicates='drop')
    if rfm['M_Bin'].isna().all():
        rfm['M_Bin'] = 0
    rfm['M_Score'] = rfm['M_Bin'] + 1
    
    # Create RFM segment label
    rfm['RFM_Segment'] = (
        rfm['R_Score'].astype(str) + 
        rfm['F_Score'].astype(str) + 
        rfm['M_Score'].astype(str)
    )
    
    # Merge back to transactions
    df = df.merge(
        rfm[['CustomerID', 'RFM_Segment', 'R_Score', 'F_Score', 'M_Score']], 
        on='CustomerID', 
        how='left'
    )
    
    return df


def save_cleaned_data(df: pd.DataFrame) -> None:
    """
    Save cleaned data to data/processed/
    
    Args:
        df: Cleaned transactions DataFrame
    """
    processed_dir = get_project_root() / "data" / "processed"
    processed_dir.mkdir(parents=True, exist_ok=True)
    
    output_path = processed_dir / "transactions_clean.csv"
    df.to_csv(output_path, index=False)
    
    print(f"\n✓ Saved cleaned data to {output_path}")


def load_cleaned_transactions() -> pd.DataFrame:
    """
    Load cleaned transactions from data/processed/
    
    Returns:
        Cleaned transactions DataFrame
        
    Raises:
        FileNotFoundError: If cleaned data doesn't exist
    """
    processed_path = get_project_root() / "data" / "processed" / "transactions_clean.csv"
    
    if not processed_path.exists():
        raise FileNotFoundError(
            f"Cleaned data not found at {processed_path}. "
            "Run data cleaning first."
        )
    
    df = pd.read_csv(processed_path, parse_dates=['InvoiceDate'])
    return df


def main():
    """Main data loading and cleaning script."""
    print("=" * 70)
    print("DATA CLEANING")
    print("=" * 70)
    print()
    
    # Load raw data
    print("Loading raw transactions...")
    df_raw = load_raw_transactions()
    print(f"✓ Loaded {len(df_raw):,} raw transactions")
    print()
    
    # Clean data
    print("Cleaning transactions...")
    df_clean, stats = clean_transactions(df_raw, verbose=True)
    print()
    
    # Add RFM segments
    print("Adding RFM segments...")
    df_clean = add_rfm_segments(df_clean)
    print(f"✓ Added RFM segments ({df_clean['RFM_Segment'].nunique()} unique segments)")
    print()
    
    # Save cleaned data
    save_cleaned_data(df_clean)
    print()
    
    print("=" * 70)
    print("✓ DATA CLEANING COMPLETE")
    print("=" * 70)


if __name__ == '__main__':
    main()
