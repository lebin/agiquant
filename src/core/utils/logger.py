#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/utils/logger.py

"""
日志系统 - 基于 loguru

功能：
1. 控制台彩色日志输出
2. 文件日志滚动存储（按天轮转）
3. 支持日志级别配置
4. 支持日志压缩归档

设计原则：
- 不依赖任何第三方数据源 SDK
- 仅依赖 loguru 库
- 配置文件路径和级别通过 settings 管理
"""

import os
import sys
from pathlib import Path
from loguru import logger
from src.config.settings import settings


def setup_logger():
    """
    配置日志系统

    输出目标：
    1. 控制台：彩色输出，便于开发调试
    2. 文件：按天轮转，保留30天，压缩归档
    """
    # 移除默认处理器
    logger.remove()

    # ===== 控制台输出 =====
    logger.add(
        sys.stdout,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
            "<level>{message}</level>"
        ),
        level=settings.LOG_LEVEL,
        colorize=True
    )

    # ===== 文件输出 =====
    log_file = Path(os.path.expanduser(settings.LOG_FILE))
    log_file.parent.mkdir(parents=True, exist_ok=True)

    logger.add(
        str(log_file),
        format=(
            "{time:YYYY-MM-DD HH:mm:ss} | "
            "{level: <8} | "
            "{name}:{function}:{line} - "
            "{message}"
        ),
        level=settings.LOG_LEVEL,
        rotation="1 day",      # 每天轮转
        retention="30 days",   # 保留30天
        compression="gz"       # 压缩归档
    )

    return logger


# 创建全局单例
logger = setup_logger()