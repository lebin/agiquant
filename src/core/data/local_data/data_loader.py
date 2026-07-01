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
            logger.info(f"从本地文件加载数据: {file_path}")
            return self._load_from_file(file_path)
    
        return pd.DataFrame()

    def _find_data_file(self, symbol: str, frequency: str) -> Optional[Path]:
        """查找数据文件，支持大小写不敏感匹配

        文件名回退规则：
        - 优先匹配完整代码（如 jm2609_d.csv）
        - 若代码为 品种+4位数字（如 jm2609），回退到 品种+2位月份（如 jm09_d.csv）
          因本地数据文件统一使用月份编号命名（jm09_d.csv 而非 jm2609_d.csv）
        """
        import re as _re
        parsed = self._parse_symbol(symbol)
        if not parsed:
            return None

        exchange = parsed['exchange']
        sub_dir = parsed['sub_dir']
        code = parsed['code']

        # 频率映射到文件名后缀（仅日线/小时/分钟有本地文件）
        freq_suffix_map = {'1d': 'd', '1h': 'h', '1m': 'm'}
        suffix = freq_suffix_map.get(frequency)
        if suffix is None:
            return None  # 不支持的频率，不默默回退到日线

        # 在子目录中查找匹配的文件（大小写不敏感）
        base_dir = self.data_root / "code" / "d" / exchange
        sub_dir_path = self._find_dir_insensitive(base_dir, sub_dir)
        if sub_dir_path is None:
            return None

        # 构建候选文件名列表（优先精确匹配，再尝试月份缩写回退）
        candidates = [f"{code}_{suffix}.csv"]
        # 如果 code 是 "品种+4位数字"（如 jm2609），回退到 "品种+2位月份"（jm09）
        m = _re.match(r'^([a-zA-Z]+)(\d{4})$', code)
        if m:
            product_part = m.group(1)
            month_part = m.group(2)[2:]  # 取后2位月份
            candidates.append(f"{product_part}{month_part}_{suffix}.csv")

        for candidate in candidates:
            candidate_lower = candidate.lower()
            try:
                for f in sub_dir_path.iterdir():
                    if f.is_file() and f.name.lower() == candidate_lower:
                        return f
            except (OSError, PermissionError):
                pass

        return None

    @staticmethod
    def _find_dir_insensitive(parent: Path, name: str) -> Optional[Path]:
        """在父目录中大小写不敏感地查找子目录"""
        name_lower = name.lower()
        try:
            for d in parent.iterdir():
                if d.is_dir() and d.name.lower() == name_lower:
                    return d
        except (OSError, PermissionError):
            pass
        return None

    def _parse_symbol(self, symbol: str) -> Optional[dict]:
        """解析品种代码（子目录大小写依据交易所约定自动检测，不硬编码）"""
        # 防御：zs_ 前缀无后缀时自动补全 .IDX
        # （如 zs_000001 → zs_000001.IDX，确保调用方未标准化时也能正常工作）
        if '.' not in symbol:
            if symbol.startswith('zs_'):
                symbol = f"{symbol}.IDX"
            else:
                return None

        code, exchange = symbol.split('.')
        exchange = exchange.upper()

        exchange_map = {
            'SH': 'sse', 'SZ': 'szse', 'BJ': 'bse',
            'SHFE': 'shfe', 'DCE': 'dce', 'CZCE': 'czce',
            'CFFEX': 'cffex', 'INE': 'ine', 'GFEX': 'gfex',
            # 实际使用的交易所后缀
            'SSE': 'sse', 'SZSE': 'szse', 'BSE': 'bse',
            # 指数
            'IDX': 'idx',
        }
        exchange_dir = exchange_map.get(exchange, exchange.lower())

        import re
        sub_dir = re.sub(r'\d+', '', code)
        # 股票类交易所：子目录为代码前3位
        _STOCK_EXCHANGES = {'SH', 'SZ', 'BJ', 'SSE', 'SZSE', 'BSE'}
        # 期货类交易所（列表仅用于识别是否为期货，大小写约定由 SymbolRegistry 动态提供）
        _FUTURE_EXCHANGES = {'SHFE', 'DCE', 'CZCE', 'CFFEX', 'INE', 'GFEX'}
        # 指数：子目录取代码前4位（如 zs_000001 → zs_0）
        if exchange == 'IDX':
            sub_dir = code[:4]
        elif exchange in _STOCK_EXCHANGES:
            sub_dir = code[:3]
        elif exchange in _FUTURE_EXCHANGES:
            # 从 SymbolRegistry 获取该交易所的品种代码大小写约定（基于文件系统自动检测）
            try:
                from src.core.utils.symbol_registry import SymbolRegistry
                reg = SymbolRegistry()
                if reg.is_exchange_uppercase(exchange):
                    sub_dir = sub_dir.upper()
                else:
                    sub_dir = sub_dir.lower()
            except Exception:
                # 回退：根据交易所名推断（CZCE/CFFEX 大写，其余小写）
                if exchange in ('CZCE', 'CFFEX'):
                    sub_dir = sub_dir.upper()
                else:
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
            '成交量': 'volume', '成交额': 'amount', '成交金额': 'amount',
            '持仓量': 'open_interest', '换手率': 'turnover_rate',
            '持仓市值': 'holding_amount', '涨跌': 'change_value',
            '涨跌幅度': 'change_rate',
        }
        df.rename(columns=column_map, inplace=True)

        for col in ['open', 'high', 'low', 'close']:
            if col not in df.columns:
                df[col] = df.get('close', 0)

        return df