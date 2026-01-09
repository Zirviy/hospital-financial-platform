#!/usr/bin/env python3
"""
Data-Driven Hospital Revenue Projection System
Extracts numeric metrics from PDFs FIRST, then uses LLM for gap-filling only.

Key improvements:
1. Numeric extraction layer (regex) before LLM
2. LLM anchored to actual report data
3. Post-LLM validation against extracted benchmarks
4. Network-level revenue calibration
5. Sigmoid occupancy ramp (realistic S-curve)
6. Dynamic ARPOB growth from report CAGR
7. Three-scenario sensitivity analysis (pessimistic/base/optimistic)
8. Structured JSON context for LLM

Usage: 
    export GROQ_API_KEY='your_groq_api_key_here'
    python data_driven_revenue.py input.pdf
"""

import sys
import os
import re
import json
import warnings
from typing import List, Dict, Optional, Tuple
from datetime import datetime

# PDF Processing
import pdfplumber
try:
    import pytesseract
    from PIL import Image
    import pdf2image
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

# Data Processing
import pandas as pd
import numpy as np

# LLM Integration
from groq import Groq

# Excel Export
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

warnings.filterwarnings('ignore')

# ============================================================================
# CONFIGURATION
# ============================================================================

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = "llama3-70b-8192"

if not GROQ_API_KEY:
    print("\n❌ ERROR: GROQ_API_KEY environment variable not set")
    print("\nTo fix this, run:")
    print("  export GROQ_API_KEY='your_groq_api_key_here'")
    print("\nGet your API key from: https://console.groq.com/keys\n")
    sys.exit(1)

SYSTEM_PROMPT = """You are a senior healthcare financial analyst.
Your role is to EXTRACT and CROSS-VALIDATE quantitative metrics for each hospital from the Annual Report text AND the numeric benchmarks provided.

Guidelines:
- Use numeric data from the report JSON below as the primary source of truth.
- If a metric (ARPOB, occupancy, beds, revenue) is not found explicitly, infer within ±15% of the report average.
- Never exceed 15% above the benchmark unless explicitly stated as 'premium' or 'international patients'.
- Flag missing data explicitly with "inferred": true.

For each hospital/unit, return a JSON record with:
{
  "hospital_name": "...",
  "beds": int,
  "commissioning_stage": "new (<2 yrs)" | "scaling (2–5 yrs)" | "mature (>5 yrs)",
  "city_tier": "tier-1 metro" | "tier-2 city" | "semi-urban/regional",
  "case_mix_level": "premium super-specialty" | "multi-specialty" | "basic general hospital",
  "initial_occupancy": float,
  "target_occupancy": float,
  "occupancy_growth": float,
  "arpob": float,
  "arpob_growth": float,
  "start_year": "FY25",
  "inferred": bool
}

Also return an object "report_benchmarks" summarizing:
{
  "arpob_mean": float,
  "arpob_growth": float,
  "occupancy_mean": float,
  "revenue_total": float
}

Return ONLY a VALID JSON object with:
{
  "hospitals": [ {...}, {...} ],
  "report_benchmarks": {...}
}
"""


# ============================================================================
# CLASS: NumericExtractor
# ============================================================================

