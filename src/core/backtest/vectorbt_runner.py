#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/backtest/vectorbt_runner.py

import pandas as pd
import numpy as np
from typing import Dict, Optional, Callable
import vectorbt as vbt
from src.config.fee_calculator import FeeCalculator
from src.core.utils.logger import logger


class VectorBTRunner:
    """VectorBT 回测执行器"""

    def __init__(self):
        self.fee_calculator = FeeCalculator()

    def run_backtest(self, df: pd.DataFrame, symbol: str,
                     strategy_func: Callable, params: Optional[Dict] = None) -> Dict:
        """执行回测"""
        if df.empty:
            logger.warning(f"回测数据为空: {symbol}")
            return {}

        # 1. 生成信号
        signals = strategy_func(df, params or {})

        # 2. 获取手续费配置
        config = self.fee_calculator.futures_manager.get_config_for_backtest(symbol)
        fee_rate = config['commission']['value']
        if config['commission']['type'] == 'percentage':
            fee_rate = config['commission']['value'] * config['contract_multiplier']

        # 3. 执行回测
        try:
            pf = vbt.Portfolio.from_signals(
                df['close'],
                entries=signals.get('buy', pd.Series(0, index=df.index)),
                exits=signals.get('sell', pd.Series(0, index=df.index)),
                short_entries=signals.get('short', pd.Series(0, index=df.index)),
                short_exits=signals.get('cover', pd.Series(0, index=df.index)),
                direction='both',
                size=1,
                init_cash=100000.0,
                fee=fee_rate,
                slippage=1,
                freq=df.index
            )

            stats = pf.stats()
            return {
                'symbol': symbol,
                'total_return': stats.get('Total Return [%]', 0),
                'sharpe_ratio': stats.get('Sharpe Ratio', 0),
                'max_drawdown': stats.get('Max Drawdown [%]', 0),
                'win_rate': stats.get('Win Rate [%]', 0),
                'total_trades': stats.get('Total Trades', 0),
                'profit_factor': stats.get('Profit Factor', 0),
                'equity_curve': pf.cash().to_dict(),
                'returns': pf.returns().to_dict()
            }
        except Exception as e:
            logger.error(f"VectorBT 回测失败: {e}")
            return {'symbol': symbol, 'error': str(e)}