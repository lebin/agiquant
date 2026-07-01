#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/kline_download.py

"""
K线数据下载工具

基于 Java KlineDownloadUtils 翻译，从各交易所官网下载原始K线数据。

交易所日线API：
- DCE(大商所): POST JSON -> http://www.dce.com.cn/dcereport/publicweb/dailystat/dayQuotes
- CZCE(郑商所): GET -> https://www.czce.com.cn/cn/DFSStaticFiles/Future/{year}/{date}/FutureDataDaily.txt
- SHFE(上期所): GET -> https://www.shfe.com.cn/data/tradedata/future/dailydata/kx_{date}.dat
- INE(能源中心): GET -> https://www.ine.cn/data/tradedata/future/dailydata/kx_{date}.dat
- CFFEX(中金所): GET -> http://www.cffex.com.cn/sj/hqsj/rtj/{yearMonth}/{dd}/{date}_1.csv
- GFEX(广期所): POST -> http://www.gfex.com.cn/u/interfacesWebTiDayQuotes/loadList

股票日线数据：
- 历史: Sohu API -> https://q.stock.sohu.com/hisHq?code={prefix}_{code}&start={start}&end={end}&period=d&stat=1
- 当日: 腾讯行情接口（实时）

设计原则：
- 不导入第三方数据源SDK
- 使用 requests 库发起HTTP请求
- 数据下载到 ~/dev/data/original/ 目录（可配置）
- 支持断点续传（已下载的日期跳过）
- 自动记录节假日
"""

import os
import re
import json
import time
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Tuple, Callable

import requests
import pandas as pd

from src.config.settings import settings
from src.core.utils.logger import logger

# ============================================================
# 常量定义
# ============================================================

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/108.0.5359.215 Safari/537.36"
)

SLEEP_TIME = 1.0  # 请求间隔（秒）

# 数据根目录（与Java中对应，使用settings.DATA_ROOT）
ORIGINAL_DATA_ROOT = os.path.join(settings.DATA_ROOT, "original")

# 各交易所数据起始日期
FIRST_DATA_DATES = {
    "dce": "20000605",
    "czce": "20230101",
    "shfe": "20020107",
    "ine": "20180326",
    "cffex": "20100416",
    "gfex": "20221221",
    "sse": "19901219",
    "szse": "19910102",
    "bse": "20111212",
    "idx": "20100101",
}

# 各交易所日线API
EXCHANGE_APIS = {
    "dce": {
        "url": "http://www.dce.com.cn/dcereport/publicweb/dailystat/dayQuotes",
        "method": "POST",
        "content_type": "application/json",
        "body_template": {
            "varietyId": "all",
            "tradeDate": "{date}",
            "tradeType": "1",
            "contractId": "",
            "lang": "zh",
            "optionSeries": "",
            "statisticsType": 0,
        },
        "encoding": "utf-8",
    },
    "czce": {
        "url": "https://www.czce.com.cn/cn/DFSStaticFiles/Future/{year}/{date}/FutureDataDaily.txt",
        "method": "GET",
        "encoding": "utf-8",
    },
    "shfe": {
        "url": "https://www.shfe.com.cn/data/tradedata/future/dailydata/kx_{date}.dat",
        "method": "GET",
        "encoding": "utf-8",
    },
    "ine": {
        "url": "https://www.ine.cn/data/tradedata/future/dailydata/kx_{date}.dat",
        "method": "GET",
        "encoding": "utf-8",
    },
    "cffex": {
        "url": "http://www.cffex.com.cn/sj/hqsj/rtj/{yearMonth}/{dd}/{date}_1.csv",
        "method": "GET",
        "encoding": "gb18030",
    },
    "gfex": {
        "url": "http://www.gfex.com.cn/u/interfacesWebTiDayQuotes/loadList",
        "method": "POST",
        "encoding": "utf-8",
        "params": {"trade_date": "{date}", "trade_type": "0"},
    },
}

# 股票/基金K线API
SOHU_KLINES_API = "https://q.stock.sohu.com/hisHq"

# 节假日文件路径
HOLIDAYS_FILE = os.path.join(settings.DATA_ROOT, "holidays.json")


# ============================================================
# 节假日工具
# ============================================================

