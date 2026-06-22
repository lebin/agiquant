#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/ai/lstm_model.py

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
from typing import Dict, Optional, Tuple
from src.core.ai.base_ai_model import BaseAIModel
from src.core.utils.logger import logger

# ==================== 安全导入 PyTorch ====================
try:
    import torch
    _TORCH_AVAILABLE = True
except ImportError:
    torch = None
    _TORCH_AVAILABLE = False
    logger.debug("PyTorch 不可用，请安装: pip install torch")


class LSTMModel(nn.Module):
    """PyTorch LSTM 模型"""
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
        out = out[:, -1, :]  # 取最后一个时间步
        out = self.fc1(out)
        out = self.relu(out)
        out = self.fc2(out)
        out = self.sigmoid(out)
        return out


class LSTMPredictor(BaseAIModel):
    """LSTM 预测模型（PyTorch 实现）"""

    def __init__(self, model_path: Optional[str] = None, lookback: int = 20):
        super().__init__(model_path)
        self.lookback = lookback
        self.feature_dim = 0
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu') if _TORCH_AVAILABLE else None

    def preprocess(self, df: pd.DataFrame) -> pd.DataFrame:
        """预处理"""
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
        """训练模型"""
        if not _TORCH_AVAILABLE:
            return {'status': 'failed', 'reason': 'PyTorch 不可用'}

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
        """预测"""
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