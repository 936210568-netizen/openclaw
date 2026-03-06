#!/usr/bin/env python3
"""
量化回测系统主程序

适用于10万资金的量化交易回测框架
支持多种策略：双均线、均值回归、动量策略

使用方法：
    python main.py                    # 运行所有策略回测
    python main.py --strategy dual_ma # 运行指定策略
    python main.py --download         # 下载最新数据
"""

import argparse
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

from quant_backtest.data import DataFetcher, DataProcessor
from quant_backtest.engine import BacktestEngine
from quant_backtest.strategies import (
    DualMAStrategy,
    MeanReversionStrategy,
    MomentumStrategy,
)
from quant_backtest.reports import HTMLReportGenerator


def download_data(data_dir: str = "./data", years: int = 5) -> pd.DataFrame:
    """
    下载沪深300ETF数据
    
    Args:
        data_dir: 数据保存目录
        years: 下载年数
    
    Returns:
        下载的数据DataFrame
    """
    print("=" * 60)
    print("📥 开始下载数据...")
    print("=" * 60)
    
    fetcher = DataFetcher(data_dir=data_dir)
    
    end_date = datetime.now().strftime("%Y%m%d")
    start_date = (datetime.now() - timedelta(days=years*365)).strftime("%Y%m%d")
    
    print(f"下载沪深300ETF(510300)数据: {start_date} ~ {end_date}")
    
    df = fetcher.download_and_save(
        symbol="510300",
        start_date=start_date,
        end_date=end_date,
        filename="hs300_etf.csv"
    )
    
    if df.empty:
        print("❌ 数据下载失败，请检查网络连接")
        return df
    
    print(f"✅ 数据下载完成，共 {len(df)} 条记录")
    print(f"   数据范围: {df.index[0].strftime('%Y-%m-%d')} ~ {df.index[-1].strftime('%Y-%m-%d')}")
    
    return df


def load_data(data_dir: str = "./data") -> pd.DataFrame:
    """
    加载本地数据或下载新数据
    
    Args:
        data_dir: 数据目录
    
    Returns:
        包含OHLCV和技术指标的DataFrame
    """
    data_path = Path(data_dir) / "hs300_etf.csv"
    
    if data_path.exists():
        print(f"📂 加载本地数据: {data_path}")
        df = pd.read_csv(data_path, parse_dates=['date'], index_col='date')
    else:
        print("⚠️ 本地数据不存在，开始下载...")
        df = download_data(data_dir)
        if df.empty:
            raise ValueError("无法获取数据")
    
    processor = DataProcessor()
    df = processor.add_all_indicators(df)
    
    print(f"✅ 数据加载完成: {len(df)} 条记录, {len(df.columns)} 个字段")
    
    return df


def run_single_strategy(strategy_name: str, data: pd.DataFrame, 
                        initial_capital: float = 100000.0) -> dict:
    """
    运行单个策略回测
    
    Args:
        strategy_name: 策略名称
        data: 回测数据
        initial_capital: 初始资金
    
    Returns:
        回测结果字典
    """
    strategies = {
        'dual_ma': DualMAStrategy(short_period=5, long_period=20),
        'dual_ma_10_30': DualMAStrategy(short_period=10, long_period=30),
        'mean_reversion': MeanReversionStrategy(period=20, std_dev=2.0),
        'momentum': MomentumStrategy(momentum_period=10, signal_threshold=0.03),
    }
    
    if strategy_name not in strategies:
        available = ', '.join(strategies.keys())
        raise ValueError(f"未知策略: {strategy_name}。可用策略: {available}")
    
    strategy = strategies[strategy_name]
    
    engine = BacktestEngine(
        initial_capital=initial_capital,
        commission_rate=0.0003,
        slippage=0.001
    )
    
    engine.set_data(data)
    engine.set_strategy(strategy)
    
    print(f"\n🚀 运行策略: {strategy.name}")
    print("-" * 40)
    
    results = engine.run()
    engine.print_summary()
    
    return results


