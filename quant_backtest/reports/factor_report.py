"""
因子挖掘HTML报告生成模块
"""

import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any
import json


class FactorReportGenerator:
    """因子挖掘报告生成器"""
    
    def __init__(self, output_dir: str = "./reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_factor_mining_report(self, pipeline_result: Any, 
                                      filename: str = None) -> str:
        """
        生成因子挖掘报告
        
        Args:
            pipeline_result: 流水线执行结果
            filename: 输出文件名
        
        Returns:
            报告文件路径
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"factor_mining_report_{timestamp}.html"
        
        html_content = self._generate_html(pipeline_result)
        
        filepath = self.output_dir / filename
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return str(filepath)
    
    def _generate_html(self, result: Any) -> str:
        """生成HTML内容"""
        mining = result.mining_result
        evaluations = mining.evaluations[:20]
        
        factor_table_rows = self._generate_factor_table(evaluations)
        
        ic_chart_data = self._prepare_ic_chart_data(evaluations[:5])
        
        corr_data = self._prepare_correlation_data(mining.correlation_matrix)
        
        backtest_summary = self._generate_backtest_summary(result.backtest_results)
        
        optimization_summary = self._generate_optimization_summary(result.optimization_results)
        
        return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>多因子挖掘报告</title>
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial, sans-serif;
            background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
            color: #e0e0e0;
            min-height: 100vh;
            padding: 20px;
        }}
        .container {{ max-width: 1600px; margin: 0 auto; }}
        .header {{
            text-align: center;
            padding: 40px;
            background: rgba(255,255,255,0.05);
            border-radius: 20px;
            margin-bottom: 30px;
            backdrop-filter: blur(10px);
        }}
        .header h1 {{
            font-size: 3em;
            background: linear-gradient(90deg, #667eea, #764ba2, #f64f59);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 15px;
        }}
        .header .subtitle {{ color: #888; font-size: 1.2em; }}
        .section {{
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
            padding: 25px;
            margin-bottom: 25px;
            border: 1px solid rgba(255,255,255,0.1);
        }}
        .section-title {{
            font-size: 1.4em;
            margin-bottom: 20px;
            padding-left: 15px;
            border-left: 4px solid #667eea;
            display: flex;
            align-items: center;
            gap: 10px;
        }}
        .metrics-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
            gap: 15px;
            margin-bottom: 25px;
        }}
        .metric-card {{
            background: rgba(255,255,255,0.08);
            border-radius: 12px;
            padding: 20px;
            text-align: center;
            transition: transform 0.3s;
        }}
        .metric-card:hover {{ transform: translateY(-3px); }}
        .metric-card .label {{ font-size: 0.85em; color: #888; margin-bottom: 8px; }}
        .metric-card .value {{ font-size: 1.8em; font-weight: bold; }}
        .positive {{ color: #00e676; }}
        .negative {{ color: #ff5252; }}
        .neutral {{ color: #ffd54f; }}
        .data-table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 15px;
        }}
        .data-table th, .data-table td {{
            padding: 12px 15px;
            text-align: left;
            border-bottom: 1px solid rgba(255,255,255,0.1);
        }}
        .data-table th {{
            background: rgba(102,126,234,0.2);
            color: #667eea;
            font-weight: 600;
        }}
        .data-table tr:hover {{ background: rgba(255,255,255,0.05); }}
        .chart {{ width: 100%; height: 400px; }}
        .chart-small {{ height: 300px; }}
        .two-col {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 25px;
        }}
        @media (max-width: 1000px) {{
            .two-col {{ grid-template-columns: 1fr; }}
        }}
        .badge {{
            display: inline-block;
            padding: 4px 10px;
            border-radius: 20px;
            font-size: 0.8em;
            font-weight: 500;
        }}
        .badge-primary {{ background: rgba(102,126,234,0.3); color: #667eea; }}
        .badge-success {{ background: rgba(0,230,118,0.2); color: #00e676; }}
        .badge-warning {{ background: rgba(255,213,79,0.2); color: #ffd54f; }}
        .progress-bar {{
            height: 8px;
            background: rgba(255,255,255,0.1);
            border-radius: 4px;
            overflow: hidden;
            margin-top: 8px;
        }}
        .progress-fill {{
            height: 100%;
            background: linear-gradient(90deg, #667eea, #764ba2);
            border-radius: 4px;
        }}
        .highlight-box {{
            background: linear-gradient(135deg, rgba(102,126,234,0.2), rgba(118,75,162,0.2));
            border: 1px solid rgba(102,126,234,0.3);
            border-radius: 12px;
            padding: 20px;
            margin: 20px 0;
        }}
        .footer {{
            text-align: center;
            padding: 25px;
            color: #666;
            font-size: 0.9em;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🔬 多因子挖掘报告</h1>
            <p class="subtitle">
                执行时间: {result.execution_time:.1f}秒 | 
                发现因子: {len(mining.all_factors)} 个 | 
                有效因子: {len(result.selected_factors)} 个
            </p>
        </div>
        
        <div class="metrics-grid">
            <div class="metric-card">
                <div class="label">挖掘因子数</div>
                <div class="value">{len(mining.all_factors)}</div>
            </div>
            <div class="metric-card">
                <div class="label">有效因子数</div>
                <div class="value positive">{len(result.selected_factors)}</div>
            </div>
            <div class="metric-card">
                <div class="label">最优策略</div>
                <div class="value" style="font-size:1.2em;">{result.best_strategy_name[:15]}</div>
            </div>
            <div class="metric-card">
                <div class="label">预期年化收益</div>
                <div class="value {self._get_color_class(result.final_performance.get('annual_return', 0))}">{result.final_performance.get('annual_return', 0)*100:.2f}%</div>
            </div>
            <div class="metric-card">
                <div class="label">预期夏普比率</div>
                <div class="value {self._get_color_class(result.final_performance.get('sharpe_ratio', 0))}">{result.final_performance.get('sharpe_ratio', 0):.2f}</div>
            </div>
            <div class="metric-card">
                <div class="label">最大回撤</div>
                <div class="value negative">{result.final_performance.get('max_drawdown', 0)*100:.2f}%</div>
            </div>
        </div>
        
        <div class="section">
            <h3 class="section-title">📊 因子评估排名</h3>
            <table class="data-table">
                <thead>
                    <tr>
                        <th>排名</th>
                        <th>因子名称</th>
                        <th>类别</th>
                        <th>IC均值</th>
                        <th>IR</th>
                        <th>IC>0占比</th>
                        <th>t统计量</th>
                        <th>状态</th>
                    </tr>
                </thead>
                <tbody>
                    {factor_table_rows}
                </tbody>
            </table>
        </div>
        
        <div class="two-col">
            <div class="section">
                <h3 class="section-title">📈 Top因子IC分布</h3>
                <div id="icChart" class="chart"></div>
            </div>
            <div class="section">
                <h3 class="section-title">🔗 因子相关性矩阵</h3>
                <div id="corrChart" class="chart"></div>
            </div>
        </div>
        
        <div class="section">
            <h3 class="section-title">💹 回测结果对比</h3>
            {backtest_summary}
        </div>
        
        <div class="section">
            <h3 class="section-title">⚙️ 参数优化结果</h3>
            {optimization_summary}
        </div>
        
        <div class="highlight-box">
            <h3 style="margin-bottom:15px;">🎯 最优策略配置</h3>
            <p><strong>策略名称:</strong> {result.best_strategy_name}</p>
            <p><strong>选用因子:</strong> {', '.join(result.selected_factors[:5])}</p>
            <p><strong>最优参数:</strong> {json.dumps(result.best_strategy_params, indent=2) if result.best_strategy_params else '默认参数'}</p>
        </div>
        
        <div class="footer">
            <p>报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | 多因子挖掘系统 v1.0</p>
        </div>
    </div>
    
    <script>
        // IC分布图
        var icChart = echarts.init(document.getElementById('icChart'));
        var icOption = {{
            tooltip: {{ trigger: 'axis' }},
            legend: {{
                data: {json.dumps([e.name[:20] for e in evaluations[:5]])},
                textStyle: {{ color: '#888' }},
                top: 0
            }},
            grid: {{ left: '3%', right: '4%', bottom: '3%', containLabel: true }},
            xAxis: {{
                type: 'category',
                data: {json.dumps(ic_chart_data['dates'])},
                axisLine: {{ lineStyle: {{ color: '#444' }} }},
                axisLabel: {{ color: '#888', rotate: 45 }}
            }},
            yAxis: {{
                type: 'value',
                name: 'IC值',
                axisLine: {{ lineStyle: {{ color: '#444' }} }},
                axisLabel: {{ color: '#888' }},
                splitLine: {{ lineStyle: {{ color: '#333' }} }}
            }},
            series: {json.dumps(ic_chart_data['series'])}
        }};
        icChart.setOption(icOption);
        
        // 相关性热力图
        var corrChart = echarts.init(document.getElementById('corrChart'));
        var corrOption = {{
            tooltip: {{
                position: 'top',
                formatter: function(p) {{
                    return p.data[2].toFixed(3);
                }}
            }},
            grid: {{ left: '15%', right: '10%', top: '10%', bottom: '15%' }},
            xAxis: {{
                type: 'category',
                data: {json.dumps(corr_data['labels'])},
                axisLine: {{ lineStyle: {{ color: '#444' }} }},
                axisLabel: {{ color: '#888', rotate: 45, fontSize: 10 }}
            }},
            yAxis: {{
                type: 'category',
                data: {json.dumps(corr_data['labels'])},
                axisLine: {{ lineStyle: {{ color: '#444' }} }},
                axisLabel: {{ color: '#888', fontSize: 10 }}
            }},
            visualMap: {{
                min: -1, max: 1,
                calculable: true,
                orient: 'horizontal',
                left: 'center', bottom: '0%',
                inRange: {{ color: ['#ff5252', '#1a1a2e', '#00e676'] }},
                textStyle: {{ color: '#888' }}
            }},
            series: [{{
                type: 'heatmap',
                data: {json.dumps(corr_data['data'])},
                label: {{ show: false }}
            }}]
        }};
        corrChart.setOption(corrOption);
        
        window.addEventListener('resize', function() {{
            icChart.resize();
            corrChart.resize();
        }});
    </script>
</body>
</html>'''
    
    def _generate_factor_table(self, evaluations: list) -> str:
        """生成因子表格行"""
        rows = []
        for i, e in enumerate(evaluations, 1):
            ic_class = 'positive' if e.ic_mean > 0 else 'negative'
            ir_class = 'positive' if abs(e.ir) > 0.3 else 'neutral'
            
            status = "有效" if abs(e.ir) > 0.2 and e.p_value < 0.1 else "待验证"
            status_class = "badge-success" if status == "有效" else "badge-warning"
            
            category = self._get_factor_category(e.name)
            
            rows.append(f'''<tr>
                <td>{i}</td>
                <td><strong>{e.name[:25]}</strong></td>
                <td><span class="badge badge-primary">{category}</span></td>
                <td class="{ic_class}">{e.ic_mean:.4f}</td>
                <td class="{ir_class}">{e.ir:.4f}</td>
                <td>{e.ic_positive_ratio:.1%}</td>
                <td>{e.t_stat:.2f}</td>
                <td><span class="badge {status_class}">{status}</span></td>
            </tr>''')
        
        return '\n'.join(rows)
    
    def _get_factor_category(self, name: str) -> str:
        """获取因子类别"""
        if 'momentum' in name:
            return '动量'
        elif 'volatility' in name or 'vol' in name:
            return '波动率'
        elif 'rsi' in name or 'macd' in name:
            return '技术'
        elif 'volume' in name:
            return '成交量'
        elif 'ma' in name:
            return '趋势'
        elif 'reversion' in name or 'reversal' in name:
            return '反转'
        else:
            return '其他'
    
    def _prepare_ic_chart_data(self, evaluations: list) -> dict:
        """准备IC图表数据"""
        if not evaluations:
            return {'dates': [], 'series': []}
        
        all_dates = set()
        for e in evaluations:
            if hasattr(e, 'ic_series') and len(e.ic_series) > 0:
                all_dates.update(e.ic_series.index)
        
        if not all_dates:
            return {'dates': [], 'series': []}
        
        dates = sorted(list(all_dates))[-60:]
        date_strs = [d.strftime('%Y-%m-%d') if hasattr(d, 'strftime') else str(d) for d in dates]
        
        colors = ['#667eea', '#f64f59', '#00e676', '#ffd54f', '#764ba2']
        series = []
        
        for i, e in enumerate(evaluations):
            if hasattr(e, 'ic_series') and len(e.ic_series) > 0:
                values = []
                for d in dates:
                    if d in e.ic_series.index:
                        val = e.ic_series.loc[d]
                        values.append(float(val) if not pd.isna(val) else None)
                    else:
                        values.append(None)
                
                series.append({
                    'name': e.name[:20],
                    'type': 'line',
                    'smooth': True,
                    'data': values,
                    'lineStyle': {'width': 2, 'color': colors[i % len(colors)]}
                })
        
        return {'dates': date_strs, 'series': series}
    
    def _prepare_correlation_data(self, corr_matrix: pd.DataFrame) -> dict:
        """准备相关性矩阵数据"""
        if corr_matrix is None or corr_matrix.empty:
            return {'labels': [], 'data': []}
        
        labels = [str(c)[:15] for c in corr_matrix.columns[:10]]
        corr_subset = corr_matrix.iloc[:10, :10]
        
        data = []
        for i, row_label in enumerate(corr_subset.index[:10]):
            for j, col_label in enumerate(corr_subset.columns[:10]):
                val = corr_subset.iloc[i, j]
                if not pd.isna(val):
                    data.append([j, i, round(float(val), 3)])
        
        return {'labels': labels, 'data': data}
    
    def _generate_backtest_summary(self, backtest_results: dict) -> str:
        """生成回测摘要HTML"""
        if not backtest_results:
            return '<p style="color:#888;">暂无回测结果</p>'
        
        rows = []
        for name, result in backtest_results.items():
            m = result['metrics']
            ret_class = 'positive' if m.total_return > 0 else 'negative'
            sharpe_class = 'positive' if m.sharpe_ratio > 0.5 else 'neutral' if m.sharpe_ratio > 0 else 'negative'
            
            rows.append(f'''<tr>
                <td><strong>{name}</strong></td>
                <td class="{ret_class}">{m.total_return*100:+.2f}%</td>
                <td class="{ret_class}">{m.annual_return*100:+.2f}%</td>
                <td class="{sharpe_class}">{m.sharpe_ratio:.2f}</td>
                <td class="negative">{m.max_drawdown*100:.2f}%</td>
                <td>{m.win_rate*100:.1f}%</td>
                <td>{m.total_trades}</td>
            </tr>''')
        
        return f'''<table class="data-table">
            <thead>
                <tr>
                    <th>策略名称</th>
                    <th>总收益</th>
                    <th>年化收益</th>
                    <th>夏普比率</th>
                    <th>最大回撤</th>
                    <th>胜率</th>
                    <th>交易次数</th>
                </tr>
            </thead>
            <tbody>{''.join(rows)}</tbody>
        </table>'''
    
    def _generate_optimization_summary(self, optimization_results: dict) -> str:
        """生成优化结果摘要"""
        if not optimization_results:
            return '<p style="color:#888;">未运行参数优化</p>'
        
        html_parts = []
        
        if 'walk_forward' in optimization_results:
            wf = optimization_results['walk_forward']
            html_parts.append(f'''
            <div class="highlight-box">
                <h4>📊 滚动窗口优化</h4>
                <p><strong>聚合参数:</strong> {json.dumps(wf.get('best_params', {}))}</p>
                <p><strong>稳健性比率:</strong> {wf.get('robustness', 0):.3f}</p>
                <p><strong>参数稳定性:</strong> {wf.get('stability', 0):.3f}</p>
                <p><strong>样本内平均得分:</strong> {np.mean(wf.get('in_sample_scores', [0])):.4f}</p>
                <p><strong>样本外平均得分:</strong> {np.mean(wf.get('out_sample_scores', [0])):.4f}</p>
            </div>''')
        
        if 'grid_search' in optimization_results:
            gs = optimization_results['grid_search']
            html_parts.append(f'''
            <div class="highlight-box">
                <h4>🔍 网格搜索优化</h4>
                <p><strong>最优参数:</strong> {json.dumps(gs.get('best_params', {}))}</p>
                <p><strong>最优得分:</strong> {gs.get('best_score', 0):.4f}</p>
            </div>''')
        
        return ''.join(html_parts) if html_parts else '<p style="color:#888;">优化结果为空</p>'
    
    def _get_color_class(self, value: float) -> str:
        """根据值返回颜色类名"""
        if value > 0:
            return 'positive'
        elif value < 0:
            return 'negative'
        return 'neutral'