class HolidayManager:
    """节假日管理器"""

    def __init__(self):
        self._holidays: Dict[str, set] = {}
        self._load()

    def _load(self):
        path = Path(HOLIDAYS_FILE)
        if path.exists():
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self._holidays = {k: set(v) for k, v in data.items()}
            except Exception as e:
                logger.warning(f"加载节假日文件失败: {e}")
                self._holidays = {}

    def _save(self):
        path = Path(HOLIDAYS_FILE)
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {k: sorted(v) for k, v in self._holidays.items()}
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def is_holiday(self, date: datetime) -> bool:
        """判断是否为节假日"""
        year_str = str(date.year)
        date_str = date.strftime("%Y-%m-%d")
        if year_str in self._holidays:
            return date_str in self._holidays[year_str]
        return False

    def add_holiday(self, date_str: str):
        """添加节假日"""
        dt = datetime.strptime(date_str, "%Y%m%d")
        year_str = str(dt.year)
        date_iso = dt.strftime("%Y-%m-%d")
        if year_str not in self._holidays:
            self._holidays[year_str] = set()
        self._holidays[year_str].add(date_iso)

    def save(self):
        self._save()

    @staticmethod
    def is_weekend(date: datetime) -> bool:
        """判断是否为周末"""
        return date.weekday() >= 5  # 5=周六, 6=周日


# 全局节假日管理器
holiday_manager = HolidayManager()


# ============================================================
# 下载路径工具
# ============================================================

def get_download_base_dir(exchange: str) -> str:
    """获取交易所原始数据下载基础目录"""
    return os.path.join(ORIGINAL_DATA_ROOT, "new", "d", exchange.lower())


def get_download_filepath(exchange: str, date_str: str) -> str:
    """
    获取下载文件路径
    格式: {base_dir}/{year}/{exchange}_d_{date}.txt
    """
    dt = datetime.strptime(date_str, "%Y%m%d")
    year = dt.year
    base_dir = get_download_base_dir(exchange)
    filename = f"{exchange.lower()}_d_{date_str}.txt"
    return os.path.join(base_dir, str(year), filename)


def get_code_data_dir(exchange: str, sub_dir: str) -> str:
    """获取品种数据目录"""
    return os.path.join(settings.DATA_ROOT, "code", "d", exchange.lower(), sub_dir)


def get_code_data_filepath(exchange: str, sub_dir: str, symbol: str) -> str:
    """获取品种CSV文件路径"""
    return os.path.join(get_code_data_dir(exchange, sub_dir), f"{symbol}_d.csv")


def get_last_data_filepath(exchange: str) -> str:
    """获取最后交易日数据文件路径"""
    last_dir = os.path.join(settings.DATA_ROOT, "last")
    return os.path.join(last_dir, f"lk_{exchange.lower()}_d.csv")


# ============================================================
# HTTP下载工具
# ============================================================

def http_get(url: str, encoding: str = "utf-8", timeout: int = 30) -> Optional[str]:
    """HTTP GET请求"""
    try:
        headers = {
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        }
        resp = requests.get(url, headers=headers, timeout=timeout)
        resp.encoding = encoding
        if resp.status_code == 200:
            return resp.text
        else:
            logger.debug(f"HTTP GET {resp.status_code}: {url[:100]}")
            return None
    except Exception as e:
        logger.error(f"HTTP GET error: {e}")
        return None


def http_post_json(url: str, data: dict, extra_headers: dict = None,
                   encoding: str = "utf-8", timeout: int = 30) -> Optional[dict]:
    """HTTP POST JSON请求，返回解析后的JSON"""
    try:
        headers = {
            "User-Agent": USER_AGENT,
            "Content-Type": "application/json",
            "Accept": "application/json, text/plain, */*",
            "Referer": url.split("/u/")[0] if "/u/" in url else url,
        }
        if extra_headers:
            headers.update(extra_headers)

        resp = requests.post(url, json=data, headers=headers, timeout=timeout)
        resp.encoding = encoding
        if resp.status_code == 200:
            try:
                return resp.json()
            except Exception:
                return {"_raw": resp.text}
        else:
            logger.debug(f"HTTP POST {resp.status_code}: {url[:100]}")
            return None
    except Exception as e:
        logger.error(f"HTTP POST error: {e}")
        return None


def http_post_form(url: str, params: dict, encoding: str = "utf-8",
                   timeout: int = 30) -> Optional[dict]:
    """HTTP POST表单请求"""
    try:
        headers = {
            "User-Agent": USER_AGENT,
            "Accept": "application/json, text/plain, */*",
        }
        resp = requests.post(url, data=params, headers=headers, timeout=timeout)
        resp.encoding = encoding
        if resp.status_code == 200:
            try:
                return resp.json()
            except Exception:
                return {"_raw": resp.text}
        else:
            logger.debug(f"HTTP POST form {resp.status_code}: {url[:100]}")
            return None
    except Exception as e:
        logger.error(f"HTTP POST form error: {e}")
        return None


