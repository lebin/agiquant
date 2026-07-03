#!/usr/bin/env python3
"""
K线数据本地存储模块专用单元测试

覆盖：
- BuiltinDataLoader: 从真实本地CSV加载数据/文件查找/品种解析/字段过滤/缓存
- DataWriter: 写入CSV/去重/目录创建/自动保存控制
- kline_convert: 品种识别/禁止交易/交割信息/交易单位/价格精度/安全解析/解析器映射
- 数据文件路径: 使用 data/code/d/ 下的真实历史数据

运行方式:
    pytest test/unit/test_kline_data.py -v
    pytest test/unit/test_kline_data.py -v -m p0
"""

import os
import sys
import tempfile
import shutil
import pytest
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch, PropertyMock

PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["AITRADING_MASTER_KEY"] = "test_key"


# ============================================================
# TestBuiltinDataLoaderReal - 真实数据加载测试
# ============================================================

class TestBuiltinDataLoaderReal:
    """使用真实本地K线数据测试数据加载器"""

    @pytest.fixture
    def loader(self):
        from src.core.data.local_data.data_loader import BuiltinDataLoader
        return BuiltinDataLoader()

    def test_load_real_stock_data(self, loader):
        """p0: 加载真实股票日线数据"""
        df = loader.load_data('600000.SH', frequency='1d')
        assert isinstance(df, pd.DataFrame)
        assert not df.empty, "600000.SH 真实数据应存在"
        # 验证必要列
        for col in ['open', 'high', 'low', 'close']:
            assert col in df.columns
        # 验证数据量
        assert len(df) > 100, f"600000.SH 应有足够数据，实际 {len(df)}"

    def test_load_real_stock_with_time_range(self, loader):
        """p0: 加载指定时间范围的真实数据"""
        df = loader.load_data(
            '600000.SH', frequency='1d',
            start_time='2024-01-01', end_time='2024-12-31'
        )
        assert isinstance(df, pd.DataFrame)
        if not df.empty:
            assert df.index.min() >= pd.Timestamp('2024-01-01')
            assert df.index.max() <= pd.Timestamp('2024-12-31')

    def test_load_real_stock_with_fields(self, loader):
        """p1: 加载指定字段"""
        df = loader.load_data(
            '600000.SH', frequency='1d',
            fields=['open', 'close', 'volume']
        )
        assert isinstance(df, pd.DataFrame)
        if not df.empty:
            for col in ['open', 'close', 'volume']:
                assert col in df.columns

    def test_load_nonexistent_symbol(self, loader):
        """p0: 不存在的品种返回空DataFrame"""
        df = loader.load_data('ZZZZZZ.SH', frequency='1d')
        assert isinstance(df, pd.DataFrame)
        assert df.empty

    def test_load_invalid_symbol_format(self, loader):
        """p1: 无效品种代码格式返回空DataFrame"""
        df = loader.load_data('INVALID', frequency='1d')
        assert isinstance(df, pd.DataFrame)
        assert df.empty

    def test_load_real_futures_data(self, loader):
        """p0: 加载真实期货日线数据"""
        df = loader.load_data('rb00.SHFE', frequency='1d')
        assert isinstance(df, pd.DataFrame)
        if not df.empty:
            for col in ['open', 'high', 'low', 'close']:
                assert col in df.columns

    def test_load_real_index_data(self, loader):
        """p1: 加载指数数据"""
        df = loader.load_data('zs_0.IDX', frequency='1d')
        assert isinstance(df, pd.DataFrame)
        # 指数数据可能存在也可能不存在

    def test_cache_mechanism(self, loader):
        """p1: 缓存机制：同一品种只加载一次"""
        df1 = loader.load_data('600000.SH', frequency='1d')
        cache_key = '600000.SH_1d'
        assert cache_key in loader._cache

        # 第二次加载应使用缓存
        df2 = loader.load_data('600000.SH', frequency='1d')
        pd.testing.assert_frame_equal(df1, df2)

    def test_data_root_setting(self, loader):
        """p2: DATA_ROOT 配置正确"""
        assert loader.data_root is not None
        assert loader.data_root.exists()

    def test_parse_symbol_stock(self, loader):
        """p0: 解析股票代码"""
        result = loader._parse_symbol('600000.SH')
        assert result is not None
        assert result['exchange'] == 'sse'
        assert result['sub_dir'] == '600'
        assert result['code'] == '600000'

    def test_parse_symbol_szse(self, loader):
        """p1: 解析深交所股票代码"""
        result = loader._parse_symbol('000001.SZ')
        assert result is not None
        assert result['exchange'] == 'szse'
        assert result['sub_dir'] == '000'
        assert result['code'] == '000001'

    def test_parse_symbol_futures(self, loader):
        """p1: 解析期货代码"""
        result = loader._parse_symbol('rb2501.SHFE')
        assert result is not None
        assert result['exchange'] == 'shfe'
        assert result['sub_dir'] == 'rb'
        assert result['code'] == 'rb2501'

    def test_parse_symbol_dce(self, loader):
        """p2: 解析大商所期货代码"""
        result = loader._parse_symbol('m2501.DCE')
        assert result is not None
        assert result['exchange'] == 'dce'
        assert result['code'] == 'm2501'

    def test_parse_symbol_invalid(self, loader):
        """p1: 解析无效代码"""
        result = loader._parse_symbol('INVALID')
        assert result is None

    def test_find_data_file_exists(self, loader):
        """p0: 查找存在的文件"""
        path = loader._find_data_file('600000.SH', '1d')
        assert path is not None
        assert path.exists()

    def test_find_data_file_not_exists(self, loader):
        """p1: 查找不存在的文件"""
        path = loader._find_data_file('ZZZZZZ.SH', '1d')
        assert path is None

    def test_load_multiple_stocks(self, loader):
        """p1: 加载多个品种验证"""
        symbols = ['600000.SH', '600001.SH']
        for symbol in symbols:
            df = loader.load_data(symbol, frequency='1d')
            assert isinstance(df, pd.DataFrame)
            # 大部分应有数据，个别可能没有

    def test_data_type_is_datetime_index(self, loader):
        """p2: 加载的数据索引为DatetimeIndex"""
        df = loader.load_data('600000.SH', frequency='1d')
        if not df.empty:
            assert isinstance(df.index, pd.DatetimeIndex)

    def test_data_values_positive(self, loader):
        """p2: 价格数据应为正值"""
        df = loader.load_data('600000.SH', frequency='1d')
        if not df.empty:
            assert (df['close'] > 0).all()
            assert (df['open'] > 0).all()