class NumericExtractor:
    """Extracts numeric metrics from PDF text using regex patterns."""
    
    def __init__(self):
        """Initialize extraction patterns."""
        self.patterns = {
            'arpob': [
                r'ARPOB[\s:₹]*(\d{1,3}(?:,\d{3})*)',
                r'average\s+revenue\s+per\s+(?:occupied\s+)?bed[\s:₹]*(\d{1,3}(?:,\d{3})*)',
                r'revenue\s+per\s+bed[\s:₹]*(\d{1,3}(?:,\d{3})*)',
            ],
            'occupancy': [
                r'occupancy[\s:]*(\d{1,3}(?:\.\d{1,2})?)\s*%',
                r'bed\s+occupancy[\s:]*(\d{1,3}(?:\.\d{1,2})?)\s*%',
            ],
            'beds': [
                r'(\d{1,4})\s+beds',
                r'bed\s+capacity[\s:]*(\d{1,4})',
                r'total\s+beds[\s:]*(\d{1,4})',
            ],
            'revenue': [
                r'revenue[\s:₹]*(\d{1,5}(?:,\d{3})*)\s*(?:cr|crore|million|mn)',
                r'total\s+revenue[\s:₹]*(\d{1,5}(?:,\d{3})*)\s*(?:cr|crore|million|mn)',
            ]
        }
    
    def extract_from_text(self, text: str) -> Dict[str, List[float]]:
        """Extract all numeric metrics from text."""
        metrics = {}
        
        for metric_name, patterns in self.patterns.items():
            values = []
            
            for pattern in patterns:
                matches = re.findall(pattern, text, re.IGNORECASE)
                for match in matches:
                    try:
                        # Clean and convert
                        clean_value = match.replace(',', '').replace('₹', '').strip()
                        value = float(clean_value)
                        
                        # Sanity checks
                        if metric_name == 'arpob' and 5000 <= value <= 150000:
                            values.append(value)
                        elif metric_name == 'occupancy' and 20 <= value <= 100:
                            values.append(value)
                        elif metric_name == 'beds' and 10 <= value <= 5000:
                            values.append(value)
                        elif metric_name == 'revenue' and 100 <= value <= 100000:
                            values.append(value)
                    except:
                        continue
            
            if values:
                metrics[metric_name] = values
        
        return metrics
    
    def calculate_benchmarks(self, metrics: Dict[str, List[float]]) -> Dict[str, float]:
        """Calculate summary benchmarks from extracted metrics."""
        benchmarks = {}
        
        if 'arpob' in metrics and metrics['arpob']:
            benchmarks['arpob_mean'] = np.mean(metrics['arpob'])
            benchmarks['arpob_min'] = np.min(metrics['arpob'])
            benchmarks['arpob_max'] = np.max(metrics['arpob'])
            
            # Calculate CAGR if multiple years detected
            if len(metrics['arpob']) >= 2:
                sorted_arpob = sorted(metrics['arpob'])
                benchmarks['arpob_growth'] = ((sorted_arpob[-1] / sorted_arpob[0]) ** (1/len(sorted_arpob)) - 1) * 100
            else:
                benchmarks['arpob_growth'] = 6.5  # Default
        
        if 'occupancy' in metrics and metrics['occupancy']:
            benchmarks['occupancy_mean'] = np.mean(metrics['occupancy'])
            benchmarks['occupancy_min'] = np.min(metrics['occupancy'])
            benchmarks['occupancy_max'] = np.max(metrics['occupancy'])
        
        if 'beds' in metrics and metrics['beds']:
            benchmarks['beds_total'] = np.sum(metrics['beds'])
        
        if 'revenue' in metrics and metrics['revenue']:
            benchmarks['revenue_total'] = np.mean(metrics['revenue'])
        
        return benchmarks


# ============================================================================
# CLASS: PDFExtractor
# ============================================================================

