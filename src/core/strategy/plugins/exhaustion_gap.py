#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/exhaustion_gap.py

"""
衰竭缺口策略 (S07)

核心思想（基于《交易规则白皮书》2.4.3）：
1. 检测上涨/下跌过程中的衰竭缺口
2. 向上的衰竭缺口：长期上涨后出现向上跳空，次日回补
3. 向下的衰竭缺口：长期下跌后出现向下跳空，次日回补
4. 确认后平仓原有仓位并反手

策略逻辑：
1. 检测跳空缺口
2. 判断是否为衰竭缺口（缺口回补）
3. 确认动能衰竭
4. 生成反转信号

适用市场：期货、股票
触发频率：每日检查
"""

from typing import Optional, List
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar
from src.core.utils.logger import logger


class ExhaustionGapStrategy(BaseStrategy):
    """
    衰竭缺口策略 (S07)

    检测衰竭缺口，确认动能衰竭后生成反转信号。
    """

    # ===== 策略元信息 =====
    STRATEGY_ID = "exhaustion_gap"
    STRATEGY_NAME = "衰竭缺口策略"
    STRATEGY_VERSION = "1.0.0"
    STRATEGY_AUTHOR = "Zheng Lie Bin"

    def __init__(self, config: dict = None):
        """初始化策略"""
        super().__init__(config)
        self._bars: List[Bar] = []
        self._position: Optional[str] = None

    def get_default_params(self) -> dict:
        """
        策略参数定义

        参数说明：
        - trend_bars: 趋势持续K线数（判断长期上涨/下跌）
        - min_bars: 最小K线数量
        - stop_loss_pct: 止损比例
        - take_profit_pct: 止盈比例
        - min_confidence: 最小置信度
        """
        return {
            "trend_bars": 10,
            "min_bars": 15,
            "stop_loss_pct": 0.025,
            "take_profit_pct": 0.06,
            "min_confidence": 0.7,
        }

    def init(self) -> None:
        """策略初始化"""
        self._bars = []
        self._position = None
        self._initialized = True
        logger.info(f"策略 {self.STRATEGY_ID} 初始化完成")

    def on_bar(self, bar: Bar) -> Optional[TradingSignal]:
        """K线事件处理"""
        # 1. 缓存数据
        self._bars.append(bar)

        # 2. 检查数据是否充足
        if len(self._bars) < self.params["min_bars"] + 1:
            return None

        # 3. 检测跳空缺口
        gap_up, gap_down = self._detect_gap(bar)

        # 4. 向上的衰竭缺口
        if gap_up and self._is_exhaustion_gap_up(bar):
            logger.info(
                f"{self.STRATEGY_ID}: 向上衰竭缺口检测到, "
                f"{bar.symbol} @ {bar.close}"
            )
            return self._create_signal(bar, "sell", 0.85)

        # 5. 向下的衰竭缺口
        if gap_down and self._is_exhaustion_gap_down(bar):
            logger.info(
                f"{self.STRATEGY_ID}: 向下衰竭缺口检测到, "
                f"{bar.symbol} @ {bar.close}"
            )
            return self._create_signal(bar, "buy", 0.85)

        return None

    def _detect_gap(self, bar: Bar) -> tuple:
        """检测跳空缺口"""
        if len(self._bars) < 2:
            return False, False

        yesterday = self._bars[-2]

        gap_up = bar.open > yesterday.high
        gap_down = bar.open < yesterday.low

        return gap_up, gap_down

    def _is_exhaustion_gap_up(self, bar: Bar) -> bool:
        """判断是否为向上的衰竭缺口"""
        if len(self._bars) < self.params["trend_bars"] + 2:
            return False

        # 检查是否持续上涨
        trend_bars = self.params["trend_bars"]
        recent_closes = [b.close for b in self._bars[-trend_bars:]]
        is_uptrend = all(recent_closes[i] > recent_closes[i-1]
                         for i in range(1, len(recent_closes)))

        if not is_uptrend:
            return False

        # 检查缺口回补
        yesterday = self._bars[-2]
        today = bar

        return today.low <= yesterday.high

    def _is_exhaustion_gap_down(self, bar: Bar) -> bool:
        """判断是否为向下的衰竭缺口"""
        if len(self._bars) < self.params["trend_bars"] + 2:
            return False

        # 检查是否持续下跌
        trend_bars = self.params["trend_bars"]
        recent_closes = [b.close for b in self._bars[-trend_bars:]]
        is_downtrend = all(recent_closes[i] < recent_closes[i-1]
                           for i in range(1, len(recent_closes)))

        if not is_downtrend:
            return False

        # 检查缺口回补
        yesterday = self._bars[-2]
        today = bar

        return today.high >= yesterday.low

    def _create_signal(self, bar: Bar, direction: str, confidence: float) -> TradingSignal:
        """创建交易信号"""
        price = bar.close
        action = SignalAction.SELL if direction == "sell" else SignalAction.BUY

        if direction == "sell":
            stop_loss = price * (1 + self.params["stop_loss_pct"])
            target = price * (1 - self.params["take_profit_pct"])
        else:
            stop_loss = price * (1 - self.params["stop_loss_pct"])
            target = price * (1 + self.params["take_profit_pct"])

        self._position = direction

        return self.create_signal(
            symbol=bar.symbol,
            action=action,
            price=price,
            confidence=confidence,
            stop_loss=stop_loss,
            target_price=target,
            signal_type=SignalType.EXHAUSTION_GAP,
            data={
                "gap_type": "up" if direction == "sell" else "down",
                "gap_open": bar.open,
                "gap_close": bar.close,
                "prev_high": self._bars[-2].high if len(self._bars) > 1 else None,
                "prev_low": self._bars[-2].low if len(self._bars) > 1 else None,
            }
        )

    def info(self) -> dict:
        """获取策略信息"""
        info = super().info()
        info["position"] = self._position
        return info