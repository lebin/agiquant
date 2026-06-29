#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/local_data/data_loader.py

"""
数据加载器 - 仅从本地CSV加载K线数据，永不生成模拟数据

遵循《本地K线数据使用规范》：
- 数据路径：{DATA_ROOT}/code/d/{exchange}/{sub_dir}/{symbol}_d.csv
- CSV 格式：包含日期、开盘、最高、最低、收盘、成交量等字段

设计原则：
- **历史K线数据只从本地文件加载，文件不存在则返回空 DataFrame**
- 任何时候都不允许生成模拟的K线数据
"""

import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, List
from src.config.settings import settings
from src.core.utils.logger import logger


class BuiltinDataLoader:
    """内置数据加载器（仅供特征提取使用）"""

    def __init__(self):
        """初始化数据加载器"""
        self.data_root = Path(settings.DATA_ROOT).expanduser()
        self._cache = {}

    def load_data(self, symbol: str, frequency: str = "1d",
                  start_time: Optional[str] = None,
                  end_time: Optional[str] = None,
                  fields: Optional[List[str]] = None) -> pd.DataFrame:
        """
        加载原始K线数据

        仅从本地CSV文件加载，文件不存在则返回空DataFrame。
        历史K线数据在任何时候都不生成模拟数据。

        Args:
            symbol: 品种代码
            frequency: K线周期
            start_time: 开始时间
            end_time: 结束时间
            fields: 需要的字段

        Returns:
            原始K线DataFrame，数据不存在时返回空DataFrame
        """
        cache_key = f"{symbol}_{frequency}"
        if cache_key not in self._cache:
            df = self._load(symbol, frequency)
            self._cache[cache_key] = df

        df = self._cache[cache_key].copy()

        if df.empty:
            return df

        if start_time:
            df = df[df.index >= pd.to_datetime(start_time)]
        if end_time:
            df = df[df.index <= pd.to_datetime(end_time)]

        if fields:
            available_fields = [f for f in fields if f in df.columns]
            df = df[available_fields]

        return df

    def _load(self, symbol: str, frequency: str) -> pd.DataFrame:
        """
        从本地文件加载数据，文件不存在返回空DataFrame

        历史K线数据永不生成模拟数据。
        """
        file_path = self._find_data_file(symbol, frequency)

        if file_path and file_path.exists():
            logger.debug(f"从本地文件加载数据: {file_path}")
            return self._load_from_file(file_path)

        return pd.DataFrame()

    def _find_data_file(self, symbol: str, frequency: str) -> Optional[Path]:
        """查找数据文件"""
        parsed = self._parse_symbol(symbol)
        if not parsed:
            return None

        exchange = parsed['exchange']
        sub_dir = parsed['sub_dir']
        code = parsed['code']

        # 频率映射到文件名后缀
        # 注：本地数据文件统一用简写命名：d=日线, h=小时线, m=分钟线
        freq_suffix_map = {'1d': 'd', '1h': 'h', '1m': 'm'}
        suffix = freq_suffix_map.get(frequency, 'd')
        file_name = f"{code}_{suffix}.csv"

        file_path = self.data_root / "code" / "d" / exchange / sub_dir / file_name
        if file_path.exists():
            return file_path

        return None

    def _parse_symbol(self, symbol: str) -> Optional[dict]:
        """解析品种代码"""
        if '.' not in symbol:
            return None

        code, exchange = symbol.split('.')
        exchange = exchange.upper()

        exchange_map = {
            'SH': 'sse', 'SZ': 'szse', 'BJ': 'bse',
            'SHFE': 'shfe', 'DCE': 'dce', 'CZCE': 'czce',
            'CFFEX': 'cffex', 'INE': 'ine', 'GFEX': 'gfex',
            # 实际使用的交易所后缀
            'SSE': 'sse', 'SZSE': 'szse', 'BSE': 'bse',
        }
        exchange_dir = exchange_map.get(exchange, exchange.lower())

        import re
        sub_dir = re.sub(r'\d+', '', code)
        # 股票类交易所：子目录为代码前3位
        _STOCK_EXCHANGES = {'SH', 'SZ', 'BJ', 'SSE', 'SZSE', 'BSE'}
        # 期货类交易所：子目录为品种字母（去除数字后的小写）
        _FUTURE_EXCHANGES = {'SHFE', 'DCE', 'CZCE', 'CFFEX', 'INE', 'GFEX'}
        if exchange in _STOCK_EXCHANGES:
            sub_dir = code[:3]
        elif exchange in _FUTURE_EXCHANGES:
            sub_dir = sub_dir.lower()

        return {'exchange': exchange_dir, 'sub_dir': sub_dir, 'code': code}

    def _load_from_file(self, file_path: Path) -> pd.DataFrame:
        """从CSV文件加载数据"""
        df = pd.read_csv(file_path, encoding='utf-8')

        if '日期' in df.columns:
            df.rename(columns={'日期': 'datetime'}, inplace=True)

        # 日期格式：支持 YYYYMMDD（如 19910403）和标准格式
        date_col = 'datetime' if 'datetime' in df.columns else df.columns[0]
        try:
            df[date_col] = pd.to_datetime(df[date_col], format='%Y%m%d')
        except (ValueError, TypeError):
            df[date_col] = pd.to_datetime(df[date_col])
        df.set_index(date_col, inplace=True)

        column_map = {
            '开盘': 'open', '最高': 'high', '最低': 'low', '收盘': 'close',
            '成交量': 'volume', '成交额': 'amount', '持仓量': 'open_interest'
        }
        df.rename(columns=column_map, inplace=True)

        for col in ['open', 'high', 'low', 'close']:
            if col not in df.columns:
                df[col] = df.get('close', 0)

        return df