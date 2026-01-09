"""
Financial Ratios Dashboard
Auto-calculates 15+ financial ratios with color-coded assessments
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from services.ratio_calculator import RatioCalculator

def show():
    """Main financial ratios page"""
    
    st.title("📊 Financial Ratios Dashboard")
    st.markdown("Auto-calculate 15+ financial ratios with industry benchmarks")
    
    # Check if we have extracted data
    if 'balance_sheet_categorized' not in st.session_state or 'profit_loss_categorized' not in st.session_state:
        st.warning("⚠️ Please extract Balance Sheet and Profit & Loss data first!")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("📊 Go to Balance Sheet", type="primary"):
                st.info("👈 Click 'Balance Sheet' in the sidebar")
        with col2:
            if st.button("💰 Go to Profit & Loss", type="primary"):
                st.info("👈 Click 'Profit & Loss' in the sidebar")
        return
    
    # Calculate ratios
    calculator = RatioCalculator()
    
    with st.spinner("Calculating financial ratios..."):
        ratios = calculator.calculate_all_ratios(
            st.session_state['balance_sheet_categorized'],
            st.session_state['profit_loss_categorized']
        )
    
    if not ratios:
        st.error("❌ Could not calculate ratios. Please check your data.")
        return
    
    # Display ratios in tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 Overview", 
        "💧 Liquidity", 
        "💰 Profitability", 
        "⚖️ Leverage", 
        "⚡ Efficiency"
    ])
    
    with tab1:
        show_overview(ratios)
    
    with tab2:
        show_liquidity_ratios(ratios.get('liquidity', {}), ratios.get('assessments', {}))
    
    with tab3:
        show_profitability_ratios(ratios.get('profitability', {}), ratios.get('assessments', {}))
    
    with tab4:
        show_leverage_ratios(ratios.get('leverage', {}), ratios.get('assessments', {}))
    
    with tab5:
        show_efficiency_ratios(ratios.get('efficiency', {}))

def show_overview(ratios: dict):
    """Show overview of all ratios"""
    
    st.markdown("### 📊 Financial Health Overview")
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    assessments = ratios.get('assessments', {})
    
    with col1:
        cr = ratios.get('liquidity', {}).get('current_ratio', 0)
        status = assessments.get('current_ratio', 'N/A')
        st.metric("Current Ratio", f"{cr:.2f}", delta=status)
    
    with col2:
        roa = ratios.get('profitability', {}).get('roa', 0)
        status = assessments.get('roa', 'N/A')
        st.metric("ROA", f"{roa:.2f}%", delta=status)
    
    with col3:
        roe = ratios.get('profitability', {}).get('roe', 0)
        status = assessments.get('roe', 'N/A')
        st.metric("ROE", f"{roe:.2f}%", delta=status)
    
    with col4:
        de = ratios.get('leverage', {}).get('debt_to_equity', 0)
        status = assessments.get('debt_to_equity', 'N/A')
        st.metric("Debt-to-Equity", f"{de:.2f}", delta=status)
    
    # Radar chart
    st.markdown("### 🎯 Financial Health Radar")
    
    categories = ['Liquidity', 'Profitability', 'Leverage', 'Efficiency']
    
    # Convert assessments to scores
    scores = []
    for cat in categories:
        cat_lower = cat.lower()
        if cat_lower in ratios:
            # Calculate average score
            cat_assess = [assessments.get(k, 'Poor') for k in ratios[cat_lower].keys() if k in assessments]
            if cat_assess:
                score = sum(100 if a == 'Good' else 60 if a == 'Acceptable' else 20 for a in cat_assess) / len(cat_assess)
                scores.append(score)
            else:
                scores.append(50)
        else:
            scores.append(50)
    
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=scores,
        theta=categories,
        fill='toself',
        name='Your Hospital',
        line_color='#667eea'
    ))
    
    fig.add_trace(go.Scatterpolar(
        r=[80, 80, 80, 80],
        theta=categories,
        fill='toself',
        name='Industry Benchmark',
        line_color='#764ba2',
        opacity=0.3
    ))
    
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        showlegend=True,
        height=500
    )
    
    st.plotly_chart(fig, use_container_width=True)

def show_liquidity_ratios(liquidity: dict, assessments: dict):
    """Show liquidity ratios"""
    
    st.markdown("### 💧 Liquidity Ratios")
    st.info("Liquidity ratios measure the ability to pay short-term obligations")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### Current Ratio")
        cr = liquidity.get('current_ratio', 0)
        status = assessments.get('current_ratio', 'N/A')
        
        st.metric("Value", f"{cr:.2f}", status)
        st.markdown(f"**Status:** {get_colored_status(status)}", unsafe_allow_html=True)
        st.caption("Industry benchmark: > 2.0 (Good), > 1.5 (Acceptable)")
        
        st.markdown("---")
        
        st.markdown("#### Quick Ratio")
        qr = liquidity.get('quick_ratio', 0)
        st.metric("Value", f"{qr:.2f}")
        st.caption("Quick assets / Current liabilities")
    
    with col2:
        st.markdown("#### Working Capital")
        wc = liquidity.get('working_capital', 0)
        st.metric("Value", f"₹{wc:,.0f} Cr")
        st.caption("Current assets - Current liabilities")
        
        st.markdown("---")
        
        st.markdown("#### Cash Ratio")
        cash_r = liquidity.get('cash_ratio', 0)
        st.metric("Value", f"{cash_r:.2f}")
        st.caption("Cash / Current liabilities")
    
    # Interpretation
    st.markdown("### 📝 Interpretation")
    if cr >= 2.0:
        st.success("✅ Excellent liquidity! You can easily pay short-term debts.")
    elif cr >= 1.5:
        st.info("ℹ️ Acceptable liquidity. Monitor cash flow carefully.")
    else:
        st.warning("⚠️ Low liquidity. May face difficulty paying short-term obligations.")

def show_profitability_ratios(profitability: dict, assessments: dict):
    """Show profitability ratios"""
    
    st.markdown("### 💰 Profitability Ratios")
    st.info("Profitability ratios measure the ability to generate profits")
    
    # Key metrics
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("#### ROA")
        roa = profitability.get('roa', 0)
        status = assessments.get('roa', 'N/A')
        st.metric("Return on Assets", f"{roa:.2f}%", status)
        st.markdown(f"**Status:** {get_colored_status(status)}", unsafe_allow_html=True)
    
    with col2:
        st.markdown("#### ROE")
        roe = profitability.get('roe', 0)
        status = assessments.get('roe', 'N/A')
        st.metric("Return on Equity", f"{roe:.2f}%", status)
        st.markdown(f"**Status:** {get_colored_status(status)}", unsafe_allow_html=True)
    
    with col3:
        st.markdown("#### Net Profit Margin")
        npm = profitability.get('net_profit_margin', 0)
        st.metric("Net Margin", f"{npm:.2f}%")
    
    # Additional metrics
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### Operating Margin")
        om = profitability.get('operating_margin', 0)
        st.metric("Value", f"{om:.2f}%")
        st.caption("Operating profit / Revenue")
    
    with col2:
        st.markdown("#### EBITDA Margin")
        ebitda = profitability.get('ebitda_margin', 0)
        st.metric("Value", f"{ebitda:.2f}%")
        st.caption("EBITDA / Revenue")
    
    # Chart
    st.markdown("### 📊 Profitability Comparison")
    
    metrics = ['ROA', 'ROE', 'Net Margin', 'Operating Margin', 'EBITDA Margin']
    values = [
        profitability.get('roa', 0),
        profitability.get('roe', 0),
        profitability.get('net_profit_margin', 0),
        profitability.get('operating_margin', 0),
        profitability.get('ebitda_margin', 0)
    ]
    
    fig = go.Figure(data=[
        go.Bar(x=metrics, y=values, marker_color='#667eea')
    ])
    fig.update_layout(
        title="Profitability Metrics (%)",
        xaxis_title="Metric",
        yaxis_title="Percentage",
        height=400
    )
    st.plotly_chart(fig, use_container_width=True)

def show_leverage_ratios(leverage: dict, assessments: dict):
    """Show leverage ratios"""
    
    st.markdown("### ⚖️ Leverage Ratios")
    st.info("Leverage ratios measure the extent of debt financing")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### Debt-to-Equity Ratio")
        de = leverage.get('debt_to_equity', 0)
        status = assessments.get('debt_to_equity', 'N/A')
        st.metric("Value", f"{de:.2f}", status)
        st.markdown(f"**Status:** {get_colored_status(status)}", unsafe_allow_html=True)
        st.caption("Total debt / Total equity")
        
        st.markdown("---")
        
        st.markdown("#### Equity Ratio")
        er = leverage.get('equity_ratio', 0)
        st.metric("Value", f"{er:.2f}")
        st.caption("Total equity / Total assets")
    
    with col2:
        st.markdown("#### Debt Ratio")
        dr = leverage.get('debt_ratio', 0)
        st.metric("Value", f"{dr:.2f}")
        st.caption("Total debt / Total assets")
        
        st.markdown("---")
        
        st.markdown("#### Debt-to-Assets")
        dta = leverage.get('debt_to_assets', 0)
        st.metric("Value", f"{dta:.2f}")
        st.caption("Total debt / Total assets")
    
    # Pie chart
    st.markdown("### 📊 Capital Structure")
    
    equity_ratio = leverage.get('equity_ratio', 0)
    debt_ratio = leverage.get('debt_ratio', 0)
    
    fig = go.Figure(data=[go.Pie(
        labels=['Equity', 'Debt'],
        values=[equity_ratio, debt_ratio],
        hole=0.3,
        marker_colors=['#667eea', '#f5576c']
    )])
    fig.update_layout(title="Capital Structure Mix", height=400)
    st.plotly_chart(fig, use_container_width=True)

def show_efficiency_ratios(efficiency: dict):
    """Show efficiency ratios"""
    
    st.markdown("### ⚡ Efficiency Ratios")
    st.info("Efficiency ratios measure how effectively assets are used")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### Asset Turnover")
        at = efficiency.get('asset_turnover', 0)
        st.metric("Value", f"{at:.2f}")
        st.caption("Revenue / Total assets")
        
        if at >= 1.5:
            st.success("✅ Excellent asset utilization!")
        elif at >= 1.0:
            st.info("ℹ️ Good asset utilization")
        else:
            st.warning("⚠️ Assets could be used more efficiently")
    
    with col2:
        st.markdown("#### Interpretation")
        st.write("**Asset Turnover shows how efficiently you generate revenue from assets.**")
        st.write(f"- Your hospital generates ₹{at:.2f} in revenue for every ₹1 of assets")
        st.write(f"- Industry average: ~1.2x")

def get_colored_status(status: str) -> str:
    """Get colored HTML for status"""
    colors = {
        'Good': '<span style="color: green; font-weight: bold;">🟢 Good</span>',
        'Acceptable': '<span style="color: orange; font-weight: bold;">🟡 Acceptable</span>',
        'Poor': '<span style="color: red; font-weight: bold;">🔴 Poor</span>',
        'N/A': '<span style="color: gray;">⚪ N/A</span>'
    }
    return colors.get(status, '⚪ N/A')