"""
因子回测流水线

专门用于因子研究的简化流水线
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

from ..factors import FactorLibrary, FactorEvaluator, FactorMiner
from ..engine import BacktestEngine
from ..strategies.factor_strategy import FactorStrategy, MultiFactorStrategy


@dataclass
class FactorBacktestResult:
    """因子回测结果"""
    factor_name: str
    ic_mean: float
    ir: float
    backtest_return: float
    backtest_sharpe: float
    max_drawdown: float
    win_rate: float
    n_trades: int


class FactorBacktestPipeline:
    """
    因子回测流水线
    
    快速评估和回测因子
    """
    
    def __init__(self,
                 initial_capital: float = 100000.0,
                 holding_period: int = 5,
                 commission_rate: float = 0.0003):
        """
        初始化因子回测流水线
        
        Args:
            initial_capital: 初始资金
            holding_period: 持有期
            commission_rate: 佣金率
        """
        self.initial_capital = initial_capital
        self.holding_period = holding_period
        self.commission_rate = commission_rate
        
        self.library = FactorLibrary()
        self.evaluator = FactorEvaluator(holding_period=holding_period)
    
    def evaluate_and_backtest_factor(self, df: pd.DataFrame,
                                     factor_name: str,
                                     factor_values: pd.Series = None) -> FactorBacktestResult:
        """
        评估并回测单个因子
        
        Args:
            df: OHLCV数据
            factor_name: 因子名称
            factor_values: 因子值（可选，如果不提供则从因子库计算）
        
        Returns:
            因子回测结果
        """
        if factor_values is None:
            factor_values = self.library.calculate_factor(df, factor_name)
        
        evaluation = self.evaluator.evaluate_factor(
            factor_values, df['close'], factor_name
        )
        
        direction = 1 if evaluation.ic_mean >= 0 else -1
        
        strategy = FactorStrategy(
            factor_name=factor_name,
            factor_values=factor_values,
            direction=direction,
            entry_quantile=0.8,
            exit_quantile=0.5,
            position_size=0.9,
            holding_period=self.holding_period
        )
        
        engine = BacktestEngine(
            initial_capital=self.initial_capital,
            commission_rate=self.commission_rate,
            slippage=0.001
        )
        engine.set_data(df)
        engine.set_strategy(strategy)
        
        result = engine.run()
        metrics = result['metrics']
        
        return FactorBacktestResult(
            factor_name=factor_name,
            ic_mean=evaluation.ic_mean,
            ir=evaluation.ir,
            backtest_return=metrics.total_return,
            backtest_sharpe=metrics.sharpe_ratio,
            max_drawdown=metrics.max_drawdown,
            win_rate=metrics.win_rate,
            n_trades=metrics.total_trades
        )
    
    def batch_evaluate(self, df: pd.DataFrame,
                      factor_names: List[str] = None,
                      top_n: int = 10) -> pd.DataFrame:
        """
        批量评估因子
        
        Args:
            df: OHLCV数据
            factor_names: 因子名称列表（可选）
            top_n: 返回前N个因子
        
        Returns:
            因子评估结果表
        """
        if factor_names is None:
            factor_names = self.library.list_factors()
        
        results = []
        
        for name in factor_names:
            try:
                result = self.evaluate_and_backtest_factor(df, name)
                results.append({
                    '因子名称': result.factor_name,
                    'IC均值': result.ic_mean,
                    'IR': result.ir,
                    '回测收益': result.backtest_return,
                    '夏普比率': result.backtest_sharpe,
                    '最大回撤': result.max_drawdown,
                    '胜率': result.win_rate,
                    '交易次数': result.n_trades
                })
            except Exception as e:
                print(f"因子 {name} 评估失败: {e}")
        
        results_df = pd.DataFrame(results)
        
        if not results_df.empty:
            results_df['综合得分'] = (
                results_df['IR'].abs() * 0.3 +
                results_df['夏普比率'].clip(-2, 2) * 0.4 +
                (1 - results_df['最大回撤']) * 0.3
            )
            results_df = results_df.sort_values('综合得分', ascending=False)
        
        return results_df.head(top_n)
    
    def create_optimized_strategy(self, df: pd.DataFrame,
                                  n_factors: int = 5) -> Tuple[MultiFactorStrategy, Dict]:
        """
        创建优化后的多因子策略
        
        Args:
            df: OHLCV数据
            n_factors: 使用的因子数量
        
        Returns:
            (策略实例, 策略信息)
        """
        miner = FactorMiner(
            holding_period=self.holding_period,
            min_ic=0.02,
            min_ir=0.15
        )
        
        mining_result = miner.mine(
            df,
            use_library=True,
            use_generator=False,
            use_genetic=False,
            max_factors=n_factors,
            verbose=False
        )
        
        selected_factors = mining_result.selected_factors
        factor_weights = mining_result.factor_weights
        
        if not selected_factors:
            selected_factors = ['momentum_10d', 'mean_reversion_signal']
            factor_weights = {'momentum_10d': 0.5, 'mean_reversion_signal': 0.5}
            for name in selected_factors:
                mining_result.all_factors[name] = self.library.calculate_factor(df, name)
        
        factors = {name: mining_result.all_factors[name] 
                  for name in selected_factors 
                  if name in mining_result.all_factors}
        
        strategy = MultiFactorStrategy(
            factors=factors,
            weights=factor_weights,
            entry_threshold=0.7,
            exit_threshold=0.3,
            position_size=0.9,
            holding_period=self.holding_period
        )
        
        strategy_info = {
            'n_factors': len(selected_factors),
            'factors': selected_factors,
            'weights': factor_weights,
            'evaluations': [
                {
                    'name': e.name,
                    'ic_mean': e.ic_mean,
                    'ir': e.ir
                }
                for e in mining_result.evaluations
                if e.name in selected_factors
            ]
        }
        
        return strategy, strategy_info
    
    def quick_scan(self, df: pd.DataFrame,
                  categories: List[str] = None) -> pd.DataFrame:
        """
        快速扫描因子
        
        Args:
            df: OHLCV数据
            categories: 因子类别（可选）
        
        Returns:
            因子扫描结果
        """
        if categories is None:
            categories = ['momentum', 'volatility', 'oscillator']
        
        factor_names = []
        for cat in categories:
            factor_names.extend(self.library.list_factors(cat))
        
        factors = {}
        for name in factor_names:
            try:
                factors[name] = self.library.calculate_factor(df, name)
            except:
                pass
        
        evaluations = self.evaluator.evaluate_multiple_factors(factors, df['close'])
        
        summary = self.evaluator.get_evaluation_summary(evaluations[:20])
        
        return summary
