#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/main.py

"""
AgiQuant 量化交易系统 - 主入口
"""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pathlib import Path

# ==================== 导入 API 路由 ====================
from src.api.v1_api import router as v1_router
from src.api.account_api import router as account_router
from src.api.third_party_config_api import router as third_party_config_router

# ==================== 导入 Web 路由 ====================
from src.web.web_routes import router as web_router

# ==================== 创建应用 ====================
app = FastAPI(
    title="AgiQuant 量化交易系统",
    description="基于江恩理论的AI量化交易系统",
    version="5.2.0",
)

# ==================== 注册 API 路由 ====================
app.include_router(v1_router, prefix="/api/v1")

# 账户管理路由（独立挂载）
app.include_router(account_router, prefix="/api/v1")

# 第三方配置路由（独立挂载）
app.include_router(third_party_config_router, prefix="/api/v1")

# ==================== 注册 Web 控制台路由 ====================
app.include_router(web_router)

# ==================== 挂载静态文件目录 ====================
static_dir = Path("src/web/static")
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


# ==================== 健康检查接口 ====================
@app.get("/health")
async def health_check():
    """健康检查接口"""
    return {"status": "ok", "version": "5.2.0"}


# ==================== 启动入口 ====================
def start():
    """启动服务（用于 console_scripts 入口）"""
    import uvicorn
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)