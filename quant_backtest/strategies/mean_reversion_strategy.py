"""
均值回归策略

策略逻辑:
- 当价格偏离均值过多时，预期价格会回归均值
- 使用布林带判断超买超卖
- 价格触及下轨时买入（超卖）
- 价格触及上轨时卖出（超买）

适用场景:
- 震荡市场
- 短期交易

参数说明:
- period: 布林带计算周期，默认20日
- std_dev: 标准差倍数，默认2.0
- position_size: 仓位比例
- use_rsi: 是否结合RSI确认信号
"""

from typing import List, Dict
import pandas as pd
import numpy as np
from .base_strategy import BaseStrategy


class MeanReversionStrategy(BaseStrategy):
    """均值回归策略（基于布林带）"""
    
    def __init__(self, period: int = 20, std_dev: float = 2.0, 
                 position_size: float = 0.8, use_rsi: bool = True,
                 rsi_oversold: float = 30, rsi_overbought: float = 70):
        """
        初始化均值回归策略
        
        Args:
            period: 布林带周期
            std_dev: 标准差倍数
            position_size: 仓位比例
            use_rsi: 是否使用RSI辅助判断
            rsi_oversold: RSI超卖阈值
            rsi_overbought: RSI超买阈值
        """
        super().__init__(name="均值回归策略")
        self.period = period
        self.std_dev = std_dev
        self.position_size = position_size
        self.use_rsi = use_rsi
        self.rsi_oversold = rsi_oversold
        self.rsi_overbought = rsi_overbought
        
        self.params = {
            'period': period,
            'std_dev': std_dev,
            'position_size': position_size,
            'use_rsi': use_rsi,
            'rsi_oversold': rsi_oversold,
            'rsi_overbought': rsi_overbought
        }
        
        self.entry_price = None
        self.stop_loss_pct = 0.05
        self.take_profit_pct = 0.08
    
    def on_init(self):
        """初始化计算布林带"""
        if 'bb_middle' not in self.data.columns:
            self.data['bb_middle'] = self.data['close'].rolling(
                window=self.period).mean()
            rolling_std = self.data['close'].rolling(window=self.period).std()
            self.data['bb_upper'] = self.data['bb_middle'] + rolling_std * self.std_dev
            self.data['bb_lower'] = self.data['bb_middle'] - rolling_std * self.std_dev
        
        if self.use_rsi and 'rsi14' not in self.data.columns:
            delta = self.data['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            self.data['rsi14'] = 100 - (100 / (1 + rs))
    
    def generate_signals(self, context: Dict) -> List[Dict]:
        """生成均值回归交易信号"""
        signals = []
        current_bar = context['current_bar']
        row = context['row']
        
        if current_bar < self.period + 5:
            return signals
        
        close = row['close']
        bb_upper = row.get('bb_upper')
        bb_lower = row.get('bb_lower')
        bb_middle = row.get('bb_middle')
        
        if pd.isna(bb_upper) or pd.isna(bb_lower):
            history = context['history']
            bb_middle = history['close'].iloc[-self.period:].mean()
            bb_std = history['close'].iloc[-self.period:].std()
            bb_upper = bb_middle + bb_std * self.std_dev
            bb_lower = bb_middle - bb_std * self.std_dev
        
        rsi = row.get('rsi14', 50)
        if pd.isna(rsi):
            rsi = 50
        
        if self.has_position():
            if self.entry_price is not None:
                pnl_pct = (close - self.entry_price) / self.entry_price
                
                if pnl_pct <= -self.stop_loss_pct:
                    signals.append({
                        'action': 'sell_all',
                        'reason': f'止损: 亏损{pnl_pct*100:.2f}%'
                    })
                    self.entry_price = None
                    return signals
                
                if pnl_pct >= self.take_profit_pct:
                    signals.append({
                        'action': 'sell_all',
                        'reason': f'止盈: 盈利{pnl_pct*100:.2f}%'
                    })
                    self.entry_price = None
                    return signals
            
            if close >= bb_upper:
                rsi_confirm = not self.use_rsi or rsi >= self.rsi_overbought
                if rsi_confirm:
                    signals.append({
                        'action': 'sell_all',
                        'reason': f'超买卖出: 价格({close:.2f})触及上轨({bb_upper:.2f}), RSI={rsi:.1f}'
                    })
                    self.entry_price = None
            
            elif close >= bb_middle:
                history = context['history']
                if len(history) >= 3:
                    prev_close = history['close'].iloc[-2]
                    if prev_close < bb_middle and close >= bb_middle:
                        signals.append({
                            'action': 'sell',
                            'sell_ratio': 0.5,
                            'reason': f'回归均值: 价格回到中轨({bb_middle:.2f}), 减仓50%'
                        })
        
        else:
            if close <= bb_lower:
                rsi_confirm = not self.use_rsi or rsi <= self.rsi_oversold
                if rsi_confirm:
                    signals.append({
                        'action': 'buy',
                        'position_size': self.position_size,
                        'reason': f'超卖买入: 价格({close:.2f})触及下轨({bb_lower:.2f}), RSI={rsi:.1f}'
                    })
                    self.entry_price = close
        
        return signals


class MeanReversionRSIStrategy(BaseStrategy):
    """纯RSI均值回归策略"""
    
    def __init__(self, rsi_period: int = 14, oversold: float = 25, 
                 overbought: float = 75, position_size: float = 0.8):
        """
        Args:
            rsi_period: RSI计算周期
            oversold: 超卖阈值
            overbought: 超买阈值
        """
        super().__init__(name="RSI均值回归策略")
        self.rsi_period = rsi_period
        self.oversold = oversold
        self.overbought = overbought
        self.position_size = position_size
        
        self.params = {
            'rsi_period': rsi_period,
            'oversold': oversold,
            'overbought': overbought,
            'position_size': position_size
        }
        
        self.prev_rsi = None
    
    def on_init(self):
        rsi_col = f'rsi{self.rsi_period}'
        if rsi_col not in self.data.columns:
            delta = self.data['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=self.rsi_period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=self.rsi_period).mean()
            rs = gain / loss
            self.data[rsi_col] = 100 - (100 / (1 + rs))
    
    def generate_signals(self, context: Dict) -> List[Dict]:
        """生成RSI交易信号"""
        signals = []
        current_bar = context['current_bar']
        row = context['row']
        
        if current_bar < self.rsi_period + 5:
            return signals
        
        rsi_col = f'rsi{self.rsi_period}'
        rsi = row.get(rsi_col)
        
        if pd.isna(rsi):
            return signals
        
        if self.prev_rsi is not None:
            if self.prev_rsi < self.oversold and rsi >= self.oversold:
                if not self.has_position():
                    signals.append({
                        'action': 'buy',
                        'position_size': self.position_size,
                        'reason': f'RSI超卖反弹: RSI从{self.prev_rsi:.1f}上穿{self.oversold}'
                    })
            
            elif self.prev_rsi > self.overbought and rsi <= self.overbought:
                if self.has_position():
                    signals.append({
                        'action': 'sell_all',
                        'reason': f'RSI超买回落: RSI从{self.prev_rsi:.1f}下穿{self.overbought}'
                    })
        
        self.prev_rsi = rsi
        return signals
