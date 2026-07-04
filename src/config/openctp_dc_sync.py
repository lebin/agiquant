#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/config/openctp_dc_sync.py

"""
openctp 数据中心同步模块

功能：
1. 从 openctp 数据中心 HTTP API 拉取期货品种合约配置
2. 解析保证金率、手续费率、合约乘数、最小变动价位等字段
3. 合并到本地 future_config.csv（保留手动字段，更新官方字段）

openctp 数据中心接口（文档: http://openctp.cn/dc_instruments.html）:
- 接口地址: http://dict.openctp.cn/instruments
- 请求方式: GET
- 参数: types=futures
- 返回格式: {rsp_code: 0, rsp_message: "succeed", data: [...]}

使用方式：
  python -m src.config.openctp_dc_sync          # 手动同步
  python -m src.config.openctp_dc_sync --dry-run # 试运行（只打印差异）

设计原则：
- 不依赖任何第三方 SDK（仅使用 requests）
- 可独立运行也可集成到配置管理器
- 支持试运行模式预览变更
"""

import csv
import json
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import requests

# 添加项目根目录到 path（用于独立运行）
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from src.config.settings import settings
from src.core.utils.logger import logger


# ==================== 常量定义 ====================

# openctp 数据中心 API 地址
OPENCTP_DC_INSTRUMENTS_URL = os.environ.get(
    "OPENCTP_DC_URL",
    "http://dict.openctp.cn/instruments"
)
OPENCTP_DC_PRICES_URL = os.environ.get(
    "OPENCTP_DC_PRICES_URL",
    "http://dict.openctp.cn/prices"
)

# 交易所代码映射（openctp -> agiquant 统一小写格式）
EXCHANGE_MAP = {
    "SHFE": "shfe",    # 上海期货交易所
    "DCE": "dce",      # 大连商品交易所
    "CZCE": "czce",    # 郑州商品交易所
    "CFFEX": "cffex",  # 中国金融期货交易所
    "INE": "ine",      # 上海国际能源交易中心
    "GFEX": "gfex",    # 广州期货交易所
}

# ==================== openctp DC API 客户端 ====================

class OpenCtpDCClient:
    """openctp 数据中心 HTTP API 客户端"""

    def __init__(self, instruments_url: str = OPENCTP_DC_INSTRUMENTS_URL,
                 prices_url: str = OPENCTP_DC_PRICES_URL, timeout: int = 30):
        self.instruments_url = instruments_url
        self.prices_url = prices_url
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "AgiQuant/1.0 (quant trading system)",
            "Accept": "application/json",
        })

    def _call_api(self, url: str, params: Dict) -> List[Dict]:
        """
        调用 openctp DC API 通用方法

        Args:
            url: 接口地址
            params: 查询参数

        Returns:
            数据列表（data 字段内容），失败返回空列表
        """
        try:
            resp = self.session.get(url, params=params, timeout=self.timeout)
            resp.raise_for_status()
            result = resp.json()

            if not isinstance(result, dict):
                logger.error(f"openctp DC 返回格式异常: {type(result)}")
                return []

            rsp_code = result.get("rsp_code")
            rsp_message = result.get("rsp_message", "")

            if rsp_code != 0:
                logger.error(f"openctp DC 接口错误: code={rsp_code}, msg={rsp_message}")
                return []

            data = result.get("data", [])
            if not isinstance(data, list):
                logger.error(f"openctp DC data 字段格式异常: {type(data)}")
                return []

            return data

        except requests.exceptions.Timeout:
            logger.error(f"openctp DC 请求超时: {url}")
            return []
        except requests.exceptions.ConnectionError:
            logger.error(f"openctp DC 连接失败: {url}")
            return []
        except requests.exceptions.HTTPError as e:
            logger.error(f"openctp DC HTTP 错误: {e}")
            return []
        except json.JSONDecodeError:
            logger.error(f"openctp DC 返回非 JSON 数据: {getattr(resp, 'text', '')[:500]}")
            return []

    def get_instruments(self, types: str = "futures") -> List[Dict]:
        """
        获取期货品种合约信息（静态规格：保证金率、手续费率、合约乘数等）

        Args:
            types: 商品类型，默认 "futures"

        Returns:
            合约信息列表（data 字段内容），失败返回空列表
        """
        data = self._call_api(self.instruments_url, {"types": types})
        logger.info(f"openctp DC instruments: {len(data)} 条合约数据")
        return data

    def get_prices(self, types: str = "futures") -> List[Dict]:
        """
        获取期货品种报价信息（动态行情：持仓量、成交量、最新价等）

        Args:
            types: 商品类型，默认 "futures"

        Returns:
            报价信息列表（data 字段内容），失败返回空列表
        """
        data = self._call_api(self.prices_url, {"types": types})
        logger.info(f"openctp DC prices: {len(data)} 条报价数据")
        return data

    def get_dominant_contracts(self) -> Dict[str, str]:
        """
        获取每个品种的主力合约（持仓量最大的合约）

        通过 /prices 接口获取所有合约的持仓量(OpenInterest)，
        对每个品种按持仓量降序排列，取最大值作为主力合约。

        Returns:
            {product_code: instrument_id} 如 {'RB': 'rb2610', 'AG': 'ag2608'}
        """
        prices = self.get_prices(types="futures")
        if not prices:
            logger.warning("无法获取持仓量数据，主力合约判断降级为按到期日")
            return {}

        # 按品种分组，找持仓量最大的合约
        dominant = {}
        for p in prices:
            product_id = (p.get("ProductID") or "").strip().upper()
            instrument_id = (p.get("InstrumentID") or "").strip()
            if not product_id or not instrument_id:
                continue
            if "_" in product_id:
                continue  # 排除连续合约

            oi = p.get("OpenInterest")
            if oi is None:
                continue
            oi = float(oi) if oi else 0

            current = dominant.get(product_id)
            if current is None or oi > current[1]:
                dominant[product_id] = (instrument_id, oi)

        result = {k: v[0] for k, v in dominant.items()}
        logger.info(f"主力合约判断完成: {len(result)} 个品种 "
                     f"(基于持仓量 OpenInterest)")
        return result


