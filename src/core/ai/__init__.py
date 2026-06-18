#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/ai/__init__.py
"""
AI 模块 - 机器学习预测模型
"""

from .base_ai_model import BaseAIModel
from .lstm_model import LSTMPredictor

__all__ = [
    'BaseAIModel',
    'LSTMPredictor',
]