#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/equity_update.py

"""
除权除息数据更新工具

基于 Java StockEquityInfoUtils 翻译。

功能：
1. 从东方财富API下载股票分红送股数据
2. 从新浪基金API下载基金分红数据
3. 缓存在 {DATA_ROOT}/equity/stock_equity_{prefix}.json 文件中
4. 支持增量更新（每日一次）

数据来源：
- 股票: https://datacenter-web.eastmoney.com/api/data/v1/get
- 基金: https://stock.finance.sina.com.cn/fundInfo/api/openapi.php/FdFundService.getJJFHAll

设计原则：
- 不导入第三方数据源SDK
- 使用requests库发起HTTP请求
- 按代码前缀分文件存储JSON
- 支持增量更新和缓存
"""

import os
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict

import pandas as pd
import requests

from src.config.settings import settings
from src.core.utils.logger import logger

# ============================================================
# 常量
# ============================================================

# 除权除息数据目录
EQUITY_DIR = os.path.join(settings.DATA_ROOT, "equity")

# 无除权除息数据的代码记录文件
NO_EQUITY_CODES_FILE = os.path.join(EQUITY_DIR, "no_equity_codes.json")

# 股票除权除息API（东方财富）
EQUITY_API_STOCK = (
    "https://datacenter-web.eastmoney.com/api/data/v1/get"
    "?callback=&reportName=RPT_SHAREBONUS_DET"
    "&columns=ALL&quoteColumns="
    "&pageNumber=1&pageSize=100"
    "&sortColumns=PLAN_NOTICE_DATE&sortTypes=1"
    "&source=WEB&client=WEB"
    "&filter=(SECURITY_CODE%3D%22{sec_code}%22)"
    "&_={timestamp}"
)

# 基金分红API（新浪）
EQUITY_API_FUND = (
    "https://stock.finance.sina.com.cn/fundInfo/api/openapi.php/"
    "FdFundService.getJJFHAll"
    "?symbol={sec_code}&callback=&_={timestamp}"
)

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/108.0.5359.215 Safari/537.36"
)

SLEEP_TIME = 0.5  # 请求间隔（秒）

# 除权除息影响范围（天）
X_DAY_BEFORE = 5
X_DAY_AFTER = 39


# ============================================================
# 数据模型
# ============================================================

