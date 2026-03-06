#!/usr/bin/env python3
"""
多因子挖掘系统主程序

自动化因子挖掘、回测、调参的完整流水线

使用方法:
    python factor_mining.py                    # 运行完整流水线
    python factor_mining.py --quick            # 快速因子扫描
    python factor_mining.py --no-genetic       # 不使用遗传算法
    python factor_mining.py --optimize grid    # 使用网格搜索优化
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import numpy as np

from quant_backtest.data import DataFetcher, DataProcessor
from quant_backtest.factors import FactorLibrary, FactorMiner, FactorEvaluator
from quant_backtest.pipeline import AutoPipeline, FactorBacktestPipeline
from quant_backtest.reports import HTMLReportGenerator, FactorReportGenerator


def load_data(data_dir: str = "./data", download: bool = False) -> pd.DataFrame:
    """加载数据"""
    data_path = Path(data_dir) / "hs300_etf.csv"
    
    if not data_path.exists() or download:
        print("📥 下载数据...")
        fetcher = DataFetcher(data_dir=data_dir)
        from datetime import timedelta
        end_date = datetime.now().strftime("%Y%m%d")
        start_date = (datetime.now() - timedelta(days=5*365)).strftime("%Y%m%d")
        df = fetcher.download_and_save("510300", start_date, end_date, "hs300_etf.csv")
    else:
        print(f"📂 加载本地数据: {data_path}")
        df = pd.read_csv(data_path, parse_dates=['date'], index_col='date')
    
    processor = DataProcessor()
    df = processor.add_all_indicators(df)
    
    print(f"✅ 数据加载完成: {len(df)} 条记录")
    return df


def run_full_pipeline(df: pd.DataFrame, args) -> dict:
    """运行完整的因子挖掘流水线"""
    pipeline = AutoPipeline(
        initial_capital=args.capital,
        holding_period=args.holding_period,
        n_top_factors=args.n_factors,
        optimize_method=args.optimize,
        verbose=True
    )
    
    result = pipeline.run(
        df,
        use_library=True,
        use_generator=True,
        use_genetic=args.genetic,
        run_optimization=args.run_optimize
    )
    
    reporter = FactorReportGenerator(output_dir=args.output_dir)
    report_path = reporter.generate_factor_mining_report(result)
    print(f"\n📄 因子挖掘报告已生成: {report_path}")
    
    return result


def run_quick_scan(df: pd.DataFrame, args) -> pd.DataFrame:
    """运行快速因子扫描"""
    print("\n" + "=" * 60)
    print("🔍 快速因子扫描")
    print("=" * 60)
    
    pipeline = FactorBacktestPipeline(
        initial_capital=args.capital,
        holding_period=args.holding_period
    )
    
    results = pipeline.quick_scan(df)
    
    print("\n📊 因子扫描结果:")
    print("-" * 80)
    print(results.to_string(index=False))
    print("-" * 80)
    
    return results


def run_factor_evaluation(df: pd.DataFrame, args) -> None:
    """运行因子评估"""
    print("\n" + "=" * 60)
    print("📈 因子评估与回测")
    print("=" * 60)
    
    pipeline = FactorBacktestPipeline(
        initial_capital=args.capital,
        holding_period=args.holding_period
    )
    
    results = pipeline.batch_evaluate(df, top_n=15)
    
    print("\n📊 因子评估排名:")
    print("-" * 100)
    for _, row in results.iterrows():
        print(f"  {row['因子名称']:<25} | IC={row['IC均值']:<8} | IR={row['IR']:<8} | "
              f"收益={row['回测收益']:<10} | 夏普={row['夏普比率']:<8}")
    print("-" * 100)
    
    print("\n🔧 创建优化策略...")
    strategy, info = pipeline.create_optimized_strategy(df, n_factors=5)
    
    print(f"   使用因子: {info['factors']}")
    print(f"   因子权重: {info['weights']}")
    
    from quant_backtest.engine import BacktestEngine
    
    engine = BacktestEngine(
        initial_capital=args.capital,
        commission_rate=0.0003,
        slippage=0.001
    )
    engine.set_data(df)
    engine.set_strategy(strategy)
    
    result = engine.run()
    engine.print_summary()
    
    reporter = HTMLReportGenerator(output_dir=args.output_dir)
    report_path = reporter.generate_report(result)
    print(f"\n📄 回测报告已生成: {report_path}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="多因子挖掘系统 - 自动化因子研究与回测",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        '--mode', '-m',
        type=str,
        choices=['full', 'quick', 'evaluate'],
        default='full',
        help='运行模式: full(完整流水线), quick(快速扫描), evaluate(评估回测)'
    )
    
    parser.add_argument(
        '--capital', '-c',
        type=float,
        default=100000.0,
        help='初始资金 (默认: 100000)'
    )
    
    parser.add_argument(
        '--holding-period', '-hp',
        type=int,
        default=5,
        help='因子持有期 (默认: 5天)'
    )
    
    parser.add_argument(
        '--n-factors', '-n',
        type=int,
        default=10,
        help='选择的因子数量 (默认: 10)'
    )
    
    parser.add_argument(
        '--genetic', '-g',
        action='store_true',
        default=False,
        help='使用遗传算法挖掘因子'
    )
    
    parser.add_argument(
        '--no-optimize',
        action='store_true',
        default=False,
        help='不运行参数优化'
    )
    
    parser.add_argument(
        '--optimize', '-o',
        type=str,
        choices=['grid', 'genetic', 'walk_forward'],
        default='walk_forward',
        help='优化方法 (默认: walk_forward)'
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
        '--output-dir',
        type=str,
        default='./reports',
        help='报告输出目录 (默认: ./reports)'
    )
    
    args = parser.parse_args()
    args.run_optimize = not args.no_optimize
    
    print("\n" + "=" * 70)
    print("    🔬 多因子挖掘系统 v1.0")
    print("    自动化因子挖掘 | 智能回测 | 参数优化")
    print("=" * 70)
    
    try:
        df = load_data(args.data_dir, args.download)
        
        if args.mode == 'full':
            run_full_pipeline(df, args)
        elif args.mode == 'quick':
            run_quick_scan(df, args)
        elif args.mode == 'evaluate':
            run_factor_evaluation(df, args)
        
        print("\n" + "=" * 70)
        print("✅ 执行完成!")
        print("=" * 70 + "\n")
        
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
