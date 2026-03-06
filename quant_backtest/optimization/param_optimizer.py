"""
参数优化基类
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Tuple, Callable, Any, Optional
from dataclasses import dataclass
import pandas as pd
import numpy as np


@dataclass
class OptimizationResult:
    """优化结果"""
    best_params: Dict[str, Any]
    best_score: float
    all_results: List[Tuple[Dict, float]]
    optimization_history: List[Dict]
    n_iterations: int
    convergence_curve: List[float]


class ParamOptimizer(ABC):
    """
    参数优化器基类
    
    支持策略参数和因子参数的自动优化
    """
    
    def __init__(self, 
                 objective: str = 'sharpe',
                 n_jobs: int = 1,
                 verbose: bool = True):
        """
        初始化优化器
        
        Args:
            objective: 优化目标 ('sharpe', 'return', 'calmar', 'sortino', 'ic')
            n_jobs: 并行任务数
            verbose: 是否打印详细信息
        """
        self.objective = objective
        self.n_jobs = n_jobs
        self.verbose = verbose
        
        self.param_space: Dict[str, Any] = {}
        self.best_params: Optional[Dict] = None
        self.best_score: float = -np.inf
    
    def set_param_space(self, param_space: Dict[str, Any]):
        """
        设置参数空间
        
        Args:
            param_space: 参数空间定义
                {
                    'param_name': {
                        'type': 'int' | 'float' | 'choice',
                        'low': 最小值,
                        'high': 最大值,
                        'choices': 选项列表（仅choice类型）
                    }
                }
        """
        self.param_space = param_space
    
    @abstractmethod
    def optimize(self, eval_func: Callable, n_iterations: int = 100) -> OptimizationResult:
        """
        执行优化
        
        Args:
            eval_func: 评估函数，接收参数字典，返回分数
            n_iterations: 迭代次数
        
        Returns:
            优化结果
        """
        pass
    
    def _sample_param(self, param_def: Dict) -> Any:
        """从参数定义中采样"""
        param_type = param_def.get('type', 'float')
        
        if param_type == 'int':
            return np.random.randint(param_def['low'], param_def['high'] + 1)
        elif param_type == 'float':
            return np.random.uniform(param_def['low'], param_def['high'])
        elif param_type == 'choice':
            return np.random.choice(param_def['choices'])
        else:
            raise ValueError(f"未知参数类型: {param_type}")
    
    def _random_params(self) -> Dict:
        """生成随机参数组合"""
        return {name: self._sample_param(definition) 
                for name, definition in self.param_space.items()}
