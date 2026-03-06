"""
工具函数
"""

from typing import Union
import numpy as np


def format_number(value: Union[int, float], decimals: int = 2) -> str:
    """格式化数字"""
    if isinstance(value, (int, np.integer)):
        return f"{value:,}"
    return f"{value:,.{decimals}f}"


def format_percentage(value: float, decimals: int = 2) -> str:
    """格式化百分比"""
    return f"{value * 100:.{decimals}f}%"


def format_currency(value: float, symbol: str = "¥") -> str:
    """格式化货币"""
    return f"{symbol}{value:,.2f}"


def calculate_cagr(start_value: float, end_value: float, years: float) -> float:
    """计算复合年化增长率"""
    if start_value <= 0 or years <= 0:
        return 0.0
    return (end_value / start_value) ** (1 / years) - 1


def calculate_max_consecutive_wins(results: list) -> int:
    """计算最大连续盈利次数"""
    max_wins = 0
    current_wins = 0
    for r in results:
        if r > 0:
            current_wins += 1
            max_wins = max(max_wins, current_wins)
        else:
            current_wins = 0
    return max_wins


def calculate_max_consecutive_losses(results: list) -> int:
    """计算最大连续亏损次数"""
    max_losses = 0
    current_losses = 0
    for r in results:
        if r <= 0:
            current_losses += 1
            max_losses = max(max_losses, current_losses)
        else:
            current_losses = 0
    return max_losses
