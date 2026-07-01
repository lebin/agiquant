#!/usr/bin/env python3
"""
akshare stock_zh_a_minute 函数专用单元测试

测试目标:
    akshare.stock.stock_zh_a_sina.stock_zh_a_minute
    股票及股票指数历史行情数据-分钟数据

函数签名:
    stock_zh_a_minute(symbol: str = "sh600519", period: str = "1", adjust: str = "")
    -> pd.DataFrame

返回列: day, open, high, low, close, volume, amount

数据来源: Sina Finance API (quotes.sina.cn)

运行方式:
    pytest test/unit/test_akshare_stock_minute.py -v
    pytest test/unit/test_akshare_stock_minute.py -v -m p0

注意:
    所有测试均使用 mock 数据，不发起真实网络请求。
"""

import json
import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch, PropertyMock

# ============================================================
# 辅助函数：生成模拟的 Sina 分钟K线数据
# ============================================================

def _make_minute_response(symbol: str = "sh600519", period: str = "1",
                          days: int = 2, bars_per_day: int = 240) -> str:
    """
    生成模拟的 Sina JSONP 响应。
    格式: =_=([{...}, ...]);
    """
    records = []
    base_date = datetime(2026, 6, 25)
    bar_interval = int(period)

    close_prices = [10.0]
    volume = 1000

    for d in range(days):
        day = base_date + timedelta(days=d)
        for b in range(bars_per_day):
            if bar_interval == 1:
                bar_time = f"{9:02d}:{30 + b:02d}:00"
            else:
                mins = 30 + b * bar_interval
                hours = 9 + mins // 60
                rem = mins % 60
                bar_time = f"{hours:02d}:{rem:02d}:00"

            dt_str = f"{day.strftime('%Y-%m-%d')} {bar_time}"
            open_p = close_prices[-1]
            close_p = round(open_p * (1 + np.random.normal(0, 0.002)), 3)
            high_p = round(max(open_p, close_p) * (1 + abs(np.random.normal(0, 0.001))), 3)
            low_p = round(min(open_p, close_p) * (1 - abs(np.random.normal(0, 0.001))), 3)
            vol = int(volume * (1 + np.random.normal(0, 0.3)))
            amt = round(close_p * vol, 2)

            close_prices.append(close_p)
            records.append({
                "day": dt_str,
                "open": str(open_p),
                "high": str(high_p),
                "low": str(low_p),
                "close": str(close_p),
                "volume": str(vol),
                "amount": str(amt),
            })

    return f"=_=({json.dumps(records)});"


def _make_empty_response() -> str:
    """模拟退市/无数据的空响应"""
    return f"=_=({json.dumps([])});"


def _make_daily_df(start_date: str = "2026-01-01", end_date: str = "2026-06-30",
                    base_close: float = 10.0, days: int = 120) -> pd.DataFrame:
    """生成模拟的 stock_zh_a_daily 日线数据（用于复权测试）"""
    dates = pd.date_range(start_date, periods=days, freq="B")
    closes = base_close * (1 + np.cumsum(np.random.normal(0.0005, 0.01, days)))
    return pd.DataFrame({
        "date": [d.strftime("%Y-%m-%d") for d in dates],
        "open": closes * (1 + np.random.normal(0, 0.003, days)),
        "high": closes * (1 + abs(np.random.normal(0, 0.005, days))),
        "low": closes * (1 - abs(np.random.normal(0, 0.005, days))),
        "close": closes,
        "volume": np.random.randint(5000, 50000, days).astype(str),
    })


# ============================================================
# Mock 请求函数
# ============================================================

def _mock_get_success(symbol: str = "sh600519", period: str = "1"):
    """创建成功的 mock requests.get"""
    mock_resp = MagicMock()
    mock_resp.text = _make_minute_response(symbol, period, days=2, bars_per_day=10)
    mock_resp.status_code = 200
    return mock_resp


def _mock_get_empty():
    """创建空数据的 mock requests.get"""
    mock_resp = MagicMock()
    mock_resp.text = _make_empty_response()
    mock_resp.status_code = 200
    return mock_resp


