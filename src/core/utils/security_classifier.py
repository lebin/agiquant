#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/utils/security_classifier.py

"""
证券代码前缀分类工具

根据中国证券市场代码前缀规则，判断代码属于哪个交易所、是股票还是基金。

规则（参考 CommConstant.java）：
- 上交所 SSE: 60(主板), 68(科创板), 51|56|58|52|53(ETF基金), 50(LOF基金)
- 深交所 SZSE: 00(主板/中小板), 30(创业板), 15(ETF基金), 16(LOF基金)
- 北交所 BSE: 92|82 (83|87|43|81 已废弃)
- 股票: 00|30|60|68|92|83|87|43
- 基金: 15|16|51|56|58|50|52|53|82
"""

from typing import Optional, Dict

# ==================== 前缀常量 ====================

SSE_PREFIX_CODES = "60|68|51|56|58|52|53|50"
"""上交所证券代码前缀"""

SZSE_PREFIX_CODES = "00|30|15|16"
"""深交所证券代码前缀"""

BSE_PREFIX_CODES = "92|82"
"""北交所证券代码前缀"""

STOCK_PREFIX_CODES = "00|30|60|68|92|83|87|43"
"""股票代码前缀"""

FUND_PREFIX_CODES = "15|16|51|56|58|50|52|53|82"
"""基金代码前缀"""


def _parse_prefixes(prefix_str: str) -> list:
    """解析前缀字符串为有序列表（长前缀优先匹配）"""
    prefixes = prefix_str.split("|")
    prefixes.sort(key=lambda p: -len(p))
    return prefixes


# 预解析，按长度降序确保 '60' 不会误匹配 '600' 后再被 '68' 覆盖等（实际前缀均为2位，但保留扩展性）
_SSE_PREFIXES = _parse_prefixes(SSE_PREFIX_CODES)
_SZSE_PREFIXES = _parse_prefixes(SZSE_PREFIX_CODES)
_BSE_PREFIXES = _parse_prefixes(BSE_PREFIX_CODES)
_STOCK_PREFIXES = _parse_prefixes(STOCK_PREFIX_CODES)
_FUND_PREFIXES = _parse_prefixes(FUND_PREFIX_CODES)

# 交易所前缀映射（human-readable name → classifier list）
_EXCHANGE_PREFIX_MAP = {
    "sse": _SSE_PREFIXES,
    "szse": _SZSE_PREFIXES,
    "bse": _BSE_PREFIXES,
}

# 品种类型前缀映射
_ASSET_PREFIX_MAP = {
    "stock": _STOCK_PREFIXES,
    "fund": _FUND_PREFIXES,
}


def classify_exchange(code: str) -> Optional[str]:
    """
    根据代码前缀判断所属交易所。

    上海市场代码为6位，深圳市场代码为6位，北京市场为3/6位。
    仅根据代码前2位前缀判断，不依赖其他数据源。

    Args:
        code: 证券代码（纯数字，如 '600000', '000001', '920001'）

    Returns:
        'sse', 'szse', 'bse' 或 None（无法判断）
    """
    if not code or not isinstance(code, str):
        return None
    code = code.strip()
    for prefix in _SSE_PREFIXES:
        if code.startswith(prefix):
            return "sse"
    for prefix in _SZSE_PREFIXES:
        if code.startswith(prefix):
            return "szse"
    for prefix in _BSE_PREFIXES:
        if code.startswith(prefix):
            return "bse"
    return None


def classify_asset_type(code: str) -> Optional[str]:
    """
    根据代码前缀判断品种类型（股票或基金）。

    Args:
        code: 证券代码（纯数字，如 '600000', '510050', '159919'）

    Returns:
        'stock', 'fund' 或 None（无法判断）
    """
    if not code or not isinstance(code, str):
        return None
    code = code.strip()
    # 先检查基金（更具体的规则优先）
    for prefix in _FUND_PREFIXES:
        if code.startswith(prefix):
            return "fund"
    # 再检查股票
    for prefix in _STOCK_PREFIXES:
        if code.startswith(prefix):
            return "stock"
    return None


def classify(code: str) -> Dict[str, Optional[str]]:
    """
    综合分类，返回交易所和品种类型。

    Args:
        code: 证券代码（纯数字）

    Returns:
        {'exchange': 'sse'|'szse'|'bse'|None, 'asset_type': 'stock'|'fund'|None}
    """
    return {
        "exchange": classify_exchange(code),
        "asset_type": classify_asset_type(code),
    }


def classify_and_filter(
    codes: list,
    exchange: Optional[str] = None,
    asset_type: Optional[str] = None,
) -> list:
    """
    对代码列表进行前缀分类过滤。

    因为 CSV 中的交易所代码列不一定准确，使用前缀规则做二次校验。

    Args:
        codes: 证券代码列表（纯数字字符串）
        exchange: 目标交易所（'sse', 'szse', 'bse'），None 表示不过滤
        asset_type: 目标品种类型（'stock', 'fund'），None 表示不过滤

    Returns:
        过滤后的代码列表
    """
    result = []
    for code in codes:
        if exchange and classify_exchange(code) != exchange:
            continue
        if asset_type and classify_asset_type(code) != asset_type:
            continue
        result.append(code)
    return result
