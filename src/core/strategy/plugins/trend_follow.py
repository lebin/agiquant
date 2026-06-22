#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/trend_follow.py

"""
趋势跟随策略 (S01)

核心思想（基于《交易规则白皮书》2.1.3）：
1. 当 20 日均线 > 50 日均线且 ADX > 25 时，只做多
2. 当 20 日均线 < 50 日均线且 ADX > 25 时，只做空
3. 入场点由形态信号触发（金叉/死叉）
4. 使用 ADX 确认趋势强度

策略逻辑：
1. 计算 20 日和 50 日移动平均线
2. 计算 ADX 判断趋势强度
3. 金叉/死叉作为入场信号
4. 追踪止损管理仓位

适用市场：期货、股票
触发频率：每日检查
"""

from typing import Optional, List
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar
from src.core.utils.logger import logger


class TrendFollowStrategy(BaseStrategy):
    """
    趋势跟随策略 (S01)

    使用 20/50 日均线 + ADX 趋势过滤，在趋势明确时跟随交易。
    """

    # ===== 策略元信息 =====
    STRATEGY_ID = "trend_follow"
    STRATEGY_NAME = "趋势跟随策略"
    STRATEGY_VERSION = "1.0.0"
    STRATEGY_AUTHOR = "Zheng Lie Bin"

    def __init__(self, config: dict = None):
        """初始化策略"""
        super().__init__(config)
        self._bars: List[Bar] = []
        self._trend_direction: str = "neutral"  # up, down, neutral
        self._entry_price: Optional[float] = None
        self._trailing_stop: Optional[float] = None
        self._highest_price: Optional[float] = None
        self._lowest_price: Optional[float] = None

    def get_default_params(self) -> dict:
        """
        策略参数定义

        参数说明：
        - fast_ma: 快线周期（默认20日）
        - slow_ma: 慢线周期（默认50日）
        - adx_period: ADX 计算周期
        - adx_threshold: ADX 阈值（趋势强度要求，默认25）
        - min_bars: 最小K线数量
        - stop_loss_pct: 止损比例
        - take_profit_pct: 止盈比例
        - trailing_stop_pct: 追踪止损比例
        - min_confidence: 最小置信度
        """
        return {
            "fast_ma": 20,
            "slow_ma": 50,
            "adx_period": 14,
            "adx_threshold": 25,
            "min_bars": 55,
            "stop_loss_pct": 0.025,
            "take_profit_pct": 0.06,
            "trailing_stop_pct": 0.02,
            "min_confidence": 0.6,
        }

    def init(self) -> None:
        """策略初始化"""
        self._bars = []
        self._trend_direction = "neutral"
        self._entry_price = None
        self._trailing_stop = None
        self._highest_price = None
        self._lowest_price = None
        self._initialized = True
        logger.info(f"策略 {self.STRATEGY_ID} 初始化完成")

    def on_bar(self, bar: Bar) -> Optional[TradingSignal]:
        """
        K线事件处理

        在每个K线到达时计算均线和 ADX，
        根据趋势方向和信号生成交易指令。
        """
        # 1. 缓存数据
        self._bars.append(bar)

        # 2. 检查数据是否充足
        if len(self._bars) < self.params["min_bars"]:
            return None

        # 3. 计算指标
        fast_ma = self._calc_ma(self.params["fast_ma"])
        slow_ma = self._calc_ma(self.params["slow_ma"])
        adx = self._calc_adx(self.params["adx_period"])

        if fast_ma is None or slow_ma is None or adx is None:
            return None

        price = bar.close

        # 4. 更新追踪价格
        if self._trend_direction == "up":
            self._highest_price = max(self._highest_price or price, price)
            self._trailing_stop = self._highest_price * (1 - self.params["trailing_stop_pct"])
        elif self._trend_direction == "down":
            self._lowest_price = min(self._lowest_price or price, price)
            self._trailing_stop = self._lowest_price * (1 + self.params["trailing_stop_pct"])

        # 5. 趋势判断
        prev_fast = self._calc_ma(self.params["fast_ma"], offset=1)
        prev_slow = self._calc_ma(self.params["slow_ma"], offset=1)

        if prev_fast is None or prev_slow is None:
            return None

        golden_cross = prev_fast <= prev_slow and fast_ma > slow_ma
        death_cross = prev_fast >= prev_slow and fast_ma < slow_ma

        # 6. 趋势跟随信号（ADX >= 25 确认趋势）
        if golden_cross and adx >= self.params["adx_threshold"]:
            self._trend_direction = "up"
            self._entry_price = price
            self._highest_price = price
            self._trailing_stop = price * (1 - self.params["stop_loss_pct"])

            logger.info(
                f"{self.STRATEGY_ID}: 金叉 + ADX({adx:.2f}) 买入信号, "
                f"{bar.symbol} @ {price}"
            )

            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.BUY,
                price=price,
                confidence=0.80,
                stop_loss=price * (1 - self.params["stop_loss_pct"]),
                target_price=price * (1 + self.params["take_profit_pct"]),
                signal_type=SignalType.TREND_FOLLOW,
                data={
                    "fast_ma": fast_ma,
                    "slow_ma": slow_ma,
                    "adx": adx,
                }
            )

        if death_cross and adx >= self.params["adx_threshold"]:
            self._trend_direction = "down"
            self._entry_price = price
            self._lowest_price = price
            self._trailing_stop = price * (1 + self.params["stop_loss_pct"])

            logger.info(
                f"{self.STRATEGY_ID}: 死叉 + ADX({adx:.2f}) 卖出信号, "
                f"{bar.symbol} @ {price}"
            )

            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.SELL,
                price=price,
                confidence=0.80,
                stop_loss=price * (1 + self.params["stop_loss_pct"]),
                target_price=price * (1 - self.params["take_profit_pct"]),
                signal_type=SignalType.TREND_REVERSAL,
                data={
                    "fast_ma": fast_ma,
                    "slow_ma": slow_ma,
                    "adx": adx,
                }
            )

        # 7. 追踪止损检查
        if self._trend_direction == "up" and self._trailing_stop:
            if price <= self._trailing_stop:
                logger.info(
                    f"{self.STRATEGY_ID}: 多头追踪止损触发, "
                    f"{bar.symbol} @ {price}, 止损 {self._trailing_stop:.2f}"
                )
                self._trend_direction = "neutral"
                self._trailing_stop = None
                self._highest_price = None

                return self.create_signal(
                    symbol=bar.symbol,
                    action=SignalAction.CLOSE_LONG,
                    price=price,
                    confidence=0.95,
                    stop_loss=None,
                    target_price=None,
                    signal_type=SignalType.TREND_REVERSAL,
                    data={"reason": "trailing_stop", "stop_price": self._trailing_stop}
                )

        if self._trend_direction == "down" and self._trailing_stop:
            if price >= self._trailing_stop:
                logger.info(
                    f"{self.STRATEGY_ID}: 空头追踪止损触发, "
                    f"{bar.symbol} @ {price}, 止损 {self._trailing_stop:.2f}"
                )
                self._trend_direction = "neutral"
                self._trailing_stop = None
                self._lowest_price = None

                return self.create_signal(
                    symbol=bar.symbol,
                    action=SignalAction.CLOSE_SHORT,
                    price=price,
                    confidence=0.95,
                    stop_loss=None,
                    target_price=None,
                    signal_type=SignalType.TREND_REVERSAL,
                    data={"reason": "trailing_stop", "stop_price": self._trailing_stop}
                )

        return None

    def _calc_ma(self, period: int, offset: int = 0) -> Optional[float]:
        """计算移动平均线"""
        if len(self._bars) < period + offset:
            return None
        closes = [b.close for b in self._bars[-(period + offset):-offset]]
        return sum(closes) / len(closes)

    def _calc_adx(self, period: int) -> Optional[float]:
        """计算 ADX（平均趋向指数）"""
        if len(self._bars) < period + 1:
            return None

        tr_list = []
        dm_plus_list = []
        dm_minus_list = []

        for i in range(1, len(self._bars)):
            high = self._bars[i].high
            low = self._bars[i].low
            prev_high = self._bars[i-1].high
            prev_low = self._bars[i-1].low
            prev_close = self._bars[i-1].close

            tr = max(high - low, abs(high - prev_close), abs(low - prev_close))
            tr_list.append(tr)

            dm_plus = max(0, high - prev_high) if high - prev_high > prev_low - low else 0
            dm_minus = max(0, prev_low - low) if prev_low - low > high - prev_high else 0
            dm_plus_list.append(dm_plus)
            dm_minus_list.append(dm_minus)

        tr_list = tr_list[-period:]
        dm_plus_list = dm_plus_list[-period:]
        dm_minus_list = dm_minus_list[-period:]

        if len(tr_list) < period or sum(tr_list) == 0:
            return None

        tr_sum = sum(tr_list)
        dm_plus_sum = sum(dm_plus_list)
        dm_minus_sum = sum(dm_minus_list)

        di_plus = 100 * dm_plus_sum / tr_sum
        di_minus = 100 * dm_minus_sum / tr_sum

        di_diff = abs(di_plus - di_minus)
        di_sum = di_plus + di_minus

        if di_sum == 0:
            return None

        return 100 * di_diff / di_sum

    def info(self) -> dict:
        """获取策略信息"""
        info = super().info()
        info["trend_direction"] = self._trend_direction
        info["entry_price"] = self._entry_price
        info["trailing_stop"] = self._trailing_stop
        info["highest_price"] = self._highest_price
        info["lowest_price"] = self._lowest_price
        return info