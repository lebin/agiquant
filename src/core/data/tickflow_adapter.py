#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/tickflow_adapter.py

"""
TickFlow 数据源适配器

功能：
1. 获取历史 K 线数据
2. 获取实时行情（完整模式）
3. 健康检查与重连

依赖：
    tickflow>=0.1.24

设计原则：
- 懒加载：仅在首次调用时初始化
- 启动时不做任何认证
- 支持免费模式（仅历史数据）和完整模式（含实时行情）
"""

import pandas as pd
from typing import Dict, List, Optional
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger

# ==================== 安全导入 tickflow ====================
try:
    from tickflow import TickFlow
    _TICKFLOW_AVAILABLE = True
except ImportError:
    TickFlow = None
    _TICKFLOW_AVAILABLE = False
    logger.debug("tickflow 不可用，请安装: pip install tickflow")


class TickFlowDataSource(BaseDataSource):
    """TickFlow 数据源适配器"""

    def __init__(self, api_key: Optional[str] = None):
        """
        初始化 TickFlow 数据源

        Args:
            api_key: API Key（留空则使用免费模式）
        """
        self.api_key = api_key
        self._client = None
        self._is_free_mode = api_key is None or api_key == ""
        self._connected = False

        if not _TICKFLOW_AVAILABLE:
            logger.warning("tickflow 不可用，请安装: pip install tickflow")

    def _ensure_connected(self):
        """确保已连接（懒加载初始化）"""
        if self._connected:
            return

        if not _TICKFLOW_AVAILABLE:
            raise RuntimeError("tickflow 未安装，请执行: pip install tickflow")

        try:
            # 免费模式使用 TickFlow.free()
            if self._is_free_mode:
                self._client = TickFlow.free()
                logger.info("TickFlow 适配器初始化（免费模式，仅支持历史 K 线查询）")
            else:
                self._client = TickFlow(api_key=self.api_key)
                logger.info("TickFlow 适配器初始化（完整模式，含实时行情）")
            self._connected = True
        except Exception as e:
            self._connected = False
            logger.error(f"TickFlow 连接失败: {e}")
            raise RuntimeError(f"TickFlow 初始化失败: {e}")

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """获取历史 K 线数据（免费模式也支持）"""
        self._ensure_connected()

        try:
            # 使用正确的 API 方法 klines.get
            data = self._client.klines.get(
                symbol=symbol,
                period=frequency,
                count=500,
                as_dataframe=True
            )

            if data is None or (isinstance(data, pd.DataFrame) and data.empty) or (isinstance(data, list) and len(data) == 0):
                logger.warning(f"TickFlow 未获取到数据: {symbol}，回退到模拟数据")
                return self._fallback_to_simulated(symbol, frequency, start_time, end_time, fields)

            # 如果返回的是 DataFrame，直接使用
            if hasattr(data, 'columns'):
                df = data
            else:
                df = pd.DataFrame(data)

            # 确保有正确的列名
            if 'datetime' not in df.columns and 'time' in df.columns:
                df.rename(columns={"time": "datetime"}, inplace=True)

            if 'datetime' in df.columns:
                df["datetime"] = pd.to_datetime(df["datetime"])
                df.set_index("datetime", inplace=True)

            if fields:
                df = df[[f for f in fields if f in df.columns]]

            return df

        except Exception as e:
            logger.error(f"TickFlow 历史数据获取失败: {e}")
            return pd.DataFrame()

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """获取实时行情（仅完整模式支持）"""
        if self._is_free_mode:
            logger.warning("TickFlow 免费模式不支持实时行情")
            return {sym: None for sym in symbols}

        self._ensure_connected()

        try:
            result = {}
            for sym in symbols:
                tick = self._client.quotes(sym)
                if tick:
                    result[sym] = {
                        'symbol': sym,
                        'last_price': tick.get('last', 0),
                        'bid_price': tick.get('bid', 0),
                        'ask_price': tick.get('ask', 0),
                        'volume': tick.get('volume', 0),
                        'high': tick.get('high', 0),
                        'low': tick.get('low', 0),
                        'open': tick.get('open', 0),
                        'close': tick.get('close', 0),
                        'prev_close': tick.get('prev_close', 0),
                        'change': tick.get('change', 0),
                        'change_pct': tick.get('change_pct', 0),
                    }
                else:
                    result[sym] = None
            return result
        except Exception as e:
            logger.error(f"TickFlow 实时行情获取失败: {e}")
            return {sym: None for sym in symbols}

    def _fallback_to_simulated(self, symbol: str, frequency: str,
                              start_time, end_time, fields) -> pd.DataFrame:
        """回退到模拟数据源"""
        try:
            from src.core.data.simulated_adapter import SimulatedDataSource
            simulated = SimulatedDataSource()
            return simulated.get_history(symbol, frequency, start_time, end_time, fields)
        except Exception as e:
            logger.error(f"模拟数据源回退失败: {e}")
            return pd.DataFrame()

    def check_health(self) -> bool:
        """健康检查"""
        return self._connected

    def reconnect(self):
        """重新连接"""
        logger.info("TickFlow 主动重连中...")
        self._connected = False
        self._ensure_connected()