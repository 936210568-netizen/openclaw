"""
策略基类
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional
import pandas as pd


class BaseStrategy(ABC):
    """策略基类"""
    
    def __init__(self, name: str = "BaseStrategy"):
        self.name = name
        self.portfolio = None
        self.data = None
        self.params = {}
    
    def initialize(self, portfolio, data: pd.DataFrame):
        """
        初始化策略
        
        Args:
            portfolio: 投资组合对象
            data: 回测数据
        """
        self.portfolio = portfolio
        self.data = data
        self.on_init()
    
    def on_init(self):
        """策略初始化回调，子类可重写"""
        pass
    
    @abstractmethod
    def generate_signals(self, context: Dict) -> List[Dict]:
        """
        生成交易信号
        
        Args:
            context: 上下文信息，包含:
                - date: 当前日期
                - current_bar: 当前bar索引
                - total_bars: 总bar数
                - row: 当前行数据
                - history: 历史数据
        
        Returns:
            交易信号列表，每个信号是一个字典:
            {
                'action': 'buy' / 'sell' / 'sell_all',
                'symbol': 股票代码,
                'position_size': 仓位比例 (0-1),
                'reason': 交易原因
            }
        """
        pass
    
    def get_params(self) -> Dict:
        """获取策略参数"""
        return self.params
    
    def set_params(self, **kwargs):
        """设置策略参数"""
        self.params.update(kwargs)
    
    def has_position(self, symbol: str = None) -> bool:
        """检查是否持仓"""
        if symbol:
            return symbol in self.portfolio.positions
        return len(self.portfolio.positions) > 0
    
    def get_position_ratio(self) -> float:
        """获取当前仓位比例"""
        if self.portfolio.total_value == 0:
            return 0.0
        return self.portfolio.position_value / self.portfolio.total_value
