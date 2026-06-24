#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/ai/kronos_adapter.py

"""
Kronos 金融大模型适配器

功能：
1. 将 Kronos 模型适配到 BaseAIModel 接口
2. 数据预处理（K线 → Kronos 格式）
3. 价格预测
4. 信号生成（基于预测结果）
5. OHLC 后处理校验（确保 high >= max(open/close), low <= min(open/close)）

注意：
- Kronos 原始源码位于 src/model/（保持原始状态，未经修改）
- 本适配器仅负责调用原始接口
- 如果 src/model/ 不存在，本适配器不可用
"""

import numpy as np
import pandas as pd
import torch
from typing import Optional, Dict, Any
from src.core.ai.base_ai_model import BaseAIModel
from src.core.utils.logger import logger

# ==================== 尝试导入 Kronos ====================
try:
    from src.model import KronosTokenizer, Kronos, KronosPredictor
    _KRONOS_AVAILABLE = True
except ImportError as e:
    KronosTokenizer = None
    Kronos = None
    KronosPredictor = None
    _KRONOS_AVAILABLE = False
    logger.debug(f"Kronos 不可用: {e}，请确保 src/model/ 目录存在")


def calc_time_stamps(x_timestamp):
    """计算时间戳特征"""
    time_df = pd.DataFrame()
    time_df['minute'] = x_timestamp.dt.minute
    time_df['hour'] = x_timestamp.dt.hour
    time_df['weekday'] = x_timestamp.dt.weekday
    time_df['day'] = x_timestamp.dt.day
    time_df['month'] = x_timestamp.dt.month
    return time_df