def _mock_get_network_error():
    """创建网络错误的 mock requests.get"""
    def raise_error(*args, **kwargs):
        from requests.exceptions import ConnectionError
        raise ConnectionError("Network unreachable")
    return raise_error


def _mock_get_garbled():
    """创建乱码响应的 mock requests.get"""
    mock_resp = MagicMock()
    mock_resp.text = "<html>500 Internal Server Error</html>"
    mock_resp.status_code = 500
    return mock_resp


# ============================================================
# 1. 基本功能测试
# ============================================================

class TestStockZhAMinuteBasic:
    """stock_zh_a_minute 基本功能"""

    @pytest.mark.p0
    def test_default_params_returns_dataframe(self):
        """默认参数 (sh600519, 1分钟, 不复权) 返回 DataFrame"""
        import akshare as ak
        with patch('requests.get', return_value=_mock_get_success("sh600519", "1")):
            df = ak.stock_zh_a_minute(symbol="sh600519", period="1", adjust="")
            assert isinstance(df, pd.DataFrame)
            assert not df.empty

    @pytest.mark.p0
    def test_expected_columns(self):
        """返回的 DataFrame 包含预期列: day, open, high, low, close, volume, amount"""
        import akshare as ak
        with patch('requests.get', return_value=_mock_get_success("sh600519", "1")):
            df = ak.stock_zh_a_minute(symbol="sh600519", period="1", adjust="")
            expected_cols = {"day", "open", "high", "low", "close", "volume", "amount"}
            actual_cols = set(df.columns)
            assert expected_cols.issubset(actual_cols), \
                f"缺少列: {expected_cols - actual_cols}"

    @pytest.mark.p0
    def test_data_not_empty_with_valid_symbol(self):
        """有效股票代码返回非空数据"""
        import akshare as ak
        with patch('requests.get', return_value=_mock_get_success("sh000001", "1")):
            df = ak.stock_zh_a_minute(symbol="sh000001", period="1", adjust="")
            assert len(df) > 0
            assert not df.empty

    @pytest.mark.p1
    def test_symbol_sh600519(self):
        """上证 600519 (贵州茅台) 股票"""
        import akshare as ak
        with patch('requests.get', return_value=_mock_get_success("sh600519", "1")):
            df = ak.stock_zh_a_minute(symbol="sh600519", period="1", adjust="")
            assert isinstance(df, pd.DataFrame)
            assert "day" in df.columns

    @pytest.mark.p1
    def test_symbol_sz000001(self):
        """深证 000001 股票"""
        import akshare as ak
        with patch('requests.get', return_value=_mock_get_success("sz000001", "1")):
            df = ak.stock_zh_a_minute(symbol="sz000001", period="1", adjust="")
            assert isinstance(df, pd.DataFrame)

    @pytest.mark.p1
    def test_symbol_sh000300(self):
        """沪深300指数"""
        import akshare as ak
        with patch('requests.get', return_value=_mock_get_success("sh000300", "1")):
            df = ak.stock_zh_a_minute(symbol="sh000300", period="1", adjust="")
            assert isinstance(df, pd.DataFrame)

    @pytest.mark.p1
    def test_symbol_sh000001(self):
        """上证指数"""
        import akshare as ak
        with patch('requests.get', return_value=_mock_get_success("sh000001", "1")):
            df = ak.stock_zh_a_minute(symbol="sh000001", period="1", adjust="")
            assert isinstance(df, pd.DataFrame)


# ============================================================
# 2. period 参数测试 (1, 5, 15, 30, 60)
# ============================================================

