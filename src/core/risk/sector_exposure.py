#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
板块敞口控制与备选池动态轮动

白皮书第七章7.4节：
- 板块总敞口：强关联板块总亏损上限=母账户总权益的20%
- 龙头分配40%~50%风险额，跟风平均分配剩余风险
- 备选池按盈亏比(40)+形态得分(30)+止损容忍度(30)打分
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from src.core.utils.logger import logger


@dataclass
class SectorExposure:
    """板块敞口"""
    sector: str
    total_risk: float = 0.0
    max_risk: float = 0.0
    positions: List[Dict] = field(default_factory=list)


class SectorExposureManager:
    """板块敞口管理器"""

    SECTOR_RISK_LIMIT = 0.20  # 板块总亏损上限=母账户总权益的20%
    LEADER_RATIO = 0.45  # 龙头分配45%风险额

    def __init__(self, account_equity: float = 0.0):
        self.account_equity = account_equity
        self._sector_exposures: Dict[str, SectorExposure] = {}

    def update_equity(self, equity: float):
        self.account_equity = equity

    def can_open_sector(self, sector: str, risk_amount: float) -> Tuple[bool, str]:
        """检查板块敞口是否超限"""
        max_risk = self.account_equity * self.SECTOR_RISK_LIMIT
        current = self._sector_exposures.get(sector, SectorExposure(sector=sector))
        new_total = current.total_risk + risk_amount

        if new_total > max_risk:
            return False, f"板块{sector}敞口{new_total:.2f}超限{max_risk:.2f}"
        return True, ""

    def record_position(self, sector: str, risk_amount: float, is_leader: bool = False):
        """记录持仓风险"""
        if sector not in self._sector_exposures:
            self._sector_exposures[sector] = SectorExposure(
                sector=sector, max_risk=self.account_equity * self.SECTOR_RISK_LIMIT
            )
        exp = self._sector_exposures[sector]
        exp.total_risk += risk_amount
        exp.positions.append({"risk": risk_amount, "is_leader": is_leader})

    def get_sector_status(self) -> Dict[str, Dict]:
        """获取所有板块敞口状态"""
        result = {}
        for sector, exp in self._sector_exposures.items():
            result[sector] = {
                "total_risk": exp.total_risk,
                "max_risk": exp.max_risk,
                "usage_ratio": exp.total_risk / exp.max_risk if exp.max_risk > 0 else 0,
                "position_count": len(exp.positions),
            }
        return result