def run_all_strategies(data: pd.DataFrame, initial_capital: float = 100000.0) -> list:
    """
    运行所有策略并生成对比报告
    
    Args:
        data: 回测数据
        initial_capital: 初始资金
    
    Returns:
        所有策略的回测结果列表
    """
    strategies = [
        ('dual_ma', DualMAStrategy(short_period=5, long_period=20)),
        ('dual_ma_10_30', DualMAStrategy(short_period=10, long_period=30)),
        ('mean_reversion', MeanReversionStrategy(period=20, std_dev=2.0)),
        ('momentum', MomentumStrategy(momentum_period=10, signal_threshold=0.03)),
    ]
    
    results_list = []
    
    print("\n" + "=" * 60)
    print("🎯 量化回测系统 - 多策略对比")
    print("=" * 60)
    print(f"初始资金: ¥{initial_capital:,.0f}")
    print(f"回测数据: {data.index[0].strftime('%Y-%m-%d')} ~ {data.index[-1].strftime('%Y-%m-%d')}")
    print(f"数据点数: {len(data)}")
    print("=" * 60)
    
    for name, strategy in strategies:
        engine = BacktestEngine(
            initial_capital=initial_capital,
            commission_rate=0.0003,
            slippage=0.001
        )
        
        engine.set_data(data.copy())
        engine.set_strategy(strategy)
        
        print(f"\n📊 策略: {strategy.name}")
        
        results = engine.run()
        results_list.append(results)
        
        m = results['metrics']
        print(f"   总收益: {m.total_return*100:+.2f}%  |  "
              f"年化: {m.annual_return*100:+.2f}%  |  "
              f"夏普: {m.sharpe_ratio:.2f}  |  "
              f"回撤: {m.max_drawdown*100:.2f}%  |  "
              f"胜率: {m.win_rate*100:.1f}%")
    
    return results_list


def generate_reports(results_list: list, output_dir: str = "./reports"):
    """
    生成HTML报告
    
    Args:
        results_list: 回测结果列表
        output_dir: 输出目录
    """
    print("\n" + "=" * 60)
    print("📝 生成HTML报告...")
    print("=" * 60)
    
    reporter = HTMLReportGenerator(output_dir=output_dir)
    
    for results in results_list:
        filepath = reporter.generate_report(results)
        print(f"✅ 单策略报告: {filepath}")
    
    if len(results_list) > 1:
        comparison_path = reporter.generate_comparison_report(results_list)
        print(f"✅ 策略对比报告: {comparison_path}")
    
    print("\n💡 提示: 请在浏览器中打开HTML文件查看可视化报告")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="量化回测系统 - 适用于10万资金的量化交易回测",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        '--strategy', '-s',
        type=str,
        choices=['dual_ma', 'dual_ma_10_30', 'mean_reversion', 'momentum', 'all'],
        default='all',
        help='选择回测策略 (默认: all)'
    )
    
    parser.add_argument(
        '--capital', '-c',
        type=float,
        default=100000.0,
        help='初始资金 (默认: 100000)'
    )
    
    parser.add_argument(
        '--download', '-d',
        action='store_true',
        help='下载最新数据'
    )
    
    parser.add_argument(
        '--data-dir',
        type=str,
        default='./data',
        help='数据目录 (默认: ./data)'
    )
    
    parser.add_argument(
        '--output-dir', '-o',
        type=str,
        default='./reports',
        help='报告输出目录 (默认: ./reports)'
    )
    
    args = parser.parse_args()
    
    print("\n" + "=" * 60)
    print("    📈 量化回测系统 v1.0")
    print("    适用于10万资金的量化交易策略回测")
    print("=" * 60)
    
    try:
        if args.download:
            download_data(args.data_dir)
        
        data = load_data(args.data_dir)
        
        if args.strategy == 'all':
            results_list = run_all_strategies(data, args.capital)
        else:
            results = run_single_strategy(args.strategy, data, args.capital)
            results_list = [results]
        
        generate_reports(results_list, args.output_dir)
        
        print("\n" + "=" * 60)
        print("✅ 回测完成！")
        print("=" * 60 + "\n")
        
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
