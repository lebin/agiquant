#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/local_data/data_checker.py

"""
本地数据状态检查器

提供统一的数据状态检查能力，供 data_updater.py（调度层）和
data_update.py（CLI 层）复用。

检查范围：
- 日线 K 线数据（data/code/d/）
- 原始下载数据（data/original/new/d/）
- 辅助数据（除权除息、主力合约、节假日）
- 上次下载时间
- 基础配置文件

使用示例：
    from src.core.data.local_data.data_checker import DataChecker
    checker = DataChecker()
    status = checker.check_all()
    checker.print_status(status)
"""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from src.config.settings import settings
from src.core.data.local_data.data_date_mgr import (
    get_all_exchange_last_dates,
    get_most_recent_download_date,
)

# 交易所名称映射
EXCHANGE_NAMES: Dict[str, str] = {
    'sse':   '股票-上交所(SSE)',
    'szse':  '股票-深交所(SZSE)',
    'bse':   '股票-北交所(BSE)',
    'dce':   '期货-大商所(DCE)',
    'czce':  '期货-郑商所(CZCE)',
    'shfe':  '期货-上期所(SHFE)',
    'ine':   '期货-能源中心(INE)',
    'cffex': '期货-中金所(CFFEX)',
    'gfex':  '期货-广期所(GFEX)',
    'idx':   '指数',
}


