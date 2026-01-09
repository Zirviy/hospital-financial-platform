"""
Balance Sheet Analysis Page
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import sys

# Add parent directory to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from services.balance_sheet_service import BalanceSheetService

def show():
    """Main balance sheet page"""
    
    st.title("📊 Balance Sheet Analysis")
    st.markdown("Extract and analyze balance sheet data from annual reports")
    
    # Initialize service
    service = BalanceSheetService()
    
    # Create tabs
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
            help="Upload annual report PDF containing balance sheet"
        )
        
        if uploaded_file:
            # Save uploaded file
            upload_path = PROJECT_ROOT / "data" / "uploads" / uploaded_file.name
            upload_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(upload_path, "wb") as f:
                f.write(uploaded_file.getvalue())
            
            st.success(f"✅ File uploaded: {uploaded_file.name}")
            
            # Extraction options
            st.markdown("### Extraction Options")
            diagnostic_mode = st.checkbox("Diagnostic Mode (view line structure)")
            
            if st.button("🚀 Extract Balance Sheet", type="primary"):
                with st.spinner("Extracting data from PDF..."):
                    try:
                        result = service.extract_balance_sheet(
                            str(upload_path),
                            diagnostic=diagnostic_mode
                        )
                        
                        if result['success']:
                            st.session_state['balance_sheet_data'] = result['data']
                            st.session_state['balance_sheet_categorized'] = result['categorized']
                            st.success(f"✅ Extracted {len(result['data'])} line items!")
                            
                            # Show preview
                            st.markdown("### Preview (First 10 rows)")
                            st.dataframe(result['data'].head(10))
                            
                        else:
                            st.error(f"❌ Extraction failed: {result.get('error', 'Unknown error')}")
                    
                    except Exception as e:
                        st.error(f"❌ Error: {str(e)}")
    
    with col2:
        st.markdown("### 📋 Instructions")
        st.info("""
        **Steps:**
        1. Upload annual report PDF
        2. Click "Extract Balance Sheet"
        3. Review extracted data
        4. Download Excel report
        
        **Supported:**
        - Standalone balance sheets
        - Consolidated balance sheets
        - Multi-year comparisons
        """)

def show_visualization_section():
    """Visualization section with charts"""
    
    if 'balance_sheet_data' not in st.session_state:
        st.info("👆 Please extract data first in the Upload tab")
        return
    
    df = st.session_state['balance_sheet_data']
    categorized = st.session_state.get('balance_sheet_categorized', {})
    
    st.markdown("### 📊 Balance Sheet Visualization")
    
    # Get year columns
    year_cols = [col for col in df.columns if col.startswith('FY')]
    
    if not year_cols:
        st.warning("No year data found")
        return
    
    # Select year for visualization
    selected_year = st.selectbox("Select Year", year_cols)
    
    # Create two columns for charts
    col1, col2 = st.columns(2)
    
    with col1:
        # Assets breakdown
        if 'Current Assets' in categorized and 'Non-Current Assets' in categorized:
            st.markdown("#### Assets Composition")
            
            current_assets = categorized['Current Assets'][selected_year].sum()
            non_current_assets = categorized['Non-Current Assets'][selected_year].sum()
            
            fig = go.Figure(data=[go.Pie(
                labels=['Current Assets', 'Non-Current Assets'],
                values=[current_assets, non_current_assets],
                hole=0.3,
                marker_colors=['#667eea', '#764ba2']
            )])
            fig.update_layout(
                title=f"Assets Breakdown - {selected_year}",
                height=400
            )
            st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Liabilities & Equity breakdown
        if 'Current Liabilities' in categorized and 'Non-Current Liabilities' in categorized and 'Equity' in categorized:
            st.markdown("#### Liabilities & Equity")
            
            current_liab = categorized['Current Liabilities'][selected_year].sum()
            non_current_liab = categorized['Non-Current Liabilities'][selected_year].sum()
            equity = categorized['Equity'][selected_year].sum()
            
            fig = go.Figure(data=[go.Pie(
                labels=['Current Liabilities', 'Non-Current Liabilities', 'Equity'],
                values=[current_liab, non_current_liab, equity],
                hole=0.3,
                marker_colors=['#f093fb', '#f5576c', '#4facfe']
            )])
            fig.update_layout(
                title=f"Capital Structure - {selected_year}",
                height=400
            )
            st.plotly_chart(fig, use_container_width=True)
    
    # Trend analysis if multiple years
    if len(year_cols) > 1:
        st.markdown("#### 📈 Multi-Year Trends")
        
        # Prepare trend data
        trend_categories = ['Total Assets', 'Total Liabilities', 'Total Equity']
        trend_data = []
        
        for cat in trend_categories:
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
                title='Balance Sheet Trends Over Years',
                markers=True
            )
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
    
    # Data table with categories
    st.markdown("### 📋 Categorized Data")
    category_view = st.selectbox(
        "Select Category", 
        list(categorized.keys()) if categorized else []
    )
    
    if category_view and category_view in categorized:
        st.dataframe(categorized[category_view], use_container_width=True)

def show_download_section():
    """Download section"""
    
    if 'balance_sheet_categorized' not in st.session_state:
        st.info("👆 Please extract data first in the Upload tab")
        return
    
    st.markdown("### 📥 Download Reports")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("#### Excel Report")
        st.markdown("Categorized balance sheet in Excel format")
        
        if st.button("📊 Generate Excel", type="primary"):
            with st.spinner("Generating Excel report..."):
                try:
                    service = BalanceSheetService()
                    output_path = service.save_to_excel(
                        st.session_state['balance_sheet_categorized']
                    )
                    
                    with open(output_path, 'rb') as f:
                        st.download_button(
                            label="⬇️ Download Excel",
                            data=f.read(),
                            file_name="balance_sheet_analysis.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                        )
                    
                    st.success("✅ Excel report ready!")
                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")
    
    with col2:
        st.markdown("#### CSV Export")
        st.markdown("All items in CSV format")
        
        if st.button("📄 Generate CSV"):
            df = st.session_state['balance_sheet_data']
            csv = df.to_csv(index=False)
            st.download_button(
                label="⬇️ Download CSV",
                data=csv,
                file_name="balance_sheet_data.csv",
                mime="text/csv"
            )
    
    with col3:
        st.markdown("#### Summary Report")
        st.markdown("Key metrics and ratios")
        
        if st.button("📋 View Summary"):
            show_summary_metrics()

def show_summary_metrics():
    """Show key financial metrics"""
    
    categorized = st.session_state.get('balance_sheet_categorized', {})
    
    if not categorized:
        st.warning("No data available")
        return
    
    st.markdown("### 📊 Key Financial Metrics")
    
    # Get latest year
    year_cols = [col for col in st.session_state['balance_sheet_data'].columns if col.startswith('FY')]
    latest_year = year_cols[-1] if year_cols else None
    
    if not latest_year:
        st.warning("No year data found")
        return
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        # Current Ratio
        if 'Current Assets' in categorized and 'Current Liabilities' in categorized:
            current_assets = categorized['Current Assets'][latest_year].sum()
            current_liab = categorized['Current Liabilities'][latest_year].sum()
            current_ratio = current_assets / current_liab if current_liab != 0 else 0
            
            st.metric(
                "Current Ratio",
                f"{current_ratio:.2f}",
                help="Current Assets / Current Liabilities"
            )
    
    with col2:
        # Debt to Equity
        if 'Total Liabilities' in categorized and 'Total Equity' in categorized:
            total_liab = categorized['Total Liabilities'][latest_year].sum()
            total_equity = categorized['Total Equity'][latest_year].sum()
            debt_to_equity = total_liab / total_equity if total_equity != 0 else 0
            
            st.metric(
                "Debt-to-Equity",
                f"{debt_to_equity:.2f}",
                help="Total Liabilities / Total Equity"
            )
    
    with col3:
        # Working Capital
        if 'Current Assets' in categorized and 'Current Liabilities' in categorized:
            working_capital = current_assets - current_liab
            
            st.metric(
                "Working Capital",
                f"₹{working_capital:,.0f}",
                help="Current Assets - Current Liabilities"
            )
            