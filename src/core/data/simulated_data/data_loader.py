#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/simulated_data/data_loader.py

"""
数据加载器 - 优先从本地CSV加载，若不存在则生成模拟数据

遵循《本地K线数据使用规范》：
- 数据路径：{DATA_ROOT}/code/d/{exchange}/{sub_dir}/{symbol}_d.csv
- CSV 格式：包含日期、开盘、最高、最低、收盘、成交量等字段

设计原则：
- 此模块仅用于加载原始数据供特征提取，不直接返回给用户
- 用户数据通过 SimulatedAdapter 获取（经合规加工）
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
        加载原始数据（仅供特征提取）

        此方法直接返回原始CSV数据，不进行合规加工。
        用户数据应通过 SimulatedAdapter.get_history() 获取。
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

    def generate_data(self, symbol: str, frequency: str = "1d", n_bars: int = 300) -> pd.DataFrame:
        """生成模拟数据（备用）"""
        from src.core.data.simulated_data.data_generator import DataGenerator
        generator = DataGenerator()
        return generator.generate(symbol, frequency, n_bars)

    def _load_or_generate(self, symbol: str, frequency: str) -> pd.DataFrame:
        """加载或生成数据"""
        file_path = self._find_data_file(symbol, frequency)

        if file_path and file_path.exists():
            logger.debug(f"从本地文件加载数据: {file_path}")
            return self._load_from_file(file_path)

        logger.debug(f"未找到本地数据，生成模拟数据: {symbol}")
        return self.generate_data(symbol, frequency)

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
        """解析品种代码"""
        if '.' not in symbol:
            return None

        code, exchange = symbol.split('.')
        exchange = exchange.upper()

        exchange_map = {
            'SH': 'sse', 'SZ': 'szse', 'BJ': 'bse',
            'SHFE': 'shfe', 'DCE': 'dce', 'CZCE': 'czce',
            'CFFEX': 'cffex', 'INE': 'ine', 'GFEX': 'gfex'
        }
        exchange_dir = exchange_map.get(exchange, exchange.lower())

        import re
        sub_dir = re.sub(r'\d+', '', code)
        if exchange in ['SH', 'SZ', 'BJ']:
            sub_dir = code[:3]
        elif exchange in ['SHFE', 'DCE', 'CZCE', 'CFFEX', 'INE', 'GFEX']:
            sub_dir = sub_dir.lower()

        return {'exchange': exchange_dir, 'sub_dir': sub_dir, 'code': code}

    def _load_from_file(self, file_path: Path) -> pd.DataFrame:
        """从CSV文件加载数据"""
        df = pd.read_csv(file_path, encoding='utf-8')

        if '日期' in df.columns:
            df.rename(columns={'日期': 'datetime'}, inplace=True)

        df['datetime'] = pd.to_datetime(df['datetime'])
        df.set_index('datetime', inplace=True)

        column_map = {
            '开盘': 'open', '最高': 'high', '最低': 'low', '收盘': 'close',
            '成交量': 'volume', '成交额': 'amount', '持仓量': 'open_interest'
        }
        df.rename(columns=column_map, inplace=True)

        for col in ['open', 'high', 'low', 'close']:
            if col not in df.columns:
                df[col] = df.get('close', 0)

        return df