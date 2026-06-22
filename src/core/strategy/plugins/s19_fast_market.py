#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/s19_fast_market.py

"""
快速市场价位策略 (S19)

核心思想（基于《交易规则白皮书》2.16）：
1. 快速市场中，价格运动迅速，忽略正常的支撑/阻力
2. 在快速上涨市场中，回调幅度小，买入应更积极
3. 在快速下跌市场中，反弹幅度小，卖出应更积极

策略逻辑：
1. 检测快速市场状态
2. 调整仓位大小和止损范围
3. 在快速市场中积极交易

适用市场：期货、股票
触发频率：每日检查
"""

from typing import Optional, List
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar
from src.core.utils.logger import logger


class FastMarketStrategy(BaseStrategy):
    """
    快速市场价位策略 (S19)

    检测快速市场状态，调整仓位大小和止损范围，在快速市场中积极交易。
    """

    # ===== 策略元信息 =====
    STRATEGY_ID = "s19_fast_market"
    STRATEGY_NAME = "快速市场价位策略"
    STRATEGY_VERSION = "1.0.0"
    STRATEGY_AUTHOR = "Zheng Lie Bin"

    def __init__(self, config: dict = None):
        """初始化策略"""
        super().__init__(config)
        self._bars: List[Bar] = []
        self._position: Optional[str] = None
        self._fast_market: bool = False
        self._market_streak: int = 0

    def get_default_params(self) -> dict:
        """策略参数定义"""
        return {
            "fast_threshold": 0.02,
            "streak_threshold": 5,
            "min_bars": 10,
            "stop_loss_pct": 0.03,
            "take_profit_pct": 0.08,
            "min_confidence": 0.6,
        }

    def init(self) -> None:
        """策略初始化"""
        self._bars = []
        self._position = None
        self._fast_market = False
        self._market_streak = 0
        self._initialized = True
        logger.info(f"策略 {self.STRATEGY_ID} 初始化完成")

    def on_bar(self, bar: Bar) -> Optional[TradingSignal]:
        """K线事件处理"""
        self._bars.append(bar)

        if len(self._bars) < self.params["min_bars"]:
            return None

        # 检测快速市场
        self._detect_fast_market(bar)

        if not self._fast_market:
            return None

        price = bar.close

        # 快速上涨市场中积极买入
        if self._market_streak > 0 and self._market_streak <= self.params["streak_threshold"] + 2:
            # 回调即买入（快速市场中回调幅度小）
            if len(self._bars) >= 2 and bar.close < self._bars[-2].close:
                # 但仍在上升趋势中
                if bar.close > self._bars[-3].close:
                    logger.info(
                        f"{self.STRATEGY_ID}: 快速上涨市场回调买入, {bar.symbol} @ {price}"
                    )
                    return self._create_signal(bar, "buy", 0.70, "fast_up")

        # 快速下跌市场中积极卖出
        if self._market_streak < 0 and self._market_streak >= -self.params["streak_threshold"] - 2:
            if len(self._bars) >= 2 and bar.close > self._bars[-2].close:
                if bar.close < self._bars[-3].close:
                    logger.info(
                        f"{self.STRATEGY_ID}: 快速下跌市场反弹卖出, {bar.symbol} @ {price}"
                    )
                    return self._create_signal(bar, "sell", 0.70, "fast_down")

        # 快速上涨末期 → 准备反手
        if self._market_streak > self.params["streak_threshold"] + 2:
            # 出现第一次下跌
            if len(self._bars) >= 2 and bar.close < self._bars[-2].close:
                logger.info(
                    f"{self.STRATEGY_ID}: 快速上涨末期反转信号, {bar.symbol} @ {price}"
                )
                return self._create_signal(bar, "sell", 0.65, "fast_top")

        # 快速下跌末期 → 准备反手
        if self._market_streak < -self.params["streak_threshold"] - 2:
            if len(self._bars) >= 2 and bar.close > self._bars[-2].close:
                logger.info(
                    f"{self.STRATEGY_ID}: 快速下跌末期反转信号, {bar.symbol} @ {price}"
                )
                return self._create_signal(bar, "buy", 0.65, "fast_bottom")

        return None

    def _detect_fast_market(self, bar: Bar):
        """检测快速市场状态"""
        if len(self._bars) < 2:
            return

        # 计算连续涨跌
        if bar.close > self._bars[-2].close:
            if self._market_streak >= 0:
                self._market_streak += 1
            else:
                self._market_streak = 1
        else:
            if self._market_streak <= 0:
                self._market_streak -= 1
            else:
                self._market_streak = -1

        # 计算涨跌幅
        if len(self._bars) >= 5:
            change = (self._bars[-1].close - self._bars[-5].close) / self._bars[-5].close
            self._fast_market = abs(change) > self.params["fast_threshold"]

    def _create_signal(self, bar: Bar, direction: str,
                       confidence: float, pattern: str) -> TradingSignal:
        price = bar.close
        action = SignalAction.BUY if direction == "buy" else SignalAction.SELL

        # 快速市场中调整止损止盈
        stop_loss_pct = self.params["stop_loss_pct"] * 1.2 if self._fast_market else self.params["stop_loss_pct"]
        take_profit_pct = self.params["take_profit_pct"] * 1.2 if self._fast_market else self.params["take_profit_pct"]

        if direction == "buy":
            stop_loss = price * (1 - stop_loss_pct)
            target = price * (1 + take_profit_pct)
        else:
            stop_loss = price * (1 + stop_loss_pct)
            target = price * (1 - take_profit_pct)

        self._position = direction

        return self.create_signal(
            symbol=bar.symbol,
            action=action,
            price=price,
            confidence=confidence,
            stop_loss=stop_loss,
            target_price=target,
            signal_type=SignalType.TREND_FOLLOW,
            data={"pattern": pattern, "fast_market": self._fast_market, "streak": self._market_streak}
        )

    def info(self) -> dict:
        info = super().info()
        info.update({
            "position": self._position,
            "fast_market": self._fast_market,
            "market_streak": self._market_streak,
        })
        return info