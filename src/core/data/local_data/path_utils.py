#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/local_data/path_utils.py

"""
品种代码解析工具

提供统一的 `parse_symbol()` 函数，从品种代码字符串解析出
交易所目录名、子目录名（sub_dir）和代码。

避免 `data_loader.py` 和 `data_writer.py` 中重复实现。

同时提供 `get_download_base_dir()` 路径工具，供 `kline_download` 和
`data_date_mgr` 共同使用，消除硬编码路径。
"""

import os
import re
from typing import Optional
from pathlib import Path

from src.config.settings import settings


# ============================================================
# 品种代码解析
# ============================================================

def parse_symbol(symbol: str) -> Optional[dict]:
    """
    统一解析品种代码，返回 {exchange, sub_dir, code}

    支持两种调用方式：
    - 完整格式: "code.EXCHANGE" (如 "600000.SSE", "rb2605.SHFE")
    - zs_ 前缀自动补全: "zs_000001" → "zs_000001.IDX"

    sub_dir 规则：
    - 股票/基金：取代码前3位
    - 指数：取代码前4位
    - 期货：取品种代码，CZCE/CFFEX 大写，其余小写
      （优先用 SymbolRegistry 基于文件系统自动检测大小写约定）

    Returns:
        {'exchange': 小写交易所目录名, 'sub_dir': 子目录名, 'code': 原始代码}
        解析失败返回 None
    """
    # 防御：zs_ 前缀无后缀时自动补全 .IDX
    if '.' not in symbol:
        if symbol.startswith('zs_'):
            symbol = f"{symbol}.IDX"
        else:
            return None

    code, exchange = symbol.split('.', 1)
    exchange = exchange.upper()

    # 交易所后缀 → 目录名映射（含别名）
    exchange_map = {
        'SH': 'sse', 'SZ': 'szse', 'BJ': 'bse',
        'SHFE': 'shfe', 'DCE': 'dce', 'CZCE': 'czce',
        'CFFEX': 'cffex', 'INE': 'ine', 'GFEX': 'gfex',
        # 别名（可能由外部调用方直接传入）
        'SSE': 'sse', 'SZSE': 'szse', 'BSE': 'bse',
        # 指数
        'IDX': 'idx',
    }
    exchange_dir = exchange_map.get(exchange, exchange.lower())

    # 品种类型判断
    _STOCK_EXCHANGES = {'SH', 'SZ', 'BJ', 'SSE', 'SZSE', 'BSE'}
    _FUTURE_EXCHANGES = {'SHFE', 'DCE', 'CZCE', 'CFFEX', 'INE', 'GFEX'}

    # 去除数字后的品种基名（期货用）
    sub_dir = re.sub(r'\d+', '', code)

    if exchange == 'IDX':
        # 指数：取代码前4位（如 zs_000001 → zs_0）
        sub_dir = code[:4]
    elif exchange in _STOCK_EXCHANGES:
        # 股票/基金：取代码前3位（如 600000 → 600）
        sub_dir = code[:3]
    elif exchange in _FUTURE_EXCHANGES:
        # 期货：从 SymbolRegistry 获取该交易所的大小写约定
        try:
            from src.core.utils.symbol_registry import SymbolRegistry
            reg = SymbolRegistry()
            if reg.is_exchange_uppercase(exchange):
                sub_dir = sub_dir.upper()
            else:
                sub_dir = sub_dir.lower()
        except Exception:
            # 回退：根据交易所名推断（CZCE/CFFEX 大写，其余小写）
            if exchange in ('CZCE', 'CFFEX'):
                sub_dir = sub_dir.upper()
            else:
                sub_dir = sub_dir.lower()

    return {'exchange': exchange_dir, 'sub_dir': sub_dir, 'code': code}


# ============================================================
# 下载路径工具（供 kline_download 和 data_date_mgr 共用）
# ============================================================

def get_download_base_dir(exchange: str) -> str:
    """获取交易所原始数据下载基础目录"""
    original_root = os.path.join(settings.DATA_ROOT, "original")
    return os.path.join(original_root, "new", "d", exchange.lower())
