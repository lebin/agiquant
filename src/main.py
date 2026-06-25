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
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os

# ==================== 导入 API 路由 ====================
from src.api.v1_api import router as v1_router
from src.api.auth_api import router as auth_router
from src.api.ws_market_api import router as ws_market_router

# ==================== ★ 导入 Admin ====================
from src.admin.site import admin_site

# ==================== 创建应用 ====================
app = FastAPI(
    title="AgiQuant 量化交易系统",
    description="基于江恩（W.D. Gann）交易理论的AI量化交易系统",
    version="5.3.0",
)

# ==================== 配置 CORS ====================
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS if ALLOWED_ORIGINS != ["*"] else ["*"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# ==================== ★ 注册 Admin（优先挂载，确保根路径访问） ====================
admin_site.mount_app(app)

# ==================== 注册 API 路由 ====================
app.include_router(auth_router, prefix="/api")
app.include_router(v1_router, prefix="/api")
app.include_router(ws_market_router, prefix="/api/v1", tags=["WebSocket行情"])

# ==================== 健康检查 ====================
@app.get("/health")
async def health_check():
    return {"status": "ok", "version": "5.3.0"}


# ==================== 启动入口 ====================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)