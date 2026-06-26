#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/ctp_executor.py

"""
CTP 交易执行器（期货）

支持: openctp-ctp >= 6.7.11 (SWIG 标准 CTP API)

功能:
1. 下单（期货: 买开/卖开/买平/卖平/平今/平昨）
2. 撤单
3. 获取持仓
4. 获取账户资金信息

认证方式: user_id + password + broker_id + 穿透式(app_id + auth_code)

设计原则:
- 懒加载：仅在首次调用时初始化
- 启动时不做任何认证
- 使用标准 SPI 模式 (RegisterSpi)
"""

import time
import os
import threading
from pathlib import Path
from typing import Dict, Optional, List
from datetime import datetime
import pandas as pd
from src.core.execution.base_executor import BaseExecutor
from src.core.utils.logger import logger

# ==================== 安全导入 openctp_ctp ====================

_CTP_AVAILABLE = False
_ctp_api = None

try:
    from openctp_ctp import thosttraderapi as _ctp_api
    _CTP_AVAILABLE = True
    logger.debug("openctp-ctp 交易接口可用")
except (ImportError, AttributeError) as e:
    _ctp_api = None
    _CTP_AVAILABLE = False
    logger.debug(f"openctp-ctp 不可用: {e}")

if _CTP_AVAILABLE:
    logger.debug("CTP 交易通道可用 (openctp-ctp)")
else:
    logger.debug("CTP 不可用, 请安装: pip install openctp-ctp")


