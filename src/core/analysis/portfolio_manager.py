#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/analysis/portfolio_manager.py

"""
投资组合管理器

功能：
1. 持仓管理（更新/查询）
2. 盈亏计算（浮动/已实现）
3. 权益曲线生成
4. 每日快照

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用数据库存储历史数据
"""

import pandas as pd
from datetime import datetime
from typing import Dict, List, Optional
from src.core.storage.database import db_manager
from src.core.utils.logger import logger


class PortfolioManager:
    """投资组合管理器"""

    def __init__(self, initial_capital: float = 100000.0):
        """
        初始化投资组合管理器

        Args:
            initial_capital: 初始资金
        """
        self.initial_capital = initial_capital
        self.current_cash = initial_capital
        self.positions: Dict[str, Dict] = {}
        self.db = db_manager
        self._load_positions()

    def _load_positions(self):
        """从数据库加载持仓"""
        latest = self.db.get_latest_positions()
        if latest:
            for pos_data in latest:
                self.positions[pos_data['symbol']] = {
                    'qty': pos_data['qty'],
                    'avg_price': pos_data['avg_price'],
                    'current_price': pos_data['current_price'],
                    'unrealized_pnl': pos_data['unrealized_pnl']
                }

    def update_position(self, symbol: str, qty: float, price: float, side: str = None):
        """
        更新持仓

        Args:
            symbol: 品种代码
            qty: 数量
            price: 价格
            side: 方向（'buy' 或 'sell'）
        """
        if qty == 0:
            if symbol in self.positions:
                pos = self.positions[symbol]
                pnl = (price - pos['avg_price']) * abs(pos['qty'])
                self.current_cash += price * abs(pos['qty'])
                del self.positions[symbol]

                self.db.save_trade({
                    'timestamp': datetime.now().isoformat(),
                    'symbol': symbol,
                    'side': 'sell',
                    'quantity': abs(pos['qty']),
                    'price': price,
                    'pnl': pnl
                })
        else:
            if symbol in self.positions:
                pos = self.positions[symbol]
                total_cost = pos['avg_price'] * pos['qty'] + price * qty
                pos['qty'] += qty
                pos['avg_price'] = total_cost / pos['qty']
            else:
                self.positions[symbol] = {
                    'qty': qty,
                    'avg_price': price,
                    'current_price': price,
                    'unrealized_pnl': 0
                }

            self.current_cash -= price * qty

            self.db.save_trade({
                'timestamp': datetime.now().isoformat(),
                'symbol': symbol,
                'side': 'buy' if qty > 0 else 'sell',
                'quantity': abs(qty),
                'price': price
            })

    def update_market_price(self, symbol: str, current_price: float):
        """更新市场价"""
        if symbol in self.positions:
            pos = self.positions[symbol]
            pos['current_price'] = current_price
            pos['unrealized_pnl'] = (current_price - pos['avg_price']) * pos['qty']

    def get_total_equity(self) -> float:
        """获取总权益"""
        market_value = sum(pos['qty'] * pos['current_price'] for pos in self.positions.values())
        return self.current_cash + market_value

    def get_unrealized_pnl(self) -> float:
        """获取浮动盈亏"""
        return sum(pos['unrealized_pnl'] for pos in self.positions.values())

    def snapshot(self):
        """每日快照"""
        self.db.save_daily_equity({
            'date': datetime.now().strftime('%Y-%m-%d'),
            'total_equity': self.get_total_equity(),
            'cash': self.current_cash,
            'market_value': self.get_total_equity() - self.current_cash,
            'unrealized_pnl': self.get_unrealized_pnl(),
            'realized_pnl': 0,
            'daily_return': 0
        })
        self.db.save_position_snapshot(self.positions)

    def get_equity_curve(self, days: int = 30) -> pd.DataFrame:
        """获取权益曲线"""
        return self.db.get_daily_equity(days)

    def get_summary(self) -> Dict:
        """获取概览"""
        total_equity = self.get_total_equity()
        return {
            'initial_capital': self.initial_capital,
            'total_equity': total_equity,
            'cash': self.current_cash,
            'market_value': total_equity - self.current_cash,
            'unrealized_pnl': self.get_unrealized_pnl(),
            'total_return': (total_equity / self.initial_capital - 1) * 100,
            'positions_count': len(self.positions),
            'positions': self.positions
        }

    def get_positions(self) -> Dict:
        """获取持仓（确保返回标准格式）"""
        result = {}
        for symbol, pos in self.positions.items():
            result[symbol] = {
                'qty': pos.get('qty', 0),
                'avg_price': pos.get('avg_price', 0.0),
                'current_price': pos.get('current_price', 0.0),
                'unrealized_pnl': pos.get('unrealized_pnl', 0.0),
                'direction': pos.get('direction', 'long'),
            }
        return result