#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/analysis/report_generator.py

"""
策略报告生成器

功能：
1. 生成策略报告（日报/周报/月报）
2. 计算关键指标（收益率、夏普比率、最大回撤等）
3. 汇总交易记录

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用 pandas 进行数据分析
"""

import pandas as pd
from datetime import datetime
from typing import Dict, Optional
from src.core.storage.database import Database
from src.core.utils.logger import logger


class ReportGenerator:
    """策略报告生成器"""

    def __init__(self, db: Database):
        """
        初始化报告生成器

        Args:
            db: 数据库管理器
        """
        self.db = db

    def generate_report(self, start_date: str, end_date: str,
                        strategy_id: Optional[str] = None) -> Dict:
        """
        生成策略报告

        Args:
            start_date: 开始日期
            end_date: 结束日期
            strategy_id: 策略ID

        Returns:
            报告字典
        """
        trades = self.db.get_trades(start_date=start_date, end_date=end_date)

        if not trades:
            return {
                'type': '报告',
                'start_date': start_date,
                'end_date': end_date,
                'summary': {
                    'total_return': 0,
                    'sharpe_ratio': 0,
                    'max_drawdown': 0,
                    'trade_count': 0
                }
            }

        df = pd.DataFrame(trades)
        if df.empty:
            return {}

        # 计算基础指标
        total_pnl = df['pnl'].sum()
        trade_count = len(df)
        win_rate = (df['pnl'] > 0).mean() * 100 if trade_count > 0 else 0
        avg_pnl = df['pnl'].mean() if trade_count > 0 else 0

        # 计算风险指标
        equity = self.db.get_daily_equity(days=365)
        if not equity.empty:
            equity['total_equity'] = equity['total_equity'].astype(float)
            running_max = equity['total_equity'].expanding().max()
            drawdown = (equity['total_equity'] - running_max) / running_max * 100
            max_drawdown = drawdown.min()

            returns = equity['total_equity'].pct_change().dropna()
            sharpe_ratio = (returns.mean() / returns.std()) * (252 ** 0.5) if returns.std() > 0 else 0
        else:
            max_drawdown = 0
            sharpe_ratio = 0

        return {
            'type': '策略报告',
            'start_date': start_date,
            'end_date': end_date,
            'summary': {
                'total_return': (total_pnl / 100000 * 100) if trade_count > 0 else 0,
                'sharpe_ratio': float(sharpe_ratio),
                'max_drawdown': float(max_drawdown),
                'trade_count': trade_count,
                'win_rate': float(win_rate),
                'avg_pnl': float(avg_pnl),
                'total_pnl': float(total_pnl)
            },
            'trades': trades[:100]
        }