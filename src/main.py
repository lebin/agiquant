#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/main.py

"""
AgiQuant 量化交易系统 - 主入口

统一服务：
- /api/v1/*  → FastAPI 业务 API
- /admin/*   → Django Admin 管理后台
- /static/*  → 静态文件
- /health    → 健康检查
"""

import os
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.wsgi import WSGIMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse

# ==================== 导入 API 路由 ====================
from src.api.v1_api import router as v1_router
from src.api.auth_api import router as auth_router
from src.api.ws_market_api import router as ws_market_router

# ==================== 创建应用 ====================
app = FastAPI(
    title="AgiQuant 量化交易系统",
    description="基于江恩（W.D. Gann）交易理论的AI量化交易系统",
    version="5.3.0",
)

# ==================== CORS ====================
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS if ALLOWED_ORIGINS != ["*"] else ["*"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# ==================== 注册 FastAPI 路由 ====================
app.include_router(auth_router, prefix="/api")
app.include_router(v1_router, prefix="/api")
app.include_router(ws_market_router, prefix="/api/v1")

# ==================== 健康检查 ====================
@app.get("/health")
async def health_check():
    return {"status": "ok", "version": "5.3.0"}

# ==================== ★ 挂载静态文件 ====================
admin_static = Path(__file__).parent / "admin" / "static" / "agiquant"
if admin_static.exists():
    app.mount("/static/agiquant", StaticFiles(directory=str(admin_static)), name="agiquant_static")
    print(f"✅ 自定义静态文件已挂载: {admin_static}")

# Django 原生静态文件
django_static = Path(__file__).parent / "admin" / "static"
if django_static.exists():
    app.mount("/static", StaticFiles(directory=str(django_static)), name="static")
    print(f"✅ Django 静态文件已挂载: {django_static}")

# ==================== ★ 挂载 Django Admin ====================
try:
    admin_path = Path(__file__).parent / "admin"
    sys.path.insert(0, str(admin_path.parent))
    sys.path.insert(0, str(admin_path))

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

    from django.core.wsgi import get_wsgi_application
    django_app = get_wsgi_application()

    app.mount("/admin", WSGIMiddleware(django_app))
    print("✅ Django Admin 已挂载: http://localhost:8000/admin")

    @app.get("/")
    async def root():
        return RedirectResponse(url="/admin")

except ImportError as e:
    print(f"⚠️ Django 未安装: {e}")
    @app.get("/")
    async def root():
        return {"message": "AgiQuant API Server", "docs": "/docs"}
except Exception as e:
    print(f"⚠️ Django 挂载失败: {e}")
    @app.get("/")
    async def root():
        return {"message": "AgiQuant API Server (Admin 不可用)", "docs": "/docs"}

# ==================== 启动 ====================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)