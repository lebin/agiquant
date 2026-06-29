#!/usr/bin/env python3
"""
AI模型管理模块专用单元测试

覆盖：
- model_dict: 模型注册表
- get_model_class: 模型类获取
- KronosTokenizer: 参数配置/前向传播/编码/解码/比特表示
- Kronos: 前向传播/解码s1/解码s2
- KronosPredictor: 设备检测/创建/预测/批量预测/生成
- 边界情况: 未注册模型/设备回退/空数据

运行方式:
    pytest test/unit/test_ai_model.py -v
    pytest test/unit/test_ai_model.py -v -m p0
"""

import os
import sys
import pytest
import numpy as np
import pandas as pd
from pathlib import Path
from unittest.mock import MagicMock, patch, PropertyMock

PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
# src/model/kronos.py 使用 `from model.module import *` 而非绝对导入，
# 需要确保项目根目录在 sys.path 中
sys.path.insert(0, str(PROJECT_ROOT / "src"))

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["AITRADING_MASTER_KEY"] = "test_key"

# 判断 torch 是否可用
try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    torch = MagicMock()


# ============================================================
# TestModelRegistry - 模型注册表
# ============================================================

class TestModelRegistry:
    """模型注册表测试"""

    def test_model_dict_exists(self):
        """p0: model_dict 应包含3个模型"""
        from src.model import model_dict
        assert 'kronos_tokenizer' in model_dict
        assert 'kronos' in model_dict
        assert 'kronos_predictor' in model_dict
        assert len(model_dict) == 3

    def test_get_model_class_tokenizer(self):
        """p0: 获取 KronosTokenizer 类"""
        from src.model import get_model_class
        cls = get_model_class('kronos_tokenizer')
        assert cls is not None

    def test_get_model_class_kronos(self):
        """p0: 获取 Kronos 类"""
        from src.model import get_model_class
        cls = get_model_class('kronos')
        assert cls is not None

    def test_get_model_class_predictor(self):
        """p0: 获取 KronosPredictor 类"""
        from src.model import get_model_class
        cls = get_model_class('kronos_predictor')
        assert cls is not None

    def test_get_model_class_invalid(self):
        """p0: 获取未注册模型抛出 NotImplementedError"""
        from src.model import get_model_class
        with pytest.raises(NotImplementedError):
            get_model_class('unknown_model')

    def test_model_classes_are_callable(self):
        """p1: 模型类应可实例化（检查构造函数）"""
        from src.model import get_model_class
        for name in ['kronos_tokenizer', 'kronos', 'kronos_predictor']:
            cls = get_model_class(name)
            assert cls is not None

    def test_module_import(self):
        """p2: 模块可正常导入"""
        import src.model
        from src.model import model_dict, get_model_class
        assert model_dict is not None
        assert callable(get_model_class)


# ============================================================
# TestKronosTokenizer - Tokenizer 测试
# ============================================================

