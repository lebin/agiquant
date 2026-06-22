#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/trend_reversal.py

"""
趋势反转策略 (S02)

核心思想（基于《交易规则白皮书》2.1.3）：
1. 当 20 日均线跌破 50 日均线且出现顶部反转信号日时，平多并反手做空
2. 当 20 日均线突破 50 日均线且出现底部反转信号日时，平空并反手做多
3. 结合均线交叉和反转信号日双重确认

策略逻辑：
1. 计算 20 日和 50 日移动平均线
2. 检测均线交叉（金叉/死叉）
3. 检测反转信号日（RDP Top/Bottom）
4. 双重确认后生成反转信号

适用市场：期货、股票
触发频率：每日检查
"""

from typing import Optional, List
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar
from src.core.utils.logger import logger


class TrendReversalStrategy(BaseStrategy):
    """
    趋势反转策略 (S02)

    使用均线交叉 + 反转信号日双重确认，捕捉趋势反转机会。
    """

    # ===== 策略元信息 =====
    STRATEGY_ID = "trend_reversal"
    STRATEGY_NAME = "趋势反转策略"
    STRATEGY_VERSION = "1.0.0"
    STRATEGY_AUTHOR = "Zheng Lie Bin"

    def __init__(self, config: dict = None):
        """初始化策略"""
        super().__init__(config)
        self._bars: List[Bar] = []
        self._position: Optional[str] = None
        self._rdp_counter: int = 0

    def get_default_params(self) -> dict:
        """
        策略参数定义

        参数说明：
        - fast_ma: 快线周期（默认20日）
        - slow_ma: 慢线周期（默认50日）
        - min_bars: 最小K线数量
        - require_rdp_confirm: 是否要求反转信号日确认
        - confirmation_bars: 信号确认K线数
        - stop_loss_pct: 止损比例
        - take_profit_pct: 止盈比例
        - min_confidence: 最小置信度
        """
        return {
            "fast_ma": 20,
            "slow_ma": 50,
            "min_bars": 55,
            "require_rdp_confirm": True,
            "confirmation_bars": 1,
            "stop_loss_pct": 0.025,
            "take_profit_pct": 0.06,
            "min_confidence": 0.6,
        }

    def init(self) -> None:
        """策略初始化"""
        self._bars = []
        self._position = None
        self._rdp_counter = 0
        self._initialized = True
        logger.info(f"策略 {self.STRATEGY_ID} 初始化完成")

    def on_bar(self, bar: Bar) -> Optional[TradingSignal]:
        """K线事件处理"""
        # 1. 缓存数据
        self._bars.append(bar)

        # 2. 检查数据是否充足
        if len(self._bars) < self.params["min_bars"]:
            return None

        # 3. 计算均线
        fast_ma = self._calc_ma(self.params["fast_ma"])
        slow_ma = self._calc_ma(self.params["slow_ma"])
        prev_fast = self._calc_ma(self.params["fast_ma"], offset=1)
        prev_slow = self._calc_ma(self.params["slow_ma"], offset=1)

        if any(v is None for v in [fast_ma, slow_ma, prev_fast, prev_slow]):
            return None

        price = bar.close

        # 4. 检测均线交叉
        golden_cross = prev_fast <= prev_slow and fast_ma > slow_ma
        death_cross = prev_fast >= prev_slow and fast_ma < slow_ma

        # 5. 检测反转信号日
        rdp_top = self._is_top_reversal_day(bar)
        rdp_bottom = self._is_bottom_reversal_day(bar)

        # 6. RDP 信号计数（连续确认）
        if rdp_top or rdp_bottom:
            self._rdp_counter += 1
        else:
            self._rdp_counter = 0

        # 7. 生成反转信号
        # 金叉 + 底部反转信号日 → 买入反转
        if (golden_cross and rdp_bottom and
            self._rdp_counter >= self.params["confirmation_bars"]):
            logger.info(
                f"{self.STRATEGY_ID}: 金叉 + 底部反转信号日, "
                f"{bar.symbol} @ {price}"
            )
            self._position = "long"
            return self._create_signal(bar, "buy", 0.85)

        # 死叉 + 顶部反转信号日 → 卖出反转
        if (death_cross and rdp_top and
            self._rdp_counter >= self.params["confirmation_bars"]):
            logger.info(
                f"{self.STRATEGY_ID}: 死叉 + 顶部反转信号日, "
                f"{bar.symbol} @ {price}"
            )
            self._position = "short"
            return self._create_signal(bar, "sell", 0.85)

        return None

    def _calc_ma(self, period: int, offset: int = 0) -> Optional[float]:
        """计算移动平均线"""
        if len(self._bars) < period + offset:
            return None
        closes = [b.close for b in self._bars[-(period + offset):-offset]]
        return sum(closes) / len(closes)

    def _is_top_reversal_day(self, bar: Bar) -> bool:
        """检测顶部反转信号日 (RDP Top)"""
        if len(self._bars) < 2:
            return False
        yesterday = self._bars[-2]
        return (
            bar.open > yesterday.high and
            bar.close < yesterday.close and
            bar.close <= bar.low * 1.002
        )

    def _is_bottom_reversal_day(self, bar: Bar) -> bool:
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

        return self.create_signal(
            symbol=bar.symbol,
            action=action,
            price=price,
            confidence=confidence,
            stop_loss=stop_loss,
            target_price=target,
            signal_type=SignalType.TREND_REVERSAL,
            data={
                "fast_ma": self._calc_ma(self.params["fast_ma"]),
                "slow_ma": self._calc_ma(self.params["slow_ma"]),
                "rdp_confirmed": self.params["require_rdp_confirm"],
            }
        )

    def info(self) -> dict:
        """获取策略信息"""
        info = super().info()
        info["position"] = self._position
        info["rdp_counter"] = self._rdp_counter
        return info