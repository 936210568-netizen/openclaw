# 📈 量化回测系统 + 多因子挖掘

一个完整的量化交易回测框架，支持**多因子自动挖掘、自动回测、自动调参**，适用于10万资金量级的量化交易策略研究。

## 🌟 功能特性

### 📊 多因子挖掘系统（新增）
- **因子库**：35+ 预定义因子（动量、波动率、技术、成交量、统计等）
- **因子生成器**：自动生成变换因子、组合因子
- **遗传算法挖掘**：使用遗传编程自动发现新因子
- **因子评估**：IC/IR分析、分层回测、相关性分析
- **因子筛选**：自动筛选有效因子、去相关性处理

### ⚙️ 自动调参系统（新增）
- **网格搜索**：遍历参数空间找最优
- **遗传算法优化**：智能搜索最优参数
- **滚动窗口优化**：Walk-Forward防止过拟合
- **参数敏感性分析**：评估参数稳定性

### 📈 交易策略
- 双均线策略（金叉死叉）
- 均值回归策略（布林带+RSI）
- 动量策略（价格动量+成交量）
- **单因子策略**（新增）
- **多因子组合策略**（新增）
- **自适应因子策略**（新增）
  
### 🔧 专业回测引擎
- 事件驱动架构
- 真实交易成本模拟（佣金、滑点、印花税）
- 完整的绩效分析指标
  
### 📁 数据支持
- 基于AKShare获取A股数据
- 支持沪深300ETF等品种
- 自动计算30+种技术指标
  
### 📄 可视化报告
- 精美的HTML交互式报告
- 资金曲线、回撤曲线
- 月度收益热力图
- **因子挖掘报告**（新增）
- 多策略对比分析

## 📦 安装

```bash
# 安装依赖
pip install -r requirements.txt
```

## 🚀 快速开始

### 1. 传统策略回测

```bash
# 运行所有策略
python3 main.py

# 下载最新数据
python3 main.py --download

# 运行指定策略
python3 main.py --strategy dual_ma
python3 main.py --strategy mean_reversion
python3 main.py --strategy momentum
```

### 2. 多因子挖掘（新增）

```bash
# 完整流水线：因子挖掘 -> 回测 -> 调参
python3 factor_mining.py

# 快速因子扫描
python3 factor_mining.py --mode quick

# 因子评估与回测
python3 factor_mining.py --mode evaluate

# 使用遗传算法挖掘因子
python3 factor_mining.py --genetic

# 指定优化方法
python3 factor_mining.py --optimize walk_forward  # 滚动窗口优化（默认）
python3 factor_mining.py --optimize grid          # 网格搜索
python3 factor_mining.py --optimize genetic       # 遗传算法
```

### 3. 自定义参数

```bash
# 设置初始资金为20万
python3 main.py --capital 200000

# 因子持有期设为10天
python3 factor_mining.py --holding-period 10

# 选择Top 20因子
python3 factor_mining.py --n-factors 20
```

## 📊 回测结果示例

基于2021-2026年沪深300ETF数据，10万初始资金：

| 策略 | 总收益 | 年化收益 | 夏普比率 | 最大回撤 | 胜率 |
|------|--------|----------|----------|----------|------|
| 双均线(5,20) | -15.54% | -3.33% | -0.49 | 29.73% | 20.9% |
| 双均线(10,30) | -1.28% | -0.26% | -0.23 | 17.48% | 36.4% |
| 均值回归 | **+21.54%** | **+3.98%** | **0.20** | **9.89%** | **92.9%** |
| 动量策略 | -7.78% | -1.61% | -0.51 | 20.89% | 31.6% |

> 注：均值回归策略在震荡市表现最佳

## 📁 项目结构

