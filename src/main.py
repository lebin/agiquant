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
from fastapi.staticfiles import StaticFiles
from pathlib import Path

# ==================== 导入 API 路由 ====================
# 注意：这些路由导入的是函数定义，不触发第三方库加载
from src.api.v1_api import router as v1_router
from src.api.account_api import router as account_router
from src.api.third_party_config_api import router as third_party_config_router

# ==================== 导入 Web 路由 ====================
from src.web.web_routes import router as web_router

# ==================== 创建应用 ====================
app = FastAPI(
    title="AgiQuant 量化交易系统",
    description="基于江恩（W.D. Gann）交易理论的AI量化交易系统",
    version="5.2.0",
)

# ==================== 注册 API 路由 ====================
# API 路由前缀为 /api/v1
app.include_router(v1_router, prefix="/api/v1")

# 账户管理路由（独立挂载）
app.include_router(account_router, prefix="/api/v1")

# 第三方配置路由（独立挂载）
app.include_router(third_party_config_router, prefix="/api/v1")

# ==================== 注册 Web 控制台路由 ====================
# Web 控制台页面路由，根路径 / 返回仪表盘
app.include_router(web_router)

# ==================== 挂载静态文件目录 ====================
# 用于 CSS、JS、图片等静态资源
static_dir = Path("src/web/static")
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


# ==================== 健康检查接口 ====================
@app.get("/health")
async def health_check():
    """
    健康检查接口

    用于监控系统运行状态，不依赖任何第三方服务。
    返回系统版本号和状态。
    """
    return {"status": "ok", "version": "5.2.0"}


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