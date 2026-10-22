"""
Revenue decomposition using LMDI (Log-Mean Divisia Index) method.

This module implements the decomposition:
    Revenue = Customers × Frequency × Basket
    
Where:
- Customers: Number of unique customers
- Frequency: Orders per customer
- Basket: Revenue per order

The LMDI method ensures:
1. Exact decomposition (sum of effects = total gap)
2. Path independence (order of factors doesn't matter)
3. No residual term

References:
- Ang, B. W. (2004). Decomposition analysis for policymaking in energy. 
  Energy Policy, 32(9), 1131-1139.
- Shorrocks, A. F. (2013). Decomposition procedures for distributional analysis. 
  Journal of Economic Inequality, 11(1), 99-126.
"""

from typing import Dict, Optional, Tuple
import pandas as pd
import numpy as np
from scipy.special import xlogy


def logmean(a: float, b: float, eps: float = 1e-10) -> float:
    """
    Calculate logarithmic mean of two positive numbers.
    
    The logarithmic mean is defined as:
        L(a, b) = (a - b) / ln(a / b)  if a ≠ b
        L(a, a) = a                     if a = b
    
    Args:
        a: First value (must be positive)
        b: Second value (must be positive)
        eps: Small value to check equality (default: 1e-10)
        
    Returns:
        Logarithmic mean of a and b
        
    Raises:
        ValueError: If a or b is not positive
    """
    if a <= 0 or b <= 0:
        raise ValueError(f"logmean requires positive values, got a={a}, b={b}")
    
    if abs(a - b) < eps:
        return a
    
    return (a - b) / np.log(a / b)


def group_factors(df: pd.DataFrame) -> Dict[str, float]:
    """
    Calculate the three factors for a group: customers, frequency, basket.
    
    Formula:
        Revenue = Customers × Frequency × Basket
        
    Where:
        Customers = unique CustomerID count
        Frequency = total orders / unique customers
        Basket = total revenue / total orders
    
    Args:
        df: DataFrame with columns CustomerID, Invoice, Revenue
        
    Returns:
        Dictionary with keys: revenue, customers, frequency, basket
    """
    if len(df) == 0:
        return {
            'revenue': 0.0,
            'customers': 0.0,
            'frequency': 0.0,
            'basket': 0.0
        }
    
    revenue = df['Revenue'].sum()
    customers = df['CustomerID'].nunique()
    orders = df['Invoice'].nunique()
    
    # Avoid division by zero
    frequency = orders / customers if customers > 0 else 0.0
    basket = revenue / orders if orders > 0 else 0.0
    
    return {
        'revenue': revenue,
        'customers': float(customers),
        'frequency': frequency,
        'basket': basket
    }


def decompose(
    factors_a: Dict[str, float], 
    factors_b: Dict[str, float]
) -> pd.Series:
    """
    Decompose revenue difference between two groups using LMDI method.
    
    The decomposition formula:
        ΔR = R_b - R_a = Δcustomers + Δfrequency + Δbasket
        
    Where:
        Δk = L(R_a, R_b) × ln(f_b[k] / f_a[k])
        
    And L(R_a, R_b) is the logarithmic mean.
    
    Args:
        factors_a: Factors dict for group A (from group_factors)
        factors_b: Factors dict for group B (from group_factors)
        
    Returns:
        Series with keys: effect_customers, effect_frequency, effect_basket, total_gap
    """
    R_a = factors_a['revenue']
    R_b = factors_b['revenue']
    
    # Handle edge cases
    if R_a == 0 and R_b == 0:
        return pd.Series({
            'effect_customers': 0.0,
            'effect_frequency': 0.0,
            'effect_basket': 0.0,
            'total_gap': 0.0
        })
    
    if R_a == 0 or R_b == 0:
        # If one is zero, use simple difference
        # (LMDI not well-defined for zero values)
        return pd.Series({
            'effect_customers': np.nan,
            'effect_frequency': np.nan,
            'effect_basket': np.nan,
            'total_gap': R_b - R_a
        })
    
    # Calculate logarithmic mean
    L_R = logmean(R_a, R_b)
    
    # Calculate effects for each factor
    effects = {}
    
    for factor in ['customers', 'frequency', 'basket']:
        f_a = factors_a[factor]
        f_b = factors_b[factor]
        
        if f_a <= 0 or f_b <= 0:
            effects[f'effect_{factor}'] = np.nan
        else:
            effects[f'effect_{factor}'] = L_R * np.log(f_b / f_a)
    
    effects['total_gap'] = R_b - R_a
    
    return pd.Series(effects)


