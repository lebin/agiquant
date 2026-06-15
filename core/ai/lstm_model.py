#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
LSTM 预测模型
"""

import numpy as np
import pandas as pd
from typing import Dict, Optional, Tuple
import tensorflow as tf
from tensorflow.keras.models import Sequential, load_model
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.optimizers import Adam
from core.ai.base_ai_model import BaseAIModel

class LSTMPredictor(BaseAIModel):
    """LSTM 预测模型"""
    
    def __init__(self, model_path: Optional[str] = None, lookback: int = 20):
        super().__init__(model_path)
        self.lookback = lookback
        self.feature_dim = 0
        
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
        df_features = self.preprocess(df)
        data = df_features.values
        X, y = self._create_sequences(data, self.lookback)
        if len(X) == 0:
            return {'status': 'failed', 'reason': '数据不足'}
            
        split = int(len(X) * 0.8)
        X_train, X_val = X[:split], X[split:]
        y_train, y_val = y[:split], y[split:]
        
        self.model = Sequential([
            LSTM(64, return_sequences=True, input_shape=(self.lookback, self.feature_dim)),
            Dropout(0.2),
            LSTM(32, return_sequences=False),
            Dropout(0.2),
            Dense(16, activation='relu'),
            Dense(1, activation='sigmoid')
        ])
        self.model.compile(optimizer=Adam(learning_rate=0.001),
                          loss='binary_crossentropy',
                          metrics=['accuracy'])
        
        history = self.model.fit(X_train, y_train, epochs=epochs, batch_size=batch_size,
                                 validation_data=(X_val, y_val), verbose=0)
        
        self.is_trained = True
        return {
            'status': 'success',
            'history': history.history,
            'train_acc': history.history['accuracy'][-1],
            'val_acc': history.history['val_accuracy'][-1] if 'val_accuracy' in history.history else None
        }
        
    def predict(self, features: pd.DataFrame) -> np.ndarray:
        """预测"""
        if self.model is None:
            return None
        if len(features) < self.lookback:
            return None
        data = features.values[-self.lookback:]
        X = data.reshape(1, self.lookback, self.feature_dim)
        pred = self.model.predict(X, verbose=0)
        return pred.flatten()
        
    def load_model(self, path: str):
        self.model = load_model(path)
        self.is_trained = True
        
    def save_model(self, path: str):
        if self.model:
            self.model.save(path)