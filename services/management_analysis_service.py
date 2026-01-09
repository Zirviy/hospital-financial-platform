"""
Management Discussion Analysis Service
Extracts and analyzes Management Discussion & Analysis section from annual reports
Uses FinBERT to understand management sentiment about financial performance
"""

from transformers import AutoTokenizer, AutoModelForSequenceClassification
import torch
import numpy as np
from typing import Dict, List, Optional
import re
import warnings
warnings.filterwarnings('ignore')

# Try to import nltk for better sentence splitting
try:
    import nltk
    try:
        nltk.data.find('tokenizers/punkt')
    except LookupError:
        nltk.download('punkt', quiet=True)
    NLTK_AVAILABLE = True
except ImportError:
    NLTK_AVAILABLE = False

class ManagementAnalyzer:
    """Analyze Management Discussion & Analysis sections using FinBERT"""
    
    def __init__(self):
        """Initialize FinBERT model"""
        print("Loading FinBERT model for management analysis...")
        
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        print(f"  Using device: {self.device}")
        
        # Load FinBERT
        self.model_name = "ProsusAI/finbert"
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
        self.model = AutoModelForSequenceClassification.from_pretrained(self.model_name)
        
        self.model.to(self.device)
        self.model.eval()
        
        # Get labels
        if hasattr(self.model.config, 'id2label'):
            self.id2label = self.model.config.id2label
        else:
            self.id2label = {0: 'positive', 1: 'negative', 2: 'neutral'}
        
        print("✅ Management analyzer ready!")
    
    def extract_mda_section(self, text: str) -> str:
        """
        Extract Management Discussion & Analysis section from annual report
        """
        # Common section headers
        mda_patterns = [
            r'management\s+discussion\s+and\s+analysis',
            r'management\s+discussion',
            r'md&a',
            r"director'?s?\s+report",
            r'business\s+overview',
            r'outlook',
            r'future\s+prospects',
        ]
        
        text_lower = text.lower()
        
        # Find MDA section
        start_idx = -1
        for pattern in mda_patterns:
            match = re.search(pattern, text_lower)
            if match:
                start_idx = match.start()
                break
        
        if start_idx == -1:
            # No explicit MDA section, look for narrative paragraphs
            return self._extract_narrative_sections(text)
        
        # Find end of MDA section (usually before financial statements)
        end_patterns = [
            r'financial\s+statements?',
            r'balance\s+sheet',
            r'profit\s+and\s+loss',
            r'cash\s+flow\s+statement',
            r'notes\s+to\s+accounts?',
        ]
        
        end_idx = len(text)
        for pattern in end_patterns:
            match = re.search(pattern, text_lower[start_idx:])
            if match:
                end_idx = start_idx + match.start()
                break
        
        mda_text = text[start_idx:end_idx]
        
        # Clean up
        mda_text = self._clean_text(mda_text)
        
        return mda_text[:10000]  # Limit to first 10k chars
    
    def _extract_narrative_sections(self, text: str) -> str:
        """Extract narrative/discussion paragraphs if no explicit MDA section"""
        # Split into paragraphs
        paragraphs = text.split('\n\n')
        
        # Filter paragraphs with narrative content
        narrative_paragraphs = []
        for para in paragraphs:
            # Skip if too short or mostly numbers
            if len(para) < 100:
                continue
            
            # Count words vs numbers
            words = re.findall(r'\b[a-zA-Z]+\b', para)
            numbers = re.findall(r'\d+', para)
            
            if len(words) > len(numbers) * 2:  # More words than numbers
                narrative_paragraphs.append(para)
        
        return '\n\n'.join(narrative_paragraphs[:50])  # First 50 paragraphs
    
    def analyze_management_sentiment(self, mda_text: str) -> Dict[str, any]:
        """
        Analyze sentiment of management discussion
        """
        if not mda_text or len(mda_text) < 50:
            return {
                'sentiment': 'neutral',
                'confidence': 0.0,
                'analysis': 'Insufficient text for analysis',
                'key_topics': []
            }
        
        # Split into sentences
        sentences = self._split_sentences(mda_text)
        
        if not sentences:
            return self._analyze_short_text(mda_text)
        
        # Analyze each sentence
        results = []
        topic_sentiments = {}
        
        for sentence in sentences:
            if len(sentence.strip()) < 10:
                continue
            
            result = self._analyze_short_text(sentence)
            results.append(result)
            
            # Extract topics
            topics = self._extract_topics(sentence)
            for topic in topics:
                if topic not in topic_sentiments:
                    topic_sentiments[topic] = []
                topic_sentiments[topic].append(result['sentiment'])
        
        # Aggregate results
        sentiments = [r['sentiment'] for r in results]
        scores = [r['score'] for r in results]
        
        # Overall sentiment
        sentiment_counts = {
            'positive': sentiments.count('positive'),
            'negative': sentiments.count('negative'),
            'neutral': sentiments.count('neutral')
        }
        
        overall_sentiment = max(sentiment_counts, key=sentiment_counts.get)
        avg_score = np.mean(scores)
        confidence = max(sentiment_counts.values()) / len(sentiments)
        
        # Generate insights
        insights = self._generate_insights(sentiment_counts, topic_sentiments, avg_score)
        
        return {
            'sentiment': overall_sentiment,
            'score': avg_score,
            'confidence': confidence,
            'sentiment_distribution': sentiment_counts,
            'topic_sentiments': topic_sentiments,
            'insights': insights,
            'num_sentences': len(results),
            'text_length': len(mda_text)
        }
    
    def _analyze_short_text(self, text: str) -> Dict[str, any]:
        """Analyze short text segment"""
        text = self._clean_text(text)
        
        inputs = self.tokenizer(
            text,
            return_tensors="pt",
            truncation=True,
            max_length=512,
            padding=True
        )
        
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        
        with torch.no_grad():
            outputs = self.model(**inputs)
            predictions = torch.nn.functional.softmax(outputs.logits, dim=-1)
        
        probs = predictions[0].cpu().tolist()
        sentiment_idx = np.argmax(probs)
        sentiment = self.id2label[sentiment_idx]
        confidence = probs[sentiment_idx]
        
        score = 1.0 if sentiment == 'positive' else -1.0 if sentiment == 'negative' else 0.0
        score *= confidence
        
        return {
            'sentiment': sentiment,
            'score': score,
            'confidence': confidence
        }
    
    def _extract_topics(self, text: str) -> List[str]:
        """Extract key topics from text"""
        topics = []
        
        # Financial topics
        topic_keywords = {
            'Revenue': ['revenue', 'sales', 'income', 'turnover'],
            'Profitability': ['profit', 'margin', 'ebitda', 'earnings'],
            'Growth': ['growth', 'expansion', 'increase', 'rising'],
            'Operations': ['operations', 'operational', 'efficiency', 'performance'],
            'Market': ['market', 'competition', 'industry', 'sector'],
            'Risk': ['risk', 'challenge', 'concern', 'uncertainty'],
            'Future': ['future', 'outlook', 'expect', 'forecast', 'plan'],
            'Investment': ['investment', 'capex', 'capital expenditure'],
        }
        
        text_lower = text.lower()
        
        for topic, keywords in topic_keywords.items():
            if any(kw in text_lower for kw in keywords):
                topics.append(topic)
        
        return topics
    
    def _generate_insights(self, sentiment_counts: Dict, topic_sentiments: Dict, 
                          avg_score: float) -> List[str]:
        """Generate human-readable insights"""
        insights = []
        
        total = sum(sentiment_counts.values())
        pos_pct = sentiment_counts['positive'] / total * 100
        neg_pct = sentiment_counts['negative'] / total * 100
        
        # Overall sentiment insight
        if pos_pct > 60:
            insights.append(f"✅ Management is highly optimistic ({pos_pct:.0f}% positive statements)")
        elif pos_pct > 40:
            insights.append(f"ℹ️ Management maintains a balanced outlook ({pos_pct:.0f}% positive)")
        elif neg_pct > 40:
            insights.append(f"⚠️ Management expresses significant concerns ({neg_pct:.0f}% negative statements)")
        
        # Topic-specific insights
        for topic, sentiments in topic_sentiments.items():
            if len(sentiments) < 2:
                continue
            
            pos_count = sentiments.count('positive')
            neg_count = sentiments.count('negative')
            
            if pos_count > len(sentiments) * 0.6:
                insights.append(f"📈 Positive outlook on {topic}")
            elif neg_count > len(sentiments) * 0.6:
                insights.append(f"📉 Concerns mentioned about {topic}")
        
        # Score-based insight
        if avg_score > 0.3:
            insights.append("💡 Overall narrative suggests strong confidence in future performance")
        elif avg_score < -0.3:
            insights.append("💡 Overall narrative reflects caution about challenges ahead")
        
        return insights
    
    def correlate_with_financials(self, sentiment_result: Dict, financial_data: Dict) -> Dict[str, any]:
        """
        Correlate management sentiment with actual financial performance
        """
        correlation = {
            'alignment': 'unknown',
            'observations': []
        }
        
        sentiment = sentiment_result['sentiment']
        score = sentiment_result['score']
        
        # Check if we have profitability data
        if 'profitability' in financial_data:
            prof = financial_data['profitability']
            roa = prof.get('roa', 0)
            roe = prof.get('roe', 0)
            
            # Check alignment
            if sentiment == 'positive' and (roa > 10 or roe > 15):
                correlation['alignment'] = 'strong'
                correlation['observations'].append(
                    "✅ Management optimism is backed by strong profitability metrics"
                )
            elif sentiment == 'positive' and (roa < 5 or roe < 10):
                correlation['alignment'] = 'weak'
                correlation['observations'].append(
                    "⚠️ Management is optimistic despite moderate profitability"
                )
            elif sentiment == 'negative' and (roa < 5 or roe < 10):
                correlation['alignment'] = 'strong'
                correlation['observations'].append(
                    "✅ Management concerns align with lower profitability"
                )
            elif sentiment == 'negative' and (roa > 10 or roe > 15):
                correlation['alignment'] = 'contradictory'
                correlation['observations'].append(
                    "❓ Management expresses concerns despite strong profitability - investigate further"
                )
        
        # Check liquidity alignment
        if 'liquidity' in financial_data:
            liq = financial_data['liquidity']
            current_ratio = liq.get('current_ratio', 0)
            
            if 'Risk' in sentiment_result.get('topic_sentiments', {}):
                risk_sentiments = sentiment_result['topic_sentiments']['Risk']
                if 'negative' in risk_sentiments and current_ratio < 1.5:
                    correlation['observations'].append(
                        "⚠️ Management highlights liquidity risks - confirmed by current ratio"
                    )
        
        return correlation
    
    def _split_sentences(self, text: str) -> List[str]:
        """Split text into sentences"""
        if NLTK_AVAILABLE:
            try:
                return nltk.sent_tokenize(text)
            except:
                pass
        
        # Fallback
        sentences = re.split(r'[.!?]+\s+', text)
        return [s.strip() for s in sentences if len(s.strip()) > 10]
    
    def _clean_text(self, text: str) -> str:
        """Clean text"""
        text = ' '.join(text.split())
        text = re.sub(r'http\S+', '', text)
        text = re.sub(r'\S+@\S+', '', text)
        return text.strip()