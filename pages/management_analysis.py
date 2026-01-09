"""
Management Discussion Analysis Page
Analyze Management Discussion & Analysis from annual reports
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from pathlib import Path
import sys
import pdfplumber

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from services.management_analysis_service import ManagementAnalyzer

def show():
    """Main management analysis page"""
    
    st.title("💼 Management Discussion Analysis")
    st.markdown("AI-powered analysis of management outlook from annual reports")
    
    # Initialize analyzer
    if 'management_analyzer' not in st.session_state:
        with st.spinner("Loading AI analyzer..."):
            st.session_state['management_analyzer'] = ManagementAnalyzer()
    
    analyzer = st.session_state['management_analyzer']
    
    # Info box
    st.info("""
    📊 **What This Does:**
    - Extracts Management Discussion & Analysis section from annual reports
    - Analyzes management sentiment (optimistic/pessimistic/neutral)
    - Identifies key topics: Revenue, Growth, Risks, Future Plans
    - Correlates sentiment with actual financial performance
    - Detects if management outlook matches the numbers
    """)
    
    tab1, tab2 = st.tabs([
        "📄 Analyze Annual Report",
        "🔗 Correlate with Financials"
    ])
    
    with tab1:
        show_report_analysis(analyzer)
    
    with tab2:
        show_correlation_analysis(analyzer)

def show_report_analysis(analyzer):
    """Analyze management discussion from report"""
    
    st.markdown("### 📤 Upload Annual Report")
    
    # File upload
    uploaded_file = st.file_uploader(
        "Upload annual report PDF",
        type=['pdf'],
        help="Upload hospital annual report containing Management Discussion"
    )
    
    if uploaded_file:
        st.success(f"✅ Uploaded: {uploaded_file.name}")
        
        if st.button("🔍 Analyze Management Discussion", type="primary"):
            with st.spinner("Extracting and analyzing... This may take 1-2 minutes..."):
                # Extract text from PDF
                text = ""
                with pdfplumber.open(uploaded_file) as pdf:
                    for page in pdf.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n"
                
                # Extract MDA section
                mda_text = analyzer.extract_mda_section(text)
                
                if len(mda_text) < 50:
                    st.error("❌ Could not find Management Discussion section")
                    st.info("Try uploading a complete annual report with Management Discussion & Analysis")
                    return
                
                # Analyze sentiment
                result = analyzer.analyze_management_sentiment(mda_text)
                
                # Store in session
                st.session_state['mda_result'] = result
            
            # Display results
            st.markdown("---")
            st.markdown("### 📊 Analysis Results")
            
            # Key metrics
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                sentiment = result['sentiment']
                emoji = {'positive': '😊', 'negative': '😟', 'neutral': '😐'}
                color = {'positive': 'green', 'negative': 'red', 'neutral': 'gray'}
                
                st.markdown(f"### {emoji[sentiment]}")
                st.markdown(f"<h3 style='color: {color[sentiment]};'>{sentiment.upper()}</h3>", 
                           unsafe_allow_html=True)
                st.caption("Overall Sentiment")
            
            with col2:
                score = result['score']
                st.metric("Sentiment Score", f"{score:.2f}", 
                         help="Range: -1 (very negative) to +1 (very positive)")
            
            with col3:
                confidence = result['confidence'] * 100
                st.metric("Confidence", f"{confidence:.0f}%")
            
            with col4:
                st.metric("Sentences Analyzed", result['num_sentences'])
            
            # Sentiment distribution
            st.markdown("#### 📊 Sentiment Distribution")
            
            dist = result['sentiment_distribution']
            dist_df = pd.DataFrame({
                'Sentiment': ['Positive', 'Negative', 'Neutral'],
                'Count': [dist['positive'], dist['negative'], dist['neutral']]
            })
            
            fig = px.bar(
                dist_df,
                x='Sentiment',
                y='Count',
                color='Sentiment',
                color_discrete_map={'Positive': 'green', 'Negative': 'red', 'Neutral': 'gray'}
            )
            fig.update_layout(height=300, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
            
            # Key insights
            st.markdown("#### 💡 Key Insights")
            
            for insight in result['insights']:
                if '✅' in insight:
                    st.success(insight)
                elif '⚠️' in insight:
                    st.warning(insight)
                elif '📈' in insight or '📉' in insight:
                    st.info(insight)
                else:
                    st.write(insight)
            
            # Topic analysis
            if result['topic_sentiments']:
                st.markdown("#### 📋 Topic-wise Sentiment")
                
                topic_data = []
                for topic, sentiments in result['topic_sentiments'].items():
                    pos = sentiments.count('positive')
                    neg = sentiments.count('negative')
                    neu = sentiments.count('neutral')
                    total = len(sentiments)
                    
                    overall = 'Positive' if pos > neg else 'Negative' if neg > pos else 'Neutral'
                    
                    topic_data.append({
                        'Topic': topic,
                        'Mentions': total,
                        'Overall': overall,
                        'Positive': pos,
                        'Negative': neg,
                        'Neutral': neu
                    })
                
                topic_df = pd.DataFrame(topic_data)
                st.dataframe(topic_df, use_container_width=True)

def show_correlation_analysis(analyzer):
    """Correlate management sentiment with financial data"""
    
    st.markdown("### 🔗 Sentiment vs Financial Performance")
    
    # Check if we have both MDA results and financial data
    has_mda = 'mda_result' in st.session_state
    has_ratios = 'balance_sheet_categorized' in st.session_state and 'profit_loss_categorized' in st.session_state
    
    if not has_mda:
        st.warning("⚠️ Please analyze an annual report first (go to 'Analyze Annual Report' tab)")
        return
    
    if not has_ratios:
        st.warning("⚠️ Please extract Balance Sheet and P&L data first")
        st.info("👈 Go to Balance Sheet and Profit & Loss pages to extract financial data")
        return
    
    st.success("✅ Both management discussion and financial data available!")
    
    if st.button("🔍 Correlate Sentiment with Financials", type="primary"):
        with st.spinner("Analyzing correlation..."):
            # Get financial ratios
            from services.ratio_calculator import RatioCalculator
            
            calculator = RatioCalculator()
            ratios = calculator.calculate_all_ratios(
                st.session_state['balance_sheet_categorized'],
                st.session_state['profit_loss_categorized']
            )
            
            # Correlate
            mda_result = st.session_state['mda_result']
            correlation = analyzer.correlate_with_financials(mda_result, ratios)
        
        # Display correlation
        st.markdown("---")
        st.markdown("### 📊 Correlation Analysis")
        
        # Alignment indicator
        alignment = correlation['alignment']
        
        if alignment == 'strong':
            st.success("✅ **Strong Alignment**: Management sentiment matches financial performance")
        elif alignment == 'weak':
            st.warning("⚠️ **Weak Alignment**: Management sentiment doesn't fully match performance")
        elif alignment == 'contradictory':
            st.error("❌ **Contradictory**: Management sentiment contradicts financial data")
        else:
            st.info("ℹ️ **Alignment**: Needs more data for complete analysis")
        
        # Observations
        st.markdown("#### 🔍 Detailed Observations")
        
        for obs in correlation['observations']:
            if '✅' in obs:
                st.success(obs)
            elif '⚠️' in obs:
                st.warning(obs)
            elif '❓' in obs:
                st.error(obs)
            else:
                st.info(obs)
        
        # Comparison table
        st.markdown("#### 📊 Side-by-Side Comparison")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Management Sentiment**")
            sentiment = mda_result['sentiment']
            score = mda_result['score']
            
            st.metric("Overall Sentiment", sentiment.upper())
            st.metric("Sentiment Score", f"{score:.2f}")
            
            if mda_result['insights']:
                st.write("**Key Points:**")
                for insight in mda_result['insights'][:3]:
                    st.write(f"• {insight}")
        
        with col2:
            st.markdown("**Financial Performance**")
            
            if 'profitability' in ratios:
                roa = ratios['profitability'].get('roa', 0)
                roe = ratios['profitability'].get('roe', 0)
                
                st.metric("ROA", f"{roa:.2f}%")
                st.metric("ROE", f"{roe:.2f}%")
                
                # Assessment
                if roa > 10:
                    st.success("✅ Strong profitability")
                elif roa > 5:
                    st.info("ℹ️ Moderate profitability")
                else:
                    st.warning("⚠️ Low profitability")