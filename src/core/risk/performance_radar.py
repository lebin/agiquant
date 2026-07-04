#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
绩效统计与雷达图

白皮书第八章8.3节：
五维雷达图：胜率(30%) + 盈亏比(20%) + 最大回撤(20%) + 操作频率(15%) + 提现比例(15%)
总得分 < 60 强制休眠该计划
"""

from dataclasses import dataclass
from typing import List, Optional


@dataclass
class PerformanceRadar:
    """绩效雷达图数据"""
    win_rate_score: float = 0.0       # 胜率得分(0-30)
    profit_ratio_score: float = 0.0   # 盈亏比得分(0-20)
    drawdown_score: float = 0.0       # 最大回撤得分(0-20)
    frequency_score: float = 0.0      # 操作频率得分(0-15)
    withdrawal_score: float = 0.0     # 提现比例得分(0-15)
    total_score: float = 0.0
    should_suspend: bool = False      # 总得分<60强制休眠


class PerformanceAnalyzer:
    """绩效分析器"""

    def calculate_radar(
        self,
        win_rate: float,
        avg_profit_ratio: float,
        max_drawdown: float,
        trade_frequency: int,
        monthly_trades: int,
        withdrawal_ratio: float,
    ) -> PerformanceRadar:
        """计算绩效雷达图"""
        # 胜率得分(0-30)：>60%得30分，>50%得20分，>40%得10分
        if win_rate > 0.6:
            wr_score = 30.0
        elif win_rate > 0.5:
            wr_score = 20.0
        elif win_rate > 0.4:
            wr_score = 10.0
        else:
            wr_score = 0.0

        # 盈亏比得分(0-20)：>2.5得20分，>2.0得15分，>1.5得10分
        if avg_profit_ratio > 2.5:
            pr_score = 20.0
        elif avg_profit_ratio > 2.0:
            pr_score = 15.0
        elif avg_profit_ratio > 1.5:
            pr_score = 10.0
        else:
            pr_score = 0.0

        # 最大回撤得分(0-20)：<10%得20分，<15%得15分，<20%得10分
        if max_drawdown < 0.10:
            dd_score = 20.0
        elif max_drawdown < 0.15:
            dd_score = 15.0
        elif max_drawdown < 0.20:
            dd_score = 10.0
        else:
            dd_score = 0.0

        # 操作频率得分(0-15)：<5次/月得15分，<10次得10分，<15次得5分
        if monthly_trades < 5:
            freq_score = 15.0
        elif monthly_trades < 10:
            freq_score = 10.0
        elif monthly_trades < 15:
            freq_score = 5.0
        else:
            freq_score = 0.0

        # 提现比例得分(0-15)：>40%得15分，>20%得10分，>10%得5分
        if withdrawal_ratio > 0.4:
            wd_score = 15.0
        elif withdrawal_ratio > 0.2:
            wd_score = 10.0
        elif withdrawal_ratio > 0.1:
            wd_score = 5.0
        else:
            wd_score = 0.0

        total = wr_score + pr_score + dd_score + freq_score + wd_score

        return PerformanceRadar(
            win_rate_score=wr_score,
            profit_ratio_score=pr_score,
            drawdown_score=dd_score,
            frequency_score=freq_score,
            withdrawal_score=wd_score,
            total_score=total,
            should_suspend=total < 60,
        )
