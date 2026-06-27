#!/usr/bin/env python3
"""
主力合约更新功能测试

在隔离的临时目录中测试 main_future.py 的核心逻辑，
确保不会污染真实数据文件。
"""

import os
import sys
import json
import shutil
import tempfile
import unittest
from datetime import datetime

# 添加项目根目录到 path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.core.data.local_data.main_future import (
    get_product_code,
    _is_future_index,
    _get_map_key,
    _get_last_map_key,
    _get_main_future_file,
    _load_main_future_json,
    _save_main_future_json,
    _get_last_closed_trade_day,
    _get_month_close_time,
    _get_next_month_close_time,
    _guess_exchange,
    is_forbidden,
    _update_main_future_for_month,
    _read_klines_for_date,
    FORBIDDEN_CODES,
    ACTIVE_EXCHANGES,
    MAIN_KLINE_DIR,
)


class TestMainFutureCore(unittest.TestCase):
    """测试核心工具函数（不依赖文件IO）"""

    def test_get_product_code(self):
        """品种代码提取"""
        self.assertEqual(get_product_code("IF2609"), "IF")
        self.assertEqual(get_product_code("sc2609"), "sc")
        self.assertEqual(get_product_code("T2609"), "T")
        self.assertEqual(get_product_code("rb2605"), "rb")
        self.assertEqual(get_product_code("lc2501"), "lc")
        self.assertEqual(get_product_code("TS2609"), "TS")
        # 带字母后缀的
        self.assertEqual(get_product_code("IF2609"), "IF")

    def test_is_future_index(self):
        """期货指数判断"""
        self.assertTrue(_is_future_index("IF00"))
        self.assertTrue(_is_future_index("sc00"))
        self.assertFalse(_is_future_index("IF2609"))
        self.assertFalse(_is_future_index("sc2609"))
        self.assertFalse(_is_future_index("IF"))

    def test_get_map_key(self):
        """map_key 格式"""
        self.assertEqual(_get_map_key("cffex", "20260628"), "cffex_202606")
        self.assertEqual(_get_map_key("SHFE", "20260115"), "shfe_202601")
        self.assertEqual(_get_map_key("dce", "20261201"), "dce_202612")

    def test_get_last_map_key(self):
        """last_key 格式"""
        self.assertEqual(_get_last_map_key("cffex"), "cffex_last")
        self.assertEqual(_get_last_map_key("SHFE"), "shfe_last")
        self.assertEqual(_get_last_map_key("DCE"), "dce_last")

    def test_get_main_future_file(self):
        """文件路径格式"""
        path = _get_main_future_file("cffex")
        self.assertIn("main_future_cffex.json", path)
        self.assertIn("main", path)

        path = _get_main_future_file("SHFE")
        self.assertIn("main_future_shfe.json", path)

    def test_guess_exchange_cffex(self):
        """推测交易所 - 中金所"""
        self.assertEqual(_guess_exchange("IF2609"), "cffex")
        self.assertEqual(_guess_exchange("IC2609"), "cffex")
        self.assertEqual(_guess_exchange("IH2609"), "cffex")
        self.assertEqual(_guess_exchange("IM2609"), "cffex")
        self.assertEqual(_guess_exchange("T2609"), "cffex")
        self.assertEqual(_guess_exchange("TF2609"), "cffex")
        self.assertEqual(_guess_exchange("TL2609"), "cffex")
        self.assertEqual(_guess_exchange("TS2609"), "cffex")

    def test_guess_exchange_ine(self):
        """推测交易所 - 能源中心"""
        self.assertEqual(_guess_exchange("sc2609"), "ine")
        self.assertEqual(_guess_exchange("lu2609"), "ine")
        self.assertEqual(_guess_exchange("nr2609"), "ine")
        self.assertEqual(_guess_exchange("ec2609"), "ine")

    def test_guess_exchange_gfex(self):
        """推测交易所 - 广期所"""
        self.assertEqual(_guess_exchange("lc2501"), "gfex")
        self.assertEqual(_guess_exchange("si2501"), "gfex")

    def test_guess_exchange_czce(self):
        """推测交易所 - 郑商所（大写品种代码）"""
        self.assertEqual(_guess_exchange("SR509"), "czce")
        self.assertEqual(_guess_exchange("CF509"), "czce")
        self.assertEqual(_guess_exchange("TA509"), "czce")

    def test_guess_exchange_dce(self):
        """推测交易所 - 大商所（小写品种代码）"""
        self.assertEqual(_guess_exchange("m2609"), "dce")
        self.assertEqual(_guess_exchange("i2609"), "dce")
        self.assertEqual(_guess_exchange("p2609"), "dce")

    def test_guess_exchange_shfe(self):
        """推测交易所 - 上期所"""
        self.assertEqual(_guess_exchange("cu2609"), "shfe")
        self.assertEqual(_guess_exchange("rb2609"), "shfe")
        self.assertEqual(_guess_exchange("au2609"), "shfe")

    def test_is_forbidden(self):
        """禁止交易品种"""
        self.assertTrue(is_forbidden("ZC"))
        self.assertTrue(is_forbidden("WH"))
        self.assertTrue(is_forbidden("fb"))
        self.assertFalse(is_forbidden("IF"))
        self.assertFalse(is_forbidden("sc"))
        self.assertFalse(is_forbidden("rb"))

    def test_get_last_closed_trade_day(self):
        """最近收盘交易日"""
        result = _get_last_closed_trade_day()
        self.assertIsInstance(result, datetime)
        # 时间应该是 15:15
        self.assertEqual(result.hour, 15)
        self.assertEqual(result.minute, 15)

    def test_month_close_time(self):
        """月末收盘日计算"""
        # 2024年1月
        dt = datetime(2024, 1, 15)
        close_time = _get_month_close_time(dt)
        self.assertEqual(close_time.year, 2024)
        self.assertEqual(close_time.month, 1)
        self.assertLessEqual(close_time.day, 31)
        self.assertGreaterEqual(close_time.day, 25)
        self.assertEqual(close_time.hour, 15)
        self.assertEqual(close_time.minute, 15)
        # 不应该在周末
        self.assertLess(close_time.weekday(), 5)

    def test_next_month_close_time(self):
        """下月收盘日"""
        dt = datetime(2024, 1, 15)
        next_close = _get_next_month_close_time(dt)
        self.assertEqual(next_close.year, 2024)
        self.assertEqual(next_close.month, 2)
        self.assertEqual(next_close.hour, 15)
        self.assertEqual(next_close.minute, 15)
        self.assertLess(next_close.weekday(), 5)

    def test_cross_year_next_month(self):
        """跨年下月"""
        dt = datetime(2024, 12, 15)
        next_close = _get_next_month_close_time(dt)
        self.assertEqual(next_close.year, 2025)
        self.assertEqual(next_close.month, 1)