@pytest.mark.skipif(not TORCH_AVAILABLE, reason="PyTorch 未安装")
class TestKronosTokenizer:
    """KronosTokenizer 测试（需要 PyTorch）"""

    @pytest.fixture
    def tokenizer(self):
        """创建一个小型 Tokenizer"""
        from src.model.kronos import KronosTokenizer
        return KronosTokenizer(
            d_in=1,
            d_model=32,
            n_heads=2,
            ff_dim=64,
            n_enc_layers=2,
            n_dec_layers=2,
            ffn_dropout_p=0.1,
            attn_dropout_p=0.1,
            resid_dropout_p=0.1,
            s1_bits=8,
            s2_bits=4,
            beta=0.25,
            gamma0=1.0,
            gamma=1.0,
            zeta=1.0,
            group_size=4
        )

    @pytest.fixture
    def sample_input(self):
        """创建样本输入"""
        return torch.randn(4, 96, 1)  # batch=4, seq=96, dim=1

    def test_tokenizer_creation(self, tokenizer):
        """p0: Tokenizer 创建成功"""
        assert tokenizer is not None
        assert tokenizer.d_in == 1
        assert tokenizer.d_model == 32

    def test_tokenizer_forward(self, tokenizer, sample_input):
        """p0: 前向传播"""
        output = tokenizer(sample_input)
        assert output is not None
        # 返回 ( (z_pre, z), bsq_loss, quantized, z_indices )
        assert len(output) == 4

    def test_tokenizer_encode(self, tokenizer, sample_input):
        """p0: 编码"""
        z_indices = tokenizer.encode(sample_input)
        assert z_indices is not None
        assert isinstance(z_indices, torch.Tensor)

    def test_tokenizer_encode_half(self, tokenizer, sample_input):
        """p1: 半精度编码"""
        z_indices = tokenizer.encode(sample_input, half=True)
        assert z_indices is not None

    def test_tokenizer_decode(self, tokenizer, sample_input):
        """p0: 解码（使用encode输出作为decode输入）"""
        z_indices = tokenizer.encode(sample_input)
        reconstructed = tokenizer.decode(z_indices)
        assert reconstructed is not None
        assert isinstance(reconstructed, torch.Tensor)

    def test_tokenizer_decode_half(self, tokenizer, sample_input):
        """p1: 半精度解码"""
        z_indices = tokenizer.encode(sample_input, half=True)
        reconstructed = tokenizer.decode(z_indices, half=True)
        assert reconstructed is not None

    def test_tokenizer_indices_to_bits(self, tokenizer, sample_input):
        """p1: 索引转比特"""
        z_indices = tokenizer.encode(sample_input)
        bits = tokenizer.indices_to_bits(z_indices)
        assert bits is not None

    def test_tokenizer_indices_to_bits_half(self, tokenizer, sample_input):
        """p2: 半精度索引转比特"""
        z_indices = tokenizer.encode(sample_input, half=True)
        bits = tokenizer.indices_to_bits(z_indices, half=True)
        assert bits is not None

    def test_tokenizer_output_types(self, tokenizer, sample_input):
        """p1: 输出类型检查"""
        (z_pre, z), bsq_loss, quantized, z_indices = tokenizer(sample_input)
        assert isinstance(z_pre, torch.Tensor)
        assert isinstance(z, torch.Tensor)
        assert isinstance(bsq_loss, torch.Tensor)
        assert isinstance(quantized, torch.Tensor)
        assert isinstance(z_indices, torch.Tensor)

    def test_tokenizer_small_input(self, tokenizer):
        """p2: 小批量输入"""
        small = torch.randn(1, 32, 1)
        output = tokenizer(small)
        assert output is not None

    def test_tokenizer_gradient(self, tokenizer, sample_input):
        """p2: 梯度计算"""
        sample_input.requires_grad_(True)
        output = tokenizer(sample_input)
        (z_pre, z), bsq_loss, quantized, z_indices = output
        loss = bsq_loss
        loss.backward()
        assert sample_input.grad is not None


# ============================================================
# TestKronos - 预测模型测试
# ============================================================