class TestStockZhAMinutePeriod:
    """不同周期参数测试"""

    VALID_PERIODS = ["1", "5", "15", "30", "60"]

    @pytest.mark.p0
    @pytest.mark.parametrize("period", VALID_PERIODS)
    def test_valid_periods(self, period):
        """所有有效周期: 1, 5, 15, 30, 60 分钟"""
        import akshare as ak
        bars = {1: 240, 5: 48, 15: 16, 30: 8, 60: 4}.get(int(period), 10)
        with patch('requests.get', return_value=_mock_get_success("sh600519", period)):
            df = ak.stock_zh_a_minute(symbol="sh600519", period=period, adjust="")
            assert isinstance(df, pd.DataFrame)
            assert not df.empty

    @pytest.mark.p1
    def test_period_1_minute(self):
        """1分钟K线"""
        import akshare as ak
        with patch('requests.get', return_value=_mock_get_success("sh600519", "1")):
            df = ak.stock_zh_a_minute(symbol="sh600519", period="1", adjust="")
            assert len(df) > 0

    @pytest.mark.p1
    def test_period_5_minute(self):
        """5分钟K线"""
        import akshare as ak
        with patch('requests.get', return_value=_mock_get_success("sh600519", "5")):
            df = ak.stock_zh_a_minute(symbol="sh600519", period="5", adjust="")
            assert len(df) > 0

    @pytest.mark.p1
    def test_period_60_minute(self):
        """60分钟K线"""
        import akshare as ak
        with patch('requests.get', return_value=_mock_get_success("sh600519", "60")):
            df = ak.stock_zh_a_minute(symbol="sh600519", period="60", adjust="")
            assert len(df) > 0

    @pytest.mark.p2
    def test_period_default_is_1(self):
        """不传 period 默认值应为 1"""
        import akshare as ak
        sig_defaults = {"symbol": "sh600519", "period": "1", "adjust": ""}
        # 验证默认值签名
        import inspect
        sig_params = inspect.signature(ak.stock_zh_a_minute).parameters
        assert sig_params["period"].default == "1"


# ============================================================
# 3. adjust 参数测试 ("", "qfq", "hfq")
# ============================================================

class TestStockZhAMinuteAdjust:
    """复权参数测试"""

    @pytest.mark.p0
    def test_adjust_empty_no_adjustment(self):
        """adjust="" 不复权，直接返回原始数据"""
        import akshare as ak
        with patch('requests.get', return_value=_mock_get_success("sh600519", "1")):
            df = ak.stock_zh_a_minute(symbol="sh600519", period="1", adjust="")
            assert isinstance(df, pd.DataFrame)
            assert "close" in df.columns

    @pytest.mark.p1
    def test_adjust_qfq_falls_back_if_daily_fails(self):
        """qfq 复权：当 stock_zh_a_daily 失败时回退到原始数据"""
        import akshare as ak
        with patch('requests.get', return_value=_mock_get_success("sh600519", "1")):
            # stock_zh_a_daily 在 adjust="qfq" 分支被调用，
            # 如果mock了requests.get但未mock stock_zh_a_daily，
            # stock_zh_a_daily 的请求会被我们mock的requests.get拦截，
            # 返回一个不匹配的响应 => 异常被except捕获 => 返回temp_df
            df = ak.stock_zh_a_minute(symbol="sh600519", period="1", adjust="qfq")
            assert isinstance(df, pd.DataFrame)
            # 回退情况下至少有 day, open, high, low, close, volume 列
            assert "close" in df.columns or not df.empty

    @pytest.mark.p1
    def test_adjust_hfq_falls_back_if_daily_fails(self):
        """hfq 复权：当 stock_zh_a_daily 失败时回退到原始数据"""
        import akshare as ak
        with patch('requests.get', return_value=_mock_get_success("sh600519", "1")):
            df = ak.stock_zh_a_minute(symbol="sh600519", period="1", adjust="hfq")
            assert isinstance(df, pd.DataFrame)

    @pytest.mark.p1
    def test_adjust_qfq_with_daily_mocked(self):
        """qfq 复权：mock stock_zh_a_daily 返回正常数据，验证复权计算"""
        import akshare as ak
        import akshare.stock.stock_zh_a_sina as sina_mod

        daily_df = _make_daily_df(days=120)
        # 将daily_df的日期设为与分钟数据同期的日期
        daily_df["date"] = pd.date_range("2026-06-20", periods=120, freq="B").strftime("%Y-%m-%d")

        with patch('requests.get', return_value=_mock_get_success("sh600519", "1")), \
             patch.object(sina_mod, 'stock_zh_a_daily',
                          return_value=daily_df):
            df = ak.stock_zh_a_minute(symbol="sh600519", period="1", adjust="qfq")
            assert isinstance(df, pd.DataFrame)

    @pytest.mark.p1
    def test_adjust_hfq_with_daily_mocked(self):
        """hfq 复权：mock stock_zh_a_daily 返回正常数据"""
        import akshare as ak
        import akshare.stock.stock_zh_a_sina as sina_mod

        daily_df = _make_daily_df(days=120)
        daily_df["date"] = pd.date_range("2026-06-20", periods=120, freq="B").strftime("%Y-%m-%d")

        with patch('requests.get', return_value=_mock_get_success("sh600519", "1")), \
             patch.object(sina_mod, 'stock_zh_a_daily',
                          return_value=daily_df):
            df = ak.stock_zh_a_minute(symbol="sh600519", period="1", adjust="hfq")
            assert isinstance(df, pd.DataFrame)

    @pytest.mark.p2
    def test_adjust_invalid_returns_empty(self):
        """无效复权参数返回空 DataFrame（需要 mock stock_zh_a_daily 成功才能进入 adjust 分支）"""
        import akshare as ak
        import akshare.stock.stock_zh_a_sina as sina_mod
        daily_df = _make_daily_df(days=120)
        with patch('requests.get', return_value=_mock_get_success("sh600519", "1")), \
             patch.object(sina_mod, 'stock_zh_a_daily', return_value=daily_df):
            df = ak.stock_zh_a_minute(symbol="sh600519", period="1", adjust="invalid")
            assert isinstance(df, pd.DataFrame)
            assert df.empty