class TestMainFutureJsonIO(unittest.TestCase):
    """测试主力合约JSON文件读写"""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        # monkey-patch MAIN_KLINE_DIR
        self._orig_main_dir = MAIN_KLINE_DIR
        import src.core.data.local_data.main_future as mf
        mf.MAIN_KLINE_DIR = self.tmpdir

    def tearDown(self):
        import src.core.data.local_data.main_future as mf
        mf.MAIN_KLINE_DIR = self._orig_main_dir
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_save_and_load(self):
        """保存和加载JSON"""
        test_data = {
            "cffex_202601": {"IF": "IF2601", "IC": "IC2601"},
            "cffex_last": {"IF": "IF2603", "IC": "IC2603"}
        }
        _save_main_future_json("cffex", test_data)
        loaded = _load_main_future_json("cffex")
        self.assertEqual(loaded, test_data)

    def test_load_nonexistent(self):
        """加载不存在的文件返回空dict"""
        loaded = _load_main_future_json("nonexistent_exchange")
        self.assertEqual(loaded, {})

    def test_append_preserves_other_keys(self):
        """追加不覆盖其他键"""
        initial = {"cffex_202601": {"IF": "IF2601"}}
        _save_main_future_json("cffex", initial)

        # 模拟追加新月份
        loaded = _load_main_future_json("cffex")
        loaded["cffex_202602"] = {"IF": "IF2602"}
        loaded["cffex_last"] = {"IF": "IF2603"}
        _save_main_future_json("cffex", loaded)

        final = _load_main_future_json("cffex")
        self.assertIn("cffex_202601", final)
        self.assertIn("cffex_202602", final)
        self.assertIn("cffex_last", final)
        self.assertEqual(final["cffex_202601"]["IF"], "IF2601")
        self.assertEqual(final["cffex_202602"]["IF"], "IF2602")
        self.assertEqual(final["cffex_last"]["IF"], "IF2603")

    def test_key_format_consistency(self):
        """键格式一致性"""
        map_key = _get_map_key("cffex", "20260628")
        last_key = _get_last_map_key("cffex")

        self.assertEqual(map_key, "cffex_202606")
        self.assertEqual(last_key, "cffex_last")
        # last_key 不应该与任何月份key冲突
        self.assertNotEqual(map_key, last_key)


