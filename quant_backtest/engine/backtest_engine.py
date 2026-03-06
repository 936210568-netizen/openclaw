"""
回测引擎核心模块
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Callable
from datetime import datetime
from .portfolio import Portfolio
from .performance import PerformanceAnalyzer, PerformanceMetrics


class BacktestEngine:
    """
    回测引擎
    
    支持事件驱动的回测，适合10万资金量级
    """
    
    def __init__(self, 
                 initial_capital: float = 100000.0,
                 commission_rate: float = 0.0003,
                 slippage: float = 0.001,
                 risk_free_rate: float = 0.03):
        """
        初始化回测引擎
        
        Args:
            initial_capital: 初始资金
            commission_rate: 佣金率
            slippage: 滑点
            risk_free_rate: 无风险利率
        """
        self.initial_capital = initial_capital
        self.commission_rate = commission_rate
        self.slippage = slippage
        self.risk_free_rate = risk_free_rate
        
        self.portfolio: Optional[Portfolio] = None
        self.data: Optional[pd.DataFrame] = None
        self.strategy = None
        self.results: Optional[Dict] = None
        self.benchmark_data: Optional[pd.DataFrame] = None
    
    def set_data(self, data: pd.DataFrame):
        """
        设置回测数据
        
        Args:
            data: 包含OHLCV和技术指标的DataFrame，索引为日期
        """
        self.data = data.copy()
        if not isinstance(self.data.index, pd.DatetimeIndex):
            self.data.index = pd.to_datetime(self.data.index)
        self.data.sort_index(inplace=True)
    
    def set_benchmark(self, benchmark_data: pd.DataFrame):
        """设置基准数据"""
        self.benchmark_data = benchmark_data.copy()
        if not isinstance(self.benchmark_data.index, pd.DatetimeIndex):
            self.benchmark_data.index = pd.to_datetime(self.benchmark_data.index)
    
    def set_strategy(self, strategy):
        """设置策略"""
        self.strategy = strategy
    
    def run(self) -> Dict:
        """
        运行回测
        
        Returns:
            包含回测结果的字典
        """
        if self.data is None:
            raise ValueError("请先设置回测数据")
        if self.strategy is None:
            raise ValueError("请先设置策略")
        
        self.portfolio = Portfolio(
            initial_capital=self.initial_capital,
            commission_rate=self.commission_rate,
            slippage=self.slippage
        )
        
        self.strategy.initialize(self.portfolio, self.data)
        
        for i, (date, row) in enumerate(self.data.iterrows()):
            context = {
                'date': date,
                'current_bar': i,
                'total_bars': len(self.data),
                'row': row,
                'history': self.data.iloc[:i+1]
            }
            
            if 'symbol' in row:
                symbol = row['symbol']
            else:
                symbol = 'default'
            
            self.portfolio.update_prices({symbol: row['close']})
            
            signals = self.strategy.generate_signals(context)
            
            self._execute_signals(signals, date, row)
            
            self.portfolio.record_equity(date)
        
        self.results = self._compile_results()
        return self.results
    
    def _execute_signals(self, signals: List[Dict], date: datetime, row: pd.Series):
        """执行交易信号"""
        if not signals:
            return
        
        for signal in signals:
            action = signal.get('action')
            symbol = signal.get('symbol', 'default')
            
            if 'symbol' in row:
                symbol = row['symbol']
            
            price = row['close']
            reason = signal.get('reason', '')
            
            if action == 'buy':
                position_size = signal.get('position_size', 1.0)
                available_cash = self.portfolio.cash
                
                max_amount = available_cash * position_size * 0.99
                shares = int(max_amount / price) // 100 * 100
                
                if shares >= 100:
                    self.portfolio.buy(symbol, price, shares, date, reason)
            
            elif action == 'sell':
                if symbol in self.portfolio.positions:
                    sell_ratio = signal.get('sell_ratio', 1.0)
                    pos = self.portfolio.positions[symbol]
                    shares = int(pos.shares * sell_ratio) // 100 * 100
                    if shares >= 100:
                        self.portfolio.sell(symbol, price, shares, date, reason)
            
            elif action == 'sell_all':
                if symbol in self.portfolio.positions:
                    self.portfolio.sell_all(symbol, price, date, reason)
    
    def _compile_results(self) -> Dict:
        """编译回测结果"""
        equity_df = self.portfolio.get_equity_df()
        trades_df = self.portfolio.get_trades_df()
        
        analyzer = PerformanceAnalyzer(risk_free_rate=self.risk_free_rate)
        metrics = analyzer.analyze(equity_df, trades_df, self.benchmark_data)
        
        drawdown = analyzer.get_drawdown_series(equity_df)
        monthly_returns = analyzer.get_monthly_returns(equity_df)
        
        benchmark_return = 0.0
        if self.benchmark_data is not None and 'close' in self.benchmark_data.columns:
            start_val = self.benchmark_data['close'].iloc[0]
            end_val = self.benchmark_data['close'].iloc[-1]
            benchmark_return = (end_val - start_val) / start_val
        
        return {
            'strategy_name': self.strategy.__class__.__name__ if self.strategy else 'Unknown',
            'initial_capital': self.initial_capital,
            'final_value': self.portfolio.total_value,
            'metrics': metrics,
            'equity_curve': equity_df,
            'trades': trades_df,
            'drawdown': drawdown,
            'monthly_returns': monthly_returns,
            'portfolio_summary': self.portfolio.get_summary(),
            'benchmark_return': benchmark_return,
            'data_start': self.data.index[0],
            'data_end': self.data.index[-1],
            'total_days': len(self.data)
        }
    
    def get_results(self) -> Optional[Dict]:
        """获取回测结果"""
        return self.results
    
    def print_summary(self):
        """打印回测摘要"""
        if self.results is None:
            print("请先运行回测")
            return
        
        metrics = self.results['metrics']
        
        print("\n" + "=" * 60)
        print(f"策略: {self.results['strategy_name']}")
        print("=" * 60)
        print(f"回测期间: {self.results['data_start'].strftime('%Y-%m-%d')} ~ {self.results['data_end'].strftime('%Y-%m-%d')}")
        print(f"交易天数: {self.results['total_days']}")
        print("-" * 60)
        print(f"初始资金: ¥{self.initial_capital:,.2f}")
        print(f"最终资产: ¥{self.results['final_value']:,.2f}")
        print(f"总收益率: {metrics.total_return*100:.2f}%")
        print(f"年化收益: {metrics.annual_return*100:.2f}%")
        print(f"基准收益: {self.results['benchmark_return']*100:.2f}%")
        print("-" * 60)
        print(f"夏普比率: {metrics.sharpe_ratio:.2f}")
        print(f"索提诺比率: {metrics.sortino_ratio:.2f}")
        print(f"卡玛比率: {metrics.calmar_ratio:.2f}")
        print(f"年化波动率: {metrics.volatility*100:.2f}%")
        print(f"最大回撤: {metrics.max_drawdown*100:.2f}%")
        print(f"最大回撤持续: {metrics.max_drawdown_duration}天")
        print("-" * 60)
        print(f"总交易次数: {metrics.total_trades}")
        print(f"胜率: {metrics.win_rate*100:.2f}%")
        print(f"盈亏比: {metrics.profit_factor:.2f}")
        print(f"平均持仓天数: {metrics.avg_holding_days:.1f}")
        print("=" * 60 + "\n")
