#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/ai/lstm_model.py

"""
AI 预测模型模块 - 使用 scikit-learn 轻量级模型作为默认实现
深度学习模型（PyTorch）作为可选扩展
"""

import numpy as np
import pandas as pd
from typing import Dict, Optional, Tuple
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.metrics import accuracy_score
from sklearn.preprocessing import StandardScaler
from src.core.ai.base_ai_model import BaseAIModel
from src.core.utils.logger import logger

# ==================== 安全导入 PyTorch（可选）===================
try:
    import torch
    import torch.nn as nn
    import torch.optim as optim
    _TORCH_AVAILABLE = True
except ImportError:
    torch = None
    _TORCH_AVAILABLE = False
    logger.debug("PyTorch 不可用，使用 scikit-learn 作为默认模型")


class LightweightPredictor(BaseAIModel):
    """轻量级预测模型（使用 scikit-learn）"""

    STRATEGY_ID: str = "AI01"
    STRATEGY_NAME: str = "LightweightPredictor"

    def __init__(self, model_path: Optional[str] = None, model_type: str = 'random_forest'):
        super().__init__(model_path)
        self.model_type = model_type
        self.model = None
        self.scaler = StandardScaler()
        self.feature_columns = []

    def preprocess(self, df: pd.DataFrame) -> pd.DataFrame:
        """预处理数据"""
        df = self.create_features(df)
        self.feature_columns = ['returns', 'log_returns', 'ma_10_diff', 'ma_20_diff',
                               'volatility_20', 'volume_ratio']
        df_features = df[self.feature_columns].copy().dropna()
        return df_features

    def _create_features(self, data: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        """创建特征和标签"""
        X = data[self.feature_columns].values
        y = np.where(data['returns'].shift(-1) > 0, 1, 0)[:-1]
        X = X[:-1]  # 对齐标签
        return X, y

    def train(self, df: pd.DataFrame) -> Dict:
        """训练模型"""
        df_features = self.preprocess(df)
        if len(df_features) < 100:
            return {'status': 'failed', 'reason': '数据不足'}

        X, y = self._create_features(df_features)
        if len(X) == 0:
            return {'status': 'failed', 'reason': '无法创建特征'}

        # 标准化特征
        X_scaled = self.scaler.fit_transform(X)

        # 划分训练集和验证集
        split = int(len(X) * 0.8)
        X_train, X_val = X_scaled[:split], X_scaled[split:]
        y_train, y_val = y[:split], y[split:]

        # 创建模型
        if self.model_type == 'random_forest':
            self.model = RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                random_state=42,
                n_jobs=-1
            )
        elif self.model_type == 'logistic':
            self.model = LogisticRegression(
                max_iter=1000,
                random_state=42
            )
        elif self.model_type == 'svm':
            self.model = SVC(
                kernel='rbf',
                probability=True,
                random_state=42
            )
        else:
            return {'status': 'failed', 'reason': '不支持的模型类型'}

        # 训练
        self.model.fit(X_train, y_train)

        # 评估
        train_preds = self.model.predict(X_train)
        val_preds = self.model.predict(X_val)
        train_acc = accuracy_score(y_train, train_preds)
        val_acc = accuracy_score(y_val, val_preds)

        self.is_trained = True
        return {
            'status': 'success',
            'train_acc': train_acc,
            'val_acc': val_acc,
            'model_type': self.model_type
        }

    def predict(self, features: pd.DataFrame) -> np.ndarray:
        """预测"""
        if self.model is None:
            return None

        try:
            X = features[self.feature_columns].values
            X_scaled = self.scaler.transform(X)
            pred = self.model.predict_proba(X_scaled)[:, 1]
            return pred.flatten()
        except Exception as e:
            logger.error(f"预测失败: {e}")
            return None

    def load_model(self, path: str):
        """加载模型"""
        try:
            import joblib
            self.model = joblib.load(path)
            self.is_trained = True
        except Exception as e:
            logger.error(f"加载模型失败: {e}")

    def save_model(self, path: str):
        """保存模型"""
        if self.model:
            try:
                import joblib
                joblib.dump(self.model, path)
            except Exception as e:
                logger.error(f"保存模型失败: {e}")


