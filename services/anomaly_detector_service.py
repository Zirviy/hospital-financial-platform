"""
Anomaly Detection Service
Detect unusual patterns in financial data using ML and statistical methods
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple
from sklearn.ensemble import IsolationForest
from scipy import stats

class AnomalyDetector:
    """Detect anomalies in financial data"""
    
    def __init__(self):
        """Initialize anomaly detector"""
        self.isolation_forest = IsolationForest(
            contamination=0.1,  # Expect 10% anomalies
            random_state=42
        )
    
    def detect_anomalies_in_expenses(self, expense_data: pd.DataFrame) -> Dict[str, any]:
        """
        Detect anomalies in expense data
        
        Args:
            expense_data: DataFrame with columns ['Item', 'Amount', 'Category', 'Year']
        
        Returns:
            Dict with anomalies and explanations
        """
        if expense_data.empty or 'Amount' not in expense_data.columns:
            return {'anomalies': [], 'method': 'none', 'error': 'Invalid data'}
        
        amounts = expense_data['Amount'].values.reshape(-1, 1)
        
        # Method 1: Statistical (Z-score)
        z_scores = np.abs(stats.zscore(amounts.flatten()))
        z_anomalies = np.where(z_scores > 3)[0]  # 3 sigma rule
        
        # Method 2: IQR Method
        Q1 = np.percentile(amounts, 25)
        Q3 = np.percentile(amounts, 75)
        IQR = Q3 - Q1
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        iqr_anomalies = np.where((amounts < lower_bound) | (amounts > upper_bound))[0]
        
        # Method 3: Isolation Forest (ML-based)
        if len(amounts) > 5:  # Need minimum samples
            self.isolation_forest.fit(amounts)
            predictions = self.isolation_forest.predict(amounts)
            ml_anomalies = np.where(predictions == -1)[0]
        else:
            ml_anomalies = []
        
        # Combine results (consensus approach)
        all_anomalies = set(z_anomalies) | set(iqr_anomalies) | set(ml_anomalies)
        
        # Build detailed anomaly list
        anomalies = []
        for idx in all_anomalies:
            item = expense_data.iloc[idx]
            amount = item['Amount']
            
            # Determine severity
            z_score = z_scores[idx] if idx < len(z_scores) else 0
            
            if z_score > 4:
                severity = 'Critical'
                color = '🔴'
            elif z_score > 3:
                severity = 'High'
                color = '🟠'
            else:
                severity = 'Medium'
                color = '🟡'
            
            # Explanation
            median = np.median(amounts)
            deviation = ((amount - median) / median * 100) if median > 0 else 0
            
            explanation = self._generate_explanation(amount, median, deviation, item)
            
            anomalies.append({
                'index': int(idx),
                'item': item.get('Item', 'Unknown'),
                'category': item.get('Category', 'Unknown'),
                'amount': float(amount),
                'year': item.get('Year', 'Unknown'),
                'severity': severity,
                'color': color,
                'z_score': float(z_score),
                'deviation_percent': float(deviation),
                'explanation': explanation,
                'detected_by': self._get_detection_methods(idx, z_anomalies, iqr_anomalies, ml_anomalies)
            })
        
        # Sort by severity
        severity_order = {'Critical': 0, 'High': 1, 'Medium': 2}
        anomalies.sort(key=lambda x: severity_order[x['severity']])
        
        return {
            'total_anomalies': len(anomalies),
            'anomalies': anomalies,
            'total_items': len(expense_data),
            'anomaly_rate': len(anomalies) / len(expense_data) * 100 if len(expense_data) > 0 else 0,
            'statistics': {
                'mean': float(np.mean(amounts)),
                'median': float(np.median(amounts)),
                'std': float(np.std(amounts)),
                'min': float(np.min(amounts)),
                'max': float(np.max(amounts)),
                'Q1': float(Q1),
                'Q3': float(Q3),
                'IQR': float(IQR)
            }
        }
    
    def detect_revenue_anomalies(self, revenue_data: pd.DataFrame) -> Dict[str, any]:
        """Detect anomalies in revenue streams"""
        return self.detect_anomalies_in_expenses(revenue_data)  # Same logic
    
    def detect_cashflow_anomalies(self, cashflow_data: pd.DataFrame) -> Dict[str, any]:
        """Detect sudden changes in cash flow"""
        
        if cashflow_data.empty or 'Amount' not in cashflow_data.columns:
            return {'anomalies': [], 'method': 'none', 'error': 'Invalid data'}
        
        # Sort by date if available
        if 'Year' in cashflow_data.columns:
            cashflow_data = cashflow_data.sort_values('Year')
        
        amounts = cashflow_data['Amount'].values
        
        # Detect sudden changes (month-over-month)
        if len(amounts) > 2:
            changes = np.diff(amounts)
            pct_changes = np.where(amounts[:-1] != 0, changes / amounts[:-1] * 100, 0)
            
            # Flag changes > 50%
            large_changes = np.where(np.abs(pct_changes) > 50)[0]
            
            anomalies = []
            for idx in large_changes:
                old_val = amounts[idx]
                new_val = amounts[idx + 1]
                change = pct_changes[idx]
                
                anomalies.append({
                    'index': int(idx),
                    'from_period': cashflow_data.iloc[idx].get('Year', 'Unknown'),
                    'to_period': cashflow_data.iloc[idx + 1].get('Year', 'Unknown'),
                    'old_value': float(old_val),
                    'new_value': float(new_val),
                    'change_percent': float(change),
                    'severity': 'Critical' if abs(change) > 100 else 'High',
                    'explanation': f"Cash flow changed by {change:.1f}% from {old_val:,.0f} to {new_val:,.0f}"
                })
            
            return {
                'total_anomalies': len(anomalies),
                'anomalies': anomalies,
                'type': 'sudden_change'
            }
        
        return {'anomalies': [], 'type': 'insufficient_data'}
    
    def _generate_explanation(self, amount: float, median: float, deviation: float, item: pd.Series) -> str:
        """Generate human-readable explanation"""
        
        if deviation > 0:
            explanation = f"{item.get('Item', 'This item')} is {abs(deviation):.1f}% higher than the median expense of ₹{median:,.0f}"
            
            if deviation > 100:
                explanation += ". This is an extremely unusual expense and may indicate fraud or data error."
            elif deviation > 50:
                explanation += ". This is significantly higher than normal and should be reviewed."
            else:
                explanation += ". This is moderately higher than typical expenses."
        else:
            explanation = f"{item.get('Item', 'This item')} is {abs(deviation):.1f}% lower than the median expense of ₹{median:,.0f}"
            
            if abs(deviation) > 50:
                explanation += ". This unusually low value may indicate an error or special circumstance."
        
        return explanation
    
    def _get_detection_methods(self, idx: int, z_anomalies: np.ndarray, 
                               iqr_anomalies: np.ndarray, ml_anomalies: List) -> List[str]:
        """Get which methods detected this anomaly"""
        methods = []
        
        if idx in z_anomalies:
            methods.append('Statistical (Z-score)')
        if idx in iqr_anomalies:
            methods.append('IQR Method')
        if idx in ml_anomalies:
            methods.append('Machine Learning (Isolation Forest)')
        
        return methods
    
    def analyze_time_series_anomalies(self, time_series_data: pd.DataFrame, 
                                     value_column: str = 'Amount',
                                     time_column: str = 'Year') -> Dict[str, any]:
        """
        Detect anomalies in time series financial data
        
        Useful for detecting:
        - Sudden revenue drops
        - Unusual expense spikes
        - Cash flow irregularities
        """
        
        if time_series_data.empty:
            return {'anomalies': []}
        
        # Sort by time
        data = time_series_data.sort_values(time_column).copy()
        values = data[value_column].values
        
        # Calculate moving statistics
        window = min(3, len(values) - 1)
        if window < 2:
            return {'anomalies': [], 'error': 'Insufficient data for time series analysis'}
        
        rolling_mean = pd.Series(values).rolling(window=window, center=True).mean()
        rolling_std = pd.Series(values).rolling(window=window, center=True).std()
        
        # Detect points outside 2 standard deviations
        anomalies = []
        for i in range(len(values)):
            if pd.notna(rolling_mean[i]) and pd.notna(rolling_std[i]):
                z_score = abs((values[i] - rolling_mean[i]) / rolling_std[i]) if rolling_std[i] > 0 else 0
                
                if z_score > 2:
                    anomalies.append({
                        'index': int(i),
                        'time': data.iloc[i][time_column],
                        'value': float(values[i]),
                        'expected': float(rolling_mean[i]),
                        'deviation': float(z_score),
                        'severity': 'Critical' if z_score > 3 else 'High',
                        'explanation': f"Value {values[i]:,.0f} is {z_score:.1f} standard deviations from the moving average"
                    })
        
        return {
            'total_anomalies': len(anomalies),
            'anomalies': anomalies,
            'method': 'time_series'
        }