# ============================================================
# K线数据下载
# ============================================================

def _ensure_dir(filepath: str):
    """确保目录存在"""
    Path(filepath).parent.mkdir(parents=True, exist_ok=True)


def download_kline_dce(date_str: str) -> Optional[str]:
    """
    下载大商所(DCE)日线数据（JSON接口）

    Returns:
        下载成功返回文件路径，否则返回None
    """
    api_config = EXCHANGE_APIS["dce"]
    url = api_config["url"]
    body = {k: (date_str if v == "{date}" else v)
            for k, v in api_config["body_template"].items()}

    result = http_post_json(
        url, body,
        extra_headers={
            "clientId": "web",
            "Access-Control-Allow-Origin-Type": "*",
        }
    )

    if not result:
        return None

    # 检查API返回
    if result.get("success") and result.get("code") == 200 and "data" in result:
        rows = result["data"]
        if not rows or len(rows) <= 3:
            holiday_manager.add_holiday(date_str)
            return None

        # 生成txt内容（以DCE旧格式的header开头）
        lines = [
            "商品名称\t合约名称\t开盘价\t\t最高价\t\t最低价\t\t收盘价\t\t前结算价\t结算价\t\t"
            "涨跌\t\t涨跌1\t\t成交量\t\t持仓量\t\t持仓量变化\t成交额"
        ]
        for row in rows:
            variety = (row.get("variety") or "").replace(" ", "")
            if "计" in variety or "均价" in variety:
                continue
            line = "\t".join([
                variety,
                row.get("contractId", ""),
                str(row.get("open", "")),
                str(row.get("high", "")),
                str(row.get("low", "")),
                str(row.get("close", "")),
                str(row.get("lastClear", "")),
                str(row.get("clearPrice", "")),
                str(row.get("diff", "")),
                str(row.get("diff1", "")),
                str(row.get("volumn", "")),
                str(row.get("openInterest", "")),
                str(row.get("diffI", "")),
                str(row.get("turnover", "")),
            ])
            lines.append(line)

        filepath = get_download_filepath("dce", date_str)
        _ensure_dir(filepath)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        return filepath

    return None


def download_kline_czce(date_str: str) -> Optional[str]:
    """
    下载郑商所(CZCE)日线数据
    URL: https://www.czce.com.cn/cn/DFSStaticFiles/Future/{year}/{date}/FutureDataDaily.txt
    """
    dt = datetime.strptime(date_str, "%Y%m%d")
    year = dt.year

    api_config = EXCHANGE_APIS["czce"]
    url = api_config["url"].format(year=year, date=date_str)

    content = http_get(url, encoding=api_config["encoding"])
    if not content or len(content.strip()) < 50:
        return None

    filepath = get_download_filepath("czce", date_str)
    _ensure_dir(filepath)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    return filepath


def download_kline_shfe_or_ine(exchange: str, date_str: str) -> Optional[str]:
    """
    下载上期所(SHFE)或能源中心(INE)日线数据
    SHFE: https://www.shfe.com.cn/data/tradedata/future/dailydata/kx_{date}.dat
    INE: https://www.ine.cn/data/tradedata/future/dailydata/kx_{date}.dat
    """
    api_config = EXCHANGE_APIS[exchange]
    url = api_config["url"].format(date=date_str)

    content = http_get(url, encoding=api_config["encoding"])
    if not content or len(content.strip()) < 50:
        return None

    filepath = get_download_filepath(exchange, date_str)
    _ensure_dir(filepath)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    return filepath


def download_kline_cffex(date_str: str) -> Optional[str]:
    """
    下载中金所(CFFEX)日线数据
    URL: http://www.cffex.com.cn/sj/hqsj/rtj/{yearMonth}/{dd}/{date}_1.csv
    """
    api_config = EXCHANGE_APIS["cffex"]
    year_month = date_str[:6]
    dd = date_str[6:8]
    url = api_config["url"].format(yearMonth=year_month, dd=dd, date=date_str)

    content = http_get(url, encoding=api_config["encoding"])
    if not content or len(content.strip()) < 50:
        return None

    filepath = get_download_filepath("cffex", date_str)
    _ensure_dir(filepath)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    return filepath


def download_kline_gfex(date_str: str) -> Optional[str]:
    """
    下载广期所(GFEX)日线数据
    POST: http://www.gfex.com.cn/u/interfacesWebTiDayQuotes/loadList
    params: trade_date={date}&trade_type=0
    """
    api_config = EXCHANGE_APIS["gfex"]
    url = api_config["url"]
    params = {k: (date_str if v == "{date}" else v)
              for k, v in api_config["params"].items()}

    result = http_post_form(url, params, timeout=10)
    if not result:
        return None

    # GFEX返回的是JSON，转为可读文本保存
    filepath = get_download_filepath("gfex", date_str)
    _ensure_dir(filepath)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    return filepath