class PDFExtractor:
    """Extracts text and numeric metrics from PDF files."""
    
    def __init__(self, pdf_path: str):
        """Initialize PDF extractor with file path."""
        self.pdf_path = pdf_path
        self.numeric_extractor = NumericExtractor()
        self.validate_file()
    
    def validate_file(self):
        """Validate PDF file exists and is readable."""
        if not os.path.exists(self.pdf_path):
            raise FileNotFoundError(f"❌ PDF file not found: {self.pdf_path}")
        
        if not self.pdf_path.lower().endswith('.pdf'):
            raise ValueError(f"❌ File must be a PDF: {self.pdf_path}")
        
        file_size = os.path.getsize(self.pdf_path)
        print(f"✓ PDF file loaded: {self.pdf_path} ({file_size / 1024:.1f} KB)")
    
    def extract_text_pdfplumber(self) -> List[Dict[str, str]]:
        """Extract text using pdfplumber."""
        chunks = []
        
        try:
            with pdfplumber.open(self.pdf_path) as pdf:
                print(f"📄 Processing {len(pdf.pages)} pages...")
                
                for page_num, page in enumerate(pdf.pages, 1):
                    text = page.extract_text()
                    
                    # Extract tables
                    tables = page.extract_tables()
                    table_text = ""
                    if tables:
                        for table in tables:
                            table_text += "\n" + self._format_table(table)
                    
                    combined_text = (text or "") + table_text
                    
                    if combined_text.strip():
                        chunks.append({
                            'page': page_num,
                            'text': combined_text.strip()
                        })
                        print(f"  Page {page_num}: {len(combined_text)} characters")
                
                return chunks
        
        except Exception as e:
            print(f"⚠️  pdfplumber extraction failed: {e}")
            return []
    
    def _format_table(self, table: List[List]) -> str:
        """Convert table data to readable text format."""
        if not table:
            return ""
        
        formatted = "\nTABLE:\n"
        for row in table:
            row_text = " | ".join([str(cell) if cell else "" for cell in row])
            formatted += row_text + "\n"
        
        return formatted
    
    def extract_all(self) -> Tuple[List[Dict[str, str]], Dict[str, List[float]], Dict[str, float]]:
        """Extract text and numeric metrics."""
        print("\n" + "="*80)
        print("STEP 1A: TEXT EXTRACTION")
        print("="*80)
        chunks = self.extract_text_pdfplumber()
        
        if not chunks:
            raise RuntimeError("❌ Could not extract any text from PDF")
        
        total_chars = sum(len(c['text']) for c in chunks)
        print(f"✓ Total extracted: {total_chars} characters from {len(chunks)} pages\n")
        
        # Extract numeric metrics
        print("="*80)
        print("STEP 1B: NUMERIC METRICS EXTRACTION (REGEX)")
        print("="*80)
        
        combined_text = " ".join([c['text'] for c in chunks])
        raw_metrics = self.numeric_extractor.extract_from_text(combined_text)
        
        print("\n📊 Extracted Numeric Metrics:")
        for metric, values in raw_metrics.items():
            print(f"  {metric}: {values}")
        
        benchmarks = self.numeric_extractor.calculate_benchmarks(raw_metrics)
        
        print("\n📈 Calculated Benchmarks:")
        for key, value in benchmarks.items():
            if 'growth' in key:
                print(f"  {key}: {value:.2f}%")
            else:
                print(f"  {key}: {value:,.2f}")
        
        print()
        
        return chunks, raw_metrics, benchmarks


# ============================================================================
# CLASS: LLMInterpreter
# ============================================================================

