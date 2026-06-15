#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later

# create_quant_framework.py
import os
import json
from pathlib import Path

def create_file(path, content=""):
    """创建文件并写入内容"""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"✅ 创建文件: {path}")

def create_project_structure():
    """创建完整的工程目录结构"""
    
    # ==================== 目录结构定义 ====================
    directories = [
        "config",
        "core/data",
        "core/strategy",
        "core/execution",
        "core/analysis",
        "core/optimizer",
        "core/ai",
        "core/backtest",
        "core/models",
        "core/storage",
        "core/utils",
        "api",
        "web/templates",
        "web/static/css",
        "web/static/js",
        "data",
        "log",
        "uni_app/project/pages",
        "uni_app/project/api",
        "uni_app/project/store",
        "uni_app/project/utils",
        "uni_app/project/static",
        "scripts",
        "tests",
        "examples",
        "docs"
    ]
    
    # 创建所有目录
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"📁 创建目录: {directory}")
    
    # ==================== 根目录文件 ====================
    create_file("main.py", """# 量化交易系统 - 主入口
from fastapi import FastAPI

app = FastAPI(title="量化交易系统")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
""")
    
    create_file("requirements.txt", """fastapi==0.104.1
uvicorn==0.24.0
pandas==2.1.3
numpy==1.24.3
pydantic==2.5.0
pydantic-settings==2.1.0
loguru==0.7.2
python-dotenv==1.0.0
sqlite3
tqsdk
xtquant
# 其他依赖可根据需要添加
""")
    
    create_file(".env.example", """# 环境变量模板
TQ_USERNAME=your_username
TQ_PASSWORD=your_password
TQ_SIM_MODE=true
XT_ACCOUNT_ID=your_account_id
XT_PASSWORD=your_password
DB_PATH=data/trading.db
LOG_LEVEL=INFO
INITIAL_CAPITAL=100000.0
MAX_RISK_PER_TRADE=0.05
STOP_LOSS_POINTS=3
""")
    
    create_file("README.md", """# 量化交易系统

## 快速开始
1. 复制 .env.example 为 .env 并填写配置
2. 安装依赖: pip install -r requirements.txt
3. 初始化数据库: python scripts/init_db.py
4. 启动服务: uvicorn main:app --reload

## 功能说明
- 支持多市场交易（A股、期货、港股、美股）
- 支持多数据源（TqSdk、miniQMT、Tushare等）
- 策略回测与参数优化
- 绩效归因分析
- Web控制台管理
""")
    
    create_file("setup.py", """from setuptools import setup, find_packages

setup(
    name="quant_trading_framework",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "fastapi==0.104.1",
        "uvicorn==0.24.0",
        "pandas==2.1.3",
        "numpy==1.24.3",
    ],
)
""")
    
    create_file("config/__init__.py", "")
    create_file("config/settings.py", """# 配置管理
from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    TQ_USERNAME: str = ""
    TQ_PASSWORD: str = ""
    TQ_SIM_MODE: bool = True
    XT_ACCOUNT_ID: str = ""
    XT_PASSWORD: str = ""
    DB_PATH: str = "data/trading.db"
    LOG_LEVEL: str = "INFO"
    INITIAL_CAPITAL: float = 100000.0
    MAX_RISK_PER_TRADE: float = 0.05
    STOP_LOSS_POINTS: int = 3
    
    class Config:
        env_file = ".env"
""")
    
    create_file("config/trading_hours.py", "")
    create_file("config/strategies.yaml", """strategies:
  trend_v1:
    enabled: true
    symbol: rb2401.SHFE
    mode: sim
    sim_params:
      stop_loss: 3
      pyramid_step: 5
      max_pyramid: 4
      risk_per_trade: 0.05
    real_params:
      stop_loss: 2
      pyramid_step: 8
      max_pyramid: 3
      risk_per_trade: 0.03
""")
    
    # ==================== 核心模块文件 ====================
    create_file("core/__init__.py", "")
    create_file("core/data/__init__.py", "")
    create_file("core/data/base_data_source.py", """# 数据源抽象基类
from abc import ABC, abstractmethod
from typing import Dict, List, Optional

class BaseDataSource(ABC):
    @abstractmethod
    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: str = None, end_time: str = None,
                   fields: List[str] = None):
        pass
    
    @abstractmethod
    def get_full_tick(self, symbols: List[str]) -> Dict:
        pass
    
    @abstractmethod
    def check_health(self) -> bool:
        pass
""")
    
    create_file("core/data/data_source_factory.py", "")
    create_file("core/data/data_source_health.py", "")
    
    create_file("core/strategy/__init__.py", "")
    create_file("core/strategy/signals.py", "")
    create_file("core/strategy/signal_confirmer.py", "")
    create_file("core/strategy/risk_manager.py", "")
    create_file("core/strategy/daily_risk_manager.py", "")
    create_file("core/strategy/trade_engine.py", "")
    create_file("core/strategy/auto_trader.py", "")
    create_file("core/strategy/strategy_manager.py", "")
    create_file("core/strategy/strategy_params.py", "")
    
    create_file("core/execution/__init__.py", "")
    create_file("core/execution/base_executor.py", "")
    create_file("core/execution/executor_factory.py", "")
    create_file("core/execution/order_monitor.py", "")
    create_file("core/execution/batch_order_executor.py", "")
    
    create_file("core/analysis/__init__.py", "")
    create_file("core/analysis/portfolio_manager.py", "")
    create_file("core/analysis/performance_attribution.py", "")
    create_file("core/analysis/report_generator.py", "")
    
    create_file("core/optimizer/__init__.py", "")
    create_file("core/optimizer/strategy_optimizer.py", "")
    
    create_file("core/ai/__init__.py", "")
    create_file("core/ai/base_ai_model.py", "")
    create_file("core/ai/lstm_model.py", "")
    
    create_file("core/backtest/__init__.py", "")
    create_file("core/backtest/vectorbt_runner.py", "")
    create_file("core/backtest/slippage_model.py", "")
    create_file("core/backtest/backtest_compare.py", "")
    create_file("core/backtest/data_loader.py", "")
    
    create_file("core/models/__init__.py", "")
    create_file("core/models/order.py", "")
    create_file("core/models/position.py", "")
    create_file("core/models/account.py", "")
    create_file("core/models/signal.py", "")
    
    create_file("core/storage/__init__.py", "")
    create_file("core/storage/database.py", "")
    
    create_file("core/utils/__init__.py", "")
    create_file("core/utils/logger.py", "")
    create_file("core/utils/symbol_manager.py", "")
    create_file("core/utils/helpers.py", "")
    create_file("core/utils/holiday_fetcher.py", "")
    create_file("core/utils/constants.py", "")
    
    # ==================== API 模块 ====================
    create_file("api/__init__.py", "")
    create_file("api/v1_api.py", "")
    create_file("api/portfolio_api.py", "")
    create_file("api/strategy_api.py", "")
    create_file("api/config_api.py", "")
    create_file("api/optimizer_api.py", "")
    create_file("api/attribution_api.py", "")
    create_file("api/report_api.py", "")
    create_file("api/backtest_api.py", "")
    create_file("api/symbol_api.py", "")
    create_file("api/fee_api.py", "")
    
    # ==================== Web 控制台 ====================
    create_file("web/__init__.py", "")
    create_file("web/web_routes.py", "")
    create_file("web/templates/base.html", "")
    create_file("web/templates/dashboard.html", "")
    create_file("web/templates/positions.html", "")
    create_file("web/templates/strategy.html", "")
    create_file("web/templates/attribution.html", "")
    create_file("web/templates/backtest.html", "")
    create_file("web/templates/compare.html", "")
    create_file("web/templates/optimize.html", "")
    create_file("web/templates/report.html", "")
    create_file("web/templates/config.html", "")
    create_file("web/templates/accounts.html", "")
    create_file("web/templates/symbols.html", "")
    create_file("web/templates/fee_calculator.html", "")
    create_file("web/static/css/custom.css", "")
    create_file("web/static/css/mobile.css", "")
    create_file("web/static/js/charts.js", "")
    create_file("web/static/js/mobile.js", "")
    
    # ==================== 数据文件 ====================
    create_file("data/futures_config_template.csv", """base_code,name,exchange,margin_rate,commission_type,commission_value,contract_multiplier,price_tick,min_order_qty,max_price_limit_percent
rb,螺纹钢,SHF,0.10,fixed,5.0,10,1,1,0.08
m,豆粕,DCE,0.10,fixed,3.0,10,1,1,0.06
TA,PTA,CZC,0.10,fixed,3.0,5,2,1,0.06
""")
    
    create_file("data/holidays.json", """{
  "2024": ["2024-01-01", "2024-02-10", "2024-02-11", "2024-02-12"],
  "2025": []
}
""")
    
    # ==================== 脚本文件 ====================
    create_file("scripts/init_db.py", """# 数据库初始化脚本
from core.storage.database import Database

if __name__ == "__main__":
    db = Database()
    db._init_db()
    print("✅ 数据库初始化完成")
""")
    
    create_file("scripts/import_config.py", "")
    create_file("scripts/start_server.sh", """#!/bin/bash
uvicorn main:app --host 0.0.0.0 --port 8000
""")
    
    create_file("scripts/stop_server.sh", """#!/bin/bash
kill -9 $(lsof -t -i:8000)
""")
    
    create_file("scripts/backup.sh", """#!/bin/bash
BACKUP_DIR="backups/$(date +%Y%m%d)"
mkdir -p $BACKUP_DIR
cp data/trading.db $BACKUP_DIR/
echo "✅ 备份完成: $BACKUP_DIR"
""")
    
    # ==================== 测试文件 ====================
    create_file("tests/__init__.py", "")
    create_file("tests/test_symbol_manager.py", "")
    create_file("tests/test_signals.py", "")
    
    # ==================== 示例文件 ====================
    create_file("examples/simple_strategy.py", "")
    create_file("examples/backtest_example.py", "")
    
    # ==================== 文档 ====================
    create_file("docs/README.md", "")
    
    print("\n🎉 工程目录结构已创建完成！")
    print("📌 请执行以下命令完成初始化:")
    print("  1. cp .env.example .env  # 配置环境变量")
    print("  2. pip install -r requirements.txt  # 安装依赖")
    print("  3. python scripts/init_db.py  # 初始化数据库")
    print("  4. uvicorn main:app --reload  # 启动服务")

if __name__ == "__main__":
    create_project_structure()
