"""
Profit & Loss Analysis Page
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from services.profit_loss_service import ProfitLossService

def show():
    """Main P&L page"""
    
    st.title("💰 Profit & Loss Analysis")
    st.markdown("Extract and analyze P&L statements from annual reports")
    
    service = ProfitLossService()
    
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
            help="Upload annual report PDF containing P&L statement",
            key="pl_upload"
        )
        
        if uploaded_file:
            upload_path = PROJECT_ROOT / "data" / "uploads" / uploaded_file.name
            upload_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(upload_path, "wb") as f:
                f.write(uploaded_file.getvalue())
            
            st.success(f"✅ File uploaded: {uploaded_file.name}")
            
            st.markdown("### Extraction Options")
            diagnostic_mode = st.checkbox("Diagnostic Mode", key="pl_diagnostic")
            
            if st.button("🚀 Extract P&L Statement", type="primary", key="pl_extract"):
                with st.spinner("Extracting data from PDF..."):
                    try:
                        result = service.extract_profit_loss(
                            str(upload_path),
                            diagnostic=diagnostic_mode
                        )
                        
                        if result['success']:
                            st.session_state['profit_loss_data'] = result['data']
                            st.session_state['profit_loss_categorized'] = result['categorized']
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
        2. Click "Extract P&L Statement"
        3. Review extracted data
        4. Download Excel report
        
        **Extracts:**
        - Revenue from operations
        - Other income
        - Expenses breakdown
        - Profit metrics
        - EPS data
        """)

def show_visualization_section():
    """Visualization section"""
    
    if 'profit_loss_data' not in st.session_state:
        st.info("👆 Please extract data first in the Upload tab")
        return
    
    df = st.session_state['profit_loss_data']
    categorized = st.session_state.get('profit_loss_categorized', {})
    
    st.markdown("### 📊 P&L Visualization")
    
    year_cols = [col for col in df.columns if col.startswith('FY')]
    if not year_cols:
        st.warning("No year data found")
        return
    
    selected_year = st.selectbox("Select Year", year_cols, key="pl_year")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if 'Revenue from Operations' in categorized:
            st.markdown("#### Revenue Composition")
            revenue_df = categorized['Revenue from Operations']
            
            if selected_year in revenue_df.columns:
                fig = px.bar(
                    revenue_df,
                    x='Line Item',
                    y=selected_year,
                    title=f"Revenue Breakdown - {selected_year}"
                )
                fig.update_layout(height=400)
                st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        if 'Expenses' in categorized:
            st.markdown("#### Expense Composition")
            expense_df = categorized['Expenses']
            
            if selected_year in expense_df.columns:
                fig = px.pie(
                    expense_df,
                    values=selected_year,
                    names='Line Item',
                    title=f"Expense Breakdown - {selected_year}",
                    hole=0.3
                )
                fig.update_layout(height=400)
                st.plotly_chart(fig, use_container_width=True)
    
    if len(year_cols) > 1:
        st.markdown("#### 📈 Profit Trend")
        
        profit_cats = ['Total Income', 'Total Expenses', 'Profit After Tax']
        trend_data = []
        
        for cat in profit_cats:
            if cat in categorized:
                for year in year_cols:
                    if year in categorized[cat].columns:
                        trend_data.append({
                            'Category': cat,
                            'Year': year,
                            'Value': categorized[cat][year].sum()
                        })
        
        if trend_data:
            trend_df = pd.DataFrame(trend_data)
            fig = px.line(
                trend_df,
                x='Year',
                y='Value',
                color='Category',
                title='P&L Trends',
                markers=True
            )
            st.plotly_chart(fig, use_container_width=True)

def show_download_section():
    """Download section"""
    
    if 'profit_loss_categorized' not in st.session_state:
        st.info("👆 Please extract data first")
        return
    
    st.markdown("### 📥 Download Reports")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("📊 Generate Excel", type="primary", key="pl_excel"):
            service = ProfitLossService()
            output_path = service.save_to_excel(
                st.session_state['profit_loss_categorized']
            )
            
            with open(output_path, 'rb') as f:
                st.download_button(
                    label="⬇️ Download Excel",
                    data=f.read(),
                    file_name="profit_loss_analysis.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key="pl_download"
                )
    
    with col2:
        if st.button("📄 Generate CSV", key="pl_csv"):
            df = st.session_state['profit_loss_data']
            csv = df.to_csv(index=False)
            st.download_button(
                label="⬇️ Download CSV",
                data=csv,
                file_name="profit_loss_data.csv",
                mime="text/csv",
                key="pl_csv_download"
            )