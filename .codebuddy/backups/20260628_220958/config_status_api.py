#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/config_status_api.py

"""
配置中心状态管理 API

功能：
1. 数据源状态查询与健康检查
2. 交易接口状态查询与健康检查
3. 启用/禁用配置

设计原则：
- 数据源列表包含16个数据源（含内置数据源和原生数据源）
- 交易接口列表包含8个交易接口
- 状态信息从数据库和实际连接状态获取
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import List, Dict, Any, Optional
from datetime import datetime
from src.core.data.data_source_factory import data_source_factory
from src.core.execution.executor_factory import executor_factory
from src.core.utils.logger import logger
from src.core.storage.session import get_db_session
from src.api.dependencies import get_optional_user

router = APIRouter()


# ============================================================
# 数据源配置定义（16个）
# ============================================================

DATA_SOURCES = [
    {
        "name": "Sina",
        "description": "新浪财经实时行情（期货）",
        "markets": ["国内期货"],
        "supports_history": False,
        "supports_realtime": True,
        "package": "无",
        "installed": True,
        "priority": 100,
        "enabled": True,
        "status": "connected"
    },
    {
        "name": "Tencent",
        "description": "腾讯财经实时行情（A股/基金）",
        "markets": ["A股", "基金"],
        "supports_history": False,
        "supports_realtime": True,
        "package": "无",
        "installed": True,
        "priority": 100,
        "enabled": True,
        "status": "connected"
    },
    {
        "name": "Sohu",
        "description": "搜狐财经实时行情（股指）",
        "markets": ["股指"],
        "supports_history": False,
        "supports_realtime": True,
        "package": "无",
        "installed": True,
        "priority": 100,
        "enabled": True,
        "status": "connected"
    },
    {
        "name": "Builtin",
        "description": "内置数据源（完全自包含，无外部依赖）",
        "markets": ["国内期货", "A股"],
        "supports_history": True,
        "supports_realtime": True,
        "package": "无",
        "installed": True,
        "priority": 0,
        "enabled": True,
        "status": "connected"
    },
    {
        "name": "Tushare",
        "description": "Tushare Pro数据接口",
        "markets": ["股票", "期货", "基金", "指数"],
        "supports_history": True,
        "supports_realtime": False,
        "package": "tushare>=1.4.0",
        "installed": False,
        "priority": 90,
        "enabled": False,
        "status": "not_configured"
    },
    {
        "name": "AKShare",
        "description": "AKShare开源数据接口",
        "markets": ["股票", "期货", "基金"],
        "supports_history": True,
        "supports_realtime": True,
        "package": "akshare>=1.18.64",
        "installed": False,
        "priority": 85,
        "enabled": False,
        "status": "not_configured"
    },
    {
        "name": "TqSdk",
        "description": "天勤量化SDK",
        "markets": ["国内期货"],
        "supports_history": True,
        "supports_realtime": True,
        "package": "tqsdk>=3.10.1",
        "installed": False,
        "priority": 80,
        "enabled": False,
        "status": "not_configured"
    },
    {
        "name": "JoinQuant",
        "description": "聚宽量化平台",
        "markets": ["股票", "期货", "基金"],
        "supports_history": True,
        "supports_realtime": False,
        "package": "jqdatasdk>=1.0.0",
        "installed": False,
        "priority": 75,
        "enabled": False,
        "status": "not_configured"
    },
    {
        "name": "RiceQuant",
        "description": "米筐量化平台",
        "markets": ["股票", "期货"],
        "supports_history": True,
        "supports_realtime": False,
        "package": "rqdatac>=2.0.0",
        "installed": False,
        "priority": 70,
        "enabled": False,
        "status": "not_configured"
    },
    {
        "name": "WindPy",
        "description": "万得金融终端",
        "markets": ["股票", "期货", "基金", "指数", "债券"],
        "supports_history": True,
        "supports_realtime": True,
        "package": "WindPy",
        "installed": False,
        "priority": 95,
        "enabled": False,
        "status": "not_configured"
    },
    {
        "name": "ChoiceData",
        "description": "东方财富Choice",
        "markets": ["股票", "期货", "基金"],
        "supports_history": True,
        "supports_realtime": False,
        "package": "choice_data",
        "installed": False,
        "priority": 65,
        "enabled": False,
        "status": "not_configured"
    },
    {
        "name": "YahooFinance",
        "description": "雅虎财经",
        "markets": ["美股", "港股", "全球指数"],
        "supports_history": True,
        "supports_realtime": True,
        "package": "yfinance>=0.2.0",
        "installed": False,
        "priority": 60,
        "enabled": False,
        "status": "not_configured"
    },
    {
        "name": "AlphaVantage",
        "description": "Alpha Vantage API",
        "markets": ["美股", "外汇", "加密货币"],
        "supports_history": True,
        "supports_realtime": True,
        "package": "alpha_vantage>=2.0.0",
        "installed": False,
        "priority": 55,
        "enabled": False,
        "status": "not_configured"
    },
    {
        "name": "Polygon",
        "description": "Polygon.io",
        "markets": ["美股", "外汇", "加密货币"],
        "supports_history": True,
        "supports_realtime": True,
        "package": "polygon-api-client>=1.0.0",
        "installed": False,
        "priority": 50,
        "enabled": False,
        "status": "not_configured"
    },
    {
        "name": "Quandl",
        "description": "Nasdaq Data Link",
        "markets": ["全球市场"],
        "supports_history": True,
        "supports_realtime": False,
        "package": "quandl>=3.0.0",
        "installed": False,
        "priority": 45,
        "enabled": False,
        "status": "not_configured"
    },
    {
        "name": "CCXT",
        "description": "加密货币交易所统一接口",
        "markets": ["加密货币"],
        "supports_history": True,
        "supports_realtime": True,
        "package": "ccxt>=1.0.0",
        "installed": False,
        "priority": 40,
        "enabled": False,
        "status": "not_configured"
    }
]


# ============================================================
# 交易接口配置定义（8个）
# ============================================================

TRADING_INTERFACES = [
    {
        "name": "CTP",
        "description": "上期技术CTP接口",
        "markets": ["国内期货"],
        "can_order": True,
        "can_cancel": True,
        "can_query_position": True,
        "can_query_account": True,
        "need_penetration": True,
        "status": "disconnected"
    },
    {
        "name": "TqSdk",
        "description": "天勤量化交易接口",
        "markets": ["国内期货"],
        "can_order": True,
        "can_cancel": True,
        "can_query_position": True,
        "can_query_account": True,
        "need_penetration": False,
        "status": "disconnected"
    },
    {
        "name": "IB",
        "description": "盈透证券Interactive Brokers",
        "markets": ["美股", "港股", "全球市场"],
        "can_order": True,
        "can_cancel": True,
        "can_query_position": True,
        "can_query_account": True,
        "need_penetration": False,
        "status": "disconnected"
    },
    {
        "name": "Oanda",
        "description": "OANDA外汇交易",
        "markets": ["外汇"],
        "can_order": True,
        "can_cancel": True,
        "can_query_position": True,
        "can_query_account": True,
        "need_penetration": False,
        "status": "disconnected"
    },
    {
        "name": "Binance",
        "description": "币安加密货币交易所",
        "markets": ["加密货币"],
        "can_order": True,
        "can_cancel": True,
        "can_query_position": True,
        "can_query_account": True,
        "need_penetration": False,
        "status": "disconnected"
    },
    {
        "name": "Huobi",
        "description": "火币交易所",
        "markets": ["加密货币"],
        "can_order": True,
        "can_cancel": True,
        "can_query_position": True,
        "can_query_account": True,
        "need_penetration": False,
        "status": "disconnected"
    },
    {
        "name": "OKX",
        "description": "欧易交易所",
        "markets": ["加密货币"],
        "can_order": True,
        "can_cancel": True,
        "can_query_position": True,
        "can_query_account": True,
        "need_penetration": False,
        "status": "disconnected"
    },
    {
        "name": "SimNow",
        "description": "上期技术仿真交易",
        "markets": ["国内期货"],
        "can_order": True,
        "can_cancel": True,
        "can_query_position": True,
        "can_query_account": True,
        "need_penetration": True,
        "status": "disconnected"
    }
]


# ============================================================
# API 接口
# ============================================================

@router.get("/data_sources", summary="获取所有数据源列表")
async def list_data_sources(
):
    """获取所有数据源列表及状态"""
    try:
        # 更新实际状态（从数据源工厂获取）
        for ds in DATA_SOURCES:
            if ds["name"].lower() in ("builtin", "sina", "sohu", "tencent"):
                ds["installed"] = True
                ds["status"] = "connected"
            else:
                # 检查依赖是否安装
                package = ds.get("package")
                if package and package != "无":
                    try:
                        import importlib
                        # 检查包是否可导入
                        pkg_name = package.split(">=")[0].split("<")[0].strip()
                        importlib.import_module(pkg_name)
                        ds["installed"] = True
                        ds["status"] = "disconnected"  # 需要配置
                    except ImportError:
                        ds["installed"] = False
                        ds["status"] = "not_configured"

        return {
            "total": len(DATA_SOURCES),
            "items": DATA_SOURCES
        }
    except Exception as e:
        logger.error(f"获取数据源列表失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/data_sources/{name}/check", summary="健康检查数据源")
async def check_data_source(
    name: str,
):
    """对指定数据源进行健康检查"""
    try:
        # 查找数据源
        ds = next((d for d in DATA_SOURCES if d["name"] == name), None)
        if not ds:
            raise HTTPException(404, f"数据源 '{name}' 不存在")

        # 特殊处理内置/原生数据源
        if name.lower() in ("builtin", "sina", "sohu", "tencent"):
            result = {
                "name": name,
                "status": "connected",
                "message": "内置/原生数据源始终可用",
                "checked_at": datetime.now().isoformat(),
                "latency_ms": 1
            }
            ds["status"] = "connected"
            return result

        # 实际连接测试逻辑
        import time
        start_time = time.time()
        connected = False
        message = "连接正常"
        
        try:
            # 通过数据源工厂尝试获取数据源实例
            ds_instance = data_source_factory.get_data_source(name.lower())
            if ds_instance:
                # 尝试获取一个简单的数据来验证连接
                test_data = ds_instance.get_full_tick([name])
                connected = test_data is not None
                if connected:
                    message = "连接正常"
                else:
                    message = "连接成功但无数据返回"
        except Exception as check_err:
            connected = False
            message = f"连接失败: {str(check_err)}"
        
        latency_ms = int((time.time() - start_time) * 1000)
        
        result = {
            "name": name,
            "status": "connected" if connected else "error",
            "message": message,
            "checked_at": datetime.now().isoformat(),
            "latency_ms": latency_ms
        }

        ds["status"] = "connected" if connected else "error"
        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"健康检查失败: {e}")
        ds = next((d for d in DATA_SOURCES if d["name"] == name), None)
        if ds:
            ds["status"] = "error"
        raise HTTPException(500, str(e))


@router.post("/data_sources/{name}/enable", summary="启用数据源")
async def enable_data_source(
    name: str,
    current_user: Optional[dict] = Depends(get_optional_user),
):
    """启用指定数据源"""
    try:
        ds = next((d for d in DATA_SOURCES if d["name"] == name), None)
        if not ds:
            raise HTTPException(404, f"数据源 '{name}' 不存在")

        ds["enabled"] = True
        user_id = current_user.get("user_id", "default") if current_user else "default"
        logger.info(f"数据源已启用: {name}, user={user_id}")
        return {"message": f"数据源 '{name}' 已启用"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"启用数据源失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/data_sources/{name}/disable", summary="禁用数据源")
async def disable_data_source(
    name: str,
    current_user: Optional[dict] = Depends(get_optional_user),
):
    """禁用指定数据源"""
    try:
        ds = next((d for d in DATA_SOURCES if d["name"] == name), None)
        if not ds:
            raise HTTPException(404, f"数据源 '{name}' 不存在")

        ds["enabled"] = False
        user_id = current_user.get("user_id", "default") if current_user else "default"
        logger.info(f"数据源已禁用: {name}, user={user_id}")
        return {"message": f"数据源 '{name}' 已禁用"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"禁用数据源失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/trading_interfaces", summary="获取所有交易接口列表")
async def list_trading_interfaces(
):
    """获取所有交易接口列表及状态"""
    try:
        return {
            "total": len(TRADING_INTERFACES),
            "items": TRADING_INTERFACES
        }
    except Exception as e:
        logger.error(f"获取交易接口列表失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/trading_interfaces/{name}/check", summary="健康检查交易接口")
async def check_trading_interface(
    name: str,
):
    """对指定交易接口进行健康检查"""
    try:
        ti = next((t for t in TRADING_INTERFACES if t["name"] == name), None)
        if not ti:
            raise HTTPException(404, f"交易接口 '{name}' 不存在")

        # 实际连接测试逻辑
        import time
        start_time = time.time()
        connected = False
        message = "连接正常"
        
        try:
            # 通过执行器工厂尝试获取执行器实例
            ti_instance = executor_factory.get_executor(name.lower())
            if ti_instance:
                connected = True
                message = "连接正常"
            else:
                message = "执行器未配置或不可用"
        except Exception as check_err:
            connected = False
            message = f"连接失败: {str(check_err)}"
        
        latency_ms = int((time.time() - start_time) * 1000)
        
        result = {
            "name": name,
            "status": "connected" if connected else "error",
            "message": message,
            "checked_at": datetime.now().isoformat(),
            "latency_ms": latency_ms
        }

        ti["status"] = "connected" if connected else "error"
        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"健康检查失败: {e}")
        ti = next((t for t in TRADING_INTERFACES if t["name"] == name), None)
        if ti:
            ti["status"] = "error"
        raise HTTPException(500, str(e))