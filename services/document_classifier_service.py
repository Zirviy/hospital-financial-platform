"""
Document Classifier Service - ML-Powered
Automatically classify financial documents using ML
"""

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
import pickle
import os
from pathlib import Path
from typing import Dict, Tuple, List
import re

class DocumentClassifier:
    """ML-based document classifier for financial documents"""
    
    def __init__(self):
        """Initialize classifier"""
        self.categories = [
            'Invoice',
            'Receipt', 
            'Bank Statement',
            'Financial Report',
            'Tax Document',
            'Contract',
            'Other'
        ]
        
        # Category descriptions for better understanding
        self.category_descriptions = {
            'Invoice': '📄 Bill or invoice from vendors/suppliers',
            'Receipt': '🧾 Payment receipt or transaction proof',
            'Bank Statement': '💰 Bank account statement or transaction history',
            'Financial Report': '📊 Annual report, balance sheet, P&L statement',
            'Tax Document': '📋 Tax forms, GST returns, ITR documents',
            'Contract': '📝 Agreements, contracts, legal documents',
            'Other': '📁 Other financial/business documents'
        }
        
        # Build or load model
        self.model = self._build_model()
        self.is_trained = False
    
    def _build_model(self) -> Pipeline:
        """Build ML pipeline"""
        return Pipeline([
            ('tfidf', TfidfVectorizer(
                max_features=500,
                ngram_range=(1, 2),
                stop_words='english',
                min_df=1
            )),
            ('clf', MultinomialNB(alpha=0.1))
        ])
    
    def _extract_features_from_text(self, text: str) -> str:
        """Extract key features from document text"""
        text = text.lower()
        
        # Extract key patterns
        features = []
        
        # Invoice patterns
        if any(word in text for word in ['invoice', 'bill', 'amount due', 'payment terms', 'invoice number', 'invoice date']):
            features.append('invoice_pattern')
        
        # Receipt patterns
        if any(word in text for word in ['receipt', 'paid', 'transaction', 'payment received', 'receipt number']):
            features.append('receipt_pattern')
        
        # Bank statement patterns
        if any(word in text for word in ['bank statement', 'account number', 'opening balance', 'closing balance', 'debit', 'credit', 'transaction date']):
            features.append('bank_statement_pattern')
        
        # Financial report patterns
        if any(word in text for word in ['balance sheet', 'income statement', 'cash flow', 'annual report', 'financial statements', 'profit and loss', 'assets', 'liabilities', 'equity']):
            features.append('financial_report_pattern')
        
        # Tax document patterns
        if any(word in text for word in ['tax', 'gst', 'income tax', 'itr', 'tax return', 'pan', 'tan', 'tax assessment']):
            features.append('tax_document_pattern')
        
        # Contract patterns
        if any(word in text for word in ['agreement', 'contract', 'party', 'whereas', 'hereby', 'terms and conditions', 'shall']):
            features.append('contract_pattern')
        
        # Combine original text with patterns
        return text + ' ' + ' '.join(features)
    
    def train_with_synthetic_data(self):
        """Train model with synthetic training data"""
        
        # Synthetic training data (you can expand this!)
        training_data = {
            'Invoice': [
                'invoice number 12345 date 01/01/2024 amount due rs 50000 payment terms net 30 days bill to vendor name',
                'tax invoice invoice no inv-2024-001 invoice date 15/02/2024 total amount 75000 gstin payment due date',
                'proforma invoice bill number description quantity rate amount total subtotal tax invoice_pattern',
                'invoice for services rendered invoice date payment terms amount payable invoice number customer details',
                'commercial invoice invoice no date total amount due payment method bank details vendor information'
            ],
            'Receipt': [
                'receipt number rcpt-001 date 01/01/2024 received from payment mode cash amount 5000 payment received',
                'payment receipt receipt no transaction id paid on amount received from signature receipt_pattern',
                'cash receipt receipt date received by payment for amount in words thank you for your payment',
                'official receipt receipt number date of payment amount paid mode of payment received from cashier',
                'money receipt receipt no date received with thanks from sum of rupees in settlement of account'
            ],
            'Bank Statement': [
                'bank statement account number 123456789 opening balance 100000 debit credit closing balance transaction date',
                'statement of account account holder name account number statement period transactions debit credit balance',
                'bank account statement date transaction description withdrawal deposit balance ifsc code bank_statement_pattern',
                'monthly bank statement account summary opening balance transactions closing balance bank name branch',
                'passbook statement account number date particulars withdrawals deposits balance branch name'
            ],
            'Financial Report': [
                'balance sheet assets current assets non-current assets liabilities current liabilities equity shareholders equity',
                'income statement revenue from operations total income expenses profit before tax profit after tax financial_report_pattern',
                'cash flow statement operating activities investing activities financing activities net cash flow',
                'annual report financial statements balance sheet profit and loss statement cash flow auditors report',
                'consolidated financial statements assets liabilities equity income expenses comprehensive income notes'
            ],
            'Tax Document': [
                'income tax return assessment year pan number taxable income total income tax paid tax payable itr form',
                'gst return gstin period outward supplies inward supplies igst cgst sgst output tax input tax credit',
                'tax assessment order assessment year pan total income tax demand tax credit notice tax_document_pattern',
                'form 26as pan assessment year tax deducted at source tds credit summary annual information statement',
                'advance tax challan assessment year pan quarter amount deposited major head tax code bsr code'
            ],
            'Contract': [
                'agreement contract dated between party first part party second part whereas hereby agree terms conditions',
                'service agreement this agreement entered between client contractor scope of work payment terms termination',
                'employment contract employer employee designation salary terms of employment notice period contract_pattern',
                'partnership deed partnership agreement partners profit sharing ratio capital contribution terms agreement',
                'lease agreement lessor lessee premises lease period rent deposit terms and conditions signatures'
            ],
            'Other': [
                'general document business correspondence letter memo note circular announcement information',
                'meeting minutes agenda discussion points action items attendees date next meeting schedule',
                'presentation slides overview objectives methodology findings conclusions recommendations',
                'certificate certification award recognition achievement issued to date signature seal',
                'form application questionnaire survey feedback response details submitted date reference'
            ]
        }
        
        # Prepare training data
        X_train = []
        y_train = []
        
        for category, texts in training_data.items():
            for text in texts:
                # Extract features
                features = self._extract_features_from_text(text)
                X_train.append(features)
                y_train.append(category)
        
        # Train model
        self.model.fit(X_train, y_train)
        self.is_trained = True
        
        print("✅ Document classifier trained successfully!")
        print(f"   Categories: {len(self.categories)}")
        print(f"   Training samples: {len(X_train)}")
    
    def classify_document(self, text: str) -> Dict[str, any]:
        """
        Classify a document
        
        Returns:
            dict with predicted category, confidence, and all probabilities
        """
        if not self.is_trained:
            self.train_with_synthetic_data()
        
        if not text or len(text.strip()) < 10:
            return {
                'category': 'Other',
                'confidence': 0.0,
                'probabilities': {},
                'description': self.category_descriptions['Other']
            }
        
        # Extract features
        features = self._extract_features_from_text(text)
        
        # Predict
        prediction = self.model.predict([features])[0]
        probabilities = self.model.predict_proba([features])[0]
        
        # Create probability dict
        prob_dict = {cat: float(prob) for cat, prob in zip(self.categories, probabilities)}
        
        # Get confidence
        confidence = max(probabilities)
        
        return {
            'category': prediction,
            'confidence': float(confidence),
            'probabilities': prob_dict,
            'description': self.category_descriptions.get(prediction, '')
        }
    
    def classify_document_from_file(self, file_content: bytes, filename: str) -> Dict[str, any]:
        """
        Classify document from uploaded file
        
        Args:
            file_content: File bytes
            filename: Name of file
        
        Returns:
            Classification result
        """
        # Extract text based on file type
        if filename.lower().endswith('.pdf'):
            text = self._extract_text_from_pdf(file_content)
        elif filename.lower().endswith('.txt'):
            text = file_content.decode('utf-8')
        else:
            return {
                'category': 'Other',
                'confidence': 0.0,
                'probabilities': {},
                'description': 'Unsupported file format',
                'error': 'Only PDF and TXT files are supported'
            }
        
        # Classify
        result = self.classify_document(text)
        result['filename'] = filename
        result['text_length'] = len(text)
        
        return result
    
    def _extract_text_from_pdf(self, file_content: bytes) -> str:
        """Extract text from PDF file"""
        try:
            import pdfplumber
            from io import BytesIO
            
            text = ""
            with pdfplumber.open(BytesIO(file_content)) as pdf:
                for page in pdf.pages[:5]:  # First 5 pages
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            
            return text
        except Exception as e:
            print(f"Error extracting PDF text: {e}")
            return ""
    
    def get_category_stats(self, classifications: List[Dict]) -> Dict[str, any]:
        """Get statistics from multiple classifications"""
        if not classifications:
            return {}
        
        # Count by category
        category_counts = {}
        for cls in classifications:
            cat = cls.get('category', 'Other')
            category_counts[cat] = category_counts.get(cat, 0) + 1
        
        # Average confidence by category
        category_confidence = {}
        for cat in self.categories:
            cat_confs = [c['confidence'] for c in classifications if c.get('category') == cat]
            if cat_confs:
                category_confidence[cat] = np.mean(cat_confs)
        
        return {
            'total_documents': len(classifications),
            'category_distribution': category_counts,
            'average_confidence': category_confidence,
            'most_common_category': max(category_counts, key=category_counts.get) if category_counts else None
        }