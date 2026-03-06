"""
数据获取模块 - 使用AKShare获取A股数据
"""

import akshare as ak
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
import os


class DataFetcher:
    """数据获取器，支持获取股票历史数据和指数成分股"""
    
    def __init__(self, data_dir: str = "./data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
    
    def get_hs300_stocks(self) -> pd.DataFrame:
        """获取沪深300成分股列表"""
        try:
            df = ak.index_stock_cons_csindex(symbol="000300")
            return df
        except Exception as e:
            print(f"获取沪深300成分股失败: {e}")
            return pd.DataFrame()
    
    def get_stock_daily(self, symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
        """
        获取单只股票的日线数据
        
        Args:
            symbol: 股票代码，如 '000001'
            start_date: 开始日期，如 '20190101'
            end_date: 结束日期，如 '20240101'
        
        Returns:
            包含OHLCV数据的DataFrame
        """
        try:
            df = ak.stock_zh_a_hist(
                symbol=symbol, 
                period="daily",
                start_date=start_date, 
                end_date=end_date,
                adjust="qfq"
            )
            if df.empty:
                return df
            
            df.columns = ['date', 'open', 'close', 'high', 'low', 'volume', 
                         'turnover', 'amplitude', 'change_pct', 'change_amount', 'turnover_rate']
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            df['symbol'] = symbol
            return df[['open', 'high', 'low', 'close', 'volume', 'turnover', 'symbol']]
        except Exception as e:
            print(f"获取股票 {symbol} 数据失败: {e}")
            return pd.DataFrame()
    
    def get_index_daily(self, symbol: str = "000300", start_date: str = None, end_date: str = None) -> pd.DataFrame:
        """
        获取指数日线数据（如沪深300）
        
        Args:
            symbol: 指数代码，默认000300（沪深300）
            start_date: 开始日期
            end_date: 结束日期
        """
        try:
            df = ak.stock_zh_index_daily(symbol=f"sh{symbol}")
            if df.empty:
                return df
            
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            
            if start_date:
                df = df[df.index >= pd.to_datetime(start_date)]
            if end_date:
                df = df[df.index <= pd.to_datetime(end_date)]
            
            return df
        except Exception as e:
            print(f"获取指数 {symbol} 数据失败: {e}")
            return pd.DataFrame()
    
    def get_hs300_etf_daily(self, start_date: str = None, end_date: str = None) -> pd.DataFrame:
        """
        获取沪深300ETF日线数据（510300）作为回测标的
        
        Args:
            start_date: 开始日期，格式 'YYYYMMDD'
            end_date: 结束日期，格式 'YYYYMMDD'
        """
        try:
            df = ak.fund_etf_hist_em(
                symbol="510300",
                period="daily",
                start_date=start_date,
                end_date=end_date,
                adjust="qfq"
            )
            if df.empty:
                return df
            
            df.columns = ['date', 'open', 'close', 'high', 'low', 'volume', 
                         'turnover', 'amplitude', 'change_pct', 'change_amount', 'turnover_rate']
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            df['symbol'] = '510300'
            return df[['open', 'high', 'low', 'close', 'volume', 'turnover', 'symbol']]
        except Exception as e:
            print(f"获取ETF数据失败: {e}")
            return pd.DataFrame()
    
    def download_and_save(self, symbol: str, start_date: str, end_date: str, 
                         filename: str = None) -> pd.DataFrame:
        """下载数据并保存到本地CSV文件"""
        if symbol == '510300':
            df = self.get_hs300_etf_daily(start_date, end_date)
        else:
            df = self.get_stock_daily(symbol, start_date, end_date)
        
        if not df.empty:
            if filename is None:
                filename = f"{symbol}_{start_date}_{end_date}.csv"
            filepath = self.data_dir / filename
            df.to_csv(filepath)
            print(f"数据已保存至: {filepath}")
        
        return df
    
    def load_from_csv(self, filepath: str) -> pd.DataFrame:
        """从CSV文件加载数据"""
        df = pd.read_csv(filepath, parse_dates=['date'], index_col='date')
        return df