# ==================== 可选：PyTorch LSTM 模型（需要额外安装）===================
class LSTMModel(nn.Module):
    """PyTorch LSTM 模型（可选）"""
    def __init__(self, input_dim, hidden_dim=64, output_dim=1):
        super(LSTMModel, self).__init__()
        self.lstm1 = nn.LSTM(input_dim, hidden_dim, batch_first=True)
        self.dropout1 = nn.Dropout(0.2)
        self.lstm2 = nn.LSTM(hidden_dim, hidden_dim//2, batch_first=True)
        self.dropout2 = nn.Dropout(0.2)
        self.fc1 = nn.Linear(hidden_dim//2, 16)
        self.relu = nn.ReLU()
        self.fc2 = nn.Linear(16, output_dim)
        self.sigmoid = nn.Sigmoid()

    def forward(self, x):
        out, _ = self.lstm1(x)
        out = self.dropout1(out)
        out, _ = self.lstm2(out)
        out = self.dropout2(out)
        out = out[:, -1, :]
        out = self.fc1(out)
        out = self.relu(out)
        out = self.fc2(out)
        out = self.sigmoid(out)
        return out


class LSTMPredictor(BaseAIModel):
    """LSTM 预测模型（PyTorch 实现，需要额外安装）"""

    STRATEGY_ID: str = "AI02"
    STRATEGY_NAME: str = "LSTMPredictor"

    def __init__(self, model_path: Optional[str] = None, lookback: int = 20):
        super().__init__(model_path)
        self.lookback = lookback
        self.feature_dim = 0
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu') if _TORCH_AVAILABLE else None

    def preprocess(self, df: pd.DataFrame) -> pd.DataFrame:
        df = self.create_features(df)
        feature_cols = ['returns', 'log_returns', 'ma_10_diff', 'ma_20_diff',
                        'volatility_20', 'volume_ratio']
        df_features = df[feature_cols].copy()
        for col in df_features.columns:
            mean = df_features[col].rolling(100).mean()
            std = df_features[col].rolling(100).std()
            df_features[col] = (df_features[col] - mean) / (std + 1e-8)
        self.feature_dim = df_features.shape[1]
        return df_features

    def _create_sequences(self, data: np.ndarray, seq_length: int) -> Tuple[np.ndarray, np.ndarray]:
        X, y = [], []
        for i in range(len(data) - seq_length - 1):
            X.append(data[i:i+seq_length])
            next_return = data[i+seq_length+1] if i+seq_length+1 < len(data) else 0
            y.append(1 if next_return > 0 else 0)
        return np.array(X), np.array(y)

    def train(self, df: pd.DataFrame, epochs: int = 50, batch_size: int = 32) -> Dict:
        if not _TORCH_AVAILABLE:
            return {'status': 'failed', 'reason': 'PyTorch 不可用，请安装: pip install torch'}

        df_features = self.preprocess(df)
        data = df_features.values
        X, y = self._create_sequences(data, self.lookback)
        if len(X) == 0:
            return {'status': 'failed', 'reason': '数据不足'}

        split = int(len(X) * 0.8)
        X_train, X_val = X[:split], X[split:]
        y_train, y_val = y[:split], y[split:]

        X_train_tensor = torch.tensor(X_train, dtype=torch.float32).to(self.device)
        y_train_tensor = torch.tensor(y_train, dtype=torch.float32).to(self.device)
        X_val_tensor = torch.tensor(X_val, dtype=torch.float32).to(self.device)
        y_val_tensor = torch.tensor(y_val, dtype=torch.float32).to(self.device)

        self.model = LSTMModel(input_dim=self.feature_dim).to(self.device)
        criterion = nn.BCELoss()
        optimizer = optim.Adam(self.model.parameters(), lr=0.001)

        history = {'loss': [], 'accuracy': [], 'val_loss': [], 'val_accuracy': []}

        for epoch in range(epochs):
            self.model.train()
            optimizer.zero_grad()
            outputs = self.model(X_train_tensor).squeeze()
            loss = criterion(outputs, y_train_tensor)
            loss.backward()
            optimizer.step()

            with torch.no_grad():
                self.model.eval()
                train_preds = (outputs >= 0.5).float()
                train_acc = (train_preds == y_train_tensor).float().mean().item()
                val_outputs = self.model(X_val_tensor).squeeze()
                val_loss = criterion(val_outputs, y_val_tensor).item()
                val_preds = (val_outputs >= 0.5).float()
                val_acc = (val_preds == y_val_tensor).float().mean().item()

            history['loss'].append(loss.item())
            history['accuracy'].append(train_acc)
            history['val_loss'].append(val_loss)
            history['val_accuracy'].append(val_acc)

        self.is_trained = True
        return {
            'status': 'success',
            'history': history,
            'train_acc': history['accuracy'][-1],
            'val_acc': history['val_accuracy'][-1]
        }

    def predict(self, features: pd.DataFrame) -> np.ndarray:
        if not _TORCH_AVAILABLE or self.model is None:
            return None
        if len(features) < self.lookback:
            return None

        data = features.values[-self.lookback:]
        X_tensor = torch.tensor(data, dtype=torch.float32).unsqueeze(0).to(self.device)
        with torch.no_grad():
            self.model.eval()
            pred = self.model(X_tensor).cpu().numpy()
        return pred.flatten()

    def load_model(self, path: str):
        if not _TORCH_AVAILABLE:
            logger.error("PyTorch 不可用，无法加载模型")
            return
        self.model = torch.load(path, map_location=self.device)
        self.is_trained = True

    def save_model(self, path: str):
        if _TORCH_AVAILABLE and self.model:
            torch.save(self.model, path)


# 默认导出轻量级模型
DEFAULT_PREDICTOR = LightweightPredictor