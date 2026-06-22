#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/account/account_manager.py

"""
资金账号管理器

功能：
1. 添加/更新/删除资金账号
2. 账户密码加密存储
3. 获取账户信息
4. 同步账户资金和持仓（接口预留）

设计原则：
- 不依赖任何第三方数据源 SDK
- 密码使用 EncryptionManager 加密
- 账户信息缓存在内存中
"""

from typing import Dict, List, Optional
from src.core.storage.database import db_manager
from src.core.security.encryption import EncryptionManager
from src.core.models.account import TradingAccount, AccountType, AccountStatus
from src.core.utils.logger import logger


class AccountManager:
    """资金账号管理器"""

    def __init__(self):
        """初始化账户管理器"""
        self.db = db_manager
        self.enc = EncryptionManager()
        self._cache: Dict[str, Dict] = {}

    def add_account(self, account: TradingAccount) -> bool:
        """
        添加资金账号

        Args:
            account: 账户对象

        Returns:
            True: 添加成功
            False: 添加失败
        """
        try:
            account_data = account.model_dump()

            # 加密密码字段
            if account_data.get('encrypted_password'):
                account_data['encrypted_password'] = self.enc.encrypt(
                    account_data['encrypted_password']
                )
            if account_data.get('encrypted_trade_password'):
                account_data['encrypted_trade_password'] = self.enc.encrypt(
                    account_data['encrypted_trade_password']
                )

            self.db.save_account(account_data)
            self._cache[account.id] = account_data
            logger.info(f"资金账号已添加: {account.id}")
            return True

        except Exception as e:
            logger.error(f"添加资金账号失败: {e}")
            return False

    def get_account(self, account_id: str) -> Optional[TradingAccount]:
        """
        获取资金账号

        Args:
            account_id: 账户ID

        Returns:
            账户对象，如果不存在则返回 None
        """
        # 先从缓存获取
        if account_id in self._cache:
            data = self._cache[account_id]
        else:
            data = self.db.get_account(account_id)
            if not data:
                return None
            self._cache[account_id] = data

        # 解密密码字段
        if data.get('encrypted_password'):
            data['encrypted_password'] = self.enc.decrypt(data['encrypted_password'])
        if data.get('encrypted_trade_password'):
            data['encrypted_trade_password'] = self.enc.decrypt(
                data['encrypted_trade_password']
            )

        return TradingAccount(**data)

    def list_accounts(self, account_type: Optional[str] = None) -> List[TradingAccount]:
        """
        列出所有资金账号

        Args:
            account_type: 账户类型过滤（sim/real）

        Returns:
            账户对象列表
        """
        data_list = self.db.get_all_accounts(account_type)
        accounts = []

        for data in data_list:
            # 解密密码字段
            if data.get('encrypted_password'):
                data['encrypted_password'] = self.enc.decrypt(data['encrypted_password'])
            if data.get('encrypted_trade_password'):
                data['encrypted_trade_password'] = self.enc.decrypt(
                    data['encrypted_trade_password']
                )
            accounts.append(TradingAccount(**data))

        return accounts

    def update_account(self, account_id: str, **kwargs) -> bool:
        """
        更新资金账号

        Args:
            account_id: 账户ID
            **kwargs: 要更新的字段

        Returns:
            True: 更新成功
            False: 更新失败
        """
        try:
            account = self.get_account(account_id)
            if not account:
                return False

            for key, value in kwargs.items():
                if hasattr(account, key):
                    setattr(account, key, value)

            return self.add_account(account)

        except Exception as e:
            logger.error(f"更新资金账号失败: {e}")
            return False

    def delete_account(self, account_id: str) -> bool:
        """
        删除资金账号（软删除）

        Args:
            account_id: 账户ID

        Returns:
            True: 删除成功
            False: 删除失败
        """
        try:
            self.db.execute(
                "UPDATE funding_accounts SET status = 'inactive' WHERE id = ?",
                (account_id,)
            )
            if account_id in self._cache:
                del self._cache[account_id]
            logger.info(f"资金账号已删除: {account_id}")
            return True
        except Exception as e:
            logger.error(f"删除资金账号失败: {e}")
            return False

    # ==================== 同步接口（预留） ====================

    def sync_account_balance(self, account_id: str) -> bool:
        """
        同步账户资金（接口预留）

        Args:
            account_id: 账户ID

        Returns:
            True: 同步成功
        """
        logger.debug(f"同步账户资金: {account_id}")
        return True

    def sync_account_positions(self, account_id: str) -> List[Dict]:
        """
        同步账户持仓（接口预留）

        Args:
            account_id: 账户ID

        Returns:
            持仓列表
        """
        logger.debug(f"同步账户持仓: {account_id}")
        return []