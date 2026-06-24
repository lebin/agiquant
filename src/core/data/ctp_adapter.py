#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/ctp_adapter.py

"""
CTP 数据源适配器 - 支持多版本（仅实时行情，不提供历史数据）

支持版本：
1. vnpy_ctp: CTP 标准版（>=6.7.11）
2. vnpy_ctptest: CTP 穿透式测试版（>=6.7.2.1）
3. vnpy_mini: CTP Mini 简化版（>=1.6.3.3）

功能：
1. 实时行情订阅
2. 健康检查与重连

认证方式：
    user_id + password + broker_id

设计原则：
- 懒加载：仅在首次调用时初始化
- 启动时不做任何认证
- 自动检测可用的 CTP 版本
- CTP 不提供历史数据，仅提供实时行情
"""

import time
import threading
from typing import Dict, List, Optional, Callable
from datetime import datetime
import pandas as pd
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger

# ==================== 安全导入多版本 CTP ====================

# 1. CTP 标准版（vnpy_ctp）
try:
    from vnpy_ctp.api import vnctpmd as md_std
    _CTP_STD_AVAILABLE = True
except (ImportError, AttributeError):
    md_std = None
    _CTP_STD_AVAILABLE = False
    logger.debug("CTP 标准版 (vnpy_ctp) 不可用")

# 2. CTP 穿透式测试版（vnpy_ctptest）
try:
    from vnpy_ctptest.api import vnctpmd as md_test
    _CTP_TEST_AVAILABLE = True
except (ImportError, AttributeError):
    md_test = None
    _CTP_TEST_AVAILABLE = False
    logger.debug("CTP 穿透式测试版 (vnpy_ctptest) 不可用")

# 3. CTP Mini 简化版（vnpy_mini）
try:
    from vnpy_mini.api import vnctpmd as md_mini
    _CTP_MINI_AVAILABLE = True
except (ImportError, AttributeError):
    md_mini = None
    _CTP_MINI_AVAILABLE = False
    logger.debug("CTP Mini 简化版 (vnpy_mini) 不可用")

# 检测可用版本
_CTP_AVAILABLE = _CTP_STD_AVAILABLE or _CTP_TEST_AVAILABLE or _CTP_MINI_AVAILABLE

if not _CTP_AVAILABLE:
    logger.debug("CTP 不可用，请安装: pip install vnpy_ctp 或 vnpy_ctptest 或 vnpy_mini")


class CTPDataSource(BaseDataSource):
    """CTP 数据源适配器 - 支持多版本"""

    # CTP 版本类型常量
    CTP_STD = "standard"      # 标准版
    CTP_TEST = "test"         # 穿透式测试版
    CTP_MINI = "mini"         # Mini 简化版

    def __init__(self, config: Dict = None, ctp_version: str = None):
        """
        初始化 CTP 数据源

        Args:
            config: CTP 配置字典
                - md_address: 行情前置地址
                - broker_id: 经纪商代码
                - user_id: 用户ID
                - password: 密码
                - app_id: 应用ID（穿透式监管）
                - auth_code: 认证码（穿透式监管）
            ctp_version: CTP 版本（'standard', 'test', 'mini'）
                         如果为 None，自动选择可用版本
        """
        self.config = config or {}
        self._md_address = self.config.get('md_address')
        self._broker_id = self.config.get('broker_id', '')
        self._user_id = self.config.get('user_id', '')
        self._password = self.config.get('password', '')
        self._app_id = self.config.get('app_id', '')
        self._auth_code = self.config.get('auth_code', '')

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

        # 选择 CTP 版本
        self._ctp_version = ctp_version or self._detect_version()

        self._api = None
        self._spi = None
        self._connected = False
        self._login_success = False

        # 行情数据缓存
        self._latest_quotes: Dict[str, Dict] = {}
        self._subscribers: Dict[str, List[Callable]] = {}
        self._lock = threading.Lock()

        if not _CTP_AVAILABLE:
            logger.warning("CTP 不可用，请安装: pip install vnpy_ctp 或 vnpy_ctptest 或 vnpy_mini")

        logger.info(f"CTP 数据源使用版本: {self._ctp_version}")

    def _detect_version(self) -> str:
        """自动检测可用的 CTP 版本"""
        if _CTP_STD_AVAILABLE:
            return self.CTP_STD
        if _CTP_TEST_AVAILABLE:
            return self.CTP_TEST
        if _CTP_MINI_AVAILABLE:
            return self.CTP_MINI
        return self.CTP_STD  # 默认

    def _get_md_module(self):
        """获取行情模块"""
        if self._ctp_version == self.CTP_TEST and _CTP_TEST_AVAILABLE:
            return md_test
        if self._ctp_version == self.CTP_MINI and _CTP_MINI_AVAILABLE:
            return md_mini
        return md_std  # 默认标准版

    def _ensure_connected(self):
        """确保已连接（懒加载认证）"""
        if self._connected and self._login_success:
            return

        if not _CTP_AVAILABLE:
            raise RuntimeError("CTP 未安装，请执行: pip install vnpy_ctp 或 vnpy_ctptest 或 vnpy_mini")

        if not self._md_address:
            raise ValueError("CTP 行情前置地址未设置")

        try:
            md_module = self._get_md_module()
            if md_module is None:
                raise RuntimeError(f"CTP {self._ctp_version} 模块不可用")

            self._api = md_module.CThostFtdcMdApi.CreateFtdcMdApi()
            self._spi = CTPMdSpi(self, md_module)
            self._api.RegisterSpi(self._spi)
            self._api.RegisterFront(self._md_address)
            self._api.Init()

            # 等待登录完成（最多10秒）
            timeout = 10
            while not self._login_success and timeout > 0:
                time.sleep(1)
                timeout -= 1

            if self._login_success:
                logger.info(f"CTP 数据源连接成功 ({self._ctp_version}): {self._md_address}")
            else:
                logger.warning(f"CTP 数据源登录超时 ({self._ctp_version}): {self._md_address}")

        except Exception as e:
            self._connected = False
            self._login_success = False
            logger.error(f"CTP 数据源连接失败 ({self._ctp_version}): {e}")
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
                md_module = self._get_md_module()
                if md_module:
                    # 订阅行情
                    instrument = md_module.CThostFtdcSpecificInstrumentField()
                    instrument.InstrumentID = symbol
                    self._api.SubscribeMarketData([instrument], 1)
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


# ==================== CTP 回调处理类 ====================

class CTPMdSpi:
    """CTP 行情回调处理类（通用）"""

    def __init__(self, adapter: CTPDataSource, md_module):
        """
        初始化回调处理器

        Args:
            adapter: CTPDataSource 实例
            md_module: CTP 行情模块
        """
        self.adapter = adapter
        self.md_module = md_module

    def OnFrontConnected(self):
        """前置连接成功回调"""
        logger.info("CTP 行情前置连接成功")
        self.adapter._connected = True

        if self.md_module:
            # 构造登录请求
            req = self.md_module.CThostFtdcReqUserLoginField()
            req.BrokerID = self.adapter._broker_id
            req.UserID = self.adapter._user_id
            req.Password = self.adapter._password

            # 穿透式监管参数（如果配置了）
            if self.adapter._app_id and self.adapter._auth_code:
                req.UserProductInfo = self.adapter._app_id
                req.AuthCode = self.adapter._auth_code

            self.adapter._api.ReqUserLogin(req, 0)

    def OnFrontDisconnected(self, nReason: int):
        """前置断开连接回调"""
        logger.warning(f"CTP 行情前置断开: {nReason}")
        self.adapter._connected = False

    def OnRspUserLogin(self, pRspUserLogin, pRspInfo, nRequestID, bIsLast):
        """用户登录响应回调"""
        if pRspInfo and pRspInfo.ErrorID == 0:
            logger.info(f"CTP 行情登录成功: {pRspUserLogin.TradingDay}")
            self.adapter._login_success = True
        else:
            error_msg = pRspInfo.ErrorMsg if pRspInfo else "未知错误"
            logger.error(f"CTP 行情登录失败: {error_msg}")

    def OnRspSubMarketData(self, pSpecificInstrument, pRspInfo, nRequestID, bIsLast):
        """订阅行情响应回调"""
        if pRspInfo and pRspInfo.ErrorID == 0:
            instrument = pSpecificInstrument.InstrumentID if pSpecificInstrument else "未知"
            logger.debug(f"CTP 订阅行情成功: {instrument}")
        else:
            error_msg = pRspInfo.ErrorMsg if pRspInfo else "未知错误"
            logger.error(f"CTP 订阅行情失败: {error_msg}")

    def OnRspUnSubMarketData(self, pSpecificInstrument, pRspInfo, nRequestID, bIsLast):
        """取消订阅行情响应回调"""
        if pRspInfo and pRspInfo.ErrorID == 0:
            instrument = pSpecificInstrument.InstrumentID if pSpecificInstrument else "未知"
            logger.debug(f"CTP 取消订阅行情成功: {instrument}")
        else:
            error_msg = pRspInfo.ErrorMsg if pRspInfo else "未知错误"
            logger.error(f"CTP 取消订阅行情失败: {error_msg}")

    def OnRtnDepthMarketData(self, pDepthMarketData):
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