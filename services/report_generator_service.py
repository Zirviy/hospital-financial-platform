"""
Report Generator Service
Generate PDF and PowerPoint reports
"""

from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import Dict, List
import io

class ReportGenerator:
    """Generate PDF and PowerPoint financial reports"""
    
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Setup custom styles for PDF"""
        # Title style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#667eea'),
            spaceAfter=30,
            alignment=TA_CENTER
        ))
        
        # Subtitle style
        self.styles.add(ParagraphStyle(
            name='CustomSubtitle',
            parent=self.styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#764ba2'),
            spaceAfter=12
        ))
    
    def generate_pdf_report(self, data: Dict, output_path: str) -> bool:
        """Generate comprehensive PDF report"""
        
        try:
            doc = SimpleDocTemplate(output_path, pagesize=A4)
            story = []
            
            # Title
            title = Paragraph("Hospital Financial Analysis Report", self.styles['CustomTitle'])
            story.append(title)
            story.append(Spacer(1, 0.5*inch))
            
            # Date
            date_text = f"Generated on: {datetime.now().strftime('%B %d, %Y')}"
            story.append(Paragraph(date_text, self.styles['Normal']))
            story.append(Spacer(1, 0.3*inch))
            
            # Executive Summary
            if 'ratios' in data:
                story.append(Paragraph("Executive Summary", self.styles['CustomSubtitle']))
                story.append(Spacer(1, 0.2*inch))
                
                ratios = data['ratios']
                assessments = ratios.get('assessments', {})
                
                summary_data = [
                    ['Metric', 'Value', 'Status'],
                    ['Current Ratio', f"{ratios.get('liquidity', {}).get('current_ratio', 0):.2f}", assessments.get('current_ratio', 'N/A')],
                    ['ROA', f"{ratios.get('profitability', {}).get('roa', 0):.2f}%", assessments.get('roa', 'N/A')],
                    ['ROE', f"{ratios.get('profitability', {}).get('roe', 0):.2f}%", assessments.get('roe', 'N/A')],
                    ['Debt-to-Equity', f"{ratios.get('leverage', {}).get('debt_to_equity', 0):.2f}", assessments.get('debt_to_equity', 'N/A')]
                ]
                
                t = Table(summary_data, colWidths=[3*inch, 1.5*inch, 1.5*inch])
                t.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 12),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                
                story.append(t)
                story.append(PageBreak())
            
            # Liquidity Ratios
            if 'ratios' in data and 'liquidity' in data['ratios']:
                story.append(Paragraph("Liquidity Ratios", self.styles['CustomSubtitle']))
                story.append(Spacer(1, 0.2*inch))
                
                liq = data['ratios']['liquidity']
                
                liq_data = [
                    ['Ratio', 'Value'],
                    ['Current Ratio', f"{liq.get('current_ratio', 0):.2f}"],
                    ['Quick Ratio', f"{liq.get('quick_ratio', 0):.2f}"],
                    ['Working Capital', f"₹{liq.get('working_capital', 0):,.0f} Cr"],
                    ['Cash Ratio', f"{liq.get('cash_ratio', 0):.2f}"]
                ]
                
                t = Table(liq_data, colWidths=[3*inch, 3*inch])
                t.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#764ba2')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                
                story.append(t)
                story.append(Spacer(1, 0.3*inch))
            
            # Profitability Ratios
            if 'ratios' in data and 'profitability' in data['ratios']:
                story.append(Paragraph("Profitability Ratios", self.styles['CustomSubtitle']))
                story.append(Spacer(1, 0.2*inch))
                
                prof = data['ratios']['profitability']
                
                prof_data = [
                    ['Ratio', 'Value'],
                    ['ROA', f"{prof.get('roa', 0):.2f}%"],
                    ['ROE', f"{prof.get('roe', 0):.2f}%"],
                    ['Net Profit Margin', f"{prof.get('net_profit_margin', 0):.2f}%"],
                    ['Operating Margin', f"{prof.get('operating_margin', 0):.2f}%"],
                    ['EBITDA Margin', f"{prof.get('ebitda_margin', 0):.2f}%"]
                ]
                
                t = Table(prof_data, colWidths=[3*inch, 3*inch])
                t.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#764ba2')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                
                story.append(t)
                story.append(PageBreak())
            
            # Recommendations
            story.append(Paragraph("Recommendations", self.styles['CustomSubtitle']))
            story.append(Spacer(1, 0.2*inch))
            
            recommendations = self._generate_recommendations(data)
            for rec in recommendations:
                story.append(Paragraph(f"• {rec}", self.styles['Normal']))
                story.append(Spacer(1, 0.1*inch))
            
            # Build PDF
            doc.build(story)
            return True
            
        except Exception as e:
            print(f"Error generating PDF: {e}")
            return False
    
    def generate_ppt_report(self, data: Dict, output_path: str) -> bool:
        """Generate PowerPoint presentation"""
        
        try:
            prs = Presentation()
            prs.slide_width = Inches(10)
            prs.slide_height = Inches(7.5)
            
            # Slide 1: Title
            slide = prs.slides.add_slide(prs.slide_layouts[0])
            title = slide.shapes.title
            subtitle = slide.placeholders[1]
            
            title.text = "Hospital Financial Analysis"
            subtitle.text = f"Generated on {datetime.now().strftime('%B %d, %Y')}"
            
            # Slide 2: Executive Summary
            if 'ratios' in data:
                slide = prs.slides.add_slide(prs.slide_layouts[1])
                title = slide.shapes.title
                title.text = "Executive Summary"
                
                # Add content
                txBox = slide.shapes.add_textbox(Inches(1), Inches(2), Inches(8), Inches(4))
                tf = txBox.text_frame
                
                ratios = data['ratios']
                assessments = ratios.get('assessments', {})
                
                metrics = [
                    f"Current Ratio: {ratios.get('liquidity', {}).get('current_ratio', 0):.2f} - {assessments.get('current_ratio', 'N/A')}",
                    f"ROA: {ratios.get('profitability', {}).get('roa', 0):.2f}% - {assessments.get('roa', 'N/A')}",
                    f"ROE: {ratios.get('profitability', {}).get('roe', 0):.2f}% - {assessments.get('roe', 'N/A')}",
                    f"Debt-to-Equity: {ratios.get('leverage', {}).get('debt_to_equity', 0):.2f} - {assessments.get('debt_to_equity', 'N/A')}"
                ]
                
                for metric in metrics:
                    p = tf.add_paragraph()
                    p.text = metric
                    p.font.size = Pt(18)
                    p.space_after = Pt(12)
            
            # Slide 3: Liquidity Analysis
            if 'ratios' in data and 'liquidity' in data['ratios']:
                slide = prs.slides.add_slide(prs.slide_layouts[1])
                title = slide.shapes.title
                title.text = "Liquidity Analysis"
                
                txBox = slide.shapes.add_textbox(Inches(1), Inches(2), Inches(8), Inches(4))
                tf = txBox.text_frame
                
                liq = data['ratios']['liquidity']
                
                metrics = [
                    f"Current Ratio: {liq.get('current_ratio', 0):.2f}",
                    f"Quick Ratio: {liq.get('quick_ratio', 0):.2f}",
                    f"Working Capital: ₹{liq.get('working_capital', 0):,.0f} Cr",
                    f"Cash Ratio: {liq.get('cash_ratio', 0):.2f}"
                ]
                
                for metric in metrics:
                    p = tf.add_paragraph()
                    p.text = metric
                    p.font.size = Pt(18)
                    p.space_after = Pt(12)
            
            # Slide 4: Profitability Analysis
            if 'ratios' in data and 'profitability' in data['ratios']:
                slide = prs.slides.add_slide(prs.slide_layouts[1])
                title = slide.shapes.title
                title.text = "Profitability Analysis"
                
                txBox = slide.shapes.add_textbox(Inches(1), Inches(2), Inches(8), Inches(4))
                tf = txBox.text_frame
                
                prof = data['ratios']['profitability']
                
                metrics = [
                    f"ROA: {prof.get('roa', 0):.2f}%",
                    f"ROE: {prof.get('roe', 0):.2f}%",
                    f"Net Profit Margin: {prof.get('net_profit_margin', 0):.2f}%",
                    f"Operating Margin: {prof.get('operating_margin', 0):.2f}%"
                ]
                
                for metric in metrics:
                    p = tf.add_paragraph()
                    p.text = metric
                    p.font.size = Pt(18)
                    p.space_after = Pt(12)
            
            # Slide 5: Recommendations
            slide = prs.slides.add_slide(prs.slide_layouts[1])
            title = slide.shapes.title
            title.text = "Recommendations"
            
            txBox = slide.shapes.add_textbox(Inches(1), Inches(2), Inches(8), Inches(4))
            tf = txBox.text_frame
            
            recommendations = self._generate_recommendations(data)
            for rec in recommendations[:5]:  # Top 5
                p = tf.add_paragraph()
                p.text = rec
                p.level = 0
                p.font.size = Pt(16)
                p.space_after = Pt(10)
            
            # Save
            prs.save(output_path)
            return True
            
        except Exception as e:
            print(f"Error generating PowerPoint: {e}")
            return False
    
    def _generate_recommendations(self, data: Dict) -> List[str]:
        """Generate recommendations based on analysis"""
        recommendations = []
        
        if 'ratios' in data:
            ratios = data['ratios']
            assessments = ratios.get('assessments', {})
            
            # Liquidity recommendations
            if assessments.get('current_ratio') == 'Poor':
                recommendations.append("Improve liquidity by reducing short-term liabilities or increasing liquid assets")
            
            # Profitability recommendations
            if assessments.get('roa') == 'Poor':
                recommendations.append("Enhance asset utilization to improve Return on Assets")
            
            if assessments.get('roe') == 'Poor':
                recommendations.append("Focus on increasing profitability to improve Return on Equity")
            
            # Leverage recommendations
            if assessments.get('debt_to_equity') == 'Poor':
                recommendations.append("Consider reducing debt levels or increasing equity to improve debt-to-equity ratio")
            
            # General recommendations
            recommendations.append("Conduct regular financial health check-ups quarterly")
            recommendations.append("Implement cost optimization strategies in operational areas")
            recommendations.append("Diversify revenue streams to reduce dependency")
            recommendations.append("Invest in technology to improve efficiency and reduce costs")
        
        return recommendations if recommendations else [
            "Continue monitoring financial metrics regularly",
            "Maintain current financial health standards",
            "Explore opportunities for growth and expansion"
        ]