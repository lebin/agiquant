#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/builtin_data/data_loader.py

"""
内置数据加载器 - 优先从本地CSV加载，若不存在则生成模拟数据

遵循《本地K线数据使用规范》：
- 数据路径：{DATA_ROOT}/code/d/{exchange}/{sub_dir}/{symbol}_d.csv
- CSV 格式：包含日期、开盘、最高、最低、收盘、成交量等字段
"""

import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, List
from src.config.settings import settings
from src.core.utils.logger import logger


class BuiltinDataLoader:
    """内置数据加载器"""

    def __init__(self):
        """初始化数据加载器"""
        self.data_root = Path(settings.DATA_ROOT).expanduser()
        self._cache = {}

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """
        获取历史数据

        优先从本地 CSV 加载，如果不存在则生成模拟数据。

        Args:
            symbol: 品种代码
            frequency: K线周期（'1d', '1h', '1m'）
            start_time: 开始时间
            end_time: 结束时间
            fields: 需要返回的字段列表

        Returns:
            pandas.DataFrame: 历史K线数据
        """
        cache_key = f"{symbol}_{frequency}"
        if cache_key not in self._cache:
            df = self._load_or_generate(symbol, frequency)
            self._cache[cache_key] = df

        df = self._cache[cache_key].copy()

        if start_time:
            df = df[df.index >= pd.to_datetime(start_time)]
        if end_time:
            df = df[df.index <= pd.to_datetime(end_time)]

        if fields:
            available_fields = [f for f in fields if f in df.columns]
            df = df[available_fields]

        return df

    def _load_or_generate(self, symbol: str, frequency: str) -> pd.DataFrame:
        """加载或生成数据"""
        file_path = self._find_data_file(symbol, frequency)

        if file_path and file_path.exists():
            logger.info(f"从本地文件加载数据: {file_path}")
            return self._load_from_file(file_path)

        logger.info(f"未找到本地数据，生成模拟数据: {symbol}")
        from src.core.data.builtin_data.data_generator import DataGenerator
        generator = DataGenerator()
        return generator.generate(symbol, frequency)

    def _find_data_file(self, symbol: str, frequency: str) -> Optional[Path]:
        """查找数据文件"""
        parsed = self._parse_symbol(symbol)
        if not parsed:
            return None

        exchange = parsed['exchange']
        sub_dir = parsed['sub_dir']
        code = parsed['code']

        freq_map = {'1d': '1d', '1h': '1h', '1m': '1m'}
        file_name = f"{code}_{freq_map.get(frequency, '1d')}.csv"

        file_path = self.data_root / "code" / "d" / exchange / sub_dir / file_name
        if file_path.exists():
            return file_path

        return None

    def _parse_symbol(self, symbol: str) -> Optional[dict]:
        """解析品种代码，返回 exchange, sub_dir, code"""
        if '.' not in symbol:
            return None

        code, exchange = symbol.split('.')
        exchange = exchange.upper()

        # 期货代码大小写转换
        if exchange in ['SHFE', 'DCE', 'INE', 'GFEX']:
            code = code.lower()
        elif exchange in ['CZCE', 'CFFEX']:
            code = code.upper()

        # 交易所映射
        exchange_map = {
            'SH': 'sse', 'SZ': 'szse', 'BJ': 'bse',
            'SHFE': 'shfe', 'DCE': 'dce', 'CZCE': 'czce',
            'CFFEX': 'cffex', 'INE': 'ine', 'GFEX': 'gfex'
        }
        exchange_dir = exchange_map.get(exchange, exchange.lower())

        # 子目录规则
        if exchange in ['SH', 'SZ', 'BJ']:
            sub_dir = code[:3]
        elif exchange in ['SHFE', 'DCE', 'CZCE', 'CFFEX', 'INE', 'GFEX']:
            import re
            sub_dir = re.sub(r'\d+', '', code).lower()
        else:
            sub_dir = 'other'

        return {'exchange': exchange_dir, 'sub_dir': sub_dir, 'code': code}

    def _load_from_file(self, file_path: Path) -> pd.DataFrame:
        """从CSV文件加载数据"""
        df = pd.read_csv(file_path, encoding='utf-8')

        # 列名映射（支持中英文）
        if '日期' in df.columns:
            df.rename(columns={'日期': 'datetime'}, inplace=True)

        df['datetime'] = pd.to_datetime(df['datetime'])
        df.set_index('datetime', inplace=True)

        # 标准列名映射
        column_map = {
            '开盘': 'open', '最高': 'high', '最低': 'low', '收盘': 'close',
            '成交量': 'volume', '成交额': 'amount', '持仓量': 'open_interest'
        }
        df.rename(columns=column_map, inplace=True)

        # 确保基本列存在
        for col in ['open', 'high', 'low', 'close']:
            if col not in df.columns:
                df[col] = df.get('close', 0)

        return df