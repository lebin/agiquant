#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/breakout.py

"""
突破策略 (S04)

核心思想（基于《交易规则白皮书》2.2.3）：
1. 检测最近 50 根 K 线的最高点
2. 当价格超过该最高点 1% 时触发买入信号
3. 当价格跌破最近 50 根 K 线最低点 1% 时触发卖出信号

策略逻辑：
1. 计算近期高点/低点
2. 检测价格突破
3. 成交量确认有效突破
4. 生成突破信号

适用市场：期货、股票
触发频率：每日检查
"""

from typing import Optional, List
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar
from src.core.utils.logger import logger


class BreakoutStrategy(BaseStrategy):
    """
    突破策略 (S04)

    在高点/低点突破时结合成交量确认生成交易信号。
    """

    # ===== 策略元信息 =====
    STRATEGY_ID = "breakout"
    STRATEGY_NAME = "突破策略"
    STRATEGY_VERSION = "1.0.0"
    STRATEGY_AUTHOR = "Zheng Lie Bin"

    def __init__(self, config: dict = None):
        """初始化策略"""
        super().__init__(config)
        self._bars: List[Bar] = []
        self._last_breakout_high: Optional[float] = None
        self._last_breakout_low: Optional[float] = None

    def get_default_params(self) -> dict:
        """
        策略参数定义

        参数说明：
        - lookback: 回看窗口（默认50根K线）
        - breakout_threshold: 突破阈值（1%）
        - volume_confirm: 是否要求成交量确认
        - volume_multiplier: 成交量倍数（1.5倍）
        - min_bars: 最小K线数量
        - stop_loss_pct: 止损比例
        - take_profit_pct: 止盈比例
        - min_confidence: 最小置信度
        """
        return {
            "lookback": 50,
            "breakout_threshold": 0.01,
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
        self._last_breakout_high = None
        self._last_breakout_low = None
        self._initialized = True
        logger.info(f"策略 {self.STRATEGY_ID} 初始化完成")

    def on_bar(self, bar: Bar) -> Optional[TradingSignal]:
        """K线事件处理"""
        # 1. 缓存数据
        self._bars.append(bar)

        # 2. 检查数据是否充足
        if len(self._bars) < self.params["min_bars"]:
            return None

        lookback = self.params["lookback"]
        threshold = self.params["breakout_threshold"]

        # 3. 计算近期高低点
        recent_high = max([b.high for b in self._bars[-lookback:-1]])
        recent_low = min([b.low for b in self._bars[-lookback:-1]])

        price = bar.close

        # 4. 检测突破
        # 向上突破
        if price > recent_high * (1 + threshold):
            if self.params["volume_confirm"]:
                if not self._volume_confirm(bar):
                    logger.debug(f"{self.STRATEGY_ID}: 向上突破成交量确认未通过")
                    return None

            self._last_breakout_high = price

            logger.info(
                f"{self.STRATEGY_ID}: 向上突破 {recent_high:.2f} -> {price:.2f}, "
                f"{bar.symbol}"
            )

            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.BUY,
                price=price,
                confidence=0.75,
                stop_loss=price * (1 - self.params["stop_loss_pct"]),
                target_price=price * (1 + self.params["take_profit_pct"]),
                signal_type=SignalType.BREAKOUT,
                data={
                    "breakout_type": "high",
                    "breakout_level": recent_high,
                    "lookback": lookback,
                }
            )

        # 向下突破
        if price < recent_low * (1 - threshold):
            if self.params["volume_confirm"]:
                if not self._volume_confirm(bar):
                    logger.debug(f"{self.STRATEGY_ID}: 向下突破成交量确认未通过")
                    return None

            self._last_breakout_low = price

            logger.info(
                f"{self.STRATEGY_ID}: 向下突破 {recent_low:.2f} -> {price:.2f}, "
                f"{bar.symbol}"
            )

            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.SELL,
                price=price,
                confidence=0.75,
                stop_loss=price * (1 + self.params["stop_loss_pct"]),
                target_price=price * (1 - self.params["take_profit_pct"]),
                signal_type=SignalType.BREAKOUT,
                data={
                    "breakout_type": "low",
                    "breakout_level": recent_low,
                    "lookback": lookback,
                }
            )

        return None

    def _volume_confirm(self, bar: Bar) -> bool:
        """成交量确认"""
        if len(self._bars) < 20:
            return True

        avg_volume = sum([b.volume for b in self._bars[-20:]]) / 20
        return bar.volume > avg_volume * self.params["volume_multiplier"]

    def info(self) -> dict:
        """获取策略信息"""
        info = super().info()
        info["last_breakout_high"] = self._last_breakout_high
        info["last_breakout_low"] = self._last_breakout_low
        return info