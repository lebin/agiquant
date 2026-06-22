#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/rdp_bottom.py

"""
底部反转策略 (S06)

核心思想（基于《交易规则白皮书》2.3.3）：
1. 每日检测底部反转信号日
2. 一旦确认，立即平仓空头并反手做多
3. 底部反转信号日定义：
   - 开盘价 < 前一天最低价
   - 收盘价 > 前一天收盘价
   - 收盘价接近当天最高价（差距 ≤ 0.2%）

策略逻辑：
1. 检测底部反转信号日
2. 信号确认（连续K线）
3. 平空反手做多

适用市场：期货、股票
触发频率：每日检查
"""

from typing import Optional, List
from collections import defaultdict
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar
from src.core.utils.logger import logger


class RDPBottomStrategy(BaseStrategy):
    """
    底部反转策略 (S06)

    检测江恩底部反转信号日，确认后平空反手做多。
    """

    # ===== 策略元信息 =====
    STRATEGY_ID = "rdp_bottom"
    STRATEGY_NAME = "底部反转策略"
    STRATEGY_VERSION = "1.0.0"
    STRATEGY_AUTHOR = "Zheng Lie Bin"

    def __init__(self, config: dict = None):
        """初始化策略"""
        super().__init__(config)
        self._bars: List[Bar] = []
        self._signal_counter = defaultdict(int)
        self._position: Optional[str] = None

    def get_default_params(self) -> dict:
        """
        策略参数定义

        参数说明：
        - confirmation_bars: 信号确认K线数（默认1）
        - min_bars: 最小K线数量
        - stop_loss_pct: 止损比例
        - take_profit_pct: 止盈比例
        - min_confidence: 最小置信度
        """
        return {
            "confirmation_bars": 1,
            "min_bars": 5,
            "stop_loss_pct": 0.025,
            "take_profit_pct": 0.06,
            "min_confidence": 0.8,
        }

    def init(self) -> None:
        """策略初始化"""
        self._bars = []
        self._signal_counter = defaultdict(int)
        self._position = None
        self._initialized = True
        logger.info(f"策略 {self.STRATEGY_ID} 初始化完成")

    def on_bar(self, bar: Bar) -> Optional[TradingSignal]:
        """K线事件处理"""
        # 1. 缓存数据
        self._bars.append(bar)

        # 2. 检查数据是否充足
        if len(self._bars) < self.params["min_bars"]:
            return None

        # 3. 检测底部反转信号日
        if self._is_rdp_bottom(bar):
            key = f"{bar.symbol}_rdp_bottom"
            self._signal_counter[key] += 1

            if self._signal_counter[key] >= self.params["confirmation_bars"]:
                self._signal_counter[key] = 0

                logger.info(
                    f"{self.STRATEGY_ID}: 底部反转信号日确认, "
                    f"{bar.symbol} @ {bar.close}"
                )

                return self._create_signal(bar, "buy", 0.90)
        else:
            key = f"{bar.symbol}_rdp_bottom"
            self._signal_counter[key] = 0

        return None

    def _is_rdp_bottom(self, bar: Bar) -> bool:
        """检测底部反转信号日 (RDP Bottom)"""
        if len(self._bars) < 2:
            return False

        yesterday = self._bars[-2]

        return (
            bar.open < yesterday.low and
            bar.close > yesterday.close and
            bar.close >= bar.high * 0.998
        )

    def _create_signal(self, bar: Bar, direction: str, confidence: float) -> TradingSignal:
        """创建交易信号"""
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
            signal_type=SignalType.RDP_BOTTOM,
            data={
                "rdp_type": "bottom",
                "open": bar.open,
                "high": bar.high,
                "low": bar.low,
                "close": bar.close,
                "prev_low": self._bars[-2].low if len(self._bars) > 1 else None,
                "prev_close": self._bars[-2].close if len(self._bars) > 1 else None,
            }
        )

    def info(self) -> dict:
        """获取策略信息"""
        info = super().info()
        info["position"] = self._position
        info["signal_counts"] = dict(self._signal_counter)
        return info