#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/ai/__init__.py

"""
AI 模块

设计原则：
1. 默认使用 scikit-learn 作为轻量级 ML 引擎（已在回测与优化中包含）
2. PyTorch 为可选依赖，需要深度学习时按需安装
3. 模块导入时自动检测可用框架
4. Kronos 金融大模型通过适配器集成（原始源码在 src/model/）

依赖说明：
- scikit-learn: 已在 requirements.txt 的回测与优化部分包含
- PyTorch: 可选，需要时手动安装 (pip install torch>=2.6.0)
- 不包含 src/model/ 的原始 Kronos 源码（保持原始状态）

使用示例：
    # 使用 scikit-learn（默认）
    from src.core.ai import SklearnPredictor
    model = SklearnPredictor(classifier_type='random_forest')
    model.train(df)

    # 使用 PyTorch LSTM（需要安装 torch）
    from src.core.ai import LSTMPredictor
    model = LSTMPredictor(lookback=20)
    model.train(df)

    # 使用 Kronos 金融大模型
    from src.core.ai import KronosAdapter
    model = KronosAdapter()
    signal = model.predict_signal(df)
"""

from .base_ai_model import BaseAIModel

# ==================== 尝试导入 scikit-learn 模型 ====================
try:
    from .sklearn_model import SklearnPredictor
    _SKLEARN_AVAILABLE = True
except ImportError:
    SklearnPredictor = None
    _SKLEARN_AVAILABLE = False

# ==================== 尝试导入 PyTorch LSTM 模型（可选） ====================
try:
    from .lstm_model import LSTMPredictor
    _LSTM_AVAILABLE = True
except ImportError:
    LSTMPredictor = None
    _LSTM_AVAILABLE = False

# ==================== 尝试导入 Kronos 适配器（需要 src/model/ 存在） ====================
try:
    from .kronos_adapter import KronosAdapter
    _KRONOS_AVAILABLE = True
except ImportError:
    KronosAdapter = None
    _KRONOS_AVAILABLE = False

# ==================== 导出列表 ====================
__all__ = [
    'BaseAIModel',
]

if _SKLEARN_AVAILABLE:
    __all__.append('SklearnPredictor')

if _LSTM_AVAILABLE:
    __all__.append('LSTMPredictor')

if _KRONOS_AVAILABLE:
    __all__.append('KronosAdapter')