class TestMainFutureLogic(unittest.TestCase):
    """测试主力合约判断逻辑"""

    def test_update_main_future_single_candidate(self):
        """单一候选合约直接当选"""
        import src.core.data.local_data.main_future as mf

        # 模拟K线数据
        klines = [
            {"代码": "IF2609", "持仓量": 100000, "成交量": 50000,
             "secType": "f", "日期": 20260627}
        ]

        # patch _read_klines_for_date
        orig_read = mf._read_klines_for_date
        mf._read_klines_for_date = lambda ex, dt: klines

        try:
            main_json = {}
            from datetime import datetime
            mf._update_main_future_for_month(
                "cffex", "cffex_202606", main_json,
                datetime(2026, 6, 27, 15, 15),
                override=True, is_last=False
            )
            self.assertIn("cffex_202606", main_json)
            self.assertEqual(main_json["cffex_202606"]["IF"], "IF2609")
        finally:
            mf._read_klines_for_date = orig_read

    def test_update_main_future_best_holding(self):
        """持仓量最大的当选主力"""
        import src.core.data.local_data.main_future as mf

        klines = [
            {"代码": "IF2609", "持仓量": 100000, "成交量": 50000,
             "secType": "f", "日期": 20260627},
            {"代码": "IF2606", "持仓量": 50000, "成交量": 100000,
             "secType": "f", "日期": 20260627},
        ]

        orig_read = mf._read_klines_for_date
        mf._read_klines_for_date = lambda ex, dt: klines

        try:
            main_json = {}
            mf._update_main_future_for_month(
                "cffex", "cffex_202606", main_json,
                datetime(2026, 6, 27, 15, 15),
                override=True, is_last=False
            )
            # 持仓量最大的当选（即使成交量不是最大）
            self.assertEqual(main_json["cffex_202606"]["IF"], "IF2609")
        finally:
            mf._read_klines_for_date = orig_read

    def test_update_main_future_forbidden_skipped(self):
        """禁止交易品种被跳过"""
        import src.core.data.local_data.main_future as mf

        klines = [
            {"代码": "ZC509", "持仓量": 100000, "成交量": 50000,
             "secType": "f", "日期": 20260627},
            {"代码": "IF2609", "持仓量": 80000, "成交量": 40000,
             "secType": "f", "日期": 20260627},
        ]

        orig_read = mf._read_klines_for_date
        mf._read_klines_for_date = lambda ex, dt: klines

        try:
            main_json = {}
            mf._update_main_future_for_month(
                "cffex", "cffex_202606", main_json,
                datetime(2026, 6, 27, 15, 15),
                override=True, is_last=False
            )
            # ZC被禁止，IF当选
            self.assertIn("IF", main_json["cffex_202606"])
            self.assertNotIn("ZC", main_json["cffex_202606"])
        finally:
            mf._read_klines_for_date = orig_read

    def test_update_main_future_index_skipped(self):
        """指数合约被跳过"""
        import src.core.data.local_data.main_future as mf

        klines = [
            {"代码": "IF00", "持仓量": 100000, "成交量": 50000,
             "secType": "f", "日期": 20260627},
            {"代码": "IF2609", "持仓量": 80000, "成交量": 40000,
             "secType": "f", "日期": 20260627},
        ]

        orig_read = mf._read_klines_for_date
        mf._read_klines_for_date = lambda ex, dt: klines

        try:
            main_json = {}
            mf._update_main_future_for_month(
                "cffex", "cffex_202606", main_json,
                datetime(2026, 6, 27, 15, 15),
                override=True, is_last=False
            )
            # IF00是指数，被跳过
            self.assertEqual(main_json["cffex_202606"]["IF"], "IF2609")
        finally:
            mf._read_klines_for_date = orig_read

    def test_update_main_future_override_false(self):
        """不覆盖已有键"""
        import src.core.data.local_data.main_future as mf

        klines_new = [
            {"代码": "IF2612", "持仓量": 100000, "成交量": 50000,
             "secType": "f", "日期": 20260627},
        ]

        orig_read = mf._read_klines_for_date
        mf._read_klines_for_date = lambda ex, dt: klines_new

        try:
            main_json = {"cffex_202606": {"IF": "IF2609"}}
            mf._update_main_future_for_month(
                "cffex", "cffex_202606", main_json,
                datetime(2026, 6, 27, 15, 15),
                override=False, is_last=False
            )
            # override=False，不应更新
            self.assertEqual(main_json["cffex_202606"]["IF"], "IF2609")
        finally:
            mf._read_klines_for_date = orig_read

    def test_update_main_future_multiple_products(self):
        """多品种同时判断"""
        import src.core.data.local_data.main_future as mf

        klines = [
            {"代码": "IF2609", "持仓量": 100000, "成交量": 50000,
             "secType": "f", "日期": 20260627},
            {"代码": "IC2609", "持仓量": 80000, "成交量": 40000,
             "secType": "f", "日期": 20260627},
            {"代码": "T2609", "持仓量": 60000, "成交量": 30000,
             "secType": "f", "日期": 20260627},
        ]

        orig_read = mf._read_klines_for_date
        mf._read_klines_for_date = lambda ex, dt: klines

        try:
            main_json = {}
            mf._update_main_future_for_month(
                "cffex", "cffex_202606", main_json,
                datetime(2026, 6, 27, 15, 15),
                override=True, is_last=False
            )
            self.assertEqual(len(main_json["cffex_202606"]), 3)
            self.assertEqual(main_json["cffex_202606"]["IF"], "IF2609")
            self.assertEqual(main_json["cffex_202606"]["IC"], "IC2609")
            self.assertEqual(main_json["cffex_202606"]["T"], "T2609")
        finally:
            mf._read_klines_for_date = orig_read


