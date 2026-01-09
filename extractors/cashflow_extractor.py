import pdfplumber
import pandas as pd
import re
from typing import Dict, List, Tuple
import numpy as np

class CashflowStatementExtractor:
    """
    Extracts and categorizes cash flow statement data from annual report PDFs
    """
    
    def __init__(self):
        self.cashflow_keywords = [
            'cash flow statement',
            'statement of cash flows',
            'consolidated cash flow',
            'standalone cash flow',
            'cash flows',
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
            r'as per our report',
            r'for and on behalf',
            r'chartered accountant',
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
    
    def find_cashflow_pages(self, pages_data: List[Dict]) -> List[int]:
        """Find pages with cash flow statement"""
        cashflow_pages = []
        
        for page in pages_data:
            text_lower = page['text'].lower()
            
            # Check for cash flow keywords
            if any(keyword in text_lower for keyword in self.cashflow_keywords):
                # Look for "operating activities" or "for the year ended" as confirmation
                if any(term in text_lower for term in ['operating activities', 'for the year ended']):
                    cashflow_pages.append(page['page_num'])
        
        return cashflow_pages
    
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
    
    def parse_cashflow_section(self, page_text: str, page_num: int, diagnostic: bool = False) -> List[Dict]:
        """
        Parse cash flow statement by finding the structured table area
        """
        lines = page_text.split('\n')
        extracted_data = []
        current_category = 'Unclassified'
        
        # Find year header - look for "for the year ended" pattern or just years
        year_pattern = r'\b(20\d{2}|19\d{2})\b'
        years = []
        year_line_idx = -1
        
        # First try to find "for the year ended" line
        for idx, line in enumerate(lines[:40]):
            if 'for the year ended' in line.lower():
                found_years = re.findall(year_pattern, line)
                if found_years:
                    years = found_years
                    year_line_idx = idx
                    break
        
        # If not found, look for line with multiple years
        if not years:
            for idx, line in enumerate(lines[:40]):
                found_years = re.findall(year_pattern, line)
                if len(found_years) >= 2:
                    years = found_years
                    year_line_idx = idx
                    break
        
        if not years:
            return []
        
        print(f"  Found years on page {page_num}: {years}")
        
        # Find where cash flow content starts (after header, "Particulars", or first category)
        content_start_idx = year_line_idx + 1
        for idx in range(year_line_idx, min(year_line_idx + 15, len(lines))):
            line_lower = lines[idx].lower()
            if any(term in line_lower for term in ['particulars', 'cash flow', 'operating activities']):
                content_start_idx = idx + 1
                break
        
        # Find where content ends (look for signature lines)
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
            print(f"  SHOWING FIRST 40 LINES IN CONTENT AREA:")
            print(f"  {'='*70}")
            for i in range(content_start_idx, min(content_start_idx + 40, content_end_idx)):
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
            if 'cash flow from operating activities' in line_lower or (
                'operating activities' in line_lower and len(line_lower) < 50
            ):
                current_category = 'Operating Activities'
                continue
            elif 'cash flow from investing activities' in line_lower or (
                'investing activities' in line_lower and len(line_lower) < 50
            ):
                current_category = 'Investing Activities'
                continue
            elif 'cash flow from financing activities' in line_lower or (
                'financing activities' in line_lower and len(line_lower) < 50
            ):
                current_category = 'Financing Activities'
                continue
            elif 'net increase' in line_lower or 'net decrease' in line_lower:
                if 'cash' in line_lower:
                    current_category = 'Net Change in Cash'
            elif 'cash and cash equivalents at' in line_lower:
                if 'beginning' in line_lower or 'opening' in line_lower:
                    current_category = 'Opening Cash'
                elif 'end' in line_lower or 'closing' in line_lower:
                    current_category = 'Closing Cash'
            
            # Skip lines that are just category headers without data
            if line_lower in ['adjustments for:', 'changes in:', 'working capital changes']:
                continue
            
            # Extract all numbers from the line
            number_pattern = r'-?\(?\d[\d,]*\.?\d*\)?'
            all_numbers = re.findall(number_pattern, line)
            
            # Convert to floats, handling commas and parentheses (negative values)
            parsed_numbers = []
            for num_str in all_numbers:
                cleaned = num_str.replace(',', '')
                
                # Handle parentheses as negative
                is_negative = False
                if cleaned.startswith('(') and cleaned.endswith(')'):
                    cleaned = cleaned[1:-1]
                    is_negative = True
                
                try:
                    num = float(cleaned)
                    if is_negative:
                        num = -num
                    parsed_numbers.append(num)
                except:
                    continue
            
            # Need at least one number
            if not parsed_numbers:
                continue
            
            # Filter out note references (small numbers 1-50 that appear early)
            values = []
            for i, num in enumerate(parsed_numbers):
                # If it's a small number and we haven't collected values yet, it's likely a note reference
                if len(values) == 0 and 1 <= num <= 50 and i == 0:
                    continue  # Skip note reference
                else:
                    values.append(num)
            
            # If still no values, skip
            if not values:
                continue
            
            # Extract description (everything before first number)
            first_num_pos = re.search(r'-?\(?\d', line)
            if not first_num_pos:
                continue
            
            description = line[:first_num_pos.start()].strip()
            
            # Clean up description
            # Remove leading (a), (b), (i), (ii), (A), (B) etc
            description = re.sub(r'^\([a-zA-Z]+\)\s*', '', description)
            description = re.sub(r'^\([ivxIVX]+\)\s*', '', description)
            description = re.sub(r'^[a-zA-Z]\.\s*', '', description)  # Remove "A. ", "B. "
            description = description.strip()
            
            # Skip if description is too short or empty
            if len(description) < 3:
                continue
            
            # Skip lines that look like subtotals or intermediate calculations without proper labels
            if description.lower() in ['total', 'subtotal', 'sub-total']:
                continue
            
            # Handle specific line items that indicate totals
            if line_lower.startswith('net cash'):
                if 'operating' in line_lower:
                    current_category = 'Net Cash from Operating'
                elif 'investing' in line_lower:
                    current_category = 'Net Cash from Investing'
                elif 'financing' in line_lower:
                    current_category = 'Net Cash from Financing'
            
            # Create data row
            data_row = {
                'Line Item': description,
                'Category': current_category,
                'Page': page_num
            }
            
            # Map values to years (take last N values where N = number of years)
            actual_values = values[-len(years):] if len(values) >= len(years) else values
            
            for i, year in enumerate(years):
                if i < len(actual_values):
                    data_row[f'FY{year}'] = actual_values[i]
                else:
                    data_row[f'FY{year}'] = np.nan
            
            extracted_data.append(data_row)
        
        return extracted_data
    
    def classify_line_item(self, item_name: str, current_category: str) -> str:
        """Refine classification based on keywords"""
        if not item_name:
            return 'Unclassified'
        
        item_lower = item_name.lower()
        
        # Keep category if it's already a specific category
        if current_category in ['Net Cash from Operating', 'Net Cash from Investing', 
                                'Net Cash from Financing', 'Net Change in Cash', 
                                'Opening Cash', 'Closing Cash']:
            return current_category
        
        # Classification based on keywords for operating activities
        if any(kw in item_lower for kw in ['profit before tax', 'profit for the year', 
                                             'net profit', 'operating profit']):
            return 'Operating Activities'
        elif any(kw in item_lower for kw in ['depreciation', 'amortisation', 'amortization']):
            return 'Operating Activities'
        elif any(kw in item_lower for kw in ['interest income', 'interest expense', 
                                               'dividend income', 'finance cost']):
            return 'Operating Activities'
        elif any(kw in item_lower for kw in ['working capital', 'trade receivable', 
                                               'trade payable', 'inventor']):
            return 'Operating Activities'
        elif any(kw in item_lower for kw in ['income tax', 'tax paid']):
            return 'Operating Activities'
        
        # Classification for investing activities
        elif any(kw in item_lower for kw in ['purchase of property', 'purchase of fixed asset',
                                               'capital expenditure', 'capex']):
            return 'Investing Activities'
        elif any(kw in item_lower for kw in ['sale of property', 'sale of fixed asset', 
                                               'sale of investment']):
            return 'Investing Activities'
        elif any(kw in item_lower for kw in ['purchase of investment', 'investment in']):
            return 'Investing Activities'
        elif any(kw in item_lower for kw in ['loans given', 'loans received back']):
            return 'Investing Activities'
        
        # Classification for financing activities
        elif any(kw in item_lower for kw in ['proceeds from', 'issue of share', 
                                               'share capital']):
            return 'Financing Activities'
        elif any(kw in item_lower for kw in ['borrowing', 'loan taken', 'repayment of']):
            return 'Financing Activities'
        elif any(kw in item_lower for kw in ['dividend paid', 'interest paid']):
            return 'Financing Activities'
        elif any(kw in item_lower for kw in ['lease payment', 'finance lease']):
            return 'Financing Activities'
        
        # Net changes and cash positions
        elif 'net increase' in item_lower or 'net decrease' in item_lower:
            return 'Net Change in Cash'
        elif 'cash and cash equivalents at beginning' in item_lower or 'opening cash' in item_lower:
            return 'Opening Cash'
        elif 'cash and cash equivalents at end' in item_lower or 'closing cash' in item_lower:
            return 'Closing Cash'
        
        # If we have context from section, use it
        if current_category and current_category != 'Unclassified':
            return current_category
        
        return 'Unclassified'
    
    def extract_cashflow_data(self, pages_data: List[Dict], 
                             cashflow_pages: List[int], diagnostic: bool = False) -> pd.DataFrame:
        """Extract cash flow statement data"""
        all_data = []
        
        print(f"\n📄 Processing {len(cashflow_pages)} cash flow statement pages...")
        
        # Process first 2-3 pages (cash flow statements typically span 1-3 pages)
        for page_num in cashflow_pages[:3]:
            page = pages_data[page_num - 1]
            print(f"\n  Processing page {page_num}...")
            
            page_data = self.parse_cashflow_section(page['text'], page_num, diagnostic)
            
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
    
    def organize_cashflow(self, df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """Organize into categories"""
        if df.empty:
            return {}
        
        categories = {
            'Operating Activities': df[df['Category'] == 'Operating Activities'].copy(),
            'Net Cash from Operating': df[df['Category'] == 'Net Cash from Operating'].copy(),
            'Investing Activities': df[df['Category'] == 'Investing Activities'].copy(),
            'Net Cash from Investing': df[df['Category'] == 'Net Cash from Investing'].copy(),
            'Financing Activities': df[df['Category'] == 'Financing Activities'].copy(),
            'Net Cash from Financing': df[df['Category'] == 'Net Cash from Financing'].copy(),
            'Net Change in Cash': df[df['Category'] == 'Net Change in Cash'].copy(),
            'Opening Cash': df[df['Category'] == 'Opening Cash'].copy(),
            'Closing Cash': df[df['Category'] == 'Closing Cash'].copy(),
            'All Items': df.copy()
        }
        
        return {name: data for name, data in categories.items() if not data.empty}
    
    def process_annual_report(self, pdf_path: str, diagnostic: bool = False) -> Tuple[pd.DataFrame, Dict[str, pd.DataFrame]]:
        """Main processing function"""
        print("📄 Extracting text from PDF...")
        pages_data = self.extract_text_from_pdf(pdf_path)
        
        print("🔍 Finding cash flow statement pages...")
        cashflow_pages = self.find_cashflow_pages(pages_data)
        
        if not cashflow_pages:
            print("⚠️ Warning: No cash flow statement pages found")
            return pd.DataFrame(), {}
        
        print(f"✓ Found cash flow statement on pages: {cashflow_pages}")
        
        if diagnostic:
            print("\n🔬 DIAGNOSTIC MODE - Showing line structure\n")
            self.extract_cashflow_data(pages_data, cashflow_pages, diagnostic=True)
            return pd.DataFrame(), {}
        
        df = self.extract_cashflow_data(pages_data, cashflow_pages)
        
        if df.empty:
            print("❌ No data extracted")
            return df, {}
        
        print(f"\n✓ Extracted {len(df)} line items")
        
        print("\n📋 Organizing into categories...")
        organized_data = self.organize_cashflow(df)
        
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
                # Excel sheet names limited to 31 characters
                sheet_name = category[:31]
                df.to_excel(writer, sheet_name=sheet_name, index=False)
        
        print(f"\n✅ Saved to '{output_path}'")


if __name__ == "__main__":
    # Update this to your PDF path
    pdf_path = "yatharth_39273995.pdf"
    output_excel_path = "cashflow_output.xlsx"
    
    extractor = CashflowStatementExtractor()
    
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
            print("🚀 Starting cash flow extraction...\n")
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