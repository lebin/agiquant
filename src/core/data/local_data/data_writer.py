#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/local_data/data_writer.py

"""
CSV数据写入器 - 按日期去重追加

功能：
1. 将 K 线数据写入 CSV 文件
2. 按日期去重（保留最新数据）
3. 遵循《本地K线数据使用规范》的路径规则

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用 pandas 读写 CSV
- 自动创建目录
"""

import pandas as pd
from pathlib import Path
from typing import Optional
from src.config.settings import settings
from src.core.utils.logger import logger


class DataWriter:
    """CSV数据写入器 - 按日期去重追加"""

    def __init__(self):
        self.data_root = Path(settings.DATA_ROOT).expanduser()
        self.auto_save = settings.AUTO_SAVE_CSV

    def append_to_csv(self, df: pd.DataFrame, symbol: str, frequency: str = "1d") -> bool:
        """按日期去重追加写入CSV"""
        if not self.auto_save:
            logger.debug("自动保存CSV已禁用")
            return False

        if df.empty:
            logger.warning("数据为空，跳过写入")
            return False

        parsed = self._parse_symbol(symbol)
        if not parsed:
            logger.warning(f"无法解析品种代码: {symbol}")
            return False

        file_path = self._get_file_path(parsed, frequency)
        if not file_path:
            return False

        file_path.parent.mkdir(parents=True, exist_ok=True)

        df_to_save = df.copy()
        if 'datetime' not in df_to_save.columns:
            if df_to_save.index.name == 'datetime' or isinstance(df_to_save.index, pd.DatetimeIndex):
                df_to_save['datetime'] = df_to_save.index
            else:
                logger.warning("数据缺少 datetime 索引，无法写入")
                return False

        if file_path.exists():
            try:
                existing = pd.read_csv(file_path, encoding='utf-8')
                if '日期' in existing.columns:
                    existing.rename(columns={'日期': 'datetime'}, inplace=True)
                existing['datetime'] = pd.to_datetime(existing['datetime'])

                combined = pd.concat([existing, df_to_save])
                combined = combined.drop_duplicates(subset=['datetime'], keep='last')
                combined = combined.sort_values('datetime')
                combined.to_csv(file_path, index=False, encoding='utf-8')

                logger.info(f"CSV数据已追加: {file_path} ({len(df_to_save)} 条新数据)")
                return True
            except Exception as e:
                logger.error(f"合并CSV失败: {e}")
                return False

        try:
            df_to_save.to_csv(file_path, index=False, encoding='utf-8')
            logger.info(f"CSV数据已创建: {file_path} ({len(df_to_save)} 条)")
            return True
        except Exception as e:
            logger.error(f"写入CSV失败: {e}")
            return False

    def _parse_symbol(self, symbol: str) -> Optional[dict]:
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
            # 期货：CZCE/CFFEX 子目录大写，其余小写
            if exchange in ('CZCE', 'CFFEX'):
                sub_dir = sub_dir.upper()
            else:
                sub_dir = sub_dir.lower()

        return {'exchange': exchange_dir, 'sub_dir': sub_dir, 'code': code}

    def _get_file_path(self, parsed: dict, frequency: str) -> Optional[Path]:
        freq_map = {'1d': 'd', '1h': 'h', '1m': 'm'}
        suffix = freq_map.get(frequency)
        if suffix is None:
            return None

        import re
        code = parsed['code']
        # 期货代码转换为月份代码（rb2605 → rb05），遵循《本地K线数据使用规范》
        m = re.match(r'^([a-zA-Z]+)(\d{4})$', code)
        if m:
            code = m.group(1) + m.group(2)[2:]

        file_name = f"{code}_{suffix}.csv"
        return self.data_root / "code" / "d" / parsed['exchange'] / parsed['sub_dir'] / file_name