class LLMInterpreter:
    """Interprets text using LLM, anchored to extracted numeric benchmarks."""
    
    def __init__(self, api_key: str, benchmarks: Dict[str, float]):
        """Initialize Groq client with report benchmarks."""
        self.client = Groq(api_key=api_key)
        self.benchmarks = benchmarks
        print("✓ Groq LLM client initialized with report benchmarks\n")
    
    def analyze_chunks(self, chunks: List[Dict[str, str]], raw_metrics: Dict) -> Dict:
        """Send text chunks + numeric context to LLM."""
        print("="*80)
        print("STEP 2: LLM INTERPRETATION (ANCHORED TO EXTRACTED DATA)")
        print("="*80)
        
        # Prepare structured context
        context = self._prepare_structured_context(chunks, raw_metrics)
        
        # Call Groq API
        result = self._call_groq_api(context)
        
        if not result or 'hospitals' not in result:
            print("⚠️  No hospital data extracted. Generating fallback...")
            result = self._generate_fallback_data()
        
        # Validate against benchmarks
        result['hospitals'] = [self._validate_against_benchmarks(h) for h in result['hospitals']]
        
        print(f"✓ Extracted {len(result['hospitals'])} hospital unit(s)\n")
        return result
    
    def _prepare_structured_context(self, chunks: List[Dict], raw_metrics: Dict) -> str:
        """Prepare LLM context with numeric benchmarks."""
        # Combine text (limited)
        combined_text = self._combine_chunks(chunks, max_chars=25000)
        
        # Create structured JSON context
        context = f"""EXTRACTED NUMERIC BENCHMARKS FROM REPORT:
{json.dumps(self.benchmarks, indent=2)}

RAW METRICS FOUND:
{json.dumps({k: v for k, v in raw_metrics.items()}, indent=2)}

ANNUAL REPORT TEXT:
{combined_text}

TASK: Extract hospital-level data using the benchmarks above as ground truth. 
Do NOT exceed benchmark ranges by more than 15% unless explicitly justified."""
        
        return context
    
    def _combine_chunks(self, chunks: List[Dict[str, str]], max_chars: int = 25000) -> str:
        """Combine text chunks within token limits."""
        combined = ""
        
        for chunk in chunks:
            page_text = f"\n--- Page {chunk['page']} ---\n{chunk['text']}"
            
            if len(combined) + len(page_text) > max_chars:
                break
            
            combined += page_text
        
        return combined[:max_chars]
    
    def _call_groq_api(self, context: str) -> Dict:
        """Make API call to Groq LLaMA-3."""
        try:
            response = self.client.chat.completions.create(
                model=GROQ_MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": context}
                ],
                temperature=0,
                max_tokens=8000
            )
            
            result_text = response.choices[0].message.content.strip()
            print(f"\nLLM Response Preview:\n{result_text[:400]}...\n")
            
            # Parse JSON response
            result = self._parse_json_response(result_text)
            
            return result
        
        except Exception as e:
            print(f"❌ Groq API call failed: {e}")
            return {}
    
    def _parse_json_response(self, text: str) -> Dict:
        """Parse JSON from LLM response."""
        # Remove markdown code blocks
        text = re.sub(r'```json\s*', '', text)
        text = re.sub(r'```\s*', '', text)
        
        try:
            data = json.loads(text)
            return data
        except json.JSONDecodeError as e:
            print(f"⚠️  JSON parsing failed: {e}")
            return {}
    
    def _validate_against_benchmarks(self, hospital: Dict) -> Dict:
        """Validate hospital data against extracted benchmarks."""
        # ARPOB validation (±15% of benchmark)
        if 'arpob_mean' in self.benchmarks:
            arpob_max = self.benchmarks['arpob_mean'] * 1.15
            arpob_min = self.benchmarks['arpob_mean'] * 0.85
            
            if hospital.get('arpob', 0) > arpob_max:
                print(f"  ⚠️  {hospital['hospital_name']}: ARPOB capped from {hospital['arpob']:,.0f} to {arpob_max:,.0f}")
                hospital['arpob'] = arpob_max
                hospital['inferred'] = True
            elif hospital.get('arpob', 0) < arpob_min and hospital.get('arpob', 0) > 0:
                hospital['arpob'] = max(hospital['arpob'], arpob_min)
        
        # Occupancy validation
        if 'occupancy_mean' in self.benchmarks:
            occ_max = min(90, self.benchmarks['occupancy_mean'] * 1.10)
            
            if hospital.get('initial_occupancy', 0) > occ_max:
                print(f"  ⚠️  {hospital['hospital_name']}: Occupancy capped from {hospital['initial_occupancy']:.1f}% to {occ_max:.1f}%")
                hospital['initial_occupancy'] = occ_max
                hospital['inferred'] = True
        
        # ARPOB growth validation
        if 'arpob_growth' in self.benchmarks:
            hospital['arpob_growth'] = min(hospital.get('arpob_growth', 7.0), 
                                          self.benchmarks['arpob_growth'] * 1.5)
        
        return hospital
    
    def _generate_fallback_data(self) -> Dict:
        """Generate fallback data using benchmarks."""
        arpob = self.benchmarks.get('arpob_mean', 35000)
        occupancy = self.benchmarks.get('occupancy_mean', 65)
        
        return {
            'hospitals': [{
                'hospital_name': 'Sample Hospital (Extracted from Benchmarks)',
                'beds': 200,
                'commissioning_stage': 'mature (>5 yrs)',
                'city_tier': 'tier-2 city',
                'case_mix_level': 'multi-specialty',
                'initial_occupancy': occupancy,
                'target_occupancy': min(85, occupancy + 10),
                'occupancy_growth': 2.5,
                'arpob': arpob,
                'arpob_growth': self.benchmarks.get('arpob_growth', 6.5),
                'start_year': 'FY25',
                'inferred': True
            }],
            'report_benchmarks': self.benchmarks
        }


# ============================================================================
# CLASS: ProjectionEngine
# ============================================================================

