import pdfplumber
import pandas as pd
import re
from typing import Dict, List, Tuple
import numpy as np

class BalanceSheetExtractor:
    """
    Extracts and categorizes balance sheet data from annual report PDFs
    """
    
    def __init__(self):
        self.balance_sheet_keywords = [
            'standalone balance sheet',
            'consolidated balance sheet',
            'balance sheet',
            'statement of financial position',
        ]
        
        # Words that indicate junk lines to skip
        self.skip_patterns = [
            r'registration no',
            r'\bm\.no\b',
            r'dated:',
            r'place:',
            r'page \d+',
            r'^\d+$',  # Just a number
            r'corporate overview',
            r'statutory reports',
            r'financial statements',
            r'note nos',
            r'the accompanying notes',
            r'form an integral part',
        ]
        
    def extract_text_from_pdf(self, pdf_path: str) -> List[Dict]:
        """Extract text from PDF"""
        pages_data = []
        
        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages):
                try:
                    text = page.extract_text()
                    pages_data.append({
                        'page_num': page_num + 1,
                        'text': text if text else '',
                    })
                except Exception as e:
                    print(f"Warning: Error on page {page_num + 1}: {e}")
                    continue
        
        return pages_data
    
    def find_balance_sheet_pages(self, pages_data: List[Dict]) -> List[int]:
        """Find pages with balance sheet"""
        balance_sheet_pages = []
        
        for page in pages_data:
            text_lower = page['text'].lower()
            
            if any(keyword in text_lower for keyword in self.balance_sheet_keywords):
                if 'assets' in text_lower.split('\n')[0:30]:
                    balance_sheet_pages.append(page['page_num'])
        
        return balance_sheet_pages
    
    def is_junk_line(self, line: str) -> bool:
        """Check if line is header/footer junk"""
        line_lower = line.lower().strip()
        
        # Skip empty or very short lines
        if len(line_lower) < 3:
            return True
        
        # Check against skip patterns
        for pattern in self.skip_patterns:
            if re.search(pattern, line_lower):
                return True
        
        return False
    
    def parse_balance_sheet_section(self, page_text: str, page_num: int, diagnostic: bool = False) -> List[Dict]:
        """
        Parse balance sheet by finding the structured table area
        """
        lines = page_text.split('\n')
        extracted_data = []
        current_category = 'Unclassified'
        
        # Find year header
        year_pattern = r'\b(20\d{2}|19\d{2})\b'
        years = []
        year_line_idx = -1
        
        for idx, line in enumerate(lines[:30]):
            found_years = re.findall(year_pattern, line)
            if len(found_years) >= 2:
                years = found_years
                year_line_idx = idx
                break
        
        if not years:
            return []
        
        print(f"  Found years on page {page_num}: {years}")
        
        # Find where balance sheet content starts (after "ASSETS" or "Particulars")
        content_start_idx = year_line_idx + 1
        for idx in range(year_line_idx, min(year_line_idx + 10, len(lines))):
            if 'assets' in lines[idx].lower() or 'particulars' in lines[idx].lower():
                content_start_idx = idx + 1
                break
        
        # Find where balance sheet content ends (look for signature lines, notes)
        content_end_idx = len(lines)
        for idx in range(content_start_idx, len(lines)):
            line_lower = lines[idx].lower()
            if any(term in line_lower for term in ['as per our report', 'for and on behalf', 'chairman', 'director', 'chartered accountant']):
                content_end_idx = idx
                break
        
        print(f"  Content area: lines {content_start_idx} to {content_end_idx}")
        
        # DIAGNOSTIC MODE
        if diagnostic:
            print(f"\n  {'='*70}")
            print(f"  SHOWING FIRST 30 LINES IN CONTENT AREA:")
            print(f"  {'='*70}")
            for i in range(content_start_idx, min(content_start_idx + 30, content_end_idx)):
                line = lines[i]
                is_junk = self.is_junk_line(line)
                print(f"  Line {i:3d} [{'JUNK' if is_junk else 'OK  '}]: [{line}]")
            print(f"  {'='*70}\n")
            return []
        
        # Process lines in the content area
        for line_idx in range(content_start_idx, content_end_idx):
            line = lines[line_idx].strip()
            
            if not line or len(line) < 3:
                continue
            
            # Skip junk lines
            if self.is_junk_line(line):
                continue
            
            line_lower = line.lower()
            
            # Detect section headers and update category
            if 'non-current asset' in line_lower:
                current_category = 'Non-Current Assets'
                continue
            elif 'current asset' in line_lower and 'non' not in line_lower:
                current_category = 'Current Assets'
                continue
            elif 'non-current liabilit' in line_lower:
                current_category = 'Non-Current Liabilities'
                continue
            elif 'current liabilit' in line_lower and 'non' not in line_lower:
                current_category = 'Current Liabilities'
                continue
            elif 'equity' in line_lower and any(x in line_lower for x in ['share', 'attributable', 'owner']):
                current_category = 'Equity'
                continue
            
            # Skip lines that are just category headers without data
            if line_lower in ['financial assets', 'financial liabilities', 'provisions']:
                continue
            
            # NEW PARSING STRATEGY for format: "(a) Description noteNum value1 value2"
            # Extract all numbers from the line
            number_pattern = r'-?\d[\d,]*\.?\d*'
            all_numbers = re.findall(number_pattern, line)
            
            # Convert to floats, handling commas
            parsed_numbers = []
            for num_str in all_numbers:
                cleaned = num_str.replace(',', '')
                try:
                    num = float(cleaned)
                    parsed_numbers.append(num)
                except:
                    continue
            
            # Need at least one number
            if not parsed_numbers:
                continue
            
            # Filter out note references (small numbers 1-50 that appear early)
            # The pattern is: description, note (1-50), then actual values
            values = []
            for i, num in enumerate(parsed_numbers):
                # If it's a small number and we haven't collected values yet, it's likely a note reference
                if len(values) == 0 and 1 <= num <= 50 and i == 0:
                    continue  # Skip note reference
                else:
                    values.append(num)
            
            # If still no values or only note references, skip
            if not values:
                continue
            
            # Extract description (everything before first number)
            # Find position of first digit in line
            first_num_pos = re.search(r'\d', line)
            if not first_num_pos:
                continue
            
            description = line[:first_num_pos.start()].strip()
            
            # Clean up description
            # Remove leading (a), (b), (i), (ii) etc
            description = re.sub(r'^\([a-z]+\)\s*', '', description, flags=re.IGNORECASE)
            description = re.sub(r'^\([ivx]+\)\s*', '', description, flags=re.IGNORECASE)
            description = description.strip()
            
            # Skip if description is too short or empty
            if len(description) < 3:
                continue
            
            # Determine category for totals
            if line_lower.startswith('total'):
                if 'current asset' in line_lower:
                    current_category = 'Total Current Assets'
                elif 'non-current asset' in line_lower or 'non current asset' in line_lower:
                    current_category = 'Total Non-Current Assets'
                elif 'asset' in line_lower:
                    current_category = 'Total Assets'
                elif 'current liabilit' in line_lower and 'non' not in line_lower:
                    current_category = 'Total Current Liabilities'
                elif 'non-current liabilit' in line_lower:
                    current_category = 'Total Non-Current Liabilities'
                elif 'liabilit' in line_lower:
                    current_category = 'Total Liabilities'
                elif 'equity' in line_lower:
                    current_category = 'Total Equity'
            
            # Create data row
            data_row = {
                'Line Item': description,
                'Category': current_category,
                'Page': page_num
            }
            
            # Map values to years (take last N values where N = number of years)
            # This handles cases where note references are mixed in
            actual_values = values[-len(years):] if len(values) >= len(years) else values
            
            for i, year in enumerate(years):
                if i < len(actual_values):
                    data_row[f'FY{year}'] = actual_values[i]
                else:
                    data_row[f'FY{year}'] = np.nan
            
            extracted_data.append(data_row)
        
        return extracted_data
    
    def classify_line_item(self, item_name: str, current_category: str) -> str:
        """Refine classification"""
        if not item_name:
            return 'Unclassified'
        
        item_lower = item_name.lower()
        
        # Keep category if it's already a "Total" category
        if 'Total' in current_category:
            return current_category
        
        # Classification based on keywords
        if any(kw in item_lower for kw in ['property', 'plant', 'equipment', 'capital work']):
            return 'Non-Current Assets'
        elif any(kw in item_lower for kw in ['right-of-use', 'right of use']):
            return 'Non-Current Assets'
        elif any(kw in item_lower for kw in ['intangible', 'goodwill']):
            return 'Non-Current Assets'
        elif any(kw in item_lower for kw in ['investment', 'financial asset']) and 'current' not in item_lower:
            return 'Non-Current Assets'
        elif any(kw in item_lower for kw in ['deferred tax asset']):
            return 'Non-Current Assets'
        elif any(kw in item_lower for kw in ['other non-current']):
            return 'Non-Current Assets'
        elif any(kw in item_lower for kw in ['inventor', 'stock']):
            return 'Current Assets'
        elif any(kw in item_lower for kw in ['trade receivable', 'receivable']):
            return 'Current Assets'
        elif any(kw in item_lower for kw in ['cash', 'bank balance']):
            return 'Current Assets'
        elif any(kw in item_lower for kw in ['other current asset']):
            return 'Current Assets'
        elif any(kw in item_lower for kw in ['borrowing', 'loan']) and 'current' not in item_lower:
            return 'Non-Current Liabilities'
        elif any(kw in item_lower for kw in ['lease liabilit']) and 'current' not in item_lower:
            return 'Non-Current Liabilities'
        elif any(kw in item_lower for kw in ['deferred tax liabilit']):
            return 'Non-Current Liabilities'
        elif any(kw in item_lower for kw in ['provision']) and 'current' not in item_lower:
            return 'Non-Current Liabilities'
        elif any(kw in item_lower for kw in ['trade payable', 'payable']):
            return 'Current Liabilities'
        elif any(kw in item_lower for kw in ['other current liabilit']):
            return 'Current Liabilities'
        elif any(kw in item_lower for kw in ['current borrowing', 'current portion']):
            return 'Current Liabilities'
        elif any(kw in item_lower for kw in ['share capital', 'equity share']):
            return 'Equity'
        elif any(kw in item_lower for kw in ['other equity', 'reserve', 'retained earning', 'surplus']):
            return 'Equity'
        
        # If we have context from section, use it
        if current_category and current_category != 'Unclassified':
            return current_category
        
        return 'Unclassified'
    
    def extract_balance_sheet_data(self, pages_data: List[Dict], 
                                   balance_sheet_pages: List[int], diagnostic: bool = False) -> pd.DataFrame:
        """Extract balance sheet data"""
        all_data = []
        
        print(f"\n📄 Processing {len(balance_sheet_pages)} balance sheet pages...")
        
        for page_num in balance_sheet_pages[:2]:  # First 2 pages
            page = pages_data[page_num - 1]
            print(f"\n  Processing page {page_num}...")
            
            page_data = self.parse_balance_sheet_section(page['text'], page_num, diagnostic)
            
            if page_data:
                print(f"  ✓ Extracted {len(page_data)} items from page {page_num}")
                all_data.extend(page_data)
            else:
                if not diagnostic:
                    print(f"  ⚠ No data extracted from page {page_num}")
        
        if not all_data:
            return pd.DataFrame()
        
        df = pd.DataFrame(all_data)
        
        # Remove duplicates
        df = df.drop_duplicates(subset=['Line Item'], keep='first')
        
        # Refine categorization
        df['Category'] = df.apply(lambda row: self.classify_line_item(row['Line Item'], row['Category']), axis=1)
        
        return df
    
    def organize_balance_sheet(self, df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """Organize into categories"""
        if df.empty:
            return {}
        
        categories = {
            'Current Assets': df[df['Category'] == 'Current Assets'].copy(),
            'Non-Current Assets': df[df['Category'] == 'Non-Current Assets'].copy(),
            'Total Assets': df[df['Category'].str.contains('Total.*Asset', case=False, na=False, regex=True)].copy(),
            'Current Liabilities': df[df['Category'] == 'Current Liabilities'].copy(),
            'Non-Current Liabilities': df[df['Category'] == 'Non-Current Liabilities'].copy(),
            'Total Liabilities': df[df['Category'].str.contains('Total.*Liabilit', case=False, na=False, regex=True)].copy(),
            'Equity': df[df['Category'] == 'Equity'].copy(),
            'Total Equity': df[df['Category'] == 'Total Equity'].copy(),
            'All Items': df.copy()
        }
        
        return {name: data for name, data in categories.items() if not data.empty}
    
    def process_annual_report(self, pdf_path: str, diagnostic: bool = False) -> Tuple[pd.DataFrame, Dict[str, pd.DataFrame]]:
        """Main processing function"""
        print("📄 Extracting text from PDF...")
        pages_data = self.extract_text_from_pdf(pdf_path)
        
        print("🔍 Finding balance sheet pages...")
        balance_sheet_pages = self.find_balance_sheet_pages(pages_data)
        
        if not balance_sheet_pages:
            print("⚠️ Warning: No balance sheet pages found")
            return pd.DataFrame(), {}
        
        print(f"✓ Found balance sheet on pages: {balance_sheet_pages}")
        
        if diagnostic:
            print("\n🔬 DIAGNOSTIC MODE - Showing line structure\n")
            self.extract_balance_sheet_data(pages_data, balance_sheet_pages, diagnostic=True)
            return pd.DataFrame(), {}
        
        df = self.extract_balance_sheet_data(pages_data, balance_sheet_pages)
        
        if df.empty:
            print("❌ No data extracted")
            return df, {}
        
        print(f"\n✓ Extracted {len(df)} line items")
        
        print("\n📋 Organizing into categories...")
        organized_data = self.organize_balance_sheet(df)
        
        print("\n" + "="*80)
        print("EXTRACTION SUMMARY")
        print("="*80)
        for category, cat_df in organized_data.items():
            if category != 'All Items':
                print(f"  {category}: {len(cat_df)} items")
        
        return df, organized_data
    
    def save_to_excel(self, organized_data: Dict[str, pd.DataFrame], output_path: str):
        """Save to Excel"""
        if not organized_data:
            print("No data to save.")
            return
        
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            for category, df in organized_data.items():
                sheet_name = category[:31]
                df.to_excel(writer, sheet_name=sheet_name, index=False)
        
        print(f"\n✅ Saved to '{output_path}'")

if __name__ == "__main__":
    pdf_path = "yatharth_39273995.pdf"
    output_excel_path = "balance_sheet_output.xlsx"
    
    extractor = BalanceSheetExtractor()
    
    # Set to True to see line structure, False to extract
    DIAGNOSTIC_MODE = False
    
    try:
        if DIAGNOSTIC_MODE:
            print("🔬 DIAGNOSTIC MODE\n")
            extractor.process_annual_report(pdf_path, diagnostic=True)
            print("\n" + "="*80)
            print("Change DIAGNOSTIC_MODE to False to run extraction")
            print("="*80)
        else:
            print("🚀 Starting extraction...\n")
            all_items_df, categorized_data = extractor.process_annual_report(pdf_path)
            
            if not all_items_df.empty:
                print("\n" + "="*80)
                print("SAMPLE DATA (first 20 rows)")
                print("="*80)
                print(all_items_df.head(20).to_string())
                
                # Close the Excel file before running if it's open!
                extractor.save_to_excel(categorized_data, output_excel_path)
            else:
                print("\n❌ Extraction failed. No data found.")
            
    except FileNotFoundError:
        print(f"❌ File not found: '{pdf_path}'")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()