# 交易所下载函数映射
_EXCHANGE_DOWNLOADERS: Dict[str, Callable] = {
    "dce": download_kline_dce,
    "czce": download_kline_czce,
    "shfe": lambda d: download_kline_shfe_or_ine("shfe", d),
    "ine": lambda d: download_kline_shfe_or_ine("ine", d),
    "cffex": download_kline_cffex,
    "gfex": download_kline_gfex,
}


def download_kline(exchange: str) -> None:
    """
    下载指定交易所的历史和最新日线数据

    首先读取上次更新的日期，从该日期的下一天开始下载到今日。
    如果从未下载过，从交易所最早数据日期开始。

    Args:
        exchange: 交易所代码 (dce/czce/shfe/ine/cffex/gfex)
    """
    if exchange not in _EXCHANGE_DOWNLOADERS:
        logger.error(f"不支持的交易所: {exchange}")
        return

    last_date = _get_last_update_date(exchange)
    if last_date is None:
        last_date = FIRST_DATA_DATES.get(exchange, "20100101")

    start_date = _get_next_day(last_date)
    end_date = datetime.now()

    _download_kline_range(exchange, start_date, end_date)


def _download_kline_range(exchange: str, start_date: datetime,
                          end_date: datetime) -> None:
    """按日期范围下载K线数据"""
    downloader = _EXCHANGE_DOWNLOADERS[exchange]
    current = start_date
    count = 0
    skip_count = 0
    error_count = 0
    error_dates: List[str] = []

    while current <= end_date:
        date_str = current.strftime("%Y%m%d")

        # 跳过周末
        if holiday_manager.is_weekend(current):
            skip_count += 1
            current += timedelta(days=1)
            continue

        # 跳过已知节假日
        if holiday_manager.is_holiday(current):
            skip_count += 1
            current += timedelta(days=1)
            continue

        # 检查文件是否已存在
        filepath = get_download_filepath(exchange, date_str)
        if os.path.exists(filepath):
            skip_count += 1
            current += timedelta(days=1)
            continue

        # 检查是否已过收盘时间（15:15）
        if current.date() == datetime.now().date():
            close_time = current.replace(hour=15, minute=15, second=0)
            if datetime.now() < close_time:
                logger.info(f"{exchange} 今日未收盘，停止下载")
                break

        try:
            result = downloader(date_str)
            if result:
                count += 1
                logger.info(f"{exchange} 下载成功: {date_str} -> {result}")
            else:
                skip_count += 1
                holiday_manager.add_holiday(date_str)
                logger.debug(f"{exchange} 无数据/节假日: {date_str}")
            time.sleep(SLEEP_TIME)
        except Exception as e:
            error_count += 1
            error_dates.append(date_str)
            logger.error(f"{exchange} 下载失败: {date_str}, error={e}")

        current += timedelta(days=1)

    # 保存节假日
    holiday_manager.save()

    logger.info(f"{exchange} 日线下载完成: 成功={count}, 跳过={skip_count}, "
                f"失败={error_count}, 失败日期={error_dates}")


def download_today_stock_kline(exchange: str) -> None:
    """
    下载当日股票/基金K线数据（通过腾讯行情接口）

    仅支持 sse/szse/bse。
    需要在收盘后调用（15:15之后）。
    """
    if exchange not in ("sse", "szse", "bse"):
        logger.warning(f"不支持 {exchange} 的当日股票K线下载")
        return

    # 检查是否已到收盘时间
    now = datetime.now()
    close_time = now.replace(hour=15, minute=15, second=0)
    if now < close_time:
        logger.info(f"还未到收盘时间 {now}，不允许下载今天K线")
        return

    # 获取最后更新日期
    last_date = _get_last_update_date(exchange)
    if last_date is None:
        return

    next_day = _get_next_day(last_date)
    end_date = now

    if next_day.date() != end_date.date():
        logger.info(f"{exchange} 历史数据尚未完全下载，跳过今日下载")
        return

    date_str = end_date.strftime("%Y%m%d")
    logger.info(f"开始下载 {exchange} 今日 {date_str} 的K线数据")

    # 获取股票和基金列表
    codes = _get_stock_fund_codes(exchange)
    if not codes:
        logger.warning(f"{exchange} 无可用股票/基金代码")
        return

    # 批量通过腾讯接口获取当日行情
    klines = _fetch_today_stock_quotations(codes, exchange, end_date)
    if not klines:
        logger.warning(f"{exchange} 今日无数据")
        return

    logger.info(f"准备保存 {exchange} 今日 {date_str} K线数据，数量={len(klines)}")
    _save_stock_klines(klines, exchange, end_date)


