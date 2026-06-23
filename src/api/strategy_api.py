#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/strategy_api.py

"""
策略管理 API

功能：
1. 获取所有策略列表
2. 获取策略状态
3. 启动/停止/暂停/恢复策略
4. 切换策略模式
5. 获取/更新策略参数
6. 获取策略插件列表

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用 StrategyManager 和 PluginManager 进行业务逻辑处理
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Optional
from src.core.strategy.strategy_manager import StrategyManager
from src.core.strategy.strategy_params import StrategyParamManager
from src.core.strategy.plugin_manager import plugin_manager
from src.core.utils.logger import logger

router = APIRouter()


def get_strategy_manager():
    """获取策略管理器实例（按需创建）"""
    return StrategyManager()


def get_param_manager():
    """获取策略参数管理器实例（按需创建）"""
    return StrategyParamManager()


class ModeSwitchRequest(BaseModel):
    """模式切换请求"""
    mode: str


class ParamUpdateRequest(BaseModel):
    """参数更新请求"""
    mode: str
    params: Dict


@router.get("/list")
async def list_strategies():
    """获取所有策略"""
    try:
        result = get_strategy_manager().get_all_status()
        logger.info(f"策略列表返回: {result}")
        return result
    except Exception as e:
        logger.error(f"获取策略列表失败: {e}")
        return {}

@router.get("/{strategy_id}/status")
async def get_strategy_status(strategy_id: str):
    """获取策略状态"""
    strategy = get_strategy_manager().get_strategy(strategy_id)
    if not strategy:
        raise HTTPException(404, f"策略不存在: {strategy_id}")
    return strategy.get_status()


@router.post("/{strategy_id}/start")
async def start_strategy(strategy_id: str):
    """启动策略"""
    strategy = get_strategy_manager().get_strategy(strategy_id)
    if not strategy:
        raise HTTPException(404, f"策略不存在: {strategy_id}")
    strategy.start()
    return {'status': 'success', 'strategy_id': strategy_id}


@router.post("/{strategy_id}/stop")
async def stop_strategy(strategy_id: str):
    """停止策略"""
    strategy = get_strategy_manager().get_strategy(strategy_id)
    if not strategy:
        raise HTTPException(404, f"策略不存在: {strategy_id}")
    strategy.stop()
    return {'status': 'success', 'strategy_id': strategy_id}


@router.post("/{strategy_id}/pause")
async def pause_strategy(strategy_id: str):
    """暂停策略"""
    strategy = get_strategy_manager().get_strategy(strategy_id)
    if not strategy:
        raise HTTPException(404, f"策略不存在: {strategy_id}")
    strategy.pause()
    return {'status': 'success', 'strategy_id': strategy_id}


@router.post("/{strategy_id}/resume")
async def resume_strategy(strategy_id: str):
    """恢复策略"""
    strategy = get_strategy_manager().get_strategy(strategy_id)
    if not strategy:
        raise HTTPException(404, f"策略不存在: {strategy_id}")
    strategy.resume()
    return {'status': 'success', 'strategy_id': strategy_id}


@router.post("/{strategy_id}/mode")
async def switch_mode(strategy_id: str, request: ModeSwitchRequest):
    """切换策略模式"""
    if get_param_manager().switch_mode(strategy_id, request.mode):
        return {'status': 'success', 'strategy_id': strategy_id, 'mode': request.mode}
    raise HTTPException(404, f"策略不存在: {strategy_id}")


@router.get("/{strategy_id}/params")
async def get_strategy_params(strategy_id: str, mode: str = 'sim'):
    """获取策略参数"""
    return get_param_manager().get_params(strategy_id, mode)


@router.post("/{strategy_id}/params")
async def update_strategy_params(strategy_id: str, request: ParamUpdateRequest):
    """更新策略参数"""
    if get_param_manager().update_params(strategy_id, request.mode, request.params):
        return {'status': 'success', 'strategy_id': strategy_id, 'mode': request.mode}
    raise HTTPException(404, f"策略不存在: {strategy_id}")


@router.get("/plugins")
async def list_plugins():
    """获取策略插件列表"""
    return plugin_manager.list_plugins()