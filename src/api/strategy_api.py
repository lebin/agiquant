#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/strategy_api.py

"""
策略管理 API

功能：
1. 获取所有策略列表（内置20个江恩策略 + 自定义策略）
2. 获取策略状态
3. 启动/停止/暂停/恢复策略
4. 切换策略模式（模拟/实盘）
5. 获取/更新策略参数
6. 获取策略插件列表

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用 StrategyManager 和 PluginManager 进行业务逻辑处理
- 策略插件在首次调用时自动加载
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel
from typing import Dict, Optional, Any
from src.core.strategy.strategy_manager import StrategyManager
from src.core.strategy.strategy_params import StrategyParamManager
from src.core.strategy.plugin_manager import plugin_manager
from src.core.strategy.plugin_loader import plugin_loader
from src.core.utils.logger import logger
from src.core.storage.session import get_db_session
from src.api.dependencies import get_current_user

router = APIRouter()


# ============================================================
# 数据模型
# ============================================================

class ModeSwitchRequest(BaseModel):
    """模式切换请求"""
    mode: str = Query(..., pattern='^(sim|real)$', description="模式: sim(模拟) / real(实盘)")


class ParamUpdateRequest(BaseModel):
    """参数更新请求"""
    mode: str = Query(..., pattern='^(sim|real)$', description="模式: sim(模拟) / real(实盘)")
    params: Dict[str, Any]


class StrategyCreateRequest(BaseModel):
    """创建策略请求"""
    name: str
    strategy_id: str
    symbols: list[str]
    params: Dict[str, Any] = {}
    mode: str = "sim"


# ============================================================
# 辅助函数
# ============================================================

def get_strategy_manager():
    """获取策略管理器实例（按需创建）"""
    return StrategyManager()


def get_param_manager():
    """获取策略参数管理器实例（按需创建）"""
    return StrategyParamManager()


# ============================================================
# API 接口
# ============================================================

@router.get("/list", summary="获取策略列表")
async def list_strategies(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category: Optional[str] = Query(None, pattern='^(trend|pattern|reversal|gann|composite)$'),
    status: Optional[str] = Query(None, pattern='^(running|stopped|paused)$')
):
    """
    获取策略列表（20个内置江恩策略 + 自定义策略）

    支持按分类和状态筛选，支持分页。

    Returns:
        {
            total: 总数量,
            page: 当前页码,
            page_size: 每页数量,
            items: [策略信息列表]
        }
    """
    try:
        # 先确保插件已加载，获取所有内置策略的元信息
        plugin_loader.load_plugins()
        all_plugins = plugin_loader.list_plugins()

        # 获取已在 StrategyManager 中运行中的策略状态
        running_status = get_strategy_manager().get_all_status()

        # 合并：以插件列表为准，补充运行状态
        items = []
        for plugin in all_plugins:
            sid = plugin['id']
            status_info = running_status.get(sid, {})
            # 从插件类获取完整元信息
            plugin_cls = plugin_loader.get_strategy_class(sid)
            items.append({
                "id": sid,
                "name": plugin['name'],
                "strategy_code": sid,
                "category": getattr(plugin_cls, 'STRATEGY_CATEGORY', 'composite'),
                "description": getattr(plugin_cls, 'STRATEGY_DESCRIPTION', ''),
                "version": plugin['version'],
                "author": plugin['author'],
                "status": status_info.get('status', 'stopped'),
                "mode": status_info.get('mode', 'sim'),
                "initial_capital": status_info.get('initial_capital', 0),
                "signal_count": status_info.get('signal_count', 0),
                "win_rate": status_info.get('win_rate'),
                "total_return": status_info.get('total_return'),
            })

        # 简单分页（实际应从数据库查询）
        total = len(items)
        start = (page - 1) * page_size
        end = start + page_size

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "items": items[start:end]
        }

    except Exception as e:
        logger.error(f"获取策略列表失败: {e}")
        return {"total": 0, "page": page, "page_size": page_size, "items": []}


@router.get("/{strategy_id}/status", summary="获取策略状态")
async def get_strategy_status(
    strategy_id: str,
):
    """获取策略运行状态"""
    strategy = get_strategy_manager().get_strategy(strategy_id)
    if not strategy:
        raise HTTPException(404, f"策略不存在: {strategy_id}")
    return strategy.get_status()


@router.post("/{strategy_id}/start", summary="启动策略")
async def start_strategy(
    strategy_id: str,
    current_user: dict = Depends(get_current_user)
):
    """启动策略"""
    strategy = get_strategy_manager().get_strategy(strategy_id)
    if not strategy:
        raise HTTPException(404, f"策略不存在: {strategy_id}")
    strategy.start()
    logger.info(f"策略已启动: {strategy_id}, user={current_user.get('username')}")
    return {'status': 'success', 'strategy_id': strategy_id}


@router.post("/{strategy_id}/stop", summary="停止策略")
async def stop_strategy(
    strategy_id: str,
    current_user: dict = Depends(get_current_user)
):
    """停止策略"""
    strategy = get_strategy_manager().get_strategy(strategy_id)
    if not strategy:
        raise HTTPException(404, f"策略不存在: {strategy_id}")
    strategy.stop()
    logger.info(f"策略已停止: {strategy_id}, user={current_user.get('username')}")
    return {'status': 'success', 'strategy_id': strategy_id}


@router.post("/{strategy_id}/pause", summary="暂停策略")
async def pause_strategy(
    strategy_id: str,
):
    """暂停策略"""
    strategy = get_strategy_manager().get_strategy(strategy_id)
    if not strategy:
        raise HTTPException(404, f"策略不存在: {strategy_id}")
    strategy.pause()
    return {'status': 'success', 'strategy_id': strategy_id}


@router.post("/{strategy_id}/resume", summary="恢复策略")
async def resume_strategy(
    strategy_id: str,
):
    """恢复策略"""
    strategy = get_strategy_manager().get_strategy(strategy_id)
    if not strategy:
        raise HTTPException(404, f"策略不存在: {strategy_id}")
    strategy.resume()
    return {'status': 'success', 'strategy_id': strategy_id}


@router.post("/{strategy_id}/mode", summary="切换策略模式")
async def switch_mode(
    strategy_id: str,
    request: ModeSwitchRequest,
):
    """切换策略模式（模拟/实盘）"""
    if get_param_manager().switch_mode(strategy_id, request.mode):
        logger.info(f"策略模式已切换: {strategy_id} -> {request.mode}")
        return {'status': 'success', 'strategy_id': strategy_id, 'mode': request.mode}
    raise HTTPException(404, f"策略不存在: {strategy_id}")


@router.get("/{strategy_id}/params", summary="获取策略参数")
async def get_strategy_params(
    strategy_id: str,
    mode: str = Query("sim", pattern='^(sim|real)$')
):
    """获取策略参数（模拟盘/实盘）"""
    return get_param_manager().get_params(strategy_id, mode)


@router.post("/{strategy_id}/params", summary="更新策略参数")
async def update_strategy_params(
    strategy_id: str,
    request: ParamUpdateRequest,
):
    """更新策略参数（模拟盘/实盘）"""
    if get_param_manager().update_params(strategy_id, request.mode, request.params):
        logger.info(f"策略参数已更新: {strategy_id}, mode={request.mode}")
        return {'status': 'success', 'strategy_id': strategy_id, 'mode': request.mode}
    raise HTTPException(404, f"策略不存在: {strategy_id}")


@router.get("/plugins", summary="获取策略插件列表")
async def list_plugins():
    """获取所有可用的策略插件列表"""
    return plugin_manager.list_plugins()