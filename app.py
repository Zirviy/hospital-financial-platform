"""
Hospital Financial Analysis Platform
Main Dashboard - Unified platform for all financial analysis tools
"""

import streamlit as st
from pathlib import Path
import sys

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

# Page configuration
st.set_page_config(
    page_title="Hospital Financial Platform",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for beautiful styling
st.markdown("""
    <style>
    .main {
        padding: 0rem 1rem;
    }
    .stApp {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    }
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        background: white;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    h1 {
        color: #667eea;
        text-align: center;
        font-size: 3rem;
        margin-bottom: 2rem;
    }
    .stButton>button {
        width: 100%;
        background-color: #667eea;
        color: white;
        border-radius: 8px;
        padding: 0.75rem;
        font-weight: 600;
        border: none;
        transition: all 0.3s;
    }
    .stButton>button:hover {
        background-color: #764ba2;
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
    }
    .feature-card {
        background: white;
        padding: 2rem;
        border-radius: 10px;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
        margin: 1rem 0;
        transition: all 0.3s;
    }
    .feature-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.15);
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 8px;
        text-align: center;
    }
    </style>
""", unsafe_allow_html=True)

def show_home_page():
    """Show home page with overview and features"""
    
    # Header
    st.markdown("""
        <h1>🏥 Hospital Financial Analysis Platform</h1>
        <p style='text-align: center; font-size: 1.2rem; color: #666; margin-bottom: 3rem;'>
            Comprehensive financial analysis tools for hospitals and healthcare businesses
        </p>
    """, unsafe_allow_html=True)
    
    # Key metrics row
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown("""
            <div class='metric-card'>
                <h2 style='margin:0; font-size: 2.5rem;'>11</h2>
                <p style='margin:0;'>Analysis Tools</p>
            </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown("""
            <div class='metric-card'>
                <h2 style='margin:0; font-size: 2.5rem;'>100%</h2>
                <p style='margin:0;'>Automated</p>
            </div>
        """, unsafe_allow_html=True)
    with col3:
        st.markdown("""
            <div class='metric-card'>
                <h2 style='margin:0; font-size: 2.5rem;'>AI</h2>
                <p style='margin:0;'>Powered</p>
            </div>
        """, unsafe_allow_html=True)
    with col4:
        st.markdown("""
            <div class='metric-card'>
                <h2 style='margin:0; font-size: 2.5rem;'>⚡</h2>
                <p style='margin:0;'>Fast Reports</p>
            </div>
        """, unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Features section
    st.markdown("## 🎯 Available Features")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
            <div class='feature-card'>
                <h3>📊 Balance Sheet Extraction</h3>
                <p>Automatically extract and categorize balance sheet data from annual report PDFs.</p>
                <ul>
                    <li>PDF to Excel conversion</li>
                    <li>Automatic categorization</li>
                    <li>Multi-year comparison</li>
                </ul>
            </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
            <div class='feature-card'>
                <h3>💵 Cash Flow Analysis</h3>
                <p>Extract and analyze cash flow statements from financial reports.</p>
                <ul>
                    <li>Three-way cash flow analysis</li>
                    <li>Trend visualization</li>
                    <li>Excel export</li>
                </ul>
            </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
            <div class='feature-card'>
                <h3>🔍 Market Research AI</h3>
                <p>AI-powered market research assistant that learns from your documents.</p>
                <ul>
                    <li>RAG-based Q&A system</li>
                    <li>Multi-document search</li>
                    <li>Groq API integration</li>
                </ul>
            </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
            <div class='feature-card'>
                <h3>💼 Management Analysis</h3>
                <p>AI-powered analysis of management sentiment from annual reports.</p>
                <ul>
                    <li>Sentiment analysis</li>
                    <li>Correlate with financials</li>
                    <li>Detect outlook accuracy</li>
                </ul>
            </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
            <div class='feature-card'>
                <h3>💰 Profit & Loss Extraction</h3>
                <p>Extract income statements and P&L data from annual reports.</p>
                <ul>
                    <li>Revenue breakdown</li>
                    <li>Expense categorization</li>
                    <li>EPS and margins</li>
                </ul>
            </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
            <div class='feature-card'>
                <h3>📈 Revenue Projection</h3>
                <p>Data-driven hospital revenue projections using AI.</p>
                <ul>
                    <li>Multi-scenario analysis</li>
                    <li>Occupancy & ARPOB modeling</li>
                    <li>Calibrated to report data</li>
                </ul>
            </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
            <div class='feature-card'>
                <h3>📊 Financial Ratios</h3>
                <p>Automatically calculate 15+ financial ratios.</p>
                <ul>
                    <li>ROA, ROE, margins</li>
                    <li>Industry benchmarks</li>
                    <li>Color-coded warnings</li>
                </ul>
            </div>
        """, unsafe_allow_html=True)
    
    # Quick start guide
    st.markdown("---")
    st.markdown("## 🚀 Quick Start Guide")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
            ### Step 1: Upload
            - Navigate to desired analysis tool
            - Upload your PDF annual report
            - System processes automatically
        """)
    
    with col2:
        st.markdown("""
            ### Step 2: Review
            - View extracted data on screen
            - Check visualizations and charts
            - Verify accuracy
        """)
    
    with col3:
        st.markdown("""
            ### Step 3: Export
            - Download Excel reports
            - Get formatted outputs
            - Share with stakeholders
        """)
    
    # Footer
    st.markdown("---")
    st.markdown("""
        <p style='text-align: center; color: #888; margin-top: 3rem;'>
            © 2025 Hospital Financial Platform • Built with ❤️ for Healthcare Businesses
        </p>
    """, unsafe_allow_html=True)

def main():
    """Main application"""
    
    # Sidebar navigation
    with st.sidebar:
        st.image("https://cdn-icons-png.flaticon.com/512/2913/2913133.png", width=100)
        st.title("🏥 Financial Platform")
        
        st.markdown("### 📊 Core Features")
        page = st.radio(
            "Core Analysis:",
            [
                "🏠 Home",
                "📊 Balance Sheet",
                "💰 Profit & Loss",
                "💵 Cash Flow",
            ],
            label_visibility="collapsed",
            key="core_features"
        )
        
        st.markdown("### 🤖 AI & ML Features")
        ai_page = st.radio(
            "AI Tools:",
            [
                "📈 Revenue Projection",
                "🔍 Market Research AI",
                "💼 Management Analysis",  # ← FIXED: Changed to briefcase emoji
                "🏷️ Document Classifier",
                "⚠️ Anomaly Detection",
                "🔍 Advanced OCR",
            ],
            label_visibility="collapsed",
            key="ai_features"
        )
        
        st.markdown("### 📈 Analysis Tools")
        analysis_page = st.radio(
            "Analysis:",
            [
                "📊 Financial Ratios",
                "📈 Trend Analysis",
                "📄 Report Generator",
            ],
            label_visibility="collapsed",
            key="analysis_features"
        )
    
    # Initialize session state for last selected category
    if 'last_selected' not in st.session_state:
        st.session_state['last_selected'] = 'core'
    
    # Detect which radio button was clicked
    if page != st.session_state.get('last_core_page', "🏠 Home"):
        st.session_state['last_selected'] = 'core'
        st.session_state['last_core_page'] = page
    elif ai_page != st.session_state.get('last_ai_page', "📈 Revenue Projection"):
        st.session_state['last_selected'] = 'ai'
        st.session_state['last_ai_page'] = ai_page
    elif analysis_page != st.session_state.get('last_analysis_page', "📊 Financial Ratios"):
        st.session_state['last_selected'] = 'analysis'
        st.session_state['last_analysis_page'] = analysis_page
    
    # Route based on last selected category
    if st.session_state['last_selected'] == 'core':
        if page == "🏠 Home":
            show_home_page()
        elif page == "📊 Balance Sheet":
            from pages import balance_sheet
            balance_sheet.show()
        elif page == "💰 Profit & Loss":
            from pages import profit_loss
            profit_loss.show()
        elif page == "💵 Cash Flow":
            from pages import cashflow
            cashflow.show()
    
    elif st.session_state['last_selected'] == 'ai':
        if ai_page == "📈 Revenue Projection":
            from pages import revenue_projection
            revenue_projection.show()
        elif ai_page == "🔍 Market Research AI":
            from pages import market_research
            market_research.show()
        elif ai_page == "💼 Management Analysis":  # ← FIXED: Now matches sidebar
            from pages import management_analysis
            management_analysis.show()
        elif ai_page == "🏷️ Document Classifier":
            from pages import document_classifier
            document_classifier.show()
        elif ai_page == "⚠️ Anomaly Detection":
            from pages import anomaly_detection
            anomaly_detection.show()
        elif ai_page == "🔍 Advanced OCR":
            from pages import advanced_ocr
            advanced_ocr.show()
    
    elif st.session_state['last_selected'] == 'analysis':
        if analysis_page == "📊 Financial Ratios":
            from pages import financial_ratios
            financial_ratios.show()
        elif analysis_page == "📈 Trend Analysis":  # ← FIXED: Indentation
            from pages import trend_analysis
            trend_analysis.show()
        elif analysis_page == "📄 Report Generator":  # ← FIXED: Indentation
            from pages import report_generator
            report_generator.show()

if __name__ == "__main__":
    main()