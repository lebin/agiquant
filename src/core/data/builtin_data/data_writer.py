#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/builtin_data/data_writer.py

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
            return False

        parsed = self._parse_symbol(symbol)
        if not parsed:
            return False

        file_path = self._get_file_path(parsed, frequency)
        if not file_path:
            return False

        # 确保目录存在
        file_path.parent.mkdir(parents=True, exist_ok=True)

        # 如果文件存在，合并去重
        if file_path.exists():
            try:
                existing = pd.read_csv(file_path, encoding='utf-8')
                if '日期' in existing.columns:
                    existing.rename(columns={'日期': 'datetime'}, inplace=True)
                existing['datetime'] = pd.to_datetime(existing['datetime'])

                # 准备新数据
                new_df = df.copy()
                if 'datetime' not in new_df.columns:
                    new_df['datetime'] = new_df.index

                # 合并去重
                combined = pd.concat([existing, new_df])
                combined = combined.drop_duplicates(subset=['datetime'], keep='last')
                combined = combined.sort_values('datetime')
                combined.to_csv(file_path, index=False, encoding='utf-8')
                logger.info(f"CSV数据已追加: {file_path} ({len(new_df)} 条)")
                return True
            except Exception as e:
                logger.error(f"合并CSV失败: {e}")
                return False

        # 新文件直接写入
        try:
            df_to_save = df.copy()
            if 'datetime' not in df_to_save.columns:
                df_to_save['datetime'] = df_to_save.index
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
            sub_dir = sub_dir.lower()

        return {'exchange': exchange_dir, 'sub_dir': sub_dir, 'code': code}

    def _get_file_path(self, parsed: dict, frequency: str) -> Optional[Path]:
        freq_map = {'1d': '1d', '1h': '1h', '1m': '1m'}
        file_name = f"{parsed['code']}_{freq_map.get(frequency, '1d')}.csv"
        return self.data_root / "code" / "d" / parsed['exchange'] / parsed['sub_dir'] / file_name