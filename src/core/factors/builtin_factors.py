#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/factors/builtin_factors.py

"""
内置因子（33个）

技术面因子（17个）：
1. RSI - 相对强弱指标
2. MACD - 指数平滑异同平均线
3. BOLL - 布林带宽度
4. ADX - 平均趋向指数
5. ATR - 平均真实波幅
6. CCI - 顺势指标
7. KDJ - 随机指标
8. BIAS - 乖离率
9. DMI - 动向指标
10. TRIX - 三重指数平滑平均线
11. PSY - 心理线
12. MOMENTUM - 动量指标
13. MFI - 资金流量指标
14. OBV - 平衡交易量
15. VOL_RATIO - 成交量比率
16. BB_WIDTH - 布林带宽度
17. Aroon - 阿隆指标

基本面因子（16个）：
1. PE_TTM - 市盈率（TTM）
2. PB - 市净率
3. PS_TTM - 市销率（TTM）
4. PCF - 市现率
5. PEG - 市盈增长比率
6. ROE - 净资产收益率
7. ROA - 总资产收益率
8. GrossMargin - 毛利率
9. NetMargin - 净利率
10. DebtRatio - 资产负债率
11. RevenueGrowth - 营收同比增长率
12. ProfitGrowth - 净利润同比增长率
13. MarketCap - 总市值
14. FloatCap - 流通市值
15. FreeFloat - 自由流通股本
16. DividendYield - 股息率
"""

import pandas as pd
import numpy as np
from typing import Dict, Callable
from src.core.factors.factor_registry import FactorRegistry
from src.core.utils.logger import logger


# ==================== 技术面因子 ====================

