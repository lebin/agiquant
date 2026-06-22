#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/s17_new_high_low.py

"""
新高/新低追市策略 (S17)

核心思想（基于《交易规则白皮书》2.14）：
1. 价格创历史新高时，表明趋势将继续向上
2. 价格创历史新低时，表明趋势将继续向下
3. 新高/新低是趋势延续的信号，而不是反转信号

策略逻辑：
1. 检测价格是否创出历史新高/新低
2. 结合成交量确认
3. 结合趋势验证
4. 生成追市信号

适用市场：期货、股票
触发频率：每日检查
"""

from typing import Optional, List
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar
from src.core.utils.logger import logger


class NewHighLowStrategy(BaseStrategy):
    """
    新高/新低追市策略 (S17)

    在价格创历史新高/新低时结合成交量确认生成追市信号。
    """

    # ===== 策略元信息 =====
    STRATEGY_ID = "s17_new_high_low"
    STRATEGY_NAME = "新高/新低追市策略"
    STRATEGY_VERSION = "1.0.0"
    STRATEGY_AUTHOR = "Zheng Lie Bin"

    def __init__(self, config: dict = None):
        """初始化策略"""
        super().__init__(config)
        self._bars: List[Bar] = []
        self._position: Optional[str] = None
        self._all_time_high: Optional[float] = None
        self._all_time_low: Optional[float] = None

    def get_default_params(self) -> dict:
        """策略参数定义"""
        return {
            "lookback": 100,
            "volume_confirm": True,
            "volume_multiplier": 1.5,
            "min_bars": 50,
            "stop_loss_pct": 0.025,
            "take_profit_pct": 0.06,
            "min_confidence": 0.6,
        }

    def init(self) -> None:
        """策略初始化"""
        self._bars = []
        self._position = None
        self._all_time_high = None
        self._all_time_low = None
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

        # 检测历史新高
        is_new_high = price > recent_high * 1.001
        is_new_low = price < recent_low * 0.999

        # 验证趋势方向
        fast_ma = sum([b.close for b in self._bars[-10:]]) / 10
        slow_ma = sum([b.close for b in self._bars[-30:]]) / 30
        trend_up = fast_ma > slow_ma
        trend_down = fast_ma < slow_ma

        if is_new_high and trend_up:
            if self.params["volume_confirm"]:
                if not self._volume_confirm(bar):
                    logger.debug(f"{self.STRATEGY_ID}: 创新高成交量确认未通过")
                    return None

            self._all_time_high = price

            logger.info(
                f"{self.STRATEGY_ID}: 创历史新高 {price:.2f}, {bar.symbol}"
            )

            return self._create_signal(bar, "buy", 0.75, "new_high")

        if is_new_low and trend_down:
            if self.params["volume_confirm"]:
                if not self._volume_confirm(bar):
                    logger.debug(f"{self.STRATEGY_ID}: 创新低成交量确认未通过")
                    return None

            self._all_time_low = price

            logger.info(
                f"{self.STRATEGY_ID}: 创历史新低 {price:.2f}, {bar.symbol}"
            )

            return self._create_signal(bar, "sell", 0.75, "new_low")

        return None

    def _volume_confirm(self, bar: Bar) -> bool:
        """成交量确认"""
        if len(self._bars) < 20:
            return True

        avg_volume = sum([b.volume for b in self._bars[-20:]]) / 20
        return bar.volume > avg_volume * self.params["volume_multiplier"]

    def _create_signal(self, bar: Bar, direction: str,
                       confidence: float, pattern: str) -> TradingSignal:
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
            signal_type=SignalType.BREAKOUT,
            data={"pattern": pattern, "all_time_high": self._all_time_high, "all_time_low": self._all_time_low}
        )

    def info(self) -> dict:
        info = super().info()
        info.update({
            "position": self._position,
            "all_time_high": self._all_time_high,
            "all_time_low": self._all_time_low,
        })
        return info