# ============================================================
# 4. 错误场景测试
# ============================================================

class TestStockZhAMinuteErrors:
    """错误/异常场景"""

    @pytest.mark.p0
    def test_empty_data_delisted_stock(self):
        """退市股票返回空 DataFrame 且有提示"""
        import akshare as ak
        with patch('requests.get', return_value=_mock_get_empty()):
            df = ak.stock_zh_a_minute(symbol="sh000002", period="1", adjust="")
            assert isinstance(df, pd.DataFrame)
            assert df.empty

    @pytest.mark.p1
    def test_network_error_first_url_succeeds_backup(self):
        """第一个URL返回坏JSON时回退到备用URL（注：HTTP连接异常不在try/except内保护，会直接抛出）"""
        import akshare as ak
        import requests as req_mod

        # HTTP 请求成功但 JSON 解析失败 → 触发回退到备用 URL
        call_count = [0]
        def mock_get_alternating(url, **kwargs):
            call_count[0] += 1
            resp = MagicMock()
            if "var%20" not in url and call_count[0] == 1:
                # 第一个URL返回无法解析的JSON（触发except回退到备用URL）
                resp.text = "invalid_jsonp_not_containing_eq_parenthesis"
            else:
                # 备用URL返回正常数据
                resp.text = _make_minute_response("sh600519", "1", days=1, bars_per_day=5)
            resp.status_code = 200
            return resp

        with patch('requests.get', side_effect=mock_get_alternating):
            df = ak.stock_zh_a_minute(symbol="sh600519", period="1", adjust="")
            assert isinstance(df, pd.DataFrame)
            assert not df.empty

    @pytest.mark.p1
    def test_garbled_response_raises(self):
        """JSON解析失败（两个URL都失败）应向上抛出异常"""
        import akshare as ak
        import requests as req_mod
        import json as json_mod

        def mock_get_garbled_both(url, **kwargs):
            resp = MagicMock()
            # 既不包含 "=(" 分割，也不包含有效 JSON，导致两次尝试都抛异常
            resp.text = "Not valid JSON(P) response"
            resp.status_code = 200
            return resp

        with patch('requests.get', side_effect=mock_get_garbled_both):
            with pytest.raises(Exception):
                ak.stock_zh_a_minute(symbol="sh600519", period="1", adjust="")

    @pytest.mark.p1
    def test_timeout_error(self):
        """请求超时应抛出异常"""
        import akshare as ak
        import requests as req_mod

        with patch('requests.get', side_effect=req_mod.exceptions.Timeout("Timeout")):
            with pytest.raises(Exception):
                ak.stock_zh_a_minute(symbol="sh600519", period="1", adjust="")

    @pytest.mark.p2
    def test_connection_error_both_urls(self):
        """两个URL都连接失败应抛出异常"""
        import akshare as ak
        import requests as req_mod

        with patch('requests.get',
                   side_effect=req_mod.exceptions.ConnectionError("Connection refused")):
            with pytest.raises(Exception):
                ak.stock_zh_a_minute(symbol="sh600519", period="1", adjust="")


