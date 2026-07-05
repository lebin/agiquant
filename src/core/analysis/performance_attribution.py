#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/analysis/performance_attribution.py

"""
绩效归因分析

功能：
1. 按品种归因
2. 按信号类型归因
3. 按多空方向归因
4. 完整归因报告

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用 pandas 进行数据分析
- 使用全局 db_manager 单例
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from src.core.storage import db_manager
from src.core.utils.logger import logger


class PerformanceAttribution:
    """绩效归因分析器"""

    def __init__(self):
        """初始化绩效归因分析器"""
        self.db = db_manager
        self.trades_df = None
        self.equity_df = None

    def load_data(self, start_date: str = None, end_date: str = None):
        """
        加载数据

        Args:
            start_date: 开始日期
            end_date: 结束日期
        """
        try:
            trades = self.db.get_trades(start_date=start_date, end_date=end_date)
            if trades and len(trades) > 0:
                self.trades_df = pd.DataFrame(trades)
                if 'timestamp' in self.trades_df.columns:
                    self.trades_df['timestamp'] = pd.to_datetime(self.trades_df['timestamp'])
                    self.trades_df.set_index('timestamp', inplace=True)
        except Exception as e:
            logger.debug(f"加载交易数据失败: {e}")
            self.trades_df = pd.DataFrame()

        try:
            equity = self.db.get_daily_equity(days=365)
            if equity and len(equity) > 0:
                self.equity_df = pd.DataFrame(equity)
                if 'date' in self.equity_df.columns:
                    self.equity_df['date'] = pd.to_datetime(self.equity_df['date'])
                    self.equity_df.set_index('date', inplace=True)
        except Exception as e:
            logger.debug(f"加载权益数据失败: {e}")
            self.equity_df = pd.DataFrame()

    def by_symbol(self) -> pd.DataFrame:
        """按品种归因"""
        if self.trades_df is None or self.trades_df.empty:
            return pd.DataFrame()

        result = self.trades_df.groupby('symbol').agg({
            'pnl': 'sum',
            'quantity': 'sum',
            'commission': 'sum',
            'timestamp': 'count'
        }).rename(columns={'timestamp': 'trade_count'})

        result['avg_pnl_per_trade'] = result['pnl'] / result['trade_count']
        result['win_rate'] = self._calc_win_rate_by_symbol()

        return result.sort_values('pnl', ascending=False)

    def by_signal_type(self) -> pd.DataFrame:
        """按信号类型归因"""
        if self.trades_df is None or self.trades_df.empty:
            return pd.DataFrame()

        if 'signal_type' not in self.trades_df.columns:
            self.trades_df['signal_type'] = 'unknown'

        result = self.trades_df.groupby('signal_type').agg({
            'pnl': 'sum',
            'timestamp': 'count'
        }).rename(columns={'timestamp': 'trade_count'})

        result['avg_pnl_per_trade'] = result['pnl'] / result['trade_count']
        return result.sort_values('pnl', ascending=False)

    def by_direction(self) -> pd.DataFrame:
        """按多空方向归因"""
        if self.trades_df is None or self.trades_df.empty:
            return pd.DataFrame()

        if 'side' not in self.trades_df.columns:
            self.trades_df['side'] = 'unknown'

        result = self.trades_df.groupby('side').agg({
            'pnl': 'sum',
            'timestamp': 'count'
        }).rename(columns={'timestamp': 'trade_count'})

        result['avg_pnl_per_trade'] = result['pnl'] / result['trade_count']
        return result

    def _calc_win_rate_by_symbol(self) -> pd.Series:
        """计算各品种胜率"""
        if self.trades_df is None or self.trades_df.empty:
            return pd.Series()

        win_trades = self.trades_df[self.trades_df['pnl'] > 0].groupby('symbol').size()
        total_trades = self.trades_df.groupby('symbol').size()
        return (win_trades / total_trades).fillna(0)

    def full_report(self) -> Dict:
        """生成完整归因报告"""
        return {
            'by_symbol': self.by_symbol().to_dict('records'),
            'by_signal_type': self.by_signal_type().to_dict('records'),
            'by_direction': self.by_direction().to_dict('records')
        }