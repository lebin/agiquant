#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/account_api.py

"""
账户管理 API

功能：
1. 列出所有资金账号
2. 获取指定账号
3. 创建/更新/删除账号
4. 同步账户资金和持仓

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用 AccountManager 进行账户管理
"""

from fastapi import APIRouter, HTTPException
from typing import Optional
from src.core.account.account_manager import AccountManager
from src.core.models.account import TradingAccount
from src.core.utils.logger import logger

router = APIRouter()
account_manager = AccountManager()


@router.get("/")
async def list_accounts(account_type: Optional[str] = None):
    """列出所有资金账号"""
    return account_manager.list_accounts(account_type)


@router.get("/{account_id}")
async def get_account(account_id: str):
    """获取指定资金账号"""
    account = account_manager.get_account(account_id)
    if not account:
        raise HTTPException(404, f"账户不存在: {account_id}")
    return account


@router.post("/")
async def create_account(account: TradingAccount):
    """创建资金账号"""
    if account_manager.add_account(account):
        return {'status': 'success', 'account_id': account.id}
    raise HTTPException(400, "创建账户失败")


@router.put("/{account_id}")
async def update_account(account_id: str, account: TradingAccount):
    """更新资金账号"""
    if account_manager.update_account(account_id, **account.model_dump()):
        return {'status': 'success', 'account_id': account_id}
    raise HTTPException(400, "更新账户失败")


@router.delete("/{account_id}")
async def delete_account(account_id: str):
    """删除资金账号"""
    if account_manager.delete_account(account_id):
        return {'status': 'success', 'account_id': account_id}
    raise HTTPException(400, "删除账户失败")


@router.post("/{account_id}/sync/balance")
async def sync_account_balance(account_id: str):
    """同步账户资金"""
    if account_manager.sync_account_balance(account_id):
        return {'status': 'success', 'message': '资金已同步'}
    raise HTTPException(400, "同步资金失败")


@router.post("/{account_id}/sync/positions")
async def sync_account_positions(account_id: str):
    """同步账户持仓"""
    positions = account_manager.sync_account_positions(account_id)
    return {'status': 'success', 'positions': positions}