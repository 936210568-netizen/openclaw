"""
投资组合管理模块
"""

import pandas as pd
import numpy as np
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from datetime import datetime


@dataclass
class Trade:
    """交易记录"""
    date: datetime
    symbol: str
    direction: str
    price: float
    shares: int
    amount: float
    commission: float
    slippage: float
    reason: str = ""


@dataclass
class Position:
    """持仓"""
    symbol: str
    shares: int
    avg_cost: float
    current_price: float = 0.0
    
    @property
    def market_value(self) -> float:
        return self.shares * self.current_price
    
    @property
    def profit(self) -> float:
        return (self.current_price - self.avg_cost) * self.shares
    
    @property
    def profit_pct(self) -> float:
        if self.avg_cost == 0:
            return 0.0
        return (self.current_price - self.avg_cost) / self.avg_cost


class Portfolio:
    """
    投资组合类，管理资金和持仓
    
    适合10万资金量级的小资金账户
    """
    
    def __init__(self, 
                 initial_capital: float = 100000.0,
                 commission_rate: float = 0.0003,
                 min_commission: float = 5.0,
                 slippage: float = 0.001,
                 stamp_duty: float = 0.001):
        """
        初始化投资组合
        
        Args:
            initial_capital: 初始资金，默认10万
            commission_rate: 佣金率，默认万三
            min_commission: 最低佣金，默认5元
            slippage: 滑点，默认0.1%
            stamp_duty: 印花税（卖出时），默认千一
        """
        self.initial_capital = initial_capital
        self.cash = initial_capital
        self.commission_rate = commission_rate
        self.min_commission = min_commission
        self.slippage = slippage
        self.stamp_duty = stamp_duty
        
        self.positions: Dict[str, Position] = {}
        self.trades: List[Trade] = []
        self.equity_curve: List[Dict] = []
        self.current_date: Optional[datetime] = None
    
    @property
    def total_value(self) -> float:
        """总资产"""
        position_value = sum(pos.market_value for pos in self.positions.values())
        return self.cash + position_value
    
    @property
    def position_value(self) -> float:
        """持仓市值"""
        return sum(pos.market_value for pos in self.positions.values())
    
    def update_prices(self, prices: Dict[str, float]):
        """更新持仓的当前价格"""
        for symbol, price in prices.items():
            if symbol in self.positions:
                self.positions[symbol].current_price = price
    
    def calculate_commission(self, amount: float) -> float:
        """计算佣金"""
        commission = amount * self.commission_rate
        return max(commission, self.min_commission)
    
    def calculate_slippage(self, price: float, direction: str) -> float:
        """计算滑点影响后的价格"""
        if direction == 'buy':
            return price * (1 + self.slippage)
        else:
            return price * (1 - self.slippage)
    
    def can_buy(self, price: float, shares: int) -> bool:
        """检查是否有足够资金买入"""
        exec_price = self.calculate_slippage(price, 'buy')
        amount = exec_price * shares
        commission = self.calculate_commission(amount)
        return self.cash >= (amount + commission)
    
    def buy(self, symbol: str, price: float, shares: int, date: datetime, reason: str = "") -> Optional[Trade]:
        """
        买入股票
        
        Args:
            symbol: 股票代码
            price: 买入价格
            shares: 买入股数（必须为100的整数倍）
            date: 交易日期
            reason: 买入原因
        """
        shares = (shares // 100) * 100
        if shares <= 0:
            return None
        
        exec_price = self.calculate_slippage(price, 'buy')
        amount = exec_price * shares
        commission = self.calculate_commission(amount)
        slippage_cost = (exec_price - price) * shares
        
        total_cost = amount + commission
        
        if self.cash < total_cost:
            max_shares = int(self.cash / (exec_price * 1.01)) // 100 * 100
            if max_shares <= 0:
                return None
            shares = max_shares
            amount = exec_price * shares
            commission = self.calculate_commission(amount)
            slippage_cost = (exec_price - price) * shares
            total_cost = amount + commission
        
        self.cash -= total_cost
        
        if symbol in self.positions:
            pos = self.positions[symbol]
            total_shares = pos.shares + shares
            pos.avg_cost = (pos.avg_cost * pos.shares + exec_price * shares) / total_shares
            pos.shares = total_shares
            pos.current_price = price
        else:
            self.positions[symbol] = Position(
                symbol=symbol,
                shares=shares,
                avg_cost=exec_price,
                current_price=price
            )
        
        trade = Trade(
            date=date,
            symbol=symbol,
            direction='buy',
            price=exec_price,
            shares=shares,
            amount=amount,
            commission=commission,
            slippage=slippage_cost,
            reason=reason
        )
        self.trades.append(trade)
        return trade
    
    def sell(self, symbol: str, price: float, shares: int, date: datetime, reason: str = "") -> Optional[Trade]:
        """
        卖出股票
        
        Args:
            symbol: 股票代码
            price: 卖出价格
            shares: 卖出股数
            date: 交易日期
            reason: 卖出原因
        """
        if symbol not in self.positions:
            return None
        
        pos = self.positions[symbol]
        shares = min(shares, pos.shares)
        shares = (shares // 100) * 100
        
        if shares <= 0:
            return None
        
        exec_price = self.calculate_slippage(price, 'sell')
        amount = exec_price * shares
        commission = self.calculate_commission(amount)
        stamp = amount * self.stamp_duty
        slippage_cost = (price - exec_price) * shares
        
        net_amount = amount - commission - stamp
        self.cash += net_amount
        
        pos.shares -= shares
        if pos.shares <= 0:
            del self.positions[symbol]
        
        trade = Trade(
            date=date,
            symbol=symbol,
            direction='sell',
            price=exec_price,
            shares=shares,
            amount=amount,
            commission=commission + stamp,
            slippage=slippage_cost,
            reason=reason
        )
        self.trades.append(trade)
        return trade
    
    def sell_all(self, symbol: str, price: float, date: datetime, reason: str = "") -> Optional[Trade]:
        """清仓某只股票"""
        if symbol not in self.positions:
            return None
        return self.sell(symbol, price, self.positions[symbol].shares, date, reason)
    
    def record_equity(self, date: datetime):
        """记录当日权益"""
        self.current_date = date
        self.equity_curve.append({
            'date': date,
            'cash': self.cash,
            'position_value': self.position_value,
            'total_value': self.total_value,
            'positions': len(self.positions)
        })
    
    def get_equity_df(self) -> pd.DataFrame:
        """获取权益曲线DataFrame"""
        df = pd.DataFrame(self.equity_curve)
        if not df.empty:
            df.set_index('date', inplace=True)
        return df
    
    def get_trades_df(self) -> pd.DataFrame:
        """获取交易记录DataFrame"""
        if not self.trades:
            return pd.DataFrame()
        
        trades_data = []
        for t in self.trades:
            trades_data.append({
                'date': t.date,
                'symbol': t.symbol,
                'direction': t.direction,
                'price': t.price,
                'shares': t.shares,
                'amount': t.amount,
                'commission': t.commission,
                'slippage': t.slippage,
                'reason': t.reason
            })
        return pd.DataFrame(trades_data)
    
    def get_summary(self) -> Dict:
        """获取组合摘要"""
        return {
            'initial_capital': self.initial_capital,
            'final_value': self.total_value,
            'cash': self.cash,
            'position_value': self.position_value,
            'total_return': (self.total_value - self.initial_capital) / self.initial_capital,
            'total_trades': len(self.trades),
            'open_positions': len(self.positions)
        }
