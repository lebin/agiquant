#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/utils/helpers.py

import json
import pandas as pd
from datetime import datetime
from typing import Any


def to_json_serializable(obj: Any) -> Any:
    """转换为 JSON 可序列化对象"""
    if isinstance(obj, datetime):
        return obj.isoformat()
    if isinstance(obj, pd.Timestamp):
        return obj.strftime('%Y-%m-%d %H:%M:%S')
    if isinstance(obj, pd.DataFrame):
        return obj.to_dict('records')
    if isinstance(obj, pd.Series):
        return obj.to_dict()
    if hasattr(obj, 'dict'):
        return obj.dict()
    return obj


def safe_divide(a: float, b: float, default: float = 0) -> float:
    """安全除法"""
    if b == 0:
        return default
    return a / b


def calculate_drawdown(equity_series: pd.Series) -> float:
    """计算最大回撤"""
    if equity_series.empty:
        return 0
    running_max = equity_series.expanding().max()
    drawdown = (equity_series - running_max) / running_max
    return float(drawdown.min())


def calculate_sharpe_ratio(returns: pd.Series, risk_free_rate: float = 0.02) -> float:
    """计算夏普比率"""
    if returns.empty or returns.std() == 0:
        return 0
    excess_returns = returns.mean() - risk_free_rate / 252
    return float(excess_returns / returns.std() * (252 ** 0.5))