class DataChecker:
    """本地数据状态检查器"""

    def __init__(self, data_root: Optional[str] = None):
        self.data_root = data_root or settings.DATA_ROOT

    # ==================== K 线数据 ====================

    def check_kline_data(self) -> Dict[str, Any]:
        """
        检查本地日线 K 线数据

        Returns:
            {
                'markets': {exchange_name: (file_count, total_size_bytes, latest_data_date_str)},
                'total_files': int,
                'total_size_mb': float,
                'kline_dir': Path,
            }

        注意: 各交易所的最新日期从 data/last/last_date_klines.json 读取
        （记录的是数据转换完成时的实际交易日期），而不是文件修改时间。
        """
        kline_dir = Path(self.data_root) / 'code' / 'd'
        markets: Dict[str, Tuple[int, int, Optional[str]]] = {}

        # 从 last_date_klines.json 获取各交易所最后数据日期
        exchange_dates = get_all_exchange_last_dates()

        if kline_dir.exists():
            for exchange_dir in sorted(kline_dir.iterdir()):
                if not exchange_dir.is_dir():
                    continue
                count = 0
                size = 0
                for sub_dir in exchange_dir.iterdir():
                    if sub_dir.is_dir():
                        for f in sub_dir.glob('*_d.csv'):
                            count += 1
                            size += f.stat().st_size
                if count > 0:
                    latest_str = exchange_dates.get(exchange_dir.name)
                    markets[exchange_dir.name] = (count, size, latest_str)

        total_files = sum(m[0] for m in markets.values())
        total_size = sum(m[1] for m in markets.values())

        return {
            'markets': markets,
            'total_files': total_files,
            'total_size_mb': total_size / (1024 * 1024),
            'kline_dir': kline_dir,
        }

    # ==================== 原始下载数据 ====================

    def check_original_data(self) -> Dict[str, Any]:
        """
        检查原始下载数据

        Returns:
            {'has_raw': bool, 'raw_count': int, 'original_dir': Path}
        """
        original_dir = Path(self.data_root) / 'original' / 'new' / 'd'
        has_raw = False
        raw_count = 0
        if original_dir.exists():
            orig_files = list(original_dir.rglob('*'))
            raw_count = sum(1 for f in orig_files if f.is_file())
            if raw_count > 0:
                has_raw = True

        return {
            'has_raw': has_raw,
            'raw_count': raw_count,
            'original_dir': original_dir,
        }

    # ==================== 辅助数据 ====================

    def check_auxiliary_data(self) -> Dict[str, Any]:
        """
        检查辅助数据（除权除息、主力合约、节假日）

        Returns:
            {
                'has_equity': bool,
                'has_main': bool,
                'has_holidays': bool,
                'missing': [str, ...],
            }
        """
        data_path = Path(self.data_root)

        has_equity = (data_path / 'equity').exists() and \
            any((data_path / 'equity').glob('*.json'))
        has_main = (data_path / 'main').exists() and \
            any((data_path / 'main').glob('*.json'))
        has_holidays = (data_path / 'holidays.json').exists()

        missing = []
        if not has_equity:
            missing.append('除权除息')
        if not has_main:
            missing.append('主力合约映射')
        if not has_holidays:
            missing.append('节假日数据')

        return {
            'has_equity': has_equity,
            'has_main': has_main,
            'has_holidays': has_holidays,
            'missing': missing,
        }

    # ==================== 上次下载时间 ====================

    def check_last_download(self) -> Dict[str, Any]:
        """
        检查上次下载时间

        从 last_download_klines.json 内容中获取最近一次下载日期，
        同时提供文件修改时间作为参考。

        Returns:
            {
                'last_download_mtime': Optional[datetime],  # 文件修改时间
                'last_download_date': Optional[str],         # 内容中最新的下载日期
                'last_file': Path,
            }
        """
        last_file = Path(self.data_root) / 'last' / 'last_download_klines.json'
        last_download_mtime: Optional[datetime] = None
        last_download_date: Optional[str] = None
        if last_file.exists():
            last_download_mtime = datetime.fromtimestamp(last_file.stat().st_mtime)
            last_download_date = get_most_recent_download_date()
        return {
            'last_download_mtime': last_download_mtime,
            'last_download_date': last_download_date,
            'last_file': last_file,
        }

    # ==================== 基础配置文件 ====================

    def check_base_config(self) -> Dict[str, Any]:
        """
        检查基础配置文件

        Returns:
            {
                'has_stock_codes': bool,
                'has_fund_codes': bool,
                'has_future_config': bool,
                'has_zs_codes': bool,
                'missing': [str, ...],
            }
        """
        base_dir = Path(self.data_root) / 'base'
        files = {
            'stock_codes': 'stock_codes.csv',
            'fund_codes': 'fund_codes.csv',
            'future_config': 'future_config.csv',
            'zs_codes': 'zscodes.csv',
        }
        file_labels = {
            'stock_codes': '股票代码映射',
            'fund_codes': '基金代码映射',
            'future_config': '期货配置',
            'zs_codes': '指数映射',
        }

        result: Dict[str, bool] = {}
        missing = []
        for key, filename in files.items():
            exists = (base_dir / filename).exists()
            result[f'has_{key}'] = exists
            if not exists:
                missing.append(file_labels.get(key, key))

        result['missing'] = missing
        return result

    # ==================== 综合检查 ====================

    def check_all(self) -> Dict[str, Any]:
        """
        综合检查所有本地数据状态

        Returns:
            合并后的完整状态 dict，包含所有子检查的结果
        """
        kline = self.check_kline_data()
        original = self.check_original_data()
        auxiliary = self.check_auxiliary_data()
        last_download = self.check_last_download()
        base_config = self.check_base_config()

        return {
            **kline,
            **original,
            **auxiliary,
            **last_download,
            'base_config': base_config,
        }

    # ==================== 格式化输出 ====================

    @staticmethod
    def print_status(status: Dict[str, Any]) -> None:
        """以可读格式打印数据状态"""
        print()
        print('=' * 56)
        print('  本地数据状态检查')
        print('=' * 56)
        print()

        # ---- K 线数据 ----
        markets = status.get('markets', {})
        total_files = status.get('total_files', 0)
        total_size_mb = status.get('total_size_mb', 0.0)

        print('─' * 40)
        print('  [日线 K 线数据]  data/code/d/')
        print('─' * 40)
        if total_files == 0:
            print('  ⚠ 无本地日线 K 线数据')
        else:
            for ex in sorted(markets.keys()):
                count, size, latest_date = markets[ex]
                name = EXCHANGE_NAMES.get(ex, ex)
                size_mb = size / (1024 * 1024)
                if latest_date and len(latest_date) == 8:
                    latest_str = f"{latest_date[:4]}-{latest_date[4:6]}-{latest_date[6:8]}"
                else:
                    latest_str = latest_date or '-'
                print(f'  ✓ {name}: {count} 品种 ({size_mb:.1f} MB)  最新: {latest_str}')
            print(f'  合计: {total_files} 品种, {total_size_mb:.1f} MB')
        print()

        # ---- 原始下载数据 ----
        print('─' * 40)
        print('  [原始下载数据]  data/original/')
        print('─' * 40)
        if status.get('has_raw'):
            print(f'  ✓ 有 {status["raw_count"]} 个待转换的原始文件')
        else:
            print('  - 无待转换的原始文件')
        print()

        # ---- 辅助数据 ----
        print('─' * 40)
        print('  [辅助数据]')
        print('─' * 40)
        checks = [
            ('除权除息数据', status.get('has_equity', False)),
            ('主力合约映射', status.get('has_main', False)),
            ('节假日数据', status.get('has_holidays', False)),
        ]
        for label, ok in checks:
            print(f'  {"✓" if ok else "⚠"} {label}')
        missing = status.get('missing', [])
        if missing:
            print(f'  ⚠ 缺失: {", ".join(missing)}')
        else:
            print('  ✓ 辅助数据完整')
        print()

        # ---- 基础配置 ----
        bc = status.get('base_config', {})
        print('─' * 40)
        print('  [基础配置文件]  data/base/')
        print('─' * 40)
        config_checks = [
            ('股票代码映射', bc.get('has_stock_codes', False)),
            ('基金代码映射', bc.get('has_fund_codes', False)),
            ('期货配置', bc.get('has_future_config', False)),
            ('指数映射', bc.get('has_zs_codes', False)),
        ]
        for label, ok in config_checks:
            print(f'  {"✓" if ok else "⚠"} {label}')
        bc_missing = bc.get('missing', [])
        if bc_missing:
            print(f'  ⚠ 缺失: {", ".join(bc_missing)}')
        print()

        # ---- 上次下载时间 ----
        print('─' * 40)
        print('  [上次下载时间]')
        print('─' * 40)
        last = status.get('last_download_date')
        if last:
            print(f'  最近一次下载: {last[:4]}-{last[4:6]}-{last[6:8]}')
        else:
            print('  - 无下载记录')
        print()

    @staticmethod
    def to_summary(status: Dict[str, Any]) -> str:
        """生成一行摘要字符串"""
        total = status.get('total_files', 0)
        size_mb = status.get('total_size_mb', 0.0)
        missing = status.get('missing', []) + status.get('base_config', {}).get('missing', [])
        parts = [f'日线: {total}品种({size_mb:.1f}MB)']
        if missing:
            parts.append(f'缺失: {",".join(missing)}')
        else:
            parts.append('辅助数据完整')
        return ' | '.join(parts)
