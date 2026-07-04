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
from typing import Optional, List, Tuple
from src.config.settings import settings
from src.core.utils.logger import logger
from src.core.data.local_data.path_utils import parse_symbol


class BuiltinDataLoader:
    """内置数据加载器（仅供特征提取使用）"""

    def __init__(self):
        """初始化数据加载器"""
        self.data_root = Path(settings.DATA_ROOT).expanduser()
        # 缓存格式: {cache_key: (df, file_mtime)}
        # file_mtime 用于检测文件更新，自动使缓存失效
        self._cache: dict = {}

    def load_data(self, symbol: str, frequency: str = "1d",
                  start_time: Optional[str] = None,
                  end_time: Optional[str] = None,
                  fields: Optional[List[str]] = None,
                  force_reload: bool = False) -> pd.DataFrame:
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
            force_reload: 强制重新加载（跳过缓存）

        Returns:
            原始K线DataFrame，数据不存在时返回空DataFrame
        """
        cache_key = f"{symbol}_{frequency}"
        if force_reload:
            self._cache.pop(cache_key, None)

        cached = self._cache.get(cache_key)
        if cached is not None:
            df, mtime = cached
            # 检查文件是否被更新（mtime 变化则缓存失效）
            file_path = self._find_data_file(symbol, frequency)
            if file_path and file_path.exists():
                current_mtime = file_path.stat().st_mtime
                if current_mtime > mtime:
                    self._cache.pop(cache_key, None)
                else:
                    df = df.copy()
                    return self._filter_dataframe(df, start_time, end_time, fields)
            else:
                # 文件已被删除，清除缓存
                self._cache.pop(cache_key, None)

        df = self._load(symbol, frequency)
        file_path = self._find_data_file(symbol, frequency)
        mtime = file_path.stat().st_mtime if file_path and file_path.exists() else 0
        self._cache[cache_key] = (df, mtime)
        return self._filter_dataframe(df.copy(), start_time, end_time, fields)

    def load_adjusted_data(self, symbol: str, frequency: str = "1d",
                           start_time: Optional[str] = None,
                           end_time: Optional[str] = None,
                           fields: Optional[List[str]] = None,
                           force_reload: bool = False) -> pd.DataFrame:
        """
        加载前复权K线数据（股票/基金专用）

        自动判断品种类型：
        - 股票/基金：应用前复权计算
        - 期货/指数：直接返回原始数据（不复权）

        Args:
            symbol: 品种代码
            frequency: K线周期
            start_time: 开始时间
            end_time: 结束时间
            fields: 需要的字段
            force_reload: 强制重新加载

        Returns:
            前复权后的K线DataFrame
        """
        df = self.load_data(symbol, frequency, start_time, end_time,
                            fields, force_reload)
        if df.empty:
            return df

        # 判断是否需要复权（股票/基金需要，期货/指数不需要）
        if self._needs_adjustment(symbol):
            from src.core.data.local_data.forward_adjust import ForwardAdjuster
            adj = ForwardAdjuster()
            df = adj.adjust(df, symbol)

        return df

    def _needs_adjustment(self, symbol: str) -> bool:
        """判断品种是否需要前复权"""
        # 指数：不复权
        if symbol.upper().startswith('ZS_') or '.IDX' in symbol.upper():
            return False
        # 期货：不复权（包含字母+数字格式）
        import re
        pure = symbol.split('.')[0] if '.' in symbol else symbol
        if re.match(r'^[A-Za-z]+\d+$', pure):
            return False
        # 6位数字：股票/基金，需要复权
        if re.match(r'^\d{6}$', pure):
            return True
        return False

    def _filter_dataframe(self, df: pd.DataFrame,
                          start_time: Optional[str],
                          end_time: Optional[str],
                          fields: Optional[List[str]]) -> pd.DataFrame:
        """对已加载的 DataFrame 按时间和字段过滤"""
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
        parsed = parse_symbol(symbol)
        if not parsed:
            return None

        exchange = parsed['exchange']
        sub_dir = parsed['sub_dir']
        code = parsed['code']

        # 频率映射到文件名后缀（本地仅存日/周/月线，分钟线实时获取）
        # 1d → d（日线目录）, 1w → w（周线目录）, 1M → m（月线目录）
        # 其他频率（1m/5m/15m/1h等）本地无文件，通过外部接口获取
        freq_suffix_map = {'1d': 'd', '1w': 'w', '1M': 'm'}
        suffix = freq_suffix_map.get(frequency)
        if suffix is None:
            return None  # 不支持的频率，不默默回退到日线

        # 在子目录中查找匹配的文件（大小写不敏感）
        base_dir = self.data_root / "code" / suffix / exchange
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
                if 'close' in df.columns:
                    fill_val = df['close']
                else:
                    fill_val = 0
                    if col == 'close':
                        logger.warning(f"close 列缺失，填充为0: {file_path}")
                    else:
                        logger.warning(f"{col} 列缺失，用0填充: {file_path}")
                if col != 'close' and 'close' not in df.columns:
                    logger.warning(f"{col} 列缺失且无close列，填充为0: {file_path}")
                    df[col] = 0
                else:
                    if col != 'close':
                        logger.warning(f"{col} 列缺失，用close列填充: {file_path}")
                    df[col] = fill_val

        return df