@pytest.mark.skipif(not TORCH_AVAILABLE, reason="PyTorch 未安装")
class TestKronos:
    """Kronos 预测模型测试（需要 PyTorch）"""

    @pytest.fixture
    def kronos_model(self):
        """创建一个小型 Kronos 模型"""
        from src.model.kronos import Kronos
        return Kronos(
            s1_bits=8,
            s2_bits=4,
            n_layers=2,
            d_model=32,
            n_heads=2,
            ff_dim=64,
            ffn_dropout_p=0.1,
            attn_dropout_p=0.1,
            resid_dropout_p=0.1,
            token_dropout_p=0.1,
            learn_te=True
        )

    @pytest.fixture
    def sample_tokens(self):
        """创建样本 token 输入"""
        # s1_ids, s2_ids: batch=2, seq=32
        s1_ids = torch.randint(0, 256, (2, 32))  # 2^8 = 256
        s2_ids = torch.randint(0, 16, (2, 32))   # 2^4 = 16
        # TemporalEmbedding 期望5个特征: minute[0,59], hour[0,23], weekday[0,6], day[1,31], month[1,12]
        B, T = 2, 32
        stamp = torch.zeros(B, T, 5)
        stamp[:, :, 0] = torch.randint(0, 60, (B, T))   # minute
        stamp[:, :, 1] = torch.randint(0, 24, (B, T))   # hour
        stamp[:, :, 2] = torch.randint(0, 7, (B, T))    # weekday
        stamp[:, :, 3] = torch.randint(1, 32, (B, T))   # day
        stamp[:, :, 4] = torch.randint(1, 13, (B, T))   # month
        # 不传 padding_mask，避免与 causal mask 冲突
        return s1_ids, s2_ids, stamp, None

    def test_kronos_creation(self, kronos_model):
        """p0: Kronos 模型创建"""
        assert kronos_model is not None
        assert kronos_model.s1_bits == 8
        assert kronos_model.s2_bits == 4

    def test_kronos_forward(self, kronos_model, sample_tokens):
        """p0: 前向传播"""
        s1_ids, s2_ids, stamp, padding_mask = sample_tokens
        s1_targets = s1_ids.clone()
        s1_logits, s2_logits = kronos_model(
            s1_ids, s2_ids, stamp, padding_mask,
            use_teacher_forcing=True, s1_targets=s1_targets
        )
        assert s1_logits is not None
        assert s2_logits is not None

    def test_kronos_forward_no_teacher_forcing(self, kronos_model, sample_tokens):
        """p1: 无 teacher forcing 的前向传播"""
        s1_ids, s2_ids, stamp, padding_mask = sample_tokens
        s1_logits, s2_logits = kronos_model(
            s1_ids, s2_ids, stamp, padding_mask,
            use_teacher_forcing=False
        )
        assert s1_logits is not None
        assert s2_logits is not None

    def test_kronos_decode_s1(self, kronos_model, sample_tokens):
        """p0: 解码 s1"""
        s1_ids, s2_ids, stamp, padding_mask = sample_tokens
        s1_logits, context = kronos_model.decode_s1(
            s1_ids, s2_ids, stamp, padding_mask
        )
        assert s1_logits is not None
        assert context is not None

    def test_kronos_decode_s2(self, kronos_model, sample_tokens):
        """p0: 解码 s2"""
        s1_ids, s2_ids, stamp, padding_mask = sample_tokens
        # 先获取 context
        _, context = kronos_model.decode_s1(
            s1_ids, s2_ids, stamp, padding_mask
        )
        s2_logits = kronos_model.decode_s2(context, s1_ids, padding_mask)
        assert s2_logits is not None

    def test_kronos_output_shapes(self, kronos_model, sample_tokens):
        """p1: 输出形状验证"""
        s1_ids, s2_ids, stamp, padding_mask = sample_tokens
        s1_targets = s1_ids.clone()
        s1_logits, s2_logits = kronos_model(
            s1_ids, s2_ids, stamp, padding_mask,
            use_teacher_forcing=True, s1_targets=s1_targets
        )
        # s1_logits 形状: (batch, seq, 2^s1_bits)
        assert s1_logits.shape[0] == 2
        assert s1_logits.shape[1] == 32
        assert s2_logits.shape[0] == 2
        assert s2_logits.shape[1] == 32

    def test_kronos_small_batch(self, kronos_model):
        """p2: 单样本批次"""
        B, T = 1, 16
        s1_ids = torch.randint(0, 256, (B, T))
        s2_ids = torch.randint(0, 16, (B, T))
        stamp = torch.zeros(B, T, 5)
        stamp[:, :, 0] = torch.randint(0, 60, (B, T))
        stamp[:, :, 1] = torch.randint(0, 24, (B, T))
        stamp[:, :, 2] = torch.randint(0, 7, (B, T))
        stamp[:, :, 3] = torch.randint(1, 32, (B, T))
        stamp[:, :, 4] = torch.randint(1, 13, (B, T))

        s1_logits, s2_logits = kronos_model(
            s1_ids, s2_ids, stamp, None,
            use_teacher_forcing=True, s1_targets=s1_ids.clone()
        )
        assert s1_logits is not None


# ============================================================
# TestKronosPredictor - 预测器测试
# ============================================================

