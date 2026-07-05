#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/backtest/v95_strategy_loader.py

"""
V9.5策略加载器

功能：
1. 根据策略ID加载V9.5策略实例
2. 支持所有做多7规则、做空4规则、辅助策略
3. 提供策略注册表
"""

from typing import Dict, Type, Optional
from src.strategies.gann_base import GannStrategyBase
from src.core.utils.logger import logger


# 策略注册表
_STRATEGY_REGISTRY: Dict[str, Type[GannStrategyBase]] = {}


def _register_all():
    """注册所有V9.5策略"""
    if _STRATEGY_REGISTRY:
        return

    from src.strategies.gann_long_rules import (
        GannLongRule1Support,
        GannLongRule2TrendConfirm,
        GannLongRule3SafestEntry,
        GannLongRule6Breakout,
        GannLongRule7FiftyPercent,
        GannLongRule8DoubleBottom,
        GannLongRule9ExhaustionGap,
    )
    from src.strategies.gann_short_rules import (
        GannShortRule1Resistance,
        GannShortRule2TrendConfirm,
        GannShortRule6Breakdown,
        GannShortRule10LimitUp,
    )
    from src.strategies.volume_strategy import VolumeConfirmationStrategy
    from src.strategies.market_strength import MarketStrengthStrategy

    rules = [
        # 做多规则
        GannLongRule1Support,
        GannLongRule2TrendConfirm,
        GannLongRule3SafestEntry,
        GannLongRule6Breakout,
        GannLongRule7FiftyPercent,
        GannLongRule8DoubleBottom,
        GannLongRule9ExhaustionGap,
        # 做空规则
        GannShortRule1Resistance,
        GannShortRule2TrendConfirm,
        GannShortRule6Breakdown,
        GannShortRule10LimitUp,
        # 辅助策略
        VolumeConfirmationStrategy,
        MarketStrengthStrategy,
    ]

    for cls in rules:
        _STRATEGY_REGISTRY[cls.STRATEGY_ID] = cls
        # 同时注册短ID（不带s_前缀）
        short_id = cls.STRATEGY_ID.replace("s_v95_", "gann_")
        _STRATEGY_REGISTRY[short_id] = cls


def load_strategy(strategy_id: str, config: dict = None) -> Optional[GannStrategyBase]:
    """根据策略ID加载V9.5策略实例

    Args:
        strategy_id: 策略ID
        config: 策略配置参数

    Returns:
        策略实例，如果ID不匹配则返回None
    """
    _register_all()

    cls = _STRATEGY_REGISTRY.get(strategy_id)
    if cls is None:
        # 尝试模糊匹配
        for sid, c in _STRATEGY_REGISTRY.items():
            if strategy_id in sid or sid in strategy_id:
                cls = c
                break

    if cls is None:
        logger.warning(f"未找到V9.5策略: {strategy_id}")
        return None

    return cls(config)


def list_strategies() -> list:
    """列出所有可用的V9.5策略"""
    _register_all()

    # 去重（短ID和长ID指向同一个类）
    seen = set()
    result = []
    for sid, cls in _STRATEGY_REGISTRY.items():
        if cls not in seen:
            seen.add(cls)
            result.append({
                "id": cls.STRATEGY_ID,
                "name": cls.STRATEGY_NAME,
                "short_id": sid if sid != cls.STRATEGY_ID else cls.STRATEGY_ID.replace("s_v95_", "gann_"),
            })
    return result
