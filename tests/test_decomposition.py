"""
Tests for decomposition module.

Tests verify:
1. Exactness: sum of effects equals total gap
2. Symmetry: decompose(a, b) = -decompose(b, a)
3. Identity: decompose(a, a) = 0
4. Edge cases: empty groups, zero revenue, etc.
"""

import pytest
import pandas as pd
import numpy as np
from hypothesis import given, strategies as st, settings

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from decomposition import (
    logmean,
    group_factors,
    decompose,
    decompose_shapley_two_factor,
    decompose_all_pairs,
    validate_decomposition
)


class TestLogmean:
    """Tests for logarithmic mean function."""
    
    def test_logmean_equal_values(self):
        """Test that logmean(a, a) = a."""
        assert np.isclose(logmean(5.0, 5.0), 5.0)
        assert np.isclose(logmean(100.0, 100.0), 100.0)
    
    def test_logmean_different_values(self):
        """Test logmean with different values."""
        # Known value: L(2, 8) = (8-2)/ln(8/2) ≈ 4.328
        result = logmean(2.0, 8.0)
        assert np.isclose(result, 4.328, atol=0.001)
    
    def test_logmean_symmetry(self):
        """Test that logmean(a, b) = logmean(b, a)."""
        assert np.isclose(logmean(3.0, 7.0), logmean(7.0, 3.0))
    
    def test_logmean_negative_raises(self):
        """Test that negative values raise ValueError."""
        with pytest.raises(ValueError):
            logmean(-1.0, 5.0)
        with pytest.raises(ValueError):
            logmean(5.0, -1.0)
        with pytest.raises(ValueError):
            logmean(0.0, 5.0)


class TestGroupFactors:
    """Tests for group_factors function."""
    
    def test_group_factors_simple(self):
        """Test basic group_factors calculation."""
        df = pd.DataFrame({
            'CustomerID': [1, 1, 2, 2],
            'Invoice': ['A', 'A', 'B', 'C'],
            'Revenue': [10, 20, 15, 25]
        })
        
        factors = group_factors(df)
        
        assert factors['revenue'] == 70.0
        assert factors['customers'] == 2.0
        assert factors['frequency'] == 3.0 / 2.0  # 3 orders / 2 customers
        assert factors['basket'] == 70.0 / 3.0    # 70 revenue / 3 orders
    
    def test_group_factors_empty(self):
        """Test group_factors with empty DataFrame."""
        df = pd.DataFrame(columns=['CustomerID', 'Invoice', 'Revenue'])
        
        factors = group_factors(df)
        
        assert factors['revenue'] == 0.0
        assert factors['customers'] == 0.0
        assert factors['frequency'] == 0.0
        assert factors['basket'] == 0.0


