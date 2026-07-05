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
import threading
from datetime import datetime, time
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, RedirectResponse, Response

# ==================== 导入 API 路由 ====================
from src.api import v1_api, auth_api, ws_market_api, ws_trade_api, ws_monitor_api

# ==================== 创建应用 ====================
app = FastAPI(
    title="AgiQuant 量化交易系统",
    description="基于江恩（W.D. Gann）交易理论的AI量化交易系统",
    version="5.3.0",
)


# ==================== 启动事件：自动检查本地数据更新 ====================

@app.on_event("startup")
async def startup_data_check():
    """
    服务启动时自动检查是否需要下载和更新本地数据文件

    规则：
    1. 仅当今天是非节假日周一~周五（交易日）时才检查
    2. 仅当日盘收盘后（16:30 以后）才下载当日数据
       - 股票市场：15:00 收盘，16:30 后数据基本可用
       - 期货市场：15:00 日盘收盘，16:30 后日线数据可用
    3. 如果本地数据文件已存在，跳过下载
    4. 异步检查，不阻塞服务启动
    """
    def _check():
        try:
            from src.config.trading_hours import TradingHours
            from src.config.settings import settings
            from pathlib import Path

            now = datetime.now()
            today_str = now.strftime("%Y-%m-%d")

            # 1. 检查是否为交易日
            if not TradingHours.is_trading_day(now):
                print(f"[数据检查] {today_str} 非交易日，跳过数据更新")
                return

            # 2. 检查是否已过收盘时间 16:30
            market_close_time = time(16, 30)
            if now.time() < market_close_time:
                print(f"[数据检查] 当前时间 {now.strftime('%H:%M')}，"
                      f"早于收盘时间 16:30，跳过数据更新")
                return

            # 3. 检查本地数据是否已存在（快速检查：是否存在当天的文件）
            data_root = Path(settings.DATA_ROOT).expanduser()
            need_update = False

            # 检查期货数据目录
            for exchange_dir in ['shfe', 'dce', 'czce', 'cffex', 'ine', 'gfex']:
                kline_dir = data_root / "code" / "d" / exchange_dir
                if kline_dir.exists():
                    # 检查是否有今天生成/修改的文件
                    for f in kline_dir.rglob("*.csv"):
                        mtime = datetime.fromtimestamp(f.stat().st_mtime)
                        if mtime.strftime("%Y-%m-%d") >= today_str:
                            break  # 今天的数据已存在
                    else:
                        # 有目录但没有今天的文件，可能需要更新
                        pass

            # 4. 如果数据不存在，触发后台下载（避免阻塞启动）
            if need_update:
                print(f"[数据检查] 需要更新 {today_str} 的数据，将在后台执行...")
                try:
                    from src.core.data.local_data.data_updater import DataUpdater
                    updater = DataUpdater()
                    # 仅下载今日数据和转换，避免全量历史下载
                    updater.download_future_klines()
                    updater.download_today_stock_klines()
                    updater.convert_future_klines()
                    print(f"[数据检查] {today_str} 数据更新完成")
                except Exception as e:
                    print(f"[数据检查] 数据更新失败: {e}")
            else:
                print(f"[数据检查] {today_str} 本地数据已是最新，无需更新")

        except Exception as e:
            print(f"[数据检查] 检查过程异常（不影响正常使用）: {e}")

    # 后台线程执行，不阻塞服务启动
    t = threading.Thread(target=_check, daemon=True)
    t.start()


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
app.include_router(auth_api.router, prefix="/api")
app.include_router(v1_api.router, prefix="/api")
app.include_router(ws_market_api.router, prefix="/api/v1")
app.include_router(ws_trade_api.router, prefix="/api/v1")
app.include_router(ws_monitor_api.router, prefix="/api/v1")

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
            from fastapi.responses import Response
            return Response(status_code=404, content='{"detail":"Not Found"}', media_type="application/json")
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
def start():
    """启动 AgiQuant Web 服务（setup.py console_scripts 入口点）"""
    import uvicorn
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)


if __name__ == "__main__":
    start()