class ProjectionEngine:
    """Generates calibrated multi-year revenue projections."""
    
    def __init__(self, hospital_data: List[Dict], report_benchmarks: Dict):
        """Initialize projection engine with hospital data and benchmarks."""
        self.hospital_data = hospital_data
        self.report_benchmarks = report_benchmarks
        self.projection_years = ['FY25', 'FY26', 'FY27', 'FY28', 'FY29', 'FY30', 'FY31']
        print("✓ Calibrated Projection Engine initialized\n")
    
    def generate_projections(self) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """Generate projections with 3 scenarios."""
        print("="*80)
        print("STEP 3: REVENUE PROJECTION WITH CALIBRATION")
        print("="*80)
        
        # Generate base scenario
        base_projections = self._generate_scenario(self.hospital_data, scenario='base')
        
        # Calibrate to report revenue
        calibration_factor = self._calculate_calibration_factor(base_projections)
        print(f"\n📐 Network Calibration Factor: {calibration_factor:.3f}")
        
        # Apply calibration
        base_projections['Annual Revenue (₹ Cr)'] *= calibration_factor
        base_projections['Daily Revenue (₹)'] *= calibration_factor
        
        # Generate pessimistic and optimistic scenarios
        pessimistic_projections = self._generate_scenario(self.hospital_data, scenario='pessimistic')
        optimistic_projections = self._generate_scenario(self.hospital_data, scenario='optimistic')
        
        # Apply same calibration factor
        pessimistic_projections['Annual Revenue (₹ Cr)'] *= calibration_factor
        optimistic_projections['Annual Revenue (₹ Cr)'] *= calibration_factor
        
        # Create inputs DataFrame
        inputs_df = pd.DataFrame(self.hospital_data)
        
        print(f"\n✓ Three-scenario projections generated (Base/Pessimistic/Optimistic)\n")
        
        return inputs_df, base_projections, pessimistic_projections, optimistic_projections
    
    def _generate_scenario(self, hospital_data: List[Dict], scenario: str = 'base') -> pd.DataFrame:
        """Generate projections for a specific scenario."""
        all_projections = []
        
        # Scenario multipliers
        multipliers = {
            'pessimistic': {'arpob': 0.85, 'occupancy': 0.90, 'growth': 0.70},
            'base': {'arpob': 1.0, 'occupancy': 1.0, 'growth': 1.0},
            'optimistic': {'arpob': 1.15, 'occupancy': 1.10, 'growth': 1.30}
        }
        
        mult = multipliers[scenario]
        
        for hospital in hospital_data:
            projection = self._project_hospital(hospital, mult)
            all_projections.append(projection)
        
        return pd.concat(all_projections, ignore_index=True)
    
    def _project_hospital(self, hospital: Dict, multipliers: Dict) -> pd.DataFrame:
        """Generate 7-year projection using sigmoid ramp."""
        projections = []
        
        # Extract parameters
        hospital_name = hospital['hospital_name']
        total_beds = hospital['beds']
        current_occ = hospital['initial_occupancy'] * multipliers['occupancy']
        target_occ = min(85, hospital['target_occupancy'] * multipliers['occupancy'])
        occ_growth = hospital['occupancy_growth'] * multipliers['growth']
        current_arpob = hospital['arpob'] * multipliers['arpob']
        arpob_growth = hospital['arpob_growth'] * multipliers['growth']
        
        # Calculate years to target
        years_to_target = max(3, int((target_occ - current_occ) / occ_growth))
        
        for year in self.projection_years:
            year_idx = self.projection_years.index(year)
            
            # Sigmoid occupancy ramp
            if year_idx == 0:
                occupancy = current_occ
            else:
                occupancy = self._sigmoid_ramp(current_occ, target_occ, year_idx, years_to_target)
            
            # Cap based on stage
            stage = hospital.get('commissioning_stage', 'mature (>5 yrs)')
            if 'mature' in stage:
                occupancy = min(85, occupancy)
            elif 'scaling' in stage:
                occupancy = min(80, occupancy)
            else:
                occupancy = min(75, occupancy)
            
            # ARPOB with compound growth
            arpob = current_arpob * ((1 + arpob_growth / 100) ** year_idx)
            
            # Calculate revenue
            occupied_beds = total_beds * (occupancy / 100)
            daily_revenue = occupied_beds * arpob
            annual_revenue = daily_revenue * 365
            
            projections.append({
                'Hospital': hospital_name,
                'Year': year,
                'Stage': hospital.get('commissioning_stage', 'N/A'),
                'Total Beds': total_beds,
                'Occupancy %': round(occupancy, 2),
                'Occupied Beds': round(occupied_beds, 2),
                'ARPOB (₹)': round(arpob, 2),
                'Daily Revenue (₹)': round(daily_revenue, 2),
                'Annual Revenue (₹ Cr)': round(annual_revenue / 10000000, 2)
            })
        
        return pd.DataFrame(projections)
    
    def _sigmoid_ramp(self, current: float, target: float, year_idx: int, years_to_target: int) -> float:
        """Sigmoid (S-curve) occupancy ramp."""
        if years_to_target <= 0:
            return target
        
        progress = year_idx / years_to_target
        
        # Logistic function: smooth S-curve
        sigmoid = 1 / (1 + np.exp(-6 * (progress - 0.5)))
        
        occupancy = current + (target - current) * sigmoid
        
        return occupancy
    
    def _calculate_calibration_factor(self, projections_df: pd.DataFrame) -> float:
        """Calculate calibration factor to match report revenue."""
        if 'revenue_total' not in self.report_benchmarks:
            print("  ℹ️  No report revenue found, skipping calibration")
            return 1.0
        
        fy25_model = projections_df[projections_df['Year'] == 'FY25']['Annual Revenue (₹ Cr)'].sum()
        fy25_report = self.report_benchmarks['revenue_total']
        
        if fy25_model == 0:
            return 1.0
        
        factor = fy25_report / fy25_model
        
        print(f"  Model FY25: ₹{fy25_model:.2f} Cr")
        print(f"  Report FY25: ₹{fy25_report:.2f} Cr")
        
        return factor


