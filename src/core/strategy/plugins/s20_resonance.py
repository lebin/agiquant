#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/s20_resonance.py

"""
波动法则/共振策略 (S20)

核心思想（基于《交易规则白皮书》2.17）：
1. 波动法则是江恩所有方法的基础
2. 当价格、时间、成交量同时满足条件时（共振），产生最强烈的信号
3. 共振是市场最可靠的信号

策略逻辑：
1. 价格共振：价格到达关键支撑/阻力位
2. 时间共振：时间到达关键周期节点
3. 成交量共振：成交量确认
4. 形态共振：形态确认
5. 当 3 个以上维度同时确认时生成高置信度信号

适用市场：期货、股票
触发频率：每日检查
"""

from typing import Optional, List, Dict
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar
from src.core.utils.logger import logger


class ResonanceStrategy(BaseStrategy):
    """
    波动法则/共振策略 (S20)

    综合价格、时间、成交量、形态四个维度，当 3 个以上维度同时确认时生成高置信度信号。
    """

    # ===== 策略元信息 =====
    STRATEGY_ID = "s20_resonance"
    STRATEGY_NAME = "波动法则/共振策略"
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
            "cycles": [7, 14, 21, 28, 30, 45, 60, 90],
            "cycle_tolerance": 2,
            "volume_confirm": True,
            "volume_multiplier": 1.5,
            "min_bars": 30,
            "resonance_threshold": 3,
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

        # 四个维度的共振检测
        price_resonance, direction = self._check_price_resonance(bar)
        time_resonance, time_direction = self._check_time_resonance(bar)
        volume_resonance = self._check_volume_resonance(bar)
        pattern_resonance, pattern_direction = self._check_pattern_resonance(bar)

        # 统计共振维度
        resonance_factors = []

        if price_resonance:
            resonance_factors.append("price")
        if time_resonance:
            resonance_factors.append("time")
        if volume_resonance:
            resonance_factors.append("volume")
        if pattern_resonance:
            resonance_factors.append("pattern")

        # 检查共振数量
        if len(resonance_factors) < self.params["resonance_threshold"]:
            return None

        # 检查方向一致性
        directions = []
        if direction:
            directions.append(direction)
        if time_direction:
            directions.append(time_direction)
        if pattern_direction:
            directions.append(pattern_direction)

        if not directions:
            return None

        # 取多数方向
        buy_count = sum(1 for d in directions if d == "buy")
        sell_count = sum(1 for d in directions if d == "sell")

        if buy_count > sell_count:
            signal_direction = "buy"
        elif sell_count > buy_count:
            signal_direction = "sell"
        else:
            signal_direction = directions[0] if directions else "hold"

        if signal_direction == "hold":
            return None

        # 计算置信度
        confidence = 0.60 + (len(resonance_factors) - 2) * 0.10
        confidence = min(confidence, 0.95)

        price = bar.close

        logger.info(
            f"{self.STRATEGY_ID}: 共振信号 - {signal_direction}, "
            f"因素: {resonance_factors}, 置信度 {confidence:.2f}, {bar.symbol} @ {price}"
        )

        return self._create_signal(bar, signal_direction, confidence, resonance_factors)

    def _check_price_resonance(self, bar: Bar) -> tuple:
        """检查价格共振（关键支撑/阻力位）"""
        if len(self._bars) < 20:
            return False, None

        lookback = self.params["lookback"]
        recent_high = max([b.high for b in self._bars[-lookback:]])
        recent_low = min([b.low for b in self._bars[-lookback:]])

        price = bar.close

        # 50%回调位
        midpoint = (recent_high + recent_low) / 2
        tolerance = 0.02 * midpoint

        if abs(price - midpoint) < tolerance:
            # 判断方向
            fast_ma = sum([b.close for b in self._bars[-10:]]) / 10
            slow_ma = sum([b.close for b in self._bars[-30:]]) / 30
            direction = "buy" if fast_ma > slow_ma else "sell"
            return True, direction

        return False, None

    def _check_time_resonance(self, bar: Bar) -> tuple:
        """检查时间共振（江恩时间周期）"""
        if len(self._bars) < 30:
            return False, None

        position = len(self._bars)
        cycles = self.params["cycles"]
        tolerance = self.params["cycle_tolerance"]

        for cycle in cycles:
            remainder = position % cycle
            distance = min(remainder, cycle - remainder)

            if distance <= tolerance:
                # 判断方向
                if len(self._bars) >= 2:
                    direction = "buy" if bar.close > self._bars[-2].close else "sell"
                    return True, direction

        return False, None

    def _check_volume_resonance(self, bar: Bar) -> bool:
        """检查成交量共振"""
        if len(self._bars) < 20:
            return False

        avg_volume = sum([b.volume for b in self._bars[-20:]]) / 20
        return bar.volume > avg_volume * self.params["volume_multiplier"]

    def _check_pattern_resonance(self, bar: Bar) -> tuple:
        """检查形态共振（反转信号日/双底等）"""
        if len(self._bars) < 2:
            return False, None

        today = bar
        yesterday = self._bars[-2]

        # 底部反转信号日
        if today.open < yesterday.low and today.close > yesterday.close and today.close >= today.high * 0.998:
            return True, "buy"

        # 顶部反转信号日
        if today.open > yesterday.high and today.close < yesterday.close and today.close <= today.low * 1.002:
            return True, "sell"

        return False, None

    def _create_signal(self, bar: Bar, direction: str,
                       confidence: float, factors: List[str]) -> TradingSignal:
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
            data={"resonance_factors": factors, "resonance_count": len(factors)}
        )

    def info(self) -> dict:
        info = super().info()
        info["position"] = self._position
        return info