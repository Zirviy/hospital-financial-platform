"""
Financial Ratio Calculator Service
Automatically calculates 15+ financial ratios
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List

class RatioCalculator:
    """Calculate financial ratios from extracted statements"""
    
    def __init__(self):
        self.ratio_benchmarks = {
            # Industry benchmarks for Indian hospitals
            'current_ratio': {'good': 2.0, 'acceptable': 1.5, 'poor': 1.0},
            'quick_ratio': {'good': 1.5, 'acceptable': 1.0, 'poor': 0.5},
            'debt_to_equity': {'good': 0.5, 'acceptable': 1.0, 'poor': 2.0},
            'roa': {'good': 10, 'acceptable': 5, 'poor': 2},
            'roe': {'good': 15, 'acceptable': 10, 'poor': 5},
            'profit_margin': {'good': 15, 'acceptable': 10, 'poor': 5},
        }
    
    def calculate_all_ratios(self, balance_sheet: Dict[str, pd.DataFrame], 
                            profit_loss: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        """Calculate all financial ratios"""
        
        ratios = {}
        
        try:
            # Extract values from balance sheet and P&L
            bs_data = self._extract_bs_values(balance_sheet)
            pl_data = self._extract_pl_values(profit_loss)
            
            # Calculate different ratio categories
            ratios['liquidity'] = self._calculate_liquidity_ratios(bs_data)
            ratios['profitability'] = self._calculate_profitability_ratios(bs_data, pl_data)
            ratios['leverage'] = self._calculate_leverage_ratios(bs_data)
            ratios['efficiency'] = self._calculate_efficiency_ratios(bs_data, pl_data)
            
            # Add assessments
            ratios['assessments'] = self._assess_ratios(ratios)
            
            return ratios
            
        except Exception as e:
            print(f"Error calculating ratios: {e}")
            return {}
    
    def _extract_bs_values(self, balance_sheet: Dict[str, pd.DataFrame]) -> Dict[str, float]:
        """Extract key values from balance sheet"""
        values = {}
        
        if not balance_sheet or 'All Items' not in balance_sheet:
            return values
        
        df = balance_sheet['All Items']
        year_cols = [col for col in df.columns if col.startswith('FY')]
        
        if not year_cols:
            return values
        
        latest_year = year_cols[-1]
        
        # Initialize totals
        current_assets = 0
        non_current_assets = 0
        current_liab = 0
        non_current_liab = 0
        equity = 0
        
        # Sum up values from each category
        for category, cat_df in balance_sheet.items():
            if category == 'All Items':
                continue
            
            if latest_year in cat_df.columns:
                total = cat_df[latest_year].sum()
                
                if 'Current Assets' in category:
                    current_assets += total
                elif 'Non-Current Assets' in category or 'Fixed Assets' in category:
                    non_current_assets += total
                elif 'Current Liabilities' in category:
                    current_liab += total
                elif 'Non-Current Liabilities' in category or 'Long-term' in category:
                    non_current_liab += total
                elif 'Equity' in category or 'Capital' in category:
                    equity += total
        
        values['Current Assets'] = current_assets
        values['Non-Current Assets'] = non_current_assets
        values['Total Assets'] = current_assets + non_current_assets
        values['Current Liabilities'] = current_liab
        values['Non-Current Liabilities'] = non_current_liab
        values['Total Liabilities'] = current_liab + non_current_liab
        values['Total Equity'] = equity
        
        return values
    
    def _extract_pl_values(self, profit_loss: Dict[str, pd.DataFrame]) -> Dict[str, float]:
        """Extract key values from P&L"""
        values = {}
        
        if not profit_loss or 'All Items' not in profit_loss:
            return values
        
        df = profit_loss['All Items']
        year_cols = [col for col in df.columns if col.startswith('FY')]
        
        if not year_cols:
            return values
        
        latest_year = year_cols[-1]
        
        # Initialize totals
        revenue = 0
        expenses = 0
        profit_after_tax = 0
        profit_before_tax = 0
        
        # Sum up values from each category
        for category, cat_df in profit_loss.items():
            if category == 'All Items':
                continue
            
            if latest_year in cat_df.columns:
                total = cat_df[latest_year].sum()
                
                if 'Revenue' in category or 'Income' in category:
                    revenue += total
                elif 'Expense' in category or 'Cost' in category:
                    expenses += total
                elif 'Profit After Tax' in category or 'PAT' in category:
                    profit_after_tax += total
                elif 'Profit Before Tax' in category or 'PBT' in category:
                    profit_before_tax += total
        
        values['Total Income'] = revenue
        values['Total Expenses'] = expenses
        values['Revenue from Operations'] = revenue
        values['Profit After Tax'] = profit_after_tax if profit_after_tax > 0 else revenue - expenses
        values['Profit Before Tax'] = profit_before_tax if profit_before_tax > 0 else revenue - expenses
        
        return values
    
    def _calculate_liquidity_ratios(self, bs_data: Dict[str, float]) -> Dict[str, float]:
        """Calculate liquidity ratios"""
        ratios = {}
        
        current_assets = bs_data.get('Current Assets', 0)
        current_liab = bs_data.get('Current Liabilities', 0)
        
        # Current Ratio
        if current_liab > 0:
            ratios['current_ratio'] = current_assets / current_liab
        
        # Quick Ratio (assuming 20% of current assets is inventory)
        quick_assets = current_assets * 0.8
        if current_liab > 0:
            ratios['quick_ratio'] = quick_assets / current_liab
        
        # Working Capital
        ratios['working_capital'] = current_assets - current_liab
        
        # Cash Ratio (assuming 30% of current assets is cash)
        cash = current_assets * 0.3
        if current_liab > 0:
            ratios['cash_ratio'] = cash / current_liab
        
        return ratios
    
    def _calculate_profitability_ratios(self, bs_data: Dict[str, float], 
                                       pl_data: Dict[str, float]) -> Dict[str, float]:
        """Calculate profitability ratios"""
        ratios = {}
        
        total_assets = bs_data.get('Total Assets', 0)
        total_equity = bs_data.get('Total Equity', 0)
        revenue = pl_data.get('Revenue from Operations', pl_data.get('Total Income', 0))
        profit_after_tax = pl_data.get('Profit After Tax', 0)
        profit_before_tax = pl_data.get('Profit Before Tax', 0)
        
        # ROA (Return on Assets)
        if total_assets > 0:
            ratios['roa'] = (profit_after_tax / total_assets) * 100
        
        # ROE (Return on Equity)
        if total_equity > 0:
            ratios['roe'] = (profit_after_tax / total_equity) * 100
        
        # Net Profit Margin
        if revenue > 0:
            ratios['net_profit_margin'] = (profit_after_tax / revenue) * 100
        
        # Operating Profit Margin
        if revenue > 0:
            ratios['operating_margin'] = (profit_before_tax / revenue) * 100
        
        # EBITDA Margin (estimate: add back 5% for depreciation)
        ebitda = profit_before_tax * 1.05
        if revenue > 0:
            ratios['ebitda_margin'] = (ebitda / revenue) * 100
        
        return ratios
    
    def _calculate_leverage_ratios(self, bs_data: Dict[str, float]) -> Dict[str, float]:
        """Calculate leverage ratios"""
        ratios = {}
        
        total_assets = bs_data.get('Total Assets', 0)
        total_equity = bs_data.get('Total Equity', 0)
        total_liab = bs_data.get('Total Liabilities', 0)
        
        # Debt-to-Equity Ratio
        if total_equity > 0:
            ratios['debt_to_equity'] = total_liab / total_equity
        
        # Debt Ratio
        if total_assets > 0:
            ratios['debt_ratio'] = total_liab / total_assets
        
        # Equity Ratio
        if total_assets > 0:
            ratios['equity_ratio'] = total_equity / total_assets
        
        # Debt-to-Assets
        if total_assets > 0:
            ratios['debt_to_assets'] = total_liab / total_assets
        
        return ratios
    
    def _calculate_efficiency_ratios(self, bs_data: Dict[str, float], 
                                     pl_data: Dict[str, float]) -> Dict[str, float]:
        """Calculate efficiency ratios"""
        ratios = {}
        
        total_assets = bs_data.get('Total Assets', 0)
        revenue = pl_data.get('Revenue from Operations', pl_data.get('Total Income', 0))
        
        # Asset Turnover
        if total_assets > 0:
            ratios['asset_turnover'] = revenue / total_assets
        
        return ratios
    
    def _assess_ratios(self, ratios: Dict[str, Dict[str, float]]) -> Dict[str, str]:
        """Assess each ratio as Good/Acceptable/Poor"""
        assessments = {}
        
        # Liquidity
        if 'liquidity' in ratios:
            cr = ratios['liquidity'].get('current_ratio', 0)
            if cr >= self.ratio_benchmarks['current_ratio']['good']:
                assessments['current_ratio'] = 'Good'
            elif cr >= self.ratio_benchmarks['current_ratio']['acceptable']:
                assessments['current_ratio'] = 'Acceptable'
            else:
                assessments['current_ratio'] = 'Poor'
        
        # Profitability
        if 'profitability' in ratios:
            roa = ratios['profitability'].get('roa', 0)
            if roa >= self.ratio_benchmarks['roa']['good']:
                assessments['roa'] = 'Good'
            elif roa >= self.ratio_benchmarks['roa']['acceptable']:
                assessments['roa'] = 'Acceptable'
            else:
                assessments['roa'] = 'Poor'
            
            roe = ratios['profitability'].get('roe', 0)
            if roe >= self.ratio_benchmarks['roe']['good']:
                assessments['roe'] = 'Good'
            elif roe >= self.ratio_benchmarks['roe']['acceptable']:
                assessments['roe'] = 'Acceptable'
            else:
                assessments['roe'] = 'Poor'
        
        # Leverage
        if 'leverage' in ratios:
            de = ratios['leverage'].get('debt_to_equity', 999)
            if de <= self.ratio_benchmarks['debt_to_equity']['good']:
                assessments['debt_to_equity'] = 'Good'
            elif de <= self.ratio_benchmarks['debt_to_equity']['acceptable']:
                assessments['debt_to_equity'] = 'Acceptable'
            else:
                assessments['debt_to_equity'] = 'Poor'
        
        return assessments