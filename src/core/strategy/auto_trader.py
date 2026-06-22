#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/auto_trader.py

"""
策略自动开仓引擎

功能：
1. 策略生命周期管理（启动/停止/暂停/恢复）
2. K线事件处理
3. 信号检测和确认
4. 仓位计算和下单

设计原则：
- 依赖数据源工厂和执行器工厂（懒加载）
- 启动时不做任何认证
"""

from datetime import datetime
from typing import Dict, Optional
from src.core.strategy.signals import FuturesSignalDetector
from src.core.strategy.signal_confirmer import SignalConfirmer
from src.core.strategy.risk_manager import RiskManager
from src.core.strategy.daily_risk_manager import DailyRiskManager
from src.core.data.data_source_factory import DataSourceFactory
from src.core.execution.executor_factory import ExecutorFactory
from src.core.analysis.portfolio_manager import PortfolioManager
from src.core.utils.logger import logger


class AutoTrader:
    """策略自动开仓引擎"""

    def __init__(self, config):
        """
        初始化自动交易引擎

        Args:
            config: 策略配置
        """
        self.config = config
        self.strategy_id = config.get('STRATEGY_ID', 'default')
        self.status = 'stopped'

        self.signal_detector = FuturesSignalDetector(config)
        self.signal_confirmer = SignalConfirmer(config.SIGNAL_CONFIRMATION_BARS)
        self.risk_manager = RiskManager(config)
        self.daily_risk_manager = DailyRiskManager(config)
        self.data_source_factory = DataSourceFactory()
        self.executor_factory = ExecutorFactory()
        self.portfolio_manager = PortfolioManager(config.INITIAL_CAPITAL)

        self.positions = {}
        self.last_signal_time = {}

    def start(self):
        """启动策略"""
        if self.status == 'running':
            return
        self.status = 'running'
        logger.info(f"策略 [{self.strategy_id}] 已启动")

    def stop(self):
        """停止策略"""
        self.status = 'stopped'
        logger.info(f"策略 [{self.strategy_id}] 已停止")

    def pause(self):
        """暂停策略"""
        if self.status == 'running':
            self.status = 'paused'
            logger.info(f"策略 [{self.strategy_id}] 已暂停")

    def resume(self):
        """恢复策略"""
        if self.status == 'paused':
            self.status = 'running'
            logger.info(f"策略 [{self.strategy_id}] 已恢复")

    def on_new_bar(self, symbol: str, bar_data: dict):
        """新K线触发"""
        if self.status != 'running':
            return

        # 懒加载数据源（首次调用时初始化）
        data_source = self.data_source_factory.get_data_source(symbol)
        df = data_source.get_history(symbol, frequency='1d', limit=100)

        if df.empty:
            return

        signal = self.signal_detector.analyze(symbol, df)

        if not self.signal_confirmer.confirm(signal, symbol):
            return

        if not self.daily_risk_manager.can_trade(symbol):
            return

        price = bar_data.get('close', df['close'].iloc[-1])
        stop_loss = price - self.config.STOP_LOSS_POINTS if signal['type'] == 'buy' else price + self.config.STOP_LOSS_POINTS
        qty = self.risk_manager.calculate_position_size(price, stop_loss)

        if qty <= 0:
            return

        # 懒加载执行器（首次调用时初始化）
        executor = self.executor_factory.get_executor(symbol)
        direction = 'buy' if signal['type'] == 'buy' else 'sell'

        order = executor.order_stock(
            account=self.config.get('XT_ACCOUNT_ID', ''),
            stock_code=symbol,
            order_type='limit',
            order_volume=qty,
            price=price
        )

        self.portfolio_manager.update_position(symbol, qty, price, direction)
        self.daily_risk_manager.record_trade(0, order.get('commission', 0))
        self.last_signal_time[symbol] = datetime.now()

        logger.info(f"策略开单: {symbol} {direction} {qty}手 @ {price}")

    def get_status(self) -> Dict:
        """获取策略状态"""
        return {
            'strategy_id': self.strategy_id,
            'status': self.status,
            'positions_count': len(self.positions),
            'risk_status': self.daily_risk_manager.get_status()
        }