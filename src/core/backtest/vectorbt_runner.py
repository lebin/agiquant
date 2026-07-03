#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/backtest/vectorbt_runner.py

"""
VectorBT 回测执行器

功能：
1. 基于 VectorBT 的向量化回测
2. 支持大规模参数扫描
3. 自动计算回测指标

依赖：
    vectorbt>=0.25.0
    scikit-learn>=1.5.0

设计原则：
- 使用向量化操作，回测速度快
- 支持自定义策略函数
"""

import pandas as pd
import numpy as np
from typing import Dict, Optional, Callable, Any
import vectorbt as vbt
from src.config.fee_calculator import FeeCalculator
from src.core.utils.logger import logger


def _to_native(val: Any) -> Any:
    """将 numpy 标量转为 Python 原生类型（兼容 JSON 序列化）"""
    if isinstance(val, (np.integer,)):
        return int(val)
    if isinstance(val, (np.floating,)):
        return float(val)
    if isinstance(val, np.bool_):
        return bool(val)
    if isinstance(val, np.ndarray):
        return val.tolist()
    return val


class VectorBTRunner:
    """VectorBT 回测执行器"""

    def __init__(self):
        """初始化 VectorBT 回测执行器"""
        self.fee_calculator = FeeCalculator()

    def run_backtest(self, df: pd.DataFrame, symbol: str,
                     strategy_func: Callable, params: Optional[Dict] = None) -> Dict:
        """
        执行回测

        Args:
            df: K线数据
            symbol: 品种代码
            strategy_func: 策略函数，接收 df 和 params，返回信号字典
            params: 策略参数

        Returns:
            回测结果字典
        """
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
            # 推断freq字符串（VectorBT需要标准freq字符串）
            freq_str = '1d'
            if df.index is not None and len(df.index) > 1:
                try:
                    inferred = pd.infer_freq(df.index)
                    if inferred:
                        # 将 'B' (business day) 等映射为标准格式
                        freq_map = {'B': '1d', 'D': '1d', 'W': '1W', 'M': '1M', 'H': '1h', 'T': '1min', 'S': '1s'}
                        freq_str = freq_map.get(inferred, inferred)
                except Exception:
                    freq_str = '1d'

            # 判断是否需要做空
            has_short = (signals.get('short', pd.Series(False, index=df.index)).any() if 'short' in signals else False) or \
                        (signals.get('cover', pd.Series(False, index=df.index)).any() if 'cover' in signals else False)

            pf = vbt.Portfolio.from_signals(
                df['close'],
                entries=signals.get('buy', pd.Series(False, index=df.index)),
                exits=signals.get('sell', pd.Series(False, index=df.index)),
                short_entries=signals.get('short', pd.Series(False, index=df.index)) if has_short else False,
                short_exits=signals.get('cover', pd.Series(False, index=df.index)) if has_short else False,
                direction='both' if has_short else 'longonly',
                size=1,
                init_cash=100000.0,
                fees=fee_rate,
                slippage=0.001,
                freq=freq_str
            )

            stats = pf.stats()

            # 提取逐笔交易记录
            trades_list = []
            try:
                trades_df = pf.trades.records_readable
                if trades_df is not None and not trades_df.empty:
                    for _, t in trades_df.iterrows():
                        trades_list.append({
                            'trade_id': str(t.get('Exit Trade Id', t.get('Position Id', ''))),
                            'size': float(t.get('Size', 0)),
                            'entry_idx': str(t.get('Entry Timestamp', t.get('Entry Idx', ''))),
                            'exit_idx': str(t.get('Exit Timestamp', t.get('Exit Idx', ''))),
                            'entry_price': float(t.get('Avg Entry Price', 0)) if pd.notna(t.get('Avg Entry Price', 0)) else 0,
                            'exit_price': float(t.get('Avg Exit Price', 0)) if pd.notna(t.get('Avg Exit Price', 0)) else 0,
                            'pnl': float(t.get('PnL', 0)) if pd.notna(t.get('PnL', 0)) else 0,
                            'return_pct': float(t.get('Return', 0)) if pd.notna(t.get('Return', 0)) else 0,
                            'direction': str(t.get('Direction', 'long')),
                            'status': str(t.get('Status', 'closed')),
                            'entry_date': str(t.get('Entry Timestamp', '')) if pd.notna(t.get('Entry Timestamp', '')) else '',
                            'exit_date': str(t.get('Exit Timestamp', '')) if pd.notna(t.get('Exit Timestamp', '')) else '',
                            'duration': '',
                        })
                        # 计算持仓时长
                        try:
                            entry_dt = pd.Timestamp(t.get('Entry Timestamp', ''))
                            exit_dt = pd.Timestamp(t.get('Exit Timestamp', ''))
                            dur = exit_dt - entry_dt
                            trades_list[-1]['duration'] = str(dur)
                        except Exception:
                            pass
            except Exception as trade_err:
                logger.debug(f"提取交易记录失败（非致命）: {trade_err}")

            # 提取权益曲线（用于前端图表展示）
            equity_curve = {}
            try:
                cash_series = pf.cash()
                if cash_series is not None and not cash_series.empty:
                    equity_curve = {str(k): float(v) for k, v in cash_series.items()}
            except Exception:
                pass

            # 提取日收益率序列
            returns_curve = {}
            try:
                returns_series = pf.returns()
                if returns_series is not None and not returns_series.empty:
                    returns_curve = {str(k): float(v) for k, v in returns_series.items()}
            except Exception:
                pass

            return {
                'symbol': symbol,
                'total_return': _to_native(stats.get('Total Return [%]', 0)),
                'sharpe_ratio': _to_native(stats.get('Sharpe Ratio', 0)),
                'max_drawdown': _to_native(stats.get('Max Drawdown [%]', 0)),
                'win_rate': _to_native(stats.get('Win Rate [%]', 0)),
                'total_trades': _to_native(stats.get('Total Trades', 0)),
                'profit_factor': _to_native(stats.get('Profit Factor', 0)),
                'trades': trades_list,
                'equity_curve': equity_curve,
                'returns': returns_curve
            }

        except Exception as e:
            logger.error(f"VectorBT 回测失败: {e}")
            return {'symbol': symbol, 'error': str(e)}