def download_today_zs_kline() -> None:
    """
    下载当日指数K线数据（通过搜狐接口）

    需在收盘后调用。
    """
    now = datetime.now()
    close_time = now.replace(hour=15, minute=15, second=0)
    if now < close_time:
        logger.info("还未到收盘时间，不允许下载今天指数K线")
        return

    last_date = _get_last_update_date("idx")
    if last_date is None:
        return

    next_day = _get_next_day(last_date)
    if next_day.date() != now.date():
        logger.info("指数历史数据尚未完全下载")
        return

    date_str = now.strftime("%Y%m%d")
    logger.info(f"开始下载今日 {date_str} 指数K线数据")

    # 获取指数列表
    zs_codes = _get_index_codes()
    if not zs_codes:
        logger.warning("无可用指数代码")
        return

    klines = []
    for code in zs_codes:
        kline = _fetch_today_zs_quotation(code)
        if kline:
            klines.append(kline)

    logger.info(f"指数K线数据数量={len(klines)}")
    _save_stock_klines(klines, "idx", now)


def download_his_stock_kline_list(exchange: str = None) -> None:
    """
    下载股票/基金历史K线数据

    通过搜狐历史K线接口逐只下载。
    如果最近交易日该交易所数据已下载，会跳过处理。

    Args:
        exchange: 可选，指定交易所。None表示下载所有(sse/szse/bse)
    """
    exchanges = [exchange] if exchange else ["sse", "szse", "bse"]
    period = "d"
    end_date = _get_last_trade_day_close_time()

    for ex in exchanges:
        if ex not in ("sse", "szse", "bse"):
            continue

        codes = _get_stock_fund_codes(ex)
        logger.info(f"开始下载 {ex} 历史K线，代码数={len(codes)}")

        for code in codes:
            last_dl_date = _get_last_download_date(ex, period, code)
            if last_dl_date is None:
                last_dl_date = FIRST_DATA_DATES.get(ex, "20100101")

            start_date = _get_next_trade_day(last_dl_date)
            if start_date > end_date:
                continue

            _download_stock_kline_single(ex, code, start_date, end_date)

    logger.info("股票/基金历史K线下载完成")


def download_his_zs_kline_list() -> None:
    """下载历史指数K线数据"""
    zs_codes = _get_index_codes()
    logger.info(f"开始下载指数历史K线，代码数={len(zs_codes)}")

    end_date = _get_last_trade_day_close_time()
    for code in zs_codes:
        last_dl_date = _get_last_download_date("idx", "d", code)
        if last_dl_date is None:
            last_dl_date = FIRST_DATA_DATES.get("idx", "20100101")

        start_date = _get_next_trade_day(last_dl_date)
        if start_date > end_date:
            continue

        _download_stock_kline_single("idx", code, start_date, end_date)

    logger.info("指数历史K线下载完成")


def _download_stock_kline_single(exchange: str, code: str,
                                  start_date: datetime,
                                  end_date: datetime) -> None:
    """
    下载单只股票/基金的历史K线数据（通过搜狐接口）

    URL: https://q.stock.sohu.com/hisHq?code=cn_{code}&start={start}&end={end}&period=d&stat=1
    """
    # 构建搜狐代码前缀
    if exchange == "idx":
        sohu_code = f"zs_{code.replace('zs_', '')}"
    else:
        sohu_code = f"cn_{code}"

    start_str = start_date.strftime("%Y%m%d")
    end_str = end_date.strftime("%Y%m%d")

    url = (f"{SOHU_KLINES_API}?code={sohu_code}"
           f"&start={start_str}&end={end_str}&period=d&stat=1")

    try:
        headers = {"User-Agent": USER_AGENT}
        resp = requests.get(url, headers=headers, timeout=30)

        if resp.status_code != 200:
            return

        # 搜狐返回格式: [{"status": 0, "hq": [[日期,开盘,收盘,...], ...], "code": "cn_000001"}]
        data = resp.json()
        if not isinstance(data, list) or len(data) == 0:
            return

        item = data[0]
        if item.get("status") != 0:
            return

        hq = item.get("hq", [])
        if not hq:
            return

        # 保存到文件
        for row in hq:
            # row格式: ["2026-05-22", "10.70", "10.68", "-0.02", "-0.19%",
            #           "10.65", "10.73", "954133", "102005.71", "0.49%"]
            date_str = row[0].replace("-", "")
            dt = datetime.strptime(date_str, "%Y%m%d")
            year = dt.year

            filepath = get_download_filepath(exchange, date_str)
            _ensure_dir(filepath)

            # 追加到已有文件或创建新文件
            mode = "a" if os.path.exists(filepath) else "w"
            with open(filepath, mode, encoding="utf-8") as f:
                if mode == "w":
                    f.write("日期,代码,类型,交易所,前收,开盘,最高,最低,收盘,平均,换手率,成交量,成交金额\n")
                f.write(f"{date_str},{code},s,{exchange},{row[1]},{row[2]},"
                        f"{row[5]},{row[4]},{row[1]},{row[1]},"
                        f"{row[9] if len(row) > 9 else '0'},{row[6]},{row[7]}\n")

        # 更新最后下载日期
        _update_last_download_date(exchange, "d", code, end_date)

    except Exception as e:
        logger.error(f"下载 {code} K线失败: {e}")


