"""
动量策略

策略逻辑:
- 利用价格动量持续性进行交易
- 当动量指标显示强势时买入
- 当动量衰减或反转时卖出

适用场景:
- 趋势市场
- 中短期交易

参数说明:
- momentum_period: 动量计算周期
- signal_threshold: 信号触发阈值
- use_macd: 是否使用MACD辅助
"""

from typing import List, Dict
import pandas as pd
import numpy as np
from .base_strategy import BaseStrategy


class MomentumStrategy(BaseStrategy):
    """动量策略"""
    
    def __init__(self, momentum_period: int = 10, signal_threshold: float = 0.03,
                 position_size: float = 0.85, use_volume: bool = True):
        """
        初始化动量策略
        
        Args:
            momentum_period: 动量计算周期
            signal_threshold: 动量阈值（3%）
            position_size: 仓位比例
            use_volume: 是否结合成交量确认
        """
        super().__init__(name="动量策略")
        self.momentum_period = momentum_period
        self.signal_threshold = signal_threshold
        self.position_size = position_size
        self.use_volume = use_volume
        
        self.params = {
            'momentum_period': momentum_period,
            'signal_threshold': signal_threshold,
            'position_size': position_size,
            'use_volume': use_volume
        }
        
        self.momentum_col = f'momentum_{momentum_period}'
        self.entry_momentum = None
        self.trailing_stop_pct = 0.05
        self.highest_since_entry = None
    
    def on_init(self):
        """初始化计算动量指标"""
        if self.momentum_col not in self.data.columns:
            self.data[self.momentum_col] = (
                self.data['close'] / self.data['close'].shift(self.momentum_period) - 1
            )
        
        if self.use_volume and 'volume_ma20' not in self.data.columns:
            self.data['volume_ma20'] = self.data['volume'].rolling(window=20).mean()
            self.data['volume_ratio'] = self.data['volume'] / self.data['volume_ma20']
    
    def generate_signals(self, context: Dict) -> List[Dict]:
        """生成动量交易信号"""
        signals = []
        current_bar = context['current_bar']
        row = context['row']
        history = context['history']
        
        if current_bar < max(self.momentum_period, 20) + 5:
            return signals
        
        close = row['close']
        momentum = row.get(self.momentum_col)
        
        if pd.isna(momentum):
            momentum = close / history['close'].iloc[-self.momentum_period-1] - 1
        
        volume_ratio = row.get('volume_ratio', 1.0)
        if pd.isna(volume_ratio):
            volume_ratio = 1.0
        
        if self.has_position():
            if self.highest_since_entry is None:
                self.highest_since_entry = close
            else:
                self.highest_since_entry = max(self.highest_since_entry, close)
            
            trailing_stop = self.highest_since_entry * (1 - self.trailing_stop_pct)
            if close < trailing_stop:
                signals.append({
                    'action': 'sell_all',
                    'reason': f'移动止损: 价格({close:.2f})跌破止损线({trailing_stop:.2f})'
                })
                self.entry_momentum = None
                self.highest_since_entry = None
                return signals
            
            if momentum < 0:
                if len(history) >= 3:
                    prev_momentum = history[self.momentum_col].iloc[-2] if self.momentum_col in history.columns else None
                    if prev_momentum is not None and prev_momentum >= 0:
                        signals.append({
                            'action': 'sell_all',
                            'reason': f'动量反转: 动量从{prev_momentum*100:.2f}%转为{momentum*100:.2f}%'
                        })
                        self.entry_momentum = None
                        self.highest_since_entry = None
        
        else:
            if momentum > self.signal_threshold:
                volume_confirm = not self.use_volume or volume_ratio > 1.2
                
                if len(history) >= 3:
                    prev_momentum = history[self.momentum_col].iloc[-2] if self.momentum_col in history.columns else None
                    momentum_accelerating = (prev_momentum is None or 
                                            momentum > prev_momentum * 0.8)
                else:
                    momentum_accelerating = True
                
                if volume_confirm and momentum_accelerating:
                    signals.append({
                        'action': 'buy',
                        'position_size': self.position_size,
                        'reason': f'动量买入: 动量={momentum*100:.2f}%, 量比={volume_ratio:.2f}'
                    })
                    self.entry_momentum = momentum
                    self.highest_since_entry = close
        
        return signals


