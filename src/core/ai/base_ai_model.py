#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
AI 策略基类
"""

import numpy as np
import pandas as pd
from abc import ABC, abstractmethod
from typing import Dict, Optional

class BaseAIModel(ABC):
    """AI 策略基类"""
    
    def __init__(self, model_path: Optional[str] = None):
        self.model_path = model_path
        self.model = None
        self.is_trained = False
        
    @abstractmethod
    def preprocess(self, df: pd.DataFrame) -> pd.DataFrame:
        """数据预处理"""
        pass
        
    @abstractmethod
    def predict(self, features: pd.DataFrame) -> np.ndarray:
        """模型预测"""
        pass
        
    @abstractmethod
    def load_model(self, path: str):
        """加载模型"""
        pass
        
    @abstractmethod
    def save_model(self, path: str):
        """保存模型"""
        pass
        
    def create_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """创建技术指标特征"""
        df = df.copy()
        df['returns'] = df['close'].pct_change()
        df['log_returns'] = np.log(df['close'] / df['close'].shift(1))
        
        for period in [5, 10, 20, 50]:
            df[f'ma_{period}'] = df['close'].rolling(period).mean()
            df[f'ma_{period}_diff'] = df['close'] - df[f'ma_{period}']
            
        df['volatility_20'] = df['returns'].rolling(20).std()
        df['volume_ma'] = df['volume'].rolling(20).mean()
        df['volume_ratio'] = df['volume'] / df['volume_ma']
        
        df = df.dropna()
        return df
        
    def predict_signal(self, df: pd.DataFrame) -> Dict:
        """预测交易信号"""
        try:
            features = self.preprocess(df)
            if features.empty:
                return {'signal': 'hold', 'confidence': 0.5}
            predictions = self.predict(features)
            if predictions is None:
                return {'signal': 'hold', 'confidence': 0.5}
                
            last_pred = predictions[-1] if len(predictions) > 0 else 0.5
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
            print(f"AI 预测失败: {e}")
            return {'signal': 'hold', 'confidence': 0.5}