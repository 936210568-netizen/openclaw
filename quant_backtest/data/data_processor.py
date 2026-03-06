"""
数据处理模块 - 计算技术指标
"""

import pandas as pd
import numpy as np
from typing import Optional


class DataProcessor:
    """数据处理器，用于计算各种技术指标"""
    
    @staticmethod
    def calculate_ma(df: pd.DataFrame, periods: list = [5, 10, 20, 60], column: str = 'close') -> pd.DataFrame:
        """
        计算移动平均线
        
        Args:
            df: 包含价格数据的DataFrame
            periods: MA周期列表
            column: 用于计算的列名
        """
        result = df.copy()
        for period in periods:
            result[f'ma{period}'] = result[column].rolling(window=period).mean()
        return result
    
    @staticmethod
    def calculate_ema(df: pd.DataFrame, periods: list = [12, 26], column: str = 'close') -> pd.DataFrame:
        """计算指数移动平均线"""
        result = df.copy()
        for period in periods:
            result[f'ema{period}'] = result[column].ewm(span=period, adjust=False).mean()
        return result
    
    @staticmethod
    def calculate_macd(df: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
        """
        计算MACD指标
        
        Args:
            df: 价格数据
            fast: 快线周期
            slow: 慢线周期
            signal: 信号线周期
        """
        result = df.copy()
        ema_fast = result['close'].ewm(span=fast, adjust=False).mean()
        ema_slow = result['close'].ewm(span=slow, adjust=False).mean()
        
        result['macd_dif'] = ema_fast - ema_slow
        result['macd_dea'] = result['macd_dif'].ewm(span=signal, adjust=False).mean()
        result['macd_hist'] = 2 * (result['macd_dif'] - result['macd_dea'])
        return result
    
    @staticmethod
    def calculate_rsi(df: pd.DataFrame, periods: list = [6, 12, 24]) -> pd.DataFrame:
        """计算RSI相对强弱指标"""
        result = df.copy()
        delta = result['close'].diff()
        
        for period in periods:
            gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
            rs = gain / loss
            result[f'rsi{period}'] = 100 - (100 / (1 + rs))
        return result
    
    @staticmethod
    def calculate_bollinger_bands(df: pd.DataFrame, period: int = 20, std_dev: float = 2.0) -> pd.DataFrame:
        """计算布林带"""
        result = df.copy()
        result['bb_middle'] = result['close'].rolling(window=period).mean()
        rolling_std = result['close'].rolling(window=period).std()
        result['bb_upper'] = result['bb_middle'] + (rolling_std * std_dev)
        result['bb_lower'] = result['bb_middle'] - (rolling_std * std_dev)
        result['bb_width'] = (result['bb_upper'] - result['bb_lower']) / result['bb_middle']
        return result
    
    @staticmethod
    def calculate_kdj(df: pd.DataFrame, n: int = 9, m1: int = 3, m2: int = 3) -> pd.DataFrame:
        """计算KDJ指标"""
        result = df.copy()
        low_min = result['low'].rolling(window=n).min()
        high_max = result['high'].rolling(window=n).max()
        
        rsv = (result['close'] - low_min) / (high_max - low_min) * 100
        result['kdj_k'] = rsv.ewm(com=m1-1, adjust=False).mean()
        result['kdj_d'] = result['kdj_k'].ewm(com=m2-1, adjust=False).mean()
        result['kdj_j'] = 3 * result['kdj_k'] - 2 * result['kdj_d']
        return result
    
    @staticmethod
    def calculate_atr(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
        """计算ATR平均真实波幅"""
        result = df.copy()
        high_low = result['high'] - result['low']
        high_close = np.abs(result['high'] - result['close'].shift())
        low_close = np.abs(result['low'] - result['close'].shift())
        
        tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        result['atr'] = tr.rolling(window=period).mean()
        return result
    
    @staticmethod
    def calculate_momentum(df: pd.DataFrame, periods: list = [5, 10, 20]) -> pd.DataFrame:
        """计算动量指标"""
        result = df.copy()
        for period in periods:
            result[f'momentum_{period}'] = result['close'] / result['close'].shift(period) - 1
        return result
    
    @staticmethod
    def calculate_volatility(df: pd.DataFrame, periods: list = [5, 20]) -> pd.DataFrame:
        """计算波动率"""
        result = df.copy()
        returns = result['close'].pct_change()
        for period in periods:
            result[f'volatility_{period}'] = returns.rolling(window=period).std() * np.sqrt(252)
        return result
    
    @staticmethod
    def calculate_returns(df: pd.DataFrame) -> pd.DataFrame:
        """计算收益率"""
        result = df.copy()
        result['returns'] = result['close'].pct_change()
        result['log_returns'] = np.log(result['close'] / result['close'].shift(1))
        return result
    
    @classmethod
    def add_all_indicators(cls, df: pd.DataFrame) -> pd.DataFrame:
        """添加所有常用技术指标"""
        result = df.copy()
        result = cls.calculate_ma(result)
        result = cls.calculate_ema(result)
        result = cls.calculate_macd(result)
        result = cls.calculate_rsi(result)
        result = cls.calculate_bollinger_bands(result)
        result = cls.calculate_kdj(result)
        result = cls.calculate_atr(result)
        result = cls.calculate_momentum(result)
        result = cls.calculate_volatility(result)
        result = cls.calculate_returns(result)
        return result
