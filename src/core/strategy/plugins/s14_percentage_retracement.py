#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/s14_percentage_retracement.py

"""
百分比买卖策略 (S14)

核心思想（基于《交易规则白皮书》2.10）：
1. 价格回调到前一波动的 50%、63%、100% 位置时是最重要的买卖点
2. 50% 回调是最安全的入场点
3. 63% 回调是次重要的入场点
4. 100% 回调（完全回撤）是极端情况下的买卖点

策略逻辑：
1. 计算前一波动的高低点
2. 计算50%、63%、100%回撤位
3. 检测价格到达这些位置
4. 结合成交量确认生成信号

适用市场：期货、股票
触发频率：每日检查
"""

from typing import Optional, List
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar
from src.core.utils.logger import logger


class PercentageRetracementStrategy(BaseStrategy):
    """
    百分比买卖策略 (S14)

    在50%、63%、100%回撤位结合成交量确认生成交易信号。
    """

    # ===== 策略元信息 =====
    STRATEGY_ID = "s14_percentage_retracement"
    STRATEGY_NAME = "百分比买卖策略"
    STRATEGY_VERSION = "1.0.0"
    STRATEGY_AUTHOR = "Zheng Lie Bin"

    def __init__(self, config: dict = None):
        """初始化策略"""
        super().__init__(config)
        self._bars: List[Bar] = []
        self._position: Optional[str] = None

    def get_default_params(self) -> dict:
        """策略参数定义"""
        return {
            "lookback": 20,
            "retracement_levels": [0.50, 0.63, 1.00],
            "tolerance_pct": 0.02,
            "volume_confirm": True,
            "volume_multiplier": 0.8,
            "min_bars": 20,
            "stop_loss_pct": 0.025,
            "take_profit_pct": 0.06,
            "min_confidence": 0.6,
        }

    def init(self) -> None:
        """策略初始化"""
        self._bars = []
        self._position = None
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
        range_price = recent_high - recent_low

        if range_price == 0:
            return None

        # 判断趋势方向
        fast_ma = sum([b.close for b in self._bars[-10:]]) / 10
        slow_ma = sum([b.close for b in self._bars[-30:]]) / 30
        trend_up = fast_ma > slow_ma
        trend_down = fast_ma < slow_ma

        for level in self.params["retracement_levels"]:
            target_price = recent_high - range_price * level

            if abs(price - target_price) / max(price, 1) <= self.params["tolerance_pct"]:

                if self.params["volume_confirm"]:
                    if not self._volume_confirm(bar):
                        logger.debug(f"{self.STRATEGY_ID}: 成交量确认未通过")
                        continue

                confidence = 0.70 if level == 0.50 else (0.65 if level == 0.63 else 0.55)

                if trend_up and price <= target_price:
                    logger.info(
                        f"{self.STRATEGY_ID}: {level*100:.0f}% 回撤位买入信号, "
                        f"{bar.symbol} @ {price}"
                    )
                    return self._create_signal(bar, "buy", confidence, level)

                if trend_down and price >= target_price:
                    logger.info(
                        f"{self.STRATEGY_ID}: {level*100:.0f}% 反弹位卖出信号, "
                        f"{bar.symbol} @ {price}"
                    )
                    return self._create_signal(bar, "sell", confidence, level)

        return None

    def _volume_confirm(self, bar: Bar) -> bool:
        """成交量确认"""
        if len(self._bars) < 20:
            return True

        avg_volume = sum([b.volume for b in self._bars[-20:]]) / 20
        return bar.volume < avg_volume * self.params["volume_multiplier"]

    def _create_signal(self, bar: Bar, direction: str,
                       confidence: float, level: float) -> TradingSignal:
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
            signal_type=SignalType.FIFTY_PERCENT if level == 0.50 else SignalType.RETRACEMENT,
            data={"retracement_level": level}
        )

    def info(self) -> dict:
        info = super().info()
        info["position"] = self._position
        return info