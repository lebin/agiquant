#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/s13_triple_bottom.py

"""
三底买入策略 (S13)

核心思想（基于《交易规则白皮书》2.11）：
1. 三重底是可靠的买入信号
2. 检测三重底形态
3. 低点依次抬高确认
4. 触发买入信号

策略逻辑：
1. 识别三个底部
2. 验证低点依次抬高
3. 检测颈线突破
4. 生成买入信号

适用市场：期货、股票
触发频率：每日检查
"""

from typing import Optional, List, Tuple
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar
from src.core.utils.logger import logger


class TripleBottomStrategy(BaseStrategy):
    """
    三底买入策略 (S13)

    检测三重底形态，确认后触发买入信号。
    """

    # ===== 策略元信息 =====
    STRATEGY_ID = "s13_triple_bottom"
    STRATEGY_NAME = "三底买入策略"
    STRATEGY_VERSION = "1.0.0"
    STRATEGY_AUTHOR = "Zheng Lie Bin"

    def __init__(self, config: dict = None):
        """初始化策略"""
        super().__init__(config)
        self._bars: List[Bar] = []
        self._bottoms: List[Tuple[int, float]] = []
        self._position: Optional[str] = None

    def get_default_params(self) -> dict:
        """策略参数定义"""
        return {
            "lookback": 30,
            "bottom_tolerance": 0.98,
            "volume_confirm": True,
            "min_bars": 30,
            "stop_loss_pct": 0.025,
            "take_profit_pct": 0.06,
            "min_confidence": 0.6,
        }

    def init(self) -> None:
        """策略初始化"""
        self._bars = []
        self._bottoms = []
        self._position = None
        self._initialized = True
        logger.info(f"策略 {self.STRATEGY_ID} 初始化完成")

    def on_bar(self, bar: Bar) -> Optional[TradingSignal]:
        """K线事件处理"""
        self._bars.append(bar)

        if len(self._bars) < self.params["min_bars"]:
            return None

        self._identify_bottoms()

        if len(self._bottoms) < 3:
            return None

        if not self._detect_triple_bottom():
            return None

        price = bar.close
        neckline = self._calc_neckline()

        if neckline is None:
            return None

        if price > neckline * 1.01:
            if self.params["volume_confirm"]:
                if not self._volume_confirm(bar):
                    logger.debug(f"{self.STRATEGY_ID}: 成交量确认未通过")
                    return None

            logger.info(
                f"{self.STRATEGY_ID}: 三底形态突破颈线, {bar.symbol} @ {price}"
            )

            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.BUY,
                price=price,
                confidence=0.80,
                stop_loss=price * (1 - self.params["stop_loss_pct"]),
                target_price=price * (1 + self.params["take_profit_pct"]),
                signal_type=SignalType.TRIPLE_BOTTOM,
                data={"neckline": neckline, "bottoms": self._bottoms}
            )

        return None

    def _identify_bottoms(self):
        """识别近期低点"""
        lookback = self.params["lookback"]
        if len(self._bars) < lookback:
            return

        self._bottoms = []
        window = 3

        for i in range(window, len(self._bars) - window):
            bar = self._bars[i]
            left_bars = self._bars[i-window:i]
            right_bars = self._bars[i+1:i+window+1]

            is_low = all(bar.low < b.low for b in left_bars) and \
                     all(bar.low < b.low for b in right_bars)

            if is_low:
                self._bottoms.append((i, bar.low))

        self._bottoms = [b for b in self._bottoms if b[0] > len(self._bars) - lookback]

    def _detect_triple_bottom(self) -> bool:
        """检测三重底形态"""
        if len(self._bottoms) < 3:
            return False

        recent_bottoms = self._bottoms[-3:]
        b1, b2, b3 = recent_bottoms

        return (b2[1] > b1[1] * self.params["bottom_tolerance"] and
                b3[1] > b2[1] * self.params["bottom_tolerance"])

    def _calc_neckline(self) -> Optional[float]:
        """计算颈线位置"""
        if len(self._bottoms) < 3:
            return None

        start_idx = self._bottoms[-3][0]
        end_idx = self._bottoms[-1][0]

        if start_idx >= end_idx:
            return None

        return max([self._bars[i].high for i in range(start_idx, end_idx + 1)])

    def _volume_confirm(self, bar: Bar) -> bool:
        """成交量确认"""
        if len(self._bars) < 20:
            return True

        avg_volume = sum([b.volume for b in self._bars[-20:]]) / 20
        return bar.volume > avg_volume * 1.2

    def info(self) -> dict:
        info = super().info()
        info["position"] = self._position
        info["bottoms_count"] = len(self._bottoms)
        return info