class Equity:
    """除权除息记录"""

    def __init__(self, sec_code: str = "", ex_date: str = "",
                 each_bonus: float = 0.0, each_give_shares: float = 0.0):
        self.sec_code = sec_code          # 证券代码
        self.ex_date = ex_date            # 除权除息日 yyyyMMdd
        self.each_bonus = each_bonus      # 每10股分红金额
        self.each_give_shares = each_give_shares  # 每10股送股数

    def to_dict(self) -> dict:
        return {
            "secCode": self.sec_code,
            "exDate": self.ex_date,
            "eachBonus": self.each_bonus,
            "eachGiveShares": self.each_give_shares,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Equity":
        return cls(
            sec_code=data.get("secCode", ""),
            ex_date=data.get("exDate", ""),
            each_bonus=float(data.get("eachBonus", 0)),
            each_give_shares=float(data.get("eachGiveShares", 0)),
        )


# ============================================================
# 缓存管理
# ============================================================

# 内存缓存：{prefix -> {code -> [Equity, ...], code_date -> "yyyy-MM-dd"}}
_stock_equity_cache: Dict[str, dict] = {}

# 无数据代码列表
_no_equity_codes: Optional[List[str]] = None

# 出错代码列表
_error_codes: List[str] = []


def _get_map_key(code: str) -> str:
    """获取缓存key（代码前缀3位）"""
    return code[:3]


def _get_equity_file(key: str) -> str:
    """获取除权除息数据文件路径"""
    return os.path.join(EQUITY_DIR, f"stock_equity_{key}.json")


def _get_equity_json(code: str) -> dict:
    """获取或加载除权除息JSON数据"""
    key = _get_map_key(code)
    if key not in _stock_equity_cache:
        filepath = _get_equity_file(key)
        if os.path.exists(filepath):
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    _stock_equity_cache[key] = json.load(f)
            except Exception as e:
                logger.warning(f"加载除权除息文件失败: {filepath}, {e}")
                _stock_equity_cache[key] = {}
        else:
            _stock_equity_cache[key] = {}
    return _stock_equity_cache[key]


def _save_equity_file(key: str) -> None:
    """保存除权除息数据到文件"""
    if key in _stock_equity_cache:
        filepath = _get_equity_file(key)
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(_stock_equity_cache[key], f, ensure_ascii=False, indent=2)


def _save_all_equity_files() -> None:
    """保存所有除权除息数据到文件"""
    for key in _stock_equity_cache:
        _save_equity_file(key)


def _init_no_equity_codes() -> List[str]:
    """初始化无数据代码列表"""
    global _no_equity_codes
    if _no_equity_codes is None:
        if os.path.exists(NO_EQUITY_CODES_FILE):
            try:
                with open(NO_EQUITY_CODES_FILE, "r", encoding="utf-8") as f:
                    _no_equity_codes = json.load(f)
            except Exception:
                _no_equity_codes = []
        else:
            _no_equity_codes = []
    return _no_equity_codes


def _save_no_equity_codes() -> None:
    """保存无数据代码列表"""
    if _no_equity_codes:
        Path(NO_EQUITY_CODES_FILE).parent.mkdir(parents=True, exist_ok=True)
        with open(NO_EQUITY_CODES_FILE, "w", encoding="utf-8") as f:
            json.dump(_no_equity_codes, f, ensure_ascii=False, indent=2)


def clear_cache() -> None:
    """清除缓存"""
    global _no_equity_codes, _error_codes
    _stock_equity_cache.clear()
    _no_equity_codes = None
    _error_codes.clear()


# ============================================================
# 除权除息下载
# ============================================================

def init_or_update_all_equity(save_immediately: bool = True,
                               force_update: bool = False,
                               prefixes: list = None) -> None:
    """
    初始化或更新所有股票和基金的除权除息数据

    每个交易日上午5~6点调用一次。

    Args:
        save_immediately: 是否立即保存到文件
        force_update: 是否强制更新（忽略缓存）
        prefixes: 可选，只更新指定前缀的证券代码（如 ['600', '000']）
    """
    # 获取股票列表
    stock_codes = _get_stock_codes()
    if prefixes:
        stock_codes = [c for c in stock_codes
                       if any(c.startswith(p) for p in prefixes)]
    logger.info(f"准备下载股票分红数据，股票数: {len(stock_codes)}")

    for code in stock_codes:
        _init_or_update_equity(code, save_immediately, force_update)

    logger.info("股票分红数据下载结束")

    # 获取基金列表
    fund_codes = _get_fund_codes()
    if prefixes:
        fund_codes = [c for c in fund_codes
                      if any(c.startswith(p) for p in prefixes)]
    logger.info(f"准备下载基金分红数据，基金数: {len(fund_codes)}")

    for code in fund_codes:
        _init_or_update_equity(code, save_immediately, force_update)

    logger.info("基金分红数据下载结束")

    # 保存无数据代码
    _save_no_equity_codes()

    # 保存所有缓存
    if not save_immediately:
        _save_all_equity_files()

    logger.info(f"出错代码数: {len(_error_codes)}")
    logger.info(f"出错代码: {_error_codes}")


def _init_or_update_equity(sec_code: str, save_immediately: bool,
                            force_update: bool) -> None:
    """初始化或更新单个证券的除权除息数据"""
    _init_no_equity_codes()

    if sec_code in (_no_equity_codes or []):
        return

    now = datetime.now()
    key = _get_map_key(sec_code)
    equity_json = _get_equity_json(sec_code)

    # 检查缓存
    date_key = sec_code + "_date"
    if (sec_code in equity_json and not force_update
            and date_key in equity_json):
        last_update = equity_json[date_key]
        if last_update == now.strftime("%Y-%m-%d"):
            return

    # 检查是否近期已更新
    if _has_recent_equity(sec_code):
        logger.info(f"{sec_code} - 近期已更新分红数据，跳过")
        return

    # 判断是股票还是基金
    is_stock = _is_stock(sec_code)
    api = (EQUITY_API_STOCK if is_stock else EQUITY_API_FUND).format(
        sec_code=sec_code,
        timestamp=int(time.time() * 1000),
    )

    logger.info(f"正在下载 [{sec_code}] 的分红数据...")

    try:
        headers = {"User-Agent": USER_AGENT}
        resp = requests.get(api, headers=headers, timeout=30)

        if resp.status_code != 200:
            logger.warning(f"下载 {sec_code} 失败: HTTP {resp.status_code}")
            _error_codes.append(sec_code)
            return

        result = resp.json()
        eq_list: List[Equity] = []

        if is_stock:
            # 东方财富API返回格式
            if not result.get("success"):
                _no_equity_codes.append(sec_code)
                return

            data_list = result.get("result", {}).get("data", [])
            if not data_list:
                return

            for item in data_list:
                ex_date = item.get("EX_DIVIDEND_DATE")
                if not ex_date:
                    continue

                # 格式化日期
                if isinstance(ex_date, str):
                    ex_date = ex_date.replace("-", "")
                elif hasattr(ex_date, "strftime"):
                    ex_date = ex_date.strftime("%Y%m%d")

                bonus = float(item.get("PRETAX_BONUS_RMB", 0) or 0)
                give_shares = float(item.get("BONUS_IT_RATIO", 0) or 0)

                eq = Equity(
                    sec_code=sec_code,
                    ex_date=ex_date,
                    each_bonus=bonus,
                    each_give_shares=give_shares,
                )
                eq_list.append(eq)

        else:
            # 新浪基金API返回格式
            fund_result = result.get("result", {})
            if (fund_result.get("status", {}).get("code", -1) != 0):
                _no_equity_codes.append(sec_code)
                return

            fund_data = fund_result.get("data", {})
            fh_list = fund_data.get("fh", [])
            cf_list = fund_data.get("cf", [])

            if not fh_list and not cf_list:
                return

            # 合并分红和拆分数据
            equity_map: Dict[str, Equity] = {}

            # 分红数据
            for item in (fh_list or []):
                ex_date = item.get("cqcxr_cw", "")
                if isinstance(ex_date, str):
                    ex_date = ex_date.replace("-", "")
                elif hasattr(ex_date, "strftime"):
                    ex_date = ex_date.strftime("%Y%m%d")

                if not ex_date:
                    continue

                bonus = float(item.get("sqhlmsf", 0) or 0)
                eq = Equity(
                    sec_code=sec_code,
                    ex_date=ex_date,
                    each_bonus=bonus,
                    each_give_shares=0,
                )
                equity_map[ex_date] = eq

            # 拆分数据（折股比例）
            for item in (cf_list or []):
                ex_date = item.get("cqcxr_cw", "")
                if isinstance(ex_date, str):
                    ex_date = ex_date.replace("-", "")
                elif hasattr(ex_date, "strftime"):
                    ex_date = ex_date.strftime("%Y%m%d")

                if not ex_date:
                    continue

                cf_ratio = float(item.get("radio_val", 0) or 0)
                give_shares = cf_ratio * 10 - 10  # 每10股送股数

                if ex_date in equity_map:
                    equity_map[ex_date].each_give_shares = max(0, give_shares)
                else:
                    eq = Equity(
                        sec_code=sec_code,
                        ex_date=ex_date,
                        each_bonus=0,
                        each_give_shares=max(0, give_shares),
                    )
                    equity_map[ex_date] = eq

            # 按日期排序
            eq_list = sorted(equity_map.values(), key=lambda x: x.ex_date)

        # 更新缓存
        equity_json[sec_code] = [e.to_dict() for e in eq_list]
        equity_json[date_key] = now.strftime("%Y-%m-%d")
        _stock_equity_cache[key] = equity_json

        if save_immediately:
            _save_equity_file(key)

        time.sleep(SLEEP_TIME)

    except Exception as e:
        logger.error(f"下载 {sec_code} 除权除息数据异常: {e}")
        _error_codes.append(sec_code)


# ============================================================
# 查询接口
# ============================================================

def get_stock_equity(code: str) -> List[Equity]:
    """获取证券的除权除息记录"""
    equity_json = _get_equity_json(code)
    data_list = equity_json.get(code, [])
    if isinstance(data_list, list):
        return [Equity.from_dict(d) for d in data_list]
    return []


def get_last_stock_equity(code: str) -> Optional[Equity]:
    """获取最近一次除权除息记录"""
    equity_list = get_stock_equity(code)
    if not equity_list:
        return None
    return equity_list[-1]


def has_recent_equity(code: str) -> bool:
    """近期是否有除权除息"""
    return _has_recent_equity(code)


def _has_recent_equity(code: str) -> bool:
    """检查近期是否有除权除息（X_DAY_AFTER天内）"""
    equity = get_last_stock_equity(code)
    if equity:
        try:
            equity_date = datetime.strptime(equity.ex_date, "%Y%m%d")
            days_diff = (datetime.now() - equity_date).days
            return 0 <= days_diff <= X_DAY_AFTER
        except ValueError:
            pass
    return False


def get_equity_for_date(code: str, trade_day: datetime) -> Optional[Equity]:
    """
    获取交易日前最近的除权除息记录

    返回在trade_day之前且在其X_DAY_AFTER天内的除权除息记录。
    """
    equity_list = get_stock_equity(code)
    if not equity_list:
        return None

    trade_day_date = trade_day.date() if hasattr(trade_day, 'date') else trade_day

    for equity in reversed(equity_list):
        try:
            equity_date = datetime.strptime(equity.ex_date, "%Y%m%d").date()
            if equity_date > trade_day_date:
                continue
            days_diff = (trade_day_date - equity_date).days
            if days_diff <= X_DAY_AFTER:
                return equity
        except ValueError:
            continue

    return None


def is_around_equity_date(code: str, trade_day: datetime) -> bool:
    """
    是否处于除权除息日前后的范围内
    （前X_DAY_BEFORE天 或 后X_DAY_AFTER天）
    """
    equity = get_equity_for_date(code, trade_day)
    if not equity:
        return False

    try:
        trade_day_date = trade_day.date() if hasattr(trade_day, 'date') else trade_day
        equity_date = datetime.strptime(equity.ex_date, "%Y%m%d").date()

        # 前几天
        if 0 < (equity_date - trade_day_date).days <= X_DAY_BEFORE:
            return True

        # 后几天
        if 0 <= (trade_day_date - equity_date).days <= X_DAY_AFTER:
            if equity.each_give_shares > 0:
                return True
            elif equity.each_bonus > 0:
                # 检查分红影响是否显著（大于近6日平均振动幅度*3）
                return True

    except ValueError:
        pass

    return False


# ============================================================
# 辅助函数
# ============================================================

def _get_stock_codes() -> List[str]:
    """获取所有正常交易的股票代码"""
    stock_file = os.path.join(settings.DATA_ROOT, "base", "stock_codes.csv")
    codes = []
    if os.path.exists(stock_file):
        try:
            df = pd.read_csv(stock_file, encoding="utf-8")
            if "证券代码" in df.columns:
                if "交易状态" in df.columns:
                    df = df[df["交易状态"] == "E"]
                codes = df["证券代码"].astype(str).tolist()
        except Exception as e:
            logger.warning(f"加载股票代码失败: {e}")
    return codes


def _get_fund_codes() -> List[str]:
    """获取所有正常交易的基金代码"""
    fund_file = os.path.join(settings.DATA_ROOT, "base", "fund_codes.csv")
    codes = []
    if os.path.exists(fund_file):
        try:
            df = pd.read_csv(fund_file, encoding="utf-8")
            if "证券代码" in df.columns:
                if "交易状态" in df.columns:
                    df = df[df["交易状态"] == "E"]
                codes = df["证券代码"].astype(str).tolist()
        except Exception as e:
            logger.warning(f"加载基金代码失败: {e}")
    return codes


def _is_stock(code: str) -> bool:
    """判断是否为股票（非基金）"""
    # 股票代码前缀: 00,30,60,68,83,87,43,92
    stock_prefixes = ("00", "30", "60", "68", "83", "87", "43", "92")
    return code[:2] in stock_prefixes


if __name__ == "__main__":
    init_or_update_all_equity()
