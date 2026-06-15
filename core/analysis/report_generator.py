#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
策略报告生成器
"""

import pandas as pd
from datetime import datetime
from typing import Dict, Optional
from core.storage.database import Database
from core.utils.logger import logger

class ReportGenerator:
    """策略报告生成器"""
    
    def __init__(self, db: Database):
        self.db = db
    
    def generate_report(self, start_date: str, end_date: str, 
                        strategy_id: Optional[str] = None) -> Dict:
        """生成策略报告"""
        # 获取交易数据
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
        
        # 计算各项指标
        total_pnl = df['pnl'].sum()
        trade_count = len(df)
        win_rate = (df['pnl'] > 0).mean() * 100 if trade_count > 0 else 0
        avg_pnl = df['pnl'].mean() if trade_count > 0 else 0
        
        # 获取权益曲线
        equity = self.db.get_daily_equity(days=365)
        if not equity.empty:
            equity['total_equity'] = equity['total_equity'].astype(float)
            running_max = equity['total_equity'].expanding().max()
            drawdown = (equity['total_equity'] - running_max) / running_max * 100
            max_drawdown = drawdown.min()
            
            # 计算夏普比率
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
            'trades': trades[:100]  # 只返回最近100条
        }