# ============================================================
# 辅助函数
# ============================================================

_last_update_date_cache: Dict[str, str] = {}
_last_download_date_cache: Dict[Tuple[str, str, str], str] = {}


def _get_last_download_klines_file() -> str:
    """品种级别最后下载日期记录文件"""
    return os.path.join(settings.DATA_ROOT, "last", "last_download_klines.json")


def _load_last_download_dates() -> Dict[str, str]:
    """加载 last_download_klines.json 全部数据"""
    filepath = _get_last_download_klines_file()
    if os.path.exists(filepath):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def _save_last_download_dates(data: Dict[str, str]) -> None:
    """持久化写入 last_download_klines.json"""
    filepath = _get_last_download_klines_file()
    Path(filepath).parent.mkdir(parents=True, exist_ok=True)
    # 按 key 排序后写入，方便 diff
    sorted_data = dict(sorted(data.items()))
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(sorted_data, f, ensure_ascii=False, indent=4)


def _get_last_update_date(exchange: str) -> Optional[str]:
    """
    获取某交易所最后更新的日期

    通过扫描已下载文件目录获取最新日期。
    """
    base_dir = get_download_base_dir(exchange)
    if not os.path.exists(base_dir):
        return None

    latest_date = None
    for root, dirs, files in os.walk(base_dir):
        for f in sorted(files, reverse=True):
            if f.endswith(".txt"):
                # 解析文件名中的日期: {exchange}_d_{date}.txt
                try:
                    parts = f.replace(".txt", "").split("_")
                    if len(parts) >= 3:
                        date_str = parts[-1]
                        if len(date_str) == 8 and date_str.isdigit():
                            if latest_date is None or date_str > latest_date:
                                latest_date = date_str
                except Exception:
                    pass
        # 不 break，遍历所有年份子目录以获取最新日期

    return latest_date


def _get_last_download_date(exchange: str, period: str, code: str) -> Optional[str]:
    """
    获取某只股票/基金/指数最后下载K线的日期

    优先从 last_download_klines.json 读取。
    键格式: {exchange}_{period}_{code}，值格式: "YYYY-MM-DD HH:MM:SS"
    返回日期字符串 "YYYYMMDD" 或 None。
    """
    cache_key = (exchange, period, code)
    if cache_key in _last_download_date_cache:
        return _last_download_date_cache[cache_key]

    # 1. 从 last_download_klines.json 读取
    key = f"{exchange}_{period}_{code}"
    all_dates = _load_last_download_dates()
    val = all_dates.get(key)
    if val:
        date_str = val[:10].replace("-", "")
        _last_download_date_cache[cache_key] = date_str
        return date_str

    # 2. fallback: 从CSV文件读取最后一条记录的日期
    sub_dir = _get_sub_dir(code, exchange)
    filepath = get_code_data_filepath(exchange, sub_dir, code)
    if os.path.exists(filepath):
        try:
            df = pd.read_csv(filepath, encoding="utf-8")
            if not df.empty and "日期" in df.columns:
                dates = sorted(df["日期"].astype(str).unique())
                if dates:
                    return dates[-1]
        except Exception:
            pass

    return None


