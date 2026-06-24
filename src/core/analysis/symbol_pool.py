#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/analysis/symbol_pool.py

"""
品种池管理 - 动态维护交易品种列表

功能：
1. 动态更新品种池（基于扫描结果）
2. 静态品种池（用户手动选择）
3. 混合模式
4. 权重管理

设计原则：
- 支持三种模式：动态/静态/混合
- 自动更新（定时任务触发）
- 权重与信号强度关联
"""

from typing import List, Dict, Optional
from datetime import datetime
from src.core.analysis.symbol_scanner import SymbolScanner, SymbolRank
from src.core.utils.logger import logger


class SymbolPool:
    """品种池管理"""

    def __init__(self, pool_type: str = 'dynamic'):
        """
        初始化品种池

        Args:
            pool_type: 'dynamic' | 'static' | 'hybrid'
        """
        self.pool_type = pool_type
        self.symbols: List[str] = []
        self.weights: Dict[str, float] = {}
        self.last_update: Optional[datetime] = None
        self._scanner = SymbolScanner()
        self._static_symbols: List[str] = []

    def set_static_symbols(self, symbols: List[str]):
        """设置静态品种列表"""
        self._static_symbols = symbols
        if self.pool_type == 'static':
            self.symbols = symbols.copy()
            self.weights = {s: 1.0 / len(symbols) for s in symbols}

    def update(self, top_n: int = 10) -> List[str]:
        """更新品种池"""
        if self.pool_type == 'static':
            logger.debug("静态品种池，无需更新")
            return self.symbols

        # 获取全品种列表（从 symbol_registry）
        from src.core.utils.symbol_registry import symbol_registry
        all_symbols = symbol_registry.get_all_full_symbols()

        if not all_symbols:
            logger.warning("没有可用的品种")
            return self.symbols

        # 扫描
        ranked = self._scanner.scan(all_symbols, top_n=top_n)

        if self.pool_type == 'hybrid':
            # 混合模式：静态品种 + 动态品种
            dynamic_symbols = [r.symbol for r in ranked[:top_n]]
            combined = list(set(self._static_symbols + dynamic_symbols))
            self.symbols = combined
            self.weights = {s: 1.0 / len(combined) for s in combined}
        else:
            # 动态模式：完全使用扫描结果
            self.symbols = [r.symbol for r in ranked]
            total_score = sum(r.total_score for r in ranked)
            if total_score > 0:
                self.weights = {r.symbol: r.total_score / total_score for r in ranked}
            else:
                self.weights = {r.symbol: 1.0 / len(ranked) for r in ranked}

        self.last_update = datetime.now()
        logger.info(f"品种池已更新: {len(self.symbols)} 个品种")
        return self.symbols

    def get_active_symbols(self, max_count: int = 20) -> List[str]:
        """获取当前活跃品种"""
        return self.symbols[:max_count]

    def get_weights(self) -> Dict[str, float]:
        """获取品种权重"""
        return self.weights

    def add_symbol(self, symbol: str):
        """手动添加品种"""
        if symbol not in self.symbols:
            self.symbols.append(symbol)
            self._static_symbols.append(symbol)
            self.weights[symbol] = 1.0 / len(self.symbols)

    def remove_symbol(self, symbol: str):
        """手动移除品种"""
        if symbol in self.symbols:
            self.symbols.remove(symbol)
            self.weights.pop(symbol, None)

    def reset(self):
        """重置品种池"""
        self.symbols = []
        self.weights = {}
        self._static_symbols = []
        self.last_update = None