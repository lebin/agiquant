#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/main.py

"""
AgiQuant 量化交易系统 - 主入口

统一服务：
- /api/*      → FastAPI 业务 API + 管理后台 API
- /*          → Vue3 SPA 静态文件
- /health     → 健康检查
- /docs       → API 文档
"""

import os
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, RedirectResponse, Response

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

# ==================== favicon 始终可用 ====================
@app.get("/favicon.ico")
async def favicon():
    # 优先返回 dist 中的 favicon，不存在则用 public 中的
    for p in [
        Path(__file__).parent / "web" / "dist" / "favicon.ico",
        Path(__file__).parent / "web" / "public" / "favicon.ico",
    ]:
        if p.exists():
            return FileResponse(str(p), media_type="image/x-icon")
    return Response(status_code=204)

# ==================== 挂载 Vue3 静态文件 ====================
WEB_DIST = Path(__file__).parent / "web" / "dist"

if WEB_DIST.exists():
    assets_dir = WEB_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="web-assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        """SPA fallback - 所有非API路径返回 index.html 或静态文件"""
        if full_path.startswith("api/") or full_path == "health" or full_path == "docs" or full_path == "openapi.json":
            return None
        file_path = WEB_DIST / full_path
        if file_path.is_file():
            return FileResponse(str(file_path))
        return FileResponse(str(WEB_DIST / "index.html"))

    print(f"✅ Vue3 前端已挂载: {WEB_DIST}")
else:
    print(f"⚠️ Vue3 前端目录不存在: {WEB_DIST}")
    print("   请执行: cd src/web && npm install && npm run build")

    @app.get("/")
    async def root():
        return {"message": "AgiQuant API Server", "docs": "/docs"}

# ==================== 启动 ====================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)
