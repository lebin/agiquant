#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
备选池动态轮动

白皮书第七章7.4节：
- 备选池按盈亏比得分(40)+形态得分(30)+止损容忍度(30)打分
- 主攻计划触及止损后，资金释放，立即从备选池递补最高分者
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional
from src.core.utils.logger import logger


@dataclass
class ReserveCandidate:
    """备选池候选"""
    symbol: str
    profit_ratio_score: float = 0.0  # 盈亏比得分(0-40)
    pattern_score: float = 0.0       # 形态得分(0-30)
    stop_tolerance_score: float = 0.0  # 止损容忍度得分(0-30)
    total_score: float = 0.0
    signal_type: str = ""
    strategy_id: str = ""

    def calculate_total(self):
        self.total_score = self.profit_ratio_score + self.pattern_score + self.stop_tolerance_score
        return self.total_score


class ReservePoolManager:
    """备选池管理器"""

    MAX_POOL_SIZE = 20

    def __init__(self):
        self._candidates: Dict[str, ReserveCandidate] = {}

    def add_candidate(self, symbol: str, profit_ratio: float,
                      pattern_confidence: float, stop_distance_ratio: float,
                      signal_type: str = "", strategy_id: str = "") -> ReserveCandidate:
        """添加候选到备选池"""
        # 盈亏比得分(0-40)：ratio>=3得40分，ratio>=2得30分，ratio>=1.5得20分
        if profit_ratio >= 3.0:
            pr_score = 40.0
        elif profit_ratio >= 2.0:
            pr_score = 30.0
        elif profit_ratio >= 1.5:
            pr_score = 20.0
        else:
            pr_score = 0.0

        # 形态得分(0-30)：confidence直接映射
        pattern_score = pattern_confidence * 30.0

        # 止损容忍度得分(0-30)：stop_distance_ratio越小得分越高
        # ratio < 0.5 → 30分，ratio < 1.0 → 20分，ratio < 2.0 → 10分
        if stop_distance_ratio < 0.5:
            stop_score = 30.0
        elif stop_distance_ratio < 1.0:
            stop_score = 20.0
        elif stop_distance_ratio < 2.0:
            stop_score = 10.0
        else:
            stop_score = 0.0

        candidate = ReserveCandidate(
            symbol=symbol,
            profit_ratio_score=pr_score,
            pattern_score=pattern_score,
            stop_tolerance_score=stop_score,
            signal_type=signal_type,
            strategy_id=strategy_id,
        )
        candidate.calculate_total()

        self._candidates[symbol] = candidate
        logger.debug(f"备选池添加: {symbol}, 总分={candidate.total_score:.1f}")
        return candidate

    def remove_candidate(self, symbol: str):
        """从备选池移除"""
        self._candidates.pop(symbol, None)

    def get_top_candidates(self, n: int = 5) -> List[ReserveCandidate]:
        """获取得分最高的N个候选"""
        sorted_candidates = sorted(
            self._candidates.values(),
            key=lambda c: c.total_score,
            reverse=True
        )
        return sorted_candidates[:n]

    def get_best_candidate(self) -> Optional[ReserveCandidate]:
        """获取最佳候选"""
        candidates = self.get_top_candidates(1)
        return candidates[0] if candidates else None

    def pop_best(self) -> Optional[ReserveCandidate]:
        """取出最佳候选（用于递补）"""
        best = self.get_best_candidate()
        if best:
            self.remove_candidate(best.symbol)
        return best

    def get_pool_size(self) -> int:
        return len(self._candidates)

    def clear(self):
        self._candidates.clear()