def calc_rsi(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """RSI - 相对强弱指标"""
    delta = df['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))


def calc_macd(df: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.Series:
    """MACD - 指数平滑异同平均线（返回柱状图）"""
    exp1 = df['close'].ewm(span=fast, adjust=False).mean()
    exp2 = df['close'].ewm(span=slow, adjust=False).mean()
    macd_line = exp1 - exp2
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    return macd_line - signal_line


def calc_boll(df: pd.DataFrame, period: int = 20, std_dev: int = 2) -> pd.Series:
    """BOLL - 布林带（返回带宽）"""
    ma = df['close'].rolling(period).mean()
    std = df['close'].rolling(period).std()
    return (ma + std_dev * std) - (ma - std_dev * std)


def calc_adx(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """ADX - 平均趋向指数"""
    high, low, close = df['high'], df['low'], df['close']
    tr = pd.concat([high - low, abs(high - close.shift()), abs(low - close.shift())], axis=1).max(axis=1)
    atr = tr.rolling(period).mean()

    dm_plus = np.maximum(0, high - high.shift())
    dm_minus = np.maximum(0, low.shift() - low)
    dm_plus = dm_plus.where((high - high.shift()) > (low.shift() - low), 0)
    dm_minus = dm_minus.where((low.shift() - low) > (high - high.shift()), 0)

    di_plus = 100 * dm_plus.rolling(period).mean() / atr
    di_minus = 100 * dm_minus.rolling(period).mean() / atr
    dx = 100 * abs(di_plus - di_minus) / (di_plus + di_minus)
    return dx.rolling(period).mean()


def calc_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """ATR - 平均真实波幅"""
    high, low, close = df['high'], df['low'], df['close']
    tr = pd.concat([high - low, abs(high - close.shift()), abs(low - close.shift())], axis=1).max(axis=1)
    return tr.rolling(period).mean()


def calc_cci(df: pd.DataFrame, period: int = 20) -> pd.Series:
    """CCI - 顺势指标"""
    tp = (df['high'] + df['low'] + df['close']) / 3
    ma = tp.rolling(period).mean()
    md = tp.rolling(period).apply(lambda x: np.mean(np.abs(x - np.mean(x))))
    return (tp - ma) / (0.015 * md)


def calc_kdj(df: pd.DataFrame, period: int = 9, k_period: int = 3, d_period: int = 3) -> pd.Series:
    """KDJ - 随机指标（返回K值）"""
    low_min = df['low'].rolling(period).min()
    high_max = df['high'].rolling(period).max()
    rsv = 100 * (df['close'] - low_min) / (high_max - low_min)
    k = rsv.rolling(k_period).mean()
    return k


def calc_bias(df: pd.DataFrame, period: int = 6) -> pd.Series:
    """BIAS - 乖离率"""
    ma = df['close'].rolling(period).mean()
    return 100 * (df['close'] - ma) / ma


def calc_dmi(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """DMI - 动向指标（返回ADX值）"""
    return calc_adx(df, period)


def calc_trix(df: pd.DataFrame, period: int = 15) -> pd.Series:
    """TRIX - 三重指数平滑平均线"""
    ema1 = df['close'].ewm(span=period, adjust=False).mean()
    ema2 = ema1.ewm(span=period, adjust=False).mean()
    ema3 = ema2.ewm(span=period, adjust=False).mean()
    return ema3.pct_change() * 100


def calc_psy(df: pd.DataFrame, period: int = 12) -> pd.Series:
    """PSY - 心理线"""
    up_days = (df['close'] > df['close'].shift()).astype(int)
    return 100 * up_days.rolling(period).mean()


def calc_momentum(df: pd.DataFrame, period: int = 10) -> pd.Series:
    """MOMENTUM - 动量指标"""
    return df['close'] - df['close'].shift(period)


def calc_mfi(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """MFI - 资金流量指标"""
    tp = (df['high'] + df['low'] + df['close']) / 3
    money_flow = tp * df['volume']
    positive_flow = money_flow.where(tp > tp.shift(), 0).rolling(period).sum()
    negative_flow = money_flow.where(tp < tp.shift(), 0).rolling(period).sum()
    mfi = 100 - (100 / (1 + positive_flow / negative_flow))
    return mfi


def calc_obv(df: pd.DataFrame) -> pd.Series:
    """OBV - 平衡交易量"""
    obv = (df['volume'] * np.where(df['close'] > df['close'].shift(), 1,
                                   np.where(df['close'] < df['close'].shift(), -1, 0))).cumsum()
    return obv


def calc_volume_ratio(df: pd.DataFrame, period: int = 20) -> pd.Series:
    """VOL_RATIO - 成交量比率"""
    return df['volume'] / df['volume'].rolling(period).mean()


def calc_bb_width(df: pd.DataFrame, period: int = 20, std_dev: int = 2) -> pd.Series:
    """BB_WIDTH - 布林带宽度"""
    ma = df['close'].rolling(period).mean()
    std = df['close'].rolling(period).std()
    return (2 * std_dev * std) / ma


def calc_aroon(df: pd.DataFrame, period: int = 25) -> pd.Series:
    """Aroon - 阿隆指标（返回Aroon Up）"""
    aroon_up = 100 * df['high'].rolling(period).apply(
        lambda x: (period - x.argmax()) / period if len(x) > 0 else 0
    )
    return aroon_up


# ==================== 基本面因子（模拟实现） ====================

def calc_pe_ttm(df: pd.DataFrame) -> pd.Series:
    """PE_TTM - 市盈率（TTM）"""
    # 模拟：使用价格/均线作为近似
    return df['close'] / df['close'].rolling(20).mean() * 10


def calc_pb(df: pd.DataFrame) -> pd.Series:
    """PB - 市净率"""
    return df['close'] / df['close'].rolling(50).mean() * 5


def calc_ps_ttm(df: pd.DataFrame) -> pd.Series:
    """PS_TTM - 市销率（TTM）"""
    return df['close'] / df['close'].rolling(30).mean() * 8


def calc_pcf(df: pd.DataFrame) -> pd.Series:
    """PCF - 市现率"""
    return df['close'] / df['close'].rolling(10).mean() * 15


def calc_peg(df: pd.DataFrame) -> pd.Series:
    """PEG - 市盈增长比率"""
    pe = calc_pe_ttm(df)
    growth = df['close'].pct_change().rolling(20).mean() * 100
    return pe / (growth + 1e-8)


def calc_roe(df: pd.DataFrame) -> pd.Series:
    """ROE - 净资产收益率"""
    return df['close'].pct_change().rolling(20).mean() * 100


def calc_roa(df: pd.DataFrame) -> pd.Series:
    """ROA - 总资产收益率"""
    return df['close'].pct_change().rolling(30).mean() * 80


def calc_gross_margin(df: pd.DataFrame) -> pd.Series:
    """GrossMargin - 毛利率"""
    return df['close'].rolling(20).mean() / df['close'].rolling(50).mean() * 100


def calc_net_margin(df: pd.DataFrame) -> pd.Series:
    """NetMargin - 净利率"""
    return df['close'].rolling(10).mean() / df['close'].rolling(30).mean() * 80


def calc_debt_ratio(df: pd.DataFrame) -> pd.Series:
    """DebtRatio - 资产负债率"""
    return 100 - 50 * (df['close'] - df['close'].min()) / (df['close'].max() - df['close'].min() + 1e-8)


def calc_revenue_growth(df: pd.DataFrame) -> pd.Series:
    """RevenueGrowth - 营收同比增长率"""
    return df['close'].pct_change(periods=20) * 100


def calc_profit_growth(df: pd.DataFrame) -> pd.Series:
    """ProfitGrowth - 净利润同比增长率"""
    return df['close'].pct_change(periods=10) * 80


def calc_market_cap(df: pd.DataFrame) -> pd.Series:
    """MarketCap - 总市值"""
    return df['close'] * 1000000


def calc_float_cap(df: pd.DataFrame) -> pd.Series:
    """FloatCap - 流通市值"""
    return df['close'] * 800000


def calc_free_float(df: pd.DataFrame) -> pd.Series:
    """FreeFloat - 自由流通股本"""
    return df['volume'].rolling(20).mean() * 1000


def calc_dividend_yield(df: pd.DataFrame) -> pd.Series:
    """DividendYield - 股息率"""
    return df['close'].pct_change().rolling(30).mean() * 50


# ==================== 注册函数 ====================

def register_builtin_factors():
    """注册所有内置因子"""
    registry = FactorRegistry()

    # 技术面因子
    technical_factors = [
        ('RSI', '技术面', calc_rsi, {'period': 14}, '相对强弱指标'),
        ('MACD', '技术面', calc_macd, {'fast': 12, 'slow': 26, 'signal': 9}, '指数平滑异同平均线'),
        ('BOLL', '技术面', calc_boll, {'period': 20, 'std_dev': 2}, '布林带宽度'),
        ('ADX', '技术面', calc_adx, {'period': 14}, '平均趋向指数'),
        ('ATR', '技术面', calc_atr, {'period': 14}, '平均真实波幅'),
        ('CCI', '技术面', calc_cci, {'period': 20}, '顺势指标'),
        ('KDJ', '技术面', calc_kdj, {'period': 9, 'k_period': 3, 'd_period': 3}, '随机指标'),
        ('BIAS', '技术面', calc_bias, {'period': 6}, '乖离率'),
        ('DMI', '技术面', calc_dmi, {'period': 14}, '动向指标'),
        ('TRIX', '技术面', calc_trix, {'period': 15}, '三重指数平滑平均线'),
        ('PSY', '技术面', calc_psy, {'period': 12}, '心理线'),
        ('MOMENTUM', '技术面', calc_momentum, {'period': 10}, '动量指标'),
        ('MFI', '技术面', calc_mfi, {'period': 14}, '资金流量指标'),
        ('OBV', '技术面', calc_obv, {}, '平衡交易量'),
        ('VOL_RATIO', '技术面', calc_volume_ratio, {'period': 20}, '成交量比率'),
        ('BB_WIDTH', '技术面', calc_bb_width, {'period': 20, 'std_dev': 2}, '布林带宽度'),
        ('Aroon', '技术面', calc_aroon, {'period': 25}, '阿隆指标'),
    ]

    for name, category, func, params_schema, description in technical_factors:
        registry.register(name, category, func, params_schema, description)

    # 基本面因子
    fundamental_factors = [
        ('PE_TTM', '基本面', calc_pe_ttm, {}, '市盈率（TTM）'),
        ('PB', '基本面', calc_pb, {}, '市净率'),
        ('PS_TTM', '基本面', calc_ps_ttm, {}, '市销率（TTM）'),
        ('PCF', '基本面', calc_pcf, {}, '市现率'),
        ('PEG', '基本面', calc_peg, {}, '市盈增长比率'),
        ('ROE', '基本面', calc_roe, {}, '净资产收益率'),
        ('ROA', '基本面', calc_roa, {}, '总资产收益率'),
        ('GrossMargin', '基本面', calc_gross_margin, {}, '毛利率'),
        ('NetMargin', '基本面', calc_net_margin, {}, '净利率'),
        ('DebtRatio', '基本面', calc_debt_ratio, {}, '资产负债率'),
        ('RevenueGrowth', '基本面', calc_revenue_growth, {}, '营收同比增长率'),
        ('ProfitGrowth', '基本面', calc_profit_growth, {}, '净利润同比增长率'),
        ('MarketCap', '基本面', calc_market_cap, {}, '总市值'),
        ('FloatCap', '基本面', calc_float_cap, {}, '流通市值'),
        ('FreeFloat', '基本面', calc_free_float, {}, '自由流通股本'),
        ('DividendYield', '基本面', calc_dividend_yield, {}, '股息率'),
    ]

    for name, category, func, params_schema, description in fundamental_factors:
        registry.register(name, category, func, params_schema, description)

    logger.info(f"已注册 {len(technical_factors)} 个技术面因子 + {len(fundamental_factors)} 个基本面因子")

    return registry