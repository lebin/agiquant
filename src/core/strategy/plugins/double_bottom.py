#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/double_bottom.py

"""
双底交易策略 (S03)

核心思想（基于《交易规则白皮书》2.2.3）：
1. 检测最近 20 根 K 线中的两个低点
2. 若第二个低点高于第一个低点 98% 以上
3. 且价格反弹突破颈线，触发买入信号

策略逻辑：
1. 识别近期低点
2. 判断是否形成双底形态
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


class DoubleBottomStrategy(BaseStrategy):
    """
    双底交易策略 (S03)

    识别双底形态，在颈线突破时生成买入信号。
    """

    # ===== 策略元信息 =====
    STRATEGY_ID = "double_bottom"
    STRATEGY_NAME = "双底交易策略"
    STRATEGY_VERSION = "1.0.0"
    STRATEGY_AUTHOR = "Zheng Lie Bin"

    def __init__(self, config: dict = None):
        """初始化策略"""
        super().__init__(config)
        self._bars: List[Bar] = []
        self._bottoms: List[Tuple[int, float]] = []
        self._neckline: Optional[float] = None
        self._pattern_confirmed: bool = False

    def get_default_params(self) -> dict:
        """
        策略参数定义

        参数说明：
        - lookback: 回看窗口（默认20根K线）
        - bottom_tolerance: 底部容差（第二个底 > 第一个底 × 98%）
        - volume_confirm: 是否要求成交量确认
        - min_bars: 最小K线数量
        - stop_loss_pct: 止损比例
        - take_profit_pct: 止盈比例
        - min_confidence: 最小置信度
        """
        return {
            "lookback": 20,
            "bottom_tolerance": 0.98,
            "volume_confirm": True,
            "min_bars": 20,
            "stop_loss_pct": 0.025,
            "take_profit_pct": 0.06,
            "min_confidence": 0.6,
        }

    def init(self) -> None:
        """策略初始化"""
        self._bars = []
        self._bottoms = []
        self._neckline = None
        self._pattern_confirmed = False
        self._initialized = True
        logger.info(f"策略 {self.STRATEGY_ID} 初始化完成")

    def on_bar(self, bar: Bar) -> Optional[TradingSignal]:
        """K线事件处理"""
        # 1. 缓存数据
        self._bars.append(bar)

        # 2. 检查数据是否充足
        if len(self._bars) < self.params["min_bars"]:
            return None

        # 3. 识别底部
        self._identify_bottoms()

        if len(self._bottoms) < 2:
            return None

        # 4. 检测双底形态
        if not self._detect_double_bottom():
            return None

        # 5. 计算颈线并检测突破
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
                f"{self.STRATEGY_ID}: 双底形态突破颈线 "
                f"{neckline:.2f} -> {price:.2f}, {bar.symbol}"
            )

            self._pattern_confirmed = True

            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.BUY,
                price=price,
                confidence=0.75,
                stop_loss=price * (1 - self.params["stop_loss_pct"]),
                target_price=price * (1 + self.params["take_profit_pct"]),
                signal_type=SignalType.DOUBLE_BOTTOM,
                data={
                    "neckline": neckline,
                    "bottoms": [{"index": i, "price": p} for i, p in self._bottoms],
                }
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

    def _detect_double_bottom(self) -> bool:
        """检测双底形态"""
        if len(self._bottoms) < 2:
            return False

        recent_bottoms = self._bottoms[-2:]
        b1, b2 = recent_bottoms

        return b2[1] > b1[1] * self.params["bottom_tolerance"]

    def _calc_neckline(self) -> Optional[float]:
        """计算颈线位置"""
        if len(self._bottoms) < 2:
            return None

        start_idx = self._bottoms[-2][0]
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
        """获取策略信息"""
        info = super().info()
        info["pattern_confirmed"] = self._pattern_confirmed
        info["bottoms_count"] = len(self._bottoms)
        info["neckline"] = self._neckline
        return info