def _update_last_download_date(exchange: str, period: str, code: str,
                                date: datetime) -> None:
    """
    更新最后下载日期

    同时更新内存缓存和持久化文件 last_download_klines.json。
    键格式: {exchange}_{period}_{code}，值格式: "YYYY-MM-DD HH:MM:SS"
    """
    cache_key = (exchange, period, code)
    date_str = date.strftime("%Y%m%d")
    _last_download_date_cache[cache_key] = date_str

    # 持久化写入
    formatted = date.strftime("%Y-%m-%d 15:15:00")
    key = f"{exchange}_{period}_{code}"
    all_dates = _load_last_download_dates()
    all_dates[key] = formatted
    _save_last_download_dates(all_dates)


def _get_next_day(date_str: str) -> datetime:
    """获取指定日期的下一天"""
    dt = datetime.strptime(date_str, "%Y%m%d")
    return dt + timedelta(days=1)


def _get_next_trade_day(date_str: str) -> datetime:
    """获取下一个交易日"""
    dt = datetime.strptime(date_str, "%Y%m%d")
    dt += timedelta(days=1)
    while holiday_manager.is_weekend(dt) or holiday_manager.is_holiday(dt):
        dt += timedelta(days=1)
    return dt


def _get_last_trade_day_close_time() -> datetime:
    """获取最近交易日收盘时间"""
    now = datetime.now()
    close_today = now.replace(hour=15, minute=15, second=0, microsecond=0)
    if now >= close_today:
        # 今天已收盘
        if holiday_manager.is_weekend(now) or holiday_manager.is_holiday(now):
            return _get_last_trade_day_close_time_before(now)
        return close_today
    else:
        return _get_last_trade_day_close_time_before(now)


def _get_last_trade_day_close_time_before(date: datetime) -> datetime:
    """获取指定日期之前的最近交易日收盘时间"""
    dt = date - timedelta(days=1)
    while holiday_manager.is_weekend(dt) or holiday_manager.is_holiday(dt):
        dt -= timedelta(days=1)
    return dt.replace(hour=15, minute=15, second=0, microsecond=0)


def _get_sub_dir(code: str, exchange: str) -> str:
    """获取sub_dir"""
    if exchange == "idx":
        return code[:4]
    elif exchange in ("sse", "szse", "bse"):
        return code[:3]
    else:
        # 期货：取品种代码（去掉数字部分）
        product = re.sub(r"\d+", "", code)
        return product.lower()


def _get_stock_fund_codes(exchange: str) -> List[str]:
    """获取指定交易所的股票和基金代码列表"""
    codes = []
    stock_file = os.path.join(settings.DATA_ROOT, "base", "stock_codes.csv")
    fund_file = os.path.join(settings.DATA_ROOT, "base", "fund_codes.csv")

    exchange_map = {"sse": "sse", "szse": "szse", "bse": "bse"}

    for filepath in [stock_file, fund_file]:
        if os.path.exists(filepath):
            try:
                df = pd.read_csv(filepath, encoding="utf-8")
                if "交易所代码" in df.columns and "证券代码" in df.columns:
                    target_ex = exchange_map.get(exchange, exchange)
                    filtered = df[df["交易所代码"].str.lower() == target_ex]
                    if "交易状态" in df.columns:
                        filtered = filtered[filtered["交易状态"] == "E"]
                    codes.extend(filtered["证券代码"].astype(str).tolist())
            except Exception as e:
                logger.warning(f"加载 {filepath} 失败: {e}")

    return codes


def _get_index_codes() -> List[str]:
    """获取指数代码列表"""
    zs_file = os.path.join(settings.DATA_ROOT, "base", "zscodes.csv")
    if os.path.exists(zs_file):
        try:
            df = pd.read_csv(zs_file, encoding="utf-8")
            if "股指代码" in df.columns:
                return df["股指代码"].astype(str).tolist()
        except Exception as e:
            logger.warning(f"加载 {zs_file} 失败: {e}")
    return []


