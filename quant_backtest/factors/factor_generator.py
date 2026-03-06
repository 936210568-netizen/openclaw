"""
因子生成器模块 - 自动生成和组合因子

支持：
- 基于表达式的因子生成
- 因子组合和变换
- 遗传编程自动挖掘
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Callable, Optional, Tuple
from itertools import combinations, product
import random
from dataclasses import dataclass


@dataclass
class GeneratedFactor:
    """生成的因子"""
    name: str
    expression: str
    formula: Callable
    source_factors: List[str]
    transform_type: str


class FactorGenerator:
    """
    因子生成器
    
    支持多种因子生成方式：
    1. 基础因子变换（标准化、排名、分位数）
    2. 因子组合（线性组合、交叉）
    3. 时序变换（延迟、差分、滚动统计）
    4. 遗传编程自动挖掘
    """
    
    def __init__(self, df: pd.DataFrame):
        """
        初始化因子生成器
        
        Args:
            df: 包含基础数据的DataFrame
        """
        self.df = df.copy()
        self.generated_factors: Dict[str, GeneratedFactor] = {}
        
        self.operators = {
            'add': lambda a, b: a + b,
            'sub': lambda a, b: a - b,
            'mul': lambda a, b: a * b,
            'div': lambda a, b: a / (b + 1e-10),
            'max': lambda a, b: np.maximum(a, b),
            'min': lambda a, b: np.minimum(a, b),
        }
        
        self.unary_ops = {
            'neg': lambda x: -x,
            'abs': lambda x: np.abs(x),
            'log': lambda x: np.log(np.abs(x) + 1),
            'sqrt': lambda x: np.sqrt(np.abs(x)),
            'square': lambda x: x ** 2,
            'sign': lambda x: np.sign(x),
            'rank': lambda x: x.rank(pct=True),
            'zscore': lambda x: (x - x.mean()) / (x.std() + 1e-10),
        }
        
        self.ts_ops = {
            'delay': lambda x, d: x.shift(d),
            'delta': lambda x, d: x.diff(d),
            'ts_mean': lambda x, d: x.rolling(d).mean(),
            'ts_std': lambda x, d: x.rolling(d).std(),
            'ts_max': lambda x, d: x.rolling(d).max(),
            'ts_min': lambda x, d: x.rolling(d).min(),
            'ts_rank': lambda x, d: x.rolling(d).apply(lambda s: s.rank().iloc[-1] / len(s), raw=False),
            'ts_sum': lambda x, d: x.rolling(d).sum(),
        }
    
    def transform_factor(self, factor: pd.Series, transform: str, 
                        params: Dict = None) -> pd.Series:
        """
        对因子进行变换
        
        Args:
            factor: 原始因子
            transform: 变换类型
            params: 变换参数
        """
        params = params or {}
        
        if transform in self.unary_ops:
            return self.unary_ops[transform](factor)
        
        elif transform in self.ts_ops:
            period = params.get('period', 5)
            return self.ts_ops[transform](factor, period)
        
        elif transform == 'winsorize':
            lower = params.get('lower', 0.01)
            upper = params.get('upper', 0.99)
            lower_val = factor.quantile(lower)
            upper_val = factor.quantile(upper)
            return factor.clip(lower_val, upper_val)
        
        elif transform == 'neutralize':
            return factor - factor.mean()
        
        elif transform == 'quantile':
            n_bins = params.get('n_bins', 10)
            return pd.qcut(factor, n_bins, labels=False, duplicates='drop')
        
        else:
            raise ValueError(f"未知变换: {transform}")
    
    def combine_factors(self, factor1: pd.Series, factor2: pd.Series,
                       operator: str) -> pd.Series:
        """
        组合两个因子
        
        Args:
            factor1: 第一个因子
            factor2: 第二个因子
            operator: 运算符
        """
        if operator not in self.operators:
            raise ValueError(f"未知运算符: {operator}")
        
        return self.operators[operator](factor1, factor2)
    
    def generate_transformed_factors(self, base_factors: Dict[str, pd.Series],
                                     transforms: List[str] = None) -> Dict[str, pd.Series]:
        """
        批量生成变换后的因子
        
        Args:
            base_factors: 基础因子字典
            transforms: 要应用的变换列表
        """
        if transforms is None:
            transforms = ['rank', 'zscore', 'delta', 'ts_mean']
        
        result = {}
        
        for name, factor in base_factors.items():
            result[name] = factor
            
            for transform in transforms:
                new_name = f"{name}_{transform}"
                try:
                    if transform in ['delta', 'ts_mean', 'ts_std']:
                        for period in [5, 10, 20]:
                            period_name = f"{name}_{transform}_{period}"
                            result[period_name] = self.transform_factor(
                                factor, transform, {'period': period})
                    else:
                        result[new_name] = self.transform_factor(factor, transform)
                except Exception as e:
                    pass
        
        return result
    
    def generate_combined_factors(self, base_factors: Dict[str, pd.Series],
                                  operators: List[str] = None,
                                  max_combinations: int = 100) -> Dict[str, pd.Series]:
        """
        生成因子组合
        
        Args:
            base_factors: 基础因子字典
            operators: 运算符列表
            max_combinations: 最大组合数
        """
        if operators is None:
            operators = ['add', 'sub', 'mul', 'div']
        
        result = {}
        factor_names = list(base_factors.keys())
        
        all_combinations = list(combinations(factor_names, 2))
        if len(all_combinations) > max_combinations:
            all_combinations = random.sample(all_combinations, max_combinations)
        
        for name1, name2 in all_combinations:
            for op in operators:
                combined_name = f"{name1}_{op}_{name2}"
                try:
                    result[combined_name] = self.combine_factors(
                        base_factors[name1], 
                        base_factors[name2], 
                        op
                    )
                except Exception as e:
                    pass
        
        return result
    
    def generate_genetic_factors(self, base_factors: Dict[str, pd.Series],
                                returns: pd.Series,
                                n_generations: int = 10,
                                population_size: int = 50,
                                elite_size: int = 5) -> List[Tuple[str, pd.Series, float]]:
        """
        使用遗传算法自动挖掘因子
        
        Args:
            base_factors: 基础因子
            returns: 未来收益率（用于评估因子）
            n_generations: 迭代代数
            population_size: 种群大小
            elite_size: 精英保留数量
        
        Returns:
            [(因子表达式, 因子值, IC值), ...]
        """
        factor_names = list(base_factors.keys())
        ops = list(self.operators.keys())
        unary = list(self.unary_ops.keys())
        
        def random_expression(depth=0, max_depth=3):
            if depth >= max_depth or random.random() < 0.3:
                return random.choice(factor_names)
            
            if random.random() < 0.3:
                unary_op = random.choice(unary)
                child = random_expression(depth + 1, max_depth)
                return (unary_op, child)
            else:
                op = random.choice(ops)
                left = random_expression(depth + 1, max_depth)
                right = random_expression(depth + 1, max_depth)
                return (op, left, right)
        
        def evaluate_expression(expr):
            if isinstance(expr, str):
                return base_factors[expr].copy()
            elif len(expr) == 2:
                op, child = expr
                child_val = evaluate_expression(child)
                return self.unary_ops[op](child_val)
            else:
                op, left, right = expr
                left_val = evaluate_expression(left)
                right_val = evaluate_expression(right)
                return self.operators[op](left_val, right_val)
        
        def expr_to_string(expr):
            if isinstance(expr, str):
                return expr
            elif len(expr) == 2:
                op, child = expr
                return f"{op}({expr_to_string(child)})"
            else:
                op, left, right = expr
                return f"({expr_to_string(left)} {op} {expr_to_string(right)})"
        
        def fitness(expr):
            try:
                factor = evaluate_expression(expr)
                factor = factor.replace([np.inf, -np.inf], np.nan)
                
                valid_idx = factor.notna() & returns.notna()
                if valid_idx.sum() < 50:
                    return -1
                
                ic = factor[valid_idx].corr(returns[valid_idx])
                return ic if not np.isnan(ic) else -1
            except:
                return -1
        
        def crossover(expr1, expr2):
            if random.random() < 0.5:
                return expr1
            return expr2
        
        def mutate(expr):
            if random.random() < 0.3:
                return random_expression()
            if isinstance(expr, str):
                if random.random() < 0.2:
                    return random.choice(factor_names)
                return expr
            elif len(expr) == 2:
                op, child = expr
                if random.random() < 0.2:
                    op = random.choice(unary)
                return (op, mutate(child))
            else:
                op, left, right = expr
                if random.random() < 0.2:
                    op = random.choice(ops)
                return (op, mutate(left), mutate(right))
        
        population = [random_expression() for _ in range(population_size)]
        
        best_factors = []
        
        for gen in range(n_generations):
            scored = [(expr, fitness(expr)) for expr in population]
            scored.sort(key=lambda x: -x[1])
            
            for expr, score in scored[:elite_size]:
                if score > 0.02:
                    factor_str = expr_to_string(expr)
                    if not any(f[0] == factor_str for f in best_factors):
                        try:
                            factor_val = evaluate_expression(expr)
                            best_factors.append((factor_str, factor_val, score))
                        except:
                            pass
            
            elites = [expr for expr, _ in scored[:elite_size]]
            
            new_population = elites.copy()
            while len(new_population) < population_size:
                parent1 = random.choice(elites)
                parent2 = random.choice(elites)
                child = crossover(parent1, parent2)
                child = mutate(child)
                new_population.append(child)
            
            population = new_population
        
        best_factors.sort(key=lambda x: -x[2])
        return best_factors[:20]
    
    def auto_generate(self, target_returns: pd.Series,
                     n_factors: int = 50,
                     use_genetic: bool = True) -> Dict[str, pd.Series]:
        """
        自动生成因子
        
        Args:
            target_returns: 目标收益率
            n_factors: 目标因子数量
            use_genetic: 是否使用遗传算法
        
        Returns:
            生成的因子字典
        """
        print("🔍 开始自动因子挖掘...")
        
        base_factors = {
            'returns': self.df['close'].pct_change(),
            'volume_change': self.df['volume'].pct_change(),
            'high_low': (self.df['high'] - self.df['low']) / self.df['close'],
            'close_open': (self.df['close'] - self.df['open']) / self.df['open'],
        }
        
        for period in [5, 10, 20, 60]:
            base_factors[f'momentum_{period}'] = self.df['close'].pct_change(period)
            base_factors[f'vol_{period}'] = self.df['close'].pct_change().rolling(period).std()
            base_factors[f'ma_ratio_{period}'] = self.df['close'] / self.df['close'].rolling(period).mean() - 1
        
        print(f"   基础因子数量: {len(base_factors)}")
        
        transformed = self.generate_transformed_factors(base_factors)
        print(f"   变换后因子数量: {len(transformed)}")
        
        combined = self.generate_combined_factors(base_factors, max_combinations=50)
        print(f"   组合因子数量: {len(combined)}")
        
        all_factors = {**transformed, **combined}
        
        if use_genetic and len(base_factors) >= 3:
            print("   运行遗传算法挖掘...")
            genetic_factors = self.generate_genetic_factors(
                base_factors, target_returns,
                n_generations=5, population_size=30
            )
            for expr, factor, ic in genetic_factors:
                name = f"genetic_{hash(expr) % 10000}"
                all_factors[name] = factor
            print(f"   遗传算法生成因子: {len(genetic_factors)}")
        
        scored_factors = []
        for name, factor in all_factors.items():
            try:
                factor = factor.replace([np.inf, -np.inf], np.nan)
                valid_idx = factor.notna() & target_returns.notna()
                if valid_idx.sum() < 50:
                    continue
                ic = factor[valid_idx].corr(target_returns[valid_idx])
                if not np.isnan(ic):
                    scored_factors.append((name, factor, abs(ic)))
            except:
                continue
        
        scored_factors.sort(key=lambda x: -x[2])
        
        result = {}
        for name, factor, ic in scored_factors[:n_factors]:
            result[name] = factor
        
        print(f"✅ 因子挖掘完成，有效因子: {len(result)}")
        
        return result
