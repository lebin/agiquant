#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
资金账号管理 API
"""

from fastapi import APIRouter, HTTPException
from typing import List, Optional
from core.account.account_manager import AccountManager
from core.models.account import TradingAccount, AccountType

router = APIRouter(prefix="/api/v1/accounts")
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
    if account_manager.update_account(account_id, **account.dict()):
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