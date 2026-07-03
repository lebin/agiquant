#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/cli/commands/data_update.py

"""
本地数据下载与更新 CLI 命令

功能：
1. 检查本地 K 线数据状态
2. 智能策略决策（全量/早间/晚间/跳过）
3. 执行下载与转换

对应原来的 sh/agiquant.sh 中的 cmd_kline() 函数，
现在所有检查/决策/执行逻辑都在 Python 中实现，不依赖 shell。

用法:
    python -m src.cli data             # 自动智能更新（默认）
    python -m src.cli data --check     # 仅检查数据状态
    python -m src.cli data --force     # 强制全量更新
    python -m src.cli data --morning   # 仅早间更新
    python -m src.cli data --evening   # 仅晚间更新
"""

import os
import time
import traceback
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional, Tuple


# ==================== 配置 ====================

# 交易所名称映射
EXCHANGE_NAMES = {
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
    'zs':    '指数',
    'fund':  '基金',
}


def _get_data_root() -> str:
    """获取 DATA_ROOT 路径"""
    data_root = os.environ.get('DATA_ROOT', '')
    if not data_root:
        try:
            from src.config.settings import settings
            data_root = settings.DATA_ROOT
        except Exception:
            project_root = os.path.dirname(
                os.path.dirname(
                    os.path.dirname(
                        os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                    )
                )
            )
            data_root = os.path.join(project_root, 'data')
    return os.path.expanduser(data_root)


# ==================== Phase 1: 状态检查 ====================


def check_status(data_root: str) -> dict:
    """
    检查本地 K 线数据状态

    Returns:
        dict: {
            'markets': {exchange_name: (count, size, latest_date)},
            'total_files': int,
            'total_size_mb': float,
            'has_raw': bool,
            'raw_count': int,
            'has_equity': bool,
            'has_main': bool,
            'has_holidays': bool,
            'missing_aux': list,
            'last_download_mtime': Optional[datetime],
        }
    """
    kline_dir = Path(data_root) / 'code' / 'd'
    original_dir = Path(data_root) / 'original' / 'new' / 'd'

    # 1.1 各市场统计
    markets: Dict[str, Tuple[int, int, Optional[datetime]]] = {}
    if kline_dir.exists():
        for exchange_dir in sorted(kline_dir.iterdir()):
            if not exchange_dir.is_dir():
                continue
            count = 0
            size = 0
            latest_date: Optional[datetime] = None
            for sub_dir in exchange_dir.iterdir():
                if sub_dir.is_dir():
                    for f in sub_dir.glob('*_d.csv'):
                        count += 1
                        fs = f.stat().st_size
                        size += fs
                        mtime = datetime.fromtimestamp(f.stat().st_mtime)
                        if latest_date is None or latest_date < mtime:
                            latest_date = mtime
            if count > 0:
                markets[exchange_dir.name] = (count, size, latest_date)

    total_files = sum(m[0] for m in markets.values())
    total_size = sum(m[1] for m in markets.values())

    # 1.2 原始下载数据
    has_raw = False
    raw_count = 0
    if original_dir.exists():
        orig_files = list(original_dir.rglob('*'))
        raw_count = sum(1 for f in orig_files if f.is_file())
        if raw_count > 0:
            has_raw = True

    # 1.3 辅助数据
    has_equity = (Path(data_root) / 'equity').exists() and \
        any((Path(data_root) / 'equity').glob('*.json'))
    has_main = (Path(data_root) / 'main').exists() and \
        any((Path(data_root) / 'main').glob('*.json'))
    has_holidays = (Path(data_root) / 'holidays.json').exists()

    missing_aux = []
    if not has_equity:
        missing_aux.append('除权除息')
    if not has_main:
        missing_aux.append('主力合约映射')
    if not has_holidays:
        missing_aux.append('节假日数据')

    # 1.4 上次下载时间
    last_download_mtime: Optional[datetime] = None
    last_file = Path(data_root) / 'last' / 'last_download_klines.json'
    if last_file.exists():
        last_download_mtime = datetime.fromtimestamp(last_file.stat().st_mtime)

    return {
        'markets': markets,
        'total_files': total_files,
        'total_size_mb': total_size / (1024 * 1024),
        'has_raw': has_raw,
        'raw_count': raw_count,
        'has_equity': has_equity,
        'has_main': has_main,
        'has_holidays': has_holidays,
        'missing_aux': missing_aux,
        'last_download_mtime': last_download_mtime,
        'kline_dir': kline_dir,
        'original_dir': original_dir,
    }


def print_status(status: dict) -> None:
    """打印数据状态（Phase 1 输出）"""
    print()
    print('=' * 50)
    print('  【Phase 1】检查本地K线数据状态')
    print('=' * 50)
    print()

    markets = status['markets']
    total_files = status['total_files']
    total_size_mb = status['total_size_mb']

    if total_files == 0:
        print('  ⚠ 无本地K线数据')
    else:
        for ex in sorted(markets.keys()):
            count, size, latest_date = markets[ex]
            name = EXCHANGE_NAMES.get(ex, ex)
            size_mb = size / (1024 * 1024)
            latest_str = latest_date.strftime('%Y-%m-%d %H:%M') if latest_date else '-'
            print(f'  ✓ {name}: {count} 个品种 ({size_mb:.1f} MB)  最新: {latest_str}')
        print(f'  总计: {total_files} 个品种, {total_size_mb:.1f} MB')

    if status['has_raw']:
        print(f'  原始下载数据: {status["raw_count"]} 个文件')
    else:
        print('  原始下载数据: 无')

    missing = status['missing_aux']
    if missing:
        print(f'  ⚠ 缺失辅助数据: {", ".join(missing)}')
    else:
        print('  ✓ 辅助数据完整（除权除息、主力合约、节假日）')

    print()


