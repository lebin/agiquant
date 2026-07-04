#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/backtest/event_driven_engine.py

"""
事件驱动回测引擎（V9.5版）

功能：
1. 逐K线事件驱动回测
2. 策略与回测引擎解耦
3. 完整的订单和持仓管理
4. 集成 V9.5 风控管道（可选）

设计原则：
- 事件驱动架构
- 支持自定义策略
- TradePipeline 可选接入
"""

from typing import Dict, Any, List, Callable, Optional
import pandas as pd
from src.core.backtest.event_bus import EventBus, Event, EventType
from src.core.backtest.bar_generator import BarGenerator, Bar
from src.core.backtest.order_executor import OrderExecutor, OrderSide, SimOrder
from src.core.backtest.position_manager import PositionManager
from src.core.utils.logger import logger


class EventDrivenEngine:
    """事件驱动回测引擎"""

    def __init__(self, initial_capital: float = 100000.0,
                 slippage: float = 0.001, pipeline=None):
        """
        初始化事件驱动回测引擎

        Args:
            initial_capital: 初始资金
            slippage: 滑点比例
            pipeline: TradePipeline（可选，V9.5风控管道）
        """
        self.event_bus = EventBus()
        self.bar_generator = BarGenerator()
        self.order_executor = OrderExecutor(slippage)
        self.position_manager = PositionManager(initial_capital)
        self.pipeline = pipeline  # V9.5 交易管道（可选）
        self.strategy = None
        self._bars: List[Bar] = []
        self._symbol = ""
        self._results = {}
        self._bar_index = 0

    def set_strategy(self, strategy) -> None:
        """设置策略"""
        self.strategy = strategy
        self.event_bus.subscribe(EventType.BAR, self._on_bar)
        self.event_bus.subscribe(EventType.FILL, self._on_fill)
        self.event_bus.subscribe(EventType.POSITION, self._on_position)

    def _on_bar(self, event: Event) -> None:
        """处理K线事件"""
        if self.strategy and hasattr(self.strategy, 'on_bar'):
            try:
                signal = self.strategy.on_bar(event.data)
                if signal and signal.action != 'hold':
                    self._process_signal(signal, event.data)
            except Exception as e:
                logger.error(f"策略处理K线事件失败: {e}")

    def _on_fill(self, event: Event) -> None:
        """处理成交事件"""
        if self.strategy and hasattr(self.strategy, 'on_fill'):
            try:
                self.strategy.on_fill(event.data)
            except Exception as e:
                logger.error(f"策略处理成交事件失败: {e}")

    def _on_position(self, event: Event) -> None:
        """处理持仓事件"""
        if self.strategy and hasattr(self.strategy, 'on_position'):
            try:
                self.strategy.on_position(event.data)
            except Exception as e:
                logger.error(f"策略处理持仓事件失败: {e}")

    def _process_signal(self, signal, bar: Bar) -> None:
        """处理信号，执行订单"""
        # 如果有 V9.5 管道，使用管道执行
        if self.pipeline is not None:
            self._process_signal_via_pipeline(signal, bar)
            return

        # 旧版直接执行
        if signal.action in ['buy', 'close_short']:
            side = OrderSide.BUY
            quantity = signal.quantity or 1
            order = self.order_executor.place_order(
                bar.symbol, side, quantity, signal.price, bar.close
            )
            pnl, commission = self.position_manager.update(
                bar.symbol, 'buy', quantity, order.filled_price
            )
            self.event_bus.publish(Event(
                type=EventType.FILL,
                data={'order': order, 'pnl': pnl, 'commission': commission}
            ))

        elif signal.action in ['sell', 'close_long']:
            side = OrderSide.SELL
            quantity = signal.quantity or 1
            order = self.order_executor.place_order(
                bar.symbol, side, quantity, signal.price, bar.close
            )
            pnl, commission = self.position_manager.update(
                bar.symbol, 'sell', quantity, order.filled_price
            )
            self.event_bus.publish(Event(
                type=EventType.FILL,
                data={'order': order, 'pnl': pnl, 'commission': commission}
            ))

        self._publish_position_event()

    def _process_signal_via_pipeline(self, signal, bar: Bar) -> None:
        """通过 V9.5 管道处理信号"""
        from src.core.strategy.trade_pipeline import RoutedSignal

        # 构造已路由信号
        routed = RoutedSignal(
            signal=signal,
            plan_id="backtest",
            auto_execute=True,
        )

        # 获取历史数据用于跳空检查
        prices_history = None
        if len(self._bars) > 1:
            try:
                closes = [b.close for b in self._bars[-100:]]
                opens = [b.open for b in self._bars[-100:]]
                highs = [b.high for b in self._bars[-100:]]
                lows = [b.low for b in self._bars[-100:]]
                prices_history = pd.DataFrame({
                    'open': opens, 'high': highs,
                    'low': lows, 'close': closes,
                })
            except Exception:
                pass

        # 通过管道执行
        order_info = self.pipeline.execute(
            routed,
            plan_equity=self.position_manager.get_total_equity(),
            contract_multiplier=1.0,
            prices_history=prices_history,
            bar_index=self._bar_index,
        )

        if order_info:
            side = OrderSide.BUY if order_info['side'] == 'buy' else OrderSide.SELL
            quantity = order_info['quantity']
            order = self.order_executor.place_order(
                bar.symbol, side, quantity, order_info['price'], bar.close
            )
            pnl, commission = self.position_manager.update(
                bar.symbol, order_info['side'], quantity, order.filled_price
            )

            # 记录到管道（更新N值引擎状态）
            self.pipeline.record_trade_result(pnl, bar.symbol)

            self.event_bus.publish(Event(
                type=EventType.FILL,
                data={'order': order, 'pnl': pnl, 'commission': commission}
            ))

        # 更新管道K线计数
        if self.pipeline:
            self.pipeline.on_new_bar()

        self._publish_position_event()

    def _publish_position_event(self) -> None:
        """发布持仓事件"""
        positions = self.position_manager.get_positions()
        self.event_bus.publish(Event(
            type=EventType.POSITION,
            data={'positions': positions, 'equity': self.position_manager.get_total_equity()}
        ))

    def run(self, df: pd.DataFrame, symbol: str, frequency: str = '1d') -> Dict:
        """
        执行回测

        Args:
            df: K线数据
            symbol: 品种代码
            frequency: K线周期

        Returns:
            回测结果字典
        """
        self._symbol = symbol
        self._bars = self.bar_generator.generate(df, symbol, frequency)
        self._bar_index = 0

        logger.info(f"开始事件驱动回测: {symbol}, {len(self._bars)} 条数据")

        for bar in self._bars:
            self.position_manager.update_price(symbol, bar.close)

            self.event_bus.publish(Event(
                type=EventType.BAR,
                data=bar,
                source=symbol
            ))

            self._bar_index += 1

        final_equity = self.position_manager.get_total_equity()
        total_return = (final_equity - self.position_manager.initial_capital) / self.position_manager.initial_capital * 100

        self._results = {
            'symbol': symbol,
            'frequency': frequency,
            'initial_capital': self.position_manager.initial_capital,
            'final_equity': final_equity,
            'total_return': total_return,
            'cash': self.position_manager.cash,
            'positions': [
                {'symbol': k, 'quantity': v.quantity, 'avg_price': v.avg_price,
                 'current_price': v.current_price, 'unrealized_pnl': v.unrealized_pnl}
                for k, v in self.position_manager.get_positions().items()
            ],
            'orders': [{'id': o.id, 'symbol': o.symbol, 'side': o.side.value,
                       'quantity': o.quantity, 'price': o.price, 'status': o.status.value}
                       for o in self.order_executor.get_all_orders()]
        }

        # 附加管道统计
        if self.pipeline:
            self._results['pipeline_stats'] = self.pipeline.get_stats()

        logger.info(f"回测完成: 总收益率 {total_return:.2f}%")
        return self._results
