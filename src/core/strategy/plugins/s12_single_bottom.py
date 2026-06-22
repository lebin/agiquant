#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/s12_single_bottom.py

"""
单底买入策略 (S12)

核心思想（基于《交易规则白皮书》2.11）：
1. 单底：快速下跌后的V形反转，是最强烈的买入信号
2. 检测V形反转形成的单底形态
3. 确认后触发买入信号

策略逻辑：
1. 检测快速下跌后的反转
2. 确认V形反转形态
3. 生成买入信号

适用市场：期货、股票
触发频率：每日检查
"""

from typing import Optional, List
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar
from src.core.utils.logger import logger


class SingleBottomStrategy(BaseStrategy):
    """
    单底买入策略 (S12)

    检测V形反转形成的单底形态，确认后触发买入信号。
    """

    # ===== 策略元信息 =====
    STRATEGY_ID = "s12_single_bottom"
    STRATEGY_NAME = "单底买入策略"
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
            "lookback": 10,
            "drop_threshold": 0.05,
            "reversal_threshold": 0.03,
            "min_bars": 10,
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

        if len(self._bars) < lookback + 2:
            return None

        # 检测近期是否快速下跌
        recent_closes = [b.close for b in self._bars[-lookback-1:]]
        price_drop = (recent_closes[-1] - recent_closes[0]) / recent_closes[0]

        if price_drop < -self.params["drop_threshold"]:
            # 检测V形反转（快速回升）
            last_three = [b.close for b in self._bars[-3:]]
            recovery = (last_three[-1] - last_three[0]) / last_three[0]

            if recovery > self.params["reversal_threshold"]:
                # 成交量确认
                avg_volume = sum([b.volume for b in self._bars[-lookback:]]) / lookback
                volume_spike = bar.volume > avg_volume * 1.5

                confidence = 0.85 if volume_spike else 0.75

                logger.info(
                    f"{self.STRATEGY_ID}: 单底V形反转确认, "
                    f"下跌 {abs(price_drop):.2%}, 反弹 {recovery:.2%}, {bar.symbol} @ {bar.close}"
                )

                price = bar.close
                return self.create_signal(
                    symbol=bar.symbol,
                    action=SignalAction.BUY,
                    price=price,
                    confidence=confidence,
                    stop_loss=price * (1 - self.params["stop_loss_pct"]),
                    target_price=price * (1 + self.params["take_profit_pct"]),
                    signal_type=SignalType.TREND_REVERSAL,
                    data={"drop": price_drop, "recovery": recovery, "pattern": "single_bottom"}
                )

        return None

    def info(self) -> dict:
        info = super().info()
        info["position"] = self._position
        return info