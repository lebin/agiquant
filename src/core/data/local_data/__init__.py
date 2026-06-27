#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/local_data/__init__.py

"""
本地数据模块

功能：
1. 从本地 CSV 文件加载历史 K 线数据
2. K线仿真引擎（合规模式，默认关闭）
3. 生成模拟数据（备用模板）
4. 写入 CSV 数据文件
5. 实时行情仿真（完全自包含）
6. K线数据下载（各交易所官网 + 搜狐/腾讯）
7. K线数据转换与标准化
8. 除权除息数据更新
9. 期货主力合约判断
10. 数据更新统一调度

设计原则：
- 所有功能不依赖任何第三方数据源 SDK
- 仅使用 Python 标准库和 pandas
- 开箱即用，无需额外配置
- 合规模式确保数据不可逆向还原
"""

# 原有内置数据模块
from .data_loader import BuiltinDataLoader
from .data_simulator import KLineSimulator
from .data_generator import DataGenerator
from .data_writer import DataWriter
from .realtime_simulator import RealtimeSimulator

# K线下载
from .kline_download import (
    download_kline, download_future_klines,
    download_today_stock_kline, download_today_zs_kline,
    download_his_stock_kline_list, download_his_zs_kline_list,
    download_today_all_stock_klines,
    HolidayManager, holiday_manager,
)

# K线转换
from .kline_convert import (
    parse_and_generate_klines, parse_and_generate_all,
    parse_kline_dce, parse_kline_czce, parse_kline_shfe_or_ine,
    parse_kline_cffex, parse_kline_gfex, parse_stock_kline,
    get_sub_dir, get_product_code,
    get_last_date_klines_file, get_last_download_klines_file,
)

# 除权除息
from .equity_update import (
    init_or_update_all_equity, get_stock_equity,
    get_last_stock_equity, Equity,
)

# 主力合约
from .main_future import (
    init_or_update_all_main_future, get_all_main_future_contracts,
    get_last_main_future_contract, is_last_main_future,
)

# 数据更新调度器
from .data_updater import DataUpdater

__all__ = [
    # 原有
    'BuiltinDataLoader',
    'KLineSimulator',
    'DataGenerator',
    'DataWriter',
    'RealtimeSimulator',
    # 下载
    'download_kline', 'download_future_klines',
    'download_today_stock_kline', 'download_today_zs_kline',
    'download_his_stock_kline_list', 'download_his_zs_kline_list',
    'download_today_all_stock_klines',
    'HolidayManager', 'holiday_manager',
    # 转换
    'parse_and_generate_klines', 'parse_and_generate_all',
    'parse_kline_dce', 'parse_kline_czce', 'parse_kline_shfe_or_ine',
    'parse_kline_cffex', 'parse_kline_gfex', 'parse_stock_kline',
    'get_sub_dir', 'get_product_code',
    'get_last_date_klines_file', 'get_last_download_klines_file',
    # 除权除息
    'init_or_update_all_equity', 'get_stock_equity',
    'get_last_stock_equity', 'Equity',
    # 主力合约
    'init_or_update_all_main_future', 'get_all_main_future_contracts',
    'get_last_main_future_contract', 'is_last_main_future',
    # 调度
    'DataUpdater',
]
