#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/ctp_executor.py

"""
CTP 交易执行器（期货 - 支持多版本）

支持版本：
1. vnpy_ctp: CTP 标准版（>=6.7.11）
2. vnpy_ctptest: CTP 穿透式测试版（>=6.7.2.1）
3. vnpy_mini: CTP Mini 简化版（>=1.6.3.3）

功能：
1. 下单（期货）
2. 撤单
3. 获取持仓
4. 获取账户资金信息

认证方式：
    user_id + password + broker_id

设计原则：
- 懒加载：仅在首次调用时初始化
- 启动时不做任何认证
- 自动检测可用的 CTP 版本
"""

import threading
import time
import uuid
from typing import Dict, Optional, List
from datetime import datetime
import pandas as pd
from src.core.execution.base_executor import BaseExecutor
from src.core.utils.logger import logger

# ==================== 安全导入多版本 CTP ====================

# 1. CTP 标准版（vnpy_ctp）
try:
    from vnpy_ctp.api import vnctptd as td_std
    _CTP_STD_AVAILABLE = True
except (ImportError, AttributeError):
    td_std = None
    _CTP_STD_AVAILABLE = False
    logger.debug("CTP 标准版 (vnpy_ctp) 不可用")

# 2. CTP 穿透式测试版（vnpy_ctptest）
try:
    from vnpy_ctptest.api import vnctptd as td_test
    _CTP_TEST_AVAILABLE = True
except (ImportError, AttributeError):
    td_test = None
    _CTP_TEST_AVAILABLE = False
    logger.debug("CTP 穿透式测试版 (vnpy_ctptest) 不可用")

# 3. CTP Mini 简化版（vnpy_mini）
try:
    from vnpy_mini.api import vnctptd as td_mini
    _CTP_MINI_AVAILABLE = True
except (ImportError, AttributeError):
    td_mini = None
    _CTP_MINI_AVAILABLE = False
    logger.debug("CTP Mini 简化版 (vnpy_mini) 不可用")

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