class KronosAdapter(BaseAIModel):
    """Kronos 金融大模型适配器"""

    def __init__(self, model_path: Optional[str] = None,
                 tokenizer_path: Optional[str] = None,
                 device: Optional[str] = None,
                 max_context: int = 512,
                 clip: float = 5.0):
        """初始化 Kronos 适配器"""
        super().__init__(model_path)
        self.max_context = max_context
        self.clip = clip
        self.price_cols = ['open', 'high', 'low', 'close']
        self.vol_col = 'volume'
        self.amt_col = 'amount'

        if not _KRONOS_AVAILABLE:
            logger.warning("Kronos 不可用，请确保 src/model/ 目录存在")
            return

        # 自动检测设备
        if device is None:
            if torch.cuda.is_available():
                device = "cuda:0"
            elif hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
                device = "mps"
            else:
                device = "cpu"
        self.device = device

        # 加载模型
        self.tokenizer = self._load_tokenizer(tokenizer_path)
        self.model = self._load_model(model_path)
        self.predictor = KronosPredictor(
            model=self.model,
            tokenizer=self.tokenizer,
            device=self.device,
            max_context=max_context,
            clip=clip
        )
        self.is_trained = True

        logger.info(f"Kronos 模型加载成功 (device={self.device})")

    def _load_tokenizer(self, path: Optional[str] = None):
        if path:
            return KronosTokenizer.from_pretrained(path)
        return KronosTokenizer.from_pretrained("Microsoft/Kronos-base")

    def _load_model(self, path: Optional[str] = None):
        if path:
            return Kronos.from_pretrained(path)
        return Kronos.from_pretrained("Microsoft/Kronos-base")

    def preprocess(self, df: pd.DataFrame) -> pd.DataFrame:
        """将 K线数据转换为 Kronos 输入格式"""
        price_df, time_df, timestamps = self._prepare_data(df)
        return price_df

    def _prepare_data(self, df: pd.DataFrame):
        """准备 Kronos 输入数据"""
        required_cols = ['open', 'high', 'low', 'close']
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"缺少必要列: {col}")

        if self.vol_col not in df.columns:
            df['volume'] = 0.0
        if self.amt_col not in df.columns:
            df['amount'] = df['volume'] * df['close']

        if isinstance(df.index, pd.DatetimeIndex):
            timestamps = df.index
        elif 'datetime' in df.columns:
            timestamps = pd.to_datetime(df['datetime'])
        else:
            timestamps = pd.date_range(end=pd.Timestamp.now(), periods=len(df))

        time_df = calc_time_stamps(timestamps)
        price_df = df[['open', 'high', 'low', 'close', 'volume', 'amount']].copy()

        return price_df, time_df, timestamps

    def _validate_ohlc(self, pred_df: pd.DataFrame) -> pd.DataFrame:
        """校验并修复 OHLC 数据"""
        df = pred_df.copy()

        high_violations = (
            (df['high'] < df['low']) |
            (df['high'] < df['open']) |
            (df['high'] < df['close'])
        ).sum()

        low_violations = (
            (df['low'] > df['high']) |
            (df['low'] > df['open']) |
            (df['low'] > df['close'])
        ).sum()

        if high_violations > 0 or low_violations > 0:
            logger.warning(
                f"OHLC 约束违规: high问题={high_violations}行, low问题={low_violations}行"
            )

            df['high'] = df[['open', 'high', 'low', 'close']].max(axis=1)
            df['low'] = df[['open', 'high', 'low', 'close']].min(axis=1)

        return df

    def predict(self, features: pd.DataFrame) -> np.ndarray:
        """使用 Kronos 进行价格预测"""
        if not _KRONOS_AVAILABLE:
            return np.array([])

        price_df, time_df, timestamps = self._prepare_data(features)

        hist_len = min(30, len(price_df))
        pred_len = 5

        x = price_df.iloc[-hist_len:].values
        x_stamp = time_df.iloc[-hist_len:].values

        last_ts = timestamps[-1]
        future_ts = pd.date_range(
            start=last_ts + pd.Timedelta(minutes=1),
            periods=pred_len,
            freq='1min'
        )
        y_stamp = calc_time_stamps(future_ts).values

        preds = self.predictor.generate(
            x=np.expand_dims(x, axis=0),
            x_stamp=np.expand_dims(x_stamp, axis=0),
            y_stamp=np.expand_dims(y_stamp, axis=0),
            pred_len=pred_len,
            T=1.0,
            top_k=0,
            top_p=0.9,
            sample_count=5,
            verbose=False
        )

        return preds.squeeze(0)

    def predict_signal(self, df: pd.DataFrame) -> Dict[str, Any]:
        """基于 Kronos 预测生成交易信号"""
        try:
            if not _KRONOS_AVAILABLE:
                return {'signal': 'hold', 'confidence': 0.5, 'error': 'Kronos 不可用'}

            preds = self.predict(df)
            if len(preds) == 0:
                return {'signal': 'hold', 'confidence': 0.5}

            pred_df = pd.DataFrame(preds, columns=self.price_cols + [self.vol_col, self.amt_col])
            pred_df = self._validate_ohlc(pred_df)

            current_price = df['close'].iloc[-1]
            future_price = pred_df['close'].iloc[-1]

            pred_change = (future_price - current_price) / current_price

            if pred_change > 0.01:
                signal = 'buy'
                confidence = min(0.95, 0.60 + abs(pred_change) * 5)
            elif pred_change < -0.01:
                signal = 'sell'
                confidence = min(0.95, 0.60 + abs(pred_change) * 5)
            else:
                signal = 'hold'
                confidence = 0.50

            return {
                'signal': signal,
                'confidence': confidence,
                'price': current_price,
                'predicted_price': future_price,
                'predicted_change': pred_change,
                'predicted_series': pred_df.to_dict('records')
            }

        except Exception as e:
            logger.error(f"Kronos 预测失败: {e}")
            return {'signal': 'hold', 'confidence': 0.5, 'error': str(e)}

    def load_model(self, path: str):
        if _KRONOS_AVAILABLE:
            self.model = self._load_model(path)

    def save_model(self, path: str):
        if _KRONOS_AVAILABLE and self.model:
            self.model.save_pretrained(path)
            self.tokenizer.save_pretrained(path)
            logger.info(f"Kronos 模型已保存: {path}")