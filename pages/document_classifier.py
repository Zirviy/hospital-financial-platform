"""
Document Classifier Page
ML-powered automatic document classification
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from services.document_classifier_service import DocumentClassifier

def show():
    """Main document classifier page"""
    
    st.title("🏷️ Document Auto-Classifier")
    st.markdown("ML-powered automatic classification of financial documents")
    
    # Initialize classifier
    if 'doc_classifier' not in st.session_state:
        with st.spinner("Initializing ML classifier..."):
            classifier = DocumentClassifier()
            classifier.train_with_synthetic_data()
            st.session_state['doc_classifier'] = classifier
    
    classifier = st.session_state['doc_classifier']
    
    # Show categories
    with st.expander("📋 Supported Document Categories"):
        cols = st.columns(2)
        for idx, (cat, desc) in enumerate(classifier.category_descriptions.items()):
            with cols[idx % 2]:
                st.markdown(f"**{cat}**")
                st.caption(desc)
    
    tab1, tab2, tab3 = st.tabs([
        "📄 Single Document",
        "📁 Batch Classification",
        "📊 Statistics"
    ])
    
    with tab1:
        show_single_document_classification(classifier)
    
    with tab2:
        show_batch_classification(classifier)
    
    with tab3:
        show_classification_stats(classifier)

def show_single_document_classification(classifier):
    """Classify single document"""
    
    st.markdown("### 📄 Classify Single Document")
    
    # File upload
    uploaded_file = st.file_uploader(
        "Upload document (PDF or TXT)",
        type=['pdf', 'txt'],
        help="Upload invoice, receipt, bank statement, or any financial document"
    )
    
    if uploaded_file:
        st.success(f"✅ Uploaded: {uploaded_file.name}")
        
        if st.button("🔍 Classify Document", type="primary"):
            with st.spinner("Classifying document..."):
                # Read file
                file_content = uploaded_file.read()
                
                # Classify
                result = classifier.classify_document_from_file(
                    file_content,
                    uploaded_file.name
                )
            
            # Display results
            st.markdown("---")
            st.markdown("### 📊 Classification Results")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                category = result['category']
                emoji = category.split()[0] if any(c in category for c in '📄🧾💰📊📋📝📁') else '📄'
                st.markdown(f"#### {emoji}")
                st.markdown(f"**{category}**")
            
            with col2:
                confidence = result['confidence'] * 100
                st.metric("Confidence", f"{confidence:.1f}%")
                
                if confidence >= 80:
                    st.success("High confidence")
                elif confidence >= 60:
                    st.info("Medium confidence")
                else:
                    st.warning("Low confidence")
            
            with col3:
                st.metric("Text Length", f"{result.get('text_length', 0):,} chars")
            
            # Description
            st.info(f"ℹ️ {result['description']}")
            
            # Probability chart
            st.markdown("#### 📊 Classification Probabilities")
            
            probs = result['probabilities']
            prob_df = pd.DataFrame({
                'Category': list(probs.keys()),
                'Probability': list(probs.values())
            }).sort_values('Probability', ascending=False)
            
            fig = px.bar(
                prob_df,
                x='Category',
                y='Probability',
                color='Probability',
                color_continuous_scale='Blues'
            )
            fig.update_layout(showlegend=False, height=400)
            st.plotly_chart(fig, use_container_width=True)
            
            # Save to history
            if 'classification_history' not in st.session_state:
                st.session_state['classification_history'] = []
            
            st.session_state['classification_history'].append(result)

def show_batch_classification(classifier):
    """Classify multiple documents"""
    
    st.markdown("### 📁 Batch Classification")
    st.info("Upload multiple documents to classify them all at once")
    
    # Multiple file upload
    uploaded_files = st.file_uploader(
        "Upload documents (PDF or TXT)",
        type=['pdf', 'txt'],
        accept_multiple_files=True,
        key="batch_upload"
    )
    
    if uploaded_files:
        st.success(f"✅ Uploaded {len(uploaded_files)} documents")
        
        if st.button("🔍 Classify All", type="primary"):
            results = []
            
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            for idx, file in enumerate(uploaded_files):
                status_text.text(f"Classifying {idx+1}/{len(uploaded_files)}: {file.name}")
                
                # Read and classify
                file_content = file.read()
                result = classifier.classify_document_from_file(file_content, file.name)
                results.append(result)
                
                progress_bar.progress((idx + 1) / len(uploaded_files))
            
            status_text.text("✅ Classification complete!")
            
            # Display results
            st.markdown("---")
            st.markdown("### 📊 Batch Results")
            
            # Summary metrics
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Total Documents", len(results))
            
            with col2:
                avg_conf = sum(r['confidence'] for r in results) / len(results) * 100
                st.metric("Average Confidence", f"{avg_conf:.1f}%")
            
            with col3:
                categories = set(r['category'] for r in results)
                st.metric("Unique Categories", len(categories))
            
            # Results table
            st.markdown("#### 📋 Detailed Results")
            
            results_df = pd.DataFrame([{
                'Filename': r['filename'],
                'Category': r['category'],
                'Confidence': f"{r['confidence']*100:.1f}%",
                'Text Length': f"{r.get('text_length', 0):,}"
            } for r in results])
            
            st.dataframe(results_df, use_container_width=True)
            
            # Category distribution
            st.markdown("#### 📊 Category Distribution")
            
            category_counts = results_df['Category'].value_counts()
            
            fig = px.pie(
                values=category_counts.values,
                names=category_counts.index,
                hole=0.3
            )
            st.plotly_chart(fig, use_container_width=True)
            
            # Save to history
            if 'classification_history' not in st.session_state:
                st.session_state['classification_history'] = []
            
            st.session_state['classification_history'].extend(results)
            
            # Download results
            csv = results_df.to_csv(index=False)
            st.download_button(
                label="📥 Download Results (CSV)",
                data=csv,
                file_name="classification_results.csv",
                mime="text/csv"
            )

def show_classification_stats(classifier):
    """Show classification statistics"""
    
    st.markdown("### 📊 Classification Statistics")
    
    if 'classification_history' not in st.session_state or not st.session_state['classification_history']:
        st.info("ℹ️ No classification history yet. Classify some documents first!")
        return
    
    history = st.session_state['classification_history']
    stats = classifier.get_category_stats(history)
    
    # Overall stats
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Total Classified", stats['total_documents'])
    
    with col2:
        st.metric("Categories Used", len(stats['category_distribution']))
    
    with col3:
        if stats['most_common_category']:
            st.metric("Most Common", stats['most_common_category'])
    
    # Category distribution
    st.markdown("#### 📊 Category Distribution")
    
    dist_df = pd.DataFrame({
        'Category': list(stats['category_distribution'].keys()),
        'Count': list(stats['category_distribution'].values())
    }).sort_values('Count', ascending=False)
    
    fig = px.bar(
        dist_df,
        x='Category',
        y='Count',
        color='Count',
        color_continuous_scale='Viridis'
    )
    st.plotly_chart(fig, use_container_width=True)
    
    # Confidence by category
    if stats['average_confidence']:
        st.markdown("#### 📈 Average Confidence by Category")
        
        conf_df = pd.DataFrame({
            'Category': list(stats['average_confidence'].keys()),
            'Confidence': [v*100 for v in stats['average_confidence'].values()]
        }).sort_values('Confidence', ascending=False)
        
        fig = px.bar(
            conf_df,
            x='Category',
            y='Confidence',
            color='Confidence',
            color_continuous_scale='RdYlGn'
        )
        fig.update_layout(yaxis_title="Confidence (%)")
        st.plotly_chart(fig, use_container_width=True)
    
    # Clear history button
    if st.button("🗑️ Clear Classification History"):
        st.session_state['classification_history'] = []
        st.success("✅ History cleared!")
        st.rerun()

