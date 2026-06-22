#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/s18_safest_entry.py

"""
最安全买卖点策略 (S18)

核心思想（基于《交易规则白皮书》2.15）：
1. 最安全的买入点：价格形成底部形态后突破前高
2. 最安全的卖出点：价格形成顶部形态后跌破前低
3. 安全买卖点需要形态确认 + 突破确认 + 成交量确认

策略逻辑：
1. 识别底部/顶部形态
2. 检测突破确认
3. 成交量确认
4. 趋势确认
5. 生成高置信度信号

适用市场：期货、股票
触发频率：每日检查
"""

from typing import Optional, List
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar
from src.core.utils.logger import logger


class SafestEntryStrategy(BaseStrategy):
    """
    最安全买卖点策略 (S18)

    综合形态识别、突破确认、成交量确认和趋势确认，生成高置信度信号。
    """

    # ===== 策略元信息 =====
    STRATEGY_ID = "s18_safest_entry"
    STRATEGY_NAME = "最安全买卖点策略"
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
            "lookback": 30,
            "volume_confirm": True,
            "volume_multiplier": 1.5,
            "min_bars": 30,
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

        # 1. 形态识别
        bottom_pattern = self._detect_bottom_pattern()
        top_pattern = self._detect_top_pattern()

        price = bar.close

        # 2. 趋势确认
        fast_ma = sum([b.close for b in self._bars[-10:]]) / 10
        slow_ma = sum([b.close for b in self._bars[-30:]]) / 30
        trend_up = fast_ma > slow_ma
        trend_down = fast_ma < slow_ma

        # 3. 突破确认
        if bottom_pattern and trend_up:
            # 底部形态 + 上升趋势 → 寻找买入点
            recent_high = max([b.high for b in self._bars[-lookback:-1]])
            if price > recent_high * 1.01:
                # 突破确认
                if self.params["volume_confirm"]:
                    if not self._volume_confirm(bar):
                        logger.debug(f"{self.STRATEGY_ID}: 突破成交量确认未通过")
                        return None

                logger.info(
                    f"{self.STRATEGY_ID}: 最安全买点确认, {bar.symbol} @ {price}"
                )
                return self._create_signal(bar, "buy", 0.90, "safe_buy")

        if top_pattern and trend_down:
            # 顶部形态 + 下降趋势 → 寻找卖出点
            recent_low = min([b.low for b in self._bars[-lookback:-1]])
            if price < recent_low * 0.99:
                if self.params["volume_confirm"]:
                    if not self._volume_confirm(bar):
                        logger.debug(f"{self.STRATEGY_ID}: 跌破成交量确认未通过")
                        return None

                logger.info(
                    f"{self.STRATEGY_ID}: 最安全卖点确认, {bar.symbol} @ {price}"
                )
                return self._create_signal(bar, "sell", 0.90, "safe_sell")

        return None

    def _detect_bottom_pattern(self) -> bool:
        """检测底部形态（双底或三底）"""
        if len(self._bars) < 20:
            return False

        bottoms = []
        window = 3

        for i in range(window, len(self._bars) - window):
            bar = self._bars[i]
            left_bars = self._bars[i-window:i]
            right_bars = self._bars[i+1:i+window+1]

            if all(bar.low < b.low for b in left_bars) and \
               all(bar.low < b.low for b in right_bars):
                bottoms.append(bar.low)

        if len(bottoms) >= 2:
            recent_bottoms = bottoms[-2:]
            if recent_bottoms[1] > recent_bottoms[0] * 0.98:
                return True

        return False

    def _detect_top_pattern(self) -> bool:
        """检测顶部形态（双顶或三顶）"""
        if len(self._bars) < 20:
            return False

        tops = []
        window = 3

        for i in range(window, len(self._bars) - window):
            bar = self._bars[i]
            left_bars = self._bars[i-window:i]
            right_bars = self._bars[i+1:i+window+1]

            if all(bar.high > b.high for b in left_bars) and \
               all(bar.high > b.high for b in right_bars):
                tops.append(bar.high)

        if len(tops) >= 2:
            recent_tops = tops[-2:]
            if recent_tops[1] < recent_tops[0] * 1.02:
                return True

        return False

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
            signal_type=SignalType.TREND_REVERSAL,
            data={"pattern": pattern}
        )

    def info(self) -> dict:
        info = super().info()
        info["position"] = self._position
        return info