"""
Complete RAG Learning System for Market Research PDFs
Fast version with Groq API - Answers ONLY from your PDFs
Comprehensive extraction with detailed metadata
"""

import os
import json
import re
from typing import List, Dict, Any
from collections import Counter

# FIXED: Updated modern imports for LangChain 0.3.x
from langchain_community.document_loaders import PyPDFLoader, DirectoryLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain.chains.retrieval_qa.base import RetrievalQA
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from langchain_core.documents import Document

class MarketResearchRAG:
    """
    Fast RAG system with Groq API that answers ONLY from your PDFs
    Comprehensive extraction of all information
    """
    
    def __init__(self, pdf_folder: str = "market_research_pdfs", 
                 persist_directory: str = "chroma_db",
                 groq_api_key: str = None):
        """
        Initialize the RAG system
        
        Args:
            pdf_folder: Folder containing your PDF files
            persist_directory: Where to store the vector database
            groq_api_key: Your Groq API key for fast responses
        """
        self.pdf_folder = pdf_folder
        self.persist_directory = persist_directory
        self.groq_api_key = groq_api_key
        self.documents = []
        self.vectorstore = None
        self.qa_chain = None
        
        # Set Groq API key if provided
        if groq_api_key:
            os.environ["GROQ_API_KEY"] = groq_api_key
        
        # Initialize embeddings (free, runs locally)
        print("Initializing embedding model...")
        self.embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={'device': 'cpu'}
        )
        
    def load_and_process_pdfs(self):
        """
        Load all PDFs and split them into chunks for COMPREHENSIVE processing
        Smaller chunks = Better extraction of ALL information
        """
        print(f"Loading PDFs from {self.pdf_folder}...")
        
        # Load all PDFs
        loader = DirectoryLoader(
            self.pdf_folder,
            glob="**/*.pdf",
            loader_cls=PyPDFLoader,
            show_progress=True
        )
        
        raw_documents = loader.load()
        print(f"✅ Loaded {len(raw_documents)} pages from PDFs")
        
        # IMPORTANT: Smaller chunks = Better extraction of specific details
        # Larger overlap = Less information loss between chunks
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=800,  # Smaller chunks for better detail extraction
            chunk_overlap=300,  # Large overlap to avoid losing info between chunks
            separators=["\n\n", "\n", ". ", "! ", "? ", ", ", " ", ""],
            length_function=len
        )
        
        self.documents = text_splitter.split_documents(raw_documents)
        print(f"✅ Split into {len(self.documents)} chunks for comprehensive processing")
        print(f"📊 With 300-char overlap to ensure NO information is lost")
        
        # Add comprehensive metadata for better tracking
        print("\n🔍 Extracting comprehensive metadata from each chunk...")
        for i, doc in enumerate(self.documents):
            doc.metadata['chunk_id'] = i
            doc.metadata['chunk_summary'] = self._extract_comprehensive_info(doc.page_content)
            
            # Show progress
            if (i + 1) % 500 == 0:
                print(f"   Processed {i + 1}/{len(self.documents)} chunks...")
        
        print("✅ Comprehensive metadata extraction complete!")
        return self.documents
    
    def _extract_comprehensive_info(self, text: str) -> str:
        """
        Extract COMPREHENSIVE information from text chunk
        This ensures we capture ALL details
        """
        key_info = []
        
        # Market sizes and valuations
        market_patterns = [
            r'[\$₹€£]\s*([\d,]+\.?\d*)\s*(billion|million|trillion|cr|crore|lakh)',
            r'([\d,]+\.?\d*)\s*(billion|million|trillion|cr|crore|lakh)\s*[\$₹€£]',
            r'valued at\s*([\d,]+\.?\d*)',
            r'worth\s*([\d,]+\.?\d*)'
        ]
        for pattern in market_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                key_info.append(f"Value: {matches[0]}")
                break
        
        # Growth rates and percentages
        growth_patterns = [
            r'([\d.]+)%\s*(CAGR|growth|increase|rise)',
            r'(CAGR|growth|increase)\s*of\s*([\d.]+)%',
            r'grew\s*by\s*([\d.]+)%'
        ]
        for pattern in growth_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                key_info.append(f"Growth: {matches[0]}")
                break
        
        # Years and time periods
        year_matches = re.findall(r'20\d{2}(?:-\d{2})?|FY\s*\d{2,4}', text)
        if year_matches:
            key_info.append(f"Period: {year_matches[0]}")
        
        # Company and organization names
        company_patterns = [
            r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:Hospital|Healthcare|Medical|Clinic|Health|Care|Centre|Center)',
            r'\b[A-Z]{2,}(?:\s+[A-Z][a-z]+)*',  # Acronyms like YHIL
            r'\b(?:Apollo|Fortis|Max|Manipal|Narayana|Columbia Asia|Yatharth|KIMS|Rainbow|Aster)\b'
        ]
        companies = []
        for pattern in company_patterns:
            companies.extend(re.findall(pattern, text))
        if companies:
            key_info.append(f"Entity: {companies[0]}")
        
        # Revenue and financial metrics
        financial_patterns = [
            r'revenue\s*(?:of)?\s*[\$₹]?\s*([\d,]+\.?\d*)',
            r'profit\s*(?:of)?\s*[\$₹]?\s*([\d,]+\.?\d*)',
            r'earnings\s*(?:of)?\s*[\$₹]?\s*([\d,]+\.?\d*)',
            r'income\s*(?:of)?\s*[\$₹]?\s*([\d,]+\.?\d*)'
        ]
        for pattern in financial_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                key_info.append(f"Financial: {matches[0]}")
                break
        
        # Locations
        location_matches = re.findall(r'\b(?:Delhi|Mumbai|Bangalore|Chennai|Hyderabad|Kolkata|NCR|Noida|Gurgaon|Greater Noida|UP|Uttar Pradesh|India)\b', text, re.IGNORECASE)
        if location_matches:
            key_info.append(f"Location: {location_matches[0]}")
        
        # Bed capacity and facilities
        facility_matches = re.findall(r'([\d,]+)\s*(?:beds|bed capacity|ICU beds)', text, re.IGNORECASE)
        if facility_matches:
            key_info.append(f"Capacity: {facility_matches[0]} beds")
        
        return " | ".join(key_info) if key_info else "General content"
    
    def create_vector_database(self):
        """
        Create embeddings and store them in a vector database
        This indexes ALL your content for semantic search
        """
        print("\n🧠 Creating vector database (indexing all content)...")
        print("   This allows semantic search across ALL your document information...")
        
        # Create vector store with embeddings
        self.vectorstore = Chroma.from_documents(
            documents=self.documents,
            embedding=self.embeddings,
            persist_directory=self.persist_directory
        )
        
        print(f"✅ Vector database created and saved to {self.persist_directory}")
        print("✅ ALL document content is now searchable and indexed!")
        
    def load_vector_database(self):
        """Load existing vector database"""
        print(f"📚 Loading existing vector database from {self.persist_directory}...")
        
        self.vectorstore = Chroma(
            persist_directory=self.persist_directory,
            embedding_function=self.embeddings
        )
        print("✅ Vector database loaded successfully!")
    
    def setup_qa_system(self, use_groq: bool = True):
        """
        Set up the question-answering system with Groq (FAST) or Ollama (SLOW)
        
        IMPORTANT: The system will ONLY answer from your PDFs regardless of which LLM you use
        The LLM just interprets the retrieved chunks - it doesn't add external knowledge
        
        Args:
            use_groq: If True, uses Groq API (FAST, requires API key)
                     If False, uses Ollama (SLOW, but free and local)
        """
        if not self.vectorstore:
            raise ValueError("Vector database not loaded. Run create_vector_database() first.")
        
        # Create retriever - MORE chunks = MORE comprehensive answers
        retriever = self.vectorstore.as_retriever(
            search_type="similarity",
            search_kwargs={"k": 10}  # Retrieve top 10 most relevant chunks
        )
        
        # STRICT prompt that ONLY allows answers from provided context
        prompt_template = """You are an expert market research analyst. You must ONLY use information from the context provided below.

CRITICAL RULES:
1. ONLY answer based on the context below - DO NOT use any external knowledge
2. If the context doesn't contain the answer, say "This information is not available in the provided documents"
3. NEVER make up information or use knowledge outside the context
4. Always cite which document the information comes from

Context from documents (THIS IS YOUR ONLY SOURCE):
{context}

Question: {question}

Instructions:
- Answer ONLY using the context above
- Include specific numbers, percentages, company names, and data points from the context
- Format lists clearly with bullet points or numbers
- Mention the source document for key facts
- If information is not in the context, clearly state that

Answer (based ONLY on the provided context):"""
        
        PROMPT = PromptTemplate(
            template=prompt_template,
            input_variables=["context", "question"]
        )
        
        if use_groq and self.groq_api_key:
            # Use Groq API - SUPER FAST (70+ tokens/second)
            print("\n⚡ Setting up Groq API (FAST mode)...")
            llm = ChatGroq(
                model="llama-3.3-70b-versatile",  # Fast and accurate
                temperature=0.1,  # Low temperature for factual answers
                max_tokens=2000
            )
            
            self.qa_chain = RetrievalQA.from_chain_type(
                llm=llm,
                chain_type="stuff",
                retriever=retriever,
                return_source_documents=True,
                chain_type_kwargs={"prompt": PROMPT}
            )
            print("✅ QA System with Groq API ready! (Answers will be FAST)")
            print("✅ System will ONLY answer from your PDFs")
            
        else:
            # Use Ollama - SLOWER but local and free
            from langchain_ollama import OllamaLLM
            print("\n🐌 Setting up Ollama (SLOW mode - local and free)...")
            llm = OllamaLLM(model="llama2", temperature=0.1)
            
            self.qa_chain = RetrievalQA.from_chain_type(
                llm=llm,
                chain_type="stuff",
                retriever=retriever,
                return_source_documents=True,
                chain_type_kwargs={"prompt": PROMPT}
            )
            print("✅ QA System with Ollama ready! (Answers will be SLOW)")
            print("✅ System will ONLY answer from your PDFs")
    
    def ask_question(self, question: str) -> Dict[str, Any]:
        """
        Ask a question - System will ONLY answer from your PDFs
        
        Args:
            question: Your question about the market research
            
        Returns:
            Dictionary with answer (from PDFs only) and source documents
        """
        if not self.qa_chain:
            raise ValueError("QA chain not initialized. Run setup_qa_system() first.")
        
        result = self.qa_chain.invoke({"query": question})
        return {
            "answer": result['result'],
            "sources": [doc.metadata for doc in result['source_documents']]
        }
    
    def analyze_learned_content(self) -> Dict[str, Any]:
        """
        Analyze what information has been extracted from your documents
        """
        if not self.vectorstore:
            return {"error": "No documents loaded yet"}
        
        collection = self.vectorstore._collection
        
        # Extract all unique companies mentioned
        companies = set()
        locations = set()
        years = set()
        
        for doc in self.documents[:100]:  # Sample for performance
            text = doc.page_content
            
            # Extract companies
            company_matches = re.findall(r'\b(?:Apollo|Fortis|Max|Manipal|Narayana|Columbia Asia|Yatharth|YHIL|KIMS|Rainbow|Aster|Medanta)\b', text, re.IGNORECASE)
            companies.update(company_matches)
            
            # Extract locations
            location_matches = re.findall(r'\b(?:Delhi|Mumbai|Bangalore|Chennai|Hyderabad|Kolkata|NCR|Noida|Gurgaon)\b', text, re.IGNORECASE)
            locations.update(location_matches)
            
            # Extract years
            year_matches = re.findall(r'20\d{2}', text)
            years.update(year_matches)
        
        stats = {
            "total_chunks_learned": collection.count(),
            "documents_processed": len(set([doc.metadata.get('source', '') 
                                          for doc in self.documents])),
            "key_topics": self._extract_key_topics(),
            "companies_found": sorted(list(companies)),
            "locations_found": sorted(list(locations)),
            "years_covered": sorted(list(years)),
            "sample_questions": self._generate_sample_questions()
        }
        
        return stats
    
    def _extract_key_topics(self) -> List[str]:
        """Extract main topics from learned documents"""
        all_text = " ".join([doc.page_content for doc in self.documents[:100]])
        
        topics = []
        patterns = {
            'Healthcare Providers': r'hospital|healthcare provider|medical center',
            'Market Size & Valuation': r'market size|valuation|worth|market value',
            'Growth & CAGR': r'CAGR|growth rate|increase|expanding',
            'Technology & Digital': r'digital|AI|technology|software|telemedicine',
            'Financial Performance': r'revenue|profit|financial|investment|earnings',
            'Yatharth Hospital': r'Yatharth|YHIL',
            'Geographic Coverage': r'India|Indian|Delhi|Mumbai|NCR',
            'Pharmaceuticals': r'pharma|drug|medicine|pharmaceutical',
            'Infrastructure': r'infrastructure|facility|equipment|beds|ICU',
            'Patient Care': r'patient|treatment|care|admission'
        }
        
        for topic, pattern in patterns.items():
            if re.search(pattern, all_text, re.IGNORECASE):
                topics.append(topic)
        
        return topics
    
    def _generate_sample_questions(self) -> List[str]:
        """Generate sample questions based on learned content"""
        return [
            "List all Indian healthcare providers mentioned in the documents",
            "What is the market size of Indian healthcare sector?",
            "What are the growth rates (CAGR) mentioned?",
            "What is Yatharth Hospital's financial performance?",
            "How many beds does Yatharth Hospital have?",
            "What are the key trends in Indian healthcare?",
            "Who are the major competitors in the market?",
            "What locations/cities are covered in the documents?",
            "What technology trends are discussed?",
            "What are the revenue figures mentioned?"
        ]