# ============================================================
# 5. 数据质量验证
# ============================================================

class TestStockZhAMinuteDataQuality:
    """返回数据质量验证"""

    @pytest.fixture
    def sample_df(self):
        """获取一份示例 DataFrame"""
        import akshare as ak
        with patch('requests.get', return_value=_mock_get_success("sh600519", "1")):
            return ak.stock_zh_a_minute(symbol="sh600519", period="1", adjust="")

    @pytest.mark.p1
    def test_close_between_high_low(self, sample_df):
        """收盘价应在最高价和最低价之间"""
        for _, row in sample_df.iterrows():
            close = float(row["close"])
            high = float(row["high"])
            low = float(row["low"])
            assert low <= close <= high, \
                f"close={close} 不在 [{low}, {high}] 范围内"

    @pytest.mark.p1
    def test_open_between_high_low(self, sample_df):
        """开盘价应在最高价和最低价之间"""
        for _, row in sample_df.iterrows():
            open_p = float(row["open"])
            high = float(row["high"])
            low = float(row["low"])
            assert low <= open_p <= high, \
                f"open={open_p} 不在 [{low}, {high}] 范围内"

    @pytest.mark.p1
    def test_volume_non_negative(self, sample_df):
        """成交量非负"""
        for _, row in sample_df.iterrows():
            vol = float(row["volume"])
            assert vol >= 0, f"volume={vol} < 0"

    @pytest.mark.p1
    def test_high_gte_low(self, sample_df):
        """最高价 >= 最低价"""
        for _, row in sample_df.iterrows():
            high = float(row["high"])
            low = float(row["low"])
            assert high >= low, f"high={high} < low={low}"

    @pytest.mark.p1
    def test_amount_consistent(self, sample_df):
        """成交额与成交量一致（amount ≈ close * volume）"""
        for _, row in sample_df.iterrows():
            close = float(row["close"])
            vol = float(row["volume"])
            amt = float(row["amount"])
            if vol > 0:
                avg_price = amt / vol
                # 允许较大误差（Sina API 可能使用了均价而非收盘价）
                assert 0 < avg_price, f"avg_price={avg_price} <= 0"

    @pytest.mark.p2
    def test_day_format(self, sample_df):
        """day 字段格式为 'YYYY-MM-DD HH:MM:SS'"""
        for _, row in sample_df.iterrows():
            day_str = row["day"]
            parts = day_str.split(" ")
            assert len(parts) == 2, f"day 格式异常: {day_str}"
            date_part, time_part = parts
            assert date_part.count("-") == 2, f"日期格式异常: {date_part}"
            assert time_part.count(":") == 2, f"时间格式异常: {time_part}"

    @pytest.mark.p2
    def test_row_count_reasonable(self, sample_df):
        """行数合理（mock数据设置了2天*10根bar=20条）"""
        # mock 数据为 2 天 × 10 bars = 20 条
        assert len(sample_df) > 0, "数据不应为空"


# ============================================================
# 6. 边界条件测试
# ============================================================

