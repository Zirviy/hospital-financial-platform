"""
Report Generator Page
Generate PDF and PowerPoint financial reports
"""

import streamlit as st
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from services.report_generator_service import ReportGenerator
from services.ratio_calculator import RatioCalculator

def show():
    """Main report generator page"""
    
    st.title("📄 Report Generator")
    st.markdown("Generate professional PDF and PowerPoint reports")
    
    # Check if we have data
    has_bs = 'balance_sheet_categorized' in st.session_state
    has_pl = 'profit_loss_categorized' in st.session_state
    
    if not (has_bs and has_pl):
        st.warning("⚠️ Please extract Balance Sheet and Profit & Loss data first!")
        st.info("Both statements are required to generate comprehensive reports")
        return
    
    st.success("✅ Data available for report generation")
    
    # Report options
    st.markdown("### 📋 Report Options")
    
    col1, col2 = st.columns(2)
    
    with col1:
        report_type = st.radio(
            "Select Report Type",
            ["📄 PDF Report", "📊 PowerPoint Presentation", "📦 Both (PDF + PPT)"]
        )
    
    with col2:
        include_ratios = st.checkbox("Include Financial Ratios", value=True)
        include_recommendations = st.checkbox("Include Recommendations", value=True)
    
    # Generate report
    if st.button("🚀 Generate Report", type="primary"):
        with st.spinner("Generating report... This may take a minute..."):
            # Prepare data
            data = {}
            
            # Calculate ratios if needed
            if include_ratios:
                calculator = RatioCalculator()
                ratios = calculator.calculate_all_ratios(
                    st.session_state['balance_sheet_categorized'],
                    st.session_state['profit_loss_categorized']
                )
                data['ratios'] = ratios
            
            # Initialize generator
            generator = ReportGenerator()
            
            # Output paths
            output_dir = PROJECT_ROOT / "data" / "outputs"
            output_dir.mkdir(parents=True, exist_ok=True)
            
            pdf_path = output_dir / "financial_report.pdf"
            ppt_path = output_dir / "financial_presentation.pptx"
            
            success = True
            
            # Generate reports
            if "PDF" in report_type:
                if generator.generate_pdf_report(data, str(pdf_path)):
                    st.success("✅ PDF report generated successfully!")
                else:
                    st.error("❌ Failed to generate PDF report")
                    success = False
            
            if "PowerPoint" in report_type or "Both" in report_type:
                if generator.generate_ppt_report(data, str(ppt_path)):
                    st.success("✅ PowerPoint presentation generated successfully!")
                else:
                    st.error("❌ Failed to generate PowerPoint")
                    success = False
            
            if success:
                st.balloons()
                
                # Download buttons
                st.markdown("---")
                st.markdown("### 📥 Download Reports")
                
                col1, col2 = st.columns(2)
                
                if "PDF" in report_type or "Both" in report_type:
                    with col1:
                        with open(pdf_path, 'rb') as f:
                            st.download_button(
                                label="📄 Download PDF Report",
                                data=f,
                                file_name="financial_report.pdf",
                                mime="application/pdf",
                                use_container_width=True
                            )
                
                if "PowerPoint" in report_type or "Both" in report_type:
                    with col2:
                        with open(ppt_path, 'rb') as f:
                            st.download_button(
                                label="📊 Download PowerPoint",
                                data=f,
                                file_name="financial_presentation.pptx",
                                mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
                                use_container_width=True
                            )
    
    # Report preview info
    st.markdown("---")
    st.markdown("### 📋 What's Included in Reports")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        **PDF Report Includes:**
        - Executive Summary
        - Liquidity Ratios Analysis
        - Profitability Ratios Analysis
        - Leverage Ratios Analysis
        - Efficiency Ratios Analysis
        - AI-Generated Recommendations
        """)
    
    with col2:
        st.markdown("""
        **PowerPoint Includes:**
        - Title Slide
        - Executive Summary
        - Liquidity Analysis Slide
        - Profitability Analysis Slide
        - Leverage Analysis Slide
        - Recommendations Slide
        """)