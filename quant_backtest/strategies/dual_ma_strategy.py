"""
双均线策略

策略逻辑:
- 短期均线上穿长期均线时买入（金叉）
- 短期均线下穿长期均线时卖出（死叉）

适用场景:
- 趋势明显的市场
- 中长期持仓

参数说明:
- short_period: 短期均线周期，默认5日
- long_period: 长期均线周期，默认20日
- position_size: 仓位比例，默认0.9（90%仓位）
"""

from typing import List, Dict
import pandas as pd
import numpy as np
from .base_strategy import BaseStrategy


class DualMAStrategy(BaseStrategy):
    """双均线交叉策略"""
    
    def __init__(self, short_period: int = 5, long_period: int = 20, 
                 position_size: float = 0.9):
        """
        初始化双均线策略
        
        Args:
            short_period: 短期均线周期
            long_period: 长期均线周期
            position_size: 仓位比例
        """
        super().__init__(name="双均线策略")
        self.short_period = short_period
        self.long_period = long_period
        self.position_size = position_size
        
        self.params = {
            'short_period': short_period,
            'long_period': long_period,
            'position_size': position_size
        }
        
        self.short_ma_col = f'ma{short_period}'
        self.long_ma_col = f'ma{long_period}'
        
        self.prev_short_ma = None
        self.prev_long_ma = None
    
    def on_init(self):
        """初始化时计算均线"""
        if self.short_ma_col not in self.data.columns:
            self.data[self.short_ma_col] = self.data['close'].rolling(
                window=self.short_period).mean()
        
        if self.long_ma_col not in self.data.columns:
            self.data[self.long_ma_col] = self.data['close'].rolling(
                window=self.long_period).mean()
    
    def generate_signals(self, context: Dict) -> List[Dict]:
        """生成双均线交易信号"""
        signals = []
        current_bar = context['current_bar']
        row = context['row']
        
        if current_bar < self.long_period:
            return signals
        
        short_ma = row.get(self.short_ma_col)
        long_ma = row.get(self.long_ma_col)
        
        if pd.isna(short_ma) or pd.isna(long_ma):
            history = context['history']
            short_ma = history['close'].iloc[-self.short_period:].mean()
            long_ma = history['close'].iloc[-self.long_period:].mean()
        
        if self.prev_short_ma is not None and self.prev_long_ma is not None:
            prev_diff = self.prev_short_ma - self.prev_long_ma
            curr_diff = short_ma - long_ma
            
            if prev_diff <= 0 and curr_diff > 0:
                if not self.has_position():
                    signals.append({
                        'action': 'buy',
                        'position_size': self.position_size,
                        'reason': f'金叉: MA{self.short_period}({short_ma:.2f})上穿MA{self.long_period}({long_ma:.2f})'
                    })
            
            elif prev_diff >= 0 and curr_diff < 0:
                if self.has_position():
                    signals.append({
                        'action': 'sell_all',
                        'reason': f'死叉: MA{self.short_period}({short_ma:.2f})下穿MA{self.long_period}({long_ma:.2f})'
                    })
        
        self.prev_short_ma = short_ma
        self.prev_long_ma = long_ma
        
        return signals


class DualMAStrategyWithFilter(DualMAStrategy):
    """带趋势过滤的双均线策略"""
    
    def __init__(self, short_period: int = 5, long_period: int = 20,
                 trend_period: int = 60, position_size: float = 0.9):
        """
        Args:
            trend_period: 趋势判断均线周期
        """
        super().__init__(short_period, long_period, position_size)
        self.name = "双均线策略(趋势过滤)"
        self.trend_period = trend_period
        self.trend_ma_col = f'ma{trend_period}'
        self.params['trend_period'] = trend_period
    
    def on_init(self):
        super().on_init()
        if self.trend_ma_col not in self.data.columns:
            self.data[self.trend_ma_col] = self.data['close'].rolling(
                window=self.trend_period).mean()
    
    def generate_signals(self, context: Dict) -> List[Dict]:
        """带趋势过滤的信号生成"""
        row = context['row']
        current_bar = context['current_bar']
        
        if current_bar < self.trend_period:
            return []
        
        trend_ma = row.get(self.trend_ma_col)
        close = row['close']
        
        if pd.isna(trend_ma):
            history = context['history']
            trend_ma = history['close'].iloc[-self.trend_period:].mean()
        
        if close < trend_ma:
            if self.has_position():
                return [{
                    'action': 'sell_all',
                    'reason': f'趋势向下: 价格({close:.2f}) < MA{self.trend_period}({trend_ma:.2f})'
                }]
            return []
        
        return super().generate_signals(context)
