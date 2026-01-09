"""
Market Research AI Page
RAG-based document Q&A system with Groq
"""

import streamlit as st
import os
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from services.market_research_service import MarketResearchRAG

def show():
    """Main market research page"""
    
    st.title("🔍 Market Research AI")
    st.markdown("AI-powered Q&A system - Answers ONLY from your research documents")
    
    # Check for Groq API key
    groq_key = os.getenv("GROQ_API_KEY")
    if not groq_key:
        st.warning("⚠️ GROQ_API_KEY not set. System will use Ollama (slower)")
        with st.expander("How to set Groq API key"):
            st.code("""
# Windows PowerShell
$env:GROQ_API_KEY="your_key_here"

# Mac/Linux
export GROQ_API_KEY="your_key_here"
            """)
    
    tab1, tab2, tab3 = st.tabs(["📚 Setup Knowledge Base", "❓ Ask Questions", "📊 Statistics"])
    
    with tab1:
        show_setup_section()
    
    with tab2:
        show_qa_section()
    
    with tab3:
        show_stats_section()

def show_setup_section():
    """Setup and PDF upload section"""
    
    st.markdown("### 📤 Upload Research Documents")
    
    # Check if database exists
    db_path = PROJECT_ROOT / "database" / "chroma_db"
    db_exists = db_path.exists() and any(db_path.iterdir())
    
    if db_exists:
        st.success("✅ Knowledge base already exists!")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔄 Rebuild Knowledge Base", key="rebuild", type="secondary"):
                # IMPORTANT: Clear session state FIRST to close database connections
                if 'rag_system' in st.session_state:
                    # Close any open connections
                    try:
                        if hasattr(st.session_state['rag_system'], 'vectorstore'):
                            if hasattr(st.session_state['rag_system'].vectorstore, '_client'):
                                st.session_state['rag_system'].vectorstore._client = None
                    except:
                        pass
                    del st.session_state['rag_system']
                
                # Wait a moment for connections to close
                import time
                time.sleep(1)
                
                # Now delete the database
                import shutil
                try:
                    if db_path.exists():
                        shutil.rmtree(db_path)
                        st.success("🗑️ Old database deleted!")
                except Exception as e:
                    st.error(f"❌ Error deleting database: {str(e)}")
                    st.warning("⚠️ Please manually delete the database folder and restart:")
                    st.code(f"rd /s /q \"{db_path}\"")
                    return
                
                st.info("👇 Now click 'Build Knowledge Base' below")
                st.rerun()
        
        with col2:
            if st.button("🗑️ Delete Knowledge Base", key="delete", type="secondary"):
                # Clear session state first
                if 'rag_system' in st.session_state:
                    try:
                        if hasattr(st.session_state['rag_system'], 'vectorstore'):
                            if hasattr(st.session_state['rag_system'].vectorstore, '_client'):
                                st.session_state['rag_system'].vectorstore._client = None
                    except:
                        pass
                    del st.session_state['rag_system']
                
                import time
                time.sleep(1)
                
                import shutil
                try:
                    if db_path.exists():
                        shutil.rmtree(db_path)
                        st.success("✅ Knowledge base deleted!")
                        st.rerun()
                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")
    else:
        st.info("📖 First time setup - Upload your research PDFs")
    
    # Show existing PDFs
    pdf_dir = PROJECT_ROOT / "data" / "market_research_pdfs"
    if pdf_dir.exists():
        existing_pdfs = list(pdf_dir.glob("*.pdf"))
        if existing_pdfs:
            st.markdown(f"### 📄 PDFs in folder ({len(existing_pdfs)} files)")
            for pdf in existing_pdfs[:5]:  # Show first 5
                st.write(f"✅ {pdf.name}")
            if len(existing_pdfs) > 5:
                st.write(f"... and {len(existing_pdfs) - 5} more")
    
    # File uploader
    uploaded_files = st.file_uploader(
        "Upload additional PDF documents",
        type=['pdf'],
        accept_multiple_files=True,
        key="rag_upload"
    )
    
    if uploaded_files:
        pdf_dir = PROJECT_ROOT / "data" / "market_research_pdfs"
        pdf_dir.mkdir(parents=True, exist_ok=True)
        
        st.markdown("### 📄 Newly Uploaded Files:")
        for file in uploaded_files:
            file_path = pdf_dir / file.name
            with open(file_path, "wb") as f:
                f.write(file.getvalue())
            st.write(f"✅ {file.name}")
    
    # Build button
    if st.button("🧠 Build Knowledge Base", type="primary", key="build_kb"):
        # Check if PDFs exist
        pdf_dir = PROJECT_ROOT / "data" / "market_research_pdfs"
        if not pdf_dir.exists() or not list(pdf_dir.glob("*.pdf")):
            st.error("❌ No PDFs found! Please upload PDFs first.")
            return
        
        # Clear any existing session
        if 'rag_system' in st.session_state:
            try:
                if hasattr(st.session_state['rag_system'], 'vectorstore'):
                    if hasattr(st.session_state['rag_system'].vectorstore, '_client'):
                        st.session_state['rag_system'].vectorstore._client = None
            except:
                pass
            del st.session_state['rag_system']
        
        # Delete old database if exists
        if db_path.exists():
            import shutil
            import time
            time.sleep(1)  # Wait for connections to close
            try:
                shutil.rmtree(db_path)
                st.info("🗑️ Removed old database...")
            except Exception as e:
                st.error(f"❌ Cannot delete old database: {str(e)}")
                st.warning("⚠️ Please close this page, manually delete the database, and try again:")
                st.code(f"rd /s /q \"{db_path}\"")
                return
        
        with st.spinner("Building knowledge base... This may take 3-5 minutes..."):
            try:
                # Initialize RAG system
                groq_key = os.getenv("GROQ_API_KEY")
                rag = MarketResearchRAG(
                    pdf_folder=str(pdf_dir),
                    persist_directory=str(db_path),
                    groq_api_key=groq_key
                )
                
                # Load and process PDFs
                rag.load_and_process_pdfs()
                rag.create_vector_database()
                rag.setup_qa_system(use_groq=bool(groq_key))
                
                # Store in session state
                st.session_state['rag_system'] = rag
                
                st.success("✅ Knowledge base built successfully!")
                st.balloons()
                
                # Force refresh
                st.rerun()
                
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
                import traceback
                with st.expander("Show error details"):
                    st.code(traceback.format_exc())

