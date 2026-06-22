#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/gann_time_cycle.py

"""
江恩时间周期策略 (S10)

核心思想（基于《江恩趋势预测法》第七章）：
1. 江恩认为市场存在固定的时间周期：7、14、21、28、30、45、60、90、120、180、270、360 天
2. 当价格运行到这些时间周期节点时，容易发生趋势反转
3. 结合价格形态确认入场时机
4. 时间周期共振时信号更可靠

策略逻辑：
1. 计算当前K线在时间周期中的位置
2. 检测是否到达江恩时间周期节点
3. 结合价格形态（反转信号日、突破等）确认信号
4. 多周期共振时提高置信度
5. 生成买入/卖出信号

适用市场：期货、股票
触发频率：每日检查
"""

from typing import Optional, List, Dict
from collections import defaultdict
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar
from src.core.utils.logger import logger


class GannTimeCycleStrategy(BaseStrategy):
    """
    江恩时间周期策略 (S10)

    基于江恩时间周期理论，在关键时间节点结合价格形态生成交易信号。
    """

    # ===== 策略元信息 =====
    STRATEGY_ID = "gann_time_cycle"
    STRATEGY_NAME = "江恩时间周期策略"
    STRATEGY_VERSION = "1.0.0"
    STRATEGY_AUTHOR = "Zheng Lie Bin"

    def __init__(self, config: dict = None):
        """初始化策略"""
        super().__init__(config)
        self._bars: List[Bar] = []
        self._cycle_hits: Dict[str, int] = defaultdict(int)
        self._position: Optional[str] = None
        self._last_cycle: Optional[int] = None

    def get_default_params(self) -> dict:
        """
        策略参数定义

        参数说明：
        - cycles: 江恩时间周期列表（天）
        - cycle_tolerance: 周期容差（允许误差范围）
        - min_bars: 最小K线数量
        - use_rdp_confirmation: 是否使用反转信号日确认
        - use_breakout_confirmation: 是否使用突破确认
        - require_resonance: 是否要求多周期共振
        - resonance_count: 共振周期数量
        - stop_loss_pct: 止损比例
        - take_profit_pct: 止盈比例
        - min_confidence: 最小置信度
        """
        return {
            "cycles": [7, 14, 21, 28, 30, 45, 60, 90, 120, 180, 270, 360],
            "cycle_tolerance": 2,
            "min_bars": 30,
            "use_rdp_confirmation": True,
            "use_breakout_confirmation": False,
            "require_resonance": False,
            "resonance_count": 2,
            "stop_loss_pct": 0.025,
            "take_profit_pct": 0.06,
            "min_confidence": 0.6,
        }

    def init(self) -> None:
        """策略初始化"""
        self._bars = []
        self._cycle_hits = defaultdict(int)
        self._position = None
        self._last_cycle = None
        self._initialized = True
        logger.info(f"策略 {self.STRATEGY_ID} 初始化完成")

    def on_bar(self, bar: Bar) -> Optional[TradingSignal]:
        """
        K线事件处理

        在每个K线到达时检查是否到达江恩时间周期节点，
        并确认价格形态后生成信号。
        """
        # 1. 缓存数据
        self._bars.append(bar)

        # 2. 检查数据是否充足
        if len(self._bars) < self.params["min_bars"]:
            return None

        # 3. 获取当前K线在时间周期中的位置
        current_position = len(self._bars)

        # 4. 检查是否到达周期节点
        matched_cycles = self._get_matched_cycles(current_position)

        if not matched_cycles:
            self._last_cycle = None
            return None

        # 记录周期命中
        for cycle in matched_cycles:
            key = f"cycle_{cycle}"
            self._cycle_hits[key] = self._cycle_hits.get(key, 0) + 1

        # 5. 检查共振（多个周期同时到达）
        is_resonance = len(matched_cycles) >= self.params["resonance_count"]

        if self.params["require_resonance"] and not is_resonance:
            logger.debug(
                f"{self.STRATEGY_ID}: 周期节点 {matched_cycles} 未达到共振要求"
            )
            return None

        # 6. 检测价格形态信号
        signal_type, confidence, stop_loss, target = self._detect_pattern(bar)

        if signal_type is None or confidence < self.params["min_confidence"]:
            return None

        # 7. 共振提高置信度
        if is_resonance:
            confidence = min(confidence + 0.10, 0.95)

        # 8. 生成交易信号
        price = bar.close
        action = SignalAction.BUY if signal_type == "buy" else SignalAction.SELL

        self._last_cycle = matched_cycles[0]

        logger.info(
            f"{self.STRATEGY_ID}: 周期 {matched_cycles} 节点 + {signal_type} 信号, "
            f"置信度 {confidence:.2f}, {bar.symbol} @ {price}"
        )

        return self.create_signal(
            symbol=bar.symbol,
            action=action,
            price=price,
            confidence=confidence,
            stop_loss=stop_loss,
            target_price=target,
            signal_type=SignalType.TREND_REVERSAL if signal_type == "buy" else SignalType.RDP_TOP,
            data={
                "matched_cycles": matched_cycles,
                "is_resonance": is_resonance,
                "position": current_position,
                "pattern": signal_type,
                "cycle_hits": dict(self._cycle_hits),
            }
        )

    def _get_matched_cycles(self, position: int) -> List[int]:
        """
        获取当前位置匹配的周期节点列表

        Args:
            position: 当前位置（K线数量）

        Returns:
            匹配的周期值列表
        """
        cycles = self.params["cycles"]
        tolerance = self.params["cycle_tolerance"]
        matched = []

        for cycle in cycles:
            remainder = position % cycle
            distance = min(remainder, cycle - remainder)

            if distance <= tolerance:
                matched.append(cycle)

        return matched

    def _detect_pattern(self, bar: Bar) -> tuple:
        """
        检测价格形态信号

        返回: (signal_type, confidence, stop_loss, target_price)
        - signal_type: 'buy' 或 'sell' 或 None
        - confidence: 置信度 (0-1)
        - stop_loss: 止损价格
        - target_price: 目标价格
        """
        if len(self._bars) < 2:
            return None, 0, None, None

        today = bar
        yesterday = self._bars[-2]

        # 检测底部反转信号日
        if self._is_bottom_reversal_day(today, yesterday):
            price = today.close
            stop_loss = price * (1 - self.params["stop_loss_pct"])
            target = price * (1 + self.params["take_profit_pct"])
            return "buy", 0.80, stop_loss, target

        # 检测顶部反转信号日
        if self._is_top_reversal_day(today, yesterday):
            price = today.close
            stop_loss = price * (1 + self.params["stop_loss_pct"])
            target = price * (1 - self.params["take_profit_pct"])
            return "sell", 0.80, stop_loss, target

        # 检测双底（低置信度）
        if self._is_double_bottom():
            price = today.close
            stop_loss = price * (1 - self.params["stop_loss_pct"])
            target = price * (1 + self.params["take_profit_pct"])
            return "buy", 0.65, stop_loss, target

        # 检测突破（如果启用）
        if self.params["use_breakout_confirmation"]:
            if self._is_breakout(today):
                price = today.close
                stop_loss = price * (1 - self.params["stop_loss_pct"])
                target = price * (1 + self.params["take_profit_pct"])
                return "buy", 0.70, stop_loss, target

            if self._is_breakdown(today):
                price = today.close
                stop_loss = price * (1 + self.params["stop_loss_pct"])
                target = price * (1 - self.params["take_profit_pct"])
                return "sell", 0.70, stop_loss, target

        return None, 0, None, None

    def _is_top_reversal_day(self, today: Bar, yesterday: Bar) -> bool:
        """检测顶部反转信号日"""
        if not self.params["use_rdp_confirmation"]:
            return False

        return (
            today.open > yesterday.high and
            today.close < yesterday.close and
            today.close <= today.low * 1.002
        )

    def _is_bottom_reversal_day(self, today: Bar, yesterday: Bar) -> bool:
        """检测底部反转信号日"""
        if not self.params["use_rdp_confirmation"]:
            return False

        return (
            today.open < yesterday.low and
            today.close > yesterday.close and
            today.close >= today.high * 0.998
        )

    def _is_double_bottom(self) -> bool:
        """检测双底形态"""
        if len(self._bars) < 20:
            return False

        lookback = 20
        bottoms = []

        for i in range(2, len(self._bars) - 2):
            bar = self._bars[i]
            if (bar.low < self._bars[i-1].low and
                bar.low < self._bars[i-2].low and
                bar.low < self._bars[i+1].low and
                bar.low < self._bars[i+2].low):
                bottoms.append((i, bar.low))

        if len(bottoms) >= 2:
            recent_bottoms = bottoms[-2:]
            if recent_bottoms[1][1] > recent_bottoms[0][1] * 0.98:
                return True

        return False

    def _is_breakout(self, today: Bar) -> bool:
        """检测向上突破"""
        if len(self._bars) < 20:
            return False

        recent_high = max([b.high for b in self._bars[-20:-1]])
        return today.close > recent_high * 1.01

    def _is_breakdown(self, today: Bar) -> bool:
        """检测向下突破"""
        if len(self._bars) < 20:
            return False

        recent_low = min([b.low for b in self._bars[-20:-1]])
        return today.close < recent_low * 0.99

    def info(self) -> dict:
        """获取策略信息"""
        info = super().info()
        info["cycle_hits"] = dict(self._cycle_hits)
        info["position"] = self._position
        info["last_cycle"] = self._last_cycle
        info["bars_count"] = len(self._bars)
        return info