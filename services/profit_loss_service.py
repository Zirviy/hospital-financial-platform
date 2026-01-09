"""
Profit & Loss Service
Handles P&L extraction and processing
"""

import pandas as pd
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from extractors.profit_loss_extractor import ProfitLossExtractor

class ProfitLossService:
    """Service for P&L operations"""
    
    def __init__(self):
        self.extractor = ProfitLossExtractor()
        self.output_dir = PROJECT_ROOT / "data" / "outputs"
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def extract_profit_loss(self, pdf_path: str, diagnostic: bool = False):
        """Extract P&L from PDF"""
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
        """Save to Excel"""
        if filename is None:
            filename = "profit_loss_output.xlsx"
        
        output_path = self.output_dir / filename
        self.extractor.save_to_excel(categorized_data, str(output_path))
        return output_path