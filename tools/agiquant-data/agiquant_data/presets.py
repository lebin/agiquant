# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: tools/agiquant-data/agiquant_data/presets.py

"""
预设快捷方式 — 将 shell 脚本中的别名映射提取为独立数据模块。

不依赖 agiquant src，纯数据定义。
"""

# ==================== K 线预设（别名 → 规范化代码） ====================
# 期货裸品种（如 rb, jm）由 normalize_kline_symbol 动态解析为主力合约，
# 因此 KLINE_PRESETS 中不需要列出期货品种。

KLINE_PRESETS: dict = {
    # ---- 股票/ETF ----
    "sz50":   "510050.SH",
    "510050": "510050.SH",
    "hs300":  "510300.SH",
    "510300": "510300.SH",
    "zz500":  "510500.SH",
    "510500": "510500.SH",
    "cyb":    "159915.SZ",
    "159915": "159915.SZ",
    "kc50":   "588000.SH",
    "588000": "588000.SH",
    "pingan": "000001.SZ",
    "000001": "000001.SZ",
    "maotai": "600519.SH",
    "600519": "600519.SH",
    "wly":    "000858.SZ",
    "000858": "000858.SZ",
    "zsyh":   "600036.SH",
    "600036": "600036.SH",
    "zgpa":   "601318.SH",
    "601318": "601318.SH",
    "byd":    "002594.SZ",
    "002594": "002594.SZ",
    "ndsd":   "300750.SZ",
    "300750": "300750.SZ",
    "zs":     "zs_000001.IDX",

    # ---- 指数 ----
    "shzs": "zs_000001.IDX",
    "szcz": "zs_399001.IDX",
    "cybz": "zs_399006.IDX",
}

# ==================== 行情查询预设组合 ====================
QUOTE_PRESETS: dict = {
    "metals":        "AU00.SHFE,AG00.SHFE",
    "blacks":        "rb00.SHFE,i00.DCE,j00.DCE",
    "oils":          "sc00.INE,TA00.CZCE,MA00.CZCE",
    "index_futures": "IF00.CFFEX,IC00.CFFEX,IH00.CFFEX,IM00.CFFEX",
    "etfs":          "510050.SH,510300.SH,510500.SH",
}

# ==================== 一键行情预设 ====================
QUICK_PRESETS: dict = {
    "futures": "AU00.SHFE,AG00.SHFE,rb00.SHFE,i00.DCE,j00.DCE,sc00.INE,MA00.CZCE,TA00.CZCE,IF00.CFFEX",
    "stocks":  "000001.SZ,600519.SH,000858.SZ,600036.SH,601318.SH",
    "etfs":    "510050.SH,510300.SH,510500.SH,159915.SZ",
}

# ==================== 交易所快捷命令 ====================
EXCHANGE_SHORTCUTS: dict = {
    "dce":   "大商所",
    "czce":  "郑商所",
    "shfe":  "上期所",
    "ine":   "上海国际能源交易中心",
    "cffex": "中金所",
    "gfex":  "广期所",
}