def _fetch_today_stock_quotations(codes: List[str], exchange: str,
                                   trade_date: datetime) -> List[dict]:
    """
    通过腾讯行情接口获取当日股票行情
    将行情转为K线格式
    """
    klines = []
    batch_size = 30

    for i in range(0, len(codes), batch_size):
        batch = codes[i:i + batch_size]
        try:
            # 腾讯行情接口
            codes_str = ",".join([f"sh{c}" if exchange == "sse"
                                  else f"sz{c}" if exchange == "szse"
                                  else f"bj{c}"
                                  for c in batch])
            url = f"http://qt.gtimg.cn/q={codes_str}"

            headers = {
                "User-Agent": USER_AGENT,
                "Referer": "https://stock.qq.com/",
            }
            resp = requests.get(url, headers=headers, timeout=10)
            resp.encoding = "gbk"

            if resp.status_code != 200:
                continue

            text = resp.text
            # 解析: v_sh600000="1~平安银行~000001~10.70~..."
            for line in text.strip().split("\n"):
                if "=" not in line or line.startswith("v_sz399"):
                    continue
                try:
                    name_part, data_part = line.split("=", 1)
                    code_part = name_part.split("_")[-1] if "_" in name_part else ""
                    data = data_part.strip('";').split("~")

                    if len(data) < 40:
                        continue

                    sec_code = data[2]  # 代码
                    volume = _parse_float(data[6])  # 成交量
                    if volume <= 0:
                        continue

                    kline = {
                        "日期": trade_date.strftime("%Y%m%d"),
                        "代码": sec_code,
                        "交易所": exchange,
                        "前收": _parse_float(data[4]),
                        "开盘": _parse_float(data[5]),
                        "最高": _parse_float(data[33]),
                        "最低": _parse_float(data[34]),
                        "收盘": _parse_float(data[3]),
                        "成交量": int(volume),
                        "成交金额": _parse_float(data[37]),
                        "换手率": _parse_float(data[38]),
                        "secType": "s",
                        "period": "d",
                    }
                    klines.append(kline)

                except Exception:
                    continue

            time.sleep(0.5)

        except Exception as e:
            logger.error(f"获取行情失败: {e}")

    return klines


def _fetch_today_zs_quotation(code: str) -> Optional[dict]:
    """获取当日指数行情"""
    try:
        zs_code = code.replace("zs_", "")
        url = f"http://hq.sinajs.cn/list=s_sh{zs_code},s_sz{zs_code}"
        headers = {
            "User-Agent": USER_AGENT,
            "Referer": "https://finance.sina.com.cn/",
        }
        resp = requests.get(url, headers=headers, timeout=10)
        resp.encoding = "gbk"

        if resp.status_code != 200:
            return None

        text = resp.text
        for line in text.strip().split("\n"):
            if "=" not in line:
                continue
            _, data_part = line.split("=", 1)
            data = data_part.strip('";').split(",")
            if len(data) < 6:
                continue

            return {
                "日期": datetime.now().strftime("%Y%m%d"),
                "代码": code,
                "交易所": "idx",
                "前收": _parse_float(data[2]) if len(data) > 2 else 0,
                "开盘": _parse_float(data[1]) if len(data) > 1 else 0,
                "最高": _parse_float(data[4]) if len(data) > 4 else 0,
                "最低": _parse_float(data[5]) if len(data) > 5 else 0,
                "收盘": _parse_float(data[3]) if len(data) > 3 else 0,
                "成交量": 0,
                "成交金额": _parse_float(data[9]) if len(data) > 9 else 0,
                "换手率": 0,
                "secType": "i",
                "period": "d",
            }

    except Exception as e:
        logger.error(f"获取指数 {code} 行情失败: {e}")

    return None


def _save_stock_klines(klines: List[dict], exchange: str,
                        trade_date: datetime) -> None:
    """保存股票/指数K线数据到文件"""
    if not klines:
        return

    date_str = trade_date.strftime("%Y%m%d")
    year = trade_date.year
    filepath = get_download_filepath(exchange, date_str)
    _ensure_dir(filepath)

    lines = ["日期,代码,类型,交易所,前收,开盘,最高,最低,收盘,平均,换手率,成交量,成交金额"]
    for k in klines:
        line = (f"{k['日期']},{k['代码']},s,{k['交易所']},"
                f"{k['前收']},{k['开盘']},{k['最高']},{k['最低']},{k['收盘']},"
                f"{(k['开盘'] + k['收盘']) / 2 if k['开盘'] and k['收盘'] else 0},"
                f"{k.get('换手率', 0)},{k['成交量']},{k['成交金额']}")
        lines.append(line)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    logger.info(f"保存 {exchange} K线数据: {filepath}")


def _parse_float(val) -> float:
    """安全解析浮点数"""
    try:
        if val is None or str(val).strip() == "":
            return 0.0
        return float(val)
    except (ValueError, TypeError):
        return 0.0


# ============================================================
# 公开API
# ============================================================

def download_future_klines():
    """下载所有期货交易所日线数据"""
    for exchange in ["dce", "czce", "shfe", "ine", "cffex", "gfex"]:
        logger.info(f"开始下载 {exchange} 日线数据...")
        download_kline(exchange)


def download_today_all_stock_klines():
    """下载今日所有股票交易所K线数据"""
    download_today_stock_kline("bse")
    download_today_stock_kline("szse")
    download_today_stock_kline("sse")


if __name__ == "__main__":
    download_future_klines()