```
workspace/
├── main.py                     # 传统策略回测入口
├── factor_mining.py            # 多因子挖掘入口（新增）
├── requirements.txt            # 依赖配置
├── quant_backtest/            
│   ├── data/                   # 数据模块
│   │   ├── data_fetcher.py    # 数据获取（AKShare）
│   │   └── data_processor.py  # 技术指标计算
│   ├── engine/                 # 回测引擎
│   │   ├── backtest_engine.py # 回测核心
│   │   ├── portfolio.py       # 组合管理
│   │   └── performance.py     # 绩效分析
│   ├── factors/                # 因子模块（新增）
│   │   ├── factor_library.py  # 因子库（35+预定义因子）
│   │   ├── factor_generator.py # 因子生成器
│   │   ├── factor_evaluator.py # 因子评估（IC/IR）
│   │   └── factor_miner.py    # 因子挖掘器
│   ├── optimization/           # 自动调参模块（新增）
│   │   ├── grid_search.py     # 网格搜索
│   │   ├── genetic_optimizer.py # 遗传算法
│   │   └── walk_forward.py    # 滚动窗口优化
│   ├── pipeline/               # 自动化流水线（新增）
│   │   ├── auto_pipeline.py   # 完整流水线
│   │   └── factor_backtest_pipeline.py # 因子回测流水线
│   ├── strategies/             # 交易策略
│   │   ├── base_strategy.py   # 策略基类
│   │   ├── dual_ma_strategy.py      # 双均线
│   │   ├── mean_reversion_strategy.py # 均值回归
│   │   ├── momentum_strategy.py      # 动量
│   │   └── factor_strategy.py # 因子策略（新增）
│   ├── reports/                # 报告生成
│   │   ├── html_report.py     # HTML报告
│   │   └── factor_report.py   # 因子挖掘报告（新增）
│   └── utils/                  # 工具函数
├── data/                       # 数据目录
│   └── hs300_etf.csv          # 沪深300ETF数据
└── reports/                    # 报告输出目录
    ├── backtest_report_*.html # 策略回测报告
    ├── factor_mining_report_*.html # 因子挖掘报告（新增）
    └── strategy_comparison_*.html # 对比报告
```

## 🎯 策略说明

### 传统策略

#### 1. 双均线策略 (DualMAStrategy)
- **买入信号**: 短期均线上穿长期均线（金叉）
- **卖出信号**: 短期均线下穿长期均线（死叉）
- **参数**: 短期周期(5/10)、长期周期(20/30)

#### 2. 均值回归策略 (MeanReversionStrategy)
- **买入信号**: 价格触及布林带下轨 + RSI超卖
- **卖出信号**: 价格触及布林带上轨 + RSI超买
- **风控**: 5%止损、8%止盈

#### 3. 动量策略 (MomentumStrategy)
- **买入信号**: 动量指标 > 3% + 放量确认
- **卖出信号**: 动量反转 或 触发移动止损(5%)

### 因子策略（新增）

#### 4. 单因子策略 (FactorStrategy)
- 基于单个因子的分位数进行交易
- 因子值高于阈值买入，低于阈值卖出
- 支持持有期控制

#### 5. 多因子组合策略 (MultiFactorStrategy)
- 综合多个因子的加权得分
- 自动标准化和去相关处理
- 支持再平衡频率设置

#### 6. 自适应因子策略 (AdaptiveFactorStrategy)
- 根据最近表现动态调整因子权重
- 使用滚动IC自适应分配权重

## ⚙️ 交易成本设置

模拟真实A股交易成本：
- **佣金**: 万三（最低5元）
- **印花税**: 千一（仅卖出）
- **滑点**: 0.1%

## 📈 绩效指标

系统计算以下专业指标：
- 总收益率 / 年化收益率
- 夏普比率 / 索提诺比率 / 卡玛比率
- 最大回撤 / 回撤持续天数
- 胜率 / 盈亏比
- 年化波动率
- 月度收益分析

## 🔧 扩展开发

### 添加新因子

在因子库中注册：

```python
from quant_backtest.factors import FactorLibrary

library = FactorLibrary()
library.register(
    name="my_factor",
    category="custom",
    description="我的自定义因子",
    formula=lambda df, **p: df['close'].pct_change(p.get('period', 10)),
    params={'period': 10},
    direction=1  # 1: 因子越大越好, -1: 反向
)
```

### 添加新策略

继承`BaseStrategy`基类：

```python
from quant_backtest.strategies import BaseStrategy

class MyStrategy(BaseStrategy):
    def __init__(self):
        super().__init__(name="我的策略")
    
    def generate_signals(self, context):
        signals = []
        if your_buy_condition:
            signals.append({
                'action': 'buy',
                'position_size': 0.9,
                'reason': '买入原因'
            })
        return signals
```

### 自定义优化器

```python
from quant_backtest.optimization import GeneticOptimizer

optimizer = GeneticOptimizer(
    population_size=50,
    mutation_rate=0.1
)
optimizer.set_param_space({
    'period': {'type': 'int', 'low': 5, 'high': 30},
    'threshold': {'type': 'float', 'low': 0.01, 'high': 0.1}
})
result = optimizer.optimize(eval_func, n_iterations=50)
```

## 📝 注意事项

1. **数据获取**: 首次运行需要下载数据（约需要3秒）
2. **网络要求**: AKShare需要访问互联网
3. **资金量**: 适合10万~100万资金量级
4. **回测局限**: 历史回测不代表未来收益

## 📜 许可证

MIT License

## 🙏 致谢

- [AKShare](https://github.com/akfamily/akshare) - 开源财经数据接口
- [ECharts](https://echarts.apache.org/) - 可视化图表库
