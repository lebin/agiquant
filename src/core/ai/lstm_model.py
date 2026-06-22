#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/ai/lstm_model.py

"""
PyTorch LSTM 预测模型（可选）

注意：此模块为可选依赖，需要安装 PyTorch。
如果未安装，导入时会自动跳过并给出警告。

依赖：
    torch>=2.6.0

安装命令：
    pip install torch>=2.6.0

功能：
1. 使用 PyTorch 实现 LSTM 时间序列预测
2. 支持模型保存/加载（state_dict）
3. 与信号预测无缝集成

使用示例：
    from src.core.ai import LSTMPredictor
    model = LSTMPredictor(lookback=20, hidden_size=64, num_layers=2)
    model.train(df, epochs=50)
    signal = model.predict_signal(df)
"""

import numpy as np
import pandas as pd
from typing import Dict, Optional, Tuple
from src.core.ai.base_ai_model import BaseAIModel
from src.core.utils.logger import logger

# ==================== 安全导入 PyTorch ====================
try:
    import torch
    import torch.nn as nn
    import torch.optim as optim
    from torch.utils.data import DataLoader, TensorDataset
    _TORCH_AVAILABLE = True
except ImportError:
    torch = None
    nn = None
    optim = None
    DataLoader = None
    TensorDataset = None
    _TORCH_AVAILABLE = False
    logger.debug("PyTorch 不可用，LSTMPredictor 将不可用")


