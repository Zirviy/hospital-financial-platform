import pdfplumber
import pandas as pd
import re
from typing import Dict, List, Tuple
import numpy as np

class ProfitLossExtractor:
    """
    Extracts and categorizes profit & loss (income statement) data from annual report PDFs
    """
    
    def __init__(self):
        self.profit_loss_keywords = [
            'statement of profit and loss',
            'profit and loss statement',
            'profit & loss statement',
            'profit and loss account',
            'income statement',
            'statement of profit or loss',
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
    
    def find_profit_loss_pages(self, pages_data: List[Dict]) -> List[int]:
        """Find pages with profit & loss statement"""
        profit_loss_pages = []
        
        for page in pages_data:
            text_lower = page['text'].lower()
            
            # Check for profit & loss keywords
            if any(keyword in text_lower for keyword in self.profit_loss_keywords):
                # Look for "revenue" or "income" or "expenses" as confirmation
                if any(term in text_lower for term in ['revenue', 'income from operations', 
                                                        'expenses', 'for the year ended']):
                    profit_loss_pages.append(page['page_num'])
        
        return profit_loss_pages
    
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
    
    def parse_profit_loss_section(self, page_text: str, page_num: int, diagnostic: bool = False) -> List[Dict]:
        """
        Parse profit & loss statement by finding the structured table area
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
        
        # Find where P&L content starts (after header, "Particulars", or first category)
        content_start_idx = year_line_idx + 1
        for idx in range(year_line_idx, min(year_line_idx + 15, len(lines))):
            line_lower = lines[idx].lower()
            if any(term in line_lower for term in ['particulars', 'revenue', 'income', 'continuing operations']):
                content_start_idx = idx + 1
                break
        
        # Find where content ends (look for signature lines)
        content_end_idx = len(lines)
        for idx in range(content_start_idx, len(lines)):
            line_lower = lines[idx].lower()
            if any(term in line_lower for term in ['as per our report', 'for and on behalf', 
                                                    'chairman', 'director', 'chartered accountant']):
                content_end_idx = idx
                break
        
        print(f"  Content area: lines {content_start_idx} to {content_end_idx}")
        
        # DIAGNOSTIC MODE
        if diagnostic:
            print(f"\n  {'='*70}")
            print(f"  SHOWING FIRST 50 LINES IN CONTENT AREA:")
            print(f"  {'='*70}")
            for i in range(content_start_idx, min(content_start_idx + 50, content_end_idx)):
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
            # Revenue section
            if 'revenue from operations' in line_lower or 'revenue (gross)' in line_lower:
                if 'total' not in line_lower:
                    current_category = 'Revenue from Operations'
                    continue
            elif 'other income' in line_lower and len(line_lower) < 40:
                current_category = 'Other Income'
                continue
            elif 'total income' in line_lower or 'total revenue' in line_lower:
                current_category = 'Total Income'
                # Don't continue - this line has values
            
            # Expenses section
            elif 'cost of materials' in line_lower or 'cost of raw materials' in line_lower:
                current_category = 'Expenses'
                # Don't continue - this line might have values
            elif any(kw in line_lower for kw in ['employee benefit', 'employee cost', 
                                                   'personnel expense']):
                current_category = 'Expenses'
            elif 'finance cost' in line_lower:
                current_category = 'Expenses'
            elif 'depreciation' in line_lower or 'amortisation' in line_lower or 'amortization' in line_lower:
                current_category = 'Expenses'
            elif 'other expense' in line_lower:
                current_category = 'Expenses'
            elif 'total expense' in line_lower:
                current_category = 'Total Expenses'
            
            # Profit sections
            elif 'profit before' in line_lower and 'tax' in line_lower:
                current_category = 'Profit Before Tax'
            elif 'profit after' in line_lower and 'tax' in line_lower:
                current_category = 'Profit After Tax'
            elif 'profit for the year' in line_lower or 'profit for the period' in line_lower:
                current_category = 'Profit After Tax'
            elif 'tax expense' in line_lower or 'income tax' in line_lower:
                current_category = 'Tax Expense'
            
            # EPS section
            elif 'earnings per share' in line_lower or 'earnings per equity share' in line_lower:
                if 'basic' in line_lower:
                    current_category = 'EPS - Basic'
                elif 'diluted' in line_lower:
                    current_category = 'EPS - Diluted'
                else:
                    current_category = 'EPS'
                continue
            
            # Skip lines that are just category headers without data
            if line_lower in ['revenue:', 'expenses:', 'income:', 'continuing operations']:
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
            
            # Skip lines that look like intermediate calculations without proper labels
            if description.lower() in ['total', 'subtotal', 'sub-total']:
                continue
            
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
        
        # Keep specific profit/total categories
        if current_category in ['Profit Before Tax', 'Profit After Tax', 'Total Income', 
                                'Total Expenses', 'Tax Expense', 'EPS', 'EPS - Basic', 'EPS - Diluted']:
            return current_category
        
        # Revenue classification
        if any(kw in item_lower for kw in ['sale of products', 'sale of goods', 
                                             'revenue from operations', 'operating revenue']):
            return 'Revenue from Operations'
        elif any(kw in item_lower for kw in ['sale of services', 'service income']):
            return 'Revenue from Operations'
        elif any(kw in item_lower for kw in ['other operating revenue', 'export incentive', 
                                               'scrap sales']):
            return 'Revenue from Operations'
        
        # Other income classification
        elif any(kw in item_lower for kw in ['interest income', 'dividend income', 
                                               'gain on', 'miscellaneous income']):
            return 'Other Income'
        
        # Expenses classification
        elif any(kw in item_lower for kw in ['cost of materials', 'cost of raw materials', 
                                               'purchases of stock', 'consumption']):
            return 'Expenses'
        elif any(kw in item_lower for kw in ['changes in inventories', 'changes in stock']):
            return 'Expenses'
        elif any(kw in item_lower for kw in ['employee benefit', 'salaries', 'wages', 
                                               'staff cost', 'personnel']):
            return 'Expenses'
        elif any(kw in item_lower for kw in ['finance cost', 'interest expense', 
                                               'borrowing cost']):
            return 'Expenses'
        elif any(kw in item_lower for kw in ['depreciation', 'amortisation', 'amortization']):
            return 'Expenses'
        elif any(kw in item_lower for kw in ['power and fuel', 'freight', 'repairs', 
                                               'rent', 'insurance', 'legal', 'audit']):
            return 'Expenses'
        elif any(kw in item_lower for kw in ['other expense', 'miscellaneous expense']):
            return 'Expenses'
        
        # Tax classification
        elif any(kw in item_lower for kw in ['current tax', 'deferred tax', 'income tax', 
                                               'tax expense']):
            return 'Tax Expense'
        
        # Total classifications
        elif 'total revenue' in item_lower or 'total income' in item_lower:
            return 'Total Income'
        elif 'total expense' in item_lower or 'total expenditure' in item_lower:
            return 'Total Expenses'
        
        # Profit classifications
        elif 'profit before tax' in item_lower or 'pbt' in item_lower:
            return 'Profit Before Tax'
        elif 'profit after tax' in item_lower or 'pat' in item_lower or 'profit for the year' in item_lower:
            return 'Profit After Tax'
        
        # EPS classification
        elif 'earnings per share' in item_lower or 'eps' in item_lower:
            if 'basic' in item_lower:
                return 'EPS - Basic'
            elif 'diluted' in item_lower:
                return 'EPS - Diluted'
            else:
                return 'EPS'
        
        # If we have context from section, use it
        if current_category and current_category != 'Unclassified':
            return current_category
        
        return 'Unclassified'
    
    def extract_profit_loss_data(self, pages_data: List[Dict], 
                                 profit_loss_pages: List[int], diagnostic: bool = False) -> pd.DataFrame:
        """Extract profit & loss statement data"""
        all_data = []
        
        print(f"\n📄 Processing {len(profit_loss_pages)} profit & loss statement pages...")
        
        # Process first 2-3 pages (P&L statements typically span 1-3 pages)
        for page_num in profit_loss_pages[:3]:
            page = pages_data[page_num - 1]
            print(f"\n  Processing page {page_num}...")
            
            page_data = self.parse_profit_loss_section(page['text'], page_num, diagnostic)
            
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
    
    def organize_profit_loss(self, df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """Organize into categories"""
        if df.empty:
            return {}
        
        categories = {
            'Revenue from Operations': df[df['Category'] == 'Revenue from Operations'].copy(),
            'Other Income': df[df['Category'] == 'Other Income'].copy(),
            'Total Income': df[df['Category'] == 'Total Income'].copy(),
            'Expenses': df[df['Category'] == 'Expenses'].copy(),
            'Total Expenses': df[df['Category'] == 'Total Expenses'].copy(),
            'Profit Before Tax': df[df['Category'] == 'Profit Before Tax'].copy(),
            'Tax Expense': df[df['Category'] == 'Tax Expense'].copy(),
            'Profit After Tax': df[df['Category'] == 'Profit After Tax'].copy(),
            'EPS': df[df['Category'].str.contains('EPS', case=False, na=False)].copy(),
            'All Items': df.copy()
        }
        
        return {name: data for name, data in categories.items() if not data.empty}
    
    def process_annual_report(self, pdf_path: str, diagnostic: bool = False) -> Tuple[pd.DataFrame, Dict[str, pd.DataFrame]]:
        """Main processing function"""
        print("📄 Extracting text from PDF...")
        pages_data = self.extract_text_from_pdf(pdf_path)
        
        print("🔍 Finding profit & loss statement pages...")
        profit_loss_pages = self.find_profit_loss_pages(pages_data)
        
        if not profit_loss_pages:
            print("⚠️ Warning: No profit & loss statement pages found")
            return pd.DataFrame(), {}
        
        print(f"✓ Found profit & loss statement on pages: {profit_loss_pages}")
        
        if diagnostic:
            print("\n🔬 DIAGNOSTIC MODE - Showing line structure\n")
            self.extract_profit_loss_data(pages_data, profit_loss_pages, diagnostic=True)
            return pd.DataFrame(), {}
        
        df = self.extract_profit_loss_data(pages_data, profit_loss_pages)
        
        if df.empty:
            print("❌ No data extracted")
            return df, {}
        
        print(f"\n✓ Extracted {len(df)} line items")
        
        print("\n📋 Organizing into categories...")
        organized_data = self.organize_profit_loss(df)
        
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
    output_excel_path = "profit_loss_output.xlsx"
    
    extractor = ProfitLossExtractor()
    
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
            print("🚀 Starting profit & loss extraction...\n")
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