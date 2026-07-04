#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/quotation.py

"""
行情报价数据模型

对应 Java:
    cn.tsquant.model.data.Kline       - K线模型（基类）
    cn.tsquant.model.data.Quotation   - 行情报价记录（继承 Kline）

字段来源：Kline.java（基类字段） + Quotation.java（扩展字段）

设计原则:
- 使用 Python dataclass，字段名与 Java 保持一致（camelCase）
- Decimal 精度类同 Java BigDecimal(precision, scale)
- 交易量/持仓量使用 scale=0 整数精度
- 价格类字段使用 scale=6（最大精度，各品种按 tick_size 自行格式化）
- 比率类字段使用 scale=4
"""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal, ROUND_HALF_DOWN, ROUND_HALF_UP
from typing import Dict, Optional


# ==================== 精度常量 ====================

PRICE_SCALE = 6        # 价格精度（13,6）
VOLUME_SCALE = 0       # 量能精度（15,0 / 18,0）
AMOUNT_SCALE = 0       # 金额精度（18,0）
RATE_SCALE = 4         # 比率精度（8,4 / 10,4 / 5,4）
SHARES_SCALE = 0       # 股本精度（12,0）

ZERO = Decimal("0")
YB = Decimal("100")      # 一百（股→手单位转换，1手=100股）
WF1 = Decimal("0.0001")  # 万分之一（/WF1 = *10000）


def _dec(val, scale=PRICE_SCALE) -> Decimal:
    """安全创建 Decimal，返回指定精度的 Zero"""
    if val is None:
        return ZERO
    if isinstance(val, Decimal):
        d = val
    else:
        try:
            d = Decimal(str(val))
        except Exception:
            return ZERO
    return d.quantize(Decimal("1") if scale <= 0 else Decimal("0.1") ** scale, ROUND_HALF_UP)


def _calc_rate(numerator: Decimal, denominator: Decimal) -> Decimal:
    """计算比率: numerator / denominator，分母为0返回0"""
    if denominator == 0:
        return ZERO
    return (numerator / denominator).quantize(Decimal("0.0001"), ROUND_HALF_UP)


# ==================== K线基类字段 ====================

@dataclass
class Kline:
    """
    K线模型基类 - 对应 Java cn.tsquant.model.data.Kline
    
    包含所有 K 线通用字段：OHLCV、均价、涨跌、换手等
    """
    # ---- 标识字段 ----
    date: Optional[datetime] = None       # K线日期
    date_str: str = ""                    # 日期字符串（如 "20260525"）
    
    # ---- 日期时间分解字段 ----
    year: int = 0
    month: int = 0
    week_of_month: int = 0
    week_of_year: int = 0
    week_year: int = 0
    day_of_week: int = 0
    day_of_month: int = 0
    day_of_year: int = 0
    
    # ---- 品种标识 ----
    exchange: str = ""                    # 交易所（如 "shfe", "sse"）
    sec_type: str = ""                    # 证券类型: f=期货, s=股票, d=基金, i=指数
    sec_code: str = ""                    # 证券代码
    name: str = ""                        # 证券名称
    
    # ---- OHLCV 核心 ----
    open: Decimal = ZERO                  # 开盘价
    highest: Decimal = ZERO               # 最高价
    lowest: Decimal = ZERO                # 最低价
    close: Decimal = ZERO                 # 收盘价
    average: Decimal = ZERO               # 平均价（期货结算价）
    middle: Decimal = ZERO                # 中间价
    
    # ---- 前值 ----
    pre_close: Decimal = ZERO             # 前收盘价
    pre_average: Decimal = ZERO           # 前平均价（前结算价）
    
    # ---- 涨跌 ----
    change_value: Decimal = ZERO          # 收盘涨跌 = close - preClose
    avg_change_value: Decimal = ZERO      # 均价涨跌 = average - preAverage
    change_rate: Decimal = ZERO           # 涨跌幅度 = changeValue / preClose
    avg_change_rate: Decimal = ZERO       # 均价涨跌幅度
    
    # ---- 振动 ----
    vibrate_value: Decimal = ZERO         # 振动价格 = highest - lowest
    vibrate_rate: Decimal = ZERO          # 振动幅度 = vibrateValue / preClose
    
    # ---- 量能 ----
    turnover_volume: Decimal = ZERO       # 成交量
    holding_volume: Decimal = ZERO        # 持仓量（股票的流通股本）
    holding_change: Decimal = ZERO        # 仓差（持仓变化量）
    turnover_rate: Decimal = ZERO         # 换手率 = turnoverVolume / 前holdingVolume
    
    # ---- 金额 ----
    turnover_amount: Decimal = ZERO       # 成交金额
    holding_amount: Decimal = ZERO        # 持仓市值（流通市值）


