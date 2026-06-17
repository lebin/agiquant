#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: core/models/account.py

from enum import Enum
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class AccountType(str, Enum):
    """账户类型"""
    SIM = "sim"      # 模拟账户
    REAL = "real"    # 实盘账户


class AccountStatus(str, Enum):
    """账户状态"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"
    PENDING = "pending"  # 待验证


class TradingAccount(BaseModel):
    """交易账户模型"""
    id: str
    name: str
    type: AccountType
    broker: str
    account_number: Optional[str] = None
    encrypted_password: Optional[str] = None
    encrypted_trade_password: Optional[str] = None
    status: AccountStatus = AccountStatus.ACTIVE
    balance: float = 0
    available: float = 0
    frozen: float = 0
    margin_used: float = 0
    last_connection: Optional[datetime] = None
    created_at: datetime = datetime.now()
    updated_at: datetime = datetime.now()
    
    @property
    def total_equity(self) -> float:
        """总权益 = 余额 + 冻结（在账户层面）"""
        return self.balance + self.frozen
    
    @property
    def is_sim(self) -> bool:
        """是否为模拟账户"""
        return self.type == AccountType.SIM
    
    @property
    def is_real(self) -> bool:
        """是否为实盘账户"""
        return self.type == AccountType.REAL
    
    @property
    def is_active(self) -> bool:
        """是否激活"""
        return self.status == AccountStatus.ACTIVE
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'id': self.id,
            'name': self.name,
            'type': self.type.value if hasattr(self.type, 'value') else self.type,
            'broker': self.broker,
            'account_number': self.account_number,
            'encrypted_password': self.encrypted_password,
            'encrypted_trade_password': self.encrypted_trade_password,
            'status': self.status.value if hasattr(self.status, 'value') else self.status,
            'balance': self.balance,
            'available': self.available,
            'frozen': self.frozen,
            'margin_used': self.margin_used,
            'last_connection': self.last_connection.isoformat() if self.last_connection else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
    
    class Config:
        use_enum_values = True