# ==================== 数据解析 ====================

def extract_base_product(instrument_id: str) -> str:
    """从合约代码中提取品种代码（去除数字后缀）"""
    return re.sub(r'\d+$', '', instrument_id)


def _resolve_trade_unit(product_code: str, volume_multiple: int) -> str:
    """
    生成交易单位字符串，优先保留现有CSV中的前缀。

    不写死任何品种的映射。从现有 future_config.csv 中读取该品种的
    交易单位前缀（如 KG、B、P、BY、SHEET 等），与新的合约乘数组合。
    如果是新品种，默认使用 TON 前缀。

    Args:
        product_code: 品种代码（大写）
        volume_multiple: openctp 返回的合约乘数

    Returns:
        交易单位字符串，如 'TON10', 'KG15', 'P300'
    """
    prefix = _get_existing_trade_unit_prefix(product_code)
    return f"{prefix}{volume_multiple}" if prefix else f"TON{volume_multiple}"


def _get_existing_trade_unit_prefix(product_code: str) -> Optional[str]:
    """
    从现有 CSV 获取某品种的交易单位前缀。

    例如 AG 的 'KG15' → 返回 'KG', SC 的 'B1000' → 返回 'B'。

    Args:
        product_code: 品种代码（大写）

    Returns:
        前缀字符串，或 None（品种不存在或无交易单位）
    """
    try:
        data_root = Path(settings.DATA_ROOT).expanduser()
        config_path = data_root / "base" / "future_config.csv"
        if not config_path.exists():
            return None
        with open(config_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                code = (row.get('品种代码') or '').strip().upper()
                if code == product_code.upper():
                    tu_str = (row.get('交易单位') or '').strip()
                    if tu_str:
                        m = re.match(r'^([A-Za-z]+)', tu_str)
                        if m:
                            return m.group(1)
                    break
    except Exception:
        pass
    return None


def parse_instrument(instrument: Dict) -> Optional[Dict]:
    """
    解析单条 openctp DC 合约数据为 agiquant 配置格式

    参考 openctp 文档字段:
        ExchangeID, InstrumentID, InstrumentName, ProductClass, ProductID,
        VolumeMultiple, PriceTick, MinLimitOrderVolume, MaxLimitOrderVolume,
        LongMarginRatioByMoney, ShortMarginRatioByMoney,
        OpenRatioByMoney, OpenRatioByVolume,
        CloseRatioByMoney, CloseRatioByVolume,
        CloseTodayRatioByMoney, CloseTodayRatioByVolume,
        OpenDate, ExpireDate, InstLifePhase

    Args:
        instrument: openctp DC 返回的单条合约数据

    Returns:
        agiquant 格式的配置字典，或 None（跳过非期货/已退市合约）
    """
    # 基础字段
    instrument_id = instrument.get("InstrumentID", "").strip()
    exchange_id = instrument.get("ExchangeID", "").strip().upper()
    product_id = instrument.get("ProductID", "").strip()

    if not instrument_id or not exchange_id:
        return None

    # 只处理期货（ProductClass: '1'=期货）
    product_class = str(instrument.get("ProductClass", ""))
    if product_class != "1":
        return None

    # 只处理已上市的合约（InstLifePhase: '0'=未上市, '1'=上市, '2'=停牌, '3'=到期/退市）
    inst_life = str(instrument.get("InstLifePhase", ""))
    if inst_life not in ("1", "2"):
        return None

    # 品种代码（排除 _f 后缀的连续合约，如 l_f, pp_f, v_f）
    product_code = product_id if product_id else extract_base_product(instrument_id)
    if '_' in product_code:
        return None
    product_code = product_code.upper()

    # 合约乘数
    volume_multiple = int(instrument.get("VolumeMultiple", 10) or 10)

    # 最小变动价位
    price_tick = float(instrument.get("PriceTick", 1.0) or 1.0)

    # 保证金率（ByMoney 按市值比例，ByVolume 按手固定金额）
    long_margin = instrument.get("LongMarginRatioByMoney")
    short_margin = instrument.get("ShortMarginRatioByMoney")
    if long_margin is not None and float(long_margin) > 0:
        margin_rate = float(long_margin)
    elif short_margin is not None and float(short_margin) > 0:
        margin_rate = float(short_margin)
    else:
        margin_rate = 0.10

    # 交易单位：优先保留现有CSV中的前缀（如KG, B, P等），否则默认TON
    # 不写死任何品种的映射，通过解析现有CSV的「交易单位」列前缀动态生成
    trade_unit = _resolve_trade_unit(product_code, volume_multiple)

    # 交易所代码映射
    exchange = EXCHANGE_MAP.get(exchange_id, exchange_id.lower())

    # 合约名称
    name = instrument.get("InstrumentName", "").strip()
    if not name:
        name = product_code

    # 最小下单量
    min_volume = int(instrument.get("MinLimitOrderVolume", 1) or 1)

    # 上市日期
    list_date = instrument.get("OpenDate", "").strip()

    # === 手续费解析 ===
    # openctp 提供了按比例(ByMoney)和按手(ByVolume)两种费率
    # 实际只有一种非零，但 ByMoney 常有一个极小浮点噪声 8e-07 ≈ 0
    # 阈值 > 1e-5 才认为是有效的按比例费率
    FEE_NOISE_THRESHOLD = 1e-5

    open_ratio_money = float(instrument.get("OpenRatioByMoney", 0) or 0)
    open_ratio_vol = float(instrument.get("OpenRatioByVolume", 0) or 0)
    close_ratio_money = float(instrument.get("CloseRatioByMoney", 0) or 0)
    close_today_ratio_money = float(instrument.get("CloseTodayRatioByMoney", 0) or 0)

    # 判断手续费方式
    if open_ratio_money > FEE_NOISE_THRESHOLD:
        fee_type = 1          # 按比例
        fee_rate = open_ratio_money
        # 平今折扣率 = 平今费率 / 开仓费率
        if close_today_ratio_money > FEE_NOISE_THRESHOLD:
            close_today_discount = close_today_ratio_money / open_ratio_money
        else:
            close_today_discount = 1.0
    elif open_ratio_vol > FEE_NOISE_THRESHOLD:
        fee_type = 0          # 按手
        fee_rate = open_ratio_vol
        # 平今折扣率 = 平今按手 / 开仓按手
        close_today_vol = float(instrument.get("CloseTodayRatioByVolume", 0) or 0)
        if close_today_vol > FEE_NOISE_THRESHOLD and open_ratio_vol > 0:
            close_today_discount = close_today_vol / open_ratio_vol
        else:
            close_today_discount = 1.0
    else:
        fee_type = 0
        fee_rate = 0
        close_today_discount = 1.0

    return {
        'name': name,
        'code': product_code,
        'exchange': exchange,
        'list_date': list_date,
        'status': 'E',
        'trading_hours': '',          # openctp 不提供，保留手工维护
        'margin_rate': round(margin_rate, 4),
        'quote_unit': '',             # openctp 不提供，保留手工维护
        'tick_size': price_tick,
        'trade_unit': trade_unit,
        'limit_rate': 0.08,           # openctp 不直接提供涨跌停板，保留手工维护
        'fee_type': fee_type,
        'fee_rate': round(fee_rate, 6),
        'close_today_discount': round(close_today_discount, 4),
        'forbidden': 'N',
        'min_volume': max(1, min_volume),
    }


# ==================== 数据合并策略 ====================

def merge_configs(
    existing: Dict[str, Dict],
    new_configs: List[Dict],
) -> Tuple[Dict[str, Dict], List[str]]:
    """
    合并现有配置和新拉取的配置

    策略：
    - 从 openctp 更新的字段（官方权威数据）:
      margin_rate, tick_size, trade_unit, fee_type, fee_rate,
      close_today_discount, min_volume, exchange, list_date
    - 保留用户手工维护的字段（openctp 不提供或不准确）:
      name（中文名称可能不准确）, trading_hours, quote_unit,
      limit_rate, forbidden, status

    Args:
        existing: 现有配置 {code: config_dict}
        new_configs: 从 openctp DC 拉取的新配置列表

    Returns:
        (merged_config, changes) - 合并后的配置和变更日志
    """
    changes = []

    # 构建新配置字典 {code: config}
    new_map = {}
    for cfg in new_configs:
        code = cfg.get('code', '')
        if code:
            new_map[code] = cfg

    # 用户手动维护的字段（不从 openctp 覆盖，仅在新品种时从新配置取值）
    # close_today_discount 和 min_volume 也保留手工值，因为 openctp 数据偶尔不准
    USER_FIELDS = {
        'name',               # 品种中文名称
        'trading_hours',      # 交易时段（openctp 不提供）
        'quote_unit',         # 报价单位（openctp 不提供）
        'limit_rate',         # 涨跌停板幅度
        'forbidden',          # 禁止交易标志
        'status',             # 交易状态
        'list_date',          # 品种上市日期（openctp 返回合约日期）
        'close_today_discount',  # 平今折扣率（openctp 偶尔不准，保留手工值）
        'min_volume',         # 最小交易量（openctp 返回1，不准确）
    }

    # 需要从 openctp 更新的字段（官方权威数据）
    SYNC_FIELDS = [
        ('margin_rate', '保证金率'),
        ('tick_size', '最小变动价位'),
        ('trade_unit', '交易单位'),
        ('fee_type', '手续费方式'),
        ('fee_rate', '手续费率'),
        ('exchange', '交易所'),
    ]

    merged = {}
    all_codes = set(existing.keys()) | set(new_map.keys())

    for code in sorted(all_codes):
        exist = existing.get(code, {})
        new = new_map.get(code, {})

        if not new:
            merged[code] = exist.copy()
            continue

        if not exist:
            merged[code] = new.copy()
            changes.append(f"[新增] {code}: 保证金={new.get('margin_rate')}, "
                           f"手续费={new.get('fee_rate')}(type={new.get('fee_type')}), "
                           f"乘数={new.get('trade_unit')}")
            continue

        # 合并：以现有配置为基础，只更新 SYNC_FIELDS
        merged_cfg = exist.copy()

        for field, label in SYNC_FIELDS:
            old_val = exist.get(field)
            new_val = new.get(field)
            if new_val != old_val:
                merged_cfg[field] = new_val
                changes.append(f"[更新] {code}.{label}: {old_val} -> {new_val}")

        # 保留用户手动字段
        for field in USER_FIELDS:
            if field in exist and exist[field]:
                merged_cfg[field] = exist[field]
            elif field in new and not exist.get(field):
                merged_cfg[field] = new.get(field, '')

        merged[code] = merged_cfg

    return merged, changes


# ==================== CSV 文件操作 ====================

def load_config_csv(filepath: Path) -> Dict[str, Dict]:
    """从 CSV 加载配置，兼容中英文列名，统一代码为大写"""
    configs = {}
    if not filepath.exists():
        return configs

    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            code = (row.get('code') or row.get('品种代码') or '').strip().upper()
            if not code:
                continue
            configs[code] = {
                'name': row.get('name') or row.get('品种名称', ''),
                'code': code,
                'exchange': row.get('exchange') or row.get('交易所代码', ''),
                'list_date': row.get('list_date') or row.get('挂牌上市日期', ''),
                'status': row.get('status') or row.get('交易状态', 'E'),
                'trading_hours': row.get('trading_hours') or row.get('连续交易时段', ''),
                'margin_rate': float(row.get('margin_rate') or row.get('保证金比率', 0.10)),
                'quote_unit': row.get('quote_unit') or row.get('报价单位', ''),
                'tick_size': float(row.get('tick_size') or row.get('最小变动价格', 1.0)),
                'trade_unit': row.get('trade_unit') or row.get('交易单位', ''),
                'limit_rate': float(row.get('limit_rate') or row.get('涨跌停板幅度', 0.08)),
                'fee_type': int(row.get('fee_type') or row.get('手续费方式', 0)),
                'fee_rate': float(row.get('fee_rate') or row.get('手续费率', 0)),
                'close_today_discount': float(row.get('close_today_discount') or row.get('平今折扣率', 1.0)),
                'forbidden': row.get('forbidden') or row.get('禁止交易', 'N'),
                'min_volume': int(row.get('min_volume') or row.get('最少交易数量', 1)),
            }
    return configs


def _sort_key(configs: Dict[str, Dict]):
    """
    生成排序键：交易所优先级 → 上市日期 → 品种代码

    交易所顺序：CZCE → DCE → SHFE → INE → CFFEX → GFEX → 其他
    """
    EXCHANGE_ORDER = {
        'czce': 0, 'dce': 1, 'shfe': 2,
        'ine': 3, 'cffex': 4, 'gfex': 5,
    }

    def key_func(code: str) -> tuple:
        cfg = configs.get(code, {})
        exchange = (cfg.get('exchange') or '').lower()
        list_date = (cfg.get('list_date') or '99999999').strip()
        return (
            EXCHANGE_ORDER.get(exchange, 99),
            list_date,
            code,
        )

    return key_func


def save_config_csv(filepath: Path, configs: Dict[str, Dict]):
    """保存配置到 CSV（中文列名格式，按交易所+上市日期排序）"""
    filepath.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        '品种名称', '品种代码', '交易所代码', '挂牌上市日期', '交易状态',
        '连续交易时段', '保证金比率', '报价单位', '最小变动价格',
        '交易单位', '涨跌停板幅度', '手续费方式', '手续费率',
        '平今折扣率', '禁止交易', '最少交易数量'
    ]

    with open(filepath, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for code in sorted(configs.keys(), key=_sort_key(configs)):
            cfg = configs[code]
            writer.writerow({
                '品种名称': cfg.get('name', ''),
                '品种代码': code,
                '交易所代码': cfg.get('exchange', ''),
                '挂牌上市日期': cfg.get('list_date', ''),
                '交易状态': cfg.get('status', 'E'),
                '连续交易时段': cfg.get('trading_hours', ''),
                '保证金比率': cfg.get('margin_rate', 0.10),
                '报价单位': cfg.get('quote_unit', ''),
                '最小变动价格': cfg.get('tick_size', 1.0),
                '交易单位': cfg.get('trade_unit', ''),
                '涨跌停板幅度': cfg.get('limit_rate', 0.08),
                '手续费方式': cfg.get('fee_type', 0),
                '手续费率': cfg.get('fee_rate', 0),
                '平今折扣率': cfg.get('close_today_discount', 1.0),
                '禁止交易': cfg.get('forbidden', 'N'),
                '最少交易数量': cfg.get('min_volume', 1),
            })


# ==================== 主同步逻辑 ====================

def sync_from_openctp(dry_run: bool = False, instruments_url: str = None) -> Dict:
    """
    从 openctp 数据中心同步期货配置

    Args:
        dry_run: True 表示只预览变更，不实际写入文件
        instruments_url: 自定义接口地址，默认使用 OPENCTP_DC_INSTRUMENTS_URL

    Returns:
        {'success': bool, 'changes': List[str], 'total_count': int, 'error': Optional[str]}
    """
    if instruments_url is None:
        instruments_url = OPENCTP_DC_INSTRUMENTS_URL

    result = {
        'success': False,
        'changes': [],
        'total_count': 0,
        'error': None,
    }

    try:
        # 1. 获取配置文件路径
        data_root = Path(settings.DATA_ROOT).expanduser()
        config_path = data_root / "base" / "future_config.csv"

        if not config_path.exists():
            result['error'] = f"配置文件不存在: {config_path}"
            logger.error(result['error'])
            return result

        # 2. 从 openctp DC 拉取数据
        logger.info(f"正在从 openctp 数据中心拉取合约配置... ({instruments_url})")
        client = OpenCtpDCClient(instruments_url=instruments_url)
        instruments = client.get_instruments(types="futures")

        if not instruments:
            result['error'] = "openctp DC 返回空数据，请检查网络或接口地址"
            logger.error(result['error'])
            return result

        logger.info(f"openctp DC 返回 {len(instruments)} 条原始合约数据")

        # 3. 获取主力合约列表（基于持仓量 OpenInterest）
        logger.info("正在获取主力合约（基于持仓量 OpenInterest）...")
        dominant = client.get_dominant_contracts()

        # 4. 解析为 agiquant 格式，优先取主力合约的配置
        #    同一品种的保证金率和手续费率通常相同，
        #    但优先从主力合约提取（保证金率可能因临近交割调整）
        new_configs = []
        seen_codes = set()
        skipped_count = 0

        # 先按主力合约解析
        instruments_by_id = {
            inst.get("InstrumentID", "").strip(): inst
            for inst in instruments
        }
        dominant_parsed = 0
        for product_code, inst_id in sorted(dominant.items()):
            inst = instruments_by_id.get(inst_id)
            if inst is None:
                continue
            parsed = parse_instrument(inst)
            if parsed is None:
                continue
            code = parsed['code']
            seen_codes.add(code)
            new_configs.append(parsed)
            dominant_parsed += 1

        # 补全没有持仓量数据的品种（用到期日最近的合约兜底）
        for inst in instruments:
            parsed = parse_instrument(inst)
            if parsed is None:
                skipped_count += 1
                continue
            code = parsed['code']
            if code not in seen_codes:
                seen_codes.add(code)
                new_configs.append(parsed)

        logger.info(f"解析出 {len(new_configs)} 个品种 "
                     f"(其中 {dominant_parsed} 个来自主力合约, "
                     f"跳过 {skipped_count} 条非期货/未上市合约)")

        # 4. 加载现有配置
        existing = load_config_csv(config_path)
        logger.info(f"现有配置: {len(existing)} 个品种")

        # 5. 合并配置
        merged, changes = merge_configs(existing, new_configs)

        result['changes'] = changes
        result['total_count'] = len(merged)

        # 6. 输出变更日志
        if changes:
            logger.info(f"配置变更 ({len(changes)} 项):")
            for change in changes:
                logger.info(f"  {change}")
        else:
            logger.info("无配置变更，已是最新")

        # 7. 保存（非 dry_run 模式）
        if not dry_run:
            backup_path = config_path.with_suffix(
                f".csv.bak.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            )
            shutil.copy2(config_path, backup_path)
            logger.info(f"已备份原配置到: {backup_path}")

            save_config_csv(config_path, merged)
            logger.info(f"已保存配置到: {config_path} ({len(merged)} 个品种)")
        else:
            logger.info(f"[DRY RUN] 将更新 {config_path}，共 {len(merged)} 个品种")

        result['success'] = True
        return result

    except Exception as e:
        result['error'] = str(e)
        logger.error(f"同步失败: {e}", exc_info=True)
        return result


# ==================== 命令行入口 ====================

def main():
    """命令行入口"""
    import argparse

    parser = argparse.ArgumentParser(
        description="从 openctp 数据中心同步期货品种配置",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""
接口文档: http://openctp.cn/dc_instruments.html

示例:
  python -m src.config.openctp_dc_sync              # 同步配置
  python -m src.config.openctp_dc_sync --dry-run    # 试运行（预览变更）
        """,
    )
    parser.add_argument(
        '--dry-run', action='store_true',
        help='试运行模式：只显示变更，不实际修改文件'
    )

    args = parser.parse_args()

    logger.info("=" * 60)
    logger.info("openctp 数据中心配置同步")
    logger.info(f"  instruments: {OPENCTP_DC_INSTRUMENTS_URL}")
    logger.info(f"  prices:      {OPENCTP_DC_PRICES_URL}")
    logger.info(f"  主力判断: 持仓量最大 (OpenInterest)")
    logger.info(f"  模式: {'试运行 (DRY RUN)' if args.dry_run else '正式同步'}")
    logger.info(f"  时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)

    result = sync_from_openctp(dry_run=args.dry_run)

    if result['success']:
        logger.info(f"同步完成: {result['total_count']} 个品种, {len(result['changes'])} 项变更")
        if result['changes']:
            print("\n变更详情:")
            for change in result['changes']:
                print(f"  {change}")
    else:
        logger.error(f"同步失败: {result['error']}")
        sys.exit(1)


if __name__ == '__main__':
    main()
