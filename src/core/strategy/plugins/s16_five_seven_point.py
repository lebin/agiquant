#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/s16_five_seven_point.py

"""
5/7点规则策略 (S16)

核心思想（基于《交易规则白皮书》2.13）：
1. 市场出现 5 到 7 点的调整或反弹时，是重要的转折信号
2. 7 点规则是江恩最重要的交易规则之一
3. 这个规则适用于所有市场和时间周期

策略逻辑：
1. 计算从近期高点/低点的回调/反弹幅度
2. 当达到 5 点或 7 点时结合趋势确认
3. 生成交易信号

适用市场：期货、股票
触发频率：每日检查
"""

from typing import Optional, List
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar
from src.core.utils.logger import logger


class FiveSevenPointStrategy(BaseStrategy):
    """
    5/7点规则策略 (S16)

    在价格回调/反弹达到5点或7点时结合趋势确认生成交易信号。
    """

    # ===== 策略元信息 =====
    STRATEGY_ID = "s16_five_seven_point"
    STRATEGY_NAME = "5/7点规则策略"
    STRATEGY_VERSION = "1.0.0"
    STRATEGY_AUTHOR = "Zheng Lie Bin"

    def __init__(self, config: dict = None):
        """初始化策略"""
        super().__init__(config)
        self._bars: List[Bar] = []
        self._position: Optional[str] = None
        self._swing_high: Optional[float] = None
        self._swing_low: Optional[float] = None

    def get_default_params(self) -> dict:
        """策略参数定义"""
        return {
            "point_levels": [5, 7],
            "lookback": 10,
            "min_bars": 10,
            "stop_loss_pct": 0.025,
            "take_profit_pct": 0.06,
            "min_confidence": 0.6,
        }

    def init(self) -> None:
        """策略初始化"""
        self._bars = []
        self._position = None
        self._swing_high = None
        self._swing_low = None
        self._initialized = True
        logger.info(f"策略 {self.STRATEGY_ID} 初始化完成")

    def on_bar(self, bar: Bar) -> Optional[TradingSignal]:
        """K线事件处理"""
        self._bars.append(bar)

        if len(self._bars) < self.params["min_bars"]:
            return None

        lookback = self.params["lookback"]

        recent_high = max([b.high for b in self._bars[-lookback:]])
        recent_low = min([b.low for b in self._bars[-lookback:]])

        price = bar.close

        # 判断趋势方向
        fast_ma = sum([b.close for b in self._bars[-5:]]) / 5
        slow_ma = sum([b.close for b in self._bars[-20:]]) / 20
        trend_up = fast_ma > slow_ma
        trend_down = fast_ma < slow_ma

        # 计算回调/反弹幅度
        if trend_up:
            # 上升趋势中计算回调幅度
            pullback = recent_high - price
            for point in self.params["point_levels"]:
                if abs(pullback - point) < 0.5:
                    confidence = 0.75 if point == 7 else 0.70
                    logger.info(
                        f"{self.STRATEGY_ID}: {point}点回调信号, "
                        f"高点 {recent_high:.2f} -> 当前 {price:.2f}, {bar.symbol}"
                    )
                    return self._create_signal(bar, "buy", confidence, point, "pullback")

        elif trend_down:
            # 下降趋势中计算反弹幅度
            bounce = price - recent_low
            for point in self.params["point_levels"]:
                if abs(bounce - point) < 0.5:
                    confidence = 0.75 if point == 7 else 0.70
                    logger.info(
                        f"{self.STRATEGY_ID}: {point}点反弹信号, "
                        f"低点 {recent_low:.2f} -> 当前 {price:.2f}, {bar.symbol}"
                    )
                    return self._create_signal(bar, "sell", confidence, point, "bounce")

        return None

    def _create_signal(self, bar: Bar, direction: str,
                       confidence: float, point: int, pattern: str) -> TradingSignal:
        price = bar.close
        action = SignalAction.BUY if direction == "buy" else SignalAction.SELL

        if direction == "buy":
            stop_loss = price * (1 - self.params["stop_loss_pct"])
            target = price * (1 + self.params["take_profit_pct"])
        else:
            stop_loss = price * (1 + self.params["stop_loss_pct"])
            target = price * (1 - self.params["take_profit_pct"])

        self._position = direction

        return self.create_signal(
            symbol=bar.symbol,
            action=action,
            price=price,
            confidence=confidence,
            stop_loss=stop_loss,
            target_price=target,
            signal_type=SignalType.RETRACEMENT,
            data={"point": point, "pattern": pattern}
        )

    def info(self) -> dict:
        info = super().info()
        info["position"] = self._position
        return info