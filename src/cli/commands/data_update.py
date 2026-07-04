#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/cli/commands/data_update.py

"""
本地数据下载与更新 CLI 命令

对 src/core/data/local_data/data_updater.py 中 DataUpdater 定时任务功能
提供手工执行一次的能力，不做任何自定义逻辑。

数据状态检查复用 src/core/data/local_data/data_checker.py。

用法:
    python -m src.cli data --task all            全量更新（默认）
    python -m src.cli data --task check           检查本地数据状态
    python -m src.cli data --task morning         早间更新
    python -m src.cli data --task evening         晚间更新
    python -m src.cli data --task future_kline    期货日线下载
    python -m src.cli data --task equity          除权除息更新
    python -m src.cli data --task main_future     主力合约更新
    python -m src.cli data --task stock_kline     股票历史K线
    python -m src.cli data --task zs_kline        指数历史K线
    python -m src.cli data --task today_stock     今日股票K线
    python -m src.cli data --task today_zs        今日指数K线
    python -m src.cli data --task convert         转换K线数据
"""

from src.core.data.local_data.data_updater import DataUpdater


def cmd_data(args) -> None:
    """数据下载更新主命令 — 直接转发到 DataUpdater"""
    updater = DataUpdater()

    # equity 任务支持 --prefix 参数，按前缀过滤
    if args.task == 'equity' and getattr(args, 'prefix', None):
        prefix_str = args.prefix
        prefixes = [p.strip() for p in prefix_str.split(',') if p.strip()]
        updater.update_equity_data(prefixes=prefixes)
        return

    # stock_kline 支持 --market 和 --type 参数
    market = getattr(args, 'market', None)
    asset_type = getattr(args, 'type', None)

    if (market or asset_type) and args.task == 'stock_kline':
        updater.download_his_stock_klines(exchange=market, asset_type=asset_type)
        return

    # future_kline / convert 任务支持 --exchange 参数，按交易所过滤
    exchange = getattr(args, 'exchange', None)

    if exchange and args.task == 'future_kline':
        updater.download_and_convert_future_klines(exchange=exchange)
        return
    if exchange and args.task == 'convert':
        updater._convert_future_by_exchange(exchange)
        return

    task_map = {
        'check': updater.check_status,
        'future_kline': updater.download_and_convert_future_klines,
        'equity': updater.update_equity_data,
        'main_future': updater.update_main_future,
        'stock_kline': updater.download_his_stock_klines,
        'zs_kline': updater.download_his_zs_klines,
        'today_stock': updater.download_today_stock_klines,
        'today_zs': updater.download_today_zs_kline,
        'convert': updater.convert_future_klines,
        'convert_stock': updater.convert_stock_klines,
        'convert_zs': updater.convert_index_klines,
        'morning': updater.update_all_morning,
        'evening': updater.update_all_evening,
        'all': updater.run_all,
    }

    func = task_map.get(args.task, updater.run_all)
    func()
