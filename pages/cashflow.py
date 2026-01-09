"""
Cash Flow Analysis Page
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from services.cashflow_service import CashflowService

def show():
    """Main cash flow page"""
    
    st.title("💵 Cash Flow Analysis")
    st.markdown("Extract and analyze cash flow statements from annual reports")
    
    service = CashflowService()
    
    tab1, tab2, tab3 = st.tabs(["📤 Upload & Extract", "📈 Visualization", "📥 Download"])
    
    with tab1:
        show_upload_section(service)
    
    with tab2:
        show_visualization_section()
    
    with tab3:
        show_download_section()

def show_upload_section(service):
    """Upload and extraction section"""
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("### Upload Annual Report")
        uploaded_file = st.file_uploader(
            "Choose PDF file", 
            type=['pdf'],
            help="Upload annual report PDF containing cash flow statement",
            key="cf_upload"
        )
        
        if uploaded_file:
            upload_path = PROJECT_ROOT / "data" / "uploads" / uploaded_file.name
            upload_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(upload_path, "wb") as f:
                f.write(uploaded_file.getvalue())
            
            st.success(f"✅ File uploaded: {uploaded_file.name}")
            
            st.markdown("### Extraction Options")
            diagnostic_mode = st.checkbox("Diagnostic Mode", key="cf_diagnostic")
            
            if st.button("🚀 Extract Cash Flow", type="primary", key="cf_extract"):
                with st.spinner("Extracting data from PDF..."):
                    try:
                        result = service.extract_cashflow(
                            str(upload_path),
                            diagnostic=diagnostic_mode
                        )
                        
                        if result['success']:
                            st.session_state['cashflow_data'] = result['data']
                            st.session_state['cashflow_categorized'] = result['categorized']
                            st.success(f"✅ Extracted {len(result['data'])} line items!")
                            
                            st.markdown("### Preview (First 10 rows)")
                            st.dataframe(result['data'].head(10))
                        else:
                            st.error(f"❌ {result.get('error', 'Unknown error')}")
                    except Exception as e:
                        st.error(f"❌ Error: {str(e)}")
    
    with col2:
        st.markdown("### 📋 Instructions")
        st.info("""
        **Steps:**
        1. Upload annual report PDF
        2. Click "Extract Cash Flow"
        3. Review extracted data
        4. Download Excel report
        
        **Extracts:**
        - Operating activities
        - Investing activities
        - Financing activities
        - Net cash changes
        """)

def show_visualization_section():
    """Visualization section"""
    
    if 'cashflow_data' not in st.session_state:
        st.info("👆 Please extract data first in the Upload tab")
        return
    
    df = st.session_state['cashflow_data']
    categorized = st.session_state.get('cashflow_categorized', {})
    
    st.markdown("### 📊 Cash Flow Visualization")
    
    year_cols = [col for col in df.columns if col.startswith('FY')]
    if not year_cols:
        st.warning("No year data found")
        return
    
    selected_year = st.selectbox("Select Year", year_cols, key="cf_year")
    
    # Three-way cash flow chart
    activities = ['Net Cash from Operating', 'Net Cash from Investing', 'Net Cash from Financing']
    activity_data = []
    
    for activity in activities:
        if activity in categorized and selected_year in categorized[activity].columns:
            value = categorized[activity][selected_year].sum()
            activity_data.append({
                'Activity': activity.replace('Net Cash from ', ''),
                'Cash Flow': value
            })
    
    if activity_data:
        activity_df = pd.DataFrame(activity_data)
        
        fig = go.Figure(data=[
            go.Bar(
                x=activity_df['Activity'],
                y=activity_df['Cash Flow'],
                marker_color=['#667eea', '#764ba2', '#f093fb'],
                text=activity_df['Cash Flow'].round(2),
                textposition='auto',
            )
        ])
        fig.update_layout(
            title=f"Cash Flow by Activity - {selected_year}",
            xaxis_title="Activity",
            yaxis_title="Cash Flow (₹ Cr)",
            height=400
        )
        st.plotly_chart(fig, use_container_width=True)
    
    # Detailed breakdown
    col1, col2 = st.columns(2)
    
    with col1:
        if 'Operating Activities' in categorized:
            st.markdown("#### Operating Activities")
            st.dataframe(
                categorized['Operating Activities'][['Line Item', selected_year]],
                use_container_width=True,
                height=300
            )
    
    with col2:
        if 'Investing Activities' in categorized:
            st.markdown("#### Investing Activities")
            st.dataframe(
                categorized['Investing Activities'][['Line Item', selected_year]],
                use_container_width=True,
                height=300
            )
    
    # Financing activities
    if 'Financing Activities' in categorized:
        st.markdown("#### Financing Activities")
        st.dataframe(
            categorized['Financing Activities'][['Line Item', selected_year]],
            use_container_width=True
        )
    
    # Trend analysis
    if len(year_cols) > 1:
        st.markdown("#### 📈 Cash Flow Trends")
        
        trend_data = []
        for activity in activities:
            if activity in categorized:
                for year in year_cols:
                    if year in categorized[activity].columns:
                        trend_data.append({
                            'Activity': activity.replace('Net Cash from ', ''),
                            'Year': year,
                            'Value': categorized[activity][year].sum()
                        })
        
        if trend_data:
            trend_df = pd.DataFrame(trend_data)
            fig = px.line(
                trend_df,
                x='Year',
                y='Value',
                color='Activity',
                title='Cash Flow Trends',
                markers=True
            )
            st.plotly_chart(fig, use_container_width=True)

def show_download_section():
    """Download section"""
    
    if 'cashflow_categorized' not in st.session_state:
        st.info("👆 Please extract data first")
        return
    
    st.markdown("### 📥 Download Reports")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("📊 Generate Excel", type="primary", key="cf_excel"):
            service = CashflowService()
            output_path = service.save_to_excel(
                st.session_state['cashflow_categorized']
            )
            
            with open(output_path, 'rb') as f:
                st.download_button(
                    label="⬇️ Download Excel",
                    data=f.read(),
                    file_name="cashflow_analysis.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key="cf_download"
                )
    
    with col2:
        if st.button("📄 Generate CSV", key="cf_csv"):
            df = st.session_state['cashflow_data']
            csv = df.to_csv(index=False)
            st.download_button(
                label="⬇️ Download CSV",
                data=csv,
                file_name="cashflow_data.csv",
                mime="text/csv",
                key="cf_csv_download"
            )
