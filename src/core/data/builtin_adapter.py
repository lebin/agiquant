#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/builtin_adapter.py

"""
内置数据源适配器 - 完全自包含，无外部依赖

功能：
1. 从本地 CSV 加载历史数据（若不存在则生成模拟数据）
2. 历史数据支持仿真加工（合规模式，不可逆），默认关闭
3. 实时行情基于最后交易日仿真生成（无网络请求）
4. 无第三方依赖，开箱即用

设计原则：
- 不依赖任何第三方数据源 SDK
- 历史数据通过 HISTORY_DATA_SIMULATION_ENABLED 控制是否仿真加工（默认关闭）
- 作为所有第三方数据源的备选方案
- 实时行情完全自包含，无网络依赖
"""

import pandas as pd
from typing import Dict, List, Optional
from src.config.settings import settings
from src.core.data.base_data_source import BaseDataSource
from src.core.data.simulated_data.data_loader import BuiltinDataLoader
from src.core.data.simulated_data.data_simulator import KLineSimulator
from src.core.data.simulated_data.realtime_simulator import RealtimeSimulator
from src.core.utils.logger import logger


class BuiltinDataSource(BaseDataSource):
    """内置数据源适配器 - 完全自包含，无外部依赖"""

    def __init__(self):
        """初始化内置数据源"""
        self.loader = BuiltinDataLoader()
        self.simulator = KLineSimulator()
        self.fetcher = RealtimeSimulator()
        self.compliant_mode = settings.HISTORY_DATA_SIMULATION_ENABLED

        logger.info(
            f"内置数据源已初始化（仿真模式: {self.compliant_mode}）"
        )

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """
        获取历史数据

        流程：
        1. 加载原始CSV数据
        2. 如果仿真模式开启，提取统计特征后生成仿真数据
        3. 如果仿真模式关闭（默认），直接返回原始数据
        4. 按时间范围切片返回
        """
        # 1. 加载原始数据
        raw_df = self.loader.load_data(symbol, frequency, start_time, end_time, fields)

        if raw_df.empty:
            logger.warning(f"未找到本地数据，生成模拟数据: {symbol}")
            return self.loader.generate_data(symbol, frequency)

        # 2. 仿真模式：对历史数据进行仿真加工
        if self.compliant_mode:
            logger.debug(f"仿真模式: 对 {symbol} 历史数据进行仿真加工")
            try:
                # 提取统计特征
                features = self.simulator.extract_features(raw_df)
                # 生成仿真数据（保持与原始数据相同行数）
                n_bars = len(raw_df)
                sim_df = self.simulator.generate_simulated_data(features, n_bars)
                # 保留原始日期索引
                if isinstance(raw_df.index, pd.DatetimeIndex):
                    sim_df.index = raw_df.index[:len(sim_df)]
                else:
                    sim_df.index = pd.date_range(
                        start=pd.Timestamp.now() - pd.Timedelta(days=len(sim_df)),
                        periods=len(sim_df),
                        freq='D'
                    )
                return sim_df
            except Exception as e:
                logger.error(f"仿真加工失败: {e}，返回原始数据")
                return raw_df

        # 3. 默认模式：直接返回原始数据
        return raw_df

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """
        获取实时行情（完全自包含，无网络请求）

        基于最后交易日数据生成仿真实时行情。
        不依赖任何外部API。
        """
        result = {}
        for symbol in symbols:
            try:
                tick_data = self.fetcher.get_quote(symbol)
                result[symbol] = tick_data
            except Exception as e:
                logger.error(f"生成仿真实时行情失败 {symbol}: {e}")
                result[symbol] = self._empty_quote(symbol)
        return result

    def check_health(self) -> bool:
        """健康检查（始终返回 True）"""
        return True

    def reconnect(self):
        """重新连接（无操作）"""
        logger.info("内置数据源重连中...")
        self.fetcher = RealtimeSimulator()

    def _empty_quote(self, symbol: str) -> Dict:
        """返回空行情数据"""
        from datetime import datetime
        return {
            'symbol': symbol,
            'price': 0,
            'open': 0,
            'high': 0,
            'low': 0,
            'volume': 0,
            'timestamp': datetime.now().isoformat(),
            'error': True
        }

