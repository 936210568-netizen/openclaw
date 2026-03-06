"""
因子评估模块

评估指标：
- IC (Information Coefficient): 因子与未来收益的相关系数
- IR (Information Ratio): IC均值/IC标准差
- 因子收益：分层回测收益
- 因子稳定性：IC时序分析
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field
from scipy import stats


@dataclass
class FactorEvaluation:
    """因子评估结果"""
    name: str
    ic_mean: float
    ic_std: float
    ir: float
    ic_positive_ratio: float
    t_stat: float
    p_value: float
    annual_return: float
    sharpe_ratio: float
    max_drawdown: float
    turnover: float
    ic_series: pd.Series = field(default_factory=pd.Series)
    quantile_returns: pd.DataFrame = field(default_factory=pd.DataFrame)


class FactorEvaluator:
    """
    因子评估器
    
    提供全面的因子评估功能
    """
    
    def __init__(self, holding_period: int = 5, n_quantiles: int = 5):
        """
        初始化评估器
        
        Args:
            holding_period: 持有期（用于计算未来收益）
            n_quantiles: 分层数量
        """
        self.holding_period = holding_period
        self.n_quantiles = n_quantiles
    
    def calculate_forward_returns(self, prices: pd.Series, 
                                  period: int = None) -> pd.Series:
        """计算未来收益率"""
        period = period or self.holding_period
        return prices.shift(-period) / prices - 1
    
    def calculate_ic(self, factor: pd.Series, returns: pd.Series) -> float:
        """计算单期IC"""
        valid_idx = factor.notna() & returns.notna()
        if valid_idx.sum() < 10:
            return np.nan
        return factor[valid_idx].corr(returns[valid_idx])
    
    def calculate_rank_ic(self, factor: pd.Series, returns: pd.Series) -> float:
        """计算Rank IC（Spearman相关系数）"""
        valid_idx = factor.notna() & returns.notna()
        if valid_idx.sum() < 10:
            return np.nan
        return factor[valid_idx].corr(returns[valid_idx], method='spearman')
    
    def calculate_ic_series(self, factor: pd.Series, prices: pd.Series,
                           window: int = 20) -> pd.Series:
        """
        计算滚动IC序列
        
        Args:
            factor: 因子值
            prices: 价格序列
            window: 滚动窗口
        
        Returns:
            IC时间序列
        """
        returns = self.calculate_forward_returns(prices)
        
        ic_list = []
        dates = []
        
        for i in range(window, len(factor) - self.holding_period):
            start = i - window
            end = i
            
            f = factor.iloc[start:end]
            r = returns.iloc[start:end]
            
            ic = self.calculate_ic(f, r)
            ic_list.append(ic)
            dates.append(factor.index[i])
        
        return pd.Series(ic_list, index=dates)
    
    def calculate_quantile_returns(self, factor: pd.Series, 
                                   returns: pd.Series) -> pd.DataFrame:
        """
        计算分层收益
        
        Args:
            factor: 因子值
            returns: 未来收益率
        
        Returns:
            各分位数组的平均收益
        """
        valid_idx = factor.notna() & returns.notna()
        factor_valid = factor[valid_idx]
        returns_valid = returns[valid_idx]
        
        try:
            quantiles = pd.qcut(factor_valid, self.n_quantiles, 
                               labels=range(1, self.n_quantiles + 1),
                               duplicates='drop')
        except ValueError:
            quantiles = pd.cut(factor_valid, self.n_quantiles,
                              labels=range(1, self.n_quantiles + 1),
                              duplicates='drop')
        
        quantile_returns = returns_valid.groupby(quantiles).mean()
        
        return quantile_returns.to_frame('mean_return')
    
    def calculate_factor_turnover(self, factor: pd.Series, 
                                  top_pct: float = 0.2) -> float:
        """
        计算因子换手率
        
        Args:
            factor: 因子值
            top_pct: 顶部百分比
        
        Returns:
            平均换手率
        """
        factor = factor.dropna()
        n_top = int(len(factor) * top_pct)
        
        turnovers = []
        
        for i in range(1, len(factor) - 1):
            today_top = set(factor.iloc[max(0, i-20):i].nlargest(n_top).index)
            yesterday_top = set(factor.iloc[max(0, i-21):i-1].nlargest(n_top).index)
            
            if len(today_top) > 0 and len(yesterday_top) > 0:
                overlap = len(today_top & yesterday_top)
                turnover = 1 - overlap / max(len(today_top), len(yesterday_top))
                turnovers.append(turnover)
        
        return np.mean(turnovers) if turnovers else 0
    
    def evaluate_factor(self, factor: pd.Series, prices: pd.Series,
                       name: str = "factor") -> FactorEvaluation:
        """
        全面评估单个因子
        
        Args:
            factor: 因子值
            prices: 价格序列
            name: 因子名称
        
        Returns:
            因子评估结果
        """
        factor = factor.replace([np.inf, -np.inf], np.nan)
        
        returns = self.calculate_forward_returns(prices)
        
        ic_series = self.calculate_ic_series(factor, prices)
        ic_series = ic_series.dropna()
        
        if len(ic_series) < 10:
            return FactorEvaluation(
                name=name, ic_mean=0, ic_std=0, ir=0,
                ic_positive_ratio=0, t_stat=0, p_value=1,
                annual_return=0, sharpe_ratio=0, max_drawdown=0, turnover=0
            )
        
        ic_mean = ic_series.mean()
        ic_std = ic_series.std()
        ir = ic_mean / ic_std if ic_std > 0 else 0
        ic_positive_ratio = (ic_series > 0).mean()
        
        t_stat, p_value = stats.ttest_1samp(ic_series.dropna(), 0)
        
        quantile_returns = self.calculate_quantile_returns(factor, returns)
        
        if len(quantile_returns) >= 2:
            long_short_return = (quantile_returns.iloc[-1] - quantile_returns.iloc[0])['mean_return']
        else:
            long_short_return = 0
        
        annual_return = long_short_return * 252 / self.holding_period
        
        cumulative = (1 + quantile_returns['mean_return'].iloc[-1:].values[0] 
                     if len(quantile_returns) > 0 else 0)
        
        turnover = self.calculate_factor_turnover(factor)
        
        sharpe = ir * np.sqrt(252 / self.holding_period) if ir else 0
        
        max_dd = self._calculate_ic_drawdown(ic_series)
        
        return FactorEvaluation(
            name=name,
            ic_mean=ic_mean,
            ic_std=ic_std,
            ir=ir,
            ic_positive_ratio=ic_positive_ratio,
            t_stat=t_stat,
            p_value=p_value,
            annual_return=annual_return,
            sharpe_ratio=sharpe,
            max_drawdown=max_dd,
            turnover=turnover,
            ic_series=ic_series,
            quantile_returns=quantile_returns
        )
    
    def _calculate_ic_drawdown(self, ic_series: pd.Series) -> float:
        """计算IC累积曲线的最大回撤"""
        cumsum = ic_series.cumsum()
        running_max = cumsum.expanding().max()
        drawdown = cumsum - running_max
        return abs(drawdown.min()) if len(drawdown) > 0 else 0
    
    def evaluate_multiple_factors(self, factors: Dict[str, pd.Series],
                                  prices: pd.Series) -> List[FactorEvaluation]:
        """
        评估多个因子
        
        Args:
            factors: 因子字典 {名称: 因子值}
            prices: 价格序列
        
        Returns:
            评估结果列表，按IR排序
        """
        results = []
        
        for name, factor in factors.items():
            try:
                eval_result = self.evaluate_factor(factor, prices, name)
                results.append(eval_result)
            except Exception as e:
                print(f"评估因子 {name} 失败: {e}")
        
        results.sort(key=lambda x: -abs(x.ir))
        
        return results
    
    def filter_factors(self, evaluations: List[FactorEvaluation],
                      min_ic: float = 0.02,
                      min_ir: float = 0.3,
                      max_p_value: float = 0.1,
                      max_turnover: float = 0.5) -> List[FactorEvaluation]:
        """
        筛选有效因子
        
        Args:
            evaluations: 因子评估结果列表
            min_ic: 最小IC绝对值
            min_ir: 最小IR绝对值
            max_p_value: 最大p值
            max_turnover: 最大换手率
        
        Returns:
            筛选后的因子列表
        """
        filtered = []
        
        for eval_result in evaluations:
            if (abs(eval_result.ic_mean) >= min_ic and
                abs(eval_result.ir) >= min_ir and
                eval_result.p_value <= max_p_value and
                eval_result.turnover <= max_turnover):
                filtered.append(eval_result)
        
        return filtered
    
    def calculate_factor_correlation(self, factors: Dict[str, pd.Series]) -> pd.DataFrame:
        """
        计算因子间相关性
        
        Args:
            factors: 因子字典
        
        Returns:
            相关性矩阵
        """
        factor_df = pd.DataFrame(factors)
        return factor_df.corr()
    
    def select_uncorrelated_factors(self, factors: Dict[str, pd.Series],
                                   evaluations: List[FactorEvaluation],
                                   max_corr: float = 0.7,
                                   max_factors: int = 10) -> List[str]:
        """
        选择低相关性的因子
        
        Args:
            factors: 因子字典
            evaluations: 因子评估结果
            max_corr: 最大允许相关性
            max_factors: 最大因子数量
        
        Returns:
            选中的因子名称列表
        """
        sorted_evals = sorted(evaluations, key=lambda x: -abs(x.ir))
        
        selected = []
        factor_df = pd.DataFrame({e.name: factors[e.name] for e in sorted_evals 
                                 if e.name in factors})
        
        for eval_result in sorted_evals:
            if len(selected) >= max_factors:
                break
            
            name = eval_result.name
            if name not in factor_df.columns:
                continue
            
            is_uncorrelated = True
            for selected_name in selected:
                if selected_name in factor_df.columns:
                    corr = factor_df[name].corr(factor_df[selected_name])
                    if abs(corr) > max_corr:
                        is_uncorrelated = False
                        break
            
            if is_uncorrelated:
                selected.append(name)
        
        return selected
    
    def get_evaluation_summary(self, evaluations: List[FactorEvaluation]) -> pd.DataFrame:
        """
        获取评估结果汇总表
        
        Args:
            evaluations: 评估结果列表
        
        Returns:
            汇总DataFrame
        """
        data = []
        for e in evaluations:
            data.append({
                '因子名称': e.name,
                'IC均值': f"{e.ic_mean:.4f}",
                'IC标准差': f"{e.ic_std:.4f}",
                'IR': f"{e.ir:.4f}",
                'IC>0占比': f"{e.ic_positive_ratio:.2%}",
                't统计量': f"{e.t_stat:.2f}",
                'p值': f"{e.p_value:.4f}",
                '年化收益': f"{e.annual_return:.2%}",
                '换手率': f"{e.turnover:.2%}"
            })
        
        return pd.DataFrame(data)
