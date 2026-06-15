#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
账户数据模型
"""

from enum import Enum
from datetime import datetime
from typing import Optional
from pydantic import BaseModel

class AccountType(str, Enum):
    SIM = "sim"
    REAL = "real"

class AccountStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"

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
    last_connection: Optional[datetime] = None
    created_at: datetime = datetime.now()
    updated_at: datetime = datetime.now()