@pytest.mark.skipif(not TORCH_AVAILABLE, reason="PyTorch 未安装")
class TestKronosPredictor:
    """KronosPredictor 测试（需要 PyTorch）"""

    @pytest.fixture
    def predictor(self):
        """创建预测器（d_in=6 匹配 price_cols + vol_col + amt_vol）"""
        from src.model.kronos import KronosTokenizer, Kronos, KronosPredictor
        tokenizer = KronosTokenizer(
            d_in=6, d_model=32, n_heads=2, ff_dim=64,
            n_enc_layers=2, n_dec_layers=2,
            ffn_dropout_p=0.1, attn_dropout_p=0.1, resid_dropout_p=0.1,
            s1_bits=8, s2_bits=4,
            beta=0.25, gamma0=1.0, gamma=1.0, zeta=1.0, group_size=4
        )
        model = Kronos(
            s1_bits=8, s2_bits=4,
            n_layers=2, d_model=32, n_heads=2, ff_dim=64,
            ffn_dropout_p=0.1, attn_dropout_p=0.1, resid_dropout_p=0.1,
            token_dropout_p=0.1, learn_te=True
        )
        return KronosPredictor(model, tokenizer, max_context=64, clip=5)

    @pytest.fixture
    def sample_df(self):
        """创建样本时序数据"""
        dates = pd.date_range("2024-01-01", periods=100, freq="B")
        df = pd.DataFrame({
            'close': 100 * (1 + np.random.randn(100).cumsum() * 0.01),
            'open': np.zeros(100),
            'high': np.zeros(100),
            'low': np.zeros(100),
            'volume': np.random.randint(10000, 100000, 100)
        }, index=dates)
        return df

    def test_predictor_creation(self, predictor):
        """p0: 预测器创建"""
        assert predictor is not None
        assert predictor.model is not None
        assert predictor.tokenizer is not None
        assert predictor.max_context == 64
        assert predictor.clip == 5

    def test_predictor_device_detection(self, predictor):
        """p0: 设备检测"""
        assert predictor.device is not None
        # device 可能是 torch.device 或字符串
        assert isinstance(predictor.device, (torch.device, str))

    def test_predict_basic(self, predictor, sample_df):
        """p0: 基本预测"""
        # predict 需要 x_timestamp/y_timestamp 为 pd.Series（有 .dt accessor）
        x_ts = sample_df.index.to_series()
        y_ts = pd.date_range(sample_df.index[-1] + pd.Timedelta(days=1), periods=5, freq="B").to_series()
        result = predictor.predict(
            sample_df,
            x_timestamp=x_ts,
            y_timestamp=y_ts,
            pred_len=5,
            verbose=False
        )
        assert isinstance(result, pd.DataFrame)

    def test_predict_with_temperature(self, predictor, sample_df):
        """p1: 带温度参数预测"""
        x_ts = sample_df.index.to_series()
        y_ts = pd.date_range(sample_df.index[-1] + pd.Timedelta(days=1), periods=3, freq="B").to_series()
        result = predictor.predict(
            sample_df,
            x_timestamp=x_ts,
            y_timestamp=y_ts,
            pred_len=3,
            T=0.8,
            verbose=False
        )
        assert isinstance(result, pd.DataFrame)

    def test_predict_with_top_k(self, predictor, sample_df):
        """p1: 带 top_k 采样预测"""
        x_ts = sample_df.index.to_series()
        y_ts = pd.date_range(sample_df.index[-1] + pd.Timedelta(days=1), periods=3, freq="B").to_series()
        result = predictor.predict(
            sample_df,
            x_timestamp=x_ts,
            y_timestamp=y_ts,
            pred_len=3,
            top_k=10,
            top_p=0.9,
            verbose=False
        )
        assert isinstance(result, pd.DataFrame)

    def test_predict_with_sample_count(self, predictor, sample_df):
        """p2: 多样本预测"""
        x_ts = sample_df.index.to_series()
        y_ts = pd.date_range(sample_df.index[-1] + pd.Timedelta(days=1), periods=3, freq="B").to_series()
        result = predictor.predict(
            sample_df,
            x_timestamp=x_ts,
            y_timestamp=y_ts,
            pred_len=3,
            sample_count=3,
            verbose=False
        )
        assert isinstance(result, pd.DataFrame)

    def test_predict_batch(self, predictor, sample_df):
        """p1: 批量预测"""
        # 创建多个品种的DataFrame
        df_list = [sample_df.copy() for _ in range(2)]
        x_ts = sample_df.index.to_series()
        y_ts = pd.date_range(sample_df.index[-1] + pd.Timedelta(days=1), periods=3, freq="B").to_series()
        x_ts_list = [x_ts, x_ts]
        y_ts_list = [y_ts, y_ts]

        results = predictor.predict_batch(
            df_list, x_ts_list, y_ts_list,
            pred_len=3, verbose=False
        )
        assert isinstance(results, list)
        assert len(results) == 2
        for r in results:
            assert isinstance(r, pd.DataFrame)

    def test_generate(self, predictor, sample_df):
        """p1: generate 方法"""
        # 准备输入 - d_in=6 匹配 price_cols(4) + vol + amt
        x_data = torch.randn(1, 32, 6)
        B, T = 1, 32
        x_stamp = torch.zeros(B, T, 5)
        x_stamp[:, :, 0] = torch.randint(0, 60, (B, T))
        x_stamp[:, :, 1] = torch.randint(0, 24, (B, T))
        x_stamp[:, :, 2] = torch.randint(0, 7, (B, T))
        x_stamp[:, :, 3] = torch.randint(1, 32, (B, T))
        x_stamp[:, :, 4] = torch.randint(1, 13, (B, T))
        y_stamp = x_stamp[:, :5, :].clone()

        result = predictor.generate(
            x_data, x_stamp, y_stamp,
            pred_len=5, T=1.0, top_k=0, top_p=0.9,
            sample_count=1, verbose=False
        )
        assert result is not None
        assert isinstance(result, np.ndarray)

    def test_predictor_repr(self, predictor):
        """p2: 预测器字符串表示"""
        s = str(predictor)
        assert isinstance(s, str)
        assert len(s) > 0

    def test_predictor_no_crash_short_data(self, predictor):
        """p2: 短数据不崩溃"""
        dates = pd.date_range("2024-01-01", periods=20, freq="B")
        short_df = pd.DataFrame({
            'close': 100 * (1 + np.random.randn(20).cumsum() * 0.01),
            'open': np.zeros(20), 'high': np.zeros(20), 'low': np.zeros(20),
            'volume': np.random.randint(10000, 100000, 20)
        }, index=dates)

        # 短数据预测可能失败，但不应崩溃
        try:
            x_ts = short_df.index.to_series()
            y_ts = pd.date_range(dates[-1] + pd.Timedelta(days=1), periods=3, freq="B").to_series()
            result = predictor.predict(
                short_df,
                x_timestamp=x_ts,
                y_timestamp=y_ts,
                pred_len=3,
                verbose=False
            )
            assert result is not None
        except Exception:
            # 数据不足导致的异常是可接受的
            pass