@dataclass
class Quotation(Kline):
    """
    行情报价记录 - 对应 Java cn.tsquant.model.data.Quotation（extends Kline）
    
    在 Kline 基础上新增了实时行情特有字段：
    盘口数据、前前值、股本市值等
    """
    # ---- 最新成交 ----
    price: Decimal = ZERO                 # 最新成交价（区别于 close 收盘价）
    pre_price: Decimal = ZERO             # 前一个报价
    
    # ---- 盘口 ----
    buy_price: Decimal = ZERO             # 买一价
    buy_volume: Decimal = ZERO            # 买一量
    sell_price: Decimal = ZERO            # 卖一价
    sell_volume: Decimal = ZERO           # 卖一量
    
    # ---- 期货专用 ----
    pre_holding_volume: Decimal = ZERO    # 前持仓量
    max_holding_volume: Decimal = ZERO    # 当天最大持仓量
    
    # ---- 前前值 ----
    pre_date: Optional[datetime] = None   # 前1个交易日期
    pre_pre_close: Decimal = ZERO         # 前前收盘价
    pre_pre_average: Decimal = ZERO       # 前前平均价
    
    # ---- 股本 ----
    total_shares: Decimal = ZERO          # 总股本数
    tradable_shares: Decimal = ZERO       # 流通股本数
    tradable_ratio: Decimal = ZERO        # 流通股比率
    
    # ---- 市值 ----
    total_amount: Decimal = ZERO          # 总市值
    tradable_amount: Decimal = ZERO       # 流通市值
    
    # ---- 估值 ----
    pb: Decimal = ZERO                    # 市净率
    pe: Decimal = ZERO                    # 市盈率
    
    # ---- 辅助标记 ----
    is_old_quotation: bool = False        # 是否为旧报价

    # ==================== 计算工具方法 ====================

    def compute_derived_fields(self):
        """
        自动计算所有衍生字段（涨跌、振动、换手率等）
        
        对应 Java:
            KlineCalculateUtils.calculateAndUpdateChangeValue(q)
            KlineCalculateUtils.calculateAndUpdateVibrateValue(q)
        """
        # 涨跌（Java: preClose==null||<=0 时用 open 做分母）
        self.change_value = self.close - self.pre_close
        if self.open > 0:
            _denom = self.pre_close if self.pre_close > 0 else self.open
            self.change_rate = _calc_rate(self.change_value, _denom)
        else:
            self.change_rate = ZERO
        
        # 均价涨跌
        self.avg_change_value = self.average - self.pre_average
        self.avg_change_rate = _calc_rate(self.avg_change_value, self.pre_average)
        
        # 振动（Java: vibrateRate = vibrateValue / open）
        self.vibrate_value = self.highest - self.lowest
        self.vibrate_rate = _calc_rate(self.vibrate_value, self.open)
        
        # 中间价
        hl = self.highest + self.lowest
        scale = max(hl.as_tuple().exponent, 0) if hl.as_tuple().exponent < 0 else 0
        self.middle = (hl / Decimal("2")).quantize(
            Decimal("1") if scale == 0 else Decimal("0.1") ** scale, ROUND_HALF_DOWN
        )
    
    def reset_highest_and_lowest(self):
        """
        用最新价重置最高最低（如果超出范围）
        
        对应 Java: KlineCalculateUtils.resetHighestAndLowest(q)
        """
        if self.price > self.highest:
            self.highest = self.price
        if self.price < self.lowest:
            self.lowest = self.price
    
    def compute_average_price(self):
        """
        计算均价 = 成交金额 / (成交量 * 股数换算)
        
        对应 Java: KlineCalculateUtils.calculateAveragePrice(q, TradeUnit.S100)
        Java: average = turnoverAmount / (turnoverVolume * unit.getQuantity())，精度按 scale
        """
        tv = self.turnover_volume
        if tv > 0:
            # 股票/ETF: unit=S100(100股/手), volume 单位是手
            self.average = (self.turnover_amount / (tv * YB)).quantize(
                Decimal("0.01"), ROUND_HALF_UP  # scale=2（与Java getScale(stock)一致）
            )
    
    def compute_holding_info_by_turnover_rate(self):
        """
        通过换手率反向推算持仓量和持仓市值
        
        对应 Java: KlineCalculateUtils.calculateHoldingInfoByTurnoverRate(q)
        """
        if self.turnover_rate > 0:
            self.holding_volume = (self.turnover_volume / self.turnover_rate).quantize(
                Decimal("1"), ROUND_HALF_UP
            )
            self.holding_amount = (self.holding_volume * self.price).quantize(
                Decimal("1"), ROUND_HALF_UP
            )
    
    def compute_turnover_rate_by_holding(self):
        """通过持仓量计算换手率"""
        if self.holding_volume > 0:
            self.turnover_rate = _calc_rate(self.turnover_volume, self.holding_volume)

    # ==================== 序列化 ====================

    def to_dict(self) -> Dict:
        """
        转为字典（兼容 BaseDataSource.get_full_tick 返回格式）
        
        格式参考 Quotation.toString() 字段顺序：
        日期,代码,仓差,最新,前收,开盘,最高,最低,收盘,平均,前均,换手率,
        成交量,持仓量,成交金额,持仓市值,涨跌,均价涨跌,振动价格,涨跌幅度,均价涨跌幅度,振动幅度,证券类型
        """
        def f(d: Decimal) -> float:
            return float(d)
        
        return {
            "date": self.date.isoformat() if self.date else None,
            "exchange": self.exchange,
            "sec_type": self.sec_type,
            "sec_code": self.sec_code,
            "name": self.name,
            "last_price": f(self.price),
            "open": f(self.open),
            "highest": f(self.highest),
            "lowest": f(self.lowest),
            "close": f(self.close),
            "pre_close": f(self.pre_close),
            "average": f(self.average),
            "pre_average": f(self.pre_average),
            "turnover_volume": f(self.turnover_volume),
            "turnover_amount": f(self.turnover_amount),
            "turnover_rate": f(self.turnover_rate),
            "holding_volume": f(self.holding_volume),
            "holding_amount": f(self.holding_amount),
            "change_value": f(self.change_value),
            "change_rate": f(self.change_rate),
            "vibrate_value": f(self.vibrate_value),
            "vibrate_rate": f(self.vibrate_rate),
            "bid_price": f(self.buy_price),
            "bid_volume": f(self.buy_volume),
            "ask_price": f(self.sell_price),
            "ask_volume": f(self.sell_volume),
        }
    
    def to_csv_row(self) -> str:
        """
        输出为 CSV 行字符串
        
        格式（同 Quotation.toString()）：
        日期时间,代码,仓差,最新,前收,开盘,最高,最低,收盘,平均,
        前均,换手率,成交量,持仓量,成交金额,持仓市值,涨跌,均价涨跌,
        振动价格,涨跌幅度,均价涨跌幅度,振动幅度,证券类型
        """
        dt = self.date.strftime("%Y-%m-%d %H:%M:%S") if self.date else ""
        return ",".join([
            dt,
            self.sec_code,
            str(self.holding_change),
            str(self.price),
            str(self.pre_close),
            str(self.open),
            str(self.highest),
            str(self.lowest),
            str(self.close),
            str(self.average),
            str(self.pre_average),
            str(self.turnover_rate),
            str(self.turnover_volume),
            str(self.holding_volume),
            str(self.turnover_amount),
            str(self.holding_amount),
            str(self.change_value),
            str(self.avg_change_value),
            str(self.vibrate_value),
            str(self.change_rate),
            str(self.avg_change_rate),
            str(self.vibrate_rate),
            self.sec_type,
        ])
