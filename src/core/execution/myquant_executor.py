#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/myquant_executor.py

"""
MyQuant 交易执行器（掘金量化 gm token 认证）

★ 使用 token 认证（不是 username+password）

功能：
1. 下单（股票/期货）
2. 撤单
3. 获取持仓

依赖：
    gm>=3.0.184

认证方式：
    token（从 .env 的 GM_TOKEN 读取）

设计原则：
- 懒加载：仅在首次调用时初始化
- 启动时不做任何认证
"""

from typing import Dict, Optional
import pandas as pd
from src.core.execution.base_executor import BaseExecutor
from src.core.utils.logger import logger
from src.config.settings import settings

# ==================== 安全导入 gm ====================
try:
    import gm
    _GM_AVAILABLE = True
except ImportError:
    gm = None
    _GM_AVAILABLE = False
    logger.debug("gm 不可用，请安装: pip install gm")


class MyQuantExecutor(BaseExecutor):
    """MyQuant 交易执行器（掘金量化 gm token）"""

    def __init__(self):
        """
        初始化掘金量化交易执行器

        注意：此处不做任何认证操作，认证在 _ensure_connected() 中延迟执行
        """
        self.token = settings.GM_TOKEN
        self._connected = False
        self._login_success = False

        if not _GM_AVAILABLE:
            logger.warning("gm 不可用，请安装: pip install gm")

        if not self.token:
            logger.warning("GM_TOKEN 未设置，请在 .env 中配置")

    def _ensure_connected(self):
        """
        确保已连接（懒加载认证）

        首次调用时执行 token 认证，后续调用直接返回。
        认证失败时记录错误并抛出异常。
        """
        if self._connected and self._login_success:
            return

        if not _GM_AVAILABLE:
            raise RuntimeError("gm 未安装，请执行: pip install gm")

        if not self.token:
            raise ValueError("GM_TOKEN 未设置，请在 .env 中配置")

        try:
            # ★ 使用 token 认证（掘金量化官方方式）
            gm.login(token=self.token)
            self._login_success = True
            self._connected = True
            logger.info("掘金量化 (MyQuant) 交易连接成功 (token 认证)")
        except Exception as e:
            self._connected = False
            self._login_success = False
            logger.error(f"掘金量化 token 认证失败: {e}")
            raise RuntimeError(f"掘金量化认证失败: {e}")

    def order_stock(self, account: str, stock_code: str, order_type: str,
                   order_volume: int, price: float = 0) -> Dict:
        """
        下单

        Args:
            account: 账户ID
            stock_code: 品种代码
            order_type: 订单类型（'limit' 或 'market'）
            order_volume: 交易数量
            price: 交易价格

        Returns:
            订单结果字典
        """
        self._ensure_connected()

        try:
            # 掘金量化下单
            result = gm.order(
                symbol=stock_code,
                volume=order_volume,
                price=price if order_type == 'limit' else None,
                order_type=order_type,
                account=account
            )

            return {
                'order_id': result.get('order_id'),
                'status': 'submitted',
                'symbol': stock_code,
                'order_volume': order_volume,
                'price': price
            }

        except Exception as e:
            logger.error(f"掘金量化下单失败: {e}")
            return {'status': 'failed', 'error': str(e)}

    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        self._ensure_connected()

        try:
            gm.cancel_order(order_id)
            return True
        except Exception as e:
            logger.error(f"掘金量化撤单失败: {e}")
            return False

    def get_positions(self) -> pd.DataFrame:
        """获取持仓"""
        self._ensure_connected()

        try:
            positions = gm.get_positions()
            return pd.DataFrame(positions)
        except Exception as e:
            logger.error(f"掘金量化获取持仓失败: {e}")
            return pd.DataFrame()

    def reconnect(self):
        """重新连接"""
        logger.info("掘金量化主动重连中...")
        self._connected = False
        self._login_success = False

        if _GM_AVAILABLE:
            try:
                gm.logout()
            except Exception:
                pass

        self._ensure_connected()