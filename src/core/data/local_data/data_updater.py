#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/local_data/data_updater.py

"""
本地数据下载与更新统一入口

基于 Java 工具类翻译为 Python，提供可复用的本地数据下载与更新工具。

定时任务配置建议：

1. 每个交易日上午5~6点执行一次：
   - equity_update.init_or_update_all_equity()     # 除权除息更新
   - kline_download.download_his_stock_kline_list() # 股票历史K线
   - kline_download.download_his_zs_kline_list()    # 指数历史K线

2. 每个交易日收盘后17~20点执行一次：
   - kline_download.download_future_klines()        # 期货日线下载
   - kline_download.download_today_all_stock_klines()# 股票当日K线
   - kline_download.download_today_zs_kline()       # 指数当日K线

3. 每天收盘后19~20点执行一次：
   - main_future.init_or_update_all_main_future()   # 主力合约更新

4. K线数据转换（在下载完成后执行）：
   - kline_convert.parse_and_generate_all()         # 解析统一转换

使用示例：
    # 独立运行
    python -m src.core.data.data_updater --task=future_kline
    python -m src.core.data.data_updater --task=equity
    python -m src.core.data.data_updater --task=all

    # 在代码中调用
    from src.core.data.data_updater import DataUpdater
    updater = DataUpdater()
    updater.update_equity_data()
    updater.download_and_convert_future_klines()
"""

import argparse
import sys
import time
from datetime import datetime

from src.config.settings import settings
from src.core.utils.logger import logger
from src.core.data.local_data.kline_convert import (
    parse_and_generate_future_klines,
    parse_and_generate_stock_klines,
    parse_and_generate_index_klines,
)


