"""
自动化流水线

整合因子挖掘 -> 自动回测 -> 自动调参的完整流程
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime

from ..factors import FactorMiner, FactorLibrary, FactorEvaluator
from ..factors.factor_generator import FactorGenerator
from ..engine import BacktestEngine
from ..strategies.factor_strategy import FactorStrategy, MultiFactorStrategy
from ..optimization import GridSearchOptimizer, GeneticOptimizer, WalkForwardOptimizer


@dataclass
class PipelineResult:
    """流水线执行结果"""
    mining_result: Any
    selected_factors: List[str]
    factor_weights: Dict[str, float]
    backtest_results: Dict[str, Any]
    optimization_results: Dict[str, Any]
    best_strategy_name: str
    best_strategy_params: Dict
    final_performance: Dict
    execution_time: float


class AutoPipeline:
    """
    自动化量化研究流水线
    
    完整流程：
    1. 数据预处理
    2. 因子挖掘（从因子库 + 自动生成）
    3. 因子评估与筛选
    4. 构建因子策略
    5. 回测验证
    6. 参数优化
    7. 生成报告
    """
    
    def __init__(self,
                 initial_capital: float = 100000.0,
                 holding_period: int = 5,
                 n_top_factors: int = 10,
                 optimize_method: str = 'walk_forward',
                 verbose: bool = True):
        """
        初始化自动化流水线
        
        Args:
            initial_capital: 初始资金
            holding_period: 因子持有期
            n_top_factors: 选择的顶级因子数量
            optimize_method: 优化方法 ('grid', 'genetic', 'walk_forward')
            verbose: 是否打印详细信息
        """
        self.initial_capital = initial_capital
        self.holding_period = holding_period
        self.n_top_factors = n_top_factors
        self.optimize_method = optimize_method
        self.verbose = verbose
        
        self.miner = FactorMiner(
            holding_period=holding_period,
            min_ic=0.02,
            min_ir=0.15,
            max_corr=0.7
        )
    
    def run(self, df: pd.DataFrame,
           use_library: bool = True,
           use_generator: bool = True,
           use_genetic: bool = False,
           run_optimization: bool = True) -> PipelineResult:
        """
        执行完整的自动化流水线
        
        Args:
            df: OHLCV数据
            use_library: 是否使用因子库
            use_generator: 是否使用因子生成器
            use_genetic: 是否使用遗传算法挖掘
            run_optimization: 是否运行参数优化
        
        Returns:
            流水线执行结果
        """
        start_time = datetime.now()
        
        if self.verbose:
            print("\n" + "=" * 70)
            print("🚀 自动化量化研究流水线")
            print("=" * 70)
            print(f"数据范围: {df.index[0].strftime('%Y-%m-%d')} ~ {df.index[-1].strftime('%Y-%m-%d')}")
            print(f"数据点数: {len(df)}")
            print(f"初始资金: ¥{self.initial_capital:,.0f}")
            print("=" * 70)
        
        if self.verbose:
            print("\n" + "-" * 50)
            print("📊 第一步: 因子挖掘")
            print("-" * 50)
        
        mining_result = self.miner.mine(
            df,
            use_library=use_library,
            use_generator=use_generator,
            use_genetic=use_genetic,
            max_factors=self.n_top_factors,
            verbose=self.verbose
        )
        
        selected_factors = mining_result.selected_factors
        factor_weights = mining_result.factor_weights
        
        if not selected_factors:
            if self.verbose:
                print("⚠️ 未找到有效因子，使用默认因子")
            library = FactorLibrary()
            selected_factors = ['momentum_10d', 'volatility_20d', 'rsi_14']
            factor_weights = {f: 1/len(selected_factors) for f in selected_factors}
            for name in selected_factors:
                mining_result.all_factors[name] = library.calculate_factor(df, name)
        
        if self.verbose:
            print("\n" + "-" * 50)
            print("📈 第二步: 策略回测")
            print("-" * 50)
        
        backtest_results = self._run_backtests(df, mining_result, selected_factors, factor_weights)
        
        optimization_results = {}
        if run_optimization:
            if self.verbose:
                print("\n" + "-" * 50)
                print("⚙️ 第三步: 参数优化")
                print("-" * 50)
            
            optimization_results = self._run_optimization(df, mining_result, selected_factors)
        
        best_strategy, best_params = self._select_best_strategy(
            backtest_results, optimization_results
        )
        
        final_performance = self._get_final_performance(
            backtest_results, best_strategy
        )
        
        execution_time = (datetime.now() - start_time).total_seconds()
        
        if self.verbose:
            print("\n" + "=" * 70)
            print("✅ 流水线执行完成!")
            print("=" * 70)
            print(f"执行时间: {execution_time:.1f} 秒")
            print(f"最优策略: {best_strategy}")
            print(f"最优参数: {best_params}")
            print(f"预期年化收益: {final_performance.get('annual_return', 0)*100:.2f}%")
            print(f"预期夏普比率: {final_performance.get('sharpe_ratio', 0):.2f}")
            print("=" * 70)
        
        return PipelineResult(
            mining_result=mining_result,
            selected_factors=selected_factors,
            factor_weights=factor_weights,
            backtest_results=backtest_results,
            optimization_results=optimization_results,
            best_strategy_name=best_strategy,
            best_strategy_params=best_params,
            final_performance=final_performance,
            execution_time=execution_time
        )
    
    def _run_backtests(self, df: pd.DataFrame,
                      mining_result: Any,
                      selected_factors: List[str],
                      factor_weights: Dict[str, float]) -> Dict[str, Any]:
        """运行策略回测"""
        results = {}
        
        for factor_name in selected_factors[:3]:
            if factor_name not in mining_result.all_factors:
                continue
            
            factor_values = mining_result.all_factors[factor_name]
            
            direction = 1
            for eval_result in mining_result.evaluations:
                if eval_result.name == factor_name:
                    direction = 1 if eval_result.ic_mean >= 0 else -1
                    break
            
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
                commission_rate=0.0003,
                slippage=0.001
            )
            engine.set_data(df)
            engine.set_strategy(strategy)
            
            try:
                result = engine.run()
                results[f"单因子_{factor_name}"] = result
                
                if self.verbose:
                    m = result['metrics']
                    print(f"   {factor_name}: 收益={m.total_return*100:+.2f}%, "
                          f"夏普={m.sharpe_ratio:.2f}, 回撤={m.max_drawdown*100:.2f}%")
            except Exception as e:
                if self.verbose:
                    print(f"   {factor_name} 回测失败: {e}")
        
        if len(selected_factors) >= 2:
            factors = {name: mining_result.all_factors[name] 
                      for name in selected_factors 
                      if name in mining_result.all_factors}
            
            if len(factors) >= 2:
                multi_strategy = MultiFactorStrategy(
                    factors=factors,
                    weights=factor_weights,
                    entry_threshold=0.7,
                    exit_threshold=0.3,
                    position_size=0.9,
                    holding_period=self.holding_period
                )
                
                engine = BacktestEngine(
                    initial_capital=self.initial_capital,
                    commission_rate=0.0003,
                    slippage=0.001
                )
                engine.set_data(df)
                engine.set_strategy(multi_strategy)
                
                try:
                    result = engine.run()
                    results["多因子组合"] = result
                    
                    if self.verbose:
                        m = result['metrics']
                        print(f"   多因子组合: 收益={m.total_return*100:+.2f}%, "
                              f"夏普={m.sharpe_ratio:.2f}, 回撤={m.max_drawdown*100:.2f}%")
                except Exception as e:
                    if self.verbose:
                        print(f"   多因子组合回测失败: {e}")
        
        return results
    
    def _run_optimization(self, df: pd.DataFrame,
                         mining_result: Any,
                         selected_factors: List[str]) -> Dict[str, Any]:
        """运行参数优化"""
        results = {}
        
        if not selected_factors:
            return results
        
        best_factor = selected_factors[0]
        if best_factor not in mining_result.all_factors:
            return results
        
        factor_values = mining_result.all_factors[best_factor]
        
        param_space = {
            'entry_quantile': {
                'type': 'choice',
                'choices': [0.7, 0.75, 0.8, 0.85, 0.9]
            },
            'exit_quantile': {
                'type': 'choice',
                'choices': [0.3, 0.4, 0.5]
            },
            'holding_period': {
                'type': 'choice',
                'choices': [3, 5, 10, 15]
            }
        }
        
        def create_eval_func(data_subset):
            def eval_func(params):
                strategy = FactorStrategy(
                    factor_name=best_factor,
                    factor_values=factor_values,
                    direction=1,
                    entry_quantile=params['entry_quantile'],
                    exit_quantile=params['exit_quantile'],
                    position_size=0.9,
                    holding_period=params['holding_period']
                )
                
                engine = BacktestEngine(
                    initial_capital=self.initial_capital,
                    commission_rate=0.0003,
                    slippage=0.001
                )
                engine.set_data(data_subset)
                engine.set_strategy(strategy)
                
                try:
                    result = engine.run()
                    return result['metrics'].sharpe_ratio
                except:
                    return -np.inf
            
            return eval_func
        
        if self.optimize_method == 'walk_forward':
            optimizer = WalkForwardOptimizer(
                n_splits=3,
                train_ratio=0.7,
                optimizer_type='grid',
                verbose=self.verbose
            )
            
            result = optimizer.optimize(
                df, param_space, create_eval_func, n_iterations=20
            )
            
            results['walk_forward'] = {
                'best_params': result.aggregated_params,
                'robustness': result.robustness_ratio,
                'stability': result.stability_score,
                'in_sample_scores': result.in_sample_scores,
                'out_sample_scores': result.out_sample_scores
            }
        
        else:
            optimizer = GridSearchOptimizer(verbose=self.verbose)
            param_grid = {
                name: defn['choices'] 
                for name, defn in param_space.items() 
                if defn.get('type') == 'choice'
            }
            optimizer.set_param_grid(param_grid)
            
            eval_func = create_eval_func(df)
            result = optimizer.optimize(eval_func)
            
            results['grid_search'] = {
                'best_params': result.best_params,
                'best_score': result.best_score,
                'all_results': result.all_results[:10]
            }
        
        return results
    
    def _select_best_strategy(self, backtest_results: Dict,
                             optimization_results: Dict) -> tuple:
        """选择最优策略"""
        best_strategy = None
        best_sharpe = -np.inf
        best_params = {}
        
        for name, result in backtest_results.items():
            sharpe = result['metrics'].sharpe_ratio
            if sharpe > best_sharpe:
                best_sharpe = sharpe
                best_strategy = name
                best_params = result.get('strategy_params', {})
        
        if 'walk_forward' in optimization_results:
            wf_result = optimization_results['walk_forward']
            if wf_result.get('robustness', 0) > 0.7:
                best_params = wf_result['best_params']
        elif 'grid_search' in optimization_results:
            gs_result = optimization_results['grid_search']
            if gs_result.get('best_score', -np.inf) > best_sharpe:
                best_params = gs_result['best_params']
        
        return best_strategy or "多因子组合", best_params
    
    def _get_final_performance(self, backtest_results: Dict,
                              best_strategy: str) -> Dict:
        """获取最终性能指标"""
        if best_strategy in backtest_results:
            result = backtest_results[best_strategy]
            metrics = result['metrics']
            return {
                'total_return': metrics.total_return,
                'annual_return': metrics.annual_return,
                'sharpe_ratio': metrics.sharpe_ratio,
                'max_drawdown': metrics.max_drawdown,
                'win_rate': metrics.win_rate,
                'profit_factor': metrics.profit_factor
            }
        return {}