# ==================== Phase 2: 策略决策 ====================


def decide_strategy(status: dict, force: bool = False) -> Tuple[Optional[str], bool]:
    """
    智能策略决策：根据时间、数据状态决定执行方案

    Args:
        status: check_status() 返回的状态 dict
        force: 是否强制全量

    Returns:
        (decision, need_convert)
        decision 可以是 'all', 'morning', 'evening', 或 None(跳过)
    """
    today = datetime.now()
    is_weekday = today.weekday() < 5
    now_hour = today.hour
    total_files = status['total_files']
    markets = status['markets']
    last_download_mtime = status['last_download_mtime']

    print('【Phase 2】智能策略决策')
    print()

    if force:
        print('  强制模式 → 全量更新 (all)')
        print()
        return 'all', _need_convert(status)

    if total_files == 0:
        print('  无本地数据 → 全量更新 (all)')
        print()
        return 'all', _need_convert(status)

    if now_hour >= 17 and is_weekday:
        # 收盘后 → 检查是否需要晚间更新
        need_update = True
        if last_download_mtime and last_download_mtime.date() == today.date():
            today_has_data = False
            for ex_dir in ['sse', 'szse', 'dce', 'czce', 'shfe', 'ine', 'cffex', 'gfex']:
                if ex_dir in markets:
                    _, _, latest = markets[ex_dir]
                    if latest and latest.date() >= today.date():
                        today_has_data = True
                        break
            if today_has_data:
                need_update = False

        if need_update:
            print('  收盘后时段 → 晚间更新 (evening)')
            print()
            return 'evening', _need_convert(status)
        else:
            print('  今日数据已存在 → 跳过下载')
            return None, _need_convert(status)

    if is_weekday and now_hour < 17:
        print('  交易日盘中 → 早间更新 (morning)')
        print()
        return 'morning', _need_convert(status)

    # 周末/假日
    days_since = 999
    if last_download_mtime:
        days_since = (today - last_download_mtime).days

    if days_since > 3:
        print(f'  距上次更新 {days_since} 天 → 全量更新 (all)')
        print()
        return 'all', _need_convert(status)
    else:
        print('  非交易日，数据已为最新 → 跳过下载')
        return None, _need_convert(status)


def _need_convert(status: dict) -> bool:
    """判断是否需要转换数据"""
    if status['missing_aux']:
        return True
    if not status['has_raw']:
        return False

    markets = status['markets']
    original_dir = status['original_dir']

    # 找最新的 CSV 时间
    last_csv_time: Optional[datetime] = None
    if markets:
        for _, _, latest in markets.values():
            if latest and (last_csv_time is None or latest > last_csv_time):
                last_csv_time = latest

    # 找最新的原始数据时间
    newest_raw_time: Optional[datetime] = None
    for f in original_dir.rglob('*'):
        if f.is_file():
            ft = datetime.fromtimestamp(f.stat().st_mtime)
            if newest_raw_time is None or ft > newest_raw_time:
                newest_raw_time = ft

    return (
        newest_raw_time is not None
        and (last_csv_time is None or newest_raw_time > last_csv_time)
    )


# ==================== Phase 3: 执行 ====================


def execute_update(decision: Optional[str], need_convert: bool) -> None:
    """
    执行数据更新

    Args:
        decision: 'all', 'morning', 'evening', 或 None(跳过下载)
        need_convert: 是否执行数据转换
    """
    has_work = decision is not None or need_convert

    if not has_work:
        print('【Phase 3】数据已是最新，无需任何操作 ✓')
        return

    try:
        from src.core.data.local_data.data_updater import DataUpdater
        updater = DataUpdater()

        # 3.1 下载更新
        if decision:
            task_names = {
                'all': '全量更新',
                'morning': '早间更新',
                'evening': '晚间更新',
            }
            print(f'【Phase 3】执行{task_names.get(decision, decision)}...')
            print()

            if decision == 'all':
                updater.run_all()
            elif decision == 'morning':
                updater.update_all_morning()
            elif decision == 'evening':
                updater.update_all_evening()

            print()
            print(f'  ✓ {task_names.get(decision, decision)}完成')

        # 3.2 数据转换
        if need_convert:
            print()
            print('【Phase 3】执行K线数据转换...')
            print()

            from src.core.data.local_data.kline_convert import parse_and_generate_all
            parse_and_generate_all()

            print()
            print('  ✓ K线数据转换完成')

    except Exception as e:
        print(f'  ✗ 执行失败: {e}')
        traceback.print_exc()
        raise SystemExit(1)


# ==================== CLI 命令入口 ====================


def cmd_data(args) -> None:
    """数据下载更新主命令"""
    data_root = _get_data_root()

    # Phase 1: 状态检查
    status = check_status(data_root)
    print_status(status)

    # --check 模式：仅检查
    if args.check:
        print('【Phase 2】仅检查模式，跳过更新')
        today = datetime.now()
        is_weekday = today.weekday() < 5
        now_hour = today.hour
        if status['total_files'] == 0:
            print('  建议: agiquant data')
        elif now_hour >= 17 and is_weekday:
            print('  建议: agiquant data (将自动执行晚间更新)')
        elif is_weekday:
            print('  建议: agiquant data (将自动执行早间更新)')
        else:
            print('  数据已就绪')
        return

    # Phase 2: 策略决策
    decision, need_convert = decide_strategy(status, force=args.force)

    # 特殊模式
    if args.morning:
        decision = 'morning'
        print('  指定模式 → 早间更新 (morning)')
        print()
    elif args.evening:
        decision = 'evening'
        print('  指定模式 → 晚间更新 (evening)')
        print()

    # Phase 3: 执行
    execute_update(decision, need_convert)



