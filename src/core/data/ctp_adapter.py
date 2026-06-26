#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/ctp_adapter.py

"""
CTP 行情数据源适配器（仅实时行情，不提供历史数据）

支持: openctp-ctp >= 6.7.11 (SWIG 标准 CTP 行情 API)

功能：
1. 实时行情订阅
2. 健康检查与重连

认证方式：
    user_id + password + broker_id
    （行情通道通常不严格校验用户名密码）

设计原则：
- 懒加载：仅在首次调用时初始化
- 启动时不做任何认证
- CTP 不提供历史数据，仅提供实时行情
"""

import time
import threading
from typing import Dict, List, Optional, Callable
from datetime import datetime
import pandas as pd
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger

# ==================== 安全导入 openctp_ctp 行情模块 ====================

_CTP_AVAILABLE = False
_md_api = None

try:
    from openctp_ctp import thostmduserapi as _md_api
    _CTP_AVAILABLE = True
    logger.debug("openctp-ctp 行情接口可用")
except (ImportError, AttributeError) as e:
    _md_api = None
    _CTP_AVAILABLE = False
    logger.debug(f"openctp-ctp 不可用: {e}")

if not _CTP_AVAILABLE:
    logger.debug("CTP 行情不可用, 请安装: pip install openctp-ctp")


class CTPDataSource(BaseDataSource):
    """CTP 行情数据源适配器 - openctp-ctp >= 6.7.11"""

    def __init__(self, config: Dict = None):
        """
        初始化 CTP 行情数据源

        Args:
            config: CTP 配置字典
                - md_address: 行情前置地址
                - broker_id: 经纪商代码
                - user_id: 用户ID
                - password: 密码
        """
        self.config = config or {}
        self._md_address = self.config.get('md_address')
        self._broker_id = self.config.get('broker_id', '')
        self._user_id = self.config.get('user_id', '')
        self._password = self.config.get('password', '')

        # 从环境变量读取配置（如果未传入）
        if not self._md_address:
            from src.config.settings import settings
            self._md_address = getattr(settings, 'CTP_MD_ADDRESS', '')
        if not self._broker_id:
            from src.config.settings import settings
            self._broker_id = getattr(settings, 'CTP_BROKER_ID', '')
        if not self._user_id:
            from src.config.settings import settings
            self._user_id = getattr(settings, 'CTP_USER_ID', '')
        if not self._password:
            from src.config.settings import settings
            self._password = getattr(settings, 'CTP_PASSWORD', '')

        self._api = None
        self._spi = None
        self._connected = False
        self._login_success = False

        # 同步信号量（登录完成后释放）
        self._semaphore: Optional[threading.Semaphore] = None

        # 行情数据缓存
        self._latest_quotes: Dict[str, Dict] = {}
        self._subscribers: Dict[str, List[Callable]] = {}
        self._lock = threading.Lock()

        if not _CTP_AVAILABLE:
            logger.warning("CTP 行情不可用, 请安装: pip install openctp-ctp")

    def _ensure_connected(self):
        """确保已连接（懒加载认证）"""
        if self._connected and self._login_success:
            return

        if not _CTP_AVAILABLE:
            raise RuntimeError("CTP 未安装, 请执行: pip install openctp-ctp")

        if not self._md_address:
            raise ValueError("CTP 行情前置地址未设置")

        try:
            # 1. 创建 MdApi 实例
            self._api = _md_api.CThostFtdcMdApi.CreateFtdcMdApi()

            # 2. 创建 SPI 并注册
            self._spi = _CTPMdSpi(self)
            self._api.RegisterSpi(self._spi)

            # 3. 注册行情前置地址
            self._api.RegisterFront(self._md_address)

            # 4. 初始化连接（异步，回调驱动）
            self._semaphore = threading.Semaphore(0)
            self._api.Init()

            # 等待登录完成（最多10秒）
            timeout = 10
            acquired = self._semaphore.acquire(timeout=timeout)

            if self._login_success:
                logger.info(f"CTP 行情连接成功: {self._md_address}")
            elif not acquired:
                logger.warning(f"CTP 行情登录超时 ({timeout}s): {self._md_address}")
            else:
                logger.warning(f"CTP 行情登录状态异常: {self._md_address}")

        except Exception as e:
            self._connected = False
            self._login_success = False
            logger.error(f"CTP 行情连接失败: {e}")
            raise RuntimeError(f"CTP 连接失败: {e}")

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """
        CTP 不提供历史数据

        Returns:
            空 DataFrame
        """
        logger.warning("CTP 数据源不提供历史数据，请使用模拟数据源或其他数据源")
        return pd.DataFrame()

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """
        获取实时行情快照

        Args:
            symbols: 品种代码列表

        Returns:
            {symbol: quote_data}
        """
        self._ensure_connected()

        with self._lock:
            result = {}
            for symbol in symbols:
                if symbol in self._latest_quotes:
                    result[symbol] = self._latest_quotes[symbol].copy()
                else:
                    result[symbol] = None
            return result

    def subscribe(self, symbol: str, callback: Callable):
        """
        订阅实时行情

        Args:
            symbol: 品种代码
            callback: 回调函数，接收行情数据作为参数
        """
        self._ensure_connected()

        if symbol not in self._subscribers:
            self._subscribers[symbol] = []
        self._subscribers[symbol].append(callback)

        if self._connected and self._api:
            try:
                # openctp-ctp SubscribeMarketData 直接传合约ID列表
                self._api.SubscribeMarketData(
                    [symbol.encode('utf-8')], 1
                )
                logger.debug(f"CTP 订阅行情: {symbol}")
            except Exception as e:
                logger.error(f"CTP 订阅行情失败 {symbol}: {e}")

    def unsubscribe(self, symbol: str, callback: Optional[Callable] = None):
        """
        取消订阅

        Args:
            symbol: 品种代码
            callback: 要取消的回调函数，如果为 None 则取消所有
        """
        if symbol not in self._subscribers:
            return

        if callback:
            self._subscribers[symbol] = [cb for cb in self._subscribers[symbol] if cb != callback]
        else:
            self._subscribers[symbol] = []

        logger.debug(f"CTP 取消订阅: {symbol}")

    def check_health(self) -> bool:
        """健康检查"""
        return self._connected and self._login_success

    def reconnect(self):
        """重新连接"""
        logger.info("CTP 数据源主动重连中...")
        self._connected = False
        self._login_success = False

        # 释放旧API
        if self._api:
            try:
                self._api.Release()
            except Exception:
                pass
            self._api = None

        self._ensure_connected()


