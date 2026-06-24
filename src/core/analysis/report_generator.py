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
4. 专业级报告（含高级风险指标）

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用 pandas 进行数据分析
- 使用全局 db_manager 单例
"""

import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, Optional
from src.core.storage import db_manager
from src.core.analysis.risk_metrics import RiskMetricsCalculator
from src.core.utils.logger import logger


class ReportGenerator:
    """策略报告生成器"""

    def __init__(self):
        """初始化报告生成器"""
        self.db = db_manager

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
            equity_df = pd.DataFrame(equity)
            equity_df['total_equity'] = equity_df['total_equity'].astype(float)
            running_max = equity_df['total_equity'].expanding().max()
            drawdown = (equity_df['total_equity'] - running_max) / running_max * 100
            max_drawdown = drawdown.min()

            returns = equity_df['total_equity'].pct_change().dropna()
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

    def generate_professional_report(self, strategy_id: str, start_date: str,
                                     end_date: str, benchmark: str = 'CSI300') -> Dict:
        """生成专业级绩效报告"""
        trades = self.db.get_trades(start_date=start_date, end_date=end_date, limit=1000)
        equity = self.db.get_daily_equity(days=365)

        if not equity:
            return {'error': '没有权益数据'}

        equity_df = pd.DataFrame(equity)
        equity_df['total_equity'] = equity_df['total_equity'].astype(float)
        returns = equity_df['total_equity'].pct_change().dropna()

        if len(returns) < 2:
            return {'error': '数据不足'}

        total_return = (equity_df['total_equity'].iloc[-1] / equity_df['total_equity'].iloc[0] - 1)
        annual_return = returns.mean() * 252
        volatility = returns.std() * np.sqrt(252)

        running_max = equity_df['total_equity'].expanding().max()
        drawdown = (equity_df['total_equity'] - running_max) / running_max
        max_drawdown = drawdown.min()

        metrics = {
            'total_return': float(total_return * 100),
            'annual_return': float(annual_return * 100),
            'volatility': float(volatility * 100),
            'max_drawdown': float(max_drawdown * 100),
            'sharpe_ratio': float((annual_return / volatility) if volatility > 0 else 0),
            'sortino_ratio': float(RiskMetricsCalculator.calculate_sortino_ratio(returns)),
            'calmar_ratio': float(RiskMetricsCalculator.calculate_calmar_ratio(returns, abs(max_drawdown))),
            'var_95': float(RiskMetricsCalculator.calculate_var(returns, 0.95)),
            'cvar_95': float(RiskMetricsCalculator.calculate_cvar(returns, 0.95)),
            'total_trades': len(trades) if trades else 0,
            'win_rate': float((pd.DataFrame(trades)['pnl'] > 0).mean() * 100) if trades else 0,
        }

        if trades:
            trade_df = pd.DataFrame(trades)
            metrics['profit_factor'] = float(
                trade_df[trade_df['pnl'] > 0]['pnl'].sum() / abs(trade_df[trade_df['pnl'] < 0]['pnl'].sum())
                if abs(trade_df[trade_df['pnl'] < 0]['pnl'].sum()) > 0 else 0
            )

        return {
            'strategy_id': strategy_id,
            'start_date': start_date,
            'end_date': end_date,
            'benchmark': benchmark,
            'metrics': metrics,
            'equity_curve': equity_df[['date', 'total_equity']].to_dict('records') if not equity_df.empty else []
        }