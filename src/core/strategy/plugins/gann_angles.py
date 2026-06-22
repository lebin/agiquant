#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/gann_angles.py

"""
江恩角度线策略 (S11)

核心思想（基于《江恩趋势预测法》第七章）：
1. 江恩角度线是从市场顶部或底部引出的趋势线，代表价格与时间的关系
2. 江恩角度线中最重要的角度是 45°（1×1 线），代表价格与时间等比例变化
3. 其他重要角度：1×2、2×1、1×4、4×1 等
4. 价格触及角度线时可能发生支撑或阻力
5. 角度线交叉点附近是关键转折区域

策略逻辑：
1. 识别近期高点和低点
2. 计算江恩角度线的关键位置
3. 检测价格是否接近角度线
4. 结合价格行为生成信号
5. 多条角度线交叉时信号更强

适用市场：期货、股票
触发频率：每日检查
"""

from typing import Optional, List, Tuple
import math
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar
from src.core.utils.logger import logger


class GannAnglesStrategy(BaseStrategy):
    """
    江恩角度线策略 (S11)

    基于江恩角度线理论，在价格触及关键角度线时结合价格行为生成交易信号。
    """

    # ===== 策略元信息 =====
    STRATEGY_ID = "gann_angles"
    STRATEGY_NAME = "江恩角度线策略"
    STRATEGY_VERSION = "1.0.0"
    STRATEGY_AUTHOR = "Zheng Lie Bin"

    def __init__(self, config: dict = None):
        """初始化策略"""
        super().__init__(config)
        self._bars: List[Bar] = []
        self._swing_high: Optional[Bar] = None
        self._swing_low: Optional[Bar] = None
        self._angle_lines: List[Dict] = []  # [{slope, price, type}]
        self._position: Optional[str] = None

    def get_default_params(self) -> dict:
        """
        策略参数定义

        参数说明：
        - swing_window: 识别高低点的窗口大小
        - angle_slopes: 江恩角度线斜率列表
        - tolerance_pct: 价格与角度线的容差比例
        - min_bars: 最小K线数量
        - require_touch: 是否要求价格触及角度线
        - use_volume_confirm: 是否使用成交量确认
        - require_intersection: 是否要求角度线交叉
        - stop_loss_pct: 止损比例
        - take_profit_pct: 止盈比例
        - min_confidence: 最小置信度
        """
        return {
            "swing_window": 20,
            "angle_slopes": [1.0, 0.5, 2.0, 0.25, 4.0],
            "tolerance_pct": 0.015,
            "min_bars": 30,
            "require_touch": True,
            "use_volume_confirm": True,
            "require_intersection": False,
            "stop_loss_pct": 0.025,
            "take_profit_pct": 0.06,
            "min_confidence": 0.6,
        }

    def init(self) -> None:
        """策略初始化"""
        self._bars = []
        self._swing_high = None
        self._swing_low = None
        self._angle_lines = []
        self._position = None
        self._initialized = True
        logger.info(f"策略 {self.STRATEGY_ID} 初始化完成")

    def on_bar(self, bar: Bar) -> Optional[TradingSignal]:
        """
        K线事件处理

        在每个K线到达时检查价格是否接近江恩角度线，
        并生成交易信号。
        """
        # 1. 缓存数据
        self._bars.append(bar)

        # 2. 检查数据是否充足
        if len(self._bars) < self.params["min_bars"]:
            return None

        # 3. 识别高低点
        self._identify_swings()

        if self._swing_high is None or self._swing_low is None:
            return None

        # 4. 计算角度线位置
        self._calculate_angle_lines()

        if not self._angle_lines:
            return None

        # 5. 检查价格与角度线的关系
        signal_type, confidence, stop_loss, target = self._check_angle_intersection(bar)

        if signal_type is None or confidence < self.params["min_confidence"]:
            return None

        # 6. 成交量确认（可选）
        if self.params["use_volume_confirm"]:
            if not self._volume_confirm(bar):
                logger.debug(f"{self.STRATEGY_ID}: 成交量确认未通过")
                return None

        # 7. 生成交易信号
        price = bar.close
        action = SignalAction.BUY if signal_type == "buy" else SignalAction.SELL

        # 计算触及的角度线数量
        touched_lines = self._count_touched_lines(price)

        logger.info(
            f"{self.STRATEGY_ID}: {signal_type} 信号, "
            f"触及 {touched_lines} 条角度线, "
            f"置信度 {confidence:.2f}, {bar.symbol} @ {price}"
        )

        return self.create_signal(
            symbol=bar.symbol,
            action=action,
            price=price,
            confidence=confidence,
            stop_loss=stop_loss,
            target_price=target,
            signal_type=SignalType.RETRACEMENT if signal_type == "buy" else SignalType.RDP_TOP,
            data={
                "angle_count": len(self._angle_lines),
                "touched_lines": touched_lines,
                "swing_high": self._swing_high.close if self._swing_high else None,
                "swing_low": self._swing_low.close if self._swing_low else None,
                "closest_angle": self._get_closest_angle(price),
            }
        )

    def _identify_swings(self):
        """识别近期高点和低点"""
        if len(self._bars) < self.params["swing_window"] * 2:
            return

        window = self.params["swing_window"]
        recent_bars = self._bars[-window:]

        high_bar = max(recent_bars, key=lambda b: b.high)
        low_bar = min(recent_bars, key=lambda b: b.low)

        high_idx = self._bars.index(high_bar)
        low_idx = self._bars.index(low_bar)

        if abs(high_idx - low_idx) < 5:
            return

        self._swing_high = high_bar
        self._swing_low = low_bar

        logger.debug(
            f"{self.STRATEGY_ID}: 识别摆动点 - 高点 {high_bar.close:.2f}, "
            f"低点 {low_bar.close:.2f}"
        )

    def _calculate_angle_lines(self):
        """
        计算江恩角度线位置

        从高点向下引阻力线，从低点向上引支撑线。
        """
        if self._swing_high is None or self._swing_low is None:
            return

        high_price = self._swing_high.close
        low_price = self._swing_low.close
        range_price = high_price - low_price

        if range_price <= 0:
            return

        high_idx = self._bars.index(self._swing_high)
        low_idx = self._bars.index(self._swing_low)
        time_distance = abs(high_idx - low_idx)

        if time_distance == 0:
            return

        slope_1x1 = range_price / time_distance
        self._angle_lines = []

        for slope_ratio in self.params["angle_slopes"]:
            slope = slope_ratio * slope_1x1

            # 从高点向下的阻力线
            for i in range(1, 8):
                line_price = high_price - slope * i
                if line_price > low_price and line_price < high_price * 1.2:
                    self._angle_lines.append({
                        "slope": slope_ratio,
                        "price": line_price,
                        "type": "resistance",
                        "origin": "high",
                        "index": i,
                    })

            # 从低点向上的支撑线
            for i in range(1, 8):
                line_price = low_price + slope * i
                if line_price < high_price and line_price > low_price * 0.8:
                    self._angle_lines.append({
                        "slope": slope_ratio,
                        "price": line_price,
                        "type": "support",
                        "origin": "low",
                        "index": i,
                    })

        # 按价格排序
        self._angle_lines.sort(key=lambda x: x["price"])

        logger.debug(f"{self.STRATEGY_ID}: 计算角度线 {len(self._angle_lines)} 条")

    def _check_angle_intersection(self, bar: Bar) -> tuple:
        """
        检查价格与角度线的交点

        返回: (signal_type, confidence, stop_loss, target_price)
        """
        price = bar.close
        tolerance = self.params["tolerance_pct"]
        touched_count = 0

        for line in self._angle_lines:
            line_price = line["price"]

            if abs(price - line_price) / max(price, 1) < tolerance:
                touched_count += 1

                # 支撑线附近 + 价格从下方突破 → 买入信号
                if line["type"] == "support":
                    if price > line_price and self._bars[-2].close < line_price:
                        stop_loss = price * (1 - self.params["stop_loss_pct"])
                        target = price * (1 + self.params["take_profit_pct"])
                        confidence = 0.70 + (touched_count - 1) * 0.05
                        return "buy", min(confidence, 0.90), stop_loss, target

                # 阻力线附近 + 价格从上方跌破 → 卖出信号
                if line["type"] == "resistance":
                    if price < line_price and self._bars[-2].close > line_price:
                        stop_loss = price * (1 + self.params["stop_loss_pct"])
                        target = price * (1 - self.params["take_profit_pct"])
                        confidence = 0.70 + (touched_count - 1) * 0.05
                        return "sell", min(confidence, 0.90), stop_loss, target

        # 多条角度线交叉区域（支撑和阻力交汇）
        if self.params["require_intersection"] and touched_count >= 2:
            # 在支撑和阻力交汇处，信号更强
            if self._is_intersection_zone(price):
                stop_loss = price * (1 - self.params["stop_loss_pct"])
                target = price * (1 + self.params["take_profit_pct"])
                return "buy", 0.80, stop_loss, target

        return None, 0, None, None

    def _count_touched_lines(self, price: float) -> int:
        """计算当前价格触及的角度线数量"""
        tolerance = self.params["tolerance_pct"]
        count = 0

        for line in self._angle_lines:
            if abs(price - line["price"]) / max(price, 1) < tolerance:
                count += 1

        return count

    def _get_closest_angle(self, price: float) -> Optional[Dict]:
        """获取最接近的角度线"""
        if not self._angle_lines:
            return None

        closest = min(self._angle_lines, key=lambda x: abs(x["price"] - price))

        if abs(closest["price"] - price) / max(price, 1) < self.params["tolerance_pct"] * 2:
            return closest

        return None

    def _is_intersection_zone(self, price: float) -> bool:
        """判断是否在角度线交叉区域"""
        tolerance = self.params["tolerance_pct"] * 2

        support_lines = [l for l in self._angle_lines if l["type"] == "support"]
        resistance_lines = [l for l in self._angle_lines if l["type"] == "resistance"]

        for s in support_lines:
            for r in resistance_lines:
                if abs(s["price"] - r["price"]) / max(price, 1) < tolerance:
                    if abs(price - s["price"]) / max(price, 1) < tolerance:
                        return True

        return False

    def _volume_confirm(self, bar: Bar) -> bool:
        """成交量确认"""
        if len(self._bars) < 20:
            return True

        avg_volume = sum([b.volume for b in self._bars[-20:]]) / 20
        return bar.volume > avg_volume * 1.0

    def info(self) -> dict:
        """获取策略信息"""
        info = super().info()
        info["swing_high"] = self._swing_high.close if self._swing_high else None
        info["swing_low"] = self._swing_low.close if self._swing_low else None
        info["angle_count"] = len(self._angle_lines)
        info["position"] = self._position
        return info