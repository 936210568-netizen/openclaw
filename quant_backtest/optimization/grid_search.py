"""
网格搜索优化器
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Callable, Any
from itertools import product
from .param_optimizer import ParamOptimizer, OptimizationResult


class GridSearchOptimizer(ParamOptimizer):
    """
    网格搜索优化器
    
    遍历所有参数组合，找到最优参数
    """
    
    def __init__(self, 
                 objective: str = 'sharpe',
                 n_jobs: int = 1,
                 verbose: bool = True):
        super().__init__(objective, n_jobs, verbose)
    
    def set_param_grid(self, param_grid: Dict[str, List]):
        """
        设置参数网格
        
        Args:
            param_grid: 参数网格
                {
                    'param_name': [value1, value2, ...],
                    ...
                }
        """
        self.param_grid = param_grid
        
        self.param_space = {}
        for name, values in param_grid.items():
            self.param_space[name] = {
                'type': 'choice',
                'choices': values
            }
    
    def _generate_combinations(self) -> List[Dict]:
        """生成所有参数组合"""
        if not hasattr(self, 'param_grid'):
            return [self._random_params() for _ in range(100)]
        
        param_names = list(self.param_grid.keys())
        param_values = list(self.param_grid.values())
        
        combinations = []
        for values in product(*param_values):
            combo = dict(zip(param_names, values))
            combinations.append(combo)
        
        return combinations
    
    def optimize(self, eval_func: Callable, n_iterations: int = None) -> OptimizationResult:
        """
        执行网格搜索
        
        Args:
            eval_func: 评估函数
            n_iterations: 忽略（使用所有组合）
        
        Returns:
            优化结果
        """
        combinations = self._generate_combinations()
        
        if self.verbose:
            print(f"\n🔍 网格搜索: 共 {len(combinations)} 个参数组合")
        
        all_results = []
        best_score = -np.inf
        best_params = None
        convergence_curve = []
        history = []
        
        for i, params in enumerate(combinations):
            try:
                score = eval_func(params)
                all_results.append((params.copy(), score))
                
                if score > best_score:
                    best_score = score
                    best_params = params.copy()
                
                convergence_curve.append(best_score)
                history.append({
                    'iteration': i + 1,
                    'params': params.copy(),
                    'score': score,
                    'best_score': best_score
                })
                
                if self.verbose and (i + 1) % max(1, len(combinations) // 10) == 0:
                    print(f"   进度: {i+1}/{len(combinations)} | 当前最优: {best_score:.4f}")
                    
            except Exception as e:
                if self.verbose:
                    print(f"   参数 {params} 评估失败: {e}")
        
        all_results.sort(key=lambda x: -x[1])
        
        if self.verbose:
            print(f"\n✅ 网格搜索完成!")
            print(f"   最优参数: {best_params}")
            print(f"   最优得分: {best_score:.4f}")
        
        return OptimizationResult(
            best_params=best_params,
            best_score=best_score,
            all_results=all_results,
            optimization_history=history,
            n_iterations=len(combinations),
            convergence_curve=convergence_curve
        )
    
    def get_param_sensitivity(self, all_results: List[Tuple[Dict, float]]) -> pd.DataFrame:
        """
        分析参数敏感性
        
        Args:
            all_results: 所有结果列表
        
        Returns:
            参数敏感性分析表
        """
        if not all_results:
            return pd.DataFrame()
        
        results_df = pd.DataFrame([
            {**params, 'score': score} 
            for params, score in all_results
        ])
        
        sensitivity = {}
        for param in self.param_grid.keys():
            grouped = results_df.groupby(param)['score'].agg(['mean', 'std', 'max', 'min'])
            sensitivity[param] = {
                'range': grouped['max'].max() - grouped['min'].min(),
                'best_value': grouped['mean'].idxmax(),
                'mean_scores': grouped['mean'].to_dict()
            }
        
        sensitivity_df = pd.DataFrame([
            {
                '参数': param,
                '敏感度': info['range'],
                '最优值': info['best_value']
            }
            for param, info in sensitivity.items()
        ])
        
        return sensitivity_df.sort_values('敏感度', ascending=False)