class MACDMomentumStrategy(BaseStrategy):
    """MACD动量策略"""
    
    def __init__(self, fast_period: int = 12, slow_period: int = 26,
                 signal_period: int = 9, position_size: float = 0.85):
        """
        Args:
            fast_period: MACD快线周期
            slow_period: MACD慢线周期
            signal_period: 信号线周期
        """
        super().__init__(name="MACD动量策略")
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.signal_period = signal_period
        self.position_size = position_size
        
        self.params = {
            'fast_period': fast_period,
            'slow_period': slow_period,
            'signal_period': signal_period,
            'position_size': position_size
        }
        
        self.prev_hist = None
    
    def on_init(self):
        """初始化计算MACD"""
        if 'macd_dif' not in self.data.columns:
            ema_fast = self.data['close'].ewm(span=self.fast_period, adjust=False).mean()
            ema_slow = self.data['close'].ewm(span=self.slow_period, adjust=False).mean()
            self.data['macd_dif'] = ema_fast - ema_slow
            self.data['macd_dea'] = self.data['macd_dif'].ewm(
                span=self.signal_period, adjust=False).mean()
            self.data['macd_hist'] = 2 * (self.data['macd_dif'] - self.data['macd_dea'])
    
    def generate_signals(self, context: Dict) -> List[Dict]:
        """生成MACD交易信号"""
        signals = []
        current_bar = context['current_bar']
        row = context['row']
        
        if current_bar < self.slow_period + self.signal_period + 5:
            return signals
        
        dif = row.get('macd_dif', 0)
        dea = row.get('macd_dea', 0)
        hist = row.get('macd_hist', 0)
        
        if pd.isna(hist):
            return signals
        
        if self.prev_hist is not None:
            if self.prev_hist <= 0 and hist > 0:
                if dif > 0:
                    if not self.has_position():
                        signals.append({
                            'action': 'buy',
                            'position_size': self.position_size,
                            'reason': f'MACD金叉(零轴上): DIF={dif:.4f}, DEA={dea:.4f}'
                        })
            
            elif self.prev_hist >= 0 and hist < 0:
                if self.has_position():
                    signals.append({
                        'action': 'sell_all',
                        'reason': f'MACD死叉: DIF={dif:.4f}, DEA={dea:.4f}'
                    })
        
        self.prev_hist = hist
        return signals


class MultiFactorMomentumStrategy(BaseStrategy):
    """多因子动量策略"""
    
    def __init__(self, short_momentum: int = 5, mid_momentum: int = 10,
                 long_momentum: int = 20, position_size: float = 0.85):
        """
        使用多个周期的动量因子综合判断
        """
        super().__init__(name="多因子动量策略")
        self.short_momentum = short_momentum
        self.mid_momentum = mid_momentum
        self.long_momentum = long_momentum
        self.position_size = position_size
        
        self.params = {
            'short_momentum': short_momentum,
            'mid_momentum': mid_momentum,
            'long_momentum': long_momentum,
            'position_size': position_size
        }
    
    def on_init(self):
        """初始化多周期动量"""
        for period in [self.short_momentum, self.mid_momentum, self.long_momentum]:
            col = f'momentum_{period}'
            if col not in self.data.columns:
                self.data[col] = self.data['close'] / self.data['close'].shift(period) - 1
    
    def generate_signals(self, context: Dict) -> List[Dict]:
        """生成多因子动量信号"""
        signals = []
        current_bar = context['current_bar']
        row = context['row']
        
        if current_bar < self.long_momentum + 5:
            return signals
        
        short_mom = row.get(f'momentum_{self.short_momentum}', 0)
        mid_mom = row.get(f'momentum_{self.mid_momentum}', 0)
        long_mom = row.get(f'momentum_{self.long_momentum}', 0)
        
        if any(pd.isna(x) for x in [short_mom, mid_mom, long_mom]):
            return signals
        
        all_positive = short_mom > 0 and mid_mom > 0 and long_mom > 0
        any_negative = short_mom < 0 or mid_mom < 0 or long_mom < 0
        
        momentum_score = (
            0.5 * (1 if short_mom > 0 else 0) +
            0.3 * (1 if mid_mom > 0 else 0) +
            0.2 * (1 if long_mom > 0 else 0)
        )
        
        if not self.has_position():
            if all_positive and short_mom > 0.02:
                signals.append({
                    'action': 'buy',
                    'position_size': self.position_size,
                    'reason': f'多因子动量买入: 短({short_mom*100:.1f}%), 中({mid_mom*100:.1f}%), 长({long_mom*100:.1f}%)'
                })
        else:
            if short_mom < -0.02 and mid_mom < 0:
                signals.append({
                    'action': 'sell_all',
                    'reason': f'多因子动量卖出: 短({short_mom*100:.1f}%), 中({mid_mom*100:.1f}%)'
                })
            elif momentum_score < 0.3:
                signals.append({
                    'action': 'sell',
                    'sell_ratio': 0.5,
                    'reason': f'动量减弱减仓: 动量评分={momentum_score:.2f}'
                })
        
        return signals