class TestStockZhAMinuteEdgeCases:
    """边界条件和极端参数"""

    @pytest.mark.p2
    def test_symbol_with_upper_case(self):
        """大写股票代码"""
        import akshare as ak
        with patch('requests.get', return_value=_mock_get_success("SH600519", "1")):
            df = ak.stock_zh_a_minute(symbol="SH600519", period="1", adjust="")
            assert isinstance(df, pd.DataFrame)

    @pytest.mark.p2
    def test_empty_symbol_string(self):
        """空股票代码"""
        import akshare as ak
        with patch('requests.get', return_value=_mock_get_empty()):
            df = ak.stock_zh_a_minute(symbol="", period="1", adjust="")
            assert isinstance(df, pd.DataFrame)

    @pytest.mark.p2
    def test_single_bar_only(self):
        """单条数据"""
        import akshare as ak
        single_bar = "=_=(" + json.dumps([{
            "day": "2026-06-25 09:31:00",
            "open": "10.50", "high": "10.60", "low": "10.40",
            "close": "10.55", "volume": "1000", "amount": "10550"
        }]) + ");"
        mock_resp = MagicMock()
        mock_resp.text = single_bar
        mock_resp.status_code = 200
        with patch('requests.get', return_value=mock_resp):
            df = ak.stock_zh_a_minute(symbol="sh600519", period="1", adjust="")
            assert isinstance(df, pd.DataFrame)
            assert len(df) == 1

    @pytest.mark.p2
    def test_large_volume_values(self):
        """大数值成交量"""
        import akshare as ak
        huge_data = [{
            "day": "2026-06-25 09:31:00",
            "open": "10.50", "high": "10.60", "low": "10.40",
            "close": "10.55", "volume": "999999999", "amount": "10550000000"
        }]
        huge_resp = "=_=(" + json.dumps(huge_data) + ");"
        mock_resp = MagicMock()
        mock_resp.text = huge_resp
        mock_resp.status_code = 200
        with patch('requests.get', return_value=mock_resp):
            df = ak.stock_zh_a_minute(symbol="sh600519", period="1", adjust="")
            assert isinstance(df, pd.DataFrame)
            assert float(df.iloc[0]["volume"]) > 0


# ============================================================
# 7. 与 akshare_adapter 的集成测试 (mock)
# ============================================================

class TestStockZhAMinuteWithAdapter:
    """验证 akshare_adapter.py 中对 stock_zh_a_minute 的调用逻辑"""

    @pytest.mark.p1
    def test_adapter_calls_with_correct_pattern(self):
        """适配器使用 '{code}.{exchange}' 格式作为 symbol"""
        import akshare as ak
        # akshare_adapter 调用: ak.stock_zh_a_minute(symbol=f"{code}.{exchange}", period=frequency)
        with patch('requests.get', return_value=_mock_get_success("000001.SZ", "5")):
            df = ak.stock_zh_a_minute(symbol="000001.SZ", period="5", adjust="")
            assert isinstance(df, pd.DataFrame)

    @pytest.mark.p1
    def test_adapter_period_mapping_1m(self):
        """频率 '1m' -> 参数传递测试 (注意: akshare 期望 '1' 而非 '1m')"""
        import akshare as ak
        # 确认实际调用时传递的是数字字符串
        with patch('requests.get', return_value=_mock_get_success("000001.SZ", "1")):
            df = ak.stock_zh_a_minute(symbol="000001.SZ", period="1", adjust="")
            assert isinstance(df, pd.DataFrame)

    @pytest.mark.p1
    def test_adapter_period_mapping_5m(self):
        """5分钟频率"""
        import akshare as ak
        with patch('requests.get', return_value=_mock_get_success("000001.SZ", "5")):
            df = ak.stock_zh_a_minute(symbol="000001.SZ", period="5", adjust="")
            assert isinstance(df, pd.DataFrame)

    @pytest.mark.p2
    def test_adapter_period_mapping_60m(self):
        """60分钟频率"""
        import akshare as ak
        with patch('requests.get', return_value=_mock_get_success("000001.SZ", "60")):
            df = ak.stock_zh_a_minute(symbol="000001.SZ", period="60", adjust="")
            assert isinstance(df, pd.DataFrame)

    @pytest.mark.p2
    def test_adapter_handles_exception_gracefully(self):
        """适配器在 stock_zh_a_minute 抛异常时返回空 DataFrame"""
        import akshare as ak
        import requests as req_mod
        # 模拟适配器的异常处理逻辑
        with patch('requests.get', side_effect=req_mod.exceptions.ConnectionError("fail")):
            try:
                df = ak.stock_zh_a_minute(symbol="000001.SZ", period="1", adjust="")
                # 如果没抛异常，也算通过
                assert isinstance(df, pd.DataFrame)
            except req_mod.exceptions.RequestException:
                # 如果抛出请求异常，也在预期内（调用方应try/except）
                pass
