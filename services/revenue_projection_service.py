"""
Revenue Projection Service
Handles AI-powered revenue projections with Groq
"""

import os
import sys
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Import all the classes from the revenue extractor
from extractors.auto_revenue import (
    PDFExtractor,
    LLMInterpreter,
    ProjectionEngine,
    ExcelFormatter
)

class RevenueProjectionService:
    """Service for revenue projection operations"""
    
    def __init__(self):
        self.output_dir = PROJECT_ROOT / "data" / "outputs"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.groq_api_key = os.getenv("GROQ_API_KEY")
    
    def generate_projection(self, pdf_path: str):
        """
        Generate revenue projections from PDF
        
        Returns:
            dict with success status and projection data
        """
        try:
            # Check for Groq API key
            if not self.groq_api_key:
                return {
                    'success': False,
                    'error': 'GROQ_API_KEY not set. Please set it in environment variables.'
                }
            
            # Step 1: Extract text and numeric metrics
            extractor = PDFExtractor(pdf_path)
            chunks, raw_metrics, benchmarks = extractor.extract_all()
            
            # Step 2: LLM interpretation
            interpreter = LLMInterpreter(self.groq_api_key, benchmarks)
            result = interpreter.analyze_chunks(chunks, raw_metrics)
            
            hospital_data = result.get('hospitals', [])
            report_benchmarks = result.get('report_benchmarks', benchmarks)
            
            if not hospital_data:
                return {
                    'success': False,
                    'error': 'No hospital data could be extracted from the PDF'
                }
            
            # Step 3: Generate projections
            projection_engine = ProjectionEngine(hospital_data, report_benchmarks)
            inputs_df, base_df, pessimistic_df, optimistic_df = projection_engine.generate_projections()
            
            return {
                'success': True,
                'hospital_data': hospital_data,
                'inputs_df': inputs_df,
                'base_df': base_df,
                'pessimistic_df': pessimistic_df,
                'optimistic_df': optimistic_df,
                'benchmarks': report_benchmarks
            }
        
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def save_to_excel(self, inputs_df, base_df, pessimistic_df, optimistic_df, filename=None):
        """Save projections to Excel"""
        if filename is None:
            filename = "revenue_projection_calibrated.xlsx"
        
        output_path = self.output_dir / filename
        
        formatter = ExcelFormatter(inputs_df, base_df, pessimistic_df, optimistic_df)
        formatter.export_all(str(output_path))
        
        return output_path