#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/main.py

"""
AgiQuant 量化交易系统 - 主入口

设计原则（核心）：
1. 启动时仅加载核心模块，不导入任何第三方数据源/执行器
2. 所有第三方适配器采用懒加载，首次调用时动态导入
3. 启动时不调用任何第三方认证功能（如 login、connect）
4. 确保 init_db.py 等工具脚本不依赖第三方包

这样做的好处：
- 系统启动速度快（不加载未使用的第三方库）
- 用户无需安装所有数据源 SDK，只需安装需要的
- 避免第三方包版本冲突（如 protobuf 冲突）
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
import os

# ==================== 导入 API 路由 ====================
# 注意：这些路由导入的是函数定义，不触发第三方库加载
from src.api.v1_api import router as v1_router
from src.api.auth_api import router as auth_router
from src.api.ws_market_api import router as ws_market_router

# ==================== 创建应用 ====================
app = FastAPI(
    title="AgiQuant 量化交易系统",
    description="基于江恩（W.D. Gann）交易理论的AI量化交易系统",
    version="5.3.0",
)

# ==================== 配置 CORS ====================
# 生产环境应设置为具体域名
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS if ALLOWED_ORIGINS != ["*"] else ["*"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# ==================== 注册 API 路由 ====================
# 认证路由（不需要 /api/v1 前缀）
app.include_router(auth_router, prefix="/api")

# API 路由（v1_router 已包含 /v1 前缀）
app.include_router(v1_router, prefix="/api")

# WebSocket 行情推送路由
app.include_router(ws_market_router, prefix="/api/v1", tags=["WebSocket行情"])


# ==================== 健康检查接口 ====================
@app.get("/health")
async def health_check():
    """
    健康检查接口

    用于监控系统运行状态，不依赖任何第三方服务。
    返回系统版本号和状态。
    """
    return {"status": "ok", "version": "5.3.0"}


# ==================== 启动入口 ====================
def start():
    """
    启动服务（用于 console_scripts 入口）

    安装后可通过命令行执行 agiquant 启动服务。
    """
    import uvicorn
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)


if __name__ == "__main__":
    # 直接运行 python src/main.py 时启动服务
    import uvicorn
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)