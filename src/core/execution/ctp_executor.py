#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/ctp_executor.py

"""
CTP 交易执行器 - 仅依赖 vnpy_ctp
使用 vnpy_ctp.api 底层接口实现交易功能
"""

import threading
import time
import uuid
from typing import Dict, Optional, List
from datetime import datetime
import pandas as pd
from src.core.execution.base_executor import BaseExecutor
from src.core.utils.logger import logger

try:
    from vnpy_ctp.api import vnctptd
except ImportError:
    raise ImportError("请安装 vnpy_ctp: pip install vnpy_ctp")


class CTPTdSpi(vnctptd.CThostFtdcTraderSpi):
    """CTP 交易回调处理类"""

    def __init__(self, executor: 'CTPExecutor'):
        super().__init__()
        self.executor = executor

    def OnFrontConnected(self):
        """前置连接成功"""
        logger.info("CTP 交易前置连接成功")
        self.executor._connected = True
        # 登录
        req = vnctptd.CThostFtdcReqUserLoginField()
        req.BrokerID = self.executor._broker_id
        req.UserID = self.executor._user_id
        req.Password = self.executor._password
        self.executor._api.ReqUserLogin(req, 0)

    def OnFrontDisconnected(self, nReason: int):
        """前置断开连接"""
        logger.warning(f"CTP 交易前置断开: {nReason}")
        self.executor._connected = False

    def OnRspUserLogin(self, pRspUserLogin, pRspInfo, nRequestID, bIsLast):
        """登录响应"""
        if pRspInfo and pRspInfo.ErrorID == 0:
            logger.info(f"CTP 交易登录成功: {pRspUserLogin.TradingDay}")
            self.executor._login_success = True
            self.executor._trading_day = pRspUserLogin.TradingDay
        else:
            logger.error(f"CTP 交易登录失败: {pRspInfo.ErrorMsg if pRspInfo else '未知错误'}")

    def OnRspOrderInsert(self, pInputOrder, pRspInfo, nRequestID, bIsLast):
        """下单响应"""
        if pRspInfo and pRspInfo.ErrorID == 0:
            logger.info(f"CTP 下单成功: {pInputOrder.OrderRef}")
        else:
            logger.error(f"CTP 下单失败: {pRspInfo.ErrorMsg if pRspInfo else '未知错误'}")

    def OnRtnOrder(self, pOrder):
        """报单回报"""
        if not pOrder:
            return
        logger.debug(f"CTP 报单回报: {pOrder.OrderRef} Status={pOrder.OrderStatus}")

    def OnRtnTrade(self, pTrade):
        """成交回报"""
        if not pTrade:
            return
        logger.info(f"CTP 成交回报: {pTrade.OrderRef} {pTrade.Volume}手 @ {pTrade.Price}")

    def OnRspQryTradingAccount(self, pTradingAccount, pRspInfo, nRequestID, bIsLast):
        """查询资金响应"""
        if pTradingAccount and pRspInfo and pRspInfo.ErrorID == 0:
            self.executor._account_info = {
                'balance': pTradingAccount.Balance,
                'available': pTradingAccount.Available,
                'margin': pTradingAccount.CurrMargin,
                'frozen': pTradingAccount.FrozenMargin,
            }

    def OnRspQryInvestorPosition(self, pPosition, pRspInfo, nRequestID, bIsLast):
        """查询持仓响应"""
        if pPosition and pRspInfo and pRspInfo.ErrorID == 0:
            self.executor._positions_cache.append({
                'symbol': pPosition.InstrumentID,
                'direction': 'long' if pPosition.PosiDirection == '1' else 'short',
                'quantity': pPosition.Position,
                'avg_price': pPosition.OpenCost,
                'today_position': pPosition.TodayPosition,
                'yd_position': pPosition.YdPosition,
            })


class CTPExecutor(BaseExecutor):
    """CTP 交易执行器 - 使用 vnpy_ctp.api"""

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
        self._broker_id = config.get('broker_id')
        self._user_id = config.get('user_id')
        self._password = config.get('password')
        self._app_id = config.get('app_id', '')
        self._auth_code = config.get('auth_code', '')

        self._api: Optional[vnctptd.CThostFtdcTraderApi] = None
        self._spi: Optional[CTPTdSpi] = None
        self._connected = False
        self._login_success = False
        self._trading_day = ''

        # 缓存
        self._account_info: Dict = {}
        self._positions_cache: List[Dict] = []

        self._connect()

    def _connect(self):
        """建立交易连接"""
        try:
            self._api = vnctptd.CThostFtdcTraderApi.CreateFtdcTraderApi()
            self._spi = CTPTdSpi(self)
            self._api.RegisterSpi(self._spi)
            self._api.SubscribePrivateTopic(vnctptd.THOST_TERT_QUICK)
            self._api.SubscribePublicTopic(vnctptd.THOST_TERT_QUICK)
            self._api.RegisterFront(self._td_address)
            self._api.Init()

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