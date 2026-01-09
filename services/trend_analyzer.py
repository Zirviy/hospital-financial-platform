"""
Trend Analysis Service
Multi-year trend analysis and forecasting
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
from sklearn.linear_model import LinearRegression  # ✅ CORRECT
from scipy import stats

class TrendAnalyzer:
    """Analyze financial trends across multiple years"""
    
    def __init__(self):
        self.model = LinearRegression()
    
    def analyze_balance_sheet_trends(self, balance_sheet: Dict[str, pd.DataFrame]) -> Dict[str, any]:
        """Analyze balance sheet trends"""
        
        if not balance_sheet or 'All Items' not in balance_sheet:
            return {'error': 'No data available'}
        
        df = balance_sheet['All Items']
        year_cols = [col for col in df.columns if col.startswith('FY')]
        
        if len(year_cols) < 2:
            return {'error': 'Need at least 2 years of data'}
        
        # Calculate trends for key categories
        trends = {}
        
        categories = ['Current Assets', 'Non-Current Assets', 'Current Liabilities', 
                     'Non-Current Liabilities', 'Total Equity']
        
        for category in categories:
            if category in balance_sheet:
                cat_df = balance_sheet[category]
                values = [cat_df[year].sum() for year in year_cols]
                
                # Calculate growth rate (CAGR)
                cagr = self._calculate_cagr(values)
                
                # Predict next year
                prediction = self._predict_next_year(values)
                
                # Trend direction
                trend_direction = self._get_trend_direction(values)
                
                trends[category] = {
                    'historical_values': values,
                    'years': year_cols,
                    'cagr': cagr,
                    'prediction': prediction,
                    'trend': trend_direction,
                    'latest_value': values[-1],
                    'change_from_previous': ((values[-1] - values[-2]) / values[-2] * 100) if len(values) > 1 and values[-2] != 0 else 0
                }
        
        return {
            'trends': trends,
            'years': year_cols,
            'type': 'balance_sheet'
        }
    
    def analyze_pl_trends(self, profit_loss: Dict[str, pd.DataFrame]) -> Dict[str, any]:
        """Analyze P&L trends"""
        
        if not profit_loss or 'All Items' not in profit_loss:
            return {'error': 'No data available'}
        
        df = profit_loss['All Items']
        year_cols = [col for col in df.columns if col.startswith('FY')]
        
        if len(year_cols) < 2:
            return {'error': 'Need at least 2 years of data'}
        
        trends = {}
        
        categories = ['Total Income', 'Total Expenses', 'Profit After Tax']
        
        for category in categories:
            if category in profit_loss:
                cat_df = profit_loss[category]
                values = [cat_df[year].sum() for year in year_cols]
                
                cagr = self._calculate_cagr(values)
                prediction = self._predict_next_year(values)
                trend_direction = self._get_trend_direction(values)
                
                trends[category] = {
                    'historical_values': values,
                    'years': year_cols,
                    'cagr': cagr,
                    'prediction': prediction,
                    'trend': trend_direction,
                    'latest_value': values[-1],
                    'change_from_previous': ((values[-1] - values[-2]) / values[-2] * 100) if len(values) > 1 and values[-2] != 0 else 0
                }
        
        return {
            'trends': trends,
            'years': year_cols,
            'type': 'profit_loss'
        }
    
    def analyze_cashflow_trends(self, cashflow: Dict[str, pd.DataFrame]) -> Dict[str, any]:
        """Analyze cash flow trends"""
        
        if not cashflow or 'All Items' not in cashflow:
            return {'error': 'No data available'}
        
        df = cashflow['All Items']
        year_cols = [col for col in df.columns if col.startswith('FY')]
        
        if len(year_cols) < 2:
            return {'error': 'Need at least 2 years of data'}
        
        trends = {}
        
        categories = ['Operating Activities', 'Investing Activities', 'Financing Activities']
        
        for category in categories:
            if category in cashflow:
                cat_df = cashflow[category]
                values = [cat_df[year].sum() for year in year_cols]
                
                cagr = self._calculate_cagr(values)
                prediction = self._predict_next_year(values)
                trend_direction = self._get_trend_direction(values)
                
                trends[category] = {
                    'historical_values': values,
                    'years': year_cols,
                    'cagr': cagr,
                    'prediction': prediction,
                    'trend': trend_direction,
                    'latest_value': values[-1],
                    'change_from_previous': ((values[-1] - values[-2]) / values[-2] * 100) if len(values) > 1 and values[-2] != 0 else 0
                }
        
        return {
            'trends': trends,
            'years': year_cols,
            'type': 'cashflow'
        }
    
    def _calculate_cagr(self, values: List[float]) -> float:
        """Calculate Compound Annual Growth Rate"""
        if len(values) < 2 or values[0] <= 0:
            return 0.0
        
        n = len(values) - 1
        cagr = (pow(values[-1] / values[0], 1/n) - 1) * 100
        
        return cagr
    
    def _predict_next_year(self, values: List[float]) -> float:
        """Predict next year value using linear regression"""
        if len(values) < 2:
            return values[-1] if values else 0
        
        X = np.array(range(len(values))).reshape(-1, 1)
        y = np.array(values)
        
        self.model.fit(X, y)
        
        next_x = np.array([[len(values)]])
        prediction = self.model.predict(next_x)[0]
        
        return max(0, prediction)  # Ensure non-negative
    
    def _get_trend_direction(self, values: List[float]) -> str:
        """Determine trend direction"""
        if len(values) < 2:
            return 'Insufficient Data'
        
        # Calculate slope
        X = np.array(range(len(values)))
        slope, _, r_value, _, _ = stats.linregress(X, values)
        
        if abs(r_value) < 0.5:
            return 'Volatile'
        elif slope > 0:
            return 'Increasing'
        else:
            return 'Decreasing'
    
    def compare_all_metrics(self, balance_sheet: Dict, profit_loss: Dict, 
                           cashflow: Dict) -> Dict[str, any]:
        """Compare trends across all financial statements"""
        
        bs_trends = self.analyze_balance_sheet_trends(balance_sheet)
        pl_trends = self.analyze_pl_trends(profit_loss)
        cf_trends = self.analyze_cashflow_trends(cashflow)
        
        # Summary metrics
        all_cagrs = []
        
        for trends in [bs_trends, pl_trends, cf_trends]:
            if 'trends' in trends:
                for category, data in trends['trends'].items():
                    all_cagrs.append({
                        'category': category,
                        'cagr': data['cagr'],
                        'type': trends['type']
                    })
        
        return {
            'balance_sheet': bs_trends,
            'profit_loss': pl_trends,
            'cashflow': cf_trends,
            'summary': {
                'all_cagrs': all_cagrs,
                'fastest_growing': max(all_cagrs, key=lambda x: x['cagr']) if all_cagrs else None,
                'slowest_growing': min(all_cagrs, key=lambda x: x['cagr']) if all_cagrs else None
            }
        }