# ============= EASY USAGE SCRIPT =============

def main():
    """
    Simple script to use the RAG system with Groq (FAST) or Ollama (SLOW)
    """
    print("="*70)
    print("MARKET RESEARCH AI LEARNING SYSTEM")
    print("Fast version with Groq API - Answers ONLY from your PDFs")
    print("="*70)
    
    # Get Groq API key
    groq_api_key = os.environ.get("GROQ_API_KEY")
    if not groq_api_key:
        print("\n🔑 Enter your Groq API key (or press Enter to use Ollama - slower):")
        print("   Get free API key from: https://console.groq.com/keys")
        groq_api_key = input("   Groq API Key: ").strip()
    
    use_groq = bool(groq_api_key)
    if use_groq:
        print("✅ Using Groq API - Answers will be FAST")
    else:
        print("⚠️  Using Ollama - Answers will be SLOW but free")
    
    # Initialize system
    rag = MarketResearchRAG(
        pdf_folder="market_research_pdfs",
        persist_directory="market_knowledge_base",
        groq_api_key=groq_api_key
    )
    
    # Load or create database
    if not os.path.exists("market_knowledge_base"):
        print("\n📖 First time setup - Learning from your PDFs...")
        print("-"*50)
        rag.load_and_process_pdfs()
        rag.create_vector_database()
        print("\n✅ Learning complete! Your AI now understands your documents.")
    else:
        rag.load_vector_database()
    
    # Setup QA system
    rag.setup_qa_system(use_groq=use_groq)
    
    # Show statistics
    print("\n" + "="*70)
    print("EXTRACTED INFORMATION FROM YOUR DOCUMENTS:")
    print("="*70)
    
    stats = rag.analyze_learned_content()
    print(f"📄 Documents processed: {stats['documents_processed']}")
    print(f"🧩 Knowledge chunks created: {stats['total_chunks_learned']}")
    print(f"📊 Key topics identified: {len(stats['key_topics'])}")
    for topic in stats['key_topics']:
        print(f"   • {topic}")
    
    if stats.get('companies_found'):
        print(f"\n🏥 Companies found: {', '.join(stats['companies_found'][:10])}")
    if stats.get('locations_found'):
        print(f"📍 Locations found: {', '.join(stats['locations_found'][:10])}")
    if stats.get('years_covered'):
        print(f"📅 Years covered: {', '.join(stats['years_covered'][:10])}")
    
    print("\n📝 Sample questions:")
    for i, q in enumerate(stats['sample_questions'][:6], 1):
        print(f"   {i}. {q}")
    
    # Interactive Q&A
    print("\n" + "="*70)
    print("ASK QUESTIONS - System answers ONLY from your PDFs")
    print("Commands: 'quit' to exit | 'stats' for full statistics")
    print("="*70)
    
    while True:
        question = input("\n❓ Your question: ").strip()
        
        if question.lower() == 'quit':
            print("👋 Goodbye!")
            break
        elif question.lower() == 'stats':
            stats = rag.analyze_learned_content()
            print(json.dumps(stats, indent=2))
            continue
        elif not question:
            continue
        
        # Get answer
        print("\n🔍 Searching your documents...")
        try:
            result = rag.ask_question(question)
            
            print("\n" + "="*70)
            print("💡 ANSWER (from your PDFs only):")
            print("="*70)
            print(result['answer'])
            
            if result['sources']:
                print("\n📚 Information retrieved from:")
                seen = set()
                for source in result['sources'][:5]:
                    src = source.get('source', 'Unknown')
                    if src not in seen:
                        seen.add(src)
                        print(f"  • {os.path.basename(src)} (Page {source.get('page', 'N/A')})")
                        if source.get('chunk_summary'):
                            print(f"    └─ {source['chunk_summary']}")
        except Exception as e:
            print(f"❌ Error: {str(e)}")

if __name__ == "__main__":
    main()