class DataUpdater:
    """本地数据下载与更新器"""

    def __init__(self):
        self.data_root = settings.DATA_ROOT

    # ==================== 除权除息 ====================

    def update_equity_data(self, prefixes: list = None) -> None:
        """
        更新除权除息数据

        Args:
            prefixes: 可选，只更新指定前缀的证券代码（如 ['600', '000']）

        定时：每个交易日上午5~6点执行一次
        """
        from src.core.data.local_data.equity_update import init_or_update_all_equity
        logger.info("=" * 50)
        logger.info("开始更新除权除息数据...")
        if prefixes:
            logger.info(f"前缀过滤: {prefixes}")
        logger.info("=" * 50)
        init_or_update_all_equity(prefixes=prefixes)
        logger.info("除权除息数据更新完成")

    # ==================== 期货K线 ====================

    def download_future_klines(self) -> None:
        """
        下载期货日线数据

        定时：每个交易日收盘后17~20点执行一次
        """
        from src.core.data.local_data.kline_download import download_future_klines
        logger.info("=" * 50)
        logger.info("开始下载期货日线数据...")
        logger.info("=" * 50)
        download_future_klines()
        logger.info("期货日线数据下载完成")

    def convert_future_klines(self) -> None:
        """
        转换期货K线数据为标准化CSV

        仅转换期货交易所: dce, czce, shfe, ine, cffex, gfex
        在期货下载完成后执行
        """
        logger.info("=" * 50)
        logger.info("开始转换期货K线数据...")
        logger.info("=" * 50)
        parse_and_generate_future_klines()
        logger.info("期货K线数据转换完成")

    def convert_stock_klines(self) -> None:
        """
        转换股票/指数K线数据为标准化CSV

        仅转换股票交易所: sse, szse, bse
        在今日股票下载完成后执行
        """
        logger.info("=" * 50)
        logger.info("开始转换股票K线数据...")
        logger.info("=" * 50)
        parse_and_generate_stock_klines()
        logger.info("股票K线数据转换完成")

    def convert_index_klines(self) -> None:
        """
        转换指数K线数据为标准化CSV

        仅转换指数
        在今日指数下载完成后执行
        """
        logger.info("=" * 50)
        logger.info("开始转换指数K线数据...")
        logger.info("=" * 50)
        parse_and_generate_index_klines()
        logger.info("指数K线数据转换完成")

    def download_and_convert_future_klines(self, exchange: str = None) -> None:
        """
        下载并转换期货K线数据

        完整流程：下载 -> 转换 -> 生成CSV

        Args:
            exchange: 可选，指定交易所代码（如 'dce', 'czce'），为None则处理全部期货交易所
        """
        total_start = time.time()
        if exchange:
            self._download_future_by_exchange(exchange)
            self._convert_future_by_exchange(exchange)
        else:
            self.download_future_klines()
            self.convert_future_klines()
        total_elapsed = time.time() - total_start
        logger.info(
            f"期货K线下载+转换总耗时: {total_elapsed:.1f}秒 "
            f"({total_elapsed/60:.1f}分钟)"
        )

    def _download_future_by_exchange(self, exchange: str) -> None:
        """下载指定交易所的期货日线数据"""
        from src.core.data.local_data.kline_download import download_future_klines as _download
        logger.info(f"开始下载 {exchange.upper()} 期货日线数据...")
        _download(exchange)
        logger.info(f"{exchange.upper()} 期货日线数据下载完成")

    def _convert_future_by_exchange(self, exchange: str) -> None:
        """转换指定交易所的期货K线数据"""
        from src.core.data.local_data.kline_convert import parse_and_generate_klines
        logger.info(f"开始转换 {exchange.upper()} K线数据...")
        parse_and_generate_klines(exchange)
        logger.info(f"{exchange.upper()} K线数据转换完成")

    # ==================== 股票K线 ====================

    def download_today_stock_klines(self) -> None:
        """
        下载今日股票K线数据

        定时：每个交易日收盘后17~20点执行一次
        """
        from src.core.data.local_data.kline_download import download_today_all_stock_klines
        logger.info("=" * 50)
        logger.info("开始下载今日股票K线数据...")
        logger.info("=" * 50)
        download_today_all_stock_klines()
        logger.info("今日股票K线数据下载完成")
        self.convert_stock_klines()

    def download_his_stock_klines(self, exchange: str = None,
                                   asset_type: str = None) -> None:
        """
        下载股票历史K线数据

        定时：每个交易日上午5~6点执行一次

        Args:
            exchange: 可选，指定交易所（sse/szse/bse）。None 表示全部
            asset_type: 可选，品种类型过滤（stock/fund）。None 表示全部
        """
        from src.core.data.local_data.kline_download import download_his_stock_kline_list
        logger.info("=" * 50)
        desc = f"开始下载股票历史K线数据... (exchange={exchange}, asset_type={asset_type})" \
            if exchange or asset_type else "开始下载股票历史K线数据..."
        logger.info(desc)
        logger.info("=" * 50)
        download_his_stock_kline_list(exchange=exchange, asset_type=asset_type)
        logger.info("股票历史K线数据下载完成")

    def download_his_zs_klines(self) -> None:
        """
        下载指数历史K线数据

        定时：每个交易日上午5~6点执行一次
        """
        from src.core.data.local_data.kline_download import download_his_zs_kline_list
        logger.info("=" * 50)
        logger.info("开始下载指数历史K线数据...")
        logger.info("=" * 50)
        download_his_zs_kline_list()
        logger.info("指数历史K线数据下载完成")

    def download_today_zs_kline(self) -> None:
        """
        下载今日指数K线数据

        定时：每个交易日收盘后17~20点执行一次
        """
        from src.core.data.local_data.kline_download import download_today_zs_kline
        logger.info("=" * 50)
        logger.info("开始下载今日指数K线数据...")
        logger.info("=" * 50)
        download_today_zs_kline()
        logger.info("今日指数K线数据下载完成")
        self.convert_index_klines()

    # ==================== 主力合约 ====================

    def update_main_future(self) -> None:
        """
        更新主力合约数据

        定时：每天收盘后19~20点执行一次
        """
        from src.core.data.local_data.main_future import init_or_update_all_main_future
        logger.info("=" * 50)
        logger.info("开始更新主力合约数据...")
        logger.info("=" * 50)
        init_or_update_all_main_future()
        logger.info("主力合约数据更新完成")

    # ==================== 全量更新 ====================

    def update_all_morning(self) -> None:
        """
        早间全量更新（上午5~6点）

        包含：
        - 除权除息更新
        - 股票历史K线下载
        - 指数历史K线下载
        """
        logger.info("=" * 60)
        logger.info(f"开始早间数据更新 [{datetime.now().isoformat()}]")
        logger.info("=" * 60)

        self.update_equity_data()
        self.download_his_stock_klines()
        self.download_his_zs_klines()

        logger.info("早间数据更新完成")

    def update_all_evening(self) -> None:
        """
        晚间全量更新（收盘后17~20点）

        包含：
        - 期货日线下载
        - 股票今日K线下载
        - 指数今日K线下载
        - K线数据转换
        - 主力合约更新
        """
        logger.info("=" * 60)
        logger.info(f"开始晚间数据更新 [{datetime.now().isoformat()}]")
        logger.info("=" * 60)

        self.download_future_klines()
        self.download_today_stock_klines()
        self.download_today_zs_kline()
        self.convert_future_klines()
        self.update_main_future()

        logger.info("晚间数据更新完成")

    def run_all(self) -> None:
        """执行全套更新流程"""
        self.update_all_morning()
        self.update_all_evening()

    # ==================== 数据状态检查 ====================

    def check_status(self, print_result: bool = True) -> dict:
        """
        检查本地数据状态

        Args:
            print_result: 是否打印格式化结果

        Returns:
            状态 dict，由 DataChecker.check_all() 返回
        """
        from src.core.data.local_data.data_checker import DataChecker
        checker = DataChecker(data_root=self.data_root)
        status = checker.check_all()
        if print_result:
            checker.print_status(status)
        return status


