"""
Advanced OCR Service - Financial Document Structuring
Converts scanned PDFs/images into structured financial data
Handles both printed and handwritten documents
"""

import pytesseract
from PIL import Image
import numpy as np
import cv2
import re
import pandas as pd
from typing import Dict, List, Tuple, Optional
from io import BytesIO
import pdfplumber
from pdf2image import convert_from_bytes

# Try to import TrOCR for handwriting
try:
    from transformers import TrOCRProcessor, VisionEncoderDecoderModel
    import torch
    TROCR_AVAILABLE = True
except:
    TROCR_AVAILABLE = False
    print("⚠️ TrOCR not available. Install: pip install transformers torch")

class AdvancedOCRService:
    """Advanced OCR for financial documents with structure extraction"""
    
    def __init__(self):
        """Initialize OCR service"""
        self.tesseract_config = r'--oem 3 --psm 6'
        
        # Initialize TrOCR for handwriting (if available)
        if TROCR_AVAILABLE:
            try:
                print("Loading TrOCR model for handwriting recognition...")
                self.trocr_processor = TrOCRProcessor.from_pretrained('microsoft/trocr-base-handwritten')
                self.trocr_model = VisionEncoderDecoderModel.from_pretrained('microsoft/trocr-base-handwritten')
                self.trocr_available = True
                print("✅ TrOCR loaded successfully!")
            except Exception as e:
                print(f"⚠️ TrOCR loading failed: {e}")
                self.trocr_available = False
        else:
            self.trocr_available = False
        
        # Financial keywords for structure detection
        self.balance_sheet_keywords = [
            'assets', 'liabilities', 'equity', 'current assets', 'fixed assets',
            'current liabilities', 'shareholders equity', 'reserves', 'capital'
        ]
        
        self.pl_keywords = [
            'revenue', 'income', 'expenses', 'profit', 'loss', 'sales',
            'cost of goods', 'operating expenses', 'net profit', 'gross profit'
        ]
        
        self.cashflow_keywords = [
            'cash flow', 'operating activities', 'investing activities',
            'financing activities', 'net cash', 'cash inflow', 'cash outflow'
        ]
    
    def process_document(self, file_content: bytes, filename: str, 
                        use_handwriting: bool = False) -> Dict[str, any]:
        """
        Process uploaded document and extract structured data
        
        Args:
            file_content: File bytes
            filename: Name of file
            use_handwriting: Use TrOCR for handwriting recognition
        
        Returns:
            Structured financial data
        """
        # Determine file type
        file_ext = filename.lower().split('.')[-1]
        
        # Extract images
        if file_ext == 'pdf':
            images = self._pdf_to_images(file_content)
        elif file_ext in ['png', 'jpg', 'jpeg', 'tiff', 'bmp']:
            image = Image.open(BytesIO(file_content))
            images = [image]
        else:
            return {'error': 'Unsupported file format'}
        
        # Process each page
        all_text = []
        all_tables = []
        
        for idx, image in enumerate(images):
            # Preprocess image
            processed_image = self._preprocess_image(image)
            
            # Extract text
            if use_handwriting and self.trocr_available:
                text = self._extract_text_trocr(processed_image)
            else:
                text = self._extract_text_tesseract(processed_image)
            
            all_text.append(text)
            
            # Try to extract tables
            tables = self._extract_tables_from_text(text)
            all_tables.extend(tables)
        
        # Combine all text
        full_text = "\n\n".join(all_text)
        
        # Detect document type
        doc_type = self._detect_document_type(full_text)
        
        # Structure the data
        structured_data = self._structure_financial_data(full_text, all_tables, doc_type)
        
        return {
            'filename': filename,
            'document_type': doc_type,
            'raw_text': full_text,
            'num_pages': len(images),
            'tables_found': len(all_tables),
            'structured_data': structured_data,
            'extraction_method': 'TrOCR' if (use_handwriting and self.trocr_available) else 'Tesseract'
        }
    
    def _pdf_to_images(self, pdf_content: bytes) -> List[Image.Image]:
        """Convert PDF to images"""
        try:
            images = convert_from_bytes(pdf_content, dpi=300)
            return images
        except Exception as e:
            print(f"Error converting PDF: {e}")
            return []
    
    def _preprocess_image(self, image: Image.Image) -> np.ndarray:
        """Preprocess image for better OCR"""
        # Convert to numpy array
        img = np.array(image)
        
        # Convert to grayscale
        if len(img.shape) == 3:
            gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
        else:
            gray = img
        
        # Apply denoising
        denoised = cv2.fastNlMeansDenoising(gray)
        
        # Apply adaptive thresholding
        binary = cv2.adaptiveThreshold(
            denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
            cv2.THRESH_BINARY, 11, 2
        )
        
        # Deskew if needed
        binary = self._deskew_image(binary)
        
        return binary
    
    def _deskew_image(self, image: np.ndarray) -> np.ndarray:
        """Deskew image to correct rotation"""
        coords = np.column_stack(np.where(image > 0))
        if len(coords) == 0:
            return image
        
        angle = cv2.minAreaRect(coords)[-1]
        
        if angle < -45:
            angle = -(90 + angle)
        else:
            angle = -angle
        
        # Only deskew if angle is significant
        if abs(angle) > 0.5:
            (h, w) = image.shape[:2]
            center = (w // 2, h // 2)
            M = cv2.getRotationMatrix2D(center, angle, 1.0)
            rotated = cv2.warpAffine(image, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            return rotated
        
        return image
    
    def _extract_text_tesseract(self, image: np.ndarray) -> str:
        """Extract text using Tesseract OCR"""
        try:
            text = pytesseract.image_to_string(image, config=self.tesseract_config)
            return text
        except Exception as e:
            print(f"Tesseract error: {e}")
            return ""
    
    def _extract_text_trocr(self, image: np.ndarray) -> str:
        """Extract text using TrOCR (better for handwriting)"""
        if not self.trocr_available:
            return self._extract_text_tesseract(image)
        
        try:
            # Convert to PIL Image
            if isinstance(image, np.ndarray):
                image_pil = Image.fromarray(image)
            else:
                image_pil = image
            
            # Resize if too large
            if image_pil.size[0] > 2000 or image_pil.size[1] > 2000:
                image_pil.thumbnail((2000, 2000))
            
            # Process with TrOCR
            pixel_values = self.trocr_processor(image_pil, return_tensors="pt").pixel_values
            
            with torch.no_grad():
                generated_ids = self.trocr_model.generate(pixel_values)
            
            text = self.trocr_processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
            
            return text
        except Exception as e:
            print(f"TrOCR error: {e}, falling back to Tesseract")
            return self._extract_text_tesseract(image)
    
    def _extract_tables_from_text(self, text: str) -> List[pd.DataFrame]:
        """Extract tables from text using patterns"""
        tables = []
        
        # Split into lines
        lines = text.split('\n')
        
        # Look for table-like structures (lines with multiple numbers)
        current_table = []
        
        for line in lines:
            # Count numbers in line
            numbers = re.findall(r'\d+(?:,\d{3})*(?:\.\d+)?', line)
            
            if len(numbers) >= 2:  # Likely a table row
                # Split by spaces
                parts = line.split()
                current_table.append(parts)
            else:
                # End of table
                if len(current_table) >= 3:  # Minimum 3 rows
                    # Try to convert to DataFrame
                    try:
                        df = pd.DataFrame(current_table[1:], columns=current_table[0])
                        tables.append(df)
                    except:
                        pass
                current_table = []
        
        return tables
    
    def _detect_document_type(self, text: str) -> str:
        """Detect type of financial document"""
        text_lower = text.lower()
        
        # Count keyword matches
        bs_count = sum(1 for kw in self.balance_sheet_keywords if kw in text_lower)
        pl_count = sum(1 for kw in self.pl_keywords if kw in text_lower)
        cf_count = sum(1 for kw in self.cashflow_keywords if kw in text_lower)
        
        # Determine type
        if bs_count > pl_count and bs_count > cf_count:
            return 'Balance Sheet'
        elif pl_count > bs_count and pl_count > cf_count:
            return 'Profit & Loss'
        elif cf_count > bs_count and cf_count > pl_count:
            return 'Cash Flow'
        else:
            return 'General Financial Document'
    
    def _structure_financial_data(self, text: str, tables: List[pd.DataFrame], 
                                  doc_type: str) -> Dict[str, any]:
        """Structure extracted data into usable format"""
        
        structured = {
            'document_type': doc_type,
            'items': [],
            'tables': []
        }
        
        # Extract numerical data
        lines = text.split('\n')
        
        for line in lines:
            # Look for item + amount patterns
            # Pattern: "Item Name  123,456"
            match = re.search(r'([A-Za-z\s]+?)\s+([\d,]+(?:\.\d+)?)', line)
            
            if match:
                item_name = match.group(1).strip()
                amount_str = match.group(2).replace(',', '')
                
                try:
                    amount = float(amount_str)
                    
                    # Categorize based on doc type and keywords
                    category = self._categorize_item(item_name, doc_type)
                    
                    structured['items'].append({
                        'item': item_name,
                        'amount': amount,
                        'category': category
                    })
                except:
                    continue
        
        # Add tables
        for table in tables:
            structured['tables'].append(table.to_dict())
        
        return structured
    
    def _categorize_item(self, item_name: str, doc_type: str) -> str:
        """Categorize financial item"""
        item_lower = item_name.lower()
        
        if doc_type == 'Balance Sheet':
            if any(kw in item_lower for kw in ['current asset', 'cash', 'inventory', 'receivable']):
                return 'Current Assets'
            elif any(kw in item_lower for kw in ['fixed asset', 'property', 'equipment', 'building']):
                return 'Non-Current Assets'
            elif any(kw in item_lower for kw in ['current liabilit', 'payable', 'short term']):
                return 'Current Liabilities'
            elif any(kw in item_lower for kw in ['long term', 'non-current liabilit', 'loan']):
                return 'Non-Current Liabilities'
            elif any(kw in item_lower for kw in ['equity', 'capital', 'reserve']):
                return 'Equity'
        
        elif doc_type == 'Profit & Loss':
            if any(kw in item_lower for kw in ['revenue', 'sales', 'income']):
                return 'Revenue'
            elif any(kw in item_lower for kw in ['expense', 'cost', 'expenditure']):
                return 'Expenses'
            elif any(kw in item_lower for kw in ['profit', 'earning']):
                return 'Profit'
        
        elif doc_type == 'Cash Flow':
            if any(kw in item_lower for kw in ['operating', 'operation']):
                return 'Operating Activities'
            elif any(kw in item_lower for kw in ['investing', 'investment']):
                return 'Investing Activities'
            elif any(kw in item_lower for kw in ['financing', 'finance']):
                return 'Financing Activities'
        
        return 'Other'
    
    def export_to_excel(self, structured_data: Dict, output_path: str):
        """Export structured data to Excel"""
        if not structured_data.get('items'):
            return False
        
        # Create DataFrame
        df = pd.DataFrame(structured_data['items'])
        
        # Group by category
        grouped = df.groupby('category')
        
        # Write to Excel with multiple sheets
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            for category, group in grouped:
                group.to_excel(writer, sheet_name=category[:31], index=False)
        
        return True