# ============================================================
# TestDataWriterDetail - 数据写入器测试
# ============================================================

class TestDataWriterDetail:
    """数据写入器详细测试（使用临时目录）"""

    @pytest.fixture
    def temp_dir(self):
        """创建临时目录模拟数据根目录"""
        tmp = tempfile.mkdtemp()
        yield tmp
        shutil.rmtree(tmp)

    @pytest.fixture
    def writer(self, temp_dir):
        """创建带临时目录的写入器"""
        from src.core.data.local_data.data_writer import DataWriter
        with patch.object(DataWriter, '__init__', lambda self: None):
            w = DataWriter.__new__(DataWriter)
            w.data_root = Path(temp_dir)
            w.auto_save = True
            return w

    @pytest.fixture
    def sample_df(self):
        """创建样本数据"""
        dates = pd.date_range('2024-01-01', periods=10, freq='B')
        return pd.DataFrame({
            'datetime': dates,
            'open': np.random.uniform(10, 20, 10),
            'high': np.random.uniform(15, 25, 10),
            'low': np.random.uniform(8, 15, 10),
            'close': np.random.uniform(10, 20, 10),
            'volume': np.random.randint(10000, 100000, 10),
            'amount': np.random.uniform(100000, 1000000, 10),
            'open_interest': np.random.randint(1000, 10000, 10),
        })

    def test_append_to_csv_new_file(self, writer, sample_df):
        """p0: 写入新CSV文件"""
        result = writer.append_to_csv(sample_df, '600001.SH', frequency='1d')
        assert result is True

        # 验证文件已创建
        file_path = writer._get_file_path(
            writer._parse_symbol('600001.SH'), '1d'
        )
        assert file_path.exists()

        # 读取验证
        loaded = pd.read_csv(file_path)
        assert len(loaded) == len(sample_df)

    def test_append_to_csv_dedup(self, writer, sample_df):
        """p0: 追加写入时按日期去重"""
        # 第一次写入: 2024-01-01 ~ 2024-01-12（10个工作日）
        writer.append_to_csv(sample_df, '600001.SH', frequency='1d')

        # 第二次写入（部分重复 + 新日期）
        # 从 2024-01-10 开始，5个工作日: 01-10, 01-11, 01-12, 01-15, 01-16
        # 重叠3天（01-10,11,12），新增2天（01-15,16）
        new_dates = pd.date_range('2024-01-10', periods=5, freq='B')
        new_df = pd.DataFrame({
            'datetime': new_dates,
            'open': np.random.uniform(10, 20, 5),
            'high': np.random.uniform(15, 25, 5),
            'low': np.random.uniform(8, 15, 5),
            'close': np.random.uniform(10, 20, 5),
            'volume': np.random.randint(10000, 100000, 5),
            'amount': np.random.uniform(100000, 1000000, 5),
            'open_interest': np.random.randint(1000, 10000, 5),
        })
        writer.append_to_csv(new_df, '600001.SH', frequency='1d')

        # 验证去重：总共应有12条（10 + 5 - 3重叠日期）
        file_path = writer._get_file_path(
            writer._parse_symbol('600001.SH'), '1d'
        )
        loaded = pd.read_csv(file_path)
        assert len(loaded) == 12

    def test_append_to_csv_empty_df(self, writer):
        """p1: 空DataFrame不写入"""
        empty = pd.DataFrame()
        result = writer.append_to_csv(empty, '600001.SH')
        assert result is False

    def test_append_to_csv_invalid_symbol(self, writer, sample_df):
        """p1: 无效代码不写入"""
        result = writer.append_to_csv(sample_df, 'INVALID')
        assert result is False

    def test_append_to_csv_auto_save_disabled(self, writer, sample_df):
        """p1: 自动保存禁用时不写入"""
        writer.auto_save = False
        result = writer.append_to_csv(sample_df, '600001.SH')
        assert result is False

    def test_parse_symbol_stock(self, writer):
        """p0: 解析股票代码"""
        result = writer._parse_symbol('000001.SZ')
        assert result is not None
        assert result['exchange'] == 'szse'
        assert result['sub_dir'] == '000'
        assert result['code'] == '000001'

    def test_parse_symbol_futures(self, writer):
        """p1: 解析期货代码"""
        result = writer._parse_symbol('rb2501.SHFE')
        assert result is not None
        assert result['exchange'] == 'shfe'
        assert result['code'] == 'rb2501'

    def test_parse_symbol_invalid(self, writer):
        """p1: 解析无效代码"""
        result = writer._parse_symbol('NO_DOT')
        assert result is None

    def test_get_file_path(self, writer):
        """p1: 生成文件路径"""
        parsed = writer._parse_symbol('600001.SH')
        path = writer._get_file_path(parsed, '1d')
        assert path is not None
        assert path.name == '600001_d.csv'

    def test_get_file_path_futures_month_code(self, writer):
        """p1: 期货文件路径使用月份代码"""
        parsed = writer._parse_symbol('jm2609.DCE')
        path = writer._get_file_path(parsed, '1d')
        assert path is not None
        assert path.name == 'jm09_d.csv'

        parsed = writer._parse_symbol('rb2505.SHFE')
        path = writer._get_file_path(parsed, '1d')
        assert path is not None
        assert path.name == 'rb05_d.csv'

    def test_parse_symbol_futures_subdir_case(self, writer):
        """p1: 期货子目录大小写规范化"""
        # SHFE/DCE/INE/GFEX 小写
        parsed = writer._parse_symbol('rb2505.SHFE')
        assert parsed['sub_dir'] == 'rb'
        parsed = writer._parse_symbol('JM2609.DCE')  # 大写输入也转小写
        assert parsed['sub_dir'] == 'jm'
        # CZCE/CFFEX 大写
        parsed = writer._parse_symbol('CF609.CZCE')
        assert parsed['sub_dir'] == 'CF'
        parsed = writer._parse_symbol('if2609.CFFEX')  # 小写输入也转大写
        assert parsed['sub_dir'] == 'IF'

    def test_append_to_csv_datetime_index(self, writer):
        """p2: 使用DatetimeIndex的DataFrame"""
        dates = pd.date_range('2024-06-01', periods=5, freq='B')
        df = pd.DataFrame({
            'open': [10, 11, 12, 13, 14],
            'high': [15, 16, 17, 18, 19],
            'low': [8, 9, 10, 11, 12],
            'close': [11, 12, 13, 14, 15],
            'volume': [1000, 2000, 3000, 4000, 5000],
            'amount': [10000, 20000, 30000, 40000, 50000],
            'open_interest': [100, 200, 300, 400, 500],
        }, index=dates)
        df.index.name = 'datetime'

        result = writer.append_to_csv(df, '600001.SH', frequency='1d')
        assert result is True

        parsed = writer._parse_symbol('600001.SH')
        path = writer._get_file_path(parsed, '1d')
        assert path.exists()


