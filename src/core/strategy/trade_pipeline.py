#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/trade_pipeline.py

"""
统一交易管道

流程: Signal → Risk Check → Position Sizing → Order

三种模式差异仅在 SignalRouter 层处理，
本层对 backtest/simulation/live 完全一致。

集成 V9.5 风控引擎：
- CircuitBreakerEngine: 多级熔断
- GapDetector: 跳空检测
- ReentryGate: 止损后三重闸门
- DynamicPositionEngine: N值动态仓位
- TickSizeManager: Tick Size合规
"""

from typing import Optional

from src.core.risk.n_value_engine import NValueEngine
from src.core.risk.gann_point_calculator import GannPointCalculator
from src.core.risk.tick_size_manager import TickSizeManager
from src.core.risk.circuit_breaker_engine import CircuitBreakerEngine, CircuitBreakerLevel
from src.core.risk.gap_detector import GapDetector
from src.core.risk.reentry_gate import ReentryGate
from src.core.risk.dynamic_position_engine import DynamicPositionEngine
from src.core.strategy.risk_manager import RiskManager
from src.core.models.signal import TradingSignal, SignalAction
from src.core.utils.logger import logger


class RoutedSignal:
    """已路由信号"""

    def __init__(self, signal: TradingSignal, plan_id: str,
                 sub_plan_id: str = None, auto_execute: bool = True):
        self.signal = signal
        self.plan_id = plan_id
        self.sub_plan_id = sub_plan_id
        self.auto_execute = auto_execute


class TradePipeline:
    """统一交易管道

    流程: Signal → 熔断检查 → 跳空检查 → 闸门检查 → 仓位计算 → 下单

    三种模式(backtest/simulation/live)使用同一个管道，
    差异仅在 SignalRouter 层（审批队列）。
    """

    def __init__(self, config=None):
        # V9.5 风控引擎
        self.n_value_engine = NValueEngine()
        self.gann_calculator = GannPointCalculator()
        self.tick_manager = TickSizeManager()
        self.circuit_breaker = CircuitBreakerEngine()
        self.gap_detector = GapDetector()
        self.reentry_gate = ReentryGate()
        self.risk_manager = RiskManager(config)
        self.position_engine = DynamicPositionEngine(
            n_value_engine=self.n_value_engine,
            gann_calculator=self.gann_calculator,
            tick_manager=self.tick_manager,
        )
        self.config = config

    def execute(
        self,
        routed: RoutedSignal,
        plan_equity: float,
        contract_multiplier: float = 1.0,
        prices_history=None,
        bar_index: int = 0,
    ) -> Optional[dict]:
        """执行一笔交易（全链路）

        Args:
            routed: 已路由信号
            plan_equity: 计划当前权益
            contract_multiplier: 合约乘数
            prices_history: 历史价格数据
            bar_index: 当前K线索引

        Returns:
            成功时返回订单信息dict，被拦截时返回None
        """
        signal = routed.signal

        # Step 1: 熔断检查
        if not self._check_circuit_breaker(plan_equity):
            return None

        # Step 2: 跳空检查
        if not self._check_gap(signal, prices_history):
            return None

        # Step 3: 重入闸门检查
        if not self._check_reentry(bar_index, plan_equity):
            return None

        # Step 4: 动态仓位计算
        direction = "long" if signal.is_buy else "short"
        position_qty = self.position_engine.calculate_position(
            plan_equity=plan_equity,
            symbol=signal.symbol,
            entry_price=signal.price,
            direction=direction,
            contract_multiplier=contract_multiplier,
            prices_history=prices_history,
            stop_loss_price=signal.stop_loss,
        )

        if position_qty <= 0:
            logger.info(f"仓位计算为0, 跳过: {signal.symbol}")
            return None

        # Step 5: 计算初始止损（白皮书2.1节）
        # 使用N值引擎计算，而非信号中的固定止损
        n_value = self.risk_manager.calculate_n_value(plan_equity)
        if signal.stop_loss is not None:
            # 信号自带止损价，按Tick Size合规取整
            stop_loss = self.tick_manager.round_stop_loss(
                signal.stop_loss, direction, signal.symbol
            )
        else:
            # 信号无止损价，使用N值引擎计算
            stop_loss = self.risk_manager.calculate_initial_stop_loss(
                entry_price=signal.price,
                direction=direction,
                symbol=signal.symbol,
                plan_equity=plan_equity,
            )

        # Step 5.1: 止损合规检查（白皮书2.1节绝对红线）
        is_valid, reason = self.risk_manager.validate_stop_loss(
            signal.price, stop_loss, signal.symbol
        )
        if not is_valid:
            logger.warning(f"止损否决: {reason}")
            return None

        # Step 6: 构造订单
        order = {
            "symbol": signal.symbol,
            "direction": direction,
            "side": "buy" if signal.is_buy else "sell",
            "quantity": position_qty,
            "price": signal.price,
            "stop_loss": stop_loss,
            "target_price": signal.target_price,
            "strategy_id": signal.strategy_id,
            "signal_type": signal.signal_type,
            "confidence": signal.confidence,
            "plan_id": routed.plan_id,
            "sub_plan_id": routed.sub_plan_id,
        }

        logger.info(
            f"管道执行: {signal.symbol} {direction} qty={position_qty:.6f} "
            f"price={signal.price:.2f} plan={routed.plan_id}"
        )

        return order

    def record_trade_result(self, pnl: float, symbol: str = "") -> None:
        """成交后记录结果（更新N值引擎状态）"""
        self.n_value_engine.record_trade_result(pnl, symbol)
        if pnl < 0:
            self.reentry_gate.record_stop_loss(0)
        else:
            self.reentry_gate.record_profit()

    def on_new_bar(self) -> None:
        """新K线时调用"""
        self.reentry_gate.on_new_bar()

    def _check_circuit_breaker(self, plan_equity: float) -> bool:
        """熔断检查"""
        level = self.circuit_breaker.update(plan_equity, plan_equity)
        if not self.circuit_breaker.can_open_position():
            logger.warning(f"熔断拦截: {level.value}")
            return False
        return True

    def _check_gap(self, signal: TradingSignal, prices_history) -> bool:
        """跳空检查"""
        if prices_history is None:
            return True
        try:
            if len(prices_history) < 2:
                return True
            prev_close = prices_history["close"].iloc[-2]
            current_open = prices_history["open"].iloc[-1]
            tick = self.tick_manager.get_tick_size(signal.symbol)
            result = self.gap_detector.check_gap_simple(prev_close, current_open, tick)
            if result.is_vetoed:
                logger.info(f"跳空否决: {result.reason}")
                return False
        except Exception as e:
            logger.debug(f"跳空检查异常(跳过): {e}")
        return True

    def _check_reentry(self, bar_index: int, plan_equity: float) -> bool:
        """重入闸门检查"""
        result = self.reentry_gate.check_reentry(bar_index, plan_equity)
        if not result.is_allowed:
            logger.info(f"闸门否决: {result.reason}")
            return False
        return True

    def get_stats(self) -> dict:
        """获取管道统计信息"""
        return {
            "n_value": self.n_value_engine.get_stats(),
            "circuit_breaker": self.circuit_breaker.get_stats(),
            "reentry_gate": self.reentry_gate.get_stats(),
        }
