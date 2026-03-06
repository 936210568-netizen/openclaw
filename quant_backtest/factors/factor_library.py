"""
因子库模块 - 预定义的因子公式库

包含多类因子：
- 价格因子：动量、反转、波动率等
- 成交量因子：量价关系、换手率等
- 技术因子：MACD、RSI、布林带等
- 统计因子：偏度、峰度、相关性等
"""

import pandas as pd
import numpy as np
from typing import Callable, Dict, List, Optional
from dataclasses import dataclass


@dataclass
class FactorInfo:
    """因子信息"""
    name: str
    category: str
    description: str
    formula: Callable
    params: Dict
    direction: int  # 1: 因子值越大越好, -1: 因子值越小越好


class FactorLibrary:
    """
    因子库
    
    包含各类预定义因子，支持自定义因子注册
    """
    
    def __init__(self):
        self.factors: Dict[str, FactorInfo] = {}
        self._register_builtin_factors()
    
    def _register_builtin_factors(self):
        """注册内置因子"""
        
        # ==================== 动量因子 ====================
        self.register(
            name="momentum_5d",
            category="momentum",
            description="5日动量：过去5日收益率",
            formula=lambda df, **p: df['close'].pct_change(p.get('period', 5)),
            params={'period': 5},
            direction=1
        )
        
        self.register(
            name="momentum_10d",
            category="momentum",
            description="10日动量",
            formula=lambda df, **p: df['close'].pct_change(p.get('period', 10)),
            params={'period': 10},
            direction=1
        )
        
        self.register(
            name="momentum_20d",
            category="momentum",
            description="20日动量",
            formula=lambda df, **p: df['close'].pct_change(p.get('period', 20)),
            params={'period': 20},
            direction=1
        )
        
        self.register(
            name="momentum_60d",
            category="momentum",
            description="60日动量（季度动量）",
            formula=lambda df, **p: df['close'].pct_change(p.get('period', 60)),
            params={'period': 60},
            direction=1
        )
        
        # ==================== 反转因子 ====================
        self.register(
            name="reversal_5d",
            category="reversal",
            description="5日反转：过去5日收益率的负值",
            formula=lambda df, **p: -df['close'].pct_change(p.get('period', 5)),
            params={'period': 5},
            direction=1
        )
        
        self.register(
            name="reversal_20d",
            category="reversal",
            description="20日反转",
            formula=lambda df, **p: -df['close'].pct_change(p.get('period', 20)),
            params={'period': 20},
            direction=1
        )
        
        # ==================== 波动率因子 ====================
        self.register(
            name="volatility_5d",
            category="volatility",
            description="5日波动率",
            formula=lambda df, **p: df['close'].pct_change().rolling(
                p.get('period', 5)).std() * np.sqrt(252),
            params={'period': 5},
            direction=-1
        )
        
        self.register(
            name="volatility_20d",
            category="volatility",
            description="20日波动率",
            formula=lambda df, **p: df['close'].pct_change().rolling(
                p.get('period', 20)).std() * np.sqrt(252),
            params={'period': 20},
            direction=-1
        )
        
        self.register(
            name="volatility_ratio",
            category="volatility",
            description="波动率比率：短期/长期波动率",
            formula=self._calc_volatility_ratio,
            params={'short': 5, 'long': 20},
            direction=-1
        )
        
        # ==================== 成交量因子 ====================
        self.register(
            name="volume_ma_ratio",
            category="volume",
            description="量比：当日成交量/过去N日均量",
            formula=lambda df, **p: df['volume'] / df['volume'].rolling(
                p.get('period', 20)).mean(),
            params={'period': 20},
            direction=1
        )
        
        self.register(
            name="volume_momentum",
            category="volume",
            description="成交量动量",
            formula=lambda df, **p: df['volume'].pct_change(p.get('period', 5)),
            params={'period': 5},
            direction=1
        )
        
        self.register(
            name="price_volume_corr",
            category="volume",
            description="量价相关性",
            formula=lambda df, **p: df['close'].pct_change().rolling(
                p.get('period', 20)).corr(df['volume'].pct_change()),
            params={'period': 20},
            direction=1
        )
        
        self.register(
            name="obv_momentum",
            category="volume",
            description="OBV动量",
            formula=self._calc_obv_momentum,
            params={'period': 10},
            direction=1
        )
        
        # ==================== 均线因子 ====================
        self.register(
            name="ma_cross_5_20",
            category="trend",
            description="均线交叉：MA5/MA20 - 1",
            formula=lambda df, **p: df['close'].rolling(5).mean() / df['close'].rolling(20).mean() - 1,
            params={},
            direction=1
        )
        
        self.register(
            name="ma_cross_10_60",
            category="trend",
            description="均线交叉：MA10/MA60 - 1",
            formula=lambda df, **p: df['close'].rolling(10).mean() / df['close'].rolling(60).mean() - 1,
            params={},
            direction=1
        )
        
        self.register(
            name="price_to_ma20",
            category="trend",
            description="价格相对MA20偏离度",
            formula=lambda df, **p: (df['close'] - df['close'].rolling(20).mean()) / df['close'].rolling(20).mean(),
            params={},
            direction=1
        )
        
        self.register(
            name="ma_slope_20",
            category="trend",
            description="MA20斜率",
            formula=lambda df, **p: df['close'].rolling(20).mean().pct_change(5),
            params={},
            direction=1
        )
        
        # ==================== RSI因子 ====================
        self.register(
            name="rsi_14",
            category="oscillator",
            description="14日RSI",
            formula=self._calc_rsi,
            params={'period': 14},
            direction=0  # 非单调
        )
        
        self.register(
            name="rsi_divergence",
            category="oscillator",
            description="RSI背离：价格创新高但RSI未创新高",
            formula=self._calc_rsi_divergence,
            params={'period': 14, 'lookback': 20},
            direction=-1
        )
        
        # ==================== MACD因子 ====================
        self.register(
            name="macd_hist",
            category="oscillator",
            description="MACD柱状图",
            formula=self._calc_macd_hist,
            params={'fast': 12, 'slow': 26, 'signal': 9},
            direction=1
        )
        
        self.register(
            name="macd_cross",
            category="oscillator",
            description="MACD金叉/死叉信号",
            formula=self._calc_macd_cross,
            params={'fast': 12, 'slow': 26, 'signal': 9},
            direction=1
        )
        
        # ==================== 布林带因子 ====================
        self.register(
            name="bb_position",
            category="oscillator",
            description="布林带位置：(价格-下轨)/(上轨-下轨)",
            formula=self._calc_bb_position,
            params={'period': 20, 'std': 2},
            direction=0
        )
        
        self.register(
            name="bb_width",
            category="volatility",
            description="布林带宽度",
            formula=self._calc_bb_width,
            params={'period': 20, 'std': 2},
            direction=-1
        )
        
        # ==================== 统计因子 ====================
        self.register(
            name="skewness_20d",
            category="statistics",
            description="20日收益率偏度",
            formula=lambda df, **p: df['close'].pct_change().rolling(
                p.get('period', 20)).skew(),
            params={'period': 20},
            direction=-1
        )
        
        self.register(
            name="kurtosis_20d",
            category="statistics",
            description="20日收益率峰度",
            formula=lambda df, **p: df['close'].pct_change().rolling(
                p.get('period', 20)).kurt(),
            params={'period': 20},
            direction=-1
        )
        
        self.register(
            name="max_drawdown_20d",
            category="statistics",
            description="20日最大回撤",
            formula=self._calc_rolling_max_drawdown,
            params={'period': 20},
            direction=-1
        )
        
        # ==================== 高低价因子 ====================
        self.register(
            name="high_low_ratio",
            category="price_pattern",
            description="振幅：(最高-最低)/开盘",
            formula=lambda df, **p: (df['high'] - df['low']) / df['open'],
            params={},
            direction=-1
        )
        
        self.register(
            name="close_to_high",
            category="price_pattern",
            description="收盘价接近最高价程度",
            formula=lambda df, **p: (df['close'] - df['low']) / (df['high'] - df['low'] + 1e-10),
            params={},
            direction=1
        )
        
        self.register(
            name="gap_ratio",
            category="price_pattern",
            description="跳空幅度",
            formula=lambda df, **p: (df['open'] - df['close'].shift(1)) / df['close'].shift(1),
            params={},
            direction=1
        )
        
        self.register(
            name="upper_shadow",
            category="price_pattern",
            description="上影线比率",
            formula=lambda df, **p: (df['high'] - df[['open', 'close']].max(axis=1)) / (df['high'] - df['low'] + 1e-10),
            params={},
            direction=-1
        )
        
        self.register(
            name="lower_shadow",
            category="price_pattern",
            description="下影线比率",
            formula=lambda df, **p: (df[['open', 'close']].min(axis=1) - df['low']) / (df['high'] - df['low'] + 1e-10),
            params={},
            direction=1
        )
        
        # ==================== 复合因子 ====================
        self.register(
            name="smart_money",
            category="composite",
            description="聪明钱因子：大单资金流向代理",
            formula=self._calc_smart_money,
            params={'period': 20},
            direction=1
        )
        
        self.register(
            name="trend_strength",
            category="composite",
            description="趋势强度：综合多周期动量",
            formula=self._calc_trend_strength,
            params={},
            direction=1
        )
        
        self.register(
            name="mean_reversion_signal",
            category="composite",
            description="均值回归信号",
            formula=self._calc_mean_reversion_signal,
            params={'period': 20},
            direction=1
        )
    
    def register(self, name: str, category: str, description: str,
                 formula: Callable, params: Dict, direction: int = 1):
        """注册新因子"""
        self.factors[name] = FactorInfo(
            name=name,
            category=category,
            description=description,
            formula=formula,
            params=params,
            direction=direction
        )
    
    def get_factor(self, name: str) -> Optional[FactorInfo]:
        """获取因子信息"""
        return self.factors.get(name)
    
    def list_factors(self, category: str = None) -> List[str]:
        """列出所有因子"""
        if category:
            return [name for name, info in self.factors.items() 
                    if info.category == category]
        return list(self.factors.keys())
    
    def list_categories(self) -> List[str]:
        """列出所有因子类别"""
        return list(set(info.category for info in self.factors.values()))
    
    def calculate_factor(self, df: pd.DataFrame, name: str, 
                        params: Dict = None) -> pd.Series:
        """
        计算单个因子
        
        Args:
            df: OHLCV数据
            name: 因子名称
            params: 覆盖默认参数
        
        Returns:
            因子值Series
        """
        factor_info = self.factors.get(name)
        if factor_info is None:
            raise ValueError(f"因子 {name} 不存在")
        
        merged_params = {**factor_info.params}
        if params:
            merged_params.update(params)
        
        return factor_info.formula(df, **merged_params)
    
    def calculate_all_factors(self, df: pd.DataFrame, 
                             categories: List[str] = None) -> pd.DataFrame:
        """计算所有因子或指定类别的因子"""
        result = df.copy()
        
        factors_to_calc = self.list_factors(categories[0]) if categories and len(categories) == 1 else self.list_factors()
        
        if categories and len(categories) > 1:
            factors_to_calc = []
            for cat in categories:
                factors_to_calc.extend(self.list_factors(cat))
        
        for name in factors_to_calc:
            try:
                result[f'factor_{name}'] = self.calculate_factor(df, name)
            except Exception as e:
                print(f"计算因子 {name} 失败: {e}")
        
        return result
    
    # ==================== 因子计算辅助函数 ====================
    
    def _calc_volatility_ratio(self, df: pd.DataFrame, **params) -> pd.Series:
        """波动率比率"""
        short = params.get('short', 5)
        long = params.get('long', 20)
        returns = df['close'].pct_change()
        short_vol = returns.rolling(short).std()
        long_vol = returns.rolling(long).std()
        return short_vol / (long_vol + 1e-10)
    
    def _calc_obv_momentum(self, df: pd.DataFrame, **params) -> pd.Series:
        """OBV动量"""
        period = params.get('period', 10)
        direction = np.sign(df['close'].diff())
        obv = (direction * df['volume']).cumsum()
        return obv.pct_change(period)
    
    def _calc_rsi(self, df: pd.DataFrame, **params) -> pd.Series:
        """RSI计算"""
        period = params.get('period', 14)
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / (loss + 1e-10)
        return 100 - (100 / (1 + rs))
    
    def _calc_rsi_divergence(self, df: pd.DataFrame, **params) -> pd.Series:
        """RSI背离"""
        period = params.get('period', 14)
        lookback = params.get('lookback', 20)
        
        rsi = self._calc_rsi(df, period=period)
        price_high = df['close'].rolling(lookback).max()
        rsi_high = rsi.rolling(lookback).max()
        
        price_new_high = df['close'] >= price_high
        rsi_not_high = rsi < rsi_high * 0.95
        
        return (price_new_high & rsi_not_high).astype(float)
    
    def _calc_macd_hist(self, df: pd.DataFrame, **params) -> pd.Series:
        """MACD柱状图"""
        fast = params.get('fast', 12)
        slow = params.get('slow', 26)
        signal = params.get('signal', 9)
        
        ema_fast = df['close'].ewm(span=fast, adjust=False).mean()
        ema_slow = df['close'].ewm(span=slow, adjust=False).mean()
        macd = ema_fast - ema_slow
        signal_line = macd.ewm(span=signal, adjust=False).mean()
        
        return 2 * (macd - signal_line)
    
    def _calc_macd_cross(self, df: pd.DataFrame, **params) -> pd.Series:
        """MACD金叉死叉"""
        hist = self._calc_macd_hist(df, **params)
        return np.sign(hist) - np.sign(hist.shift(1))
    
    def _calc_bb_position(self, df: pd.DataFrame, **params) -> pd.Series:
        """布林带位置"""
        period = params.get('period', 20)
        std_mult = params.get('std', 2)
        
        ma = df['close'].rolling(period).mean()
        std = df['close'].rolling(period).std()
        upper = ma + std_mult * std
        lower = ma - std_mult * std
        
        return (df['close'] - lower) / (upper - lower + 1e-10)
    
    def _calc_bb_width(self, df: pd.DataFrame, **params) -> pd.Series:
        """布林带宽度"""
        period = params.get('period', 20)
        std_mult = params.get('std', 2)
        
        ma = df['close'].rolling(period).mean()
        std = df['close'].rolling(period).std()
        
        return (4 * std_mult * std) / (ma + 1e-10)
    
    def _calc_rolling_max_drawdown(self, df: pd.DataFrame, **params) -> pd.Series:
        """滚动最大回撤"""
        period = params.get('period', 20)
        
        def max_dd(x):
            cummax = x.expanding().max()
            dd = (x - cummax) / cummax
            return dd.min()
        
        return df['close'].rolling(period).apply(max_dd, raw=False)
    
    def _calc_smart_money(self, df: pd.DataFrame, **params) -> pd.Series:
        """聪明钱因子"""
        period = params.get('period', 20)
        
        intraday_return = (df['close'] - df['open']) / df['open']
        volume_weighted = intraday_return * df['volume']
        
        return volume_weighted.rolling(period).sum() / df['volume'].rolling(period).sum()
    
    def _calc_trend_strength(self, df: pd.DataFrame, **params) -> pd.Series:
        """趋势强度"""
        mom_5 = df['close'].pct_change(5)
        mom_10 = df['close'].pct_change(10)
        mom_20 = df['close'].pct_change(20)
        
        strength = (
            0.5 * np.sign(mom_5) * np.abs(mom_5) ** 0.5 +
            0.3 * np.sign(mom_10) * np.abs(mom_10) ** 0.5 +
            0.2 * np.sign(mom_20) * np.abs(mom_20) ** 0.5
        )
        return strength
    
    def _calc_mean_reversion_signal(self, df: pd.DataFrame, **params) -> pd.Series:
        """均值回归信号"""
        period = params.get('period', 20)
        
        ma = df['close'].rolling(period).mean()
        std = df['close'].rolling(period).std()
        z_score = (df['close'] - ma) / (std + 1e-10)
        
        return -z_score