class TestDecompose:
    """Tests for decompose function."""
    
    def test_decompose_exactness(self):
        """Test that sum of effects equals total gap."""
        factors_a = {
            'revenue': 1000.0,
            'customers': 10.0,
            'frequency': 5.0,
            'basket': 20.0
        }
        
        factors_b = {
            'revenue': 1500.0,
            'customers': 15.0,
            'frequency': 5.0,
            'basket': 20.0
        }
        
        effects = decompose(factors_a, factors_b)
        
        sum_effects = (
            effects['effect_customers'] + 
            effects['effect_frequency'] + 
            effects['effect_basket']
        )
        
        assert np.isclose(sum_effects, effects['total_gap'], atol=1e-6)
        assert np.isclose(effects['total_gap'], 500.0)
    
    def test_decompose_symmetry(self):
        """Test that decompose(a, b) = -decompose(b, a)."""
        factors_a = {
            'revenue': 800.0,
            'customers': 20.0,
            'frequency': 2.0,
            'basket': 20.0
        }
        
        factors_b = {
            'revenue': 1200.0,
            'customers': 30.0,
            'frequency': 2.0,
            'basket': 20.0
        }
        
        effects_ab = decompose(factors_a, factors_b)
        effects_ba = decompose(factors_b, factors_a)
        
        assert np.isclose(
            effects_ab['effect_customers'], 
            -effects_ba['effect_customers'],
            atol=1e-6
        )
        assert np.isclose(
            effects_ab['effect_frequency'], 
            -effects_ba['effect_frequency'],
            atol=1e-6
        )
        assert np.isclose(
            effects_ab['effect_basket'], 
            -effects_ba['effect_basket'],
            atol=1e-6
        )
    
    def test_decompose_identity(self):
        """Test that decompose(a, a) = 0."""
        factors = {
            'revenue': 1000.0,
            'customers': 50.0,
            'frequency': 2.0,
            'basket': 10.0
        }
        
        effects = decompose(factors, factors)
        
        assert np.isclose(effects['effect_customers'], 0.0, atol=1e-10)
        assert np.isclose(effects['effect_frequency'], 0.0, atol=1e-10)
        assert np.isclose(effects['effect_basket'], 0.0, atol=1e-10)
        assert np.isclose(effects['total_gap'], 0.0, atol=1e-10)
    
    def test_decompose_zero_revenue(self):
        """Test decompose with zero revenue cases."""
        factors_zero = {
            'revenue': 0.0,
            'customers': 0.0,
            'frequency': 0.0,
            'basket': 0.0
        }
        
        factors_nonzero = {
            'revenue': 500.0,
            'customers': 10.0,
            'frequency': 5.0,
            'basket': 10.0
        }
        
        # Both zero
        effects = decompose(factors_zero, factors_zero)
        assert effects['total_gap'] == 0.0
        
        # One zero (should handle gracefully)
        effects = decompose(factors_zero, factors_nonzero)
        assert effects['total_gap'] == 500.0


class TestDecomposeShapley:
    """Tests for Shapley decomposition."""
    
    def test_shapley_exactness(self):
        """Test that Shapley decomposition is exact."""
        factors_a = {
            'revenue': 1000.0,
            'customers': 50.0,
            'frequency': 2.0,
            'basket': 10.0
        }
        
        factors_b = {
            'revenue': 1500.0,
            'customers': 60.0,
            'frequency': 2.5,
            'basket': 10.0
        }
        
        shapley = decompose_shapley_two_factor(factors_a, factors_b)
        
        sum_effects = shapley['shapley_customers'] + shapley['shapley_arpu']
        
        assert np.isclose(sum_effects, shapley['total_gap'], atol=1e-6)
        assert np.isclose(shapley['total_gap'], 500.0)
    
    def test_shapley_symmetry(self):
        """Test Shapley symmetry."""
        factors_a = {
            'revenue': 800.0,
            'customers': 40.0,
            'frequency': 2.0,
            'basket': 10.0
        }
        
        factors_b = {
            'revenue': 1200.0,
            'customers': 50.0,
            'frequency': 2.4,
            'basket': 10.0
        }
        
        shapley_ab = decompose_shapley_two_factor(factors_a, factors_b)
        shapley_ba = decompose_shapley_two_factor(factors_b, factors_a)
        
        assert np.isclose(
            shapley_ab['shapley_customers'],
            -shapley_ba['shapley_customers'],
            atol=1e-6
        )


class TestDecomposeAllPairs:
    """Tests for decompose_all_pairs function."""
    
    def test_decompose_all_pairs_basic(self):
        """Test basic decompose_all_pairs functionality."""
        df = pd.DataFrame({
            'CustomerID': [1, 1, 2, 2, 3, 3],
            'Invoice': ['A', 'A', 'B', 'B', 'C', 'C'],
            'Revenue': [10, 20, 15, 25, 30, 10],
            'Country': ['UK', 'UK', 'UK', 'UK', 'FR', 'FR']
        })
        
        results = decompose_all_pairs(df, group_col='Country')
        
        assert len(results) == 1  # Only UK vs FR
        assert results.iloc[0]['group_a'] == 'UK'
        assert results.iloc[0]['group_b'] == 'FR'
        
        # Check that decomposition is exact
        row = results.iloc[0]
        assert validate_decomposition(
            row['effect_customers'],
            row['effect_frequency'],
            row['effect_basket'],
            row['total_gap']
        )
    
    def test_decompose_all_pairs_with_reference(self):
        """Test decompose_all_pairs with reference group."""
        df = pd.DataFrame({
            'CustomerID': list(range(10)),
            'Invoice': list(range(10)),
            'Revenue': [100] * 10,
            'Country': ['UK'] * 4 + ['FR'] * 3 + ['DE'] * 3
        })
        
        results = decompose_all_pairs(df, group_col='Country', reference='UK')
        
        assert len(results) == 2  # UK vs FR, UK vs DE
        assert all(results['group_a'] == 'UK')


