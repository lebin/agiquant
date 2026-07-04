#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/risk/risk_constants.py

"""
V9.5 风控常量定义

基于《自进化分仓风控交易系统》白皮书V9.5。

核心常量：
- N值比例: 10% (基础) / 5% (缩减)
- 江恩点换算: 3个江恩点 = 1个N值
- 熔断阈值: 账号级15% / 计划级20%
- 提现比例: 50%净利润
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class RiskConstants:
    """V9.5 风控常量"""

    # ==================== N值常量 ====================
    N_VALUE_BASE_RATIO: float = 0.10          # 基础N值比例（计划总权益的10%）
    N_VALUE_REDUCTION_RATIO: float = 0.05     # 缩减后N值比例（连续亏损后）
    N_VALUE_CONSECUTIVE_LOSS_THRESHOLD: int = 2  # 连续亏损缩减阈值

    # ==================== 江恩点常量 ====================
    GANN_POINTS_PER_N_VALUE: int = 3          # 3个江恩点 = 1个N值
    PYRAMID_DISTANCE_POINTS: int = 5          # 金字塔加仓间距（5个江恩点）
    GAP_THRESHOLD_POINTS: int = 1             # 跳空否决阈值（1个江恩点）

    # ==================== 熔断常量 ====================
    CIRCUIT_BREAKER_WARNING: float = 0.05     # 日回撤5% - 预警
    CIRCUIT_BREAKER_L1: float = 0.08          # 日回撤8% - 暂停新开仓
    CIRCUIT_BREAKER_L2: float = 0.15          # 账号级15% - 全平所有仓位
    CIRCUIT_BREAKER_L3: float = 0.20          # 计划级20% - 永久终止

    # ==================== 金字塔加仓常量 ====================
    PYRAMID_REDUCE_AFTER_LEVEL: int = 4       # 第4次后开始减半
    PYRAMID_REDUCE_RATIO: float = 0.5         # 每次减半比例

    # ==================== 三重闸门常量 ====================
    REENTRY_COOLDOWN_BARS: int = 3            # 止损后冷却期（K线数）
    REENTRY_MAX_CONSECUTIVE_STOPS: int = 3    # 连续止损上限
    REENTRY_MIN_EQUITY_RATIO: float = 0.80    # 最低权益比例

    # ==================== 提现常量 ====================
    WITHDRAWAL_MONTHLY_RATIO: float = 0.50    # 月度提现50%净利润

    # ==================== 仓位常量 ====================
    POSITION_SCALE: int = 6                   # 仓位精度（6位小数）
    MAX_RISK_PER_TRADE: float = 0.10          # 单笔最大风险（10%，与N值一致）

    # ==================== 账户等级常量 ====================
    TIER_L1_MAX_POSITIONS: int = 5            # L1最大持仓数
    TIER_L1_MAX_DAILY_TRADES: int = 20        # L1最大日交易数

    TIER_L2_MAX_CAPITAL: float = 500_000      # L2权益上限
    TIER_L2_MAX_POSITIONS: int = 10           # L2最大持仓数
    TIER_L2_MAX_DAILY_TRADES: int = 15        # L2最大日交易数
    TIER_L2_ADVANCE_RETURN: float = 0.30      # L2进阶条件：累计收益≥30%
    TIER_L2_ADVANCE_MAX_DD: float = 0.15      # L2进阶条件：最大回撤≤15%

    TIER_L3_MAX_POSITIONS: int = 20           # L3最大持仓数
    TIER_L3_MAX_DAILY_TRADES: int = 10        # L3最大日交易数
    TIER_L3_ADVANCE_RETURN: float = 0.20      # L3进阶条件：累计收益≥20%
    TIER_L3_ADVANCE_MAX_DD: float = 0.10      # L3进阶条件：最大回撤≤10%
    TIER_L3_ADVANCE_CONSECUTIVE_MONTHS: int = 3  # L3进阶条件：连续盈利月数


# 全局常量实例
RISK_CONSTANTS = RiskConstants()
