"""
Utility functions for retail revenue decomposition analysis.
"""

from pathlib import Path
from typing import Union
import pandas as pd
import numpy as np


def get_project_root() -> Path:
    """Get project root directory."""
    return Path(__file__).parent.parent


def format_currency(amount: float, currency: str = 'GBP', decimals: int = 2) -> str:
    """
    Format amount as currency string.
    
    Args:
        amount: Numeric amount
        currency: Currency code (default: 'GBP')
        decimals: Number of decimal places
        
    Returns:
        Formatted currency string
    """
    symbol = {'GBP': '£', 'USD': '$', 'EUR': '€', 'IDR': 'Rp'}.get(currency, currency)
    
    if abs(amount) >= 1_000_000:
        return f"{symbol}{amount/1_000_000:.{decimals}f}M"
    elif abs(amount) >= 1_000:
        return f"{symbol}{amount/1_000:.{decimals}f}K"
    else:
        return f"{symbol}{amount:.{decimals}f}"


def format_number(num: Union[int, float], decimals: int = 0) -> str:
    """
    Format number with thousand separators.
    
    Args:
        num: Number to format
        decimals: Number of decimal places
        
    Returns:
        Formatted number string
    """
    if decimals == 0:
        return f"{int(num):,}"
    else:
        return f"{num:,.{decimals}f}"


def format_percentage(value: float, decimals: int = 1) -> str:
    """
    Format value as percentage string.
    
    Args:
        value: Value to format (e.g., 0.25 for 25%)
        decimals: Number of decimal places
        
    Returns:
        Formatted percentage string
    """
    return f"{value:.{decimals}f}%"


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """
    Safely divide two numbers, returning default if denominator is zero.
    
    Args:
        numerator: Numerator
        denominator: Denominator
        default: Value to return if denominator is zero
        
    Returns:
        Division result or default
    """
    if denominator == 0 or np.isnan(denominator):
        return default
    return numerator / denominator


def detect_outliers_iqr(
    series: pd.Series, 
    multiplier: float = 1.5
) -> pd.Series:
    """
    Detect outliers using Interquartile Range (IQR) method.
    
    Args:
        series: Numeric series
        multiplier: IQR multiplier (default: 1.5 for standard outlier detection)
        
    Returns:
        Boolean series indicating outliers (True = outlier)
    """
    Q1 = series.quantile(0.25)
    Q3 = series.quantile(0.75)
    IQR = Q3 - Q1
    
    lower_bound = Q1 - multiplier * IQR
    upper_bound = Q3 + multiplier * IQR
    
    return (series < lower_bound) | (series > upper_bound)


def retail_date_range(
    start: Union[str, pd.Timestamp], 
    end: Union[str, pd.Timestamp],
    freq: str = 'D'
) -> pd.DatetimeIndex:
    """
    Generate date range for retail analysis.
    
    Args:
        start: Start date
        end: End date
        freq: Frequency ('D' for daily, 'W' for weekly, 'M' for monthly)
        
    Returns:
        DatetimeIndex
    """
    return pd.date_range(start=start, end=end, freq=freq)


def summarize_dataframe(df: pd.DataFrame, name: str = "DataFrame") -> None:
    """
    Print summary statistics for a DataFrame.
    
    Args:
        df: DataFrame to summarize
        name: Name for the DataFrame (for display)
    """
    print(f"\n{name} Summary:")
    print(f"  Shape: {df.shape[0]:,} rows × {df.shape[1]} columns")
    print(f"  Memory: {df.memory_usage(deep=True).sum() / 1024**2:.2f} MB")
    print(f"  Columns: {', '.join(df.columns.tolist())}")
    
    # Missing values
    missing = df.isnull().sum()
    if missing.sum() > 0:
        print(f"\n  Missing values:")
        for col, count in missing[missing > 0].items():
            print(f"    {col}: {count:,} ({100*count/len(df):.1f}%)")
    else:
        print(f"  No missing values")
