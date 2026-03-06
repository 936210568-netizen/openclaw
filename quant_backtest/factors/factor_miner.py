"""
因子挖掘器 - 整合因子生成、评估、筛选的完整流程
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from .factor_library import FactorLibrary
from .factor_generator import FactorGenerator
from .factor_evaluator import FactorEvaluator, FactorEvaluation


@dataclass
class MiningResult:
    """挖掘结果"""
    all_factors: Dict[str, pd.Series]
    evaluations: List[FactorEvaluation]
    selected_factors: List[str]
    factor_weights: Dict[str, float]
    correlation_matrix: pd.DataFrame


class FactorMiner:
    """
    因子挖掘器
    
    自动化因子挖掘流程：
    1. 从因子库计算预定义因子
    2. 使用因子生成器创建新因子
    3. 评估所有因子
    4. 筛选有效因子
    5. 去相关性处理
    6. 计算因子权重
    """
    
    def __init__(self, 
                 holding_period: int = 5,
                 n_quantiles: int = 5,
                 min_ic: float = 0.02,
                 min_ir: float = 0.2,
                 max_corr: float = 0.7):
        """
        初始化因子挖掘器
        
        Args:
            holding_period: 持有期
            n_quantiles: 分层数量
            min_ic: 最小IC阈值
            min_ir: 最小IR阈值
            max_corr: 最大相关性阈值
        """
        self.holding_period = holding_period
        self.n_quantiles = n_quantiles
        self.min_ic = min_ic
        self.min_ir = min_ir
        self.max_corr = max_corr
        
        self.library = FactorLibrary()
        self.evaluator = FactorEvaluator(holding_period, n_quantiles)
    
    def mine(self, df: pd.DataFrame,
            use_library: bool = True,
            use_generator: bool = True,
            use_genetic: bool = True,
            max_factors: int = 20,
            verbose: bool = True) -> MiningResult:
        """
        执行因子挖掘
        
        Args:
            df: OHLCV数据
            use_library: 是否使用因子库
            use_generator: 是否使用因子生成器
            use_genetic: 是否使用遗传算法
            max_factors: 最终选择的因子数量
            verbose: 是否打印详细信息
        
        Returns:
            挖掘结果
        """
        if verbose:
            print("\n" + "=" * 60)
            print("🔬 开始因子挖掘...")
            print("=" * 60)
        
        all_factors = {}
        
        if use_library:
            if verbose:
                print("\n📚 从因子库计算因子...")
            library_factors = self._calculate_library_factors(df)
            all_factors.update(library_factors)
            if verbose:
                print(f"   因子库因子: {len(library_factors)} 个")
        
        if use_generator:
            if verbose:
                print("\n🔧 生成新因子...")
            target_returns = df['close'].pct_change(self.holding_period).shift(-self.holding_period)
            generator = FactorGenerator(df)
            generated_factors = generator.auto_generate(
                target_returns, 
                n_factors=50,
                use_genetic=use_genetic
            )
            all_factors.update(generated_factors)
            if verbose:
                print(f"   生成因子: {len(generated_factors)} 个")
        
        if verbose:
            print(f"\n📊 总因子数量: {len(all_factors)}")
            print("\n📈 评估因子...")
        
        evaluations = self.evaluator.evaluate_multiple_factors(
            all_factors, df['close']
        )
        
        if verbose:
            print(f"   完成评估: {len(evaluations)} 个因子")
        
        filtered = self.evaluator.filter_factors(
            evaluations,
            min_ic=self.min_ic,
            min_ir=self.min_ir,
            max_p_value=0.1
        )
        
        if verbose:
            print(f"   通过筛选: {len(filtered)} 个因子")
        
        filtered_factors = {e.name: all_factors[e.name] for e in filtered 
                          if e.name in all_factors}
        
        selected_names = self.evaluator.select_uncorrelated_factors(
            filtered_factors,
            filtered,
            max_corr=self.max_corr,
            max_factors=max_factors
        )
        
        if verbose:
            print(f"   去相关后: {len(selected_names)} 个因子")
        
        weights = self._calculate_factor_weights(
            {name: all_factors[name] for name in selected_names if name in all_factors},
            [e for e in filtered if e.name in selected_names]
        )
        
        selected_factors = {name: all_factors[name] for name in selected_names 
                          if name in all_factors}
        corr_matrix = self.evaluator.calculate_factor_correlation(selected_factors)
        
        if verbose:
            print("\n✅ 因子挖掘完成！")
            print(f"   最终选择: {len(selected_names)} 个因子")
            self._print_top_factors(filtered[:10])
        
        return MiningResult(
            all_factors=all_factors,
            evaluations=evaluations,
            selected_factors=selected_names,
            factor_weights=weights,
            correlation_matrix=corr_matrix
        )
    
    def _calculate_library_factors(self, df: pd.DataFrame) -> Dict[str, pd.Series]:
        """从因子库计算所有因子"""
        factors = {}
        
        for name in self.library.list_factors():
            try:
                factor = self.library.calculate_factor(df, name)
                factors[name] = factor
            except Exception as e:
                pass
        
        return factors
    
    def _calculate_factor_weights(self, factors: Dict[str, pd.Series],
                                  evaluations: List[FactorEvaluation]) -> Dict[str, float]:
        """
        计算因子权重（基于IR）
        
        Args:
            factors: 因子字典
            evaluations: 因子评估结果
        
        Returns:
            因子权重字典
        """
        weights = {}
        
        ir_values = {e.name: abs(e.ir) for e in evaluations if e.name in factors}
        total_ir = sum(ir_values.values())
        
        if total_ir > 0:
            for name, ir in ir_values.items():
                weights[name] = ir / total_ir
        else:
            n = len(factors)
            for name in factors:
                weights[name] = 1.0 / n if n > 0 else 0
        
        return weights
    
    def _print_top_factors(self, evaluations: List[FactorEvaluation]):
        """打印Top因子"""
        print("\n📋 Top 10 因子:")
        print("-" * 80)
        print(f"{'排名':<4} {'因子名称':<30} {'IC均值':<10} {'IR':<10} {'IC>0占比':<10}")
        print("-" * 80)
        
        for i, e in enumerate(evaluations[:10], 1):
            print(f"{i:<4} {e.name:<30} {e.ic_mean:>8.4f}  {e.ir:>8.4f}  {e.ic_positive_ratio:>8.2%}")
    
    def create_composite_factor(self, factors: Dict[str, pd.Series],
                                weights: Dict[str, float],
                                method: str = 'weighted') -> pd.Series:
        """
        创建复合因子
        
        Args:
            factors: 因子字典
            weights: 因子权重
            method: 组合方法 ('weighted', 'equal', 'rank_weighted')
        
        Returns:
            复合因子
        """
        factor_df = pd.DataFrame(factors)
        
        standardized = (factor_df - factor_df.mean()) / (factor_df.std() + 1e-10)
        
        if method == 'weighted':
            composite = sum(standardized[name] * weights.get(name, 0) 
                          for name in standardized.columns)
        
        elif method == 'equal':
            composite = standardized.mean(axis=1)
        
        elif method == 'rank_weighted':
            ranked = factor_df.rank(pct=True)
            composite = sum(ranked[name] * weights.get(name, 0) 
                          for name in ranked.columns)
        
        else:
            raise ValueError(f"未知组合方法: {method}")
        
        return composite
    
    def backtest_factor(self, factor: pd.Series, prices: pd.Series,
                       n_groups: int = 5) -> Dict:
        """
        因子分层回测
        
        Args:
            factor: 因子值
            prices: 价格序列
            n_groups: 分层数量
        
        Returns:
            回测结果
        """
        returns = prices.pct_change(self.holding_period).shift(-self.holding_period)
        
        valid_idx = factor.notna() & returns.notna()
        factor_valid = factor[valid_idx]
        returns_valid = returns[valid_idx]
        
        try:
            groups = pd.qcut(factor_valid, n_groups, labels=range(1, n_groups + 1),
                           duplicates='drop')
        except ValueError:
            groups = pd.cut(factor_valid, n_groups, labels=range(1, n_groups + 1),
                          duplicates='drop')
        
        group_returns = returns_valid.groupby(groups).agg(['mean', 'std', 'count'])
        
        long_returns = returns_valid[groups == n_groups]
        short_returns = returns_valid[groups == 1]
        long_short_returns = long_returns.mean() - short_returns.mean()
        
        cumulative_returns = {}
        for g in range(1, n_groups + 1):
            group_mask = groups == g
            group_ret = returns_valid[group_mask]
            cumulative_returns[f'Q{g}'] = (1 + group_ret).cumprod()
        
        return {
            'group_returns': group_returns,
            'long_short_return': long_short_returns,
            'cumulative_returns': cumulative_returns,
            'long_group': n_groups,
            'short_group': 1
        }
