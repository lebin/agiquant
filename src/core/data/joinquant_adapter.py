#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/joinquant_adapter.py

"""
JoinQuantSource - JoinQuant 数据源适配器

★ 文件名保持 joinquant_adapter.py 不变

功能：
1. 获取历史 K 线数据
2. 健康检查与重连

依赖：
    jqdatasdk>=1.9.8

认证方式：
    username + password

设计原则：
- 懒加载：仅在首次调用时初始化
- 启动时不做任何认证
"""

import pandas as pd
from typing import Dict, List, Optional
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger

# ==================== 安全导入 jqdatasdk ====================
try:
    import jqdatasdk as jqdata
    _JQDATA_AVAILABLE = True
except ImportError:
    jqdata = None
    _JQDATA_AVAILABLE = False
    logger.debug("jqdatasdk 不可用，请安装: pip install jqdatasdk")


class JoinQuantDataSource(BaseDataSource):
    """
    JoinQuantSource - JoinQuant 数据源适配器

    使用 username + password 认证
    """

    def __init__(self, username: str = None, password: str = None):
        """
        初始化 JoinQuant 数据源

        Args:
            username: JoinQuant 用户名
            password: JoinQuant 密码
        """
        self.username = username
        self.password = password
        self._connected = False

        # 从配置读取（如果未传入）
        if not self.username or not self.password:
            from src.config.settings import settings
            self.username = getattr(settings, 'JQ_USERNAME', '')
            self.password = getattr(settings, 'JQ_PASSWORD', '')

        if not _JQDATA_AVAILABLE:
            logger.warning("jqdatasdk 不可用，请安装: pip install jqdatasdk")

    def _ensure_connected(self):
        """确保已连接（懒加载认证）"""
        if self._connected:
            return

        if not _JQDATA_AVAILABLE:
            raise RuntimeError("jqdatasdk 未安装，请执行: pip install jqdatasdk")

        if not self.username or not self.password:
            raise ValueError("JoinQuant 用户名或密码未设置")

        try:
            # ★ 使用 jqdatasdk 的 auth 方法
            jqdata.auth(self.username, self.password)
            self._connected = True
            logger.info(f"JoinQuant 连接成功 (user={self.username})")
        except Exception as e:
            self._connected = False
            logger.error(f"JoinQuant 连接失败: {e}")
            raise RuntimeError(f"JoinQuant 认证失败: {e}")

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """获取历史数据"""
        self._ensure_connected()

        try:
            jq_symbol = self._to_jq_code(symbol)

            # ★ 使用 jqdata.get_price
            df = jqdata.get_price(
                security=jq_symbol,
                start_date=start_time,
                end_date=end_time,
                frequency=frequency,
                fields=fields or ['open', 'high', 'low', 'close', 'volume']
            )
            return df

        except Exception as e:
            logger.error(f"JoinQuant 获取历史数据失败: {e}")
            return pd.DataFrame()

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """JoinQuant 不支持实时行情"""
        logger.warning("JoinQuant 不支持实时行情")
        return {sym: None for sym in symbols}

    def check_health(self) -> bool:
        """健康检查"""
        return self._connected

    def reconnect(self):
        """重新连接"""
        logger.info("JoinQuant 主动重连中...")
        self._connected = False
        self._ensure_connected()

    def _to_jq_code(self, symbol: str) -> str:
        """转换为 JoinQuant 代码格式"""
        if '.' in symbol:
            code, exchange = symbol.split('.')
            code = JoinQuantDataSource.strip_internal_prefix(code)
            if exchange.upper() == 'SZ':
                return f"{code}.XSHE"
            elif exchange.upper() == 'SH':
                return f"{code}.XSHG"
        else:
            code = JoinQuantDataSource.strip_internal_prefix(symbol)
            return code
        return symbol