def decompose_shapley_two_factor(
    factors_a: Dict[str, float],
    factors_b: Dict[str, float]
) -> pd.Series:
    """
    Shapley decomposition for N × ARPU (2-factor comparison).
    
    This provides an alternative decomposition:
        Revenue = N × ARPU
        
    Where:
        N = Customers
        ARPU = Revenue per customer = Frequency × Basket
        
    The Shapley value provides a unique decomposition that is:
    - Symmetric
    - Efficient (sum equals total gap)
    - Additive
    
    Args:
        factors_a: Factors dict for group A
        factors_b: Factors dict for group B
        
    Returns:
        Series with keys: shapley_customers, shapley_arpu, total_gap
    """
    R_a = factors_a['revenue']
    R_b = factors_b['revenue']
    
    N_a = factors_a['customers']
    N_b = factors_b['customers']
    
    # ARPU = Frequency × Basket
    ARPU_a = factors_a['frequency'] * factors_a['basket']
    ARPU_b = factors_b['frequency'] * factors_b['basket']
    
    # Handle edge cases
    if R_a == 0 and R_b == 0:
        return pd.Series({
            'shapley_customers': 0.0,
            'shapley_arpu': 0.0,
            'total_gap': 0.0
        })
    
    # Shapley value calculation
    # Effect of N: average of marginal contributions
    # Path 1: Change N first, then ARPU
    path1_N = (N_b - N_a) * ARPU_a
    # Path 2: Change ARPU first, then N
    path2_N = (N_b - N_a) * ARPU_b
    
    shapley_N = (path1_N + path2_N) / 2
    
    # Effect of ARPU
    path1_ARPU = (ARPU_b - ARPU_a) * N_b
    path2_ARPU = (ARPU_b - ARPU_a) * N_a
    
    shapley_ARPU = (path1_ARPU + path2_ARPU) / 2
    
    return pd.Series({
        'shapley_customers': shapley_N,
        'shapley_arpu': shapley_ARPU,
        'total_gap': R_b - R_a
    })


def decompose_all_pairs(
    df: pd.DataFrame,
    group_col: str,
    reference: Optional[str] = None
) -> pd.DataFrame:
    """
    Decompose revenue differences for all group pairs (or vs reference).
    
    Args:
        df: Cleaned transactions DataFrame
        group_col: Column name to group by (e.g., 'Country', 'RFM_Segment')
        reference: Optional reference group. If None, compare all pairs.
                   If specified, compare all groups vs reference.
                   
    Returns:
        DataFrame with columns:
        - group_a, group_b
        - revenue_a, revenue_b, total_gap
        - effect_customers, effect_frequency, effect_basket
        - pct_customers, pct_frequency, pct_basket (contribution percentages)
        - shapley_customers, shapley_arpu (alternative decomposition)
    """
    results = []
    
    groups = df[group_col].unique()
    
    if reference is not None:
        # Compare all groups vs reference
        if reference not in groups:
            raise ValueError(f"Reference group '{reference}' not found in {group_col}")
        
        pairs = [(reference, g) for g in groups if g != reference]
    else:
        # Compare all pairs
        pairs = [(g1, g2) for i, g1 in enumerate(groups) 
                 for g2 in groups[i+1:]]
    
    for group_a, group_b in pairs:
        df_a = df[df[group_col] == group_a]
        df_b = df[df[group_col] == group_b]
        
        factors_a = group_factors(df_a)
        factors_b = group_factors(df_b)
        
        # LMDI decomposition
        effects = decompose(factors_a, factors_b)
        
        # Shapley decomposition
        shapley = decompose_shapley_two_factor(factors_a, factors_b)
        
        # Calculate percentage contributions
        total_gap = effects['total_gap']
        
        if abs(total_gap) > 1e-10:
            pct_customers = 100 * effects['effect_customers'] / abs(total_gap)
            pct_frequency = 100 * effects['effect_frequency'] / abs(total_gap)
            pct_basket = 100 * effects['effect_basket'] / abs(total_gap)
        else:
            pct_customers = np.nan
            pct_frequency = np.nan
            pct_basket = np.nan
        
        results.append({
            'group_a': group_a,
            'group_b': group_b,
            'revenue_a': factors_a['revenue'],
            'revenue_b': factors_b['revenue'],
            'customers_a': factors_a['customers'],
            'customers_b': factors_b['customers'],
            'frequency_a': factors_a['frequency'],
            'frequency_b': factors_b['frequency'],
            'basket_a': factors_a['basket'],
            'basket_b': factors_b['basket'],
            'total_gap': total_gap,
            'effect_customers': effects['effect_customers'],
            'effect_frequency': effects['effect_frequency'],
            'effect_basket': effects['effect_basket'],
            'pct_customers': pct_customers,
            'pct_frequency': pct_frequency,
            'pct_basket': pct_basket,
            'shapley_customers': shapley['shapley_customers'],
            'shapley_arpu': shapley['shapley_arpu'],
        })
    
    return pd.DataFrame(results)


def validate_decomposition(
    effect_customers: float,
    effect_frequency: float,
    effect_basket: float,
    total_gap: float,
    tolerance: float = 1e-6
) -> bool:
    """
    Validate that decomposition is exact: sum of effects equals total gap.
    
    Args:
        effect_customers: Customer effect
        effect_frequency: Frequency effect
        effect_basket: Basket effect
        total_gap: Total revenue gap
        tolerance: Numerical tolerance for equality check
        
    Returns:
        True if decomposition is valid (sum ≈ gap), False otherwise
    """
    if np.isnan([effect_customers, effect_frequency, effect_basket]).any():
        return False
    
    sum_effects = effect_customers + effect_frequency + effect_basket
    
    return np.abs(sum_effects - total_gap) < tolerance
