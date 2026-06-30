#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: setup.py

"""
AgiQuant 量化交易系统安装脚本

使用方法：
    pip install -e .              # 开发模式安装
    python setup.py sdist bdist_wheel  # 构建分发包

Python 版本要求：3.12+
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    # ==================== 基本信息 ====================
    name="agiquant",
    version="5.2.0",
    author="Zheng Lie Bin",
    author_email="lebin_zheng@foxmail.com",
    description="基于江恩理论的AI量化交易系统",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://gitee.com/liebin/agiquant",
    license="AGPL-3.0-or-later",

    # ==================== 包配置 ====================
    # 从 src/ 目录下查找所有包（排除 tests、docs、scripts）
    packages=find_packages(where="src", exclude=["tests", "tests.*", "docs", "scripts"]),
    package_dir={"": "src"},

    # ==================== 分类信息 ====================
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Financial and Insurance Industry",
        "License :: OSI Approved :: GNU Affero General Public License v3 or later (AGPLv3+)",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.12",
        "Topic :: Office/Business :: Financial",
    ],

    # ==================== Python 版本要求 ====================
    python_requires=">=3.12,<3.13",

    # ==================== 核心依赖 ====================
    install_requires=[
        # 基础框架
        "fastapi>=0.115.0",
        "uvicorn[standard]>=0.30.0",
        "pydantic>=2.10.0",
        "pydantic-settings>=2.6.0",
        "python-dotenv>=1.0.0",

        # 数据处理
        "pandas>=2.2.0",
        "numpy>=2.0.0",
        "polars>=1.16.0",

        # ORM 与数据库
        "sqlalchemy>=2.0.36",
        "alembic>=1.13.0",
        "aiosqlite>=0.19.0",
        "mariadb>=1.1.14",
        "pymysql>=1.1.0",
        "asyncmy>=0.2.9",
        "psycopg2-binary>=2.9.0",
        "asyncpg>=0.29.0",

        # 日志
        "loguru>=0.7.2",

        # 数据源（含掘金量化 gm token 认证）
        "tqsdk>=3.10.1",
        "xtquant>=250516.1.1",
        "gm>=3.0.184",
        "jqdatasdk>=1.9.8",
        "rqsdk>=1.7.2",
        "tushare>=1.4.0",
        "akshare>=1.18.64",
        "tickflow>=0.1.0",
        "websocket-client>=1.8.0",
        "requests>=2.32.0",
        "ccxt>=4.3.0",

        # CTP 交易接口
        "vnpy_ctp>=6.7.11",

        # 交易接口
        "ib_insync>=0.9.86",
        "futu-api>=10.7.6708",
        "tigeropen>=3.5.9",

        # 回测与优化（含 scikit-learn 作为轻量级 AI 引擎）
        "vectorbt>=0.25.0",
        "optuna>=3.6.0",
        "scikit-learn>=1.5.0",

        # Web 控制台
        "jinja2>=3.1.4",
        "plotly>=5.24.0",

        # 工具
        "pyyaml>=6.0.2",
        "python-multipart>=0.0.12",
        "cryptography>=43.0.0",
    ],

    # ==================== 可选依赖组 ====================
    extras_require={
        # 开发依赖：测试、代码检查、格式化
        "dev": [
            "pytest>=8.0.0",
            "pytest-cov>=5.0.0",
            "black>=24.0.0",
            "flake8>=7.0.0",
            "mypy>=1.8.0",
        ],
        # 文档生成
        "doc": [
            "sphinx>=7.2.6",
            "sphinx-rtd-theme>=1.3.0",
        ],
        # PostgreSQL 驱动
        "postgresql": [
            "psycopg2-binary>=2.9.0",
            "asyncpg>=0.29.0",
        ],
        # MariaDB/MySQL 驱动
        "mariadb": [
            "pymysql>=1.1.0",
            "asyncmy>=0.2.9",
        ],
        # 全部数据库驱动
        "all": [
            "psycopg2-binary>=2.9.0",
            "asyncpg>=0.29.0",
            "pymysql>=1.1.0",
            "asyncmy>=0.2.9",
        ],
        # PyTorch 深度学习（可选，约 1GB）
        # "torch": ["torch>=2.6.0", "torchvision>=0.21.0", "transformers>=4.45.0"],
        # TensorFlow 深度学习（可选，与部分数据源存在 protobuf 冲突）
        # "tensorflow": ["tensorflow>=2.19.0", "keras>=3.6.0"],
    },

    # ==================== 命令行入口 ====================
    entry_points={
        "console_scripts": [
            "agiquant=src.main:start",  # 安装后可用 agiquant 命令启动
            "agiquant-cli=src.cli.main:main",  # CLI 命令行工具
        ],
    },

    # ==================== 其他配置 ====================
    include_package_data=True,
    zip_safe=False,
)