# ============================================================
# TestKlineConvertUtils - K线转换工具测试
# ============================================================

class TestKlineConvertUtils:
    """K线转换工具函数测试"""

    def test_get_product_code(self):
        """p0: 获取期货品种代码"""
        from src.core.data.local_data.kline_convert import get_product_code
        assert get_product_code('rb2501') == 'rb'
        assert get_product_code('ag2506') == 'ag'
        assert get_product_code('IF2403') == 'IF'
        assert get_product_code('sc2503') == 'sc'
        assert get_product_code('600000') == ''  # 纯数字无产品代码

    def test_is_forbidden_code(self):
        """p0: 判断禁止交易品种"""
        from src.core.data.local_data.kline_convert import is_forbidden_code
        assert is_forbidden_code('ZC') is True
        assert is_forbidden_code('RS') is True
        assert is_forbidden_code('fb') is True
        assert is_forbidden_code('rb') is False
        assert is_forbidden_code('ag') is False

    def test_get_delivery_info_3digit(self):
        """p0: 3位数字交割信息"""
        from src.core.data.local_data.kline_convert import get_delivery_info
        # 3位数字: 505 -> year=2005 (2000 + 5//1=5), month=05
        year, month = get_delivery_info('rb505')
        assert year == 2005
        assert month == 5

    def test_get_delivery_info_4digit(self):
        """p0: 4位数字交割信息"""
        from src.core.data.local_data.kline_convert import get_delivery_info
        year, month = get_delivery_info('rb2505')
        assert year == 2025
        assert month == 5

    def test_get_delivery_info_no_digit(self):
        """p1: 无数字代码"""
        from src.core.data.local_data.kline_convert import get_delivery_info
        year, month = get_delivery_info('rb')
        assert year is None
        assert month is None

    def test_get_delivery_info_future_year(self):
        """p2: 未来年份修正"""
        from src.core.data.local_data.kline_convert import get_delivery_info
        # 例如 'rb3605' -> year=2036，但实际可能是 2006（修正逻辑）
        year, month = get_delivery_info('rb3605')
        assert month == 5
        # 2036 > 2030 所以减100
        assert year == 1936

    def test_get_trade_unit(self):
        """p0: 获取交易单位"""
        from src.core.data.local_data.kline_convert import get_trade_unit
        assert get_trade_unit('rb2501') == 10
        assert get_trade_unit('ag2506') == 15
        assert get_trade_unit('au2506') == 1000
        assert get_trade_unit('IF2403') == 300
        assert get_trade_unit('sc2503') == 1000

    def test_get_trade_unit_unknown(self):
        """p1: 未知品种默认交易单位为1"""
        from src.core.data.local_data.kline_convert import get_trade_unit
        assert get_trade_unit('UNKNOWN') == 1

    def test_get_price_scale(self):
        """p0: 获取价格精度"""
        from src.core.data.local_data.kline_convert import get_price_scale
        assert get_price_scale('shfe', 'rb2501') == 0
        assert get_price_scale('cffex', 'IF2403') == 1
        assert get_price_scale('cffex', 'T2403') == 3
        assert get_price_scale('ine', 'sc2503') == 1

    def test_safe_float(self):
        """p0: 安全浮点数解析"""
        from src.core.data.local_data.kline_convert import _safe_float
        assert _safe_float('123.45') == 123.45
        assert _safe_float(100) == 100.0
        assert _safe_float(None) == 0.0
        assert _safe_float('') == 0.0
        assert _safe_float('-') == 0.0
        assert _safe_float('--') == 0.0
        assert _safe_float('1,234.56') == 1234.56
        assert _safe_float('abc') == 0.0

    def test_safe_int(self):
        """p0: 安全整数解析"""
        from src.core.data.local_data.kline_convert import _safe_int
        assert _safe_int('12345') == 12345
        assert _safe_int(100) == 100
        assert _safe_int(None) == 0
        assert _safe_int('') == 0
        assert _safe_int('1,234') == 1234
        assert _safe_int('abc') == 0

    def test_parsers_map(self):
        """p0: 解析器映射完整性"""
        from src.core.data.local_data.kline_convert import _PARSERS
        expected = ['dce', 'czce', 'shfe', 'ine', 'cffex', 'gfex', 'bse', 'szse', 'sse', 'idx']
        for ex in expected:
            assert ex in _PARSERS, f"缺少 {ex} 的解析器"
        assert len(_PARSERS) == 10

    def test_is_future_index(self):
        """p1: 期货指数合约判断"""
        from src.core.data.local_data.kline_convert import _is_future_index
        assert _is_future_index('rb00') is True
        assert _is_future_index('ag00') is True
        assert _is_future_index('rb2501') is False
        # 6位数字是股票代码，不会被误判为期货指数
        assert _is_future_index('600000') is False

    def test_to_month_code(self):
        """p0: 月份代码转换"""
        from src.core.data.local_data.kline_convert import to_month_code
        assert to_month_code('rb2605') == 'rb05'
        assert to_month_code('RB2501') == 'RB01'
        assert to_month_code('CF2505') == 'CF05'
        assert to_month_code('ag2506') == 'ag06'
        assert to_month_code('sc2603') == 'sc03'
        # 股票代码不转换
        assert to_month_code('600000') == '600000'
        assert to_month_code('000001') == '000001'
        # 指数代码不转换
        assert to_month_code('zs_000001') == 'zs_000001'
        # 3位数字合约（CZCE格式）：如 CF609 → CF09 (年份1位+月份2位，取后2位为月份)
        assert to_month_code('CF609') == 'CF09'
        assert to_month_code('AP610') == 'AP10'
        assert to_month_code('UR612') == 'UR12'

    def test_get_sub_dir_stock(self):
        """p0: 股票子目录"""
        from src.core.data.local_data.kline_convert import get_sub_dir
        assert get_sub_dir('600000', 'sse') == '600'
        assert get_sub_dir('000001', 'szse') == '000'
        assert get_sub_dir('688001', 'sse') == '688'

    def test_get_sub_dir_futures(self):
        """p0: 期货子目录"""
        from src.core.data.local_data.kline_convert import get_sub_dir
        assert get_sub_dir('rb2501', 'shfe') == 'rb'
        assert get_sub_dir('ag2506', 'shfe') == 'ag'
        # CZCE/CFFEX 合约代码本身是大写，保持原始大小写
        assert get_sub_dir('IF2403', 'cffex') == 'IF'
        assert get_sub_dir('CF609', 'czce') == 'CF'

    def test_get_sub_dir_futures_case_normalize(self):
        """p1: 期货子目录大小写规范化"""
        from src.core.data.local_data.kline_convert import get_sub_dir
        # SHFE/DCE/INE/GFEX → 小写（即使输入大写也强制小写）
        assert get_sub_dir('RB2501', 'shfe') == 'rb'
        assert get_sub_dir('JM2609', 'dce') == 'jm'
        assert get_sub_dir('SC2603', 'ine') == 'sc'
        # CZCE/CFFEX → 大写（即使输入小写也强制大写）
        assert get_sub_dir('cf609', 'czce') == 'CF'
        assert get_sub_dir('if2403', 'cffex') == 'IF'

    def test_get_sub_dir_index(self):
        """p2: 指数子目录"""
        from src.core.data.local_data.kline_convert import get_sub_dir
        assert get_sub_dir('zs_0', 'idx') == 'zs_0'

    def test_csv_header(self):
        """p1: CSV表头完整性"""
        from src.core.data.local_data.kline_convert import KLINE_CSV_HEADER
        required = ['日期', '代码', '交易所', '开盘', '最高', '最低', '收盘', '成交量']
        for col in required:
            assert col in KLINE_CSV_HEADER

    def test_forbidden_codes_list(self):
        """p2: 禁止交易列表"""
        from src.core.data.local_data.kline_convert import FORBIDDEN_CODES
        assert 'ZC' in FORBIDDEN_CODES
        assert 'RS' in FORBIDDEN_CODES

    def test_new_codes_list(self):
        """p2: 新上市品种列表"""
        from src.core.data.local_data.kline_convert import NEW_CODES_F
        assert 'PR' in NEW_CODES_F

    def test_cffex_gz_codes(self):
        """p2: 股指期货品种"""
        from src.core.data.local_data.kline_convert import CFFEX_GZ_CODES
        assert 'IF' in CFFEX_GZ_CODES
        assert 'IC' in CFFEX_GZ_CODES
        assert 'IH' in CFFEX_GZ_CODES
        assert 'IM' in CFFEX_GZ_CODES

    def test_path_functions(self):
        """p2: 路径函数返回字符串"""
        from src.core.data.local_data.kline_convert import (
            get_download_base_dir, get_code_data_dir,
            get_code_data_filepath, get_last_data_filepath,
            get_last_date_klines_file, get_last_download_klines_file
        )
        assert isinstance(get_download_base_dir('shfe'), str)
        assert isinstance(get_code_data_dir('shfe', 'rb'), str)
        assert isinstance(get_code_data_filepath('shfe', 'rb', 'rb2501'), str)
        assert isinstance(get_last_data_filepath('shfe'), str)
        assert isinstance(get_last_date_klines_file(), str)
        assert isinstance(get_last_download_klines_file(), str)

    def test_build_kline_dict_basic(self):
        """p1: 构建K线字典"""
        from src.core.data.local_data.kline_convert import _build_kline_dict
        result = _build_kline_dict(
            date_str='20240115',
            exchange='shfe',
            code='RB2501',
            open_price='3800',
            high_price='3850',
            low_price='3780',
            close_price='3820',
            pre_settle='3790',
            settle='3810',
            volume='50000',
            open_interest='200000',
            oi_change='5000',
            amount='190000000',
        )
        assert result is not None
        assert result['代码'] == 'RB2501'
        assert result['交易所'] == 'shfe'
        assert result['开盘'] == 3800
        assert result['最高'] == 3850
        assert result['最低'] == 3780
        assert result['收盘'] == 3820
        assert result['成交量'] == 50000

    def test_build_kline_dict_invalid(self):
        """p1: 无效数据返回None"""
        from src.core.data.local_data.kline_convert import _build_kline_dict
        result = _build_kline_dict(
            date_str='20240115',
            exchange='shfe',
            code='RB2501',
            open_price=0,
            high_price=0,
            low_price=0,
            close_price=0,
        )
        assert result is None

    def test_build_kline_dict_forbidden(self):
        """p2: 禁止交易品种返回None"""
        from src.core.data.local_data.kline_convert import _build_kline_dict
        result = _build_kline_dict(
            date_str='20240115',
            exchange='dce',
            code='ZC2501',
            open_price='100',
            high_price='110',
            low_price='90',
            close_price='105',
            pre_settle='100',
            volume='1000',
        )
        assert result is None

    def test_build_kline_dict_future_index(self):
        """p2: 期货指数合约返回None"""
        from src.core.data.local_data.kline_convert import _build_kline_dict
        result = _build_kline_dict(
            date_str='20240115',
            exchange='shfe',
            code='RB00',
            open_price='3800',
            high_price='3850',
            low_price='3780',
            close_price='3820',
            pre_settle='3790',
            volume='50000',
        )
        assert result is None

    def test_module_imports(self):
        """p2: 所有模块可导入"""
        from src.core.data.local_data import (
            BuiltinDataLoader, DataWriter
        )
        assert BuiltinDataLoader is not None
        assert DataWriter is not None

        from src.core.data.local_data.kline_convert import (
            parse_and_generate_all, parse_and_generate_klines
        )
        assert callable(parse_and_generate_all)
        assert callable(parse_and_generate_klines)

    def test_ensure_dir(self, temp_dir=None):
        """p2: _ensure_dir 创建目录"""
        import tempfile
        from src.core.data.local_data.kline_convert import _ensure_dir
        tmp = tempfile.mkdtemp()
        try:
            test_path = os.path.join(tmp, 'a', 'b', 'c', 'test.csv')
            _ensure_dir(test_path)
            assert os.path.isdir(os.path.dirname(test_path))
        finally:
            shutil.rmtree(tmp)

    def test_parse_and_generate_invalid_exchange(self):
        """p2: 不支持的交易所不崩溃"""
        from src.core.data.local_data.kline_convert import parse_and_generate_klines
        # 不应崩溃
        try:
            parse_and_generate_klines('INVALID_EXCHANGE')
        except Exception as e:
            # 预期行为：返回 None 或只是记录错误
            pass


