#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/ctp_adapter.py

"""
CTP 数据源适配器 - 仅依赖 vnpy_ctp
使用 vnpy_ctp.api 底层接口实现行情获取
"""

import time
import threading
from typing import Dict, List, Optional, Callable
from datetime import datetime
import pandas as pd
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger

# ==================== 安全导入 vnpy_ctp ====================
try:
    from vnpy_ctp.api import vnctpmd
    _CTP_AVAILABLE = True
except (ImportError, AttributeError) as e:
    vnctpmd = None
    _CTP_AVAILABLE = False
    logger.debug(f"vnpy_ctp 不可用: {e}")


class CTPMdSpi:
    """CTP 行情回调处理类（虚拟基类，仅在 CTP 可用时有效）"""

    def __init__(self, adapter):
        self.adapter = adapter

    def OnFrontConnected(self):
        logger.info("CTP 行情前置连接成功（模拟）")

    def OnFrontDisconnected(self, nReason: int):
        logger.warning(f"CTP 行情前置断开（模拟）: {nReason}")

    def OnRspUserLogin(self, pRspUserLogin, pRspInfo, nRequestID, bIsLast):
        logger.info("CTP 行情登录成功（模拟）")

    def OnRtnDepthMarketData(self, pDepthMarketData):
        pass


# ==================== 仅在 CTP 可用时定义真实 SPI 类 ====================
if _CTP_AVAILABLE and vnctpmd:

    class _CTPMdSpiImpl(vnctpmd.CThostFtdcMdSpi):
        """CTP 行情回调处理类（真实实现）"""

        def __init__(self, adapter):
            super().__init__()
            self.adapter = adapter

        def OnFrontConnected(self):
            logger.info("CTP 行情前置连接成功")
            self.adapter._connected = True
            req = vnctpmd.CThostFtdcReqUserLoginField()
            req.BrokerID = self.adapter._broker_id
            req.UserID = self.adapter._user_id
            req.Password = self.adapter._password
            self.adapter._api.ReqUserLogin(req, 0)

        def OnFrontDisconnected(self, nReason: int):
            logger.warning(f"CTP 行情前置断开: {nReason}")
            self.adapter._connected = False

        def OnRspUserLogin(self, pRspUserLogin, pRspInfo, nRequestID, bIsLast):
            if pRspInfo and pRspInfo.ErrorID == 0:
                logger.info(f"CTP 行情登录成功: {pRspUserLogin.TradingDay}")
                self.adapter._login_success = True
            else:
                logger.error(f"CTP 行情登录失败: {pRspInfo.ErrorMsg if pRspInfo else '未知错误'}")

        def OnRspSubMarketData(self, pSpecificInstrument, pRspInfo, nRequestID, bIsLast):
            if pRspInfo and pRspInfo.ErrorID == 0:
                logger.debug(f"CTP 订阅行情成功: {pSpecificInstrument.InstrumentID}")

        def OnRtnDepthMarketData(self, pDepthMarketData):
            if not pDepthMarketData:
                return
            symbol = pDepthMarketData.InstrumentID
            quote = {
                'symbol': symbol,
                'last_price': pDepthMarketData.LastPrice,
                'bid_price': pDepthMarketData.BidPrice1,
                'ask_price': pDepthMarketData.AskPrice1,
                'volume': pDepthMarketData.Volume,
                'open_interest': pDepthMarketData.OpenInterest,
                'high': pDepthMarketData.HighestPrice,
                'low': pDepthMarketData.LowestPrice,
                'open': pDepthMarketData.OpenPrice,
                'close': pDepthMarketData.ClosePrice,
                'datetime': pDepthMarketData.UpdateTime,
                'timestamp': datetime.now().isoformat()
            }
            self.adapter._on_quote(symbol, quote)

    CTPMdSpi = _CTPMdSpiImpl


class CTPDataSource(BaseDataSource):
    """CTP 数据源适配器 - 使用 vnpy_ctp.api"""

    def __init__(self, config: Dict = None):
        """
        初始化 CTP 数据源

        config 必须包含:
            - md_address: 行情前置地址 (如: tcp://180.168.146.187:10110)
            - broker_id: 经纪商代码
            - user_id: 用户ID
            - password: 密码
        """
        self.config = config or {}
        self._md_address = self.config.get('md_address')
        self._broker_id = self.config.get('broker_id', '')
        self._user_id = self.config.get('user_id', '')
        self._password = self.config.get('password', '')
        self._app_id = self.config.get('app_id', '')
        self._auth_code = self.config.get('auth_code', '')

        self._api = None
        self._spi = None
        self._connected = False
        self._login_success = False

        self._latest_quotes: Dict[str, Dict] = {}
        self._subscribers: Dict[str, List[Callable]] = {}
        self._lock = threading.Lock()

        self._connect()

    def _connect(self):
        """建立行情连接"""
        if not _CTP_AVAILABLE or vnctpmd is None:
            logger.warning("CTP 不可用，跳过连接")
            return

        try:
            self._api = vnctpmd.CThostFtdcMdApi.CreateFtdcMdApi()
            self._spi = CTPMdSpi(self)
            self._api.RegisterSpi(self._spi)
            self._api.RegisterFront(self._md_address)
            self._api.Init()

            # 等待登录完成
            timeout = 10
            while not self._login_success and timeout > 0:
                time.sleep(1)
                timeout -= 1

            if self._login_success:
                logger.info(f"CTP 数据源连接成功: {self._md_address}")
            else:
                logger.warning(f"CTP 数据源登录超时: {self._md_address}")

        except Exception as e:
            logger.error(f"CTP 数据源连接失败: {e}")
            self._connected = False

    def _on_quote(self, symbol: str, quote: Dict):
        """处理行情推送"""
        with self._lock:
            self._latest_quotes[symbol] = quote
        if symbol in self._subscribers:
            for cb in self._subscribers[symbol]:
                try:
                    cb(quote)
                except Exception as e:
                    logger.error(f"CTP 行情回调执行失败: {e}")

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """CTP 不提供历史数据"""
        logger.warning("CTP 数据源不提供历史数据，请使用内置数据源或其他数据源")
        return pd.DataFrame()

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """获取实时行情快照"""
        with self._lock:
            result = {}
            for symbol in symbols:
                result[symbol] = self._latest_quotes.get(symbol)
            return result

    def subscribe(self, symbol: str, callback: Callable):
        """订阅实时行情"""
        if symbol not in self._subscribers:
            self._subscribers[symbol] = []
        self._subscribers[symbol].append(callback)

        if self._connected and self._api and _CTP_AVAILABLE:
            try:
                instrument = vnctpmd.CThostFtdcSpecificInstrumentField()
                instrument.InstrumentID = symbol
                self._api.SubscribeMarketData([instrument], 1)
                logger.debug(f"CTP 订阅行情: {symbol}")
            except Exception as e:
                logger.error(f"CTP 订阅行情失败 {symbol}: {e}")

    def unsubscribe(self, symbol: str, callback: Optional[Callable] = None):
        """取消订阅"""
        if symbol not in self._subscribers:
            return
        if callback:
            self._subscribers[symbol] = [cb for cb in self._subscribers[symbol] if cb != callback]
        else:
            self._subscribers[symbol] = []

    def check_health(self) -> bool:
        """健康检查"""
        return self._connected and self._login_success

    def reconnect(self):
        """重新连接"""
        logger.info("CTP 数据源主动重连中...")
        self._connected = False
        self._login_success = False
        if self._api:
            try:
                self._api.Release()
            except Exception:
                pass
        self._connect()