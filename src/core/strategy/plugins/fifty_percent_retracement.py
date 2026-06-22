#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/fifty_percent_retracement.py

"""
50%回调策略 (S08)

核心思想（基于《交易规则白皮书》2.5.3）：
1. 计算最近 20 根 K 线的最高价和最低价
2. 当价格位于中点 ± 2% 范围内且成交量萎缩时，触发入场信号

策略逻辑：
1. 计算近期高低点
2. 计算50%回调位
3. 检测价格是否在50%位附近
4. 成交量确认
5. 生成信号

适用市场：期货、股票
触发频率：每日检查
"""

from typing import Optional, List
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar
from src.core.utils.logger import logger


class FiftyPercentRetracementStrategy(BaseStrategy):
    """
    50%回调策略 (S08)

    在价格回调到50%位置时结合成交量确认生成交易信号。
    """

    # ===== 策略元信息 =====
    STRATEGY_ID = "fifty_percent_retracement"
    STRATEGY_NAME = "50%回调策略"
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
        - lookback: 回看窗口（默认20根K线）
        - retracement_level: 回调位比例（50%）
        - tolerance_pct: 容差比例（2%）
        - volume_confirm: 是否要求成交量确认
        - volume_multiplier: 成交量倍数（小于0.8确认回调）
        - min_bars: 最小K线数量
        - stop_loss_pct: 止损比例
        - take_profit_pct: 止盈比例
        - min_confidence: 最小置信度
        """
        return {
            "lookback": 20,
            "retracement_level": 0.50,
            "tolerance_pct": 0.02,
            "volume_confirm": True,
            "volume_multiplier": 0.8,
            "min_bars": 20,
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
        # 1. 缓存数据
        self._bars.append(bar)

        # 2. 检查数据是否充足
        if len(self._bars) < self.params["min_bars"]:
            return None

        lookback = self.params["lookback"]

        # 3. 计算近期高低点
        recent_high = max([b.high for b in self._bars[-lookback:]])
        recent_low = min([b.low for b in self._bars[-lookback:]])

        price = bar.close

        # 4. 计算50%回调位
        midpoint = recent_high - (recent_high - recent_low) * self.params["retracement_level"]
        tolerance = self.params["tolerance_pct"] * midpoint

        # 5. 检测价格是否在50%位附近
        if abs(price - midpoint) > tolerance:
            return None

        # 6. 判断趋势方向（使用均线）
        if len(self._bars) < 30:
            return None

        fast_ma = sum([b.close for b in self._bars[-10:]]) / 10
        slow_ma = sum([b.close for b in self._bars[-30:]]) / 30

        trend_up = fast_ma > slow_ma
        trend_down = fast_ma < slow_ma

        # 7. 成交量确认
        if self.params["volume_confirm"]:
            if not self._volume_confirm(bar):
                logger.debug(f"{self.STRATEGY_ID}: 成交量确认未通过")
                return None

        # 8. 生成信号
        if trend_up:
            logger.info(
                f"{self.STRATEGY_ID}: 上涨趋势中回调到50%位 "
                f"{midpoint:.2f} (实际 {price:.2f}), {bar.symbol}"
            )
            return self._create_signal(bar, "buy", 0.70)

        elif trend_down:
            logger.info(
                f"{self.STRATEGY_ID}: 下跌趋势中反弹到50%位 "
                f"{midpoint:.2f} (实际 {price:.2f}), {bar.symbol}"
            )
            return self._create_signal(bar, "sell", 0.70)

        return None

    def _volume_confirm(self, bar: Bar) -> bool:
        """成交量确认（回调时成交量应萎缩）"""
        if len(self._bars) < 20:
            return True

        avg_volume = sum([b.volume for b in self._bars[-20:-1]]) / 20
        return bar.volume < avg_volume * self.params["volume_multiplier"]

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
            signal_type=SignalType.FIFTY_PERCENT,
            data={
                "retracement_level": self.params["retracement_level"],
                "midpoint": price,
                "high": recent_high,
                "low": recent_low,
            }
        )

    def info(self) -> dict:
        """获取策略信息"""
        info = super().info()
        info["position"] = self._position
        return info