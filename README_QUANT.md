# 📈 量化回测系统

一个完整的量化交易回测框架，适用于10万资金量级的量化交易策略研究。

## 🌟 功能特性

- **多种交易策略**
  - 双均线策略（金叉死叉）
  - 均值回归策略（布林带+RSI）
  - 动量策略（价格动量+成交量）
  
- **专业回测引擎**
  - 事件驱动架构
  - 真实交易成本模拟（佣金、滑点、印花税）
  - 完整的绩效分析指标
  
- **数据支持**
  - 基于AKShare获取A股数据
  - 支持沪深300ETF等品种
  - 自动计算30+种技术指标
  
- **可视化报告**
  - 精美的HTML交互式报告
  - 资金曲线、回撤曲线
  - 月度收益热力图
  - 多策略对比分析

## 📦 安装

```bash
# 安装依赖
pip install -r requirements.txt
```

## 🚀 快速开始

### 运行所有策略回测

```bash
python3 main.py
```

### 下载最新数据并回测

```bash
python3 main.py --download
```

### 运行指定策略

```bash
# 双均线策略
python3 main.py --strategy dual_ma

# 均值回归策略
python3 main.py --strategy mean_reversion

# 动量策略
python3 main.py --strategy momentum
```

### 自定义参数

```bash
# 设置初始资金为20万
python3 main.py --capital 200000

# 指定数据目录
python3 main.py --data-dir ./my_data

# 指定报告输出目录
python3 main.py --output-dir ./my_reports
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
├── main.py                     # 主程序入口
├── requirements.txt            # 依赖配置
├── quant_backtest/            
│   ├── data/                   # 数据模块
│   │   ├── data_fetcher.py    # 数据获取（AKShare）
│   │   └── data_processor.py  # 技术指标计算
│   ├── engine/                 # 回测引擎
│   │   ├── backtest_engine.py # 回测核心
│   │   ├── portfolio.py       # 组合管理
│   │   └── performance.py     # 绩效分析
│   ├── strategies/             # 交易策略
│   │   ├── base_strategy.py   # 策略基类
│   │   ├── dual_ma_strategy.py      # 双均线
│   │   ├── mean_reversion_strategy.py # 均值回归
│   │   └── momentum_strategy.py      # 动量
│   ├── reports/                # 报告生成
│   │   └── html_report.py     # HTML报告
│   └── utils/                  # 工具函数
├── data/                       # 数据目录
│   └── hs300_etf.csv          # 沪深300ETF数据
└── reports/                    # 报告输出目录
    ├── backtest_report_*.html # 单策略报告
    └── strategy_comparison_*.html # 对比报告
```

## 🎯 策略说明

### 1. 双均线策略 (DualMAStrategy)

经典的趋势跟踪策略：
- **买入信号**: 短期均线上穿长期均线（金叉）
- **卖出信号**: 短期均线下穿长期均线（死叉）
- **参数**: 短期周期(5/10)、长期周期(20/30)

### 2. 均值回归策略 (MeanReversionStrategy)

基于布林带的反转策略：
- **买入信号**: 价格触及布林带下轨 + RSI超卖
- **卖出信号**: 价格触及布林带上轨 + RSI超买
- **风控**: 5%止损、8%止盈

### 3. 动量策略 (MomentumStrategy)

追涨杀跌的趋势策略：
- **买入信号**: 动量指标 > 3% + 放量确认
- **卖出信号**: 动量反转 或 触发移动止损(5%)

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

### 添加新策略

继承`BaseStrategy`基类：

```python
from quant_backtest.strategies import BaseStrategy

class MyStrategy(BaseStrategy):
    def __init__(self):
        super().__init__(name="我的策略")
    
    def generate_signals(self, context):
        signals = []
        row = context['row']
        
        if your_buy_condition:
            signals.append({
                'action': 'buy',
                'position_size': 0.9,
                'reason': '买入原因'
            })
        
        return signals
```

### 添加新指标

在`DataProcessor`中添加：

```python
@staticmethod
def calculate_my_indicator(df, params):
    result = df.copy()
    # 计算逻辑
    result['my_indicator'] = ...
    return result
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
