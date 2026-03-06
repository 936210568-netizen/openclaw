"""
滚动优化器（Walk-Forward Optimization）

防止过拟合的滚动窗口优化方法
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Callable, Any, Optional
from dataclasses import dataclass
from .param_optimizer import OptimizationResult
from .grid_search import GridSearchOptimizer
from .genetic_optimizer import GeneticOptimizer


@dataclass
class WalkForwardResult:
    """滚动优化结果"""
    period_results: List[Dict]
    aggregated_params: Dict[str, Any]
    in_sample_scores: List[float]
    out_sample_scores: List[float]
    robustness_ratio: float
    stability_score: float


class WalkForwardOptimizer:
    """
    滚动窗口优化器
    
    将数据分为多个时间段，在每个时间段内进行优化和验证
    防止过拟合，确保参数稳定性
    """
    
    def __init__(self,
                 n_splits: int = 5,
                 train_ratio: float = 0.7,
                 optimizer_type: str = 'grid',
                 verbose: bool = True):
        """
        初始化滚动优化器
        
        Args:
            n_splits: 时间窗口数量
            train_ratio: 训练集比例
            optimizer_type: 优化器类型 ('grid', 'genetic', 'random')
            verbose: 是否打印详细信息
        """
        self.n_splits = n_splits
        self.train_ratio = train_ratio
        self.optimizer_type = optimizer_type
        self.verbose = verbose
    
    def _create_optimizer(self, param_space: Dict) -> Any:
        """创建优化器实例"""
        if self.optimizer_type == 'grid':
            optimizer = GridSearchOptimizer(verbose=False)
            param_grid = {}
            for name, definition in param_space.items():
                param_type = definition.get('type', 'float')
                if param_type == 'choice':
                    param_grid[name] = definition['choices']
                elif param_type == 'int':
                    step = max(1, (definition['high'] - definition['low']) // 5)
                    param_grid[name] = list(range(definition['low'], 
                                                  definition['high'] + 1, step))
                else:
                    n_points = 5
                    param_grid[name] = np.linspace(definition['low'], 
                                                   definition['high'], n_points).tolist()
            optimizer.set_param_grid(param_grid)
            return optimizer
        
        elif self.optimizer_type == 'genetic':
            optimizer = GeneticOptimizer(
                population_size=30,
                verbose=False
            )
            optimizer.set_param_space(param_space)
            return optimizer
        
        else:
            raise ValueError(f"未知优化器类型: {self.optimizer_type}")
    
    def optimize(self, 
                data: pd.DataFrame,
                param_space: Dict[str, Any],
                eval_func_factory: Callable,
                n_iterations: int = 50) -> WalkForwardResult:
        """
        执行滚动窗口优化
        
        Args:
            data: 完整数据集
            param_space: 参数空间
            eval_func_factory: 评估函数工厂，接收数据子集，返回评估函数
            n_iterations: 每个窗口的迭代次数
        
        Returns:
            滚动优化结果
        """
        if self.verbose:
            print(f"\n📊 滚动窗口优化: {self.n_splits} 个窗口")
        
        n_samples = len(data)
        window_size = n_samples // self.n_splits
        
        period_results = []
        in_sample_scores = []
        out_sample_scores = []
        all_best_params = []
        
        for i in range(self.n_splits):
            start_idx = i * window_size
            end_idx = min((i + 1) * window_size, n_samples)
            
            if end_idx - start_idx < 50:
                continue
            
            window_data = data.iloc[start_idx:end_idx]
            
            train_size = int(len(window_data) * self.train_ratio)
            train_data = window_data.iloc[:train_size]
            test_data = window_data.iloc[train_size:]
            
            if len(train_data) < 30 or len(test_data) < 10:
                continue
            
            if self.verbose:
                print(f"\n   窗口 {i+1}/{self.n_splits}:")
                print(f"      训练集: {train_data.index[0].strftime('%Y-%m-%d')} ~ "
                      f"{train_data.index[-1].strftime('%Y-%m-%d')} ({len(train_data)} 样本)")
                print(f"      测试集: {test_data.index[0].strftime('%Y-%m-%d')} ~ "
                      f"{test_data.index[-1].strftime('%Y-%m-%d')} ({len(test_data)} 样本)")
            
            train_eval_func = eval_func_factory(train_data)
            
            optimizer = self._create_optimizer(param_space)
            result = optimizer.optimize(train_eval_func, n_iterations)
            
            in_sample_score = result.best_score
            in_sample_scores.append(in_sample_score)
            
            test_eval_func = eval_func_factory(test_data)
            out_sample_score = test_eval_func(result.best_params)
            out_sample_scores.append(out_sample_score)
            
            all_best_params.append(result.best_params)
            
            period_results.append({
                'window': i + 1,
                'train_start': train_data.index[0],
                'train_end': train_data.index[-1],
                'test_start': test_data.index[0],
                'test_end': test_data.index[-1],
                'best_params': result.best_params,
                'in_sample_score': in_sample_score,
                'out_sample_score': out_sample_score
            })
            
            if self.verbose:
                print(f"      样本内得分: {in_sample_score:.4f}")
                print(f"      样本外得分: {out_sample_score:.4f}")
                print(f"      最优参数: {result.best_params}")
        
        aggregated_params = self._aggregate_params(all_best_params, param_space)
        
        robustness = np.mean(out_sample_scores) / (np.mean(in_sample_scores) + 1e-10)
        
        param_stability = self._calculate_param_stability(all_best_params, param_space)
        
        if self.verbose:
            print(f"\n📋 滚动优化汇总:")
            print(f"   平均样本内得分: {np.mean(in_sample_scores):.4f}")
            print(f"   平均样本外得分: {np.mean(out_sample_scores):.4f}")
            print(f"   稳健性比率: {robustness:.4f}")
            print(f"   参数稳定性: {param_stability:.4f}")
            print(f"   聚合参数: {aggregated_params}")
        
        return WalkForwardResult(
            period_results=period_results,
            aggregated_params=aggregated_params,
            in_sample_scores=in_sample_scores,
            out_sample_scores=out_sample_scores,
            robustness_ratio=robustness,
            stability_score=param_stability
        )
    
    def _aggregate_params(self, all_params: List[Dict], 
                         param_space: Dict) -> Dict[str, Any]:
        """
        聚合多个窗口的最优参数
        
        使用中位数/众数方法
        """
        if not all_params:
            return {}
        
        aggregated = {}
        
        for param_name, definition in param_space.items():
            values = [p.get(param_name) for p in all_params if param_name in p]
            
            if not values:
                continue
            
            param_type = definition.get('type', 'float')
            
            if param_type == 'choice':
                from collections import Counter
                counter = Counter(values)
                aggregated[param_name] = counter.most_common(1)[0][0]
            
            elif param_type == 'int':
                aggregated[param_name] = int(np.median(values))
            
            else:
                aggregated[param_name] = float(np.median(values))
        
        return aggregated
    
    def _calculate_param_stability(self, all_params: List[Dict],
                                   param_space: Dict) -> float:
        """计算参数稳定性得分"""
        if len(all_params) < 2:
            return 1.0
        
        stability_scores = []
        
        for param_name, definition in param_space.items():
            values = [p.get(param_name) for p in all_params if param_name in p]
            
            if not values or len(values) < 2:
                continue
            
            param_type = definition.get('type', 'float')
            
            if param_type in ['int', 'float']:
                param_range = definition['high'] - definition['low']
                if param_range > 0:
                    normalized_std = np.std(values) / param_range
                    stability = 1 - min(1, normalized_std * 2)
                    stability_scores.append(stability)
            
            elif param_type == 'choice':
                from collections import Counter
                counter = Counter(values)
                most_common_ratio = counter.most_common(1)[0][1] / len(values)
                stability_scores.append(most_common_ratio)
        
        return np.mean(stability_scores) if stability_scores else 1.0
