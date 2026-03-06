"""
HTML可视化报告生成模块
"""

import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import json


class HTMLReportGenerator:
    """HTML报告生成器"""
    
    def __init__(self, output_dir: str = "./reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_report(self, results: Dict, filename: str = None) -> str:
        """
        生成HTML报告
        
        Args:
            results: 回测结果字典
            filename: 输出文件名
        
        Returns:
            报告文件路径
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            strategy_name = results.get('strategy_name', 'strategy')
            filename = f"backtest_report_{strategy_name}_{timestamp}.html"
        
        html_content = self._generate_html(results)
        
        filepath = self.output_dir / filename
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return str(filepath)
    
    def generate_comparison_report(self, results_list: List[Dict], 
                                   filename: str = None) -> str:
        """生成多策略对比报告"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"strategy_comparison_{timestamp}.html"
        
        html_content = self._generate_comparison_html(results_list)
        
        filepath = self.output_dir / filename
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return str(filepath)
    
    def _generate_html(self, results: Dict) -> str:
        """生成单策略HTML报告"""
        metrics = results['metrics']
        equity_df = results['equity_curve']
        trades_df = results['trades']
        drawdown = results['drawdown']
        
        equity_data = self._prepare_chart_data(equity_df, 'total_value')
        drawdown_data = self._prepare_chart_data(drawdown)
        benchmark_data = self._prepare_benchmark_data(results)
        trades_data = self._prepare_trades_data(trades_df)
        monthly_data = self._prepare_monthly_data(results.get('monthly_returns'))
        
        return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>量化回测报告 - {results['strategy_name']}</title>
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            color: #e0e0e0;
            min-height: 100vh;
            padding: 20px;
        }}
        .container {{
            max-width: 1400px;
            margin: 0 auto;
        }}
        .header {{
            text-align: center;
            padding: 30px;
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
            margin-bottom: 25px;
            backdrop-filter: blur(10px);
        }}
        .header h1 {{
            font-size: 2.5em;
            background: linear-gradient(90deg, #00d4ff, #7b2cbf);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 10px;
        }}
        .header .subtitle {{
            color: #888;
            font-size: 1.1em;
        }}
        .metrics-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-bottom: 25px;
        }}
        .metric-card {{
            background: rgba(255,255,255,0.08);
            border-radius: 12px;
            padding: 20px;
            text-align: center;
            transition: transform 0.3s, box-shadow 0.3s;
            border: 1px solid rgba(255,255,255,0.1);
        }}
        .metric-card:hover {{
            transform: translateY(-5px);
            box-shadow: 0 10px 30px rgba(0,0,0,0.3);
        }}
        .metric-card .label {{
            font-size: 0.85em;
            color: #888;
            margin-bottom: 8px;
        }}
        .metric-card .value {{
            font-size: 1.8em;
            font-weight: bold;
        }}
        .positive {{ color: #00e676; }}
        .negative {{ color: #ff5252; }}
        .neutral {{ color: #ffd54f; }}
        .chart-container {{
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
            padding: 20px;
            margin-bottom: 25px;
            border: 1px solid rgba(255,255,255,0.1);
        }}
        .chart-title {{
            font-size: 1.3em;
            margin-bottom: 15px;
            color: #fff;
            padding-left: 10px;
            border-left: 4px solid #00d4ff;
        }}
        .chart {{
            width: 100%;
            height: 400px;
        }}
        .chart-small {{
            height: 300px;
        }}
        .two-col {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 25px;
        }}
        @media (max-width: 900px) {{
            .two-col {{
                grid-template-columns: 1fr;
            }}
        }}
        .trades-table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 15px;
        }}
        .trades-table th, .trades-table td {{
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid rgba(255,255,255,0.1);
        }}
        .trades-table th {{
            background: rgba(0,212,255,0.1);
            color: #00d4ff;
            font-weight: 600;
        }}
        .trades-table tr:hover {{
            background: rgba(255,255,255,0.05);
        }}
        .buy {{ color: #ff5252; }}
        .sell {{ color: #00e676; }}
        .summary-section {{
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
            padding: 25px;
            margin-bottom: 25px;
        }}
        .summary-grid {{
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 30px;
        }}
        .summary-item h4 {{
            color: #00d4ff;
            margin-bottom: 15px;
            font-size: 1.1em;
        }}
        .summary-item ul {{
            list-style: none;
        }}
        .summary-item li {{
            padding: 8px 0;
            border-bottom: 1px solid rgba(255,255,255,0.05);
            display: flex;
            justify-content: space-between;
        }}
        .footer {{
            text-align: center;
            padding: 20px;
            color: #666;
            font-size: 0.9em;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 量化回测报告</h1>
            <p class="subtitle">策略: {results['strategy_name']} | 
               回测期间: {results['data_start'].strftime('%Y-%m-%d')} ~ {results['data_end'].strftime('%Y-%m-%d')} |
               初始资金: ¥{results['initial_capital']:,.0f}</p>
        </div>
        
        <div class="metrics-grid">
            <div class="metric-card">
                <div class="label">总收益率</div>
                <div class="value {self._get_color_class(metrics.total_return)}">{metrics.total_return*100:.2f}%</div>
            </div>
            <div class="metric-card">
                <div class="label">年化收益率</div>
                <div class="value {self._get_color_class(metrics.annual_return)}">{metrics.annual_return*100:.2f}%</div>
            </div>
            <div class="metric-card">
                <div class="label">夏普比率</div>
                <div class="value {self._get_color_class(metrics.sharpe_ratio)}">{metrics.sharpe_ratio:.2f}</div>
            </div>
            <div class="metric-card">
                <div class="label">最大回撤</div>
                <div class="value negative">{metrics.max_drawdown*100:.2f}%</div>
            </div>
            <div class="metric-card">
                <div class="label">胜率</div>
                <div class="value neutral">{metrics.win_rate*100:.1f}%</div>
            </div>
            <div class="metric-card">
                <div class="label">盈亏比</div>
                <div class="value neutral">{metrics.profit_factor:.2f}</div>
            </div>
            <div class="metric-card">
                <div class="label">最终资产</div>
                <div class="value">¥{results['final_value']:,.0f}</div>
            </div>
            <div class="metric-card">
                <div class="label">交易次数</div>
                <div class="value">{metrics.total_trades}</div>
            </div>
        </div>
        
        <div class="chart-container">
            <h3 class="chart-title">📈 资金曲线</h3>
            <div id="equityChart" class="chart"></div>
        </div>
        
        <div class="two-col">
            <div class="chart-container">
                <h3 class="chart-title">📉 回撤曲线</h3>
                <div id="drawdownChart" class="chart chart-small"></div>
            </div>
            <div class="chart-container">
                <h3 class="chart-title">📅 月度收益热力图</h3>
                <div id="monthlyChart" class="chart chart-small"></div>
            </div>
        </div>
        
        <div class="summary-section">
            <h3 class="chart-title">📋 详细指标</h3>
            <div class="summary-grid">
                <div class="summary-item">
                    <h4>收益指标</h4>
                    <ul>
                        <li><span>总收益率</span><span class="{self._get_color_class(metrics.total_return)}">{metrics.total_return*100:.2f}%</span></li>
                        <li><span>年化收益率</span><span class="{self._get_color_class(metrics.annual_return)}">{metrics.annual_return*100:.2f}%</span></li>
                        <li><span>基准收益率</span><span>{results['benchmark_return']*100:.2f}%</span></li>
                        <li><span>超额收益</span><span class="{self._get_color_class(metrics.total_return - results['benchmark_return'])}">{(metrics.total_return - results['benchmark_return'])*100:.2f}%</span></li>
                    </ul>
                </div>
                <div class="summary-item">
                    <h4>风险指标</h4>
                    <ul>
                        <li><span>年化波动率</span><span>{metrics.volatility*100:.2f}%</span></li>
                        <li><span>最大回撤</span><span class="negative">{metrics.max_drawdown*100:.2f}%</span></li>
                        <li><span>回撤持续天数</span><span>{metrics.max_drawdown_duration}天</span></li>
                        <li><span>卡玛比率</span><span>{metrics.calmar_ratio:.2f}</span></li>
                    </ul>
                </div>
                <div class="summary-item">
                    <h4>交易指标</h4>
                    <ul>
                        <li><span>总交易次数</span><span>{metrics.total_trades}</span></li>
                        <li><span>盈利交易</span><span class="positive">{metrics.winning_trades}</span></li>
                        <li><span>亏损交易</span><span class="negative">{metrics.losing_trades}</span></li>
                        <li><span>平均持仓天数</span><span>{metrics.avg_holding_days:.1f}天</span></li>
                    </ul>
                </div>
            </div>
        </div>
        
        <div class="chart-container">
            <h3 class="chart-title">💹 交易记录</h3>
            {self._generate_trades_table(trades_df)}
        </div>
        
        <div class="footer">
            <p>报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | 量化回测系统 v1.0</p>
        </div>
    </div>
    
    <script>
        // 资金曲线图
        var equityChart = echarts.init(document.getElementById('equityChart'));
        var equityOption = {{
            tooltip: {{
                trigger: 'axis',
                formatter: function(params) {{
                    var date = params[0].axisValue;
                    var value = params[0].value;
                    return date + '<br/>资产: ¥' + value.toLocaleString();
                }}
            }},
            grid: {{
                left: '3%',
                right: '4%',
                bottom: '3%',
                containLabel: true
            }},
            xAxis: {{
                type: 'category',
                data: {json.dumps(equity_data['dates'])},
                axisLine: {{ lineStyle: {{ color: '#444' }} }},
                axisLabel: {{ color: '#888' }}
            }},
            yAxis: {{
                type: 'value',
                axisLine: {{ lineStyle: {{ color: '#444' }} }},
                axisLabel: {{ 
                    color: '#888',
                    formatter: function(value) {{
                        return '¥' + (value/10000).toFixed(1) + '万';
                    }}
                }},
                splitLine: {{ lineStyle: {{ color: '#333' }} }}
            }},
            series: [{{
                data: {json.dumps(equity_data['values'])},
                type: 'line',
                smooth: true,
                lineStyle: {{
                    color: '#00d4ff',
                    width: 2
                }},
                areaStyle: {{
                    color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                        {{ offset: 0, color: 'rgba(0,212,255,0.3)' }},
                        {{ offset: 1, color: 'rgba(0,212,255,0.05)' }}
                    ])
                }}
            }}]
        }};
        equityChart.setOption(equityOption);
        
        // 回撤曲线图
        var drawdownChart = echarts.init(document.getElementById('drawdownChart'));
        var drawdownOption = {{
            tooltip: {{
                trigger: 'axis',
                formatter: function(params) {{
                    var date = params[0].axisValue;
                    var value = params[0].value;
                    return date + '<br/>回撤: ' + (value * 100).toFixed(2) + '%';
                }}
            }},
            grid: {{
                left: '3%',
                right: '4%',
                bottom: '3%',
                containLabel: true
            }},
            xAxis: {{
                type: 'category',
                data: {json.dumps(drawdown_data['dates'])},
                axisLine: {{ lineStyle: {{ color: '#444' }} }},
                axisLabel: {{ color: '#888' }}
            }},
            yAxis: {{
                type: 'value',
                axisLine: {{ lineStyle: {{ color: '#444' }} }},
                axisLabel: {{ 
                    color: '#888',
                    formatter: function(value) {{
                        return (value * 100).toFixed(0) + '%';
                    }}
                }},
                splitLine: {{ lineStyle: {{ color: '#333' }} }}
            }},
            series: [{{
                data: {json.dumps(drawdown_data['values'])},
                type: 'line',
                smooth: true,
                lineStyle: {{
                    color: '#ff5252',
                    width: 2
                }},
                areaStyle: {{
                    color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                        {{ offset: 0, color: 'rgba(255,82,82,0.3)' }},
                        {{ offset: 1, color: 'rgba(255,82,82,0.05)' }}
                    ])
                }}
            }}]
        }};
        drawdownChart.setOption(drawdownOption);
        
        // 月度收益热力图
        var monthlyChart = echarts.init(document.getElementById('monthlyChart'));
        var monthlyOption = {{
            tooltip: {{
                position: 'top',
                formatter: function(params) {{
                    return params.data[2] !== null ? 
                        (params.data[2] * 100).toFixed(2) + '%' : '无数据';
                }}
            }},
            grid: {{
                left: '15%',
                right: '10%',
                bottom: '15%',
                top: '10%'
            }},
            xAxis: {{
                type: 'category',
                data: ['1月','2月','3月','4月','5月','6月','7月','8月','9月','10月','11月','12月'],
                axisLine: {{ lineStyle: {{ color: '#444' }} }},
                axisLabel: {{ color: '#888' }}
            }},
            yAxis: {{
                type: 'category',
                data: {json.dumps(monthly_data['years'])},
                axisLine: {{ lineStyle: {{ color: '#444' }} }},
                axisLabel: {{ color: '#888' }}
            }},
            visualMap: {{
                min: -0.1,
                max: 0.1,
                calculable: true,
                orient: 'horizontal',
                left: 'center',
                bottom: '0%',
                inRange: {{
                    color: ['#ff5252', '#1a1a2e', '#00e676']
                }},
                textStyle: {{ color: '#888' }}
            }},
            series: [{{
                type: 'heatmap',
                data: {json.dumps(monthly_data['data'])},
                label: {{
                    show: true,
                    formatter: function(params) {{
                        return params.data[2] !== null ? 
                            (params.data[2] * 100).toFixed(1) + '%' : '';
                    }},
                    color: '#fff',
                    fontSize: 10
                }}
            }}]
        }};
        monthlyChart.setOption(monthlyOption);
        
        window.addEventListener('resize', function() {{
            equityChart.resize();
            drawdownChart.resize();
            monthlyChart.resize();
        }});
    </script>
</body>
</html>'''
    
    def _generate_comparison_html(self, results_list: List[Dict]) -> str:
        """生成策略对比HTML报告"""
        strategies_data = []
        for r in results_list:
            strategies_data.append({
                'name': r['strategy_name'],
                'total_return': r['metrics'].total_return,
                'annual_return': r['metrics'].annual_return,
                'sharpe': r['metrics'].sharpe_ratio,
                'max_dd': r['metrics'].max_drawdown,
                'win_rate': r['metrics'].win_rate,
                'trades': r['metrics'].total_trades
            })
        
        equity_series = []
        for r in results_list:
            equity_df = r['equity_curve']
            data = self._prepare_chart_data(equity_df, 'total_value')
            normalized = [v / data['values'][0] if data['values'][0] > 0 else 1 
                         for v in data['values']]
            equity_series.append({
                'name': r['strategy_name'],
                'dates': data['dates'],
                'values': normalized
            })
        
        return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>策略对比报告</title>
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            color: #e0e0e0;
            min-height: 100vh;
            padding: 20px;
        }}
        .container {{ max-width: 1400px; margin: 0 auto; }}
        .header {{
            text-align: center;
            padding: 30px;
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
            margin-bottom: 25px;
        }}
        .header h1 {{
            font-size: 2.5em;
            background: linear-gradient(90deg, #00d4ff, #7b2cbf);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        .comparison-table {{
            width: 100%;
            border-collapse: collapse;
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
            overflow: hidden;
            margin-bottom: 25px;
        }}
        .comparison-table th, .comparison-table td {{
            padding: 15px;
            text-align: center;
            border-bottom: 1px solid rgba(255,255,255,0.1);
        }}
        .comparison-table th {{
            background: rgba(0,212,255,0.1);
            color: #00d4ff;
        }}
        .comparison-table tr:hover {{
            background: rgba(255,255,255,0.05);
        }}
        .positive {{ color: #00e676; }}
        .negative {{ color: #ff5252; }}
        .chart-container {{
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
            padding: 20px;
            margin-bottom: 25px;
        }}
        .chart {{ width: 100%; height: 500px; }}
        .chart-title {{
            font-size: 1.3em;
            margin-bottom: 15px;
            padding-left: 10px;
            border-left: 4px solid #00d4ff;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 策略对比报告</h1>
            <p>生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
        
        <table class="comparison-table">
            <thead>
                <tr>
                    <th>策略名称</th>
                    <th>总收益率</th>
                    <th>年化收益率</th>
                    <th>夏普比率</th>
                    <th>最大回撤</th>
                    <th>胜率</th>
                    <th>交易次数</th>
                </tr>
            </thead>
            <tbody>
                {''.join([f"""<tr>
                    <td>{s['name']}</td>
                    <td class="{self._get_color_class(s['total_return'])}">{s['total_return']*100:.2f}%</td>
                    <td class="{self._get_color_class(s['annual_return'])}">{s['annual_return']*100:.2f}%</td>
                    <td class="{self._get_color_class(s['sharpe'])}">{s['sharpe']:.2f}</td>
                    <td class="negative">{s['max_dd']*100:.2f}%</td>
                    <td>{s['win_rate']*100:.1f}%</td>
                    <td>{s['trades']}</td>
                </tr>""" for s in strategies_data])}
            </tbody>
        </table>
        
        <div class="chart-container">
            <h3 class="chart-title">📈 净值曲线对比</h3>
            <div id="comparisonChart" class="chart"></div>
        </div>
    </div>
    
    <script>
        var chart = echarts.init(document.getElementById('comparisonChart'));
        var colors = ['#00d4ff', '#ff5252', '#00e676', '#ffd54f', '#7b2cbf'];
        var series = {json.dumps([{
            'name': s['name'],
            'type': 'line',
            'smooth': True,
            'data': s['values']
        } for s in equity_series])};
        
        series.forEach(function(s, i) {{
            s.lineStyle = {{ width: 2 }};
            s.itemStyle = {{ color: colors[i % colors.length] }};
        }});
        
        var option = {{
            tooltip: {{ trigger: 'axis' }},
            legend: {{
                data: {json.dumps([s['name'] for s in equity_series])},
                textStyle: {{ color: '#888' }},
                top: 0
            }},
            grid: {{ left: '3%', right: '4%', bottom: '3%', containLabel: true }},
            xAxis: {{
                type: 'category',
                data: {json.dumps(equity_series[0]['dates'] if equity_series else [])},
                axisLine: {{ lineStyle: {{ color: '#444' }} }},
                axisLabel: {{ color: '#888' }}
            }},
            yAxis: {{
                type: 'value',
                name: '净值',
                axisLine: {{ lineStyle: {{ color: '#444' }} }},
                axisLabel: {{ color: '#888' }},
                splitLine: {{ lineStyle: {{ color: '#333' }} }}
            }},
            series: series
        }};
        chart.setOption(option);
        window.addEventListener('resize', function() {{ chart.resize(); }});
    </script>
</body>
</html>'''
    
    def _prepare_chart_data(self, df, column: str = None) -> Dict:
        """准备图表数据"""
        if df is None or (isinstance(df, pd.DataFrame) and df.empty) or (isinstance(df, pd.Series) and df.empty):
            return {'dates': [], 'values': []}
        
        if isinstance(df, pd.Series):
            dates = [d.strftime('%Y-%m-%d') for d in df.index]
            values = [float(v) if not pd.isna(v) else 0 for v in df.values]
        else:
            dates = [d.strftime('%Y-%m-%d') for d in df.index]
            values = [float(v) if not pd.isna(v) else 0 for v in df[column].values]
        
        return {'dates': dates, 'values': values}
    
    def _prepare_benchmark_data(self, results: Dict) -> Dict:
        """准备基准数据"""
        return {'dates': [], 'values': []}
    
    def _prepare_trades_data(self, trades_df: pd.DataFrame) -> List:
        """准备交易数据"""
        if trades_df is None or trades_df.empty:
            return []
        return trades_df.to_dict('records')
    
    def _prepare_monthly_data(self, monthly_df) -> Dict:
        """准备月度收益热力图数据"""
        if monthly_df is None or monthly_df.empty:
            return {'years': [], 'data': []}
        
        years = [str(y) for y in monthly_df.index.tolist()]
        data = []
        
        for yi, year in enumerate(monthly_df.index):
            for mi, month in enumerate(monthly_df.columns):
                value = monthly_df.loc[year, month]
                if not pd.isna(value):
                    data.append([mi, yi, float(value)])
                else:
                    data.append([mi, yi, None])
        
        return {'years': years, 'data': data}
    
    def _generate_trades_table(self, trades_df: pd.DataFrame) -> str:
        """生成交易记录表格HTML"""
        if trades_df is None or trades_df.empty:
            return '<p style="text-align:center; color:#888; padding:20px;">暂无交易记录</p>'
        
        recent_trades = trades_df.tail(50)
        
        rows = []
        for _, t in recent_trades.iterrows():
            direction_class = 'buy' if t['direction'] == 'buy' else 'sell'
            direction_text = '买入' if t['direction'] == 'buy' else '卖出'
            date_str = t['date'].strftime('%Y-%m-%d') if hasattr(t['date'], 'strftime') else str(t['date'])
            
            rows.append(f'''<tr>
                <td>{date_str}</td>
                <td>{t.get('symbol', '-')}</td>
                <td class="{direction_class}">{direction_text}</td>
                <td>¥{t['price']:.2f}</td>
                <td>{int(t['shares'])}</td>
                <td>¥{t['amount']:,.0f}</td>
                <td>{t.get('reason', '-')}</td>
            </tr>''')
        
        return f'''<table class="trades-table">
            <thead>
                <tr>
                    <th>日期</th>
                    <th>代码</th>
                    <th>方向</th>
                    <th>价格</th>
                    <th>数量</th>
                    <th>金额</th>
                    <th>原因</th>
                </tr>
            </thead>
            <tbody>
                {''.join(rows)}
            </tbody>
        </table>
        <p style="text-align:center; color:#666; margin-top:10px; font-size:0.9em;">
            显示最近50条交易记录 (共{len(trades_df)}条)
        </p>'''
    
    def _get_color_class(self, value: float) -> str:
        """根据值返回颜色类名"""
        if value > 0:
            return 'positive'
        elif value < 0:
            return 'negative'
        return 'neutral'
