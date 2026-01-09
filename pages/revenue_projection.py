"""
Revenue Projection Page
AI-powered 7-year revenue projections with Groq
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import sys
import os

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from services.revenue_projection_service import RevenueProjectionService

def show():
    """Main revenue projection page"""
    
    st.title("📈 Revenue Projection")
    st.markdown("AI-powered 7-year revenue projections using Groq API")
    
    # Check for Groq API key
    groq_key = os.getenv("GROQ_API_KEY")
    if not groq_key:
        st.error("⚠️ GROQ_API_KEY not set! Please set it in your environment variables.")
        st.info("""
        **To set Groq API key:**
        
        1. Get your free API key from: https://console.groq.com/keys
        2. Set it in your terminal:
```
           # Windows (PowerShell)
           $env:GROQ_API_KEY="your_key_here"
           
           # Windows (CMD)
           set GROQ_API_KEY=your_key_here
           
           # Mac/Linux
           export GROQ_API_KEY="your_key_here"
```
        3. Restart Streamlit
        """)
        return
    
    service = RevenueProjectionService()
    
    tab1, tab2, tab3 = st.tabs(["📤 Generate Projection", "📊 Analysis", "📥 Download"])
    
    with tab1:
        show_generation_section(service)
    
    with tab2:
        show_analysis_section()
    
    with tab3:
        show_download_section()

def show_generation_section(service):
    """Generation section"""
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("### Upload Annual Report")
        uploaded_file = st.file_uploader(
            "Choose PDF file", 
            type=['pdf'],
            help="Upload annual report PDF for revenue projection",
            key="rev_upload"
        )
        
        if uploaded_file:
            upload_path = PROJECT_ROOT / "data" / "uploads" / uploaded_file.name
            upload_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(upload_path, "wb") as f:
                f.write(uploaded_file.getvalue())
            
            st.success(f"✅ File uploaded: {uploaded_file.name}")
            
            if st.button("🚀 Generate Revenue Projections", type="primary", key="rev_generate"):
                with st.spinner("🤖 AI is analyzing your report... This may take 1-2 minutes..."):
                    try:
                        result = service.generate_projection(str(upload_path))
                        
                        if result['success']:
                            # Store in session state
                            st.session_state['revenue_hospital_data'] = result['hospital_data']
                            st.session_state['revenue_inputs'] = result['inputs_df']
                            st.session_state['revenue_base'] = result['base_df']
                            st.session_state['revenue_pessimistic'] = result['pessimistic_df']
                            st.session_state['revenue_optimistic'] = result['optimistic_df']
                            st.session_state['revenue_benchmarks'] = result['benchmarks']
                            
                            st.success("✅ Revenue projections generated successfully!")
                            
                            # Show extracted hospital data
                            st.markdown("### 🏥 Extracted Hospital Data")
                            for idx, hospital in enumerate(result['hospital_data'], 1):
                                with st.expander(f"{idx}. {hospital['hospital_name']}"):
                                    col_a, col_b = st.columns(2)
                                    with col_a:
                                        st.metric("Beds", hospital['beds'])
                                        st.metric("Initial Occupancy", f"{hospital['initial_occupancy']:.1f}%")
                                        st.metric("ARPOB", f"₹{hospital['arpob']:,.0f}")
                                    with col_b:
                                        st.write(f"**Stage:** {hospital['commissioning_stage']}")
                                        st.write(f"**Target Occupancy:** {hospital['target_occupancy']:.1f}%")
                                        st.write(f"**ARPOB Growth:** {hospital['arpob_growth']:.1f}% YoY")
                        else:
                            st.error(f"❌ {result.get('error', 'Unknown error')}")
                    except Exception as e:
                        st.error(f"❌ Error: {str(e)}")
    
    with col2:
        st.markdown("### 📋 How It Works")
        st.info("""
        **AI-Powered Analysis:**
        
        1. 🤖 **Extract Metrics**
           - Beds, occupancy, ARPOB
           - Revenue benchmarks
        
        2. 📊 **Generate Projections**
           - 7-year forecasts (FY25-FY31)
           - 3 scenarios: Pessimistic/Base/Optimistic
        
        3. 📈 **Calibrated Results**
           - Validated against report data
           - Realistic growth curves
        
        **Powered by Groq AI**
        """)

def show_analysis_section():
    """Analysis and visualization section"""
    
    if 'revenue_base' not in st.session_state:
        st.info("👆 Please generate projections first in the Generate tab")
        return
    
    st.markdown("### 📊 Revenue Projection Analysis")
    
    base_df = st.session_state['revenue_base']
    pessimistic_df = st.session_state['revenue_pessimistic']
    optimistic_df = st.session_state['revenue_optimistic']
    
    # Scenario selector
    scenario = st.selectbox(
        "Select Scenario",
        ["Base", "Pessimistic", "Optimistic"],
        key="rev_scenario"
    )
    
    scenario_df = {
        "Base": base_df,
        "Pessimistic": pessimistic_df,
        "Optimistic": optimistic_df
    }[scenario]
    
    # Summary metrics
    col1, col2, col3, col4 = st.columns(4)
    
    fy25_rev = scenario_df[scenario_df['Year']=='FY25']['Annual Revenue (₹ Cr)'].sum()
    fy31_rev = scenario_df[scenario_df['Year']=='FY31']['Annual Revenue (₹ Cr)'].sum()
    cagr = ((fy31_rev / fy25_rev) ** (1/6) - 1) * 100 if fy25_rev > 0 else 0
    avg_occ = scenario_df['Occupancy %'].mean()
    
    with col1:
        st.metric("FY25 Revenue", f"₹{fy25_rev:.2f} Cr")
    with col2:
        st.metric("FY31 Revenue", f"₹{fy31_rev:.2f} Cr")
    with col3:
        st.metric("6-Year CAGR", f"{cagr:.2f}%")
    with col4:
        st.metric("Avg Occupancy", f"{avg_occ:.1f}%")
    
    # Revenue trend chart
    st.markdown("#### 📈 Revenue Trend")
    
    yearly_revenue = scenario_df.groupby('Year')['Annual Revenue (₹ Cr)'].sum().reset_index()
    
    fig = px.line(
        yearly_revenue,
        x='Year',
        y='Annual Revenue (₹ Cr)',
        title=f'{scenario} Scenario - Revenue Projection',
        markers=True
    )
    fig.update_layout(height=400)
    st.plotly_chart(fig, use_container_width=True)
    
    # Scenario comparison
    st.markdown("#### 🔄 Scenario Comparison")
    
    comparison_data = []
    for year in base_df['Year'].unique():
        comparison_data.append({
            'Year': year,
            'Pessimistic': pessimistic_df[pessimistic_df['Year']==year]['Annual Revenue (₹ Cr)'].sum(),
            'Base': base_df[base_df['Year']==year]['Annual Revenue (₹ Cr)'].sum(),
            'Optimistic': optimistic_df[optimistic_df['Year']==year]['Annual Revenue (₹ Cr)'].sum()
        })
    
    comparison_df = pd.DataFrame(comparison_data)
    
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=comparison_df['Year'], y=comparison_df['Pessimistic'],
                             mode='lines+markers', name='Pessimistic',
                             line=dict(color='red', width=2)))
    fig.add_trace(go.Scatter(x=comparison_df['Year'], y=comparison_df['Base'],
                             mode='lines+markers', name='Base',
                             line=dict(color='blue', width=3)))
    fig.add_trace(go.Scatter(x=comparison_df['Year'], y=comparison_df['Optimistic'],
                             mode='lines+markers', name='Optimistic',
                             line=dict(color='green', width=2)))
    
    fig.update_layout(
        title='Three-Scenario Comparison',
        xaxis_title='Year',
        yaxis_title='Revenue (₹ Cr)',
        height=400
    )
    st.plotly_chart(fig, use_container_width=True)
    
    # Detailed data table
    st.markdown("#### 📋 Detailed Projections")
    st.dataframe(scenario_df, use_container_width=True, height=400)

def show_download_section():
    """Download section"""
    
    if 'revenue_base' not in st.session_state:
        st.info("👆 Please generate projections first")
        return
    
    st.markdown("### 📥 Download Reports")
    
    if st.button("📊 Generate Excel Report", type="primary", key="rev_excel"):
        service = RevenueProjectionService()
        
        output_path = service.save_to_excel(
            st.session_state['revenue_inputs'],
            st.session_state['revenue_base'],
            st.session_state['revenue_pessimistic'],
            st.session_state['revenue_optimistic']
        )
        
        with open(output_path, 'rb') as f:
            st.download_button(
                label="⬇️ Download Complete Analysis",
                data=f.read(),
                file_name="revenue_projection_analysis.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="rev_download"
            )
        
        st.success("✅ Excel report ready with all 3 scenarios!")
        
        st.info("""
        **Excel Report Contains:**
        - Inputs (Hospital data)
        - Base Scenario
        - Pessimistic Scenario
        - Optimistic Scenario
        - Scenario Summary
        """)
