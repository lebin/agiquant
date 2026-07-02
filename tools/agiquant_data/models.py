#!/usr/bin/env python3
"""
数据模型 - 轻量级 dataclass，不依赖 agiquant 内部模块

包含:
    Kline  - K线数据模型（OHLCV + 量能）
    Quote  - 实时行情模型（继承 Kline，增加盘口等字段）
"""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, Optional

__all__ = ["Kline", "Quote"]

# ==================== 工具函数 ====================

ZERO = Decimal("0")
YB = Decimal("100")


def _dec(val, scale=4) -> Decimal:
    """安全 Decimal 转换"""
    if val is None:
        return ZERO
    if isinstance(val, Decimal):
        return val.quantize(
            Decimal("1") if scale <= 0 else Decimal("0.1") ** scale,
            ROUND_HALF_UP,
        )
    try:
        return Decimal(str(val)).quantize(
            Decimal("1") if scale <= 0 else Decimal("0.1") ** scale,
            ROUND_HALF_UP,
        )
    except Exception:
        return ZERO


def _calc_rate(numerator: Decimal, denominator: Decimal) -> Decimal:
    """计算比率"""
    if denominator == 0:
        return ZERO
    return (numerator / denominator).quantize(Decimal("0.0001"), ROUND_HALF_UP)


# ==================== K线模型 ====================


@dataclass
class Kline:
    """K线数据模型

    通用字段，适用于所有市场（股票/期货/指数/基金）。
    """

    # 标识
    date: Optional[datetime] = None
    symbol: str = ""  # 证券代码（如 "000001", "jm2609"）
    name: str = ""  # 证券名称
    market: str = ""  # 市场: stock/future/index/fund
    exchange: str = ""  # 交易所: SH/SZ/BJ/DCE/SHFE/...

    # OHLCV
    open: Decimal = ZERO
    high: Decimal = ZERO
    low: Decimal = ZERO
    close: Decimal = ZERO
    volume: Decimal = ZERO  # 成交量（手）
    amount: Decimal = ZERO  # 成交金额（万元）

    # 扩展
    pre_close: Decimal = ZERO  # 前收盘
    change_pct: Decimal = ZERO  # 涨跌幅(%)
    turnover_rate: Decimal = ZERO  # 换手率
    open_interest: Decimal = ZERO  # 持仓量（期货专用）

    def to_dict(self) -> Dict:
        """转为普通 dict"""
        return {
            k: (
                float(v)
                if isinstance(v, Decimal)
                else (v.isoformat() if isinstance(v, datetime) else v)
            )
            for k, v in self.__dict__.items()
        }

    @classmethod
    def from_dict(cls, d: Dict) -> "Kline":
        """从 dict 创建"""
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


# ==================== 实时行情模型 ====================


@dataclass
class Quote(Kline):
    """实时行情模型 - 在 Kline 基础上增加盘口等实时字段"""

    # 最新价（区别于 close 收盘价）
    last_price: Decimal = ZERO

    # 盘口
    bid_price: Decimal = ZERO  # 买一价
    bid_volume: Decimal = ZERO  # 买一量
    ask_price: Decimal = ZERO  # 卖一价
    ask_volume: Decimal = ZERO  # 卖一量

    # 日内统计
    amplitude: Decimal = ZERO  # 振幅

    # 股本/市值（股票专用）
    total_shares: Decimal = ZERO  # 总股本
    float_shares: Decimal = ZERO  # 流通股本
    total_market_cap: Decimal = ZERO  # 总市值
    float_market_cap: Decimal = ZERO  # 流通市值
    pe: Decimal = ZERO  # 市盈率
    pb: Decimal = ZERO  # 市净率

    # 时间戳
    timestamp: Optional[datetime] = None

    @classmethod
    def from_kline(cls, kline: Kline, **kwargs) -> "Quote":
        """从 Kline 创建 Quote"""
        d = kline.__dict__.copy()
        d.update(kwargs)
        return cls(**d)
