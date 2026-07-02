#!/usr/bin/env python3
"""
AgiQuant Data - 独立可复用的行情数据工具包

提供经过验证的中/港/A股、期货、指数、基金的 K 线数据与实时行情查询能力。
不依赖 agiquant 项目内部模块，可独立安装使用。

使用示例:
    from agiquant_data import (
        get_kline, get_realtime_quote,
        get_stock_kline, get_future_kline, get_index_kline,
        get_stock_realtime, get_future_realtime, get_index_realtime,
    )

    # K线数据
    df = get_kline("000001", market="stock", frequency="1d", source="sina")

    # 实时行情
    quotes = get_realtime_quote(["000001", "600000"], market="stock", source="tencent")

数据源与市场/频率支持:
┌──────────┬─────┬───────┬──────┬──────┬────────────────────────────────┐
│ source   │期货 │ 股票  │ 基金 │ 指数 │ 支持频率                        │
├──────────┼─────┼───────┼──────┼──────┼────────────────────────────────┤
│ sina     │  ✗  │  ✓ K  │  ✓ K │  ✓ K │ 1d/1w/1M/1h/30m/15m/5m/1m    │
│ tencent  │  ✗  │  ✓ R  │  ✓ R │  ✗   │ 实时行情                        │
│ sohu     │  ✗  │  ✗    │  ✗   │  ✓ R │ 实时行情                        │
│ akshare  │  ✓  │  ✓ K+R│  ✓ K │  ✓ K │ 1d/1w/1M + 股票分钟线 + 实时   │
│ exchange │  ✓  │  ✗    │  ✗   │  ✗   │ 1d (交易所官网)                 │
│ sohu_his │  ✗  │  ✓ K  │  ✓ K │  ✗   │ 1d (搜狐历史日线)               │
│ tqsdk    │  ✓  │  ✗    │  ✗   │  ✗   │ tick/1m/5m/.../1d + 实时(需认证)│
└──────────┴─────┴───────┴──────┴──────┴────────────────────────────────┘
K = K线数据, R = 实时行情
"""

__version__ = "1.0.0"

from agiquant_data.models import Kline, Quote

from agiquant_data.kline import (
    get_kline,
    get_future_kline,
    get_stock_kline,
    get_index_kline,
    get_fund_kline,
)

from agiquant_data.realtime import (
    get_realtime_quote,
    get_future_realtime,
    get_stock_realtime,
    get_index_realtime,
    get_fund_realtime,
)

__all__ = [
    # 模型
    "Kline",
    "Quote",
    # K线 - 通用
    "get_kline",
    # K线 - 按市场
    "get_future_kline",
    "get_stock_kline",
    "get_index_kline",
    "get_fund_kline",
    # 实时 - 通用
    "get_realtime_quote",
    # 实时 - 按市场
    "get_future_realtime",
    "get_stock_realtime",
    "get_index_realtime",
    "get_fund_realtime",
]