def show_qa_section():
    """Q&A section"""
    
    st.markdown("### 💬 Ask Questions About Your Documents")
    
    db_path = PROJECT_ROOT / "database" / "chroma_db"
    
    # Check if database exists
    if not db_path.exists() or not any(db_path.iterdir()):
        st.warning("⚠️ No knowledge base found.")
        st.info("👈 Please go to 'Setup Knowledge Base' tab and build the knowledge base first.")
        if st.button("Go to Setup", type="primary"):
            st.info("Click the 'Setup Knowledge Base' tab above ☝️")
        return
    
    # Initialize RAG system
    try:
        # Always reload fresh to avoid session issues
        with st.spinner("🔄 Loading knowledge base..."):
            groq_key = os.getenv("GROQ_API_KEY")
            
            if groq_key:
                st.info("✅ Using Groq API for fast responses")
            else:
                st.warning("⚠️ GROQ_API_KEY not set - using slower mode")
            
            rag = MarketResearchRAG(
                pdf_folder=str(PROJECT_ROOT / "data" / "market_research_pdfs"),
                persist_directory=str(db_path),
                groq_api_key=groq_key
            )
            
            rag.load_vector_database()
            rag.setup_qa_system(use_groq=bool(groq_key))
            
            # Store in session
            st.session_state['rag_system'] = rag
            
        st.success("🤖 AI is ready to answer your questions!")
        
    except Exception as e:
        st.error(f"❌ Error loading knowledge base: {str(e)}")
        st.warning("Try rebuilding the knowledge base in the Setup tab.")
        with st.expander("Show error details"):
            import traceback
            st.code(traceback.format_exc())
        return
    
    # Show sample questions
    st.markdown("#### 📝 Sample Questions")
    with st.expander("Click to see sample questions", expanded=True):
        sample_questions = [
            "What is the market size of Indian healthcare sector?",
            "List all hospital providers mentioned in the documents",
            "What are the growth rates (CAGR) mentioned?",
            "What is Yatharth Hospital's financial performance?",
            "How many beds does Yatharth Hospital have?",
            "What are the key trends in Indian healthcare?",
            "Who are the major competitors in the market?",
            "What locations/cities are covered in the documents?",
        ]
        
        cols = st.columns(2)
        for idx, q in enumerate(sample_questions):
            col = cols[idx % 2]
            with col:
                if st.button(q, key=f"sample_{idx}", use_container_width=True):
                    st.session_state['current_question'] = q
                    st.rerun()
    
    st.markdown("---")
    
    # Question input
    question = st.text_area(
        "💬 Type your question here:",
        value=st.session_state.get('current_question', ''),
        placeholder="Example: What is Yatharth Hospital's revenue?",
        height=100,
        key="question_input"
    )
    
    col1, col2 = st.columns([4, 1])
    with col1:
        ask_button = st.button("🔍 Get Answer", type="primary", use_container_width=True, key="ask_btn")
    with col2:
        if st.button("🗑️ Clear", use_container_width=True, key="clear_btn"):
            st.session_state['current_question'] = ''
            if 'last_answer' in st.session_state:
                del st.session_state['last_answer']
            if 'chat_history' in st.session_state:
                st.session_state['chat_history'] = []
            st.rerun()
    
    # Process question
    if ask_button and question.strip():
        with st.spinner("🤖 Searching your documents... (This may take 5-10 seconds)"):
            try:
                rag = st.session_state['rag_system']
                result = rag.ask_question(question)
                
                # Store result
                st.session_state['last_answer'] = result
                
                # Add to history
                if 'chat_history' not in st.session_state:
                    st.session_state['chat_history'] = []
                st.session_state['chat_history'].append((question, result['answer']))
                
                st.success("✅ Answer generated!")
                
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
                with st.expander("Show error details"):
                    import traceback
                    st.code(traceback.format_exc())
    
    # Display last answer
    if 'last_answer' in st.session_state:
        st.markdown("---")
        st.markdown("### 💡 Answer:")
        
        answer_container = st.container()
        with answer_container:
            st.markdown(st.session_state['last_answer']['answer'])
        
        # Show sources
        if st.session_state['last_answer'].get('sources'):
            with st.expander("📚 View Sources", expanded=False):
                st.markdown("**Information retrieved from:**")
                seen = set()
                for idx, source in enumerate(st.session_state['last_answer']['sources'][:5], 1):
                    src = source.get('source', 'Unknown')
                    if src not in seen:
                        seen.add(src)
                        st.write(f"**{idx}. {os.path.basename(src)}** (Page {source.get('page', 'N/A')})")
                        if source.get('chunk_summary'):
                            st.caption(f"└─ {source['chunk_summary']}")
    
    # Show chat history
    if 'chat_history' in st.session_state and st.session_state['chat_history']:
        st.markdown("---")
        st.markdown("### 📜 Recent Questions")
        
        for idx, (q, a) in enumerate(reversed(st.session_state['chat_history'][-5:]), 1):
            with st.expander(f"Q{idx}: {q[:60]}{'...' if len(q) > 60 else ''}"):
                st.markdown(f"**Question:** {q}")
                st.markdown(f"**Answer:** {a}")
                
def show_stats_section():
    """Statistics section"""
    
    if 'rag_system' not in st.session_state:
        st.warning("⚠️ Knowledge base not loaded")
        return
    
    st.markdown("### 📊 Knowledge Base Statistics")
    
    try:
        rag = st.session_state['rag_system']
        stats = rag.analyze_learned_content()
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Documents Processed", stats['documents_processed'])
        with col2:
            st.metric("Knowledge Chunks", stats['total_chunks_learned'])
        with col3:
            st.metric("Key Topics", len(stats['key_topics']))
        
        st.markdown("#### 🏷️ Key Topics Identified:")
        for topic in stats['key_topics']:
            st.write(f"• {topic}")
        
        if stats.get('companies_found'):
            st.markdown("#### 🏥 Companies Found:")
            st.write(", ".join(stats['companies_found']))
        
        if stats.get('locations_found'):
            st.markdown("#### 📍 Locations Covered:")
            st.write(", ".join(stats['locations_found']))
        
        if stats.get('years_covered'):
            st.markdown("#### 📅 Time Period:")
            st.write(", ".join(stats['years_covered']))
        
    except Exception as e:
        st.error(f"❌ Error: {str(e)}")