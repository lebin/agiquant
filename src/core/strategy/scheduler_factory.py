#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
调度器工厂 - 创建标准交易调度器

白皮书第九章SOP的标准任务配置：
- 盘前：N值计算、VI计算、信号扫描
- 盘中：止损监控、行情推送
- 盘后：数据归档、频率检查、提现核算
"""

from src.core.strategy.trading_scheduler import TradingScheduler, SchedulerPhase
from src.core.utils.logger import logger


def create_standard_scheduler() -> TradingScheduler:
    """创建标准交易调度器（白皮书SOP）"""
    scheduler = TradingScheduler()

    # ==================== 盘前任务（9:00前） ====================

    def pre_market_n_value():
        """盘前：计算N值"""
        logger.info("盘前任务: 计算N值")
        from src.core.risk.n_value_engine import NValueEngine
        engine = NValueEngine()
        n = engine.calculate_n_value(1_000_000)  # 示例权益
        logger.info(f"N值计算完成: {n:.2f}")

    def pre_market_vi():
        """盘前：计算VI指数"""
        logger.info("盘前任务: 计算VI指数")

    def pre_market_signal_scan():
        """盘前：信号扫描生成备选池"""
        logger.info("盘前任务: 信号扫描")

    scheduler.register_task("n_value_calc", SchedulerPhase.PRE_MARKET, pre_market_n_value)
    scheduler.register_task("vi_calc", SchedulerPhase.PRE_MARKET, pre_market_vi)
    scheduler.register_task("signal_scan", SchedulerPhase.PRE_MARKET, pre_market_signal_scan)

    # ==================== 盘中任务（9:30~15:00） ====================

    def intraday_stop_monitor():
        """盘中：止损监控"""
        logger.debug("盘中任务: 止损监控")

    def intraday_quote_push():
        """盘中：行情推送"""
        logger.debug("盘中任务: 行情推送")

    scheduler.register_task("stop_monitor", SchedulerPhase.INTRADAY, intraday_stop_monitor)
    scheduler.register_task("quote_push", SchedulerPhase.INTRADAY, intraday_quote_push)

    # ==================== 盘后任务（15:30后） ====================

    def post_market_archive():
        """盘后：数据归档"""
        logger.info("盘后任务: 数据归档")

    def post_market_frequency_check():
        """盘后：月度频率熔断检查"""
        logger.info("盘后任务: 频率熔断检查")

    def post_market_withdrawal():
        """盘后：提现核算"""
        logger.info("盘后任务: 提现核算")

    scheduler.register_task("data_archive", SchedulerPhase.POST_MARKET, post_market_archive)
    scheduler.register_task("frequency_check", SchedulerPhase.POST_MARKET, post_market_frequency_check)
    scheduler.register_task("withdrawal_check", SchedulerPhase.POST_MARKET, post_market_withdrawal)

    logger.info("标准交易调度器创建完成")
    return scheduler
