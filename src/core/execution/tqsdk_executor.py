#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/tqsdk_executor.py

"""
TqSdk 交易执行器（期货）

功能：
1. 下单（期货）
2. 撤单
3. 获取持仓

依赖：
    tqsdk>=3.10.1

认证方式：
    username + password → TqAuth（访问令牌 7 天后过期，自动重建）
    实盘/外部仿真：TqAccount(fund_account, fund_password) 创建交易账户

设计原则：
- 懒加载：仅在首次调用时初始化
- 启动时不做任何认证
- TqAuth 令牌 7 天过期，过期后自动重建 TqApi
"""

from typing import Dict, Optional
import time
import threading
import pandas as pd
from src.core.execution.base_executor import BaseExecutor
from src.core.utils.symbol_manager import SymbolManager
from src.core.utils.logger import logger

# ==================== 安全导入 TqSdk ====================
try:
    from tqsdk import TqApi, TqAuth, TqSim, TqAccount
    _TQSDK_AVAILABLE = True
except ImportError:
    TqApi = None
    TqAuth = None
    TqSim = None
    TqAccount = None
    _TQSDK_AVAILABLE = False
    logger.debug("TqSdk 不可用，请安装: pip install tqsdk")

# TqAuth 访问令牌有效期：7 天
_AUTH_EXPIRE_SECONDS = 7 * 24 * 3600
# 交易网关心跳间隔：TqAccount 超过 60s 无心跳会被迫断开，设为 30s
_HEARTBEAT_INTERVAL = 30