class _CtpTdSpi(_ctp_api.CThostFtdcTraderSpi if _ctp_api else object):
    """
    CTP 交易回调实现（标准 SPI 模式）

    openctp-ctp 使用 SWIG 封装的标准 CTP API,
    通过 RegisterSpi() 注册独立 SPI 对象。
    """

    def __init__(self, executor: 'CTPExecutor'):
        if _ctp_api:
            super().__init__()
        self.executor: 'CTPExecutor' = executor

    # ---- 连接回调 ----

    def OnFrontConnected(self) -> None:
        logger.info("CTP 交易前置连接成功")
        self.executor._connected = True
        self.executor._login()

    def OnFrontDisconnected(self, reason: int) -> None:
        logger.warning(f"CTP 交易前置断开: reason={reason}")
        self.executor._connected = False
        self.executor._login_success = False

    # ---- 认证回调 ----

    def OnRspAuthenticate(self, pRspAuthenticateField, pRspInfo, nRequestID, bIsLast) -> None:
        if pRspInfo and pRspInfo.ErrorID != 0:
            logger.error(f"CTP 穿透式认证失败: [{pRspInfo.ErrorID}] {pRspInfo.ErrorMsg}")
            if pRspInfo.ErrorID == 63:
                self.executor._auth_failed = True
        else:
            logger.info("CTP 穿透式认证成功")
            self.executor._auth_success = True
            self.executor._login()

    # ---- 登录回调 ----

    def OnRspUserLogin(self, pRspUserLogin, pRspInfo, nRequestID, bIsLast) -> None:
        if pRspInfo and pRspInfo.ErrorID != 0:
            logger.error(f"CTP 交易登录失败: [{pRspInfo.ErrorID}] {pRspInfo.ErrorMsg}")
            self.executor._login_failed = True
        else:
            logger.info(f"CTP 交易登录成功, TradingDay={pRspUserLogin.TradingDay}")
            self.executor._login_success = True
            self.executor._front_id = pRspUserLogin.FrontID
            self.executor._session_id = pRspUserLogin.SessionID
            self.executor._trading_day = pRspUserLogin.TradingDay

            # 自动确认结算单
            req = _ctp_api.CThostFtdcSettlementInfoConfirmField()
            req.BrokerID = self.executor._broker_id
            req.InvestorID = self.executor._user_id
            self.executor._api.ReqSettlementInfoConfirm(req, self.executor._next_reqid())

            # 释放信号量，通知主线程登录完成
            self.executor._semaphore.release()

    def OnRspSettlementInfoConfirm(self, pSettlementInfoConfirm, pRspInfo, nRequestID, bIsLast) -> None:
        if pRspInfo and pRspInfo.ErrorID != 0:
            logger.warning(f"结算信息确认失败: [{pRspInfo.ErrorID}] {pRspInfo.ErrorMsg}")
        else:
            logger.info("结算信息确认成功")

    # ---- 下单回调 ----

    def OnRspOrderInsert(self, pInputOrder, pRspInfo, nRequestID, bIsLast) -> None:
        if pRspInfo and pRspInfo.ErrorID != 0:
            logger.error(f"CTP 下单被拒绝: [{pRspInfo.ErrorID}] {pRspInfo.ErrorMsg}")
            order_ref = pInputOrder.OrderRef if pInputOrder else ""
            self.executor._order_errors[order_ref] = {
                "ErrorID": pRspInfo.ErrorID,
                "ErrorMsg": pRspInfo.ErrorMsg,
            }

    def OnErrRtnOrderInsert(self, pInputOrder, pRspInfo) -> None:
        if pRspInfo and pRspInfo.ErrorID != 0:
            logger.error(f"CTP 下单错误回报: [{pRspInfo.ErrorID}] {pRspInfo.ErrorMsg}")

    def OnRtnOrder(self, pOrder) -> None:
        if not pOrder:
            return
        logger.info(
            f"CTP 报单回报: OrderRef={pOrder.OrderRef} "
            f"OrderSysID={pOrder.OrderSysID} "
            f"Status={pOrder.OrderStatus} StatusMsg={pOrder.StatusMsg} "
            f"VolumeTraded={pOrder.VolumeTraded}"
        )
        # 缓存最新报单状态供撤单使用
        self.executor._order_status_cache[pOrder.OrderRef] = {
            "OrderSysID": pOrder.OrderSysID,
            "OrderStatus": pOrder.OrderStatus,
            "StatusMsg": pOrder.StatusMsg,
            "ExchangeID": pOrder.ExchangeID,
            "InstrumentID": pOrder.InstrumentID,
        }

    def OnRtnTrade(self, pTrade) -> None:
        if not pTrade:
            return
        logger.info(
            f"CTP 成交回报: {pTrade.InstrumentID} "
            f"Direction={pTrade.Direction} Volume={pTrade.Volume} @ {pTrade.Price}"
        )

    # ---- 撤单回调 ----

    def OnRspOrderAction(self, pInputOrderAction, pRspInfo, nRequestID, bIsLast) -> None:
        if pRspInfo and pRspInfo.ErrorID != 0:
            logger.error(f"CTP 撤单失败: [{pRspInfo.ErrorID}] {pRspInfo.ErrorMsg}")
        else:
            logger.info("CTP 撤单请求成功")

    def OnErrRtnOrderAction(self, pOrderAction, pRspInfo) -> None:
        if pRspInfo and pRspInfo.ErrorID != 0:
            logger.error(f"CTP 撤单错误回报: [{pRspInfo.ErrorID}] {pRspInfo.ErrorMsg}")

    # ---- 查询回调 ----

    def OnRspQryTradingAccount(self, pTradingAccount, pRspInfo, nRequestID, bIsLast) -> None:
        if pTradingAccount and pTradingAccount.AccountID:
            self.executor._account_info = {
                'balance': pTradingAccount.Balance,
                'available': pTradingAccount.Available,
                'margin': pTradingAccount.CurrMargin,
                'frozen': (pTradingAccount.FrozenMargin +
                           pTradingAccount.FrozenCash +
                           pTradingAccount.FrozenCommission),
                'account_id': pTradingAccount.AccountID,
            }

    def OnRspQryInvestorPosition(self, pInvestorPosition, pRspInfo, nRequestID, bIsLast) -> None:
        if pInvestorPosition and pInvestorPosition.InstrumentID:
            pos_direction = pInvestorPosition.PosiDirection
            direction = 'long' if pos_direction == '2' else 'short'  # 2=净多

            self.executor._positions_cache.append({
                'symbol': pInvestorPosition.InstrumentID,
                'direction': direction,
                'quantity': pInvestorPosition.Position,
                'today_position': pInvestorPosition.TodayPosition,
                'yd_position': pInvestorPosition.YdPosition,
                'avg_price': (pInvestorPosition.PositionCost / max(abs(pInvestorPosition.Position), 1)
                              if pInvestorPosition.Position else 0),
                'pnl': pInvestorPosition.PositionProfit,
            })

    # ---- 错误回调 ----

    def OnRspError(self, pRspInfo, nRequestID, bIsLast) -> None:
        if pRspInfo and pRspInfo.ErrorID != 0:
            logger.error(f"CTP 报错: [{pRspInfo.ErrorID}] {pRspInfo.ErrorMsg}")


