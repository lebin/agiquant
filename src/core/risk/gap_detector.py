#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/risk/gap_detector.py

"""
跳空检测器

基于《自进化分仓风控交易系统》白皮书V9.5。

核心规则：
- 跳空价差 > 1个江恩点 → 否决开仓
- 跳空价差 ≤ 1个江恩点 → 允许开仓
"""

from dataclasses import dataclass
from typing import Optional

from src.core.risk.risk_constants import RISK_CONSTANTS
from src.core.utils.logger import logger


@dataclass
class GapResult:
    """跳空检测结果"""
    is_vetoed: bool            # 是否否决
    gap_size: float            # 跳空大小
    gap_ratio: float           # 跳空比例（相对于江恩点）
    threshold: float           # 否决阈值
    reason: Optional[str]      # 否决原因


class GapDetector:
    """跳空检测器

    核心规则：
    - 跳空价差 > 1个江恩点 → 否决开仓
    - 跳空价差 ≤ 1个江恩点 → 允许开仓

    使用示例：
        detector = GapDetector()
        result = detector.check_gap(
            prev_close=3000,
            current_open=3015,
            gann_point_price=10,
        )
        if result.is_vetoed:
            print(f"否决: {result.reason}")
    """

    def check_gap(
        self,
        prev_close: float,
        current_open: float,
        gann_point_price: float,
    ) -> GapResult:
        """检查跳空

        Args:
            prev_close: 前一日收盘价
            current_open: 当前开盘价
            gann_point_price: 1个江恩点对应的价格

        Returns:
            GapResult: 检测结果
        """
        if gann_point_price <= 0:
            return GapResult(
                is_vetoed=False,
                gap_size=0,
                gap_ratio=0,
                threshold=0,
                reason="江恩点价格无效",
            )

        gap_size = abs(current_open - prev_close)
        gap_ratio = gap_size / gann_point_price
        threshold = RISK_CONSTANTS.GAP_THRESHOLD_POINTS * gann_point_price

        is_vetoed = gap_size > threshold

        reason = None
        if is_vetoed:
            reason = (
                f"跳空{gap_size:.2f}超过1个江恩点({gann_point_price:.2f})"
            )
            logger.warning(f"跳空否决: {reason}")

        return GapResult(
            is_vetoed=is_vetoed,
            gap_size=gap_size,
            gap_ratio=gap_ratio,
            threshold=threshold,
            reason=reason,
        )

    def check_gap_simple(
        self,
        prev_close: float,
        current_open: float,
        tick_size: float,
    ) -> GapResult:
        """简化版跳空检测（使用Tick Size推算江恩点）

        Args:
            prev_close: 前一日收盘价
            current_open: 当前开盘价
            tick_size: Tick Size

        Returns:
            GapResult: 检测结果
        """
        # 简化：1个江恩点 ≈ 10个Tick
        gann_point_price = tick_size * 10
        return self.check_gap(prev_close, current_open, gann_point_price)
