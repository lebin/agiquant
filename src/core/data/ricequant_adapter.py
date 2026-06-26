#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/ricequant_adapter.py

"""
RiceQuantSource - RiceQuant 数据源适配器

★ 文件名保持 ricequant_adapter.py 不变

功能：
1. 获取历史 K 线数据
2. 健康检查与重连

依赖：
    rqsdk>=1.7.2

认证方式：
    license（许可证文件）

设计原则：
- 懒加载：仅在首次调用时初始化
- 启动时不做任何认证
"""

import pandas as pd
from typing import Dict, List, Optional
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger

# ==================== 安全导入 rqdatac ====================
try:
    import rqdatac
    _RQDATA_AVAILABLE = True
except ImportError:
    rqdatac = None
    _RQDATA_AVAILABLE = False
    logger.debug("rqdatac 不可用，请安装: pip install rqdatac")


class RiceQuantDataSource(BaseDataSource):
    """
    RiceQuantSource - RiceQuant 数据源适配器

    使用 license 认证
    """

    def __init__(self, license_path: str = None):
        """
        初始化 RiceQuant 数据源

        Args:
            license_path: 许可证文件路径
        """
        self.license_path = license_path
        self._connected = False

        # 从配置读取（如果未传入）
        if not self.license_path:
            from src.config.settings import settings
            self.license_path = getattr(settings, 'RQ_LICENSE_PATH', '')

        if not _RQDATA_AVAILABLE:
            logger.warning("rqdatac 不可用，请安装: pip install rqdatac")

    def _ensure_connected(self):
        """确保已连接（懒加载认证）"""
        if self._connected:
            return

        if not _RQDATA_AVAILABLE:
            raise RuntimeError("rqdatac 未安装，请执行: pip install rqdatac")

        if not self.license_path:
            raise ValueError("RiceQuant 许可证路径未设置")

        try:
            rqdatac.init(license_path=self.license_path)
            self._connected = True
            logger.info(f"RiceQuant 连接成功 (license={self.license_path})")
        except Exception as e:
            self._connected = False
            logger.error(f"RiceQuant 连接失败: {e}")
            raise RuntimeError(f"RiceQuant 认证失败: {e}")

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """获取历史数据"""
        self._ensure_connected()

        try:
            rq_symbol = self._to_rq_code(symbol)
            df = rqdatac.get_price(
                rq_symbol,
                start_date=start_time,
                end_date=end_time,
                frequency=frequency,
                fields=fields or ['open', 'high', 'low', 'close', 'volume']
            )
            return df
        except Exception as e:
            logger.error(f"RiceQuant 获取历史数据失败: {e}")
            return pd.DataFrame()

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """获取实时行情"""
        self._ensure_connected()

        try:
            result = {}
            for sym in symbols:
                rq_symbol = self._to_rq_code(sym)
                tick = rqdatac.get_tick(rq_symbol)
                if tick is not None:
                    result[sym] = {
                        'symbol': sym,
                        'last_price': tick.get('last_price', 0),
                        'bid_price': tick.get('bid1', 0),
                        'ask_price': tick.get('ask1', 0),
                        'volume': tick.get('volume', 0),
                        'high': tick.get('high', 0),
                        'low': tick.get('low', 0),
                        'open': tick.get('open', 0),
                        'close': tick.get('close', 0),
                        'timestamp': tick.get('time', ''),
                        'error': False
                    }
                else:
                    result[sym] = None
            return result
        except Exception as e:
            logger.error(f"RiceQuant 获取实时行情失败: {e}")
            return {sym: None for sym in symbols}

    def check_health(self) -> bool:
        """健康检查"""
        return self._connected

    def reconnect(self):
        """重新连接"""
        logger.info("RiceQuant 主动重连中...")
        self._connected = False
        self._ensure_connected()

    def _to_rq_code(self, symbol: str) -> str:
        """转换为 RiceQuant 代码格式"""
        if '.' in symbol:
            code, exchange = symbol.split('.')
            code = RiceQuantDataSource.strip_internal_prefix(code)
            if exchange.upper() == 'SZ':
                return f"{code}.XSHE"
            elif exchange.upper() == 'SH':
                return f"{code}.XSHG"
        else:
            code = RiceQuantDataSource.strip_internal_prefix(symbol)
            return code
        return symbol