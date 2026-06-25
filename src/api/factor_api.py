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
import pandas as pd
from src.core.factors.factor_registry import FactorRegistry
from src.core.factors.factor_engine import FactorEngine
from src.core.analysis.factor_evaluator import FactorEvaluator
from src.core.data.data_source_factory import data_source_factory
from src.core.utils.logger import logger
from src.api.dependencies import get_current_user, require_permission, require_permission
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
    current_user: dict = Depends(get_current_user)
):
    """获取所有因子列表"""
    try:
        # 获取内置因子
        factors = registry.list(category)

        # TODO: 从数据库获取自定义因子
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
    current_user: dict = Depends(get_current_user)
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
    current_user: dict = Depends(require_permission("factor:create"))
):
    """注册自定义因子"""
    user_id = current_user.get("id")

    try:
        # 检查是否已存在
        existing = registry.get(request.name)
        if existing:
            raise HTTPException(400, f"因子已存在: {request.name}")

        # 注册到因子注册中心
        # 注意：实际注册需要将formula转换为可调用函数
        registry.register(
            name=request.name,
            category=request.category,
            func=None,  # TODO: 解析formula为可调用函数
            params_schema=request.params_schema
        )

        # TODO: 保存到数据库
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
    current_user: dict = Depends(require_permission("factor:evaluate"))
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

        logger.info(f"因子评估完成: {request.factor_name}, user={current_user.get('id')}")
        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"评估因子失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/builtin/technical", summary="获取内置技术因子")
async def get_technical_factors(
    current_user: dict = Depends(get_current_user)
):
    """获取所有内置技术因子（17个）"""
    return {
        "items": registry.list("technical"),
        "count": len(registry.list("technical"))
    }


@router.get("/builtin/fundamental", summary="获取内置基本面因子")
async def get_fundamental_factors(
    current_user: dict = Depends(get_current_user)
):
    """获取所有内置基本面因子（16个）"""
    return {
        "items": registry.list("fundamental"),
        "count": len(registry.list("fundamental"))
    }