class CTPExecutor(BaseExecutor):
    """CTP 交易执行器（期货 - openctp-ctp >= 6.7.11）"""

    # 买卖方向映射 (字符串 -> CTP 常量值, openctp-ctp 中是 str 类型)
    _DIRECTION_MAP = {
        'BUY': _ctp_api.THOST_FTDC_D_Buy if _ctp_api else '0',    # '0'
        'SELL': _ctp_api.THOST_FTDC_D_Sell if _ctp_api else '1',  # '1'
    }

    # 开平标志映射 (字符串 -> CTP 常量值, openctp-ctp 中是 str 类型)
    _OFFSET_MAP = {
        'OPEN': _ctp_api.THOST_FTDC_OF_Open if _ctp_api else '0',                    # '0'
        'CLOSE': _ctp_api.THOST_FTDC_OF_Close if _ctp_api else '1',                  # '1'
        'CLOSETODAY': _ctp_api.THOST_FTDC_OF_CloseToday if _ctp_api else '3',        # '3'
        'CLOSEYESTERDAY': _ctp_api.THOST_FTDC_OF_CloseYesterday if _ctp_api else '4', # '4'
    }

    def __init__(self, config: Dict = None):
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
            try:
                from src.config.settings import settings
                self._td_address = getattr(settings, 'CTP_TD_ADDRESS', '')
            except ImportError:
                pass
        if not self._broker_id:
            try:
                from src.config.settings import settings
                self._broker_id = getattr(settings, 'CTP_BROKER_ID', '')
            except ImportError:
                pass
        if not self._user_id:
            try:
                from src.config.settings import settings
                self._user_id = getattr(settings, 'CTP_USER_ID', '')
            except ImportError:
                pass
        if not self._password:
            try:
                from src.config.settings import settings
                self._password = getattr(settings, 'CTP_PASSWORD', '')
            except ImportError:
                pass
        if not self._app_id:
            try:
                from src.config.settings import settings
                self._app_id = getattr(settings, 'CTP_APP_ID', '')
            except ImportError:
                pass
        if not self._auth_code:
            try:
                from src.config.settings import settings
                self._auth_code = getattr(settings, 'CTP_AUTH_CODE', '')
            except ImportError:
                pass

        # 状态
        self._api = None  # CThostFtdcTraderApi 实例
        self._spi: Optional[_CtpTdSpi] = None
        self._connected = False
        self._login_success = False
        self._auth_success = False
        self._auth_failed = False
        self._login_failed = False
        self._trading_day = ''
        self._front_id = 0
        self._session_id = 0
        self._reqid = 0
        self._order_ref_counter = 1

        # 同步信号量（登录完成后释放）
        self._semaphore: Optional[threading.Semaphore] = None

        # 缓存
        self._account_info: Dict = {}
        self._positions_cache: List[Dict] = []
        self._order_errors: Dict[str, Dict] = {}
        self._order_status_cache: Dict[str, Dict] = {}

        if not _CTP_AVAILABLE:
            logger.warning("CTP 不可用, 请安装: pip install openctp-ctp")

    def _next_reqid(self) -> int:
        """生成递增请求ID"""
        self._reqid += 1
        return self._reqid

    # ---- 连接管理 ----

    def _ensure_connected(self):
        """确保已连接（懒加载认证）"""
        if self._connected and self._login_success:
            return

        if not _CTP_AVAILABLE:
            raise RuntimeError("CTP 未安装, 请执行: pip install openctp-ctp")

        if not self._td_address:
            raise ValueError("CTP 交易前置地址未设置")

        try:
            # 1. 创建 CThostFtdcTraderApi
            flow_dir = os.path.join(
                os.path.dirname(os.path.abspath(__file__)), ".ctp_flow"
            )
            os.makedirs(flow_dir, exist_ok=True)
            flow_path = os.path.join(flow_dir, "Td")

            self._api = _ctp_api.CThostFtdcTraderApi.CreateFtdcTraderApi(flow_path)

            # 2. 创建 SPI 并注册
            self._spi = _CtpTdSpi(self)
            self._api.RegisterSpi(self._spi)

            # 3. 订阅公私流
            self._api.SubscribePrivateTopic(_ctp_api.THOST_TERT_QUICK)
            self._api.SubscribePublicTopic(_ctp_api.THOST_TERT_QUICK)

            # 4. 注册前置地址
            self._api.RegisterFront(self._td_address)

            # 5. 初始化连接（异步，回调驱动）
            self._semaphore = threading.Semaphore(0)
            self._api.Init()

            # 等待登录完成（最多 15 秒）
            timeout = 15
            acquired = self._semaphore.acquire(timeout=timeout)

            if self._login_success:
                logger.info(f"CTP 交易连接成功: {self._td_address}")
            elif not acquired:
                logger.warning(f"CTP 交易登录超时 ({timeout}s): {self._td_address}")
            elif self._login_failed:
                logger.error("CTP 交易登录失败")
            elif self._auth_failed:
                logger.error("CTP 穿透式认证失败")

        except Exception as e:
            self._connected = False
            self._login_success = False
            logger.error(f"CTP 交易连接失败: {e}")
            raise RuntimeError(f"CTP 连接失败: {e}")

    def _login(self):
        """发起登录/认证"""
        if self._login_success or self._login_failed:
            return

        # 如果有 auth_code, 先做穿透式认证
        if self._auth_code and not self._auth_success and not self._auth_failed:
            req = _ctp_api.CThostFtdcReqAuthenticateField()
            req.UserID = self._user_id
            req.BrokerID = self._broker_id
            req.AuthCode = self._auth_code
            req.AppID = self._app_id
            self._api.ReqAuthenticate(req, self._next_reqid())
        else:
            # 直接登录
            req = _ctp_api.CThostFtdcReqUserLoginField()
            req.UserID = self._user_id
            req.Password = self._password
            req.BrokerID = self._broker_id
            self._api.ReqUserLogin(req, self._next_reqid())

    # ---- 下单 ----

    def order_stock(self, account: str, stock_code: str, order_type: str,
                   order_volume: int, price: float = 0,
                   direction: str = 'BUY', offset: str = 'OPEN') -> Dict:
        """
        下单（期货）

        Args:
            account: 账户ID (暂未使用)
            stock_code: 合约代码 (如 ag2608)
            order_type: 订单类型 ('limit' 或 'market')
            order_volume: 交易数量
            price: 交易价格（市价单可填0）
            direction: 买卖方向 ('BUY'=买, 'SELL'=卖)
            offset: 开平标志 ('OPEN'=开仓, 'CLOSE'=平仓,
                              'CLOSETODAY'=平今, 'CLOSEYESTERDAY'=平昨)
        """
        if not _CTP_AVAILABLE:
            return {'status': 'failed', 'error': 'CTP 未安装'}

        self._ensure_connected()

        try:
            # 获取方向常量
            dir_val = self._DIRECTION_MAP.get(direction.upper())
            if dir_val is None:
                return {'status': 'failed', 'error': f'不支持的买卖方向: {direction}'}

            # 获取开平常量
            off_val = self._OFFSET_MAP.get(offset.upper())
            if off_val is None:
                return {'status': 'failed', 'error': f'不支持的开平标志: {offset}'}

            # 订单类型
            if order_type == 'limit':
                price_type = _ctp_api.THOST_FTDC_OPT_LimitPrice
            else:
                price_type = _ctp_api.THOST_FTDC_OPT_AnyPrice

            order_ref = str(self._order_ref_counter).zfill(8)
            self._order_ref_counter += 1

            req = _ctp_api.CThostFtdcInputOrderField()
            req.BrokerID = self._broker_id
            req.InvestorID = self._user_id
            req.UserID = self._user_id
            req.InstrumentID = stock_code
            req.OrderRef = order_ref
            req.Direction = dir_val
            req.CombOffsetFlag = off_val  # openctp-ctp 常量已经是 str 类型: '0','1','3','4'
            req.CombHedgeFlag = _ctp_api.THOST_FTDC_HF_Speculation  # 也是 str: '1'
            req.OrderPriceType = price_type
            req.LimitPrice = price
            req.VolumeTotalOriginal = int(order_volume)
            req.TimeCondition = _ctp_api.THOST_FTDC_TC_GFD
            req.VolumeCondition = _ctp_api.THOST_FTDC_VC_AV
            req.MinVolume = 1
            req.ContingentCondition = _ctp_api.THOST_FTDC_CC_Immediately
            req.ForceCloseReason = _ctp_api.THOST_FTDC_FCC_NotForceClose
            req.IsAutoSuspend = 0

            ret = self._api.ReqOrderInsert(req, self._next_reqid())

            if ret != 0:
                return {'status': 'failed', 'error': f'请求发送失败, 错误码: {ret}'}

            return {
                'order_id': order_ref,
                'status': 'submitted',
                'symbol': stock_code,
                'order_volume': order_volume,
                'price': price,
                'direction': direction.upper(),
                'offset': offset.upper(),
            }

        except Exception as e:
            logger.error(f"CTP 下单失败: {e}")
            return {'status': 'failed', 'error': str(e)}

    # ---- 撤单 ----

    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        if not _CTP_AVAILABLE:
            return False

        self._ensure_connected()

        try:
            # 尝试从缓存获取 OrderSysID
            cached = self._order_status_cache.get(order_id, {})
            order_sys_id = cached.get("OrderSysID", "")
            exchange_id = cached.get("ExchangeID", "")
            instrument_id = cached.get("InstrumentID", "")

            req = _ctp_api.CThostFtdcInputOrderActionField()
            req.BrokerID = self._broker_id
            req.InvestorID = self._user_id
            req.UserID = self._user_id
            req.OrderRef = order_id
            req.OrderSysID = order_sys_id
            req.ExchangeID = exchange_id
            req.InstrumentID = instrument_id
            req.FrontID = int(self._front_id) if self._front_id else 0
            req.SessionID = int(self._session_id) if self._session_id else 0
            req.ActionFlag = _ctp_api.THOST_FTDC_AF_Delete

            self._api.ReqOrderAction(req, self._next_reqid())
            logger.info(f"CTP 撤单请求已发送: OrderRef={order_id} OrderSysID={order_sys_id}")
            return True
        except Exception as e:
            logger.error(f"CTP 撤单失败: {e}")
            return False

    # ---- 查询 ----

    def get_positions(self) -> pd.DataFrame:
        """获取持仓"""
        if not _CTP_AVAILABLE:
            return pd.DataFrame()

        self._ensure_connected()

        self._positions_cache = []
        try:
            req = _ctp_api.CThostFtdcQryInvestorPositionField()
            req.BrokerID = self._broker_id
            req.InvestorID = self._user_id
            self._api.ReqQryInvestorPosition(req, self._next_reqid())
            time.sleep(1)  # 等待回调填充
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
            req = _ctp_api.CThostFtdcQryTradingAccountField()
            req.BrokerID = self._broker_id
            req.InvestorID = self._user_id
            self._api.ReqQryTradingAccount(req, self._next_reqid())
            time.sleep(0.5)
        except Exception as e:
            logger.error(f"CTP 查询资金失败: {e}")

        return self._account_info

    def get_trading_day(self) -> str:
        """获取当前交易日"""
        return self._trading_day

    # ---- 重连 ----

    def reconnect(self):
        """重新连接"""
        logger.info("CTP 交易主动重连中...")
        self._connected = False
        self._login_success = False
        self._auth_success = False
        self._auth_failed = False
        self._login_failed = False
        if self._api:
            try:
                self._api.Release()
            except Exception:
                pass
            self._api = None
        self._spi = None
        self._semaphore = None
        self._order_status_cache.clear()
        self._ensure_connected()

    # ---- 清理 ----

    def release(self):
        """释放 CTP API 资源"""
        if self._api:
            try:
                self._api.Release()
            except Exception:
                pass
            self._api = None
            self._spi = None
            self._semaphore = None
            self._connected = False
            self._login_success = False