# ============================================================
# 命令行入口
# ============================================================

def main():
    parser = argparse.ArgumentParser(
        description="AgiQuant 本地数据下载与更新工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python -m src.core.data.data_updater --task=future_kline    # 下载期货日线
  python -m src.core.data.data_updater --task=equity           # 更新除权除息
  python -m src.core.data.data_updater --task=main_future      # 更新主力合约
  python -m src.core.data.data_updater --task=stock_kline      # 下载股票历史K线
  python -m src.core.data.data_updater --task=today_stock      # 下载今日股票K线
  python -m src.core.data.data_updater --task=convert          # 转换K线数据
  python -m src.core.data.data_updater --task=morning          # 早间更新
  python -m src.core.data.data_updater --task=evening          # 晚间更新
  python -m src.core.data.data_updater --task=all              # 全量更新
        """,
    )

    parser.add_argument(
        "--task", "-t",
        choices=[
            "future_kline", "equity", "main_future",
            "stock_kline", "zs_kline", "today_stock", "today_zs",
            "convert", "morning", "evening", "all", "check"
        ],
        default="all",
        help="要执行的任务类型（默认: all）",
    )

    args = parser.parse_args()
    updater = DataUpdater()

    task_map = {
        "future_kline": updater.download_future_klines,
        "equity": updater.update_equity_data,
        "main_future": updater.update_main_future,
        "stock_kline": updater.download_his_stock_klines,
        "zs_kline": updater.download_his_zs_klines,
        "today_stock": updater.download_today_stock_klines,
        "today_zs": updater.download_today_zs_kline,
        "convert": updater.convert_future_klines,
        "morning": updater.update_all_morning,
        "evening": updater.update_all_evening,
        "all": updater.run_all,
        "check": updater.check_status,
    }

    func = task_map.get(args.task)
    if func:
        func()
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
