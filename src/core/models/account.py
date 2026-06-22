#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/models/account.py

"""
账户模型

定义账户相关的数据结构和枚举：
1. AccountType: 账户类型（模拟/实盘）
2. AccountStatus: 账户状态
3. TradingAccount: 交易账户数据模型
"""

from enum import Enum
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class AccountType(str, Enum):
    """账户类型"""
    SIM = "sim"          # 模拟账户
    REAL = "real"        # 实盘账户


class AccountStatus(str, Enum):
    """账户状态"""
    ACTIVE = "active"          # 活跃
    INACTIVE = "inactive"      # 非活跃
    ERROR = "error"            # 错误（连接失败等）
    PENDING = "pending"        # 待确认


class TradingAccount(BaseModel):
    """
    交易账户模型

    包含账户的所有信息，密码字段加密存储。
    """
    id: str                                      # 账户ID
    name: str                                    # 账户名称
    type: AccountType                            # 账户类型
    broker: str                                  # 券商名称
    account_number: Optional[str] = None         # 资金账号
    encrypted_password: Optional[str] = None     # 加密后的密码
    encrypted_trade_password: Optional[str] = None  # 加密后的交易密码
    status: AccountStatus = AccountStatus.ACTIVE # 账户状态
    balance: float = 0                           # 账户余额
    available: float = 0                         # 可用资金
    frozen: float = 0                            # 冻结资金
    margin_used: float = 0                       # 已用保证金
    last_connection: Optional[datetime] = None   # 最后连接时间
    created_at: datetime = Field(default_factory=datetime.now)  # 创建时间
    updated_at: datetime = Field(default_factory=datetime.now)  # 更新时间

    class Config:
        """Pydantic 配置"""
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

    @property
    def total_equity(self) -> float:
        """总权益"""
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