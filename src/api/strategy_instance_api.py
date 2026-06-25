#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/strategy_instance_api.py

"""
策略实例管理 API

功能：
1. 策略实例 CRUD
2. 策略参数配置
3. 策略状态管理（激活/停用）
4. 关联回测功能

设计原则：
- 所有实例关联 user_id（多租户隔离）
- 参数存储为 JSON 格式
- 支持乐观锁（version 字段）
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
from datetime import datetime
import json
import uuid
from src.core.storage.database import db_manager
from src.core.utils.logger import logger
from sqlalchemy import text
from src.api.dependencies import get_current_user, require_permission, require_permission

router = APIRouter()


# ============================================================
# 数据模型
# ============================================================

class StrategyInstanceCreate(BaseModel):
    """创建策略实例请求"""
    name: str = Field(..., description="实例名称")
    strategy_code: str = Field(..., description="策略代码（插件名）")
    symbols: List[str] = Field(..., description="交易品种列表")
    parameters: Dict[str, Any] = Field(default={}, description="策略参数")
    initial_capital: float = Field(default=100000.0, description="初始资金")
    start_date: Optional[str] = Field(None, description="回测开始日期 YYYY-MM-DD")
    end_date: Optional[str] = Field(None, description="回测结束日期 YYYY-MM-DD")
    description: Optional[str] = Field(None, description="描述")


class StrategyInstanceUpdate(BaseModel):
    """更新策略实例请求"""
    name: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None
    status: Optional[str] = None
    description: Optional[str] = None
    version: Optional[int] = None  # 乐观锁版本号


# ============================================================
# API 接口
# ============================================================

@router.post("/instances", summary="创建策略实例")
async def create_strategy_instance(
    instance: StrategyInstanceCreate,
    current_user: dict = Depends(require_permission("strategy:create"))
):
    """创建新的策略实例"""
    try:
        user_id = current_user.get("id")

        # 插入数据库
        result = db_manager.execute(text("""
            INSERT INTO strategy_instances 
            (name, strategy_code, symbols, parameters, initial_capital, 
             start_date, end_date, status, user_id, description, created_at, updated_at)
            VALUES 
            (:name, :strategy_code, :symbols, :parameters, :initial_capital,
             :start_date, :end_date, 'inactive', :user_id, :description, :created_at, :updated_at)
        """), {
            "name": instance.name,
            "strategy_code": instance.strategy_code,
            "symbols": ",".join(instance.symbols),
            "parameters": json.dumps(instance.parameters),
            "initial_capital": instance.initial_capital,
            "start_date": instance.start_date,
            "end_date": instance.end_date,
            "user_id": user_id,
            "description": instance.description,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        })

        # 获取最后插入的ID
        last_id = db_manager.fetch_one(text("SELECT last_insert_rowid() as id"))
        instance_id = last_id['id'] if last_id else None

        logger.info(f"策略实例创建成功: {instance_id}, user={user_id}")
        return {
            "id": instance_id,
            "message": "策略实例创建成功"
        }

    except Exception as e:
        logger.error(f"创建策略实例失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/instances", summary="获取策略实例列表")
async def list_strategy_instances(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = Query(None, description="状态筛选"),
    strategy_code: Optional[str] = Query(None, description="策略代码筛选"),
    current_user: dict = Depends(get_current_user)
):
    """获取当前用户的策略实例列表（多租户隔离）"""
    try:
        user_id = current_user.get("id")
        offset = (page - 1) * page_size

        # 构建查询条件（必须包含 user_id 过滤）
        conditions = ["user_id = :user_id"]
        params = {"user_id": user_id, "limit": page_size, "offset": offset}

        if status:
            conditions.append("status = :status")
            params["status"] = status

        if strategy_code:
            conditions.append("strategy_code = :strategy_code")
            params["strategy_code"] = strategy_code

        where_clause = " AND ".join(conditions)

        # 查询总数
        count_result = db_manager.fetch_one(text(f"""
            SELECT COUNT(*) as total FROM strategy_instances WHERE {where_clause}
        """), {k: v for k, v in params.items() if k not in ["limit", "offset"]})

        total = count_result['total'] if count_result else 0

        # 查询列表
        rows = db_manager.fetch_all(text(f"""
            SELECT id, name, strategy_code, symbols, parameters, initial_capital,
                   start_date, end_date, status, description, created_at, updated_at
            FROM strategy_instances
            WHERE {where_clause}
            ORDER BY created_at DESC
            LIMIT :limit OFFSET :offset
        """), params)

        # 解析 JSON 字段
        instances = []
        for row in rows:
            row_dict = dict(row)
            row_dict['symbols'] = row_dict['symbols'].split(',') if row_dict['symbols'] else []
            try:
                row_dict['parameters'] = json.loads(row_dict['parameters']) if row_dict['parameters'] else {}
            except:
                row_dict['parameters'] = {}
            instances.append(row_dict)

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "items": instances
        }

    except Exception as e:
        logger.error(f"获取策略实例列表失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/instances/{instance_id}", summary="获取策略实例详情")
async def get_strategy_instance(
    instance_id: int,
    current_user: dict = Depends(get_current_user)
):
    """获取策略实例详情（校验所有权）"""
    try:
        user_id = current_user.get("id")

        row = db_manager.fetch_one(text("""
            SELECT * FROM strategy_instances WHERE id = :id AND user_id = :user_id
        """), {"id": instance_id, "user_id": user_id})

        if not row:
            raise HTTPException(404, "策略实例不存在或无权限")

        instance = dict(row)
        instance['symbols'] = instance['symbols'].split(',') if instance['symbols'] else []
        try:
            instance['parameters'] = json.loads(instance['parameters']) if instance['parameters'] else {}
        except:
            instance['parameters'] = {}

        return instance

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取策略实例详情失败: {e}")
        raise HTTPException(500, str(e))


@router.put("/instances/{instance_id}", summary="更新策略实例")
async def update_strategy_instance(
    instance_id: int,
    update_data: StrategyInstanceUpdate,
    current_user: dict = Depends(require_permission("strategy:update"))
):
    """更新策略实例（校验所有权 + 乐观锁）"""
    try:
        user_id = current_user.get("id")

        # 检查实例是否存在并校验所有权
        existing = db_manager.fetch_one(text("""
            SELECT id, version FROM strategy_instances WHERE id = :id AND user_id = :user_id
        """), {"id": instance_id, "user_id": user_id})

        if not existing:
            raise HTTPException(404, "策略实例不存在或无权限")

        # 乐观锁检查
        if update_data.version is not None and update_data.version != existing['version']:
            raise HTTPException(409, "数据已被其他请求修改，请刷新后重试")

        # 构建更新语句
        updates = []
        params = {"id": instance_id, "updated_at": datetime.now(), "user_id": user_id}

        if update_data.name is not None:
            updates.append("name = :name")
            params["name"] = update_data.name

        if update_data.parameters is not None:
            updates.append("parameters = :parameters")
            params["parameters"] = json.dumps(update_data.parameters)

        if update_data.status is not None:
            updates.append("status = :status")
            params["status"] = update_data.status

        if update_data.description is not None:
            updates.append("description = :description")
            params["description"] = update_data.description

        # 版本号递增（乐观锁）
        updates.append("version = version + 1")

        if not updates:
            return {"message": "没有需要更新的字段"}

        update_sql = f"""
            UPDATE strategy_instances 
            SET {', '.join(updates)}, updated_at = :updated_at
            WHERE id = :id AND user_id = :user_id
        """

        db_manager.execute(text(update_sql), params)

        logger.info(f"策略实例更新成功: {instance_id}, user={user_id}")
        return {"message": "策略实例更新成功"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新策略实例失败: {e}")
        raise HTTPException(500, str(e))


@router.delete("/instances/{instance_id}", summary="删除策略实例")
async def delete_strategy_instance(
    instance_id: int,
    current_user: dict = Depends(require_permission("strategy:delete"))
):
    """删除策略实例（校验所有权）"""
    try:
        user_id = current_user.get("id")

        # 检查是否存在并校验所有权
        existing = db_manager.fetch_one(text("""
            SELECT id FROM strategy_instances WHERE id = :id AND user_id = :user_id
        """), {"id": instance_id, "user_id": user_id})

        if not existing:
            raise HTTPException(404, "策略实例不存在或无权限")

        db_manager.execute(text("""
            DELETE FROM strategy_instances WHERE id = :id AND user_id = :user_id
        """), {"id": instance_id, "user_id": user_id})

        logger.info(f"策略实例删除成功: {instance_id}, user={user_id}")
        return {"message": "策略实例删除成功"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除策略实例失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/instances/{instance_id}/activate", summary="激活策略实例")
async def activate_strategy_instance(
    instance_id: int,
    current_user: dict = Depends(require_permission("strategy:start"))
):
    """激活策略实例（校验所有权）"""
    try:
        user_id = current_user.get("id")

        existing = db_manager.fetch_one(text("""
            SELECT id FROM strategy_instances WHERE id = :id AND user_id = :user_id
        """), {"id": instance_id, "user_id": user_id})

        if not existing:
            raise HTTPException(404, "策略实例不存在或无权限")

        db_manager.execute(text("""
            UPDATE strategy_instances 
            SET status = 'active', updated_at = :updated_at
            WHERE id = :id AND user_id = :user_id
        """), {"id": instance_id, "updated_at": datetime.now(), "user_id": user_id})

        logger.info(f"策略实例已激活: {instance_id}, user={user_id}")
        return {"message": "策略实例已激活"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"激活策略实例失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/instances/{instance_id}/deactivate", summary="停用策略实例")
async def deactivate_strategy_instance(
    instance_id: int,
    current_user: dict = Depends(require_permission("strategy:stop"))
):
    """停用策略实例（校验所有权）"""
    try:
        user_id = current_user.get("id")

        existing = db_manager.fetch_one(text("""
            SELECT id FROM strategy_instances WHERE id = :id AND user_id = :user_id
        """), {"id": instance_id, "user_id": user_id})

        if not existing:
            raise HTTPException(404, "策略实例不存在或无权限")

        db_manager.execute(text("""
            UPDATE strategy_instances 
            SET status = 'inactive', updated_at = :updated_at
            WHERE id = :id AND user_id = :user_id
        """), {"id": instance_id, "updated_at": datetime.now(), "user_id": user_id})

        logger.info(f"策略实例已停用: {instance_id}, user={user_id}")
        return {"message": "策略实例已停用"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"停用策略实例失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/instances/{instance_id}/backtest", summary="执行策略回测")
async def run_strategy_backtest(
    instance_id: int,
    current_user: dict = Depends(require_permission("backtest:create"))
):
    """执行策略回测（校验所有权）"""
    try:
        user_id = current_user.get("id")

        # 获取策略实例
        instance = await get_strategy_instance(instance_id, current_user)

        # TODO: 调用回测引擎执行回测
        # 这里应该集成实际的回测逻辑
        # 当前返回模拟结果

        task_id = f"BT{datetime.now().strftime('%Y%m%d%H%M%S')}"

        return {
            "message": "回测任务已提交",
            "task_id": task_id,
            "instance_id": instance_id,
            "status": "pending"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"执行回测失败: {e}")
        raise HTTPException(500, str(e))