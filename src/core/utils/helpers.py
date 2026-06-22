#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/utils/helpers.py

"""
通用工具函数

功能：
1. JSON 序列化辅助（处理 datetime、DataFrame 等特殊类型）
2. 安全除法（避免除零错误）
3. 最大回撤计算
4. 夏普比率计算

设计原则：
- 不依赖任何第三方数据源 SDK
- 纯函数，无副作用
"""

import json
import pandas as pd
from datetime import datetime
from typing import Any


def to_json_serializable(obj: Any) -> Any:
    """
    转换为 JSON 可序列化对象

    支持类型：
    - datetime -> ISO 格式字符串
    - pd.Timestamp -> ISO 格式字符串
    - pd.DataFrame -> dict records
    - pd.Series -> dict
    - 有 dict() 方法的对象 -> dict

    Args:
        obj: 任意对象

    Returns:
        JSON 可序列化对象
    """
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
    """
    安全除法

    Args:
        a: 被除数
        b: 除数
        default: 当除数为 0 时返回的默认值

    Returns:
        除法结果或默认值
    """
    if b == 0:
        return default
    return a / b


def calculate_drawdown(equity_series: pd.Series) -> float:
    """
    计算最大回撤

    Args:
        equity_series: 权益曲线（pandas Series）

    Returns:
        最大回撤（百分比，负值）
    """
    if equity_series.empty:
        return 0

    running_max = equity_series.expanding().max()
    drawdown = (equity_series - running_max) / running_max
    return float(drawdown.min())


def calculate_sharpe_ratio(returns: pd.Series, risk_free_rate: float = 0.02) -> float:
    """
    计算夏普比率

    Args:
        returns: 日收益率序列
        risk_free_rate: 年化无风险利率（默认 2%）

    Returns:
        夏普比率
    """
    if returns.empty or returns.std() == 0:
        return 0

    # 年化无风险利率转换为日利率
    daily_risk_free = risk_free_rate / 252
    excess_returns = returns.mean() - daily_risk_free

    if returns.std() == 0:
        return 0

    # 年化夏普比率 = (日收益率均值 - 日无风险利率) / 日收益率标准差 * sqrt(252)
    return float(excess_returns / returns.std() * (252 ** 0.5))