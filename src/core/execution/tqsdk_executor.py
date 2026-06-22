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
    username + password（支持模拟盘和实盘）

设计原则：
- 懒加载：仅在首次调用时初始化
- 启动时不做任何认证
"""

from typing import Dict, Optional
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


class TqSdkExecutor(BaseExecutor):
    """TqSdk 交易执行器（期货）"""

    def __init__(self, username: str = None, password: str = None,
                 account_id: Optional[str] = None, sim_mode: bool = True):
        """
        初始化 TqSdk 执行器

        Args:
            username: 天勤账号
            password: 天勤密码
            account_id: 实盘账户ID（实盘模式需要）
            sim_mode: True=模拟盘, False=实盘
        """
        self.username = username
        self.password = password
        self.account_id = account_id
        self.sim_mode = sim_mode
        self.symbol_manager = SymbolManager()
        self._api = None
        self._connected = False

        if not self.username or not self.password:
            from src.config.settings import settings
            self.username = getattr(settings, 'TQ_USERNAME', '')
            self.password = getattr(settings, 'TQ_PASSWORD', '')
            self.sim_mode = getattr(settings, 'TQ_SIM_MODE', True)

        if not _TQSDK_AVAILABLE:
            logger.warning("TqSdk 不可用，请安装: pip install tqsdk")

    def _ensure_connected(self):
        """确保已连接（懒加载认证）"""
        if self._connected:
            return

        if not _TQSDK_AVAILABLE:
            raise RuntimeError("TqSdk 未安装，请执行: pip install tqsdk")

        if not self.username or not self.password:
            raise ValueError("TqSdk 用户名或密码未设置")

        try:
            auth = TqAuth(self.username, self.password)

            if self.sim_mode:
                self._api = TqApi(TqSim(), auth=auth)
            else:
                if not self.account_id:
                    raise ValueError("实盘模式必须提供 account_id")
                self._api = TqApi(TqAccount(self.account_id), auth=auth)

            self._connected = True
            logger.info(f"TqSdk 交易连接成功 (sim_mode={self.sim_mode})")
        except Exception as e:
            self._connected = False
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
        """重新连接"""
        logger.info("TqSdk 主动重连中...")
        self._connected = False
        if self._api:
            try:
                self._api.close()
            except Exception:
                pass
        self._ensure_connected()