class CTPExecutor(BaseExecutor):
    """CTP 交易执行器（期货 - 支持多版本）"""

    # CTP 版本类型
    CTP_STD = "standard"      # 标准版
    CTP_TEST = "test"         # 穿透式测试版
    CTP_MINI = "mini"         # Mini 简化版

    def __init__(self, config: Dict = None, ctp_version: str = None):
        """
        初始化 CTP 执行器

        Args:
            config: CTP 配置字典
                - td_address: 交易前置地址
                - broker_id: 经纪商代码
                - user_id: 用户ID
                - password: 密码
                - app_id: 应用ID（穿透式监管）
                - auth_code: 认证码（穿透式监管）
            ctp_version: CTP 版本（'standard', 'test', 'mini'）
                         如果为 None，自动选择可用版本
        """
        self.config = config or {}
        self._td_address = self.config.get('td_address')
        self._broker_id = self.config.get('broker_id', '')
        self._user_id = self.config.get('user_id', '')
        self._password = self.config.get('password', '')
        self._app_id = self.config.get('app_id', '')
        self._auth_code = self.config.get('auth_code', '')

        # 从环境变量读取配置（如果未传入）
        if not self._td_address:
            from src.config.settings import settings
            self._td_address = getattr(settings, 'CTP_TD_ADDRESS', '')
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
        self._trading_day = ''

        # 缓存
        self._account_info: Dict = {}
        self._positions_cache: List[Dict] = []

        if not _CTP_AVAILABLE:
            logger.warning("CTP 不可用，请安装: pip install vnpy_ctp 或 vnpy_ctptest 或 vnpy_mini")

        logger.info(f"CTP 执行器使用版本: {self._ctp_version}")

    def _detect_version(self) -> str:
        """自动检测可用的 CTP 版本"""
        if _CTP_STD_AVAILABLE:
            return self.CTP_STD
        if _CTP_TEST_AVAILABLE:
            return self.CTP_TEST
        if _CTP_MINI_AVAILABLE:
            return self.CTP_MINI
        return self.CTP_STD  # 默认

    def _get_td_module(self):
        """获取交易模块"""
        if self._ctp_version == self.CTP_TEST and _CTP_TEST_AVAILABLE:
            return td_test
        if self._ctp_version == self.CTP_MINI and _CTP_MINI_AVAILABLE:
            return td_mini
        return td_std  # 默认标准版

    def _ensure_connected(self):
        """确保已连接（懒加载认证）"""
        if self._connected and self._login_success:
            return

        if not _CTP_AVAILABLE:
            raise RuntimeError("CTP 未安装，请执行: pip install vnpy_ctp 或 vnpy_ctptest 或 vnpy_mini")

        if not self._td_address:
            raise ValueError("CTP 交易前置地址未设置")

        try:
            td_module = self._get_td_module()
            if td_module is None:
                raise RuntimeError(f"CTP {self._ctp_version} 模块不可用")

            self._api = td_module.CThostFtdcTraderApi.CreateFtdcTraderApi()
            self._spi = CTPTdSpi(self, td_module)
            self._api.RegisterSpi(self._spi)
            self._api.SubscribePrivateTopic(td_module.THOST_TERT_QUICK)
            self._api.SubscribePublicTopic(td_module.THOST_TERT_QUICK)
            self._api.RegisterFront(self._td_address)
            self._api.Init()

            # 等待登录完成
            timeout = 10
            while not self._login_success and timeout > 0:
                time.sleep(1)
                timeout -= 1

            if self._login_success:
                logger.info(f"CTP 交易连接成功 ({self._ctp_version}): {self._td_address}")
            else:
                logger.warning(f"CTP 交易登录超时 ({self._ctp_version}): {self._td_address}")

        except Exception as e:
            self._connected = False
            self._login_success = False
            logger.error(f"CTP 交易连接失败 ({self._ctp_version}): {e}")
            raise RuntimeError(f"CTP 连接失败: {e}")

    def order_stock(self, account: str, stock_code: str, order_type: str,
                   order_volume: int, price: float = 0) -> Dict:
        """下单（期货）"""
        if not _CTP_AVAILABLE:
            return {'status': 'failed', 'error': 'CTP 未安装'}

        self._ensure_connected()

        try:
            td_module = self._get_td_module()
            if td_module is None:
                return {'status': 'failed', 'error': f'CTP {self._ctp_version} 模块不可用'}

            req = td_module.CThostFtdcInputOrderField()
            req.BrokerID = self._broker_id
            req.InvestorID = self._user_id
            req.InstrumentID = stock_code
            req.OrderRef = str(uuid.uuid4())[:8]
            req.Direction = td_module.THOST_FTDC_D_Buy
            req.CombOffsetFlag = td_module.THOST_FTDC_OF_Open
            req.CombHedgeFlag = td_module.THOST_FTDC_HF_Speculation
            req.LimitPrice = price if order_type == 'limit' else 0
            req.VolumeTotalOriginal = order_volume
            req.OrderPriceType = td_module.THOST_FTDC_OPT_LimitPrice if order_type == 'limit' else td_module.THOST_FTDC_OPT_AnyPrice
            req.TimeCondition = td_module.THOST_FTDC_TC_GFD
            req.VolumeCondition = td_module.THOST_FTDC_VC_AV
            req.MinVolume = 1
            req.ContingentCondition = td_module.THOST_FTDC_CC_Immediately
            req.StopPrice = 0
            req.ForceCloseReason = td_module.THOST_FTDC_FCC_NotForceClose
            req.IsAutoSuspend = 0
            req.BusinessUnit = ''
            req.RequestID = 0
            req.UserForceClose = 0
            req.IsSwapOrder = 0

            self._api.ReqOrderInsert(req, 0)

            return {
                'order_id': req.OrderRef,
                'status': 'submitted',
                'symbol': stock_code,
                'order_volume': order_volume,
                'price': price
            }

        except Exception as e:
            logger.error(f"CTP 下单失败: {e}")
            return {'status': 'failed', 'error': str(e)}

    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        if not _CTP_AVAILABLE:
            return False

        self._ensure_connected()

        try:
            td_module = self._get_td_module()
            if td_module is None:
                return False

            req = td_module.CThostFtdcInputOrderActionField()
            req.BrokerID = self._broker_id
            req.InvestorID = self._user_id
            req.OrderRef = order_id
            req.OrderActionRef = 0
            req.RequestID = 0
            self._api.ReqOrderAction(req, 0)
            logger.info(f"CTP 撤单请求已发送: {order_id}")
            return True
        except Exception as e:
            logger.error(f"CTP 撤单失败: {e}")
            return False

    def get_positions(self) -> pd.DataFrame:
        """获取持仓"""
        if not _CTP_AVAILABLE:
            return pd.DataFrame()

        self._ensure_connected()

        self._positions_cache = []
        try:
            td_module = self._get_td_module()
            if td_module is None:
                return pd.DataFrame()

            req = td_module.CThostFtdcQryInvestorPositionField()
            req.BrokerID = self._broker_id
            req.InvestorID = self._user_id
            self._api.ReqQryInvestorPosition(req, 0)
            time.sleep(0.5)
        except Exception as e:
            logger.error(f"CTP 查询持仓失败: {e}")

        return pd.DataFrame(self._positions_cache)

    def get_account_info(self) -> Dict:
        """获取账户资金信息"""
        if not _CTP_AVAILABLE:
            return {}

        self._ensure_connected()

        self._account_info = {}
        try:
            td_module = self._get_td_module()
            if td_module is None:
                return {}

            req = td_module.CThostFtdcQryTradingAccountField()
            req.BrokerID = self._broker_id
            req.InvestorID = self._user_id
            self._api.ReqQryTradingAccount(req, 0)
            time.sleep(0.5)
        except Exception as e:
            logger.error(f"CTP 查询资金失败: {e}")

        return self._account_info

    def get_trading_day(self) -> str:
        """获取当前交易日"""
        return self._trading_day

    def reconnect(self):
        """重新连接"""
        logger.info("CTP 交易主动重连中...")
        self._connected = False
        self._login_success = False
        if self._api:
            try:
                self._api.Release()
            except Exception:
                pass
        self._ensure_connected()