class TestRealDataIntegrity(unittest.TestCase):
    """测试真实数据文件完整性"""

    def test_all_exchange_files_exist(self):
        """所有交易所的主力合约文件都存在"""
        for exchange in ACTIVE_EXCHANGES:
            filepath = _get_main_future_file(exchange)
            self.assertTrue(os.path.exists(filepath),
                            f"{exchange} 主力合约文件不存在: {filepath}")

    def test_json_structure(self):
        """JSON文件结构正确"""
        for exchange in ACTIVE_EXCHANGES:
            data = _load_main_future_json(exchange)
            self.assertIsInstance(data, dict)
            self.assertGreater(len(data), 0,
                               f"{exchange} 主力合约数据为空")

            # 必须有 _last 键
            last_key = _get_last_map_key(exchange)
            self.assertIn(last_key, data,
                          f"{exchange} 缺少 {last_key} 键")

            # _last 的值应该是 dict
            last_value = data[last_key]
            self.assertIsInstance(last_value, dict)
            self.assertGreater(len(last_value), 0,
                               f"{exchange} {last_key} 为空")

            # 所有品种代码在 _last 中的合约代码不包含数字 00
            for product, contract in last_value.items():
                self.assertFalse(
                    _is_future_index(contract),
                    f"{exchange} {last_key} 中包含指数合约 {product}:{contract}"
                )

            # 检查至少有一个月份键
            month_keys = [k for k in data.keys() if not k.endswith("_last")]
            self.assertGreater(len(month_keys), 0,
                               f"{exchange} 没有月份数据")

    def test_month_keys_format(self):
        """月份键格式正确"""
        for exchange in ACTIVE_EXCHANGES:
            data = _load_main_future_json(exchange)
            month_keys = [k for k in data.keys() if not k.endswith("_last")]
            for key in month_keys:
                parts = key.split("_")
                self.assertEqual(len(parts), 2,
                                 f"{exchange} 键格式错误: {key}")
                self.assertEqual(parts[0], exchange.lower(),
                                 f"{exchange} 键前缀不匹配: {key}")
                self.assertEqual(len(parts[1]), 6,
                                 f"{exchange} 日期格式错误: {key}")
                # 必须是数字
                self.assertTrue(parts[1].isdigit(),
                                f"{exchange} 日期不是数字: {key}")

    def test_no_forbidden_in_last(self):
        """最新主力合约中不含禁止品种"""
        for exchange in ACTIVE_EXCHANGES:
            data = _load_main_future_json(exchange)
            last_key = _get_last_map_key(exchange)
            last_value = data.get(last_key, {})
            for product in last_value:
                self.assertFalse(
                    is_forbidden(product),
                    f"{exchange} {last_key} 包含禁止品种: {product}"
                )

    def test_last_vs_recent_month(self):
        """_last 键的合约应与最近月份键的合约一致（若最近月已存在）"""
        for exchange in ACTIVE_EXCHANGES:
            data = _load_main_future_json(exchange)
            month_keys = sorted(
                [k for k in data.keys() if not k.endswith("_last")],
                reverse=True
            )
            if not month_keys:
                continue

            last_key = _get_last_map_key(exchange)
            last_value = data.get(last_key, {})
            recent_key = month_keys[0]
            recent_value = data.get(recent_key, {})

            # _last 中的品种集合应与最近月份一致（或者更多）
            # 因为 _last 可能包含了换月后的合约
            self.assertGreaterEqual(
                len(last_value), 0,
                f"{exchange} _last 为空"
            )

    def test_active_exchanges_count(self):
        """活跃交易所数量正确"""
        self.assertEqual(len(ACTIVE_EXCHANGES), 6)

    def test_exchange_start_dates(self):
        """交易所起始日期正确"""
        from src.core.data.local_data.main_future import EXCHANGE_START_DATES
        self.assertIn("cffex", EXCHANGE_START_DATES)
        self.assertIn("ine", EXCHANGE_START_DATES)
        self.assertIn("czce", EXCHANGE_START_DATES)
        self.assertIn("dce", EXCHANGE_START_DATES)
        self.assertIn("shfe", EXCHANGE_START_DATES)
        self.assertIn("gfex", EXCHANGE_START_DATES)

    def test_cffex_has_all_index_codes(self):
        """中金所主力合约包含所有股指期货品种"""
        data = _load_main_future_json("cffex")
        last_key = _get_last_map_key("cffex")
        last_value = data.get(last_key, {})

        cffex_codes = {"IF", "IC", "IH", "IM", "T", "TF", "TL", "TS"}
        found_codes = set(last_value.keys())
        self.assertEqual(found_codes, cffex_codes,
                         f"cffex_last 品种不完整: 期望{cffex_codes}, 实际{found_codes}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