# ==================== CTP 行情回调 SPI ====================

class _CTPMdSpi(_md_api.CThostFtdcMdSpi if _md_api else object):
    """CTP 行情回调 SPI（标准 SPI 模式）"""

    def __init__(self, adapter: CTPDataSource):
        if _md_api:
            super().__init__()
        self.adapter = adapter

    def OnFrontConnected(self) -> None:
        """前置连接成功回调"""
        logger.info("CTP 行情前置连接成功")
        self.adapter._connected = True

        # 构造登录请求
        req = _md_api.CThostFtdcReqUserLoginField()
        req.BrokerID = self.adapter._broker_id
        req.UserID = self.adapter._user_id
        req.Password = self.adapter._password

        self.adapter._api.ReqUserLogin(req, 0)

    def OnFrontDisconnected(self, nReason: int) -> None:
        """前置断开连接回调"""
        logger.warning(f"CTP 行情前置断开: reason={nReason}")
        self.adapter._connected = False

    def OnRspUserLogin(self, pRspUserLogin, pRspInfo, nRequestID, bIsLast) -> None:
        """用户登录响应回调"""
        if pRspInfo and pRspInfo.ErrorID != 0:
            logger.error(f"CTP 行情登录失败: [{pRspInfo.ErrorID}] {pRspInfo.ErrorMsg}")
        else:
            logger.info(f"CTP 行情登录成功: TradingDay={pRspUserLogin.TradingDay}")
            self.adapter._login_success = True
            # 释放信号量，通知主线程登录完成
            self.adapter._semaphore.release()

    def OnRspSubMarketData(self, pSpecificInstrument, pRspInfo, nRequestID, bIsLast) -> None:
        """订阅行情响应回调"""
        if pRspInfo and pRspInfo.ErrorID != 0:
            logger.error(f"CTP 订阅行情失败: [{pRspInfo.ErrorID}] {pRspInfo.ErrorMsg}")
        else:
            instrument = pSpecificInstrument.InstrumentID if pSpecificInstrument else "未知"
            logger.debug(f"CTP 订阅行情成功: {instrument}")

    def OnRspUnSubMarketData(self, pSpecificInstrument, pRspInfo, nRequestID, bIsLast) -> None:
        """取消订阅行情响应回调"""
        if pRspInfo and pRspInfo.ErrorID != 0:
            logger.error(f"CTP 取消订阅行情失败: [{pRspInfo.ErrorID}] {pRspInfo.ErrorMsg}")
        else:
            instrument = pSpecificInstrument.InstrumentID if pSpecificInstrument else "未知"
            logger.debug(f"CTP 取消订阅行情成功: {instrument}")

    def OnRtnDepthMarketData(self, pDepthMarketData) -> None:
        """
        深度行情数据推送回调

        当订阅的品种有行情更新时，此方法被调用。
        解析行情数据并通知所有订阅者。
        """
        if not pDepthMarketData:
            return

        symbol = pDepthMarketData.InstrumentID

        # 解析行情数据
        quote = {
            'symbol': symbol,
            'last_price': pDepthMarketData.LastPrice,
            'bid_price': pDepthMarketData.BidPrice1,
            'ask_price': pDepthMarketData.AskPrice1,
            'bid_volume': pDepthMarketData.BidVolume1,
            'ask_volume': pDepthMarketData.AskVolume1,
            'volume': pDepthMarketData.Volume,
            'open_interest': pDepthMarketData.OpenInterest,
            'high': pDepthMarketData.HighestPrice,
            'low': pDepthMarketData.LowestPrice,
            'open': pDepthMarketData.OpenPrice,
            'close': pDepthMarketData.ClosePrice,
            'upper_limit': pDepthMarketData.UpperLimitPrice,
            'lower_limit': pDepthMarketData.LowerLimitPrice,
            'datetime': f"{pDepthMarketData.UpdateTime}.{pDepthMarketData.UpdateMillisec}",
            'timestamp': datetime.now().isoformat(),
            'error': False
        }

        # 更新缓存
        with self.adapter._lock:
            self.adapter._latest_quotes[symbol] = quote

        # 通知所有订阅者
        if symbol in self.adapter._subscribers:
            for callback in self.adapter._subscribers[symbol]:
                try:
                    callback(quote)
                except Exception as e:
                    logger.error(f"CTP 行情回调执行失败: {e}")