class TestValidateDecomposition:
    """Tests for validate_decomposition function."""
    
    def test_validate_exact_decomposition(self):
        """Test validation of exact decomposition."""
        assert validate_decomposition(100, 200, 200, 500, tolerance=1e-6) == True
        assert validate_decomposition(100, 200, 201, 500, tolerance=1e-6) == False
    
    def test_validate_with_nan(self):
        """Test validation with NaN values."""
        assert validate_decomposition(np.nan, 200, 200, 500) == False
        assert validate_decomposition(100, np.nan, 200, 500) == False


@settings(max_examples=50, deadline=None)
@given(
    customers_a=st.integers(min_value=1, max_value=1000),
    customers_b=st.integers(min_value=1, max_value=1000),
    frequency_a=st.floats(min_value=1.0, max_value=10.0),
    frequency_b=st.floats(min_value=1.0, max_value=10.0),
    basket_a=st.floats(min_value=1.0, max_value=100.0),
    basket_b=st.floats(min_value=1.0, max_value=100.0),
)
def test_decompose_property_exactness(
    customers_a, customers_b, 
    frequency_a, frequency_b,
    basket_a, basket_b
):
    """Property-based test: decomposition is always exact."""
    revenue_a = customers_a * frequency_a * basket_a
    revenue_b = customers_b * frequency_b * basket_b
    
    factors_a = {
        'revenue': revenue_a,
        'customers': float(customers_a),
        'frequency': frequency_a,
        'basket': basket_a
    }
    
    factors_b = {
        'revenue': revenue_b,
        'customers': float(customers_b),
        'frequency': frequency_b,
        'basket': basket_b
    }
    
    effects = decompose(factors_a, factors_b)
    
    # Check exactness
    sum_effects = (
        effects['effect_customers'] + 
        effects['effect_frequency'] + 
        effects['effect_basket']
    )
    
    assert np.isclose(sum_effects, effects['total_gap'], rtol=1e-5, atol=1e-8)


@settings(max_examples=50, deadline=None)
@given(
    customers=st.integers(min_value=1, max_value=1000),
    frequency=st.floats(min_value=1.0, max_value=10.0),
    basket=st.floats(min_value=1.0, max_value=100.0),
)
def test_decompose_property_symmetry(customers, frequency, basket):
    """Property-based test: decomposition is symmetric."""
    revenue_a = customers * frequency * basket
    
    # Create slightly different group B
    revenue_b = revenue_a * 1.5
    customers_b = int(customers * 1.2)
    frequency_b = frequency * 1.1
    basket_b = revenue_b / (customers_b * frequency_b)
    
    factors_a = {
        'revenue': revenue_a,
        'customers': float(customers),
        'frequency': frequency,
        'basket': basket
    }
    
    factors_b = {
        'revenue': revenue_b,
        'customers': float(customers_b),
        'frequency': frequency_b,
        'basket': basket_b
    }
    
    effects_ab = decompose(factors_a, factors_b)
    effects_ba = decompose(factors_b, factors_a)
    
    # Check symmetry
    assert np.isclose(
        effects_ab['effect_customers'],
        -effects_ba['effect_customers'],
        rtol=1e-5,
        atol=1e-8
    )