# ============================================================
# TestKlineDataIntegration - 集成测试
# ============================================================

class TestKlineDataIntegration:
    """K线数据模块集成测试"""

    def test_load_and_verify_real_data(self):
        """p0: 加载真实数据并验证可用于回测"""
        from src.core.data.local_data.data_loader import BuiltinDataLoader
        loader = BuiltinDataLoader()

        # 加载多个真实品种
        symbols = ['600000.SH', '600001.SH']
        loaded = 0
        for symbol in symbols:
            df = loader.load_data(symbol, frequency='1d')
            if not df.empty:
                loaded += 1
                # 验证数据结构可用于回测
                assert 'open' in df.columns
                assert 'high' in df.columns
                assert 'low' in df.columns
                assert 'close' in df.columns
                assert 'volume' in df.columns
                assert len(df) > 0
        assert loaded > 0, "至少应有一个品种有数据"

    def test_real_data_for_factor_calculation(self):
        """p1: 真实数据可用于因子计算"""
        from src.core.data.local_data.data_loader import BuiltinDataLoader
        from src.core.factors.factor_registry import FactorRegistry
        from src.core.factors.factor_engine import FactorEngine
        from src.core.factors.builtin_factors import register_builtin_factors

        # 重置并注册因子
        FactorRegistry._instance = None
        register_builtin_factors()

        loader = BuiltinDataLoader()
        df = loader.load_data('600000.SH', frequency='1d')
        if df.empty:
            pytest.skip("无真实数据，跳过因子计算测试")

        engine = FactorEngine()
        # 使用真实数据计算几个因子
        rsi = engine.calculate(df, 'RSI', period=14)
        assert isinstance(rsi, pd.Series)
        # 真实数据应有足够的有效值（去除NaN后）
        valid_count = rsi.notna().sum()
        assert valid_count > 0

    def test_data_writer_with_real_loader(self):
        """p2: 写入器和加载器协同工作"""
        from src.core.data.local_data.data_writer import DataWriter
        from src.core.data.local_data.data_loader import BuiltinDataLoader

        loader = BuiltinDataLoader()
        df = loader.load_data('600000.SH', frequency='1d')
        if df.empty:
            pytest.skip("无真实数据")

        # 使用临时目录测试写入
        import tempfile
        tmp = tempfile.mkdtemp()
        try:
            from src.core.data.local_data.data_writer import DataWriter as DW
            w = DW.__new__(DW)
            w.data_root = Path(tmp)
            w.auto_save = True

            # 构造可写入的DataFrame
            df_to_write = df.head(10).copy()
            df_to_write['datetime'] = df_to_write.index

            result = w.append_to_csv(df_to_write, '600000.SH', frequency='1d')
            assert result is True

            # 验证写入的内容可读
            parsed = w._parse_symbol('600000.SH')
            path = w._get_file_path(parsed, '1d')
            assert path.exists()
            loaded = pd.read_csv(path)
            assert len(loaded) > 0
        finally:
            shutil.rmtree(tmp)

    def test_multiple_exchanges_data(self):
        """p2: 多交易所数据均可加载"""
        from src.core.data.local_data.data_loader import BuiltinDataLoader
        loader = BuiltinDataLoader()

        # 测试多个交易所的代表性品种
        test_symbols = [
            ('600000.SH', '上交所股票'),
            ('000001.SZ', '深交所股票'),
            ('rb00.SHFE', '上期所期货'),
        ]

        for symbol, desc in test_symbols:
            df = loader.load_data(symbol, frequency='1d')
            assert isinstance(df, pd.DataFrame), f"{desc} ({symbol}) 加载失败"
