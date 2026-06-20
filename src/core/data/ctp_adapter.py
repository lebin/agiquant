#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/ctp_adapter.py

"""
CTP 数据源适配器 - 仅依赖 vnpy_ctp
使用 vnpy_ctp.api 底层接口实现行情获取
"""

import threading
import time
from typing import Dict, List, Optional, Callable
from datetime import datetime
import pandas as pd
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger

try:
    from vnpy_ctp.api import vnctpmd
except ImportError:
    raise ImportError("请安装 vnpy_ctp: pip install vnpy_ctp")


class CTPMdSpi(vnctpmd.CThostFtdcMdSpi):
    """CTP 行情回调处理类"""

    def __init__(self, adapter: 'CTPDataSource'):
        super().__init__()
        self.adapter = adapter

    def OnFrontConnected(self):
        """前置连接成功"""
        logger.info("CTP 行情前置连接成功")
        self.adapter._connected = True
        # 登录
        req = vnctpmd.CThostFtdcReqUserLoginField()
        req.BrokerID = self.adapter.config.get('broker_id', '')
        req.UserID = self.adapter.config.get('user_id', '')
        req.Password = self.adapter.config.get('password', '')
        self.adapter._api.ReqUserLogin(req, 0)

    def OnFrontDisconnected(self, nReason: int):
        """前置断开连接"""
        logger.warning(f"CTP 行情前置断开: {nReason}")
        self.adapter._connected = False

    def OnRspUserLogin(self, pRspUserLogin, pRspInfo, nRequestID, bIsLast):
        """登录响应"""
        if pRspInfo and pRspInfo.ErrorID == 0:
            logger.info(f"CTP 行情登录成功: {pRspUserLogin.TradingDay}")
            self.adapter._login_success = True
        else:
            logger.error(f"CTP 行情登录失败: {pRspInfo.ErrorMsg if pRspInfo else '未知错误'}")

    def OnRspSubMarketData(self, pSpecificInstrument, pRspInfo, nRequestID, bIsLast):
        """订阅行情响应"""
        if pRspInfo and pRspInfo.ErrorID == 0:
            logger.debug(f"CTP 订阅行情成功: {pSpecificInstrument.InstrumentID}")

    def OnRtnDepthMarketData(self, pDepthMarketData):
        """深度行情推送"""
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


class CTPDataSource(BaseDataSource):
    """CTP 数据源适配器 - 使用 vnpy_ctp.api"""

    def __init__(self, config: Dict):
        """
        初始化 CTP 数据源

        config 必须包含:
            - md_address: 行情前置地址 (如: tcp://180.168.146.187:10110)
            - broker_id: 经纪商代码
            - user_id: 用户ID
            - password: 密码

        config 可选包含:
            - app_id: 应用ID（穿透式监管）
            - auth_code: 认证码（穿透式监管）
        """
        self.config = config
        self._md_address = config.get('md_address')
        self._broker_id = config.get('broker_id')
        self._user_id = config.get('user_id')
        self._password = config.get('password')
        self._app_id = config.get('app_id', '')
        self._auth_code = config.get('auth_code', '')

        self._api: Optional[vnctpmd.CThostFtdcMdApi] = None
        self._spi: Optional[CTPMdSpi] = None
        self._connected = False
        self._login_success = False

        # 行情缓存
        self._latest_quotes: Dict[str, Dict] = {}
        self._subscribers: Dict[str, List[Callable]] = {}

        self._connect()

    def _connect(self):
        """建立行情连接"""
        try:
            # 创建API实例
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
        """CTP 不提供历史数据，返回空 DataFrame"""
        logger.warning("CTP 数据源不提供历史数据，请使用内置数据源或其他数据源")
        return pd.DataFrame()

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """获取实时行情快照"""
        result = {}
        for symbol in symbols:
            result[symbol] = self._latest_quotes.get(symbol)
        return result

    def subscribe(self, symbol: str, callback: Callable):
        """订阅实时行情"""
        if symbol not in self._subscribers:
            self._subscribers[symbol] = []
        self._subscribers[symbol].append(callback)

        # 通过 CTP API 订阅
        if self._connected and self._api:
            instrument = vnctpmd.CThostFtdcSpecificInstrumentField()
            instrument.InstrumentID = symbol
            self._api.SubscribeMarketData([instrument], 1)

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
            self._api.Release()
        self._connect()