# ==================== CTP 交易回调处理类 ====================
class CTPTdSpi:
    """CTP 交易回调处理类（通用）"""

    def __init__(self, executor: CTPExecutor, td_module):
        self.executor = executor
        self.td_module = td_module

    def OnFrontConnected(self):
        logger.info("CTP 交易前置连接成功")
        self.executor._connected = True
        if self.td_module:
            req = self.td_module.CThostFtdcReqUserLoginField()
            req.BrokerID = self.executor._broker_id
            req.UserID = self.executor._user_id
            req.Password = self.executor._password

            # 穿透式监管参数（如果配置了）
            if self.executor._app_id and self.executor._auth_code:
                req.UserProductInfo = self.executor._app_id
                req.AuthCode = self.executor._auth_code

            self.executor._api.ReqUserLogin(req, 0)

    def OnFrontDisconnected(self, nReason: int):
        logger.warning(f"CTP 交易前置断开: {nReason}")
        self.executor._connected = False

    def OnRspUserLogin(self, pRspUserLogin, pRspInfo, nRequestID, bIsLast):
        if pRspInfo and pRspInfo.ErrorID == 0:
            logger.info(f"CTP 交易登录成功: {pRspUserLogin.TradingDay}")
            self.executor._login_success = True
            self.executor._trading_day = pRspUserLogin.TradingDay
        else:
            error_msg = pRspInfo.ErrorMsg if pRspInfo else "未知错误"
            logger.error(f"CTP 交易登录失败: {error_msg}")

    def OnRspOrderInsert(self, pInputOrder, pRspInfo, nRequestID, bIsLast):
        if pRspInfo and pRspInfo.ErrorID == 0:
            logger.info(f"CTP 下单成功: {pInputOrder.OrderRef}")
        else:
            error_msg = pRspInfo.ErrorMsg if pRspInfo else "未知错误"
            logger.error(f"CTP 下单失败: {error_msg}")

    def OnRtnOrder(self, pOrder):
        if not pOrder:
            return
        logger.debug(f"CTP 报单回报: {pOrder.OrderRef} Status={pOrder.OrderStatus}")

    def OnRtnTrade(self, pTrade):
        if not pTrade:
            return
        logger.info(f"CTP 成交回报: {pTrade.OrderRef} {pTrade.Volume}手 @ {pTrade.Price}")

    def OnRspQryTradingAccount(self, pTradingAccount, pRspInfo, nRequestID, bIsLast):
        if pTradingAccount and pRspInfo and pRspInfo.ErrorID == 0:
            self.executor._account_info = {
                'balance': pTradingAccount.Balance,
                'available': pTradingAccount.Available,
                'margin': pTradingAccount.CurrMargin,
                'frozen': pTradingAccount.FrozenMargin,
            }

    def OnRspQryInvestorPosition(self, pPosition, pRspInfo, nRequestID, bIsLast):
        if pPosition and pRspInfo and pRspInfo.ErrorID == 0:
            self.executor._positions_cache.append({
                'symbol': pPosition.InstrumentID,
                'direction': 'long' if pPosition.PosiDirection == '1' else 'short',
                'quantity': pPosition.Position,
                'avg_price': pPosition.OpenCost / (pPosition.Position or 1),
                'today_position': pPosition.TodayPosition,
                'yd_position': pPosition.YdPosition,
            })