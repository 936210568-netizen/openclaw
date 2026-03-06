"""
绩效分析模块
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class PerformanceMetrics:
    """绩效指标"""
    total_return: float
    annual_return: float
    sharpe_ratio: float
    max_drawdown: float
    max_drawdown_duration: int
    win_rate: float
    profit_factor: float
    avg_trade_return: float
    total_trades: int
    winning_trades: int
    losing_trades: int
    avg_holding_days: float
    volatility: float
    calmar_ratio: float
    sortino_ratio: float


class PerformanceAnalyzer:
    """绩效分析器"""
    
    def __init__(self, risk_free_rate: float = 0.03):
        """
        初始化绩效分析器
        
        Args:
            risk_free_rate: 无风险利率，默认3%
        """
        self.risk_free_rate = risk_free_rate
    
    def analyze(self, equity_df: pd.DataFrame, trades_df: pd.DataFrame, 
                benchmark_df: pd.DataFrame = None) -> PerformanceMetrics:
        """
        分析回测绩效
        
        Args:
            equity_df: 权益曲线DataFrame
            trades_df: 交易记录DataFrame
            benchmark_df: 基准数据DataFrame
        """
        if equity_df.empty:
            return self._empty_metrics()
        
        total_return = self._calculate_total_return(equity_df)
        annual_return = self._calculate_annual_return(equity_df)
        volatility = self._calculate_volatility(equity_df)
        sharpe = self._calculate_sharpe_ratio(equity_df)
        max_dd, max_dd_duration = self._calculate_max_drawdown(equity_df)
        calmar = self._calculate_calmar_ratio(annual_return, max_dd)
        sortino = self._calculate_sortino_ratio(equity_df)
        
        trade_stats = self._analyze_trades(trades_df)
        
        return PerformanceMetrics(
            total_return=total_return,
            annual_return=annual_return,
            sharpe_ratio=sharpe,
            max_drawdown=max_dd,
            max_drawdown_duration=max_dd_duration,
            win_rate=trade_stats['win_rate'],
            profit_factor=trade_stats['profit_factor'],
            avg_trade_return=trade_stats['avg_trade_return'],
            total_trades=trade_stats['total_trades'],
            winning_trades=trade_stats['winning_trades'],
            losing_trades=trade_stats['losing_trades'],
            avg_holding_days=trade_stats['avg_holding_days'],
            volatility=volatility,
            calmar_ratio=calmar,
            sortino_ratio=sortino
        )
    
    def _calculate_total_return(self, equity_df: pd.DataFrame) -> float:
        """计算总收益率"""
        if 'total_value' not in equity_df.columns:
            return 0.0
        initial = equity_df['total_value'].iloc[0]
        final = equity_df['total_value'].iloc[-1]
        return (final - initial) / initial
    
    def _calculate_annual_return(self, equity_df: pd.DataFrame) -> float:
        """计算年化收益率"""
        if len(equity_df) < 2:
            return 0.0
        
        total_return = self._calculate_total_return(equity_df)
        days = (equity_df.index[-1] - equity_df.index[0]).days
        if days <= 0:
            return 0.0
        
        years = days / 365.0
        if years <= 0:
            return 0.0
        
        return (1 + total_return) ** (1 / years) - 1
    
    def _calculate_volatility(self, equity_df: pd.DataFrame) -> float:
        """计算年化波动率"""
        if 'total_value' not in equity_df.columns or len(equity_df) < 2:
            return 0.0
        
        returns = equity_df['total_value'].pct_change().dropna()
        return returns.std() * np.sqrt(252)
    
    def _calculate_sharpe_ratio(self, equity_df: pd.DataFrame) -> float:
        """计算夏普比率"""
        if 'total_value' not in equity_df.columns or len(equity_df) < 2:
            return 0.0
        
        returns = equity_df['total_value'].pct_change().dropna()
        if returns.std() == 0:
            return 0.0
        
        excess_returns = returns.mean() * 252 - self.risk_free_rate
        volatility = returns.std() * np.sqrt(252)
        
        return excess_returns / volatility if volatility > 0 else 0.0
    
    def _calculate_max_drawdown(self, equity_df: pd.DataFrame) -> tuple:
        """计算最大回撤和持续天数"""
        if 'total_value' not in equity_df.columns or len(equity_df) < 2:
            return 0.0, 0
        
        equity = equity_df['total_value']
        running_max = equity.expanding().max()
        drawdown = (equity - running_max) / running_max
        
        max_dd = abs(drawdown.min())
        
        dd_duration = 0
        current_duration = 0
        for i in range(1, len(equity)):
            if equity.iloc[i] < running_max.iloc[i]:
                current_duration += 1
                dd_duration = max(dd_duration, current_duration)
            else:
                current_duration = 0
        
        return max_dd, dd_duration
    
    def _calculate_calmar_ratio(self, annual_return: float, max_drawdown: float) -> float:
        """计算卡玛比率"""
        if max_drawdown == 0:
            return 0.0
        return annual_return / max_drawdown
    
    def _calculate_sortino_ratio(self, equity_df: pd.DataFrame) -> float:
        """计算索提诺比率"""
        if 'total_value' not in equity_df.columns or len(equity_df) < 2:
            return 0.0
        
        returns = equity_df['total_value'].pct_change().dropna()
        negative_returns = returns[returns < 0]
        
        if len(negative_returns) == 0 or negative_returns.std() == 0:
            return 0.0
        
        excess_return = returns.mean() * 252 - self.risk_free_rate
        downside_std = negative_returns.std() * np.sqrt(252)
        
        return excess_return / downside_std if downside_std > 0 else 0.0
    
    def _analyze_trades(self, trades_df: pd.DataFrame) -> Dict:
        """分析交易统计"""
        if trades_df.empty:
            return {
                'win_rate': 0.0,
                'profit_factor': 0.0,
                'avg_trade_return': 0.0,
                'total_trades': 0,
                'winning_trades': 0,
                'losing_trades': 0,
                'avg_holding_days': 0.0
            }
        
        buy_trades = trades_df[trades_df['direction'] == 'buy'].copy()
        sell_trades = trades_df[trades_df['direction'] == 'sell'].copy()
        
        if len(buy_trades) == 0 or len(sell_trades) == 0:
            return {
                'win_rate': 0.0,
                'profit_factor': 0.0,
                'avg_trade_return': 0.0,
                'total_trades': len(trades_df) // 2,
                'winning_trades': 0,
                'losing_trades': 0,
                'avg_holding_days': 0.0
            }
        
        round_trips = []
        buy_stack = []
        
        for _, trade in trades_df.iterrows():
            if trade['direction'] == 'buy':
                buy_stack.append(trade)
            elif trade['direction'] == 'sell' and buy_stack:
                buy_trade = buy_stack.pop(0)
                pnl = (trade['price'] - buy_trade['price']) * trade['shares'] - trade['commission'] - buy_trade['commission']
                holding_days = (trade['date'] - buy_trade['date']).days
                round_trips.append({
                    'pnl': pnl,
                    'return_pct': (trade['price'] - buy_trade['price']) / buy_trade['price'],
                    'holding_days': max(holding_days, 1)
                })
        
        if not round_trips:
            return {
                'win_rate': 0.0,
                'profit_factor': 0.0,
                'avg_trade_return': 0.0,
                'total_trades': len(trades_df) // 2,
                'winning_trades': 0,
                'losing_trades': 0,
                'avg_holding_days': 0.0
            }
        
        wins = [t for t in round_trips if t['pnl'] > 0]
        losses = [t for t in round_trips if t['pnl'] <= 0]
        
        total_wins = sum(t['pnl'] for t in wins) if wins else 0
        total_losses = abs(sum(t['pnl'] for t in losses)) if losses else 0
        
        win_rate = len(wins) / len(round_trips) if round_trips else 0
        profit_factor = total_wins / total_losses if total_losses > 0 else float('inf') if total_wins > 0 else 0
        avg_return = np.mean([t['return_pct'] for t in round_trips]) if round_trips else 0
        avg_holding = np.mean([t['holding_days'] for t in round_trips]) if round_trips else 0
        
        return {
            'win_rate': win_rate,
            'profit_factor': profit_factor,
            'avg_trade_return': avg_return,
            'total_trades': len(round_trips),
            'winning_trades': len(wins),
            'losing_trades': len(losses),
            'avg_holding_days': avg_holding
        }
    
    def _empty_metrics(self) -> PerformanceMetrics:
        """返回空的绩效指标"""
        return PerformanceMetrics(
            total_return=0.0,
            annual_return=0.0,
            sharpe_ratio=0.0,
            max_drawdown=0.0,
            max_drawdown_duration=0,
            win_rate=0.0,
            profit_factor=0.0,
            avg_trade_return=0.0,
            total_trades=0,
            winning_trades=0,
            losing_trades=0,
            avg_holding_days=0.0,
            volatility=0.0,
            calmar_ratio=0.0,
            sortino_ratio=0.0
        )
    
    def get_drawdown_series(self, equity_df: pd.DataFrame) -> pd.Series:
        """获取回撤序列"""
        if 'total_value' not in equity_df.columns:
            return pd.Series()
        
        equity = equity_df['total_value']
        running_max = equity.expanding().max()
        drawdown = (equity - running_max) / running_max
        return drawdown
    
    def get_monthly_returns(self, equity_df: pd.DataFrame) -> pd.DataFrame:
        """获取月度收益表"""
        if 'total_value' not in equity_df.columns or len(equity_df) < 2:
            return pd.DataFrame()
        
        equity = equity_df['total_value'].copy()
        equity.index = pd.to_datetime(equity.index)
        
        monthly = equity.resample('ME').last()
        monthly_returns = monthly.pct_change().dropna()
        
        monthly_df = monthly_returns.to_frame('return')
        monthly_df['year'] = monthly_df.index.year
        monthly_df['month'] = monthly_df.index.month
        
        pivot = monthly_df.pivot(index='year', columns='month', values='return')
        pivot.columns = ['1月', '2月', '3月', '4月', '5月', '6月', 
                        '7月', '8月', '9月', '10月', '11月', '12月']
        
        return pivot
