#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/custom_strategy_api.py

"""
自定义策略 API（策略工坊）

功能：
1. 保存自定义策略代码（草稿）
2. 获取策略列表
3. 获取策略源码
4. 删除策略
5. 验证策略语法（AST扫描）
6. 部署策略（热加载）
7. 卸载策略

设计原则：
- 代码存储加密（AES-256-GCM）
- 部署前进行AST语法和安全扫描
- 禁止危险模块（os/subprocess/socket等）
- 支持热加载（无需重启服务）
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, Dict, Any
import uuid
import ast
import sys
from datetime import datetime
from pathlib import Path
from src.core.storage.database import db_manager
from src.core.security.encryption import encryption_manager
from src.core.strategy.plugin_loader import plugin_loader
from src.core.strategy.hot_loader import HotStrategyLoader
from src.core.utils.logger import logger
from src.api.dependencies import get_optional_user
from sqlalchemy import text
from src.core.storage.session import get_db_session

router = APIRouter()


# ============================================================
# 数据模型
# ============================================================

class StrategyCodeCreate(BaseModel):
    """创建自定义策略"""
    name: str
    description: str = ""
    code: str
    template_id: Optional[str] = None


class StrategyCodeUpdate(BaseModel):
    """更新自定义策略"""
    name: Optional[str] = None
    description: Optional[str] = None
    code: Optional[str] = None


# ============================================================
# 安全检查
# ============================================================

# 禁止导入的危险模块
FORBIDDEN_MODULES = [
    'os', 'subprocess', 'socket', 'sys', 'shutil',
    'eval', 'exec', '__import__', 'globals', 'locals',
    'open', 'file', 'compile'
]

# 禁止使用的危险函数
FORBIDDEN_FUNCTIONS = [
    'eval', 'exec', '__import__', 'compile',
]


def security_scan(code: str) -> tuple[bool, str]:
    """
    对策略代码进行安全扫描（AST静态分析）

    Returns:
        (is_safe, error_message)
    """
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return False, f"语法错误: {e}"

    # 遍历AST节点
    for node in ast.walk(tree):
        # 检查导入语句
        if isinstance(node, ast.Import):
            for alias in node.names:
                module_name = alias.name.split('.')[0]
                if module_name in FORBIDDEN_MODULES:
                    return False, f"禁止导入危险模块: {alias.name}"
                # 检查动态导入别名
                if alias.name == '__import__':
                    return False, "禁止使用 __import__"

        elif isinstance(node, ast.ImportFrom):
            module_name = node.module.split('.')[0] if node.module else ''
            if module_name in FORBIDDEN_MODULES:
                return False, f"禁止导入危险模块: {node.module}"

        # 检查函数调用
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                if node.func.id in FORBIDDEN_FUNCTIONS:
                    return False, f"禁止使用危险函数: {node.func.id}"
            elif isinstance(node.func, ast.Attribute):
                if node.func.attr in FORBIDDEN_FUNCTIONS:
                    return False, f"禁止使用危险函数: {node.func.attr}"

        # 检查属性访问（如 __builtins__）
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith('__') and node.attr.endswith('__'):
                if node.attr in ['__builtins__', '__import__']:
                    return False, f"禁止访问: {node.attr}"

    return True, ""


# ============================================================
# API 接口
# ============================================================

@router.post("/save", summary="保存自定义策略")
async def save_strategy(
    data: StrategyCodeCreate,
    current_user: Optional[dict] = Depends(get_optional_user),
):
    """保存用户编写的策略代码"""
    try:
        user_id = str(current_user.get("user_id", "default")) if current_user else "default"

        # 1. 安全检查
        is_safe, error_msg = security_scan(data.code)
        if not is_safe:
            raise HTTPException(400, f"代码安全检查未通过: {error_msg}")

        # 2. 加密代码
        encrypted_code = encryption_manager.encrypt(data.code)

        # 3. 生成策略ID
        strategy_id = str(uuid.uuid4())

        # 4. 保存到数据库
        db_manager.execute(text("""
            INSERT INTO user_strategies 
            (id, user_id, name, description, code, strategy_type, status, version, created_at, updated_at)
            VALUES 
            (:id, :user_id, :name, :description, :code, 'custom', 'draft', 1, :created_at, :updated_at)
        """), {
            "id": strategy_id,
            "user_id": user_id,
            "name": data.name,
            "description": data.description,
            "code": encrypted_code,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        })

        logger.info(f"自定义策略已保存: {strategy_id}, user={user_id}")
        return {"id": strategy_id, "status": "draft", "message": "策略已保存"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"保存自定义策略失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/list", summary="获取自定义策略列表")
async def list_strategies(
    status: Optional[str] = None,
    current_user: Optional[dict] = Depends(get_optional_user),
):
    """获取当前用户的所有自定义策略"""
    try:
        user_id = str(current_user.get("user_id", "default")) if current_user else "default"

        conditions = ["user_id = :user_id"]
        params = {"user_id": user_id}

        if status:
            conditions.append("status = :status")
            params["status"] = status

        where_clause = " AND ".join(conditions)

        rows = db_manager.fetch_all(text(f"""
            SELECT id, name, description, strategy_type, status, version, 
                   created_at, updated_at, deployed_at
            FROM user_strategies
            WHERE {where_clause}
            ORDER BY updated_at DESC
        """), params)

        return {"items": [dict(row) for row in rows]}

    except Exception as e:
        logger.error(f"获取自定义策略列表失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/{strategy_id}", summary="获取自定义策略源码")
async def get_strategy(
    strategy_id: str,
    current_user: Optional[dict] = Depends(get_optional_user),
):
    """获取策略详情和源码（解密后）"""
    try:
        user_id = str(current_user.get("user_id", "default")) if current_user else "default"

        row = db_manager.fetch_one(text("""
            SELECT * FROM user_strategies 
            WHERE id = :id AND user_id = :user_id
        """), {"id": strategy_id, "user_id": user_id})

        if not row:
            raise HTTPException(404, "策略不存在或无权限")

        result = dict(row)

        # 解密代码
        try:
            result['code'] = encryption_manager.decrypt(result['code'])
        except Exception:
            result['code'] = ""

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取自定义策略失败: {e}")
        raise HTTPException(500, str(e))


@router.delete("/{strategy_id}", summary="删除自定义策略")
async def delete_strategy(
    strategy_id: str,
    current_user: Optional[dict] = Depends(get_optional_user),
):
    """删除自定义策略（如果未部署）"""
    try:
        user_id = str(current_user.get("user_id", "default")) if current_user else "default"

        row = db_manager.fetch_one(text("""
            SELECT status FROM user_strategies 
            WHERE id = :id AND user_id = :user_id
        """), {"id": strategy_id, "user_id": user_id})

        if not row:
            raise HTTPException(404, "策略不存在或无权限")

        if row['status'] == 'active':
            raise HTTPException(400, "策略已部署，请先卸载再删除")

        db_manager.execute(text("""
            DELETE FROM user_strategies 
            WHERE id = :id AND user_id = :user_id
        """), {"id": strategy_id, "user_id": user_id})

        logger.info(f"自定义策略已删除: {strategy_id}, user={user_id}")
        return {"message": "策略已删除"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除自定义策略失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/{strategy_id}/verify", summary="验证策略语法")
async def verify_strategy(
    strategy_id: str,
    current_user: Optional[dict] = Depends(get_optional_user),
):
    """验证策略是否符合BaseStrategy规范"""
    try:
        user_id = str(current_user.get("user_id", "default")) if current_user else "default"

        row = db_manager.fetch_one(text("""
            SELECT code FROM user_strategies 
            WHERE id = :id AND user_id = :user_id
        """), {"id": strategy_id, "user_id": user_id})

        if not row:
            raise HTTPException(404, "策略不存在或无权限")

        code = encryption_manager.decrypt(row['code'])

        # 1. 语法检查
        try:
            ast.parse(code)
        except SyntaxError as e:
            return {"valid": False, "message": f"语法错误: {e}"}

        # 2. 安全检查
        is_safe, error_msg = security_scan(code)
        if not is_safe:
            return {"valid": False, "message": f"安全检查未通过: {error_msg}"}

        # 3. 检查是否包含 BaseStrategy 子类
        try:
            # 简单检查：是否包含 "BaseStrategy" 字符串
            if "BaseStrategy" not in code:
                return {"valid": False, "message": "策略必须继承 BaseStrategy"}

            # 检查是否定义了 STRATEGY_ID
            if "STRATEGY_ID" not in code:
                return {"valid": False, "message": "策略必须定义 STRATEGY_ID"}

            # 检查是否实现了 on_bar 方法
            if "def on_bar" not in code:
                return {"valid": False, "message": "策略必须实现 on_bar 方法"}

        except Exception as e:
            return {"valid": False, "message": f"策略规范检查失败: {e}"}

        # 更新状态
        db_manager.execute(text("""
            UPDATE user_strategies SET status = 'verified', updated_at = :updated_at
            WHERE id = :id AND user_id = :user_id
        """), {"id": strategy_id, "user_id": user_id, "updated_at": datetime.now()})

        return {"valid": True, "message": "策略验证通过"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"验证策略失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/{strategy_id}/deploy", summary="部署策略")
async def deploy_strategy(
    strategy_id: str,
    environment: str = "sim",
    current_user: Optional[dict] = Depends(get_optional_user),
):
    """将自定义策略部署到运行时环境（热加载）"""
    try:
        user_id = str(current_user.get("user_id", "default")) if current_user else "default"

        row = db_manager.fetch_one(text("""
            SELECT code, name FROM user_strategies 
            WHERE id = :id AND user_id = :user_id
        """), {"id": strategy_id, "user_id": user_id})

        if not row:
            raise HTTPException(404, "策略不存在或无权限")

        code = encryption_manager.decrypt(row['code'])

        # 1. 部署前验证
        is_safe, error_msg = security_scan(code)
        if not is_safe:
            raise HTTPException(400, f"安全检查未通过: {error_msg}")

        # 2. 热加载部署
        result = HotStrategyLoader.deploy(strategy_id, code, user_id)

        # 3. 更新状态
        db_manager.execute(text("""
            UPDATE user_strategies 
            SET status = 'active', deployed_at = :deployed_at, updated_at = :updated_at
            WHERE id = :id AND user_id = :user_id
        """), {
            "id": strategy_id,
            "user_id": user_id,
            "deployed_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        })

        logger.info(f"策略已部署: {strategy_id}, env={environment}, user={user_id}")
        return {
            "message": f"策略已部署到 {environment} 环境",
            "strategy_id": strategy_id,
            "status": "active"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"部署策略失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/{strategy_id}/undeploy", summary="卸载策略")
async def undeploy_strategy(
    strategy_id: str,
    current_user: Optional[dict] = Depends(get_optional_user),
):
    """从运行时环境卸载策略"""
    try:
        user_id = str(current_user.get("user_id", "default")) if current_user else "default"

        row = db_manager.fetch_one(text("""
            SELECT status FROM user_strategies 
            WHERE id = :id AND user_id = :user_id
        """), {"id": strategy_id, "user_id": user_id})

        if not row:
            raise HTTPException(404, "策略不存在或无权限")

        # 热卸载
        HotStrategyLoader.undeploy(strategy_id)

        # 更新状态
        db_manager.execute(text("""
            UPDATE user_strategies 
            SET status = 'inactive', updated_at = :updated_at
            WHERE id = :id AND user_id = :user_id
        """), {"id": strategy_id, "user_id": user_id, "updated_at": datetime.now()})

        logger.info(f"策略已卸载: {strategy_id}, user={user_id}")
        return {"message": "策略已卸载"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"卸载策略失败: {e}")
        raise HTTPException(500, str(e))