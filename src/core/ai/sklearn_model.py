#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/ai/sklearn_model.py

"""
scikit-learn 预测模型（默认，轻量级）

功能：
1. 使用 scikit-learn 的随机森林/梯度提升树/逻辑回归进行预测
2. 支持模型保存/加载（joblib）
3. 轻量级，无额外依赖

依赖：
    scikit-learn>=1.5.0（已在回测与优化部分包含）

使用示例：
    from src.core.ai import SklearnPredictor

    # 使用随机森林
    model = SklearnPredictor(classifier_type='random_forest')
    model.train(df)
    signal = model.predict_signal(df)

    # 使用梯度提升树
    model = SklearnPredictor(classifier_type='gradient_boosting')
    model.train(df)

    # 使用逻辑回归
    model = SklearnPredictor(classifier_type='logistic')
    model.train(df)
"""

import numpy as np
import pandas as pd
import joblib
from typing import Dict, Optional
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
from src.core.ai.base_ai_model import BaseAIModel
from src.core.utils.logger import logger


class SklearnPredictor(BaseAIModel):
    """
    scikit-learn 预测模型

    默认使用 RandomForestClassifier，可切换为其他分类器。
    """

    # 支持的分类器
    CLASSIFIERS = {
        'random_forest': RandomForestClassifier,
        'gradient_boosting': GradientBoostingClassifier,
        'logistic': LogisticRegression,
    }

    def __init__(self, model_path: Optional[str] = None,
                 classifier_type: str = 'random_forest',
                 **kwargs):
        """
        初始化 scikit-learn 预测模型

        Args:
            model_path: 模型文件路径
            classifier_type: 分类器类型
                - 'random_forest': 随机森林（默认）
                - 'gradient_boosting': 梯度提升树
                - 'logistic': 逻辑回归
            **kwargs: 传递给分类器的参数
        """
        super().__init__(model_path)
        self.classifier_type = classifier_type
        self.classifier_kwargs = kwargs
        self.feature_columns = None
        self._target_column = 'label'

        # 默认参数
        default_params = {
            'random_forest': {'n_estimators': 100, 'max_depth': 10, 'random_state': 42},
            'gradient_boosting': {'n_estimators': 100, 'learning_rate': 0.1, 'max_depth': 5, 'random_state': 42},
            'logistic': {'max_iter': 1000, 'random_state': 42},
        }

        # 合并参数
        if self.classifier_type in default_params:
            for key, value in default_params[self.classifier_type].items():
                if key not in self.classifier_kwargs:
                    self.classifier_kwargs[key] = value

        if model_path:
            self.load_model(model_path)

    def _get_classifier(self):
        """获取分类器实例"""
        if self.classifier_type not in self.CLASSIFIERS:
            raise ValueError(f"不支持的分类型: {self.classifier_type}")

        cls = self.CLASSIFIERS[self.classifier_type]
        return cls(**self.classifier_kwargs)

    def preprocess(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        数据预处理

        Args:
            df: K线数据

        Returns:
            标准化后的特征 DataFrame
        """
        df = self.create_features(df)

        feature_cols = ['returns', 'log_returns', 'ma_5_diff', 'ma_10_diff',
                        'ma_20_diff', 'ma_50_diff', 'volatility_20', 'volume_ratio', 'rsi_14']
        df_features = df[feature_cols].copy()

        # 标准化（Z-score）
        for col in df_features.columns:
            mean = df_features[col].rolling(100).mean()
            std = df_features[col].rolling(100).std()
            df_features[col] = (df_features[col] - mean) / (std + 1e-8)

        self.feature_columns = df_features.columns.tolist()

        return df_features

    def _prepare_labels(self, df: pd.DataFrame, lookahead: int = 5) -> pd.Series:
        """
        准备标签数据

        未来 lookahead 天收益率 > 0 则标记为 1，否则为 0

        Args:
            df: K线数据
            lookahead: 预测窗口

        Returns:
            标签序列
        """
        future_returns = df['close'].shift(-lookahead) / df['close'] - 1
        labels = (future_returns > 0).astype(int)
        return labels

    def train(self, df: pd.DataFrame, test_size: float = 0.2,
              lookahead: int = 5) -> Dict:
        """
        训练模型

        Args:
            df: K线数据
            test_size: 测试集比例
            lookahead: 预测窗口

        Returns:
            训练结果字典
        """
        # 预处理特征
        df_features = self.preprocess(df)
        if df_features.empty:
            return {'status': 'failed', 'reason': '数据不足'}

        # 准备标签
        labels = self._prepare_labels(df, lookahead)

        # 对齐数据
        feature_data = df_features.values
        label_data = labels.values

        min_len = min(len(feature_data), len(label_data))
        X = feature_data[:min_len]
        y = label_data[:min_len]

        if len(X) < 50:
            return {'status': 'failed', 'reason': f'数据量不足: {len(X)} 条'}

        # 划分训练集和测试集
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, shuffle=False
        )

        # 创建并训练模型
        self.model = self._get_classifier()
        self.model.fit(X_train, y_train)

        # 评估
        y_pred = self.model.predict(X_test)
        accuracy = accuracy_score(y_test, y_pred)

        self.is_trained = True

        return {
            'status': 'success',
            'accuracy': accuracy,
            'train_size': len(X_train),
            'test_size': len(X_test),
            'classification_report': classification_report(y_test, y_pred, output_dict=True)
        }

    def predict(self, features: pd.DataFrame) -> np.ndarray:
        """
        预测

        Args:
            features: 特征 DataFrame

        Returns:
            预测概率数组
        """
        if self.model is None:
            return None

        if features.empty:
            return None

        if self.feature_columns:
            features = features[self.feature_columns]

        if hasattr(self.model, 'predict_proba'):
            proba = self.model.predict_proba(features.values)
            return proba[:, 1]
        else:
            return self.model.predict(features.values)

    def load_model(self, path: str):
        """加载模型（使用 joblib）"""
        try:
            model_data = joblib.load(path)
            self.model = model_data['model']
            self.feature_columns = model_data.get('feature_columns')
            self.classifier_type = model_data.get('classifier_type', 'random_forest')
            self.is_trained = True
            logger.info(f"scikit-learn 模型加载成功: {path}")
        except Exception as e:
            logger.error(f"加载 scikit-learn 模型失败: {e}")

    def save_model(self, path: str):
        """保存模型（使用 joblib）"""
        if self.model is None:
            logger.warning("模型为空，无法保存")
            return

        try:
            model_data = {
                'model': self.model,
                'feature_columns': self.feature_columns,
                'classifier_type': self.classifier_type,
            }
            joblib.dump(model_data, path)
            logger.info(f"scikit-learn 模型保存成功: {path}")
        except Exception as e:
            logger.error(f"保存 scikit-learn 模型失败: {e}")