class LSTMPredictor(BaseAIModel):
    """
    PyTorch LSTM 预测模型（可选）

    使用 PyTorch 实现 LSTM 时间序列预测。
    需要安装 torch>=2.6.0。
    """

    def __init__(self, model_path: Optional[str] = None,
                 lookback: int = 20, hidden_size: int = 64,
                 num_layers: int = 2, learning_rate: float = 0.001):
        """
        初始化 PyTorch LSTM 预测模型

        Args:
            model_path: 模型文件路径
            lookback: 回看窗口大小（用于序列预测）
            hidden_size: LSTM 隐藏层大小
            num_layers: LSTM 层数
            learning_rate: 学习率
        """
        super().__init__(model_path)
        self.lookback = lookback
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        self.learning_rate = learning_rate
        self.feature_dim = 0

        if not _TORCH_AVAILABLE:
            logger.warning("PyTorch 未安装，LSTM 模型不可用")
            return

        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

        if model_path:
            self.load_model(model_path)

    # ==================== 模型定义 ====================

    class _LSTMModel(nn.Module):
        """LSTM 模型内部类"""
        def __init__(self, input_size, hidden_size, num_layers):
            super().__init__()
            self.lstm = nn.LSTM(input_size, hidden_size, num_layers, batch_first=True, dropout=0.2)
            self.fc = nn.Linear(hidden_size, 1)
            self.sigmoid = nn.Sigmoid()

        def forward(self, x):
            lstm_out, _ = self.lstm(x)
            last_out = lstm_out[:, -1, :]
            out = self.fc(last_out)
            return self.sigmoid(out)

    def _create_model(self, input_size: int) -> nn.Module:
        """创建 LSTM 模型"""
        return self._LSTMModel(input_size, self.hidden_size, self.num_layers)

    # ==================== 数据预处理 ====================

    def preprocess(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        数据预处理

        Args:
            df: K线数据

        Returns:
            标准化后的特征 DataFrame
        """
        df = self.create_features(df)

        # LSTM 使用的特征列
        feature_cols = ['returns', 'log_returns', 'ma_10_diff', 'ma_20_diff',
                        'volatility_20', 'volume_ratio', 'rsi_14']
        df_features = df[feature_cols].copy()

        # 标准化（Z-score）
        for col in df_features.columns:
            mean = df_features[col].rolling(100).mean()
            std = df_features[col].rolling(100).std()
            df_features[col] = (df_features[col] - mean) / (std + 1e-8)

        self.feature_dim = df_features.shape[1]
        return df_features

    def _create_sequences(self, data: np.ndarray, seq_length: int) -> Tuple[np.ndarray, np.ndarray]:
        """
        创建序列数据

        Args:
            data: 特征数据
            seq_length: 序列长度

        Returns:
            (X, y) 特征序列和标签
        """
        X, y = [], []
        for i in range(len(data) - seq_length - 1):
            X.append(data[i:i+seq_length])
            # 预测未来收益率符号（1=上涨，0=下跌）
            next_return = data[i+seq_length+1] if i+seq_length+1 < len(data) else 0
            y.append(1 if next_return > 0 else 0)
        return np.array(X, dtype=np.float32), np.array(y, dtype=np.float32)

    # ==================== 训练 ====================

    def train(self, df: pd.DataFrame, epochs: int = 50, batch_size: int = 32,
              validation_split: float = 0.2) -> Dict:
        """
        训练 LSTM 模型

        Args:
            df: K线数据
            epochs: 训练轮数
            batch_size: 批次大小
            validation_split: 验证集比例

        Returns:
            训练结果字典
        """
        if not _TORCH_AVAILABLE:
            return {'status': 'failed', 'reason': 'PyTorch 未安装，请执行: pip install torch>=2.6.0'}

        df_features = self.preprocess(df)
        data = df_features.values

        X, y = self._create_sequences(data, self.lookback)

        if len(X) == 0:
            return {'status': 'failed', 'reason': f'数据不足，需要至少 {self.lookback + 2} 条数据'}

        # 划分训练集和验证集
        split_idx = int(len(X) * (1 - validation_split))
        X_train, X_val = X[:split_idx], X[split_idx:]
        y_train, y_val = y[:split_idx], y[split_idx:]

        # 转换为 PyTorch 张量
        X_train = torch.tensor(X_train, dtype=torch.float32).to(self.device)
        y_train = torch.tensor(y_train, dtype=torch.float32).to(self.device)
        X_val = torch.tensor(X_val, dtype=torch.float32).to(self.device)
        y_val = torch.tensor(y_val, dtype=torch.float32).to(self.device)

        # 创建数据加载器
        train_dataset = TensorDataset(X_train, y_train)
        train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)

        # 创建模型
        self.model = self._create_model(self.feature_dim).to(self.device)
        criterion = nn.BCELoss()
        optimizer = optim.Adam(self.model.parameters(), lr=self.learning_rate)

        # 训练
        train_losses = []
        val_losses = []
        val_accuracies = []

        for epoch in range(epochs):
            self.model.train()
            epoch_loss = 0

            for batch_X, batch_y in train_loader:
                optimizer.zero_grad()
                output = self.model(batch_X)
                loss = criterion(output.squeeze(), batch_y)
                loss.backward()
                optimizer.step()
                epoch_loss += loss.item()

            train_losses.append(epoch_loss / len(train_loader))

            # 验证
            self.model.eval()
            with torch.no_grad():
                val_output = self.model(X_val).squeeze()
                val_loss = criterion(val_output, y_val).item()
                val_losses.append(val_loss)

                # 计算准确率
                val_preds = (val_output > 0.5).float()
                val_acc = (val_preds == y_val).float().mean().item()
                val_accuracies.append(val_acc)

            if (epoch + 1) % 10 == 0:
                logger.debug(f"Epoch {epoch+1}/{epochs}, Train Loss: {train_losses[-1]:.4f}, Val Loss: {val_loss:.4f}, Val Acc: {val_acc:.4f}")

        self.is_trained = True

        return {
            'status': 'success',
            'epochs': epochs,
            'train_loss': train_losses[-1] if train_losses else None,
            'val_loss': val_losses[-1] if val_losses else None,
            'val_accuracy': val_accuracies[-1] if val_accuracies else None,
            'history': {
                'train_loss': train_losses,
                'val_loss': val_losses,
                'val_accuracy': val_accuracies
            }
        }

    # ==================== 预测 ====================

    def predict(self, features: pd.DataFrame) -> np.ndarray:
        """
        预测

        Args:
            features: 特征 DataFrame

        Returns:
            预测概率数组
        """
        if self.model is None:
            logger.warning("模型未加载或未训练")
            return None

        if len(features) < self.lookback:
            logger.warning(f"数据不足，需要至少 {self.lookback} 条数据")
            return None

        data = features.values[-self.lookback:]
        X = data.reshape(1, self.lookback, self.feature_dim)
        X = torch.tensor(X, dtype=torch.float32).to(self.device)

        self.model.eval()
        with torch.no_grad():
            pred = self.model(X).cpu().numpy().flatten()

        return pred

    # ==================== 模型加载/保存 ====================

    def load_model(self, path: str):
        """
        加载 LSTM 模型（使用 state_dict）

        Args:
            path: 模型文件路径
        """
        if not _TORCH_AVAILABLE:
            logger.warning("PyTorch 未安装，无法加载模型")
            return

        try:
            checkpoint = torch.load(path, map_location=self.device)
            self.feature_dim = checkpoint.get('feature_dim', 0)
            self.lookback = checkpoint.get('lookback', self.lookback)
            self.hidden_size = checkpoint.get('hidden_size', self.hidden_size)
            self.num_layers = checkpoint.get('num_layers', self.num_layers)

            self.model = self._create_model(self.feature_dim)
            self.model.load_state_dict(checkpoint['model_state_dict'])
            self.model.to(self.device)
            self.is_trained = True
            logger.info(f"PyTorch LSTM 模型加载成功: {path}")
        except Exception as e:
            logger.error(f"加载 PyTorch LSTM 模型失败: {e}")

    def save_model(self, path: str):
        """
        保存 LSTM 模型（使用 state_dict）

        Args:
            path: 模型保存路径
        """
        if self.model is None:
            logger.warning("模型为空，无法保存")
            return

        try:
            checkpoint = {
                'model_state_dict': self.model.state_dict(),
                'feature_dim': self.feature_dim,
                'lookback': self.lookback,
                'hidden_size': self.hidden_size,
                'num_layers': self.num_layers,
            }
            torch.save(checkpoint, path)
            logger.info(f"PyTorch LSTM 模型保存成功: {path}")
        except Exception as e:
            logger.error(f"保存 PyTorch LSTM 模型失败: {e}")