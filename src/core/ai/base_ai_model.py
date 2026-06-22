#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/ai/base_ai_model.py

"""
AI 模型基类

功能：
1. 定义 AI 模型的标准接口
2. 提供通用的特征工程方法
3. 信号预测转换

设计原则：
- 使用 scikit-learn 作为默认 ML 引擎
- 支持自定义特征工程
- 预测结果转换为交易信号
- 子类可选择使用 scikit-learn 或 PyTorch
"""

import numpy as np
import pandas as pd
from abc import ABC, abstractmethod
from typing import Dict, Optional
from src.core.utils.logger import logger


class BaseAIModel(ABC):
    """AI 模型基类"""

    def __init__(self, model_path: Optional[str] = None):
        """
        初始化 AI 模型

        Args:
            model_path: 模型文件路径
        """
        self.model_path = model_path
        self.model = None
        self.is_trained = False

    @abstractmethod
    def preprocess(self, df: pd.DataFrame) -> pd.DataFrame:
        """数据预处理（子类必须实现）"""
        pass

    @abstractmethod
    def predict(self, features: pd.DataFrame) -> np.ndarray:
        """模型预测（子类必须实现）"""
        pass

    @abstractmethod
    def load_model(self, path: str):
        """加载模型（子类必须实现）"""
        pass

    @abstractmethod
    def save_model(self, path: str):
        """保存模型（子类必须实现）"""
        pass

    # ==================== 通用特征工程 ====================

    def create_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        创建技术指标特征

        特征列表：
        - returns: 收益率
        - log_returns: 对数收益率
        - ma_5/10/20/50: 移动平均线
        - ma_*_diff: 价格与均线差值
        - volatility_20: 20日波动率
        - volume_ratio: 成交量比率
        - rsi_14: 相对强弱指标（可选）

        Args:
            df: K线数据

        Returns:
            包含技术指标特征的 DataFrame
        """
        df = df.copy()

        # 收益率
        df['returns'] = df['close'].pct_change()
        df['log_returns'] = np.log(df['close'] / df['close'].shift(1))

        # 移动平均线
        for period in [5, 10, 20, 50]:
            df[f'ma_{period}'] = df['close'].rolling(period).mean()
            df[f'ma_{period}_diff'] = df['close'] - df[f'ma_{period}']

        # 波动率
        df['volatility_20'] = df['returns'].rolling(20).std()

        # 成交量
        df['volume_ma'] = df['volume'].rolling(20).mean()
        df['volume_ratio'] = df['volume'] / df['volume_ma']

        # RSI（可选）
        df['rsi_14'] = self._calculate_rsi(df['close'], 14)

        # 删除空值
        df = df.dropna()

        return df

    def _calculate_rsi(self, prices: pd.Series, period: int = 14) -> pd.Series:
        """
        计算 RSI 指标

        Args:
            prices: 价格序列
            period: 周期

        Returns:
            RSI 值序列
        """
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi

    # ==================== 信号预测 ====================

    def predict_signal(self, df: pd.DataFrame) -> Dict:
        """
        预测交易信号

        Args:
            df: K线数据

        Returns:
            信号字典: {
                'signal': 'buy'/'sell'/'hold',
                'confidence': float (0-1),
                'price': float
            }
        """
        try:
            features = self.preprocess(df)
            if features.empty:
                return {'signal': 'hold', 'confidence': 0.5}

            predictions = self.predict(features)
            if predictions is None or len(predictions) == 0:
                return {'signal': 'hold', 'confidence': 0.5}

            last_pred = predictions[-1] if len(predictions) > 0 else 0.5

            # 将预测值转换为信号
            signal = 'hold'
            confidence = 0.5

            if last_pred > 0.7:
                signal = 'buy'
                confidence = last_pred
            elif last_pred < 0.3:
                signal = 'sell'
                confidence = 1 - last_pred

            return {
                'signal': signal,
                'confidence': float(confidence),
                'price': df['close'].iloc[-1] if len(df) > 0 else None
            }

        except Exception as e:
            logger.error(f"AI 预测失败: {e}")
            return {'signal': 'hold', 'confidence': 0.5}