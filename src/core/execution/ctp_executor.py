#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/ctp_executor.py

"""
CTP 交易执行器（期货 - 穿透式监管）
使用 vnpy_ctp 实现交易功能
vnpy_ctp 是 vnpy 官方的 CTP 接口封装
"""

import threading
import time
import uuid
from typing import Dict, Optional, List
from datetime import datetime
import pandas as pd
from src.core.execution.base_executor import BaseExecutor
from src.core.utils.logger import logger

# ==================== 安全导入 vnpy_ctp ====================
try:
    from vnpy_ctp.api import vnctptd
    _CTP_AVAILABLE = True
except (ImportError, AttributeError) as e:
    vnctptd = None
    _CTP_AVAILABLE = False
    logger.debug(f"vnpy_ctp 不可用: {e}")


class CTPTdSpi:
    """CTP 交易回调处理类（虚拟基类）"""

    def __init__(self, executor):
        self.executor = executor

    def OnFrontConnected(self):
        logger.info("CTP 交易前置连接成功（模拟）")

    def OnFrontDisconnected(self, nReason: int):
        logger.warning(f"CTP 交易前置断开（模拟）: {nReason}")

    def OnRspUserLogin(self, pRspUserLogin, pRspInfo, nRequestID, bIsLast):
        logger.info("CTP 交易登录成功（模拟）")

    def OnRspOrderInsert(self, pInputOrder, pRspInfo, nRequestID, bIsLast):
        logger.info("CTP 下单成功（模拟）")

    def OnRtnOrder(self, pOrder):
        pass

    def OnRtnTrade(self, pTrade):
        pass


# ==================== 仅在 CTP 可用时定义真实 SPI 类 ====================
if _CTP_AVAILABLE and vnctptd:

    class _CTPTdSpiImpl(vnctptd.CThostFtdcTraderSpi):
        """CTP 交易回调处理类（真实实现）"""

        def __init__(self, executor):
            super().__init__()
            self.executor = executor

        def OnFrontConnected(self):
            logger.info("CTP 交易前置连接成功")
            self.executor._connected = True
            req = vnctptd.CThostFtdcReqUserLoginField()
            req.BrokerID = self.executor._broker_id
            req.UserID = self.executor._user_id
            req.Password = self.executor._password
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
                logger.error(f"CTP 交易登录失败: {pRspInfo.ErrorMsg if pRspInfo else '未知错误'}")

        def OnRspOrderInsert(self, pInputOrder, pRspInfo, nRequestID, bIsLast):
            if pRspInfo and pRspInfo.ErrorID == 0:
                logger.info(f"CTP 下单成功: {pInputOrder.OrderRef}")
            else:
                logger.error(f"CTP 下单失败: {pRspInfo.ErrorMsg if pRspInfo else '未知错误'}")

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

    CTPTdSpi = _CTPTdSpiImpl


class CTPExecutor(BaseExecutor):
    """CTP 交易执行器（期货 - 穿透式监管）- 使用 vnpy_ctp"""

    def __init__(self, config: Dict):
        """
        初始化 CTP 执行器

        config 必须包含:
            - td_address: 交易前置地址 (如: tcp://180.168.146.187:10100)
            - broker_id: 经纪商代码
            - user_id: 用户ID
            - password: 密码

        config 可选包含:
            - app_id: 应用ID（穿透式监管）
            - auth_code: 认证码（穿透式监管）
        """
        self._td_address = config.get('td_address')
        self._broker_id = config.get('broker_id', '')
        self._user_id = config.get('user_id', '')
        self._password = config.get('password', '')
        self._app_id = config.get('app_id', '')
        self._auth_code = config.get('auth_code', '')

        self._api = None
        self._spi = None
        self._connected = False
        self._login_success = False
        self._trading_day = ''

        # 缓存
        self._account_info: Dict = {}
        self._positions_cache: List[Dict] = []

        if _CTP_AVAILABLE:
            self._connect()
        else:
            logger.warning("vnpy_ctp 不可用，请安装: pip install vnpy-ctp")

    def _connect(self):
        """建立交易连接"""
        if not _CTP_AVAILABLE:
            return

        try:
            self._api = vnctptd.CThostFtdcTraderApi.CreateFtdcTraderApi()
            self._spi = CTPTdSpi(self)
            self._api.RegisterSpi(self._spi)
            self._api.SubscribePrivateTopic(vnctptd.THOST_TERT_QUICK)
            self._api.SubscribePublicTopic(vnctptd.THOST_TERT_QUICK)
            self._api.RegisterFront(self._td_address)
            self._api.Init()

            # 等待登录完成
            timeout = 10
            while not self._login_success and timeout > 0:
                time.sleep(1)
                timeout -= 1

            if self._login_success:
                logger.info(f"CTP 交易连接成功: {self._td_address}")
            else:
                logger.warning(f"CTP 交易登录超时: {self._td_address}")

        except Exception as e:
            logger.error(f"CTP 交易连接失败: {e}")
            self._connected = False

    def order_stock(self, account: str, stock_code: str, order_type: str,
                   order_volume: int, price: float = 0) -> Dict:
        """
        下单（期货）

        Args:
            account: 账户ID（CTP 中对应资金账号）
            stock_code: 合约代码 (如: rb2505)
            order_type: limit / market
            order_volume: 手数
            price: 价格（市价单可填0）
        """
        if not _CTP_AVAILABLE:
            return {'status': 'failed', 'error': 'vnpy_ctp 未安装'}

        if not self._connected or not self._login_success:
            self._connect()
            if not self._connected:
                return {'status': 'failed', 'error': 'CTP 未连接'}

        try:
            req = vnctptd.CThostFtdcInputOrderField()
            req.BrokerID = self._broker_id
            req.InvestorID = self._user_id
            req.InstrumentID = stock_code
            req.OrderRef = str(uuid.uuid4())[:8]
            req.Direction = vnctptd.THOST_FTDC_D_Buy
            req.CombOffsetFlag = vnctptd.THOST_FTDC_OF_Open
            req.CombHedgeFlag = vnctptd.THOST_FTDC_HF_Speculation
            req.LimitPrice = price if order_type == 'limit' else 0
            req.VolumeTotalOriginal = order_volume
            req.OrderPriceType = vnctptd.THOST_FTDC_OPT_LimitPrice if order_type == 'limit' else vnctptd.THOST_FTDC_OPT_AnyPrice
            req.TimeCondition = vnctptd.THOST_FTDC_TC_GFD
            req.VolumeCondition = vnctptd.THOST_FTDC_VC_AV
            req.MinVolume = 1
            req.ContingentCondition = vnctptd.THOST_FTDC_CC_Immediately
            req.StopPrice = 0
            req.ForceCloseReason = vnctptd.THOST_FTDC_FCC_NotForceClose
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

        if not self._connected:
            self._connect()
            if not self._connected:
                return False

        try:
            req = vnctptd.CThostFtdcInputOrderActionField()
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

        if not self._connected:
            self._connect()
            if not self._connected:
                return pd.DataFrame()

        self._positions_cache = []
        try:
            req = vnctptd.CThostFtdcQryInvestorPositionField()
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

        if not self._connected:
            self._connect()
            if not self._connected:
                return {}

        self._account_info = {}
        try:
            req = vnctptd.CThostFtdcQryTradingAccountField()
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
        self._connect()