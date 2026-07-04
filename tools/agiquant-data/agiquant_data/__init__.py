# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: tools/agiquant-data/agiquant_data/__init__.py

"""
AgiQuant Data - 量化数据统一接口

将 agiquant-cli.sh 中的全部功能提炼为可编程的 Python API，
**不依赖 agiquant 的 src 模块**，可拷贝到其他工程直接使用。

用法:
    from agiquant_data import AgiQuantData

    aq = AgiQuantData("/path/to/data")  # 指定数据目录
    aq = AgiQuantData()                  # 自动检测

    # K 线查询
    df = aq.kline("rb", limit=10)
    df = aq.kline("maotai", start="2026-06-01")
    dfs = aq.kline(symbols=["000001.SZ", "600000.SH"], limit=5)

    # 快捷 K 线
    df = aq.get_recent_kline("au", n=20)

    # 分时图
    df = aq.intraday("000001.SZ", period=5)

    # 实时行情
    quotes = aq.quote("metals")
    quotes = aq.quick("futures")

    # 信息查询
    name = aq.symbol_name("rb")
    type_ = aq.symbol_type("000001.SZ")
"""

from .client import AgiQuantData

__all__ = ["AgiQuantData"]
__version__ = "1.0.0"
