#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
资金账号管理器
"""

from typing import Dict, List, Optional
from core.storage.database import Database
from core.security.encryption import EncryptionManager
from core.models.account import TradingAccount, AccountType, AccountStatus
from core.utils.logger import logger

class AccountManager:
    """资金账号管理器"""
    
    def __init__(self):
        self.db = Database()
        self.enc = EncryptionManager()
        self._cache = {}
        
    def add_account(self, account: TradingAccount) -> bool:
        """添加资金账号"""
        try:
            # 加密密码
            account_data = account.dict()
            if account_data.get('encrypted_password'):
                account_data['encrypted_password'] = self.enc.encrypt(account_data['encrypted_password'])
            if account_data.get('encrypted_trade_password'):
                account_data['encrypted_trade_password'] = self.enc.encrypt(account_data['encrypted_trade_password'])
            
            self.db.save_account(account_data)
            self._cache[account.id] = account_data
            logger.info(f"资金账号已添加: {account.id}")
            return True
        except Exception as e:
            logger.error(f"添加资金账号失败: {e}")
            return False
    
    def get_account(self, account_id: str) -> Optional[TradingAccount]:
        """获取资金账号"""
        if account_id in self._cache:
            return TradingAccount(**self._cache[account_id])
        
        data = self.db.get_account(account_id)
        if not data:
            return None
        
        # 解密密码
        if data.get('encrypted_password'):
            data['encrypted_password'] = self.enc.decrypt(data['encrypted_password'])
        if data.get('encrypted_trade_password'):
            data['encrypted_trade_password'] = self.enc.decrypt(data['encrypted_trade_password'])
        
        self._cache[account_id] = data
        return TradingAccount(**data)
    
    def list_accounts(self, account_type: str = None) -> List[TradingAccount]:
        """列出所有资金账号"""
        data_list = self.db.get_all_accounts(account_type)
        accounts = []
        for data in data_list:
            if data.get('encrypted_password'):
                data['encrypted_password'] = self.enc.decrypt(data['encrypted_password'])
            if data.get('encrypted_trade_password'):
                data['encrypted_trade_password'] = self.enc.decrypt(data['encrypted_trade_password'])
            accounts.append(TradingAccount(**data))
        return accounts
    
    def update_account(self, account_id: str, **kwargs) -> bool:
        """更新资金账号"""
        try:
            account = self.get_account(account_id)
            if not account:
                return False
            
            # 更新字段
            for key, value in kwargs.items():
                if hasattr(account, key):
                    setattr(account, key, value)
            
            # 重新保存
            return self.add_account(account)
        except Exception as e:
            logger.error(f"更新资金账号失败: {e}")
            return False
    
    def delete_account(self, account_id: str) -> bool:
        """删除资金账号"""
        try:
            self.db.execute("UPDATE funding_accounts SET status = 'inactive' WHERE id = ?", (account_id,))
            if account_id in self._cache:
                del self._cache[account_id]
            logger.info(f"资金账号已删除: {account_id}")
            return True
        except Exception as e:
            logger.error(f"删除资金账号失败: {e}")
            return False
    
    def sync_account_balance(self, account_id: str) -> bool:
        """同步账户资金"""
        # 此方法需要调用交易接口获取实际资金
        # 具体实现在交易执行器中
        return True
    
    def sync_account_positions(self, account_id: str) -> List[Dict]:
        """同步账户持仓"""
        # 此方法需要调用交易接口获取实际持仓
        # 具体实现在交易执行器中
        return []