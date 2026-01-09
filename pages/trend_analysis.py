"""
Trend Analysis Page
Multi-year financial trend analysis and forecasting
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from services.trend_analyzer import TrendAnalyzer

def show():
    """Main trend analysis page"""
    
    st.title("📈 Trend Analysis & Forecasting")
    st.markdown("Multi-year trend analysis with CAGR and predictions")
    
    # Check if we have data
    has_bs = 'balance_sheet_categorized' in st.session_state
    has_pl = 'profit_loss_categorized' in st.session_state
    has_cf = 'cashflow_categorized' in st.session_state
    
    if not (has_bs or has_pl or has_cf):
        st.warning("⚠️ Please extract financial data first!")
        st.info("Extract at least one: Balance Sheet, Profit & Loss, or Cash Flow")
        return
    
    # Initialize analyzer
    analyzer = TrendAnalyzer()
    
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Balance Sheet Trends",
        "💰 P&L Trends",
        "💵 Cash Flow Trends",
        "📈 Overall Comparison"
    ])
    
    with tab1:
        if has_bs:
            show_balance_sheet_trends(analyzer, st.session_state['balance_sheet_categorized'])
        else:
            st.info("ℹ️ No Balance Sheet data available")
    
    with tab2:
        if has_pl:
            show_pl_trends(analyzer, st.session_state['profit_loss_categorized'])
        else:
            st.info("ℹ️ No P&L data available")
    
    with tab3:
        if has_cf:
            show_cashflow_trends(analyzer, st.session_state['cashflow_categorized'])
        else:
            st.info("ℹ️ No Cash Flow data available")
    
    with tab4:
        if has_bs and has_pl and has_cf:
            show_overall_comparison(analyzer)
        else:
            st.info("ℹ️ Need all three statements for overall comparison")

def show_balance_sheet_trends(analyzer, balance_sheet):
    """Show balance sheet trends"""
    
    st.markdown("### 📊 Balance Sheet Trend Analysis")
    
    with st.spinner("Analyzing trends..."):
        results = analyzer.analyze_balance_sheet_trends(balance_sheet)
    
    if 'error' in results:
        st.error(f"❌ {results['error']}")
        return
    
    trends = results['trends']
    years = results['years']
    
    # Summary metrics
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Years Analyzed", len(years))
    
    with col2:
        if 'Current Assets' in trends:
            cagr = trends['Current Assets']['cagr']
            st.metric("Assets CAGR", f"{cagr:.2f}%")
    
    with col3:
        if 'Total Equity' in trends:
            cagr = trends['Total Equity']['cagr']
            st.metric("Equity CAGR", f"{cagr:.2f}%")
    
    # Trend charts
    for category, data in trends.items():
        with st.expander(f"📊 {category}"):
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Latest Value", f"₹{data['latest_value']:,.0f} Cr")
            
            with col2:
                st.metric("CAGR", f"{data['cagr']:.2f}%")
            
            with col3:
                st.metric("YoY Change", f"{data['change_from_previous']:.2f}%")
            
            # Trend direction
            trend = data['trend']
            if trend == 'Increasing':
                st.success(f"📈 Trend: {trend}")
            elif trend == 'Decreasing':
                st.error(f"📉 Trend: {trend}")
            else:
                st.info(f"📊 Trend: {trend}")
            
            # Line chart
            fig = go.Figure()
            
            # Historical data
            fig.add_trace(go.Scatter(
                x=data['years'],
                y=data['historical_values'],
                mode='lines+markers',
                name='Historical',
                line=dict(color='#667eea', width=3),
                marker=dict(size=10)
            ))
            
            # Prediction
            next_year = f"FY{int(years[-1][2:]) + 1}"
            fig.add_trace(go.Scatter(
                x=[years[-1], next_year],
                y=[data['historical_values'][-1], data['prediction']],
                mode='lines+markers',
                name='Forecast',
                line=dict(color='#f5576c', width=3, dash='dash'),
                marker=dict(size=10, symbol='star')
            ))
            
            fig.update_layout(
                title=f"{category} Trend",
                xaxis_title="Year",
                yaxis_title="Amount (₹ Cr)",
                height=400
            )
            
            st.plotly_chart(fig, use_container_width=True)

def show_pl_trends(analyzer, profit_loss):
    """Show P&L trends"""
    
    st.markdown("### 💰 Profit & Loss Trend Analysis")
    
    with st.spinner("Analyzing trends..."):
        results = analyzer.analyze_pl_trends(profit_loss)
    
    if 'error' in results:
        st.error(f"❌ {results['error']}")
        return
    
    trends = results['trends']
    years = results['years']
    
    # Summary
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if 'Total Income' in trends:
            cagr = trends['Total Income']['cagr']
            st.metric("Revenue CAGR", f"{cagr:.2f}%")
    
    with col2:
        if 'Total Expenses' in trends:
            cagr = trends['Total Expenses']['cagr']
            st.metric("Expenses CAGR", f"{cagr:.2f}%")
    
    with col3:
        if 'Profit After Tax' in trends:
            cagr = trends['Profit After Tax']['cagr']
            st.metric("Profit CAGR", f"{cagr:.2f}%")
    
    # Charts
    for category, data in trends.items():
        with st.expander(f"💰 {category}"):
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Latest", f"₹{data['latest_value']:,.0f} Cr")
            
            with col2:
                st.metric("CAGR", f"{data['cagr']:.2f}%")
            
            with col3:
                st.metric("YoY Change", f"{data['change_from_previous']:.2f}%")
            
            # Chart
            fig = go.Figure()
            
            fig.add_trace(go.Scatter(
                x=data['years'],
                y=data['historical_values'],
                mode='lines+markers',
                name='Historical',
                line=dict(color='#28a745', width=3),
                marker=dict(size=10)
            ))
            
            next_year = f"FY{int(years[-1][2:]) + 1}"
            fig.add_trace(go.Scatter(
                x=[years[-1], next_year],
                y=[data['historical_values'][-1], data['prediction']],
                mode='lines+markers',
                name='Forecast',
                line=dict(color='#ffc107', width=3, dash='dash'),
                marker=dict(size=10, symbol='star')
            ))
            
            fig.update_layout(
                title=f"{category} Trend",
                xaxis_title="Year",
                yaxis_title="Amount (₹ Cr)",
                height=400
            )
            
            st.plotly_chart(fig, use_container_width=True)

def show_cashflow_trends(analyzer, cashflow):
    """Show cash flow trends"""
    
    st.markdown("### 💵 Cash Flow Trend Analysis")
    
    with st.spinner("Analyzing trends..."):
        results = analyzer.analyze_cashflow_trends(cashflow)
    
    if 'error' in results:
        st.error(f"❌ {results['error']}")
        return
    
    trends = results['trends']
    years = results['years']
    
    # Charts
    for category, data in trends.items():
        with st.expander(f"💵 {category}"):
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Latest", f"₹{data['latest_value']:,.0f} Cr")
            
            with col2:
                st.metric("CAGR", f"{data['cagr']:.2f}%")
            
            with col3:
                st.metric("Trend", data['trend'])
            
            # Chart
            fig = go.Figure()
            
            fig.add_trace(go.Bar(
                x=data['years'],
                y=data['historical_values'],
                name='Historical',
                marker_color='#17a2b8'
            ))
            
            fig.update_layout(
                title=f"{category} Trend",
                xaxis_title="Year",
                yaxis_title="Amount (₹ Cr)",
                height=400
            )
            
            st.plotly_chart(fig, use_container_width=True)

def show_overall_comparison(analyzer):
    """Show overall comparison"""
    
    st.markdown("### 📈 Overall Financial Trends")
    
    with st.spinner("Comparing all metrics..."):
        results = analyzer.compare_all_metrics(
            st.session_state['balance_sheet_categorized'],
            st.session_state['profit_loss_categorized'],
            st.session_state['cashflow_categorized']
        )
    
    summary = results['summary']
    
    # Top performers
    col1, col2 = st.columns(2)
    
    with col1:
        fastest = summary['fastest_growing']
        if fastest:
            st.success(f"🚀 **Fastest Growing**: {fastest['category']}")
            st.metric("CAGR", f"{fastest['cagr']:.2f}%")
    
    with col2:
        slowest = summary['slowest_growing']
        if slowest:
            st.warning(f"📉 **Slowest Growing**: {slowest['category']}")
            st.metric("CAGR", f"{slowest['cagr']:.2f}%")
    
    # CAGR comparison chart
    st.markdown("#### 📊 CAGR Comparison Across All Metrics")
    
    cagr_df = pd.DataFrame(summary['all_cagrs'])
    
    fig = px.bar(
        cagr_df,
        x='category',
        y='cagr',
        color='type',
        title="CAGR by Category",
        labels={'cagr': 'CAGR (%)', 'category': 'Category', 'type': 'Statement Type'}
    )
    fig.update_layout(height=500)
    st.plotly_chart(fig, use_container_width=True)