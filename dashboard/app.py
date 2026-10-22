"""
Streamlit Dashboard for Retail Revenue Decomposition Analysis

Run with: streamlit run dashboard/app.py
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px

from data_loader import load_cleaned_transactions
from decomposition import decompose_all_pairs, group_factors, decompose
from utils import format_currency, format_number, detect_outliers_iqr

# Page config
st.set_page_config(
    page_title="Revenue Decomposition Dashboard",
    page_icon="chart_with_upwards_trend",
    layout="wide"
)

st.title("Retail Revenue Decomposition Dashboard")
st.markdown("**Analisis dekomposisi pendapatan: Revenue = Customers × Frequency × Basket**")

# Sidebar
st.sidebar.header("Configuration")

# Check if data exists
data_path = Path(__file__).parent.parent / "data" / "processed" / "transactions_clean.csv"

if not data_path.exists():
    st.error("""
    **Data not found!**
    
    Please run data processing first:
    ```bash
    python src/download_data.py
    python src/data_loader.py
    ```
    
    Or simply run:
    ```bash
    make data
    ```
    """)
    st.stop()

# Load data with caching
@st.cache_data
def load_data():
    """Load cleaned transactions data"""
    df = load_cleaned_transactions()
    return df

try:
    df = load_data()
    st.sidebar.success(f"Loaded {len(df):,} transactions")
except Exception as e:
    st.error(f"Error loading data: {e}")
    st.stop()

# Sidebar: Grouping column selection
group_options = {
    'Country': 'Country',
    'RFM Segment': 'RFM_Segment'
}

group_col = st.sidebar.selectbox(
    "Group By",
    options=list(group_options.keys()),
    index=0
)
group_col_name = group_options[group_col]

# Get unique groups
groups = sorted(df[group_col_name].unique())

# Filter out groups with too few transactions
group_counts = df.groupby(group_col_name).size()
valid_groups = group_counts[group_counts >= 100].index.tolist()

if len(valid_groups) < 2:
    st.error("Not enough groups with sufficient data for comparison.")
    st.stop()

# Sidebar: Group selection
st.sidebar.subheader("Select Groups to Compare")

default_a = valid_groups[0] if 'United Kingdom' not in valid_groups else 'United Kingdom'
default_b = valid_groups[1] if len(valid_groups) > 1 else valid_groups[0]

group_a = st.sidebar.selectbox(
    "Group A (Reference)",
    options=valid_groups,
    index=valid_groups.index(default_a) if default_a in valid_groups else 0
)

group_b = st.sidebar.selectbox(
    "Group B (Comparison)",
    options=[g for g in valid_groups if g != group_a],
    index=0
)

# Sidebar: Outlier toggle
remove_outliers = st.sidebar.checkbox("Remove Outliers", value=False)

if remove_outliers:
    customer_revenue = df.groupby('CustomerID')['Revenue'].sum()
    outliers = detect_outliers_iqr(customer_revenue, multiplier=1.5)
    outlier_customers = customer_revenue[outliers].index.tolist()
    df = df[~df['CustomerID'].isin(outlier_customers)].copy()
    st.sidebar.info(f"Removed {len(outlier_customers):,} outlier customers")

# Main content
st.markdown("---")

# Metrics row
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Total Revenue", format_currency(df['Revenue'].sum()))

with col2:
    st.metric("Unique Customers", f"{df['CustomerID'].nunique():,}")

with col3:
    st.metric("Total Orders", f"{df['Invoice'].nunique():,}")

with col4:
    st.metric("Countries/Segments", f"{df[group_col_name].nunique():,}")

st.markdown("---")

# Decomposition analysis
st.header(f"Decomposition: {group_b} vs {group_a}")

# Filter data for selected groups
df_a = df[df[group_col_name] == group_a]
df_b = df[df[group_col_name] == group_b]

# Calculate factors
factors_a = group_factors(df_a)
factors_b = group_factors(df_b)

# Perform decomposition
decomp_results = decompose(factors_a, factors_b)

# Display group statistics
col1, col2 = st.columns(2)

with col1:
    st.subheader(f"{group_a} (Group A)")
    st.metric("Revenue", format_currency(factors_a['revenue']))
    st.metric("Customers", f"{int(factors_a['customers']):,}")
    st.metric("Frequency (orders/customer)", f"{factors_a['frequency']:.2f}")
    st.metric("Basket (revenue/order)", format_currency(factors_a['basket']))

with col2:
    st.subheader(f"{group_b} (Group B)")
    st.metric("Revenue", format_currency(factors_b['revenue']))
    st.metric("Customers", f"{int(factors_b['customers']):,}")
    st.metric("Frequency (orders/customer)", f"{factors_b['frequency']:.2f}")
    st.metric("Basket (revenue/order)", format_currency(factors_b['basket']))

st.markdown("---")

# Decomposition results
st.subheader("Decomposition Results")

total_gap = decomp_results['total_gap']
effect_customers = decomp_results['effect_customers']
effect_frequency = decomp_results['effect_frequency']
effect_basket = decomp_results['effect_basket']

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Total Gap",
        format_currency(total_gap),
        delta=f"{total_gap:+,.0f}"
    )

with col2:
    pct_c = 100 * effect_customers / abs(total_gap) if total_gap != 0 else 0
    st.metric(
        "Customers Effect",
        format_currency(effect_customers),
        delta=f"{pct_c:+.1f}%"
    )

with col3:
    pct_f = 100 * effect_frequency / abs(total_gap) if total_gap != 0 else 0
    st.metric(
        "Frequency Effect",
        format_currency(effect_frequency),
        delta=f"{pct_f:+.1f}%"
    )

with col4:
    pct_b = 100 * effect_basket / abs(total_gap) if total_gap != 0 else 0
    st.metric(
        "Basket Effect",
        format_currency(effect_basket),
        delta=f"{pct_b:+.1f}%"
    )

# Waterfall chart
st.subheader("Waterfall Chart: Revenue Decomposition")

labels = [f'{group_a} Revenue', 'Customers', 'Frequency', 'Basket', f'{group_b} Revenue']
values = [
    factors_a['revenue'] / 1000,
    effect_customers / 1000,
    effect_frequency / 1000,
    effect_basket / 1000,
    factors_b['revenue'] / 1000
]

fig = go.Figure(go.Waterfall(
    orientation="v",
    measure=["absolute", "relative", "relative", "relative", "total"],
    x=labels,
    y=values,
    text=[f"£{v:.1f}K" for v in values],
    textposition="outside",
    connector={"line": {"color": "rgb(63, 63, 63)"}},
))

fig.update_layout(
    title=f"Revenue Decomposition: {group_b} vs {group_a}",
    yaxis_title="Revenue (£ thousands)",
    showlegend=False,
    height=500
)

st.plotly_chart(fig, use_container_width=True)

# Contribution percentages
st.subheader("Factor Contributions")

contrib_data = pd.DataFrame({
    'Factor': ['Customers', 'Frequency', 'Basket'],
    'Absolute Effect (£)': [effect_customers, effect_frequency, effect_basket],
    'Percentage (%)': [
        abs(pct_c) if not np.isnan(pct_c) else 0,
        abs(pct_f) if not np.isnan(pct_f) else 0,
        abs(pct_b) if not np.isnan(pct_b) else 0
    ]
})

fig2 = px.bar(
    contrib_data,
    x='Factor',
    y='Percentage (%)',
    text='Percentage (%)',
    color='Factor',
    color_discrete_map={'Customers': 'steelblue', 'Frequency': 'orange', 'Basket': 'green'}
)

fig2.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
fig2.update_layout(
    title="Absolute Percentage Contribution of Each Factor",
    yaxis_title="Contribution (%)",
    showlegend=False,
    height=400
)

st.plotly_chart(fig2, use_container_width=True)

# Display table
st.dataframe(contrib_data, use_container_width=True)

# Interpretation
st.markdown("---")
st.subheader("Interpretation")

if abs(pct_c) > 60:
    st.success("""
    **'Customers' is the dominant factor** (>60% contribution).
    
    The revenue gap is primarily explained by the difference in **customer count**, 
    not by frequency or basket value differences.
    """)
elif abs(pct_c) > 40:
    st.warning("""
    **'Customers' is important but not dominant** (40-60% contribution).
    
    Customer count explains a significant portion, but frequency and basket also play a role.
    """)
else:
    st.error("""
    **'Customers' is NOT the dominant factor** (<40% contribution).
    
    Frequency and/or basket value differences explain more of the revenue gap than customer count.
    """)

# Footer
st.markdown("---")
st.caption("Dashboard for Retail Revenue Decomposition Analysis | Built with Streamlit")