class TqSdkExecutor(BaseExecutor):
    """TqSdk 交易执行器（期货，实盘/外部仿真用 TqAccount）"""

    def __init__(self, username: str = None, password: str = None,
                 fund_account: Optional[str] = None,
                 fund_password: Optional[str] = None,
                 sim_mode: bool = True):
        """
        初始化 TqSdk 执行器

        Args:
            username: 天勤账号
            password: 天勤密码
            fund_account: 资金账号（实盘/外部仿真需要，用于 TqAccount）
            fund_password: 交易密码（实盘/外部仿真需要，用于 TqAccount）
            sim_mode: True=内置模拟盘(TqSim), False=实盘/外部仿真(TqAccount)
        """
        self.username = username
        self.password = password
        self.fund_account = fund_account
        self.fund_password = fund_password
        self.sim_mode = sim_mode
        self.symbol_manager = SymbolManager()
        self._auth = None
        self._auth_created_at: float = 0  # auth 创建时间戳
        self._api = None
        self._connected = False
        # 心跳线程：TqAccount 连接交易网关需要定期保活
        self._heartbeat_thread: Optional[threading.Thread] = None
        self._heartbeat_stop: Optional[threading.Event] = None

        if not self.username or not self.password:
            from src.config.settings import settings
            self.username = getattr(settings, 'TQ_USERNAME', '')
            self.password = getattr(settings, 'TQ_PASSWORD', '')
            self.sim_mode = getattr(settings, 'TQ_SIM_MODE', True)
            self.fund_account = getattr(settings, 'TQ_FUND_ACCOUNT', '') or None
            self.fund_password = getattr(settings, 'TQ_FUND_PASSWORD', '') or None

        if not _TQSDK_AVAILABLE:
            logger.warning("TqSdk 不可用，请安装: pip install tqsdk")

    def _is_auth_expired(self) -> bool:
        """检查 TqAuth 访问令牌是否已过期（7 天）"""
        if self._auth is None:
            return True
        return (time.time() - self._auth_created_at) > _AUTH_EXPIRE_SECONDS

    def _start_heartbeat(self):
        """启动心跳线程，定期调用 wait_update 保活交易网关连接"""
        if self._heartbeat_thread is not None:
            return

        self._heartbeat_stop = threading.Event()

        def _heartbeat_loop():
            logger.debug("心跳线程启动，间隔 %ds", _HEARTBEAT_INTERVAL)
            while not self._heartbeat_stop.is_set():
                self._heartbeat_stop.wait(_HEARTBEAT_INTERVAL)
                if self._heartbeat_stop.is_set():
                    break
                if self._api and self._connected:
                    try:
                        # wait_update 既是数据同步，也是交易网关的心跳包
                        self._api.wait_update(deadline=time.time() + 3)
                    except Exception as e:
                        logger.warning("心跳 wait_update 异常: %s", e)

        self._heartbeat_thread = threading.Thread(
            target=_heartbeat_loop, daemon=True, name="tqsdk-heartbeat"
        )
        self._heartbeat_thread.start()

    def _stop_heartbeat(self):
        """停止心跳线程"""
        if self._heartbeat_thread is None:
            return
        if self._heartbeat_stop:
            self._heartbeat_stop.set()
        self._heartbeat_thread = None
        self._heartbeat_stop = None

    def _ensure_connected(self):
        """确保已连接（懒加载认证，auth 过期自动重建）"""
        # 已连接且 auth 未过期，直接复用
        if self._connected and not self._is_auth_expired():
            return

        # auth 过期或未连接：先断开旧连接
        self._stop_heartbeat()
        if self._api:
            try:
                self._api.close()
            except Exception:
                pass
            self._api = None
        self._connected = False

        if not _TQSDK_AVAILABLE:
            raise RuntimeError("TqSdk 未安装，请执行: pip install tqsdk")

        if not self.username or not self.password:
            raise ValueError("TqSdk 用户名或密码未设置")

        try:
            self._auth = TqAuth(self.username, self.password)
            self._auth_created_at = time.time()

            if self.sim_mode:
                # 内置模拟盘
                self._api = TqApi(TqSim(), auth=self._auth)
                logger.info("TqSdk 交易连接成功 (TqSim 内置模拟盘, auth 已更新)")
            else:
                # 实盘 / 外部仿真：使用 TqAccount
                if not self.fund_account or not self.fund_password:
                    raise ValueError("实盘/外部仿真模式必须提供 fund_account 和 fund_password")
                account = TqAccount(self.fund_account, self.fund_password)
                self._api = TqApi(account, auth=self._auth)
                logger.info("TqSdk 交易连接成功 (TqAccount 实盘/外部仿真, auth 已更新)")

            self._connected = True
            # 启动心跳线程保活交易网关连接
            self._start_heartbeat()
        except Exception as e:
            self._connected = False
            self._auth = None
            self._auth_created_at = 0
            logger.error(f"TqSdk 交易连接失败: {e}")
            raise RuntimeError(f"TqSdk 认证失败: {e}")

    def order_stock(self, account: str, stock_code: str, order_type: str,
                   order_volume: int, price: float = 0) -> Dict:
        """下单（期货）"""
        self._ensure_connected()

        try:
            tqsdk_symbol = self.symbol_manager.to_tqsdk(stock_code)

            tq_order = self._api.insert_order(
                symbol=tqsdk_symbol,
                direction="BUY",
                offset="OPEN",
                volume=order_volume,
                limit_price=price if order_type == 'limit' else 0,
                order_type="LIMIT" if order_type == 'limit' else "MARKET"
            )

            return {
                'order_id': tq_order.order_id,
                'status': 'submitted',
                'symbol': stock_code,
                'order_volume': order_volume,
                'price': price
            }

        except Exception as e:
            logger.error(f"TqSdk 下单失败: {e}")
            return {'status': 'failed', 'error': str(e)}

    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        self._ensure_connected()

        try:
            self._api.cancel_order(order_id)
            return True
        except Exception as e:
            logger.error(f"TqSdk 撤单失败: {e}")
            return False

    def get_positions(self) -> pd.DataFrame:
        """获取持仓"""
        self._ensure_connected()

        try:
            positions = self._api.get_position()
            return positions.to_df()
        except Exception as e:
            logger.error(f"TqSdk 获取持仓失败: {e}")
            return pd.DataFrame()

    def reconnect(self):
        """重新连接（强制重建 auth 和 TqApi）"""
        logger.info("TqSdk 交易主动重连中...")
        self._stop_heartbeat()
        self._connected = False
        self._auth = None
        self._auth_created_at = 0
        if self._api:
            try:
                self._api.close()
            except Exception:
                pass
            self._api = None
        self._ensure_connected()

    def close(self):
        """关闭连接，停止心跳，释放资源"""
        logger.info("TqSdk 交易执行器关闭中...")
        self._stop_heartbeat()
        self._connected = False
        self._auth = None
        self._auth_created_at = 0
        if self._api:
            try:
                self._api.close()
                # 给 tqsdk 内部事件循环一点时间处理关闭信号
                time.sleep(0.15)
            except Exception:
                pass
            self._api = None

    def __del__(self):
        """析构时确保释放资源"""
        try:
            self.close()
        except Exception:
            pass