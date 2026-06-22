#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/s15_three_week_rule.py

"""
三星期规则策略 (S15)

核心思想（基于《交易规则白皮书》2.12）：
1. 连续上涨或下跌超过 3 周，市场可能面临反转
2. 3 周是江恩认为的重要自然周期
3. 调整或反弹超过 3 周时，应考虑入市

策略逻辑：
1. 计算连续上涨/下跌的周数
2. 当达到 3 周时结合反转信号
3. 生成交易信号

适用市场：期货、股票
触发频率：每周检查
"""

from typing import Optional, List
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar
from src.core.utils.logger import logger


class ThreeWeekRuleStrategy(BaseStrategy):
    """
    三星期规则策略 (S15)

    基于三星期周期规则，在连续3周涨跌后结合反转信号生成交易信号。
    """

    # ===== 策略元信息 =====
    STRATEGY_ID = "s15_three_week_rule"
    STRATEGY_NAME = "三星期规则策略"
    STRATEGY_VERSION = "1.0.0"
    STRATEGY_AUTHOR = "Zheng Lie Bin"

    def __init__(self, config: dict = None):
        """初始化策略"""
        super().__init__(config)
        self._bars: List[Bar] = []
        self._weekly_bars: List[Bar] = []
        self._position: Optional[str] = None
        self._consecutive_weeks: int = 0

    def get_default_params(self) -> dict:
        """策略参数定义"""
        return {
            "target_weeks": 3,
            "min_bars": 15,
            "stop_loss_pct": 0.025,
            "take_profit_pct": 0.06,
            "min_confidence": 0.6,
        }

    def init(self) -> None:
        """策略初始化"""
        self._bars = []
        self._weekly_bars = []
        self._position = None
        self._consecutive_weeks = 0
        self._initialized = True
        logger.info(f"策略 {self.STRATEGY_ID} 初始化完成")

    def on_bar(self, bar: Bar) -> Optional[TradingSignal]:
        """K线事件处理（日线聚合为周线）"""
        self._bars.append(bar)

        if len(self._bars) < self.params["min_bars"]:
            return None

        # 聚合为周线（每5根日线为一周）
        if len(self._bars) % 5 == 0:
            weekly_bar = self._aggregate_weekly()
            if weekly_bar is not None:
                self._weekly_bars.append(weekly_bar)
                return self._on_weekly_bar(weekly_bar)

        return None

    def _aggregate_weekly(self) -> Optional[Bar]:
        """聚合周线"""
        if len(self._bars) < 5:
            return None

        week_bars = self._bars[-5:]
        return Bar(
            symbol=week_bars[0].symbol,
            datetime=week_bars[-1].datetime,
            open=week_bars[0].open,
            high=max([b.high for b in week_bars]),
            low=min([b.low for b in week_bars]),
            close=week_bars[-1].close,
            volume=sum([b.volume for b in week_bars])
        )

    def _on_weekly_bar(self, bar: Bar) -> Optional[TradingSignal]:
        """周线事件处理"""
        if len(self._weekly_bars) < 2:
            return None

        # 计算连续涨跌周数
        if bar.close > self._weekly_bars[-2].close:
            if self._consecutive_weeks >= 0:
                self._consecutive_weeks += 1
            else:
                self._consecutive_weeks = 1
        else:
            if self._consecutive_weeks <= 0:
                self._consecutive_weeks -= 1
            else:
                self._consecutive_weeks = -1

        target_weeks = self.params["target_weeks"]

        if self._consecutive_weeks == target_weeks:
            # 连续上涨3周 → 准备卖出
            logger.info(f"{self.STRATEGY_ID}: 连续上涨 {target_weeks} 周, {bar.symbol} @ {bar.close}")
            return self._create_signal(bar, "sell", 0.75)

        if self._consecutive_weeks == -target_weeks:
            # 连续下跌3周 → 准备买入
            logger.info(f"{self.STRATEGY_ID}: 连续下跌 {target_weeks} 周, {bar.symbol} @ {bar.close}")
            return self._create_signal(bar, "buy", 0.75)

        return None

    def _create_signal(self, bar: Bar, direction: str, confidence: float) -> TradingSignal:
        price = bar.close
        action = SignalAction.SELL if direction == "sell" else SignalAction.BUY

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
            signal_type=SignalType.TREND_REVERSAL,
            data={"consecutive_weeks": self._consecutive_weeks}
        )

    def info(self) -> dict:
        info = super().info()
        info.update({
            "position": self._position,
            "consecutive_weeks": self._consecutive_weeks,
            "weekly_bars": len(self._weekly_bars),
        })
        return info