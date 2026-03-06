"""
因子策略模块

基于因子的量化交易策略
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Optional
from .base_strategy import BaseStrategy


class FactorStrategy(BaseStrategy):
    """
    单因子策略
    
    基于单个因子进行交易决策
    """
    
    def __init__(self, 
                 factor_name: str,
                 factor_values: pd.Series,
                 direction: int = 1,
                 entry_quantile: float = 0.8,
                 exit_quantile: float = 0.5,
                 position_size: float = 0.9,
                 holding_period: int = 5):
        """
        初始化因子策略
        
        Args:
            factor_name: 因子名称
            factor_values: 因子值序列
            direction: 因子方向 (1: 因子值越大越好, -1: 反向)
            entry_quantile: 入场分位数阈值
            exit_quantile: 出场分位数阈值
            position_size: 仓位比例
            holding_period: 持有期
        """
        super().__init__(name=f"因子策略({factor_name})")
        self.factor_name = factor_name
        self.factor_values = factor_values
        self.direction = direction
        self.entry_quantile = entry_quantile
        self.exit_quantile = exit_quantile
        self.position_size = position_size
        self.holding_period = holding_period
        
        self.params = {
            'factor_name': factor_name,
            'direction': direction,
            'entry_quantile': entry_quantile,
            'exit_quantile': exit_quantile,
            'position_size': position_size,
            'holding_period': holding_period
        }
        
        self.entry_date = None
        self.bars_held = 0
    
    def generate_signals(self, context: Dict) -> List[Dict]:
        """生成因子策略交易信号"""
        signals = []
        date = context['date']
        current_bar = context['current_bar']
        
        if current_bar < 60:
            return signals
        
        if date not in self.factor_values.index:
            return signals
        
        current_factor = self.factor_values.loc[date]
        if pd.isna(current_factor):
            return signals
        
        history = context['history']
        lookback = min(60, len(history))
        
        historical_factors = self.factor_values.loc[history.index[-lookback:]].dropna()
        if len(historical_factors) < 20:
            return signals
        
        if self.direction == -1:
            current_factor = -current_factor
            historical_factors = -historical_factors
        
        entry_threshold = historical_factors.quantile(self.entry_quantile)
        exit_threshold = historical_factors.quantile(self.exit_quantile)
        
        if self.has_position():
            self.bars_held += 1
            
            should_exit = False
            exit_reason = ""
            
            if self.bars_held >= self.holding_period:
                should_exit = True
                exit_reason = f"持有期满 ({self.holding_period} 天)"
            
            elif current_factor < exit_threshold:
                should_exit = True
                exit_reason = f"因子值({current_factor:.4f})低于阈值({exit_threshold:.4f})"
            
            if should_exit:
                signals.append({
                    'action': 'sell_all',
                    'reason': exit_reason
                })
                self.entry_date = None
                self.bars_held = 0
        
        else:
            if current_factor >= entry_threshold:
                signals.append({
                    'action': 'buy',
                    'position_size': self.position_size,
                    'reason': f"因子值({current_factor:.4f})高于阈值({entry_threshold:.4f})"
                })
                self.entry_date = date
                self.bars_held = 0
        
        return signals


class MultiFactorStrategy(BaseStrategy):
    """
    多因子组合策略
    
    综合多个因子进行交易决策
    """
    
    def __init__(self,
                 factors: Dict[str, pd.Series],
                 weights: Dict[str, float],
                 directions: Dict[str, int] = None,
                 entry_threshold: float = 0.7,
                 exit_threshold: float = 0.3,
                 position_size: float = 0.9,
                 holding_period: int = 5,
                 rebalance_freq: int = 5):
        """
        初始化多因子策略
        
        Args:
            factors: 因子字典 {名称: 因子值}
            weights: 因子权重 {名称: 权重}
            directions: 因子方向 {名称: 1或-1}
            entry_threshold: 综合得分入场阈值
            exit_threshold: 综合得分出场阈值
            position_size: 仓位比例
            holding_period: 最大持有期
            rebalance_freq: 再平衡频率（天）
        """
        super().__init__(name="多因子策略")
        self.factors = factors
        self.weights = weights
        self.directions = directions or {name: 1 for name in factors}
        self.entry_threshold = entry_threshold
        self.exit_threshold = exit_threshold
        self.position_size = position_size
        self.holding_period = holding_period
        self.rebalance_freq = rebalance_freq
        
        self.composite_factor = self._calculate_composite_factor()
        
        self.params = {
            'n_factors': len(factors),
            'entry_threshold': entry_threshold,
            'exit_threshold': exit_threshold,
            'position_size': position_size,
            'holding_period': holding_period
        }
        
        self.entry_date = None
        self.bars_held = 0
        self.last_rebalance = 0
    
    def _calculate_composite_factor(self) -> pd.Series:
        """计算复合因子"""
        factor_df = pd.DataFrame(self.factors)
        
        for name in factor_df.columns:
            if self.directions.get(name, 1) == -1:
                factor_df[name] = -factor_df[name]
        
        normalized = (factor_df - factor_df.mean()) / (factor_df.std() + 1e-10)
        
        composite = pd.Series(0, index=factor_df.index)
        for name, weight in self.weights.items():
            if name in normalized.columns:
                composite += normalized[name] * weight
        
        return composite
    
    def generate_signals(self, context: Dict) -> List[Dict]:
        """生成多因子策略交易信号"""
        signals = []
        date = context['date']
        current_bar = context['current_bar']
        
        if current_bar < 60:
            return signals
        
        if date not in self.composite_factor.index:
            return signals
        
        current_score = self.composite_factor.loc[date]
        if pd.isna(current_score):
            return signals
        
        history = context['history']
        lookback = min(60, len(history))
        
        historical_scores = self.composite_factor.loc[history.index[-lookback:]].dropna()
        if len(historical_scores) < 20:
            return signals
        
        percentile = (historical_scores < current_score).mean()
        
        if self.has_position():
            self.bars_held += 1
            
            should_exit = False
            exit_reason = ""
            
            if self.bars_held >= self.holding_period:
                should_exit = True
                exit_reason = f"持有期满 ({self.holding_period} 天)"
            
            elif percentile < self.exit_threshold:
                should_exit = True
                exit_reason = f"综合得分百分位({percentile:.2%})低于阈值({self.exit_threshold:.2%})"
            
            if should_exit:
                signals.append({
                    'action': 'sell_all',
                    'reason': exit_reason
                })
                self.entry_date = None
                self.bars_held = 0
        
        else:
            if percentile >= self.entry_threshold:
                signals.append({
                    'action': 'buy',
                    'position_size': self.position_size,
                    'reason': f"综合得分百分位({percentile:.2%})高于阈值({self.entry_threshold:.2%})"
                })
                self.entry_date = date
                self.bars_held = 0
        
        return signals


class AdaptiveFactorStrategy(BaseStrategy):
    """
    自适应因子策略
    
    根据市场状态自动调整因子权重
    """
    
    def __init__(self,
                 factors: Dict[str, pd.Series],
                 initial_weights: Dict[str, float],
                 adaptation_window: int = 60,
                 position_size: float = 0.9):
        """
        初始化自适应因子策略
        
        Args:
            factors: 因子字典
            initial_weights: 初始权重
            adaptation_window: 自适应窗口
            position_size: 仓位比例
        """
        super().__init__(name="自适应因子策略")
        self.factors = factors
        self.weights = initial_weights.copy()
        self.adaptation_window = adaptation_window
        self.position_size = position_size
        
        self.params = {
            'n_factors': len(factors),
            'adaptation_window': adaptation_window,
            'position_size': position_size
        }
        
        self.last_adaptation = 0
        self.entry_date = None
        self.bars_held = 0
    
    def _adapt_weights(self, context: Dict):
        """根据最近表现自适应调整权重"""
        history = context['history']
        if len(history) < self.adaptation_window:
            return
        
        recent_returns = history['close'].pct_change(5).shift(-5).iloc[-self.adaptation_window:-5]
        
        factor_ics = {}
        for name, factor in self.factors.items():
            recent_factor = factor.loc[history.index[-self.adaptation_window:-5]]
            valid_idx = recent_factor.notna() & recent_returns.notna()
            if valid_idx.sum() >= 20:
                ic = recent_factor[valid_idx].corr(recent_returns[valid_idx])
                if not pd.isna(ic):
                    factor_ics[name] = abs(ic)
        
        if factor_ics:
            total_ic = sum(factor_ics.values())
            if total_ic > 0:
                for name in self.factors:
                    if name in factor_ics:
                        self.weights[name] = factor_ics[name] / total_ic
                    else:
                        self.weights[name] = 0.01
    
    def _calculate_score(self, date, history) -> Optional[float]:
        """计算当前综合得分"""
        scores = []
        weights = []
        
        for name, factor in self.factors.items():
            if date in factor.index:
                value = factor.loc[date]
                if not pd.isna(value):
                    lookback = min(60, len(history))
                    hist_factor = factor.loc[history.index[-lookback:]].dropna()
                    if len(hist_factor) >= 20:
                        percentile = (hist_factor < value).mean()
                        scores.append(percentile)
                        weights.append(self.weights.get(name, 0))
        
        if not scores:
            return None
        
        total_weight = sum(weights)
        if total_weight > 0:
            return sum(s * w for s, w in zip(scores, weights)) / total_weight
        return np.mean(scores)
    
    def generate_signals(self, context: Dict) -> List[Dict]:
        """生成自适应因子策略信号"""
        signals = []
        date = context['date']
        current_bar = context['current_bar']
        
        if current_bar < self.adaptation_window:
            return signals
        
        if current_bar - self.last_adaptation >= 20:
            self._adapt_weights(context)
            self.last_adaptation = current_bar
        
        history = context['history']
        score = self._calculate_score(date, history)
        
        if score is None:
            return signals
        
        if self.has_position():
            self.bars_held += 1
            
            if score < 0.3 or self.bars_held >= 10:
                signals.append({
                    'action': 'sell_all',
                    'reason': f"综合得分({score:.2%})低于阈值或持有期满"
                })
                self.entry_date = None
                self.bars_held = 0
        
        else:
            if score >= 0.7:
                signals.append({
                    'action': 'buy',
                    'position_size': self.position_size,
                    'reason': f"综合得分({score:.2%})高于阈值"
                })
                self.entry_date = date
                self.bars_held = 0
        
        return signals
