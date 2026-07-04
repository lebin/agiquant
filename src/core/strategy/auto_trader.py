#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/auto_trader.py

"""
策略自动开仓引擎（V9.5重构版）

改造要点：
- 删除 FuturesSignalDetector，使用 BaseStrategy 插件体系
- 接入 SignalRouter + TradePipeline
- 支持 4 种执行模式（回测/仿真/实盘自动/实盘手动）
- 保留类名和生命周期接口，向后兼容

流程: 策略插件 → 信号路由 → 交易管道 → 下单执行
"""

from datetime import datetime
from typing import Dict, Optional

from src.core.strategy.signal_router import SignalRouter, ExecutionMode
from src.core.strategy.trade_pipeline import TradePipeline
from src.core.strategy.daily_risk_manager import DailyRiskManager
from src.core.data.data_source_factory import DataSourceFactory
from src.core.execution.executor_factory import ExecutorFactory
from src.core.analysis.portfolio_manager import PortfolioManager
from src.core.utils.logger import logger


class AutoTrader:
    """策略自动开仓引擎（V9.5版）

    改造后使用新管道：
    - 策略插件产生 TradingSignal
    - SignalRouter 根据模式路由（自动/审批）
    - TradePipeline 执行风控+仓位+下单
    """

    def __init__(self, config, mode: str = ExecutionMode.LIVE_MANUAL,
                 plan_manager=None):
        """
        初始化自动交易引擎

        Args:
            config: 策略配置
            mode: 执行模式（backtest/simulation/live_auto/live_manual）
            plan_manager: 计划管理器（可选，用于信号匹配）
        """
        self.config = config
        self.strategy_id = config.get('STRATEGY_ID', 'default')
        self.status = 'stopped'
        self.mode = mode

        # 新组件
        self.signal_router = SignalRouter(mode, plan_manager)
        self.pipeline = TradePipeline(config)

        # DailyRiskManager 兼容 dict 和 object 配置
        try:
            self.daily_risk_manager = DailyRiskManager(config)
        except AttributeError:
            # dict 配置回退到默认值
            class _SafeConfig:
                MAX_DAILY_TRADES = 20
                MAX_DAILY_LOSS = 5000
            self.daily_risk_manager = DailyRiskManager(_SafeConfig())

        self.data_source_factory = DataSourceFactory()
        self.executor_factory = ExecutorFactory()
        self.portfolio_manager = PortfolioManager(
            config.get('INITIAL_CAPITAL', 100_000)
        )

        # 策略插件（替代旧版 FuturesSignalDetector）
        self._strategy_instance = None
        self._plugin_loader = None

        self.positions = {}
        self.last_signal_time = {}

    def start(self):
        """启动策略"""
        if self.status == 'running':
            return
        self.status = 'running'
        self._ensure_strategy_loaded()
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
        """新K线触发（V9.5重构版）

        流程: 策略插件 → 信号路由 → 交易管道 → 下单
        """
        if self.status != 'running':
            return

        self._ensure_strategy_loaded()

        # 1. 策略插件产生信号
        if self._strategy_instance is None:
            # 回退到简单信号检测（无策略插件时）
            signal = self._fallback_signal(symbol, bar_data)
        else:
            try:
                from src.core.backtest.bar_generator import Bar
                bar = Bar(
                    datetime=bar_data.get('datetime', datetime.now()),
                    open=bar_data.get('open', 0),
                    high=bar_data.get('high', 0),
                    low=bar_data.get('low', 0),
                    close=bar_data.get('close', 0),
                    volume=bar_data.get('volume', 0),
                )
                signal = self._strategy_instance.on_bar(bar)
            except Exception as e:
                logger.error(f"策略执行异常: {e}")
                return

        if signal is None:
            return

        # 2. 信号路由
        routed = self.signal_router.route(signal)
        if routed is None:
            return

        # 3. 获取计划权益
        plan_equity = self.config.get('INITIAL_CAPITAL', 100_000)

        # 4. 通过管道执行
        order = self.pipeline.execute(
            routed,
            plan_equity=plan_equity,
            contract_multiplier=self._get_multiplier(symbol),
            prices_history=self._get_history(symbol),
        )

        if order:
            self.daily_risk_manager.record_trade(
                0, order.get('commission', 0)
            )
            self.last_signal_time[symbol] = datetime.now()
            logger.info(
                f"策略开单: {symbol} {order['direction']} "
                f"{order['quantity']:.2f}手 @ {order['price']}"
            )

    def _ensure_strategy_loaded(self):
        """确保策略插件已加载"""
        if self._strategy_instance is not None:
            return
        try:
            from src.core.strategy.plugin_loader import plugin_loader
            self._plugin_loader = plugin_loader
            cls = self._plugin_loader.get_strategy_class(self.strategy_id)
            if cls:
                self._strategy_instance = cls(self.config)
                self._strategy_instance.init()
                logger.info(f"策略插件已加载: {self.strategy_id}")
        except Exception as e:
            logger.debug(f"策略插件加载失败(使用回退模式): {e}")

    def _fallback_signal(self, symbol: str, bar_data: dict):
        """回退信号检测（无策略插件时使用简单逻辑）"""
        from src.core.models.signal import TradingSignal, SignalAction, SignalType
        # 简单回退：不做信号检测，返回 None
        return None

    def _get_multiplier(self, symbol: str) -> float:
        """获取合约乘数"""
        try:
            from src.config.futures_config_manager import FuturesConfigManager
            mgr = FuturesConfigManager()
            config = mgr.get_config_by_code(symbol.upper().rstrip('0123456789'))
            if config:
                return float(config.get('trade_unit', '100').rstrip('ABCDEFGHIJKLMNOPQRSTUVWXYZ'))
        except Exception:
            pass
        return 1.0

    def _get_history(self, symbol: str):
        """获取历史价格数据"""
        try:
            data_source = self.data_source_factory.get_data_source(symbol)
            return data_source.get_history(symbol, frequency='1d', limit=100)
        except Exception:
            return None

    def get_status(self) -> Dict:
        """获取策略状态"""
        return {
            'strategy_id': self.strategy_id,
            'status': self.status,
            'mode': self.mode,
            'positions_count': len(self.positions),
            'risk_status': self.daily_risk_manager.get_status(),
            'pipeline_stats': self.pipeline.get_stats(),
        }

    def approve_signal(self, signal_id: str):
        """审批通过信号（实盘手动模式）- 审批后自动执行"""
        routed = self.signal_router.approve(signal_id)
        if routed:
            # 审批通过，自动执行交易
            plan = self.plan_manager.get_plan(routed.plan_id) if self.plan_manager else None
            plan_equity = plan.current_equity if plan else 100_000

            order = self.pipeline.execute(
                routed,
                plan_equity=plan_equity,
                contract_multiplier=self._get_multiplier(routed.signal.symbol),
                prices_history=self._get_history(routed.signal.symbol),
            )

            if order:
                logger.info(f"审批后执行: {routed.signal.symbol} {order['direction']} "
                           f"{order['quantity']:.2f}手 @ {order['price']}")
                # 记录月度开仓
                self.pipeline.monthly_breaker.record_trade(routed.plan_id)
            return routed
        return None

    def reject_signal(self, signal_id: str):
        """审批拒绝信号"""
        return self.signal_router.reject(signal_id)

    def get_pending_signals(self, user_id: str = None):
        """获取待审批信号"""
        return self.signal_router.get_pending_signals(user_id)