# ============================================================================
# CLASS: ExcelFormatter
# ============================================================================

class ExcelFormatter:
    """Exports data to Excel with three-scenario analysis."""
    
    def __init__(self, inputs_df: pd.DataFrame, base_df: pd.DataFrame, 
                 pessimistic_df: pd.DataFrame, optimistic_df: pd.DataFrame):
        """Initialize formatter."""
        self.inputs_df = inputs_df
        self.base_df = base_df
        self.pessimistic_df = pessimistic_df
        self.optimistic_df = optimistic_df
        print("✓ Enhanced Excel formatter initialized\n")
    
    def export_all(self, filename: str = 'revenue_projection_calibrated.xlsx'):
        """Export all scenarios to Excel."""
        print("="*80)
        print("STEP 4: EXCEL EXPORT")
        print("="*80)
        print(f"📊 Creating {filename}...")
        
        with pd.ExcelWriter(filename, engine='openpyxl') as writer:
            # Sheet 1: Inputs
            self.inputs_df.to_excel(writer, sheet_name='Inputs', index=False)
            
            # Sheet 2: Base Scenario
            self.base_df.to_excel(writer, sheet_name='Base Scenario', index=False)
            
            # Sheet 3: Pessimistic
            self.pessimistic_df.to_excel(writer, sheet_name='Pessimistic', index=False)
            
            # Sheet 4: Optimistic
            self.optimistic_df.to_excel(writer, sheet_name='Optimistic', index=False)
            
            # Sheet 5: Summary Comparison
            summary_df = self._create_scenario_summary()
            summary_df.to_excel(writer, sheet_name='Scenario Summary', index=False)
            
            # Format all sheets
            workbook = writer.book
            for sheet_name in workbook.sheetnames:
                worksheet = writer.sheets[sheet_name]
                self._format_sheet(worksheet, sheet_name)
        
        print(f"✓ {filename} created successfully\n")
    
    def _create_scenario_summary(self) -> pd.DataFrame:
        """Create scenario comparison summary."""
        scenarios = {
            'Pessimistic': self.pessimistic_df,
            'Base': self.base_df,
            'Optimistic': self.optimistic_df
        }
        
        summary = []
        
        for scenario_name, df in scenarios.items():
            for year in df['Year'].unique():
                year_data = df[df['Year'] == year]
                summary.append({
                    'Scenario': scenario_name,
                    'Year': year,
                    'Total Revenue (₹ Cr)': year_data['Annual Revenue (₹ Cr)'].sum(),
                    'Avg Occupancy %': year_data['Occupancy %'].mean(),
                    'Avg ARPOB (₹)': year_data['ARPOB (₹)'].mean()
                })
        
        return pd.DataFrame(summary)
    
    def _format_sheet(self, worksheet, sheet_name: str):
        """Apply formatting to worksheet."""
        # Header formatting
        header_fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
        header_font = Font(bold=True, color='FFFFFF', size=11)
        
        for cell in worksheet[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center')
        
        # Auto-adjust columns
        for column in worksheet.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            
            for cell in column:
                try:
                    if cell.value:
                        max_length = max(max_length, len(str(cell.value)))
                except:
                    pass
            
            worksheet.column_dimensions[column_letter].width = min(max_length + 2, 50)
        
        # Apply borders
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        for row in worksheet.iter_rows(min_row=1, max_row=worksheet.max_row):
            for cell in row:
                cell.border = thin_border
        
        # Highlight revenue columns
        revenue_fill = PatternFill(start_color='E2EFDA', end_color='E2EFDA', fill_type='solid')
        
        for col_idx, cell in enumerate(worksheet[1], 1):
            if 'Revenue' in str(cell.value):
                for row in range(2, worksheet.max_row + 1):
                    worksheet.cell(row, col_idx).fill = revenue_fill


# ============================================================================
# MAIN ORCHESTRATION
# ============================================================================

def main():
    """Main execution function."""
    print("\n" + "="*80)
    print("  DATA-DRIVEN HOSPITAL REVENUE PROJECTION SYSTEM")
    print("  Extract → Validate → Calibrate → Project")
    print("="*80 + "\n")
    
    if len(sys.argv) < 2:
        print("❌ Usage: python data_driven_revenue.py input.pdf\n")
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    
    try:
        # Step 1: Extract text and numeric metrics
        extractor = PDFExtractor(pdf_path)
        chunks, raw_metrics, benchmarks = extractor.extract_all()
        
        # Step 2: LLM interpretation (anchored to benchmarks)
        interpreter = LLMInterpreter(GROQ_API_KEY, benchmarks)
        result = interpreter.analyze_chunks(chunks, raw_metrics)
        
        hospital_data = result.get('hospitals', [])
        report_benchmarks = result.get('report_benchmarks', benchmarks)
        
        # Display extracted data
        print("="*80)
        print("EXTRACTED HOSPITAL DATA (VALIDATED):")
        print("="*80)
        for idx, hospital in enumerate(hospital_data, 1):
            inferred = " [INFERRED]" if hospital.get('inferred') else ""
            print(f"\n{idx}. {hospital['hospital_name']}{inferred}")
            print(f"   Beds: {hospital['beds']}")
            print(f"   Stage: {hospital['commissioning_stage']}")
            print(f"   Occupancy: {hospital['initial_occupancy']:.1f}% → {hospital['target_occupancy']:.1f}%")
            print(f"   ARPOB: ₹{hospital['arpob']:,.0f} (+{hospital['arpob_growth']:.1f}% YoY)")
        print()
        
        # Step 3: Generate calibrated projections
        projection_engine = ProjectionEngine(hospital_data, report_benchmarks)
        inputs_df, base_df, pessimistic_df, optimistic_df = projection_engine.generate_projections()
        
        # Step 4: Export to Excel
        formatter = ExcelFormatter(inputs_df, base_df, pessimistic_df, optimistic_df)
        formatter.export_all()
        
        # Success summary
        print("="*80)
        print("✅ PROCESS COMPLETED SUCCESSFULLY!")
        print("="*80)
        
        fy25_base = base_df[base_df['Year']=='FY25']['Annual Revenue (₹ Cr)'].sum()
        fy31_base = base_df[base_df['Year']=='FY31']['Annual Revenue (₹ Cr)'].sum()
        cagr = ((fy31_base / fy25_base) ** (1/6) - 1) * 100
        
        fy25_pess = pessimistic_df[pessimistic_df['Year']=='FY25']['Annual Revenue (₹ Cr)'].sum()
        fy25_opt = optimistic_df[optimistic_df['Year']=='FY25']['Annual Revenue (₹ Cr)'].sum()
        
        print(f"\nRevenue Projections:")
        print(f"  FY25 (Pessimistic): ₹{fy25_pess:.2f} Cr")
        print(f"  FY25 (Base):        ₹{fy25_base:.2f} Cr")
        print(f"  FY25 (Optimistic):  ₹{fy25_opt:.2f} Cr")
        print(f"\n  FY31 (Base):        ₹{fy31_base:.2f} Cr")
        print(f"  6-Year CAGR:        {cagr:.2f}%")
        print()
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()