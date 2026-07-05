#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/local_data/kline_download.py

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
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Callable, Tuple

import requests
import pandas as pd

from src.config.settings import settings
from src.core.utils.logger import logger
from src.core.utils.constants import HTTP_USER_AGENT

# 统一日期管理器（复用日期检查、读写逻辑）
from src.core.data.local_data import data_date_mgr

# ============================================================
# 常量定义
# ============================================================

USER_AGENT = HTTP_USER_AGENT

# DCE 专用 User-Agent（Electron 客户端，WAF 会校验）
DCE_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "external_portal/1.3.148 Chrome/108.0.5359.215 "
    "Electron/22.3.27 Safari/537.36"
)

SLEEP_TIME = 0.3  # 请求间隔（秒）
_DATE_MGR_LOCK = threading.Lock()  # 保护 data_date_mgr 写入的线程锁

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
        "url": "https://www.shfe.com.cn/data/tradedata/future/dailydata/kx{date}.dat",
        "method": "GET",
        "encoding": "utf-8",
        "referer": "https://www.shfe.com.cn/",
    },
    "ine": {
        "url": "https://www.ine.cn/data/tradedata/future/dailydata/kx{date}.dat",
        "method": "GET",
        "encoding": "utf-8",
        "referer": "https://www.ine.cn/",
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

# 节假日管理器（统一使用 holiday_util 模块）
from src.core.utils.holiday_util import holiday_manager


# ============================================================
# 下载路径工具
# ============================================================

# get_download_base_dir 统一由 path_utils 提供
from src.core.data.local_data.path_utils import get_download_base_dir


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

def http_get(url: str, encoding: str = "utf-8", timeout=(3, 15),
             referer: str = None) -> Optional[str]:
    """HTTP GET请求（stream=True + content 避免 charset 检测开销）"""
    try:
        headers = {
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,text/csv;q=0.8,*/*;q=0.7",
        }
        if referer:
            headers["Referer"] = referer
        resp = requests.get(url, headers=headers, stream=True, timeout=timeout)
        resp.raise_for_status()
        raw = resp.content
        return raw.decode(encoding, errors="replace")
    except Exception as e:
        logger.error(f"HTTP GET error: {e}")
        return None


def _detect_waf_html(text: str) -> bool:
    """检测响应是否为 WAF 拦截页面（非正常 JSON）"""
    if not text:
        return False
    t = text.strip().lower()
    # WAF 返回 HTML 页面（含 meta challenge / js 挑战）
    return ("<!doctype" in t or "<html" in t) and "<meta" in t


def http_post_json(url: str, data: dict, extra_headers: dict = None,
                   encoding: str = "utf-8", timeout=(3, 15)) -> Optional[dict]:
    """HTTP POST JSON请求，返回解析后的JSON

    回退策略：requests → cloudscraper（WAF 拦截时）
    """
    headers = {
        "User-Agent": USER_AGENT,
        "Content-Type": "application/json",
        "Accept": "application/json, text/plain, */*",
    }
    if extra_headers:
        headers.update(extra_headers)

    try:
        resp = requests.post(url, json=data, headers=headers, stream=True, timeout=timeout)
        resp.raise_for_status()
        try:
            return resp.json()
        except Exception:
            raw = resp.content.decode(encoding, errors="replace")
            return {"_raw": raw}
    except requests.HTTPError as e:
        status_code = e.response.status_code if e.response is not None else 0
        if e.response is not None:
            raw = ""
            try:
                raw = e.response.content.decode(encoding, errors="replace")
            except Exception:
                pass
            if _detect_waf_html(raw):
                logger.warning(
                    f"HTTP POST {status_code} (疑似 WAF 拦截): {url}，尝试 cloudscraper 回退..."
                )
                try:
                    import cloudscraper
                    scraper = cloudscraper.create_scraper()
                    resp2 = scraper.post(url, json=data, headers=headers, timeout=timeout[1])
                    resp2.raise_for_status()
                    try:
                        return resp2.json()
                    except Exception:
                        raw2 = resp2.content.decode(encoding, errors="replace")
                        return {"_raw": raw2}
                except ImportError:
                    logger.debug("cloudscraper 未安装，跳过 WAF 回退")
                except Exception as cs_err:
                    logger.warning(f"cloudscraper 回退也失败: {cs_err}")
        logger.error(f"HTTP POST error: {e}")
        return None
    except Exception as e:
        logger.error(f"HTTP POST error: {e}")
        return None


def http_post_form(url: str, params: dict, encoding: str = "utf-8",
                   timeout=(3, 15)) -> Optional[dict]:
    """HTTP POST表单请求"""
    try:
        headers = {
            "User-Agent": USER_AGENT,
            "Accept": "application/json, text/plain, */*",
        }
        resp = requests.post(url, data=params, headers=headers, stream=True, timeout=timeout)
        resp.raise_for_status()
        try:
            return resp.json()
        except Exception:
            raw = resp.content.decode(encoding, errors="replace")
            return {"_raw": raw}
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

    logger.info(f"DCE 下载URL: {url}, 参数: {body}")

    result = http_post_json(
        url, body,
        extra_headers={
            "User-Agent": DCE_USER_AGENT,
            "clientId": "web",
            "Access-Control-Allow-Origin-Type": "*",
            "Referer": "http://www.dce.com.cn/frontend/dcereport/",
        }
    )

    if not result:
        return None

    # 检查API返回
    if result.get("success") and result.get("code") == 200 and "data" in result:
        rows = result["data"]
        if not rows or len(rows) <= 3:
            # 节假日标记统一由 _download_kline_range 处理（有安全检查）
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

    logger.info(f"CZCE 下载URL: {url}")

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
    SHFE: https://www.shfe.com.cn/data/tradedata/future/dailydata/kx{date}.dat
    INE: https://www.ine.cn/data/tradedata/future/dailydata/kx{date}.dat

    注意：这两个交易所的API可能需要Referer头或其他鉴权。
    如果API持续返回404，说明URL格式可能已变更，需更新API地址。
    """
    api_config = EXCHANGE_APIS[exchange]
    url = api_config["url"].format(date=date_str)

    logger.info(f"{exchange.upper()} 下载URL: {url}")

    try:
        headers = {
            "User-Agent": USER_AGENT,
            "Accept": "application/json, text/plain, */*",
        }
        referer = api_config.get("referer")
        if referer:
            headers["Referer"] = referer

        resp = requests.get(url, headers=headers, stream=True, timeout=(3, 15))
        if resp.status_code == 404:
            logger.warning(
                f"{exchange.upper()} API返回404，数据可能尚未发布或URL已变更: "
                f"{url}"
            )
            return None
        if resp.status_code != 200:
            logger.warning(
                f"{exchange.upper()} HTTP {resp.status_code}: {url}"
            )
            return None

        content = resp.content.decode("utf-8", errors="replace")
        # SHFE/INE 返回的 .dat 文件是 JSON 格式
        if not content or len(content.strip()) < 50:
            return None

        # 验证返回的是有效JSON（而非HTML错误页面）
        content_stripped = content.strip()
        if content_stripped.startswith('<!DOCTYPE') or content_stripped.startswith('<html'):
            logger.warning(f"{exchange.upper()} 返回的是HTML页面而非数据: {date_str}")
            return None

    except requests.exceptions.Timeout:
        logger.warning(f"{exchange.upper()} 请求超时: {date_str}")
        return None
    except Exception as e:
        logger.error(f"{exchange.upper()} 下载异常 {date_str}: {e}")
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

    logger.info(f"CFFEX 下载URL: {url}")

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

    logger.info(f"GFEX 下载URL: {url}, 参数: {params}")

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


def download_kline(exchange: str) -> Tuple[int, int, int, float]:
    """
    下载指定交易所的历史和最新日线数据

    首先读取上次更新的日期，从该日期的下一天开始下载到今日。
    如果从未下载过，从交易所最早数据日期开始。

    Args:
        exchange: 交易所代码 (dce/czce/shfe/ine/cffex/gfex)

    Returns:
        (成功数, 跳过数, 错误数, 耗时秒数)
    """
    if exchange not in _EXCHANGE_DOWNLOADERS:
        logger.error(f"不支持的交易所: {exchange}")
        return 0, 0, 0, 0.0

    # 确保下载基础目录存在（即使无数据也不会在 convert 时报"未找到下载目录"）
    base_dir = get_download_base_dir(exchange)
    os.makedirs(base_dir, exist_ok=True)

    # 优先读取下载日期记录（与 set_exchange_download_date 写入的同一文件），
    # 回退到转换日期记录
    last_date = data_date_mgr.get_exchange_download_date(exchange)
    if last_date is None:
        last_date = data_date_mgr.get_exchange_last_date(exchange)
    if last_date is None:
        last_date = FIRST_DATA_DATES.get(exchange, "20100101")

    start_date = data_date_mgr.get_next_day(last_date)
    now = datetime.now()
    end_date = now

    # 如果当前时间未过收盘时间(15:15)，使用最近已收盘交易日作为下载上限
    close_time = now.replace(hour=15, minute=15, second=0)
    if now < close_time:
        end_date = data_date_mgr.get_last_closed_trade_day(now)

    dl_start = time.time()
    success_count, skip_count, error_count, error_dates = _download_kline_range(
        exchange, start_date, end_date)
    dl_elapsed = time.time() - dl_start

    # 期货数据按交易所整体下载，仅在成功下载数据时记录交易所级别最后下载日期
    # 避免API故障时误标为"已下载"，导致后续无法重试
    with _DATE_MGR_LOCK:
        if success_count > 0:
            data_date_mgr.set_exchange_download_date(exchange, end_date)
        else:
            logger.warning(f"{exchange} 无新数据下载，跳过更新下载日期记录")

    return success_count, skip_count, error_count, dl_elapsed


def _download_kline_range(exchange: str, start_date: datetime,
                          end_date: datetime) -> tuple:
    """按日期范围下载K线数据，返回 (成功数, 跳过数, 失败数, 失败日期列表)"""
    downloader = _EXCHANGE_DOWNLOADERS[exchange]
    current = start_date
    count = 0
    skip_count = 0
    error_count = 0
    error_dates: List[str] = []

    while current <= end_date:
        date_str = current.strftime("%Y%m%d")

        # 跳过非交易日（周末 + 节假日）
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
                logger.info(f"{exchange} 今日未收盘，跳过今日数据")
                current += timedelta(days=1)
                continue

        try:
            result = downloader(date_str)
            if result:
                count += 1
                logger.info(f"{exchange} 下载成功: {date_str} -> {result}")
            else:
                skip_count += 1
                logger.debug(f"{exchange} 无数据: {date_str}")
            time.sleep(SLEEP_TIME)
        except Exception as e:
            error_count += 1
            error_dates.append(date_str)
            logger.error(f"{exchange} 下载失败: {date_str}, error={e}")

        current += timedelta(days=1)

    logger.info(f"{exchange} 日线下载完成: 成功={count}, 跳过={skip_count}, "
                f"失败={error_count}, 失败日期={error_dates}")
    return count, skip_count, error_count, error_dates


def download_today_stock_kline(exchange: str) -> None:
    """
    下载当日股票/基金K线数据（通过腾讯行情接口）

    对标 Java: KlineDownloadUtils.downloadTodayStockKline(Exchange exchange)

    仅支持 sse/szse/bse。需最近交易日已收盘后才能调用。
    逻辑:
      1. endDate = TradeDayUtil.getLastTradeDayCloseTime()
      2. isTradeDayClose = TradeDayUtil.isTradeDayClose(endDate)
      3. 若未收盘 → return
      4. lastUpdateDate = LastKlineUtil.getLastUpdateDate(exchange, p, null)
      5. startDate = TradeDayUtil.getNextTradeDate(lastUpdateDate)
      6. 若 startDate > endDate → 已是最新，return
      7. 若 !isSameDay(startDate, endDate) → 历史未完全下载，return
      8. 逐只通过腾讯接口获取当日行情并保存
    """
    if exchange not in ("sse", "szse", "bse"):
        logger.warning(f"不支持 {exchange} 的当日股票K线下载")
        return

    # 1. endDate = TradeDayUtil.getLastTradeDayCloseTime()
    end_date = data_date_mgr.get_last_trade_day_close_time()

    # 2. isTradeDayClose = TradeDayUtil.isTradeDayClose(endDate)
    if not data_date_mgr.is_trade_day_close(end_date):
        logger.info(
            f"还未到收盘时间[{end_date.strftime('%Y-%m-%d %H:%M:%S')}]，"
            f"不允许通过本接口下载今天的K线数据！"
        )
        return

    # 4. lastUpdateDate = LastKlineUtil.getLastUpdateDate(exchange, p, null)
    last_date = data_date_mgr.get_exchange_last_date(exchange)
    if last_date is None:
        return

    # 5. startDate = TradeDayUtil.getNextTradeDate(lastUpdateDate)
    start_date = data_date_mgr.get_next_trade_day(last_date)

    # 6. 若 startDate > endDate → 已是最新，return
    if start_date > end_date:
        logger.info(
            f"[{exchange}]的K线历史数据已经是最新日期"
            f"[{end_date.strftime('%Y%m%d')}]，无需下载！"
        )
        return

    # 7. 若 !isSameDay(startDate, endDate) → 历史未完全下载，return
    if not data_date_mgr._is_same_day(start_date, end_date):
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

    对标 Java: KlineDownloadUtils.downloadTodayZsCodeKline()

    逻辑与 download_today_stock_kline 一致，使用 Exchange.idx：
      1. endDate = TradeDayUtil.getLastTradeDayCloseTime()
      2. isTradeDayClose = TradeDayUtil.isTradeDayClose(endDate)
      3. 若未收盘 → return
      4. lastUpdateDate = LastKlineUtil.getLastUpdateDate(idx, d, null)
      5. startDate = TradeDayUtil.getNextTradeDate(lastUpdateDate)
      6. 若 startDate > endDate → 已是最新，return
      7. 若 !isSameDay(startDate, endDate) → 历史未完全下载，return
      8. 通过搜狐指数行情接口获取并保存
    """
    # 1. endDate = TradeDayUtil.getLastTradeDayCloseTime()
    end_date = data_date_mgr.get_last_trade_day_close_time()

    # 2. isTradeDayClose = TradeDayUtil.isTradeDayClose(endDate)
    if not data_date_mgr.is_trade_day_close(end_date):
        logger.info(
            f"还未到收盘时间[{end_date.strftime('%Y-%m-%d %H:%M:%S')}]，"
            f"不允许通过本接口下载今天的K线数据！"
        )
        return

    # 4. lastUpdateDate = LastKlineUtil.getLastUpdateDate(idx, d, null)
    last_date = data_date_mgr.get_exchange_last_date("idx")
    if last_date is None:
        return

    # 5. startDate = TradeDayUtil.getNextTradeDate(lastUpdateDate)
    start_date = data_date_mgr.get_next_trade_day(last_date)

    # 6. 若 startDate > endDate → 已是最新，return
    if start_date > end_date:
        logger.info(
            f"[idx]的K线历史数据已经是最新日期"
            f"[{end_date.strftime('%Y%m%d')}]，无需下载！"
        )
        return

    # 7. 若 !isSameDay(startDate, endDate) → 历史未完全下载，return
    if not data_date_mgr._is_same_day(start_date, end_date):
        return

    date_str = end_date.strftime("%Y%m%d")
    logger.info(f"开始下载今日 {date_str} 指数K线数据")

    # 获取指数列表
    zs_codes = _get_index_codes()
    if not zs_codes:
        logger.warning("无可用指数代码")
        return

    klines = []
    for code in zs_codes:
        kline = _fetch_today_zs_quotation(code, end_date)
        if kline:
            klines.append(kline)

    logger.info(f"指数K线数据数量={len(klines)}")
    _save_stock_klines(klines, "idx", end_date)


def download_his_stock_kline_list(exchange: str = None,
                                  asset_type: str = None) -> None:
    """
    下载股票/基金历史K线数据

    通过搜狐历史K线接口逐只下载。
    如果最近交易日该交易所数据已下载，会跳过处理。

    Args:
        exchange: 可选，指定交易所。None表示下载所有(sse/szse/bse)
        asset_type: 可选，品种类型过滤。'stock' 仅股票，'fund' 仅基金，None 全部
    """
    exchanges = [exchange] if exchange else ["sse", "szse", "bse"]
    period = "d"
    end_date = data_date_mgr.get_last_trade_day_close_time()

    for ex in exchanges:
        if ex not in ("sse", "szse", "bse"):
            continue

        codes = _get_stock_fund_codes(ex, asset_type=asset_type)
        logger.info(f"开始下载 {ex} 历史K线，代码数={len(codes)}"
                     + (f" (asset_type={asset_type})" if asset_type else ""))

        for code in codes:
            last_dl_date = data_date_mgr.get_download_date(ex, period, code)
            if last_dl_date is None:
                last_dl_date = FIRST_DATA_DATES.get(ex, "20100101")

            start_date = data_date_mgr.get_next_trade_day(last_dl_date)
            if start_date > end_date:
                continue
            _download_stock_kline_single(ex, code, start_date, end_date)

    logger.info("股票/基金历史K线下载完成")


def download_his_zs_kline_list() -> None:
    """下载历史指数K线数据"""
    zs_codes = _get_index_codes()
    logger.info(f"开始下载指数历史K线，代码数={len(zs_codes)}")

    end_date = data_date_mgr.get_last_trade_day_close_time()
    for code in zs_codes:
        last_dl_date = data_date_mgr.get_download_date("idx", "d", code)
        if last_dl_date is None:
            last_dl_date = FIRST_DATA_DATES.get("idx", "20100101")

        start_date = data_date_mgr.get_next_trade_day(last_dl_date)
        if start_date > end_date:
            continue

        _download_stock_kline_single("idx", code, start_date, end_date)

    logger.info("指数历史K线下载完成")


def _download_stock_kline_single(exchange: str, code: str,
                                  start_date: datetime,
                                  end_date: datetime) -> None:
    """
    下载单只股票/基金/指数的历史K线数据（通过搜狐接口）

    URL: https://q.stock.sohu.com/hisHq?code=cn_{code}&start={start}&end={end}&period=d&stat=1

    搜狐K线API返回格式 (q.stock.sohu.com/hisHq):
      [日期, 开盘, 收盘, 涨跌额, 涨跌幅(%), 最低, 最高, 成交量(手), 成交额(万), 换手率(%)]
      [0]          [1]    [2]    [3]      [4]       [5]    [6]     [7]        [8]         [9]

    CSV输出格式 (日期,代码,类型,交易所,前收,开盘,最高,最低,收盘,平均,换手率,成交量,成交金额):
      - 成交额: row[8] 万元 → 元 (* 10000)
      - 换手率: row[9] 百分比 → 小数 (/ 100)
      - 类型: stock/fund → "s", index → "i"
    """
    is_index = (exchange == "idx")
    sec_type = "i" if is_index else "s"

    logger.info(f"正在下载 {exchange} 历史K线，代码={code}")

    # 构建搜狐代码前缀
    if is_index:
        sohu_code = f"zs_{code.replace('zs_', '')}"
    else:
        sohu_code = f"cn_{code}"

    start_str = start_date.strftime("%Y%m%d")
    end_str = end_date.strftime("%Y%m%d")

    url = (f"{SOHU_KLINES_API}?code={sohu_code}"
           f"&start={start_str}&end={end_str}&period=d&stat=1")

    try:
        headers = {"User-Agent": USER_AGENT}
        resp = requests.get(url, headers=headers, stream=True, timeout=(3, 30))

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
            date_str = row[0].replace("-", "")
            dt = datetime.strptime(date_str, "%Y%m%d")
            year = dt.year

            filepath = get_download_filepath(exchange, date_str)
            _ensure_dir(filepath)

            # 前收盘 = 收盘 - 涨跌额（搜狐无直接前收盘字段）
            open_v = _parse_float(row[1])
            close_v = _parse_float(row[2])
            change_v = _parse_float(row[3])
            pre_close_v = close_v - change_v
            # 修正精度问题导致的负值或异常（新上市首日涨跌额可能为0）
            if pre_close_v <= 0:
                pre_close_v = open_v

            # 最高(row[6])、最低(row[5])
            high_v = _parse_float(row[6])
            low_v = _parse_float(row[5])

            # 成交量(row[7]) 单位: 手（指数同样为手）
            volume_v = int(_parse_float(row[7]))

            # 成交额(row[8]) 单位: 万元 → 转换为元 (* 10000)，转为整数
            amount_v = int(_parse_float(row[8]) * 10000)

            # 换手率(row[9]) 搜狐返回百分比格式(如 "1.94" 表示 1.94%)
            # → 转换为小数 (如 0.0194)
            turnover_rate_raw = _parse_float(row[9]) if len(row) > 9 else 0
            turnover_rate = turnover_rate_raw / 100.0

            # 均价: 股票= VWAP(成交金额/(成交量*100)), 指数= (O+H+L+C)/4
            # round 到 2 位小数避免浮点精度问题（如 4044.0299999999997）
            if is_index:
                avg_v = round((open_v + high_v + low_v + close_v) / 4, 2)
            else:
                avg_v = round(amount_v / (volume_v * 100), 2) if volume_v > 0 and amount_v > 0 else (
                    round((open_v + close_v) / 2, 2))

            # 追加到已有文件或创建新文件
            mode = "a" if os.path.exists(filepath) else "w"
            with open(filepath, mode, encoding="utf-8") as f:
                if mode == "w":
                    f.write("日期,代码,类型,交易所,前收,开盘,最高,最低,收盘,平均,换手率,成交量,成交金额\n")
                f.write(f"{date_str},{code},{sec_type},{exchange},"
                        f"{_fmt_num(pre_close_v)},{_fmt_num(open_v)},{_fmt_num(high_v)},"
                        f"{_fmt_num(low_v)},{_fmt_num(close_v)},{_fmt_num(avg_v)},"
                        f"{_fmt_num(turnover_rate, 4)},{volume_v},{amount_v}\n")

        # 更新最后下载日期
        data_date_mgr.set_download_date(exchange, "d", code, end_date)

    except Exception as e:
        logger.error(f"下载 {code} K线失败: {e}")


# ============================================================
# 辅助函数
# ============================================================


# def _get_last_download_date(exchange: str, period: str, code: str) -> Optional[str]:
#     """
#     获取某只股票/基金/指数最后下载K线的日期

#     优先从 last_download_klines.json 读取，fallback 到 CSV 文件。
#     返回日期字符串 "YYYYMMDD" 或 None。
#     """
#     # 1. 从统一日期管理器读取 (last_download_klines.json)
#     date_str = data_date_mgr.get_download_date(exchange, period, code)
#     if date_str:
#         return date_str

#     # 2. fallback: 从CSV文件读取最后一条记录的日期
#     sub_dir = _get_sub_dir(code, exchange)
#     filepath = get_code_data_filepath(exchange, sub_dir, code)
#     if os.path.exists(filepath):
#         try:
#             df = pd.read_csv(filepath, encoding="utf-8")
#             if not df.empty and "日期" in df.columns:
#                 dates = sorted(df["日期"].astype(str).unique())
#                 if dates:
#                     return dates[-1]
#         except Exception:
#             pass

#     return None


# def _update_last_download_date(exchange: str, period: str, code: str,
#                                 date: datetime) -> None:
#     """更新最后下载日期 (已统一到 data_date_mgr)"""
#     data_date_mgr.set_download_date(exchange, period, code, date)


# def _get_next_day(date_str: str) -> datetime:
#     """获取指定日期的下一天 (已统一到 data_date_mgr)"""
#     return data_date_mgr.get_next_day(date_str)


# def _get_next_trade_day(date_str: str) -> datetime:
#     """获取下一个交易日 (已统一到 data_date_mgr)"""
#     return data_date_mgr.get_next_trade_day(date_str)


# def _get_last_trade_day_close_time() -> datetime:
#     """获取最近交易日收盘时间 (已统一到 data_date_mgr)"""
#     return data_date_mgr.get_last_trade_day_close_time()


# def _get_last_trade_day_close_time_before(date: datetime) -> datetime:
#     """获取指定日期之前的最近交易日收盘时间 (已统一到 data_date_mgr)"""
#     return data_date_mgr.get_last_trade_day_close_time_before(date)


# def _get_sub_dir(code: str, exchange: str) -> str:
#     """获取sub_dir"""
#     if exchange == "idx":
#         return code[:4]
#     elif exchange in ("sse", "szse", "bse"):
#         return code[:3]
#     else:
#         # 期货：取品种代码（去掉数字部分）
#         product = re.sub(r"\d+", "", code)
#         return product.lower()


def _get_stock_fund_codes(exchange: str,
                          asset_type: str = None) -> List[str]:
    """
    获取指定交易所的股票和/或基金代码列表。

    Args:
        exchange: 交易所标识（sse/szse/bse）
        asset_type: 品种类型过滤。'stock' 仅股票，'fund' 仅基金，None 全部

    Returns:
        代码列表
    """
    codes = []
    stock_file = os.path.join(settings.DATA_ROOT, "base", "stock_codes.csv")
    fund_file = os.path.join(settings.DATA_ROOT, "base", "fund_codes.csv")

    exchange_map = {"sse": "sse", "szse": "szse", "bse": "bse"}

    # 根据 asset_type 决定加载哪些 CSV
    files_to_load = []
    if asset_type is None or asset_type == "stock":
        files_to_load.append(stock_file)
    if asset_type is None or asset_type == "fund":
        files_to_load.append(fund_file)

    for filepath in files_to_load:
        if os.path.exists(filepath):
            try:
                df = pd.read_csv(filepath, encoding="utf-8", dtype={"证券代码": str})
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

    使用新版 UTF-8 API (web.sqt.gtimg.cn)，字段索引与 tencent_utils.py 保持一致：
      [3]  最新价           [4]  昨收
      [5]  今开             [33] 最高
      [34] 最低             [36] 成交量(手)
      [38] 换手率(百分比值)   [57] 成交金额(万元)

    CSV 输出单位约定：
      - 换手率: 需要 /100 转为小数（如 0.21% → 0.0021）
      - 成交金额: 需要 *10000 转为元（如 60429 万元 → 604290000 元）
    """
    klines = []
    batch_size = 30

    for i in range(0, len(codes), batch_size):
        batch = codes[i:i + batch_size]
        try:
            # 腾讯行情接口（新版 UTF-8）
            codes_str = ",".join([f"sh{c}" if exchange == "sse"
                                  else f"sz{c}" if exchange == "szse"
                                  else f"bj{c}"
                                  for c in batch])
            url = f"https://web.sqt.gtimg.cn/utf8/q={codes_str}"

            headers = {
                "User-Agent": USER_AGENT,
                "Referer": "https://stock.qq.com/",
            }
            resp = requests.get(url, headers=headers, stream=True, timeout=(3, 10))
            raw_bytes = resp.content
            resp.raise_for_status()
            text = raw_bytes.decode("utf-8", errors="replace")

            # 解析: v_sh600000="1~平安银行~000001~10.70~..."
            for line in text.strip().split("\n"):
                if "=" not in line:
                    continue
                try:
                    name_part, data_part = line.split("=", 1)
                    data = data_part.strip('";').split("~")

                    if len(data) < 58:
                        continue

                    sec_code = data[2]  # 代码
                    volume = _parse_float(data[36])  # 成交量(手)，索引36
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
                        # data[57] 实际返回万元，需 *10000 转为元
                        "成交金额": _parse_float(data[57]) * 10000,
                        # data[38] 返回百分比值(如 0.21 表示 0.21%)，需 /100 转为小数
                        "换手率": _parse_float(data[38]) / 100,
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


def _fetch_today_zs_quotation(code: str, trade_date: datetime) -> Optional[dict]:
    """
    获取当日指数行情（通过新浪行情接口）

    Sina JS API 指数格式（交易时段）与股票格式不同：
      [0]名称 [1]今开 [2]昨收 [3]当前 [4]最高 [5]最低
      [6~N-6] 零值填充（指数无买卖盘）—— 字段数量因上交所/深交所而异
      最后: ...成交量 成交额 [0...] 日期 时间 ...

    上交所(s_sh): 约34字段, 成交量≈data[28], 成交额≈data[29]
    深交所(s_sz): 约38字段, 成交量≈data[30], 成交额≈data[31]

    为避免位置硬编码，从 data[6] 向后扫描前两个非零数值作为成交量/成交额。
    休市日返回精简格式(仅6字段)时同样兼容。

    Args:
        code: 指数代码
        trade_date: 交易日 datetime（日期取自此处，而非 datetime.now()）
    """
    try:
        zs_code = code.replace("zs_", "")
        url = f"http://hq.sinajs.cn/list=s_sh{zs_code},s_sz{zs_code}"
        headers = {
            "User-Agent": USER_AGENT,
            "Referer": "https://finance.sina.com.cn/",
        }
        resp = requests.get(url, headers=headers, stream=True, timeout=(3, 10))
        raw_bytes = resp.content
        resp.raise_for_status()
        text = raw_bytes.decode("gbk", errors="replace")

        for line in text.strip().split("\n"):
            if "=" not in line:
                continue
            _, data_part = line.split("=", 1)
            data = data_part.strip('";').split(",")
            if len(data) < 6:
                continue

            # 提取成交量/成交额: 扫描 data[6:] 找前两个 >0 的数值
            # 指数数据中 [6] 开始多为零值填充，成交量/成交额是首批非零字段
            vol_val = 0
            amt_val = 0
            for j in range(6, len(data)):
                val = _parse_float(data[j])
                if val > 0:
                    if vol_val == 0:
                        vol_val = int(val)
                    elif amt_val == 0:
                        amt_val = int(val)  # 成交额为整数
                        break

            return {
                "日期": trade_date.strftime("%Y%m%d"),
                "代码": code,
                "交易所": "idx",
                "前收": _parse_float(data[2]) if len(data) > 2 else 0,
                "开盘": _parse_float(data[1]) if len(data) > 1 else 0,
                "最高": _parse_float(data[4]) if len(data) > 4 else 0,
                "最低": _parse_float(data[5]) if len(data) > 5 else 0,
                "收盘": _parse_float(data[3]) if len(data) > 3 else 0,
                "成交量": vol_val,
                "成交金额": amt_val,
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
        sec_type = k.get("secType", "s")
        # 计算均价，round 到 2 位小数避免浮点精度问题（如 4044.0299999999997）
        # - 股票/基金: VWAP = 成交金额 / (成交量 * 100)
        # - 指数: (开盘 + 最高 + 最低 + 收盘) / 4
        if sec_type == "i":
            avg_v = round((k['开盘'] + k['最高'] + k['最低'] + k['收盘']) / 4, 2) if all(
                k.get(f) for f in ['开盘', '最高', '最低', '收盘']) else 0
        else:
            vol = k.get('成交量', 0)
            amt = k.get('成交金额', 0)
            avg_v = round(amt / (vol * 100), 2) if vol > 0 and amt > 0 else (
                round((k['开盘'] + k['收盘']) / 2, 2) if k.get('开盘') and k.get('收盘') else 0)

        line = (f"{k['日期']},{k['代码']},{sec_type},{k['交易所']},"
                f"{_fmt_num(k['前收'])},{_fmt_num(k['开盘'])},{_fmt_num(k['最高'])},"
                f"{_fmt_num(k['最低'])},{_fmt_num(k['收盘'])},"
                f"{_fmt_num(avg_v)},"
                f"{_fmt_num(k.get('换手率', 0), 4)},{int(k['成交量'])},{int(k['成交金额'])}")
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


def _fmt_num(val, decimals: int = 2) -> str:
    """
    CSV 数值格式化：整数不带 .0，价格保留指定小数位，避免浮点精度问题。
    """
    if isinstance(val, int):
        return str(val)
    if isinstance(val, float) and val == int(val):
        return str(int(val))
    return f"{val:.{decimals}f}"


# ============================================================
# 公开API
# ============================================================

def download_future_klines(exchange: str = None):
    """下载期货交易所日线数据

    Args:
        exchange: 可选，指定交易所代码（如 'dce', 'czce'），为None则下载全部
    """
    if exchange:
        exchanges = [exchange]
    else:
        exchanges = ["dce", "czce", "shfe", "ine", "cffex", "gfex"]
    total_start = time.time()

    # 并行下载各交易所
    all_stats: Dict[str, Dict] = {}
    with ThreadPoolExecutor(max_workers=len(exchanges)) as executor:
        futures = {executor.submit(download_kline, ex): ex for ex in exchanges}
        for future in as_completed(futures):
            ex = futures[future]
            try:
                success, skip, errors, elapsed = future.result()
                all_stats[ex] = {
                    "success": success, "skip": skip, "errors": errors, "elapsed": elapsed
                }
            except Exception as e:
                logger.error(f"{ex} 下载异常: {e}")
                all_stats[ex] = {"success": 0, "skip": 0, "errors": 0, "elapsed": 0}

    total_elapsed = time.time() - total_start

    # 打印汇总统计
    total_success = sum(s["success"] for s in all_stats.values())
    total_skip = sum(s["skip"] for s in all_stats.values())
    total_errors = sum(s["errors"] for s in all_stats.values())
    logger.info(
        f"期货日线下载汇总: 总成功={total_success}, 总跳过={total_skip}, "
        f"总失败={total_errors}, 总耗时={total_elapsed:.1f}秒"
    )
    for ex in exchanges:
        if ex in all_stats:
            s = all_stats[ex]
            logger.info(
                f"  {ex:6s}: 成功={s['success']}, 跳过={s['skip']}, "
                f"失败={s['errors']}, 耗时={s['elapsed']:.1f}秒"
            )


def download_today_all_stock_klines():
    """下载今日所有股票交易所K线数据"""
    download_today_stock_kline("bse")
    download_today_stock_kline("szse")
    download_today_stock_kline("sse")


if __name__ == "__main__":
    download_future_klines()