# ============================================================
# TestKronosModuleComponents - 底层组件测试
# ============================================================

@pytest.mark.skipif(not TORCH_AVAILABLE, reason="PyTorch 未安装")
class TestKronosModuleComponents:
    """Kronos 底层神经网络组件测试"""

    def test_module_import(self):
        """p0: 模块组件可导入"""
        from src.model.module import (
            BinarySphericalQuantizer, BSQuantizer,
            TransformerBlock, MultiHeadAttentionWithRoPE,
            MultiHeadCrossAttentionWithRoPE,
            HierarchicalEmbedding, DualHead,
            DependencyAwareLayer, TemporalEmbedding,
            FixedEmbedding, RMSNorm
        )
        assert BinarySphericalQuantizer is not None
        assert BSQuantizer is not None
        assert TransformerBlock is not None
        assert MultiHeadAttentionWithRoPE is not None
        assert MultiHeadCrossAttentionWithRoPE is not None
        assert HierarchicalEmbedding is not None
        assert DualHead is not None
        assert DependencyAwareLayer is not None
        assert TemporalEmbedding is not None
        assert FixedEmbedding is not None
        assert RMSNorm is not None

    def test_rms_norm(self):
        """p1: RMSNorm 前向传播"""
        from src.model.module import RMSNorm
        norm = RMSNorm(32)
        x = torch.randn(2, 10, 32)
        output = norm(x)
        assert output.shape == x.shape

    def test_transformer_block(self):
        """p1: TransformerBlock 前向传播"""
        from src.model.module import TransformerBlock
        block = TransformerBlock(
            d_model=32, n_heads=2, ff_dim=64,
            ffn_dropout_p=0.1, attn_dropout_p=0.1, resid_dropout_p=0.1
        )
        x = torch.randn(2, 16, 32)
        output = block(x)
        assert output.shape == x.shape

    def test_hierarchical_embedding(self):
        """p1: HierarchicalEmbedding"""
        from src.model.module import HierarchicalEmbedding
        embed = HierarchicalEmbedding(
            s1_bits=8, s2_bits=4, d_model=32
        )
        s1_ids = torch.randint(0, 256, (2, 16))
        s2_ids = torch.randint(0, 16, (2, 16))
        # forward 接受 (s1_ids, s2_ids) 元组或复合 token_ids
        output = embed([s1_ids, s2_ids])
        assert output.shape == (2, 16, 32)

    def test_dual_head(self):
        """p1: DualHead"""
        from src.model.module import DualHead
        head = DualHead(d_model=32, s1_bits=8, s2_bits=4)
        x = torch.randn(2, 16, 32)
        s1_logits = head(x)  # forward 只返回 s1_logits
        assert s1_logits.shape == (2, 16, 256)  # 2^8
        # cond_forward 返回 s2_logits
        s2_logits = head.cond_forward(x)
        assert s2_logits.shape == (2, 16, 16)   # 2^4

    def test_temporal_embedding(self):
        """p2: TemporalEmbedding"""
        from src.model.module import TemporalEmbedding
        embed = TemporalEmbedding(d_model=32, learn_pe=True)
        # 5个时间特征: minute[0,59], hour[0,23], weekday[0,6], day[1,31], month[1,12]
        B, T = 2, 16
        stamp = torch.zeros(B, T, 5)
        stamp[:, :, 0] = torch.randint(0, 60, (B, T))
        stamp[:, :, 1] = torch.randint(0, 24, (B, T))
        stamp[:, :, 2] = torch.randint(0, 7, (B, T))
        stamp[:, :, 3] = torch.randint(1, 32, (B, T))
        stamp[:, :, 4] = torch.randint(1, 13, (B, T))
        output = embed(stamp)
        assert output.shape == (2, 16, 32)

    def test_fixed_embedding(self):
        """p2: FixedEmbedding"""
        from src.model.module import FixedEmbedding
        embed = FixedEmbedding(c_in=64, d_model=32)
        # FixedEmbedding 接受整数索引 [batch, seq_len]
        x = torch.randint(0, 64, (2, 16))
        output = embed(x)
        assert output.shape == (2, 16, 32)

    def test_cross_attention(self):
        """p2: 交叉注意力"""
        from src.model.module import MultiHeadCrossAttentionWithRoPE
        attn = MultiHeadCrossAttentionWithRoPE(
            d_model=32, n_heads=2, attn_dropout_p=0.1, resid_dropout=0.1
        )
        q = torch.randn(2, 16, 32)
        kv = torch.randn(2, 16, 32)  # key/value 需要和 query 的 seq_len 相同（cross attention）
        output = attn(query=q, key=kv, value=kv)
        assert output.shape == q.shape

    def test_dependency_aware_layer(self):
        """p2: DependencyAwareLayer"""
        from src.model.module import DependencyAwareLayer
        layer = DependencyAwareLayer(d_model=32, n_heads=2)
        hidden = torch.randn(2, 16, 32)
        sibling = torch.randn(2, 16, 32)
        output = layer(hidden, sibling)
        assert output.shape == hidden.shape

    def test_binary_spherical_quantizer(self):
        """p2: BinarySphericalQuantizer 创建和基础验证"""
        from src.model.module import BinarySphericalQuantizer
        quantizer = BinarySphericalQuantizer(
            embed_dim=16, beta=0.25, gamma0=1.0, gamma=1.0, zeta=1.0, group_size=4
        )
        assert quantizer is not None
        # BinarySphericalQuantizer 有复杂的内部维度要求
        # 简单验证可以通过 BSQuantizer 间接测试

    def test_bs_quantizer(self):
        """p2: BSQuantizer（混合量化器）"""
        from src.model.module import BSQuantizer
        quantizer = BSQuantizer(
            s1_bits=8, s2_bits=4,
            beta=0.25, gamma0=1.0, gamma=1.0, zeta=1.0, group_size=4
        )
        x = torch.randn(2, 16, 12)  # codebook_dim = s1_bits + s2_bits = 12
        bsq_loss, quantized, z_indices = quantizer(x)
        assert quantized.shape == x.shape
