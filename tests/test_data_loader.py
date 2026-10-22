"""
Tests for data_loader module.
"""

import pytest
import pandas as pd
import numpy as np

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from data_loader import clean_transactions, add_rfm_segments


class TestCleanTransactions:
    """Tests for clean_transactions function."""
    
    def test_clean_cancellations(self):
        """Test that cancelled invoices (starting with 'C') are removed."""
        df = pd.DataFrame({
            'Invoice': ['A123', 'C456', 'B789', 'C999'],
            'CustomerID': [1, 2, 3, 4],
            'Quantity': [5, 5, 5, 5],
            'UnitPrice': [10, 10, 10, 10]
        })
        
        df_clean, stats = clean_transactions(df, verbose=False)
        
        assert len(df_clean) == 2
        assert stats['cancelled_invoices'] == 2
        assert 'C456' not in df_clean['Invoice'].values
    
    def test_clean_missing_customer_id(self):
        """Test that rows with missing CustomerID are removed."""
        df = pd.DataFrame({
            'Invoice': ['A001', 'B002', 'D003'],
            'CustomerID': [1, np.nan, 3],
            'Quantity': [5, 5, 5],
            'UnitPrice': [10, 10, 10]
        })
        
        df_clean, stats = clean_transactions(df, verbose=False)
        
        assert len(df_clean) == 2
        assert stats['missing_customer_id'] == 1
        assert df_clean['CustomerID'].isna().sum() == 0
    
    def test_clean_bad_quantity(self):
        """Test that rows with Quantity <= 0 are removed."""
        df = pd.DataFrame({
            'Invoice': ['A001', 'B002', 'D003', 'E004'],
            'CustomerID': [1, 2, 3, 4],
            'Quantity': [5, 0, -2, 10],
            'UnitPrice': [10, 10, 10, 10]
        })
        
        df_clean, stats = clean_transactions(df, verbose=False)
        
        assert len(df_clean) == 2
        assert stats['quantity_lte_0'] == 2
        assert (df_clean['Quantity'] > 0).all()
    
    def test_clean_bad_unit_price(self):
        """Test that rows with UnitPrice <= 0 are removed."""
        df = pd.DataFrame({
            'Invoice': ['A001', 'B002', 'D003', 'E004'],
            'CustomerID': [1, 2, 3, 4],
            'Quantity': [5, 5, 5, 5],
            'UnitPrice': [10, 0, -5, 20]
        })
        
        df_clean, stats = clean_transactions(df, verbose=False)
        
        assert len(df_clean) == 2
        assert stats['unit_price_lte_0'] == 2
        assert (df_clean['UnitPrice'] > 0).all()
    
    def test_clean_adds_revenue(self):
        """Test that Revenue column is added correctly."""
        df = pd.DataFrame({
            'Invoice': ['A', 'B'],
            'CustomerID': [1, 2],
            'Quantity': [5, 10],
            'UnitPrice': [10, 20]
        })
        
        df_clean, stats = clean_transactions(df, verbose=False)
        
        assert 'Revenue' in df_clean.columns
        assert df_clean.iloc[0]['Revenue'] == 50
        assert df_clean.iloc[1]['Revenue'] == 200
    
    def test_clean_all_filters(self):
        """Test combined filtering."""
        df = pd.DataFrame({
            'Invoice': ['A', 'C123', 'B', 'D', 'E', 'F'],
            'CustomerID': [1, 2, np.nan, 4, 5, 6],
            'Quantity': [5, 5, 5, 0, 5, 5],
            'UnitPrice': [10, 10, 10, 10, -1, 15]
        })
        
        df_clean, stats = clean_transactions(df, verbose=False)
        
        # Only first and last rows should remain
        assert len(df_clean) == 2
        assert df_clean.iloc[0]['Invoice'] == 'A'
        assert df_clean.iloc[1]['Invoice'] == 'F'


class TestAddRFMSegments:
    """Tests for add_rfm_segments function."""
    
    def test_add_rfm_basic(self):
        """Test basic RFM segmentation."""
        dates = pd.date_range('2020-01-01', periods=10, freq='D')
        
        df = pd.DataFrame({
            'CustomerID': [1, 1, 2, 2, 3, 3, 4, 4, 5, 5],
            'Invoice': ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J'],
            'InvoiceDate': dates,
            'Revenue': [100, 200, 50, 50, 300, 300, 20, 20, 150, 150]
        })
        
        df_rfm = add_rfm_segments(df, quantiles=2)
        
        assert 'RFM_Segment' in df_rfm.columns
        assert 'R_Score' in df_rfm.columns
        assert 'F_Score' in df_rfm.columns
        assert 'M_Score' in df_rfm.columns
        
        # Check that segments are assigned to all rows
        assert df_rfm['RFM_Segment'].notna().all()
    
    def test_rfm_scores_range(self):
        """Test that RFM scores are in expected range."""
        dates = pd.date_range('2020-01-01', periods=20, freq='D')
        
        df = pd.DataFrame({
            'CustomerID': list(range(1, 11)) * 2,
            'Invoice': [f'INV{i}' for i in range(20)],
            'InvoiceDate': dates,
            'Revenue': np.random.uniform(10, 200, 20)
        })
        
        df_rfm = add_rfm_segments(df, quantiles=4)
        
        # Scores should be in range [1, 4] for quartiles
        assert df_rfm['R_Score'].between(1, 4).all()
        assert df_rfm['F_Score'].between(1, 4).all()
        assert df_rfm['M_Score'].between(1, 4).all()
