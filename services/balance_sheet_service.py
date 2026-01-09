"""
Balance Sheet Service
Handles balance sheet extraction and processing
"""

import pandas as pd
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from extractors.balance_sheet_extractor import BalanceSheetExtractor

class BalanceSheetService:
    """Service for balance sheet operations"""
    
    def __init__(self):
        self.extractor = BalanceSheetExtractor()
        self.output_dir = PROJECT_ROOT / "data" / "outputs"
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def extract_balance_sheet(self, pdf_path: str, diagnostic: bool = False):
        """
        Extract balance sheet from PDF
        
        Args:
            pdf_path: Path to PDF file
            diagnostic: If True, shows line structure instead of extracting
            
        Returns:
            dict with success status, data, and categorized data
        """
        try:
            all_items_df, categorized_data = self.extractor.process_annual_report(
                pdf_path, 
                diagnostic=diagnostic
            )
            
            if all_items_df.empty:
                return {
                    'success': False,
                    'error': 'No data extracted from PDF'
                }
            
            return {
                'success': True,
                'data': all_items_df,
                'categorized': categorized_data,
                'message': f'Successfully extracted {len(all_items_df)} line items'
            }
        
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def save_to_excel(self, categorized_data: dict, filename: str = None):
        """
        Save categorized data to Excel
        
        Args:
            categorized_data: Dictionary of categorized DataFrames
            filename: Optional output filename
            
        Returns:
            Path to saved file
        """
        if filename is None:
            filename = "balance_sheet_output.xlsx"
        
        output_path = self.output_dir / filename
        
        self.extractor.save_to_excel(categorized_data, str(output_path))
        
        return output_path