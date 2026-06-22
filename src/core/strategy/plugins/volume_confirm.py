#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/volume_confirm.py

"""
成交量确认策略 (S09)

核心思想（基于《交易规则白皮书》2.6.3）：
1. 作为所有入场信号的过滤条件
2. 成交量不满足要求时信号无效
3. 突破确认：成交量 > 20日均量 × 1.5
4. 回调确认：成交量 < 20日均量 × 0.8

策略逻辑：
1. 计算成交量均线
2. 检测成交量模式
3. 根据成交量模式过滤信号

适用市场：所有市场
触发频率：过滤信号
"""

from typing import Optional, List
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar
from src.core.utils.logger import logger


class VolumeConfirmationStrategy(BaseStrategy):
    """
    成交量确认策略 (S09)

    作为信号过滤器，根据成交量模式确认信号有效性。
    """

    # ===== 策略元信息 =====
    STRATEGY_ID = "volume_confirm"
    STRATEGY_NAME = "成交量确认策略"
    STRATEGY_VERSION = "1.0.0"
    STRATEGY_AUTHOR = "Zheng Lie Bin"

    def __init__(self, config: dict = None):
        """初始化策略"""
        super().__init__(config)
        self._bars: List[Bar] = []

    def get_default_params(self) -> dict:
        """
        策略参数定义

        参数说明：
        - volume_ma_period: 成交量均线周期（20日）
        - breakout_multiplier: 突破成交量倍数（1.5倍）
        - retracement_multiplier: 回调成交量倍数（0.8倍）
        - min_bars: 最小K线数量
        - min_confidence: 最小置信度
        """
        return {
            "volume_ma_period": 20,
            "breakout_multiplier": 1.5,
            "retracement_multiplier": 0.8,
            "min_bars": 20,
            "min_confidence": 0.5,
        }

    def init(self) -> None:
        """策略初始化"""
        self._bars = []
        self._initialized = True
        logger.info(f"策略 {self.STRATEGY_ID} 初始化完成")

    def on_bar(self, bar: Bar) -> Optional[TradingSignal]:
        """K线事件处理"""
        # 1. 缓存数据
        self._bars.append(bar)

        # 2. 检查数据是否充足
        if len(self._bars) < self.params["min_bars"]:
            return None

        # 3. 计算成交量指标
        volume_ma = self._calc_volume_ma()
        volume_ratio = bar.volume / volume_ma if volume_ma > 0 else 1.0

        price = bar.close

        # 4. 检测成交量模式
        # 放量突破确认
        if volume_ratio >= self.params["breakout_multiplier"]:
            if len(self._bars) > 20:
                recent_high = max([b.high for b in self._bars[-20:-1]])
                if price > recent_high * 1.01:
                    logger.info(
                        f"{self.STRATEGY_ID}: 放量突破确认, "
                        f"{bar.symbol} @ {price}, 成交量比 {volume_ratio:.2f}"
                    )
                    return self._create_signal(bar, "buy", 0.75, "breakout")

                recent_low = min([b.low for b in self._bars[-20:-1]])
                if price < recent_low * 0.99:
                    logger.info(
                        f"{self.STRATEGY_ID}: 放量下跌确认, "
                        f"{bar.symbol} @ {price}, 成交量比 {volume_ratio:.2f}"
                    )
                    return self._create_signal(bar, "sell", 0.75, "breakdown")

        # 缩量回调确认
        if volume_ratio <= self.params["retracement_multiplier"]:
            if len(self._bars) > 10:
                ma_short = sum([b.close for b in self._bars[-5:]]) / 5
                ma_long = sum([b.close for b in self._bars[-20:]]) / 20

                if ma_short > ma_long and price < ma_short:
                    logger.info(
                        f"{self.STRATEGY_ID}: 缩量回调确认, "
                        f"{bar.symbol} @ {price}, 成交量比 {volume_ratio:.2f}"
                    )
                    return self._create_signal(bar, "buy", 0.65, "retracement")

                if ma_short < ma_long and price > ma_short:
                    logger.info(
                        f"{self.STRATEGY_ID}: 缩量反弹确认, "
                        f"{bar.symbol} @ {price}, 成交量比 {volume_ratio:.2f}"
                    )
                    return self._create_signal(bar, "sell", 0.65, "retracement")

        return None

    def _calc_volume_ma(self) -> float:
        """计算成交量均线"""
        if len(self._bars) < self.params["volume_ma_period"]:
            return 0

        period = self.params["volume_ma_period"]
        volumes = [b.volume for b in self._bars[-period:]]
        return sum(volumes) / len(volumes)

    def _create_signal(self, bar: Bar, direction: str,
                       confidence: float, pattern: str) -> TradingSignal:
        """创建交易信号"""
        price = bar.close
        action = SignalAction.BUY if direction == "buy" else SignalAction.SELL

        if direction == "buy":
            stop_loss = price * (1 - self.params.get("stop_loss_pct", 0.025))
            target = price * (1 + self.params.get("take_profit_pct", 0.06))
        else:
            stop_loss = price * (1 + self.params.get("stop_loss_pct", 0.025))
            target = price * (1 - self.params.get("take_profit_pct", 0.06))

        return self.create_signal(
            symbol=bar.symbol,
            action=action,
            price=price,
            confidence=confidence,
            stop_loss=stop_loss,
            target_price=target,
            signal_type=SignalType.VOLUME_CONFIRM,
            data={
                "pattern": pattern,
                "volume_ratio": bar.volume / self._calc_volume_ma() if self._calc_volume_ma() > 0 else 1.0,
                "volume": bar.volume,
                "volume_ma": self._calc_volume_ma(),
            }
        )

    def confirm_signal(self, signal: TradingSignal, bar: Bar) -> bool:
        """
        确认外部信号（作为过滤器）

        Args:
            signal: 待确认的信号
            bar: 当前K线

        Returns:
            True: 信号被确认
            False: 信号被拒绝
        """
        if len(self._bars) < self.params["min_bars"]:
            return True

        volume_ma = self._calc_volume_ma()
        if volume_ma == 0:
            return True

        volume_ratio = bar.volume / volume_ma

        # 突破类信号需要放量确认
        if signal.signal_type in [SignalType.BREAKOUT]:
            return volume_ratio >= self.params["breakout_multiplier"]

        # 回调类信号需要缩量确认
        if signal.signal_type in [SignalType.RETRACEMENT, SignalType.FIFTY_PERCENT]:
            return volume_ratio <= self.params["retracement_multiplier"]

        return True

    def info(self) -> dict:
        """获取策略信息"""
        info = super().info()
        info["volume_ma"] = self._calc_volume_ma()
        info["bars_count"] = len(self._bars)
        return info