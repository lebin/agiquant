#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: setup.py
"""
量化交易系统安装脚本
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="agiquant",
    version="5.2.0",
    author="Lie Bin Zheng",
    author_email="lebin_zheng@foxmail.com",
    description="基于江恩理论的AI量化交易系统",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://gitee.com/liebin/agiquant",
    license="AGPL-3.0-or-later",
    packages=find_packages(exclude=["tests", "tests.*", "docs", "scripts"]),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Financial and Insurance Industry",
        "License :: OSI Approved :: GNU Affero General Public License v3 or later (AGPLv3+)",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Office/Business :: Financial",
    ],
    python_requires=">=3.8,<3.12",  # TensorFlow 2.13 不支持 Python 3.12
    install_requires=[
        # 基础框架
        "fastapi==0.104.1",
        "uvicorn[standard]==0.24.0",
        "pydantic==2.5.0",
        "pydantic-settings==2.1.0",
        "python-dotenv==1.0.0",

        # 数据处理
        "pandas==2.1.3",
        "numpy==1.24.3",
        "polars==0.20.0",

        # 数据库
        "sqlalchemy==2.0.23",
        # sqlite3 是 Python 内置模块，无需安装

        # 日志
        "loguru==0.7.2",

        # 数据源
        "tqsdk==3.7.1",
        # xtquant 需从官方渠道安装：pip install xtquant --index-url https://pypi.tuna.tsinghua.edu.cn/simple
        "tushare==1.2.89",
        "websocket-client==1.6.4",
        "requests==2.31.0",
        "ccxt==4.2.0",

        # 交易接口
        "ib_insync==0.9.85",
        "futu-api==2.0.0",
        "tigeropen==1.0.0",

        # 回测与优化
        "vectorbt==0.22.2",
        "optuna==3.4.0",
        "scikit-learn==1.3.2",

        # AI 模型
        "tensorflow==2.13.0",
        "keras==2.13.0",

        # Web 控制台
        "jinja2==3.1.2",
        "plotly==5.18.0",
        # Bootstrap 5 通过 CDN 加载，无需安装

        # 工具
        "pyyaml==6.0.1",
        "python-multipart==0.0.6",
        "cryptography==41.0.7",
    ],
    extras_require={
        "dev": [
            "pytest==7.4.3",
            "pytest-cov==4.1.0",      # 测试覆盖率（补充）
            "black==23.11.0",
            "flake8==6.1.0",
            "mypy==1.7.0",
        ],
        "doc": [
            "sphinx==7.2.6",
            "sphinx-rtd-theme==1.3.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "agiquant=main:start",
        ],
    },
    include_package_data=True,
    zip_safe=False,
)