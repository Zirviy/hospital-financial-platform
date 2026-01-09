"""
Advanced OCR Page
Turn scanned PDFs/images into structured financial data
"""

import streamlit as st
import pandas as pd
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from services.advanced_ocr_service import AdvancedOCRService

def show():
    """Main advanced OCR page"""
    
    st.title("🔍 Advanced OCR - Financial Document Structuring")
    st.markdown("Turn scanned documents into structured financial data")
    
    # Initialize service
    if 'advanced_ocr' not in st.session_state:
        with st.spinner("Initializing OCR system..."):
            st.session_state['advanced_ocr'] = AdvancedOCRService()
    
    ocr_service = st.session_state['advanced_ocr']
    
    # Info
    st.info("""
    📄 **What This Does:**
    - Converts scanned PDFs/images to structured data
    - Extracts Balance Sheet, P&L, Cash Flow data
    - Handles both printed and handwritten documents
    - Output compatible with other modules
    """)
    
    # Show TrOCR status
    if ocr_service.trocr_available:
        st.success("✅ TrOCR Available - Can process handwritten documents")
    else:
        st.warning("⚠️ TrOCR Not Available - Using Tesseract only (printed text)")
    
    tab1, tab2 = st.tabs(["📄 Process Document", "📊 View Results"])
    
    with tab1:
        show_document_processing(ocr_service)
    
    with tab2:
        show_results()

def show_document_processing(ocr_service):
    """Process uploaded document"""
    
    st.markdown("### 📤 Upload Scanned Document")
    
    # File upload
    uploaded_file = st.file_uploader(
        "Upload scanned financial document",
        type=['pdf', 'png', 'jpg', 'jpeg', 'tiff'],
        help="Upload scanned balance sheet, P&L statement, or cash flow statement"
    )
    
    if uploaded_file:
        st.success(f"✅ Uploaded: {uploaded_file.name}")
        
        # Preview (for images)
        if uploaded_file.type.startswith('image'):
            st.image(uploaded_file, caption="Uploaded Image", use_column_width=True)
        
        # Options
        col1, col2 = st.columns(2)
        
        with col1:
            use_handwriting = st.checkbox(
                "📝 Handwritten Document",
                help="Enable TrOCR for handwriting recognition (slower but more accurate for handwritten text)"
            )
        
        with col2:
            if not ocr_service.trocr_available and use_handwriting:
                st.warning("⚠️ TrOCR not available. Will use Tesseract.")
        
        # Process button
        if st.button("🚀 Process Document", type="primary"):
            with st.spinner("Processing document... This may take 1-2 minutes..."):
                # Read file
                file_content = uploaded_file.read()
                
                # Process
                result = ocr_service.process_document(
                    file_content,
                    uploaded_file.name,
                    use_handwriting=use_handwriting
                )
            
            # Store in session
            st.session_state['ocr_result'] = result
            
            # Show results
            st.success("✅ Document processed successfully!")
            
            # Quick summary
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Document Type", result['document_type'])
            
            with col2:
                st.metric("Pages", result['num_pages'])
            
            with col3:
                st.metric("Items Extracted", len(result['structured_data']['items']))
            
            with col4:
                st.metric("Tables Found", result['tables_found'])
            
            st.info(f"🔍 Extraction Method: {result['extraction_method']}")
            
            # Show raw text (expandable)
            with st.expander("📝 View Extracted Text"):
                st.text_area("Raw Text", result['raw_text'], height=300)

def show_results():
    """Show OCR results"""
    
    st.markdown("### 📊 Extraction Results")
    
    if 'ocr_result' not in st.session_state:
        st.info("ℹ️ No results yet. Please process a document first.")
        return
    
    result = st.session_state['ocr_result']
    structured = result['structured_data']
    
    # Show structured data
    if structured['items']:
        st.markdown("#### 📋 Extracted Financial Items")
        
        df = pd.DataFrame(structured['items'])
        
        # Group by category
        for category in df['category'].unique():
            with st.expander(f"📁 {category}"):
                category_df = df[df['category'] == category]
                st.dataframe(category_df, use_container_width=True)
                
                # Sum
                total = category_df['amount'].sum()
                st.metric(f"Total {category}", f"₹{total:,.0f}")
        
        # Export options
        st.markdown("---")
        st.markdown("#### 💾 Export Options")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            # CSV export
            csv = df.to_csv(index=False)
            st.download_button(
                "📥 Download CSV",
                csv,
                file_name="extracted_financial_data.csv",
                mime="text/csv"
            )
        
        with col2:
            # Excel export
            output_path = PROJECT_ROOT / "data" / "outputs" / "ocr_extracted_data.xlsx"
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            df.to_excel(output_path, index=False)
            
            with open(output_path, 'rb') as f:
                st.download_button(
                    "📥 Download Excel",
                    f,
                    file_name="extracted_financial_data.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
        
        with col3:
            # Use in other modules
            if st.button("📊 Use in Balance Sheet Module"):
                st.info("🚧 Integration with Balance Sheet coming soon!")
    else:
        st.warning("⚠️ No structured data extracted. Try with a clearer image.")