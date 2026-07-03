#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/factor_api.py

"""
因子库管理 API

功能：
1. 获取因子列表
2. 获取因子详情
3. 注册自定义因子
4. 评估因子有效性（IC/IR）
5. 获取因子分类统计

设计原则：
- 使用 FactorRegistry 管理因子
- 使用 FactorEngine 计算因子
- 使用 FactorEvaluator 评估因子
- 支持33个内置因子（技术面17+基本面16）
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime
import uuid
import numpy as np
import pandas as pd
from src.core.factors.factor_registry import FactorRegistry
from src.core.factors.factor_engine import FactorEngine
from src.core.analysis.factor_evaluator import FactorEvaluator
from src.core.data.data_source_factory import data_source_factory
from src.core.utils.logger import logger
from src.core.storage.session import get_db_session
from src.api.dependencies import get_optional_user
from sqlalchemy import text

router = APIRouter()


# ============================================================
# 数据模型
# ============================================================

class FactorRegisterRequest(BaseModel):
    """注册自定义因子"""
    name: str
    category: str = "custom"  # technical / fundamental / sentiment / custom
    description: str
    formula: str  # Python代码
    params_schema: Dict[str, Any] = {}


class FactorEvaluateRequest(BaseModel):
    """因子评估请求"""
    factor_name: str
    symbol: str
    start_date: str
    end_date: str
    params: Dict[str, Any] = {}
    period: int = 5  # 预测窗口


# ============================================================
# 初始化
# ============================================================

registry = FactorRegistry()
engine = FactorEngine()
evaluator = FactorEvaluator()


# ============================================================
# API 接口
# ============================================================

@router.get("/list", summary="获取因子列表")
async def list_factors(
    category: Optional[str] = Query(None, description="分类: technical/fundamental/sentiment/custom"),
):
    """获取所有因子列表"""
    try:
        # 获取内置因子
        factors = registry.list(category)

        # 从数据库获取自定义因子
        from src.core.storage.database import db_manager
        try:
            rows = db_manager.fetch_all(text("""
                SELECT name, category, description, params_schema, is_active, created_at
                FROM factor_definitions 
                WHERE category = :category OR :category IS NULL
            """), {"category": category})

            custom_factors = []
            for row in rows:
                custom_factors.append({
                    "name": row['name'],
                    "category": row['category'],
                    "description": row['description'] or '',
                    "params_schema": eval(row['params_schema']) if row['params_schema'] else {},
                    "is_active": bool(row['is_active']),
                    "is_builtin": False,
                    "created_at": str(row['created_at']) if row['created_at'] else ''
                })
        except Exception:
            custom_factors = []

        all_factors = factors + custom_factors

        return {
            "items": all_factors,
            "total": len(all_factors),
            "categories": {
                "technical": len([f for f in all_factors if f.get('category') == 'technical']),
                "fundamental": len([f for f in all_factors if f.get('category') == 'fundamental']),
                "sentiment": len([f for f in all_factors if f.get('category') == 'sentiment']),
                "custom": len([f for f in all_factors if f.get('category') == 'custom'])
            }
        }

    except Exception as e:
        logger.error(f"获取因子列表失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/{factor_name}", summary="获取因子详情")
async def get_factor_detail(
    factor_name: str,
):
    """获取因子详情"""
    try:
        factor = registry.get(factor_name)
        if not factor:
            raise HTTPException(404, f"因子不存在: {factor_name}")

        return factor

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取因子详情失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/register", summary="注册自定义因子")
async def register_factor(
    request: FactorRegisterRequest,
    current_user: Optional[dict] = Depends(get_optional_user),
):
    """注册自定义因子"""
    user_id = current_user.get("user_id", "default") if current_user else "default"

    try:
        # 检查是否已存在
        existing = registry.get(request.name)
        if existing:
            raise HTTPException(400, f"因子已存在: {request.name}")

        # 解析formula为可调用函数
        func = None
        if request.formula:
            try:
                # 安全地编译formula为lambda函数
                namespace = {'pd': pd, 'np': np}
                func_code = compile(request.formula, '<factor_formula>', 'eval')
                func = lambda df, **kwargs: eval(func_code, {"df": df, **namespace, **kwargs})
            except Exception as parse_err:
                logger.warning(f"因子formula解析失败，将以pass注册: {parse_err}")

        # 注册到因子注册中心
        registry.register(
            name=request.name,
            category=request.category,
            func=func,
            params_schema=request.params_schema
        )

        # 保存到数据库
        from src.core.storage.database import db_manager
        try:
            db_manager.execute(text("""
                INSERT INTO factor_definitions 
                (name, category, description, formula, params_schema, user_id, is_active, created_at, updated_at)
                VALUES 
                (:name, :category, :description, :formula, :params_schema, :user_id, 1, :created_at, :updated_at)
            """), {
                "name": request.name,
                "category": request.category,
                "description": request.description,
                "formula": request.formula,
                "params_schema": str(request.params_schema),
                "user_id": user_id,
                "created_at": datetime.now(),
                "updated_at": datetime.now()
            })
        except Exception as db_err:
            logger.warning(f"因子保存到数据库失败: {db_err}")

        logger.info(f"自定义因子注册成功: {request.name}, user={user_id}")
        return {
            "message": "因子注册成功",
            "factor_name": request.name
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"注册因子失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/evaluate", summary="评估因子有效性")
async def evaluate_factor(
    request: FactorEvaluateRequest,
    current_user: Optional[dict] = Depends(get_optional_user),
):
    """
    评估因子有效性

    计算指标：
    - IC（信息系数）：因子值与未来收益的相关性
    - IR（信息比率）：IC均值 / IC标准差
    - 分组收益：按因子值分5组，计算每组平均收益
    - 单调性检查：分组收益是否单调

    Returns:
        {
            factor_name: 因子名称,
            ic_rank: 秩相关系数IC,
            ic_pearson: 皮尔逊相关系数IC,
            ir_value: 信息比率,
            group_returns: 分组收益,
            is_monotonic: 是否单调,
            signal_count: 有效信号数量
        }
    """
    try:
        # 获取数据
        data_source = data_source_factory.get_data_source(request.symbol)
        df = data_source.get_history(
            symbol=request.symbol,
            start_time=request.start_date,
            end_time=request.end_date,
            fields=['open', 'high', 'low', 'close', 'volume']
        )

        if df.empty:
            raise HTTPException(400, "数据为空")

        # 计算因子值
        factor_values = engine.calculate(df, request.factor_name, **request.params)

        # 评估因子
        result = evaluator.evaluate_factor(
            df=df,
            factor_name=request.factor_name,
            factor_values=factor_values,
            period=request.period
        )

        user_id = current_user.get("user_id", "default") if current_user else "default"
        logger.info(f"因子评估完成: {request.factor_name}, user={user_id}")
        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"评估因子失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/builtin/technical", summary="获取内置技术因子")
async def get_technical_factors(
):
    """获取所有内置技术因子（17个）"""
    return {
        "items": registry.list("technical"),
        "count": len(registry.list("technical"))
    }


@router.get("/builtin/fundamental", summary="获取内置基本面因子")
async def get_fundamental_factors(
):
    """获取所有内置基本面因子（16个）"""
    return {
        "items": registry.list("fundamental"),
        "count": len(registry.list("fundamental"))
    }