#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/ctp_adapter.py

"""
CTP 数据源适配器 - 支持多版本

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
    from vnpy_ctp.api import vnctptd as td_std
    _CTP_STD_AVAILABLE = True
except (ImportError, AttributeError):
    md_std = None
    td_std = None
    _CTP_STD_AVAILABLE = False

# 2. CTP 穿透式测试版（vnpy_ctptest）
try:
    from vnpy_ctptest.api import vnctpmd as md_test
    from vnpy_ctptest.api import vnctptd as td_test
    _CTP_TEST_AVAILABLE = True
except (ImportError, AttributeError):
    md_test = None
    td_test = None
    _CTP_TEST_AVAILABLE = False

# 3. CTP Mini 简化版（vnpy_mini）
try:
    from vnpy_mini.api import vnctpmd as md_mini
    from vnpy_mini.api import vnctptd as td_mini
    _CTP_MINI_AVAILABLE = True
except (ImportError, AttributeError):
    md_mini = None
    td_mini = None
    _CTP_MINI_AVAILABLE = False

# 检测可用版本
_CTP_AVAILABLE = _CTP_STD_AVAILABLE or _CTP_TEST_AVAILABLE or _CTP_MINI_AVAILABLE

if _CTP_STD_AVAILABLE:
    logger.debug("CTP 标准版 (vnpy_ctp) 可用")
if _CTP_TEST_AVAILABLE:
    logger.debug("CTP 穿透式测试版 (vnpy_ctptest) 可用")
if _CTP_MINI_AVAILABLE:
    logger.debug("CTP Mini 简化版 (vnpy_mini) 可用")

if not _CTP_AVAILABLE:
    logger.debug("CTP 不可用，请安装: pip install vnpy_ctp 或 vnpy_ctptest 或 vnpy_mini")


class CTPDataSource(BaseDataSource):
    """CTP 数据源适配器 - 支持多版本"""

    # CTP 版本类型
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

        # 选择 CTP 版本
        self._ctp_version = ctp_version or self._detect_version()
        self._api = None
        self._spi = None
        self._connected = False
        self._login_success = False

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

            # 等待登录完成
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
        """CTP 不提供历史数据"""
        logger.warning("CTP 数据源不提供历史数据，请使用内置数据源或其他数据源")
        return pd.DataFrame()

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """获取实时行情快照"""
        self._ensure_connected()

        with self._lock:
            result = {}
            for symbol in symbols:
                result[symbol] = self._latest_quotes.get(symbol)
            return result

    def subscribe(self, symbol: str, callback: Callable):
        """订阅实时行情"""
        self._ensure_connected()

        if symbol not in self._subscribers:
            self._subscribers[symbol] = []
        self._subscribers[symbol].append(callback)

        if self._connected and self._api:
            try:
                md_module = self._get_md_module()
                if md_module:
                    instrument = md_module.CThostFtdcSpecificInstrumentField()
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
        self._ensure_connected()


# ==================== CTP 回调处理类 ====================
class CTPMdSpi:
    """CTP 行情回调处理类（通用）"""

    def __init__(self, adapter, md_module):
        self.adapter = adapter
        self.md_module = md_module

    def OnFrontConnected(self):
        logger.info("CTP 行情前置连接成功")
        self.adapter._connected = True
        if self.md_module:
            req = self.md_module.CThostFtdcReqUserLoginField()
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
        self.adapter._latest_quotes[symbol] = quote

        if symbol in self.adapter._subscribers:
            for cb in self.adapter._subscribers[symbol]:
                try:
                    cb(quote)
                except Exception as e:
                    logger.error(f"CTP 行情回调执行失败: {e}")