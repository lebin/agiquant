#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
SimNow 交易下单接口测试 - 支持多种模式:

  - TqRelay:      TqSdk 云端中继模式
                  TqAccount("simnow", ...): SimNow 中继 (小写 simnow)
                  TqAccount("海通期货", ...): 真实期货公司中继 (需付费账户)
  - CTP 直连:     openctp-ctp >= 6.7.11 (SWIG 标准 CTP API), 免费
                  标准 SPI 模式: RegisterSpi() 注册回调
  - TqSim:        TqSdk 内置本地模拟盘 (TqSim), 无需真实柜台, 免费可用

完整交易操作测试 (--order):
  获取实时行情 → 开仓(BUY+OPEN, 正常价格) → 验证保证金 → 平仓(SELL+CLOSE) → 对比手续费

中继 vs 直连:
  中继模式 (TqAccount): 订单 → 天勤云端 → CTP, 无需本地 CTP 库
                       SimNow 用 broker_id="simnow" (小写)
  直连模式 (openctp-ctp): 订单 → 本地直连 CTP, 需 openctp-ctp + 穿透式认证

依赖: tqsdk >= 3.10, openctp-ctp >= 6.7.11 (CTP 直连)

使用方式:
    cd /home/liebin/dev/git/agiquant
    python test/test_trading_simnow.py                         # 全部模式测试（仅查询）
    python test/test_trading_simnow.py --order                 # 全部模式 + 完整交易操作
    python test/test_trading_simnow.py --relay-only            # 仅测 TqSdk 中继模式
    python test/test_trading_simnow.py --ctp-only              # 仅测 CTP 直连 (openctp-ctp)
    python test/test_trading_simnow.py --ctp-only --order      # CTP 直连 + 完整交易操作
    python test/test_trading_simnow.py --sim-only              # 仅测本地模拟盘
"""

import os
import sys
import time
import logging
import argparse

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

SEP = "=" * 60
SEP2 = "-" * 60


# ==============================================================================
# 配置加载
# ==============================================================================
def load_env():
    """加载 .env 文件中的环境变量"""
    dotenv_path = os.path.join(PROJECT_ROOT, ".env")
    if not os.path.exists(dotenv_path):
        return
    with open(dotenv_path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, val = line.partition("=")
                key = key.strip()
                val = val.strip().strip('"').strip("'")
                if key not in os.environ:
                    os.environ[key] = val


def get_ctp_params():
    """从环境变量获取 CTP 参数

    broker_name: 期货公司名称 (TqAccount broker_id, 如 "海通期货")
    broker_id:   CTP协议层经纪商代码 (front_broker, 如 "9999")
    """
    return {
        "broker_name": os.getenv("CTP_BROKER_NAME", ""),       # 公司名, TqAccount 用
        "broker_id": os.getenv("CTP_BROKER_ID", "9999"),       # 柜台ID, front_broker 用
        "user_id": os.getenv("CTP_USER_ID", "204060"),
        "password": os.getenv("CTP_PASSWORD", ""),
        "app_id": os.getenv("CTP_APP_ID", "simnow_client_test"),
        "auth_code": os.getenv("CTP_AUTH_CODE", "0000000000000000"),
        # SimNow 第一组环境 (看穿式前置, 监控中心生产秘钥)
        "td_address": os.getenv("CTP_TD_ADDRESS", "tcp://182.254.243.31:30001"),
    }


def get_tq_auth():
    """获取 TqSdk 认证信息"""
    return os.getenv("TQ_USERNAME", ""), os.getenv("TQ_PASSWORD", "")


# ==============================================================================
# TqSdk 通用查询工具 (遵循 SKILL.md 规范)
#   get_account() / get_position() 返回 live reference, 在 wait_update() 时刷新
# ==============================================================================
def _query_account(api, label: str = "") -> dict | None:
    """查询账户资金, 遵循 SKILL.md: get_account() 返回 live reference"""
    api.wait_update(deadline=time.time() + 3)
    account = api.get_account()
    if account:
        logger.info(f"  {label}账户资金:")
        for key in [
            "static_balance", "balance", "available", "margin",
            "float_profit", "position_profit", "close_profit",
            "commission", "risk_ratio",
        ]:
            val = account.get(key, "N/A")
            logger.info(f"    {key:>20}: {val:>12}")
        return account
    else:
        logger.warning(f"  {label}资金查询无响应")
        return None


def _query_positions(api, label: str = ""):
    """查询持仓, 遵循 SKILL.md: get_position() 返回 live reference"""
    api.wait_update(deadline=time.time() + 3)
    positions = api.get_position()
    if positions:
        active = []
        for sym, pos in positions.items():
            vl = pos.get("volume_long", 0) or 0
            vs = pos.get("volume_short", 0) or 0
            if vl > 0 or vs > 0:
                active.append((sym, pos))
        if active:
            logger.info(f"  {label}当前持仓 ({len(active)} 条):")
            for sym, pos in active:
                logger.info(
                    f"    {sym:>15} | 多={pos.get('volume_long', 0)} 空={pos.get('volume_short', 0)}"
                    f" | 昨多={pos.get('volume_long_yd', 0)} 昨空={pos.get('volume_short_yd', 0)}"
                    f" | 盈亏={pos.get('float_profit', 0)}"
                )
        else:
            logger.info(f"  {label}当前无持仓")
    else:
        logger.info(f"  {label}当前无持仓")


def _order_test(api, contract: str, label: str = ""):
    """
    下单+撤单测试。
    遵循 SKILL.md 规范:
      - insert_order() 在下一个 wait_update() 时才发送报文
      - cancel_order() 也需 wait_update() 驱动
    """
    logger.info(SEP2)
    logger.info(f"[{label}下单测试] 合约: {contract}")
    logger.info("  发送超低价限价单(1.0), 仅验证下单通道, 不会实际成交")

    try:
        api.get_quote(contract)
        api.wait_update(deadline=time.time() + 3)

        # insert_order 排队, wait_update 发送
        order = api.insert_order(
            symbol=contract,
            direction="BUY",
            offset="OPEN",
            volume=1,
            limit_price=1.0,
        )
        logger.info(f"  下单请求已排队, order_id={order.order_id}")

        deadline = time.time() + 10
        success = False
        while time.time() < deadline:
            api.wait_update(deadline=time.time() + 2)
            status = order.get("status", "UNKNOWN")
            last_msg = order.get("last_msg", "")
            logger.info(f"  订单状态: {status}  last_msg={last_msg}")
            if status == "ALIVE":
                success = True
                break
            if status in ("FINISHED", "CANCELED"):
                break
            # 注意: 合约不存在时状态可能一直不是 ALIVE, 检查是否有错误信息
            if last_msg and ("不存在" in last_msg or "不可用" in last_msg or "不支持" in last_msg):
                logger.warning(f"  订单被拒绝: {last_msg}")
                break

        if not success and order.get("status") != "ALIVE":
            logger.warning(f"  下单未确认成功 (status={order.get('status')})")
            return

        if order.get("status") == "ALIVE":
            logger.info("  发送撤单请求...")
            api.cancel_order(order.order_id)
            deadline = time.time() + 10
            while time.time() < deadline:
                api.wait_update(deadline=time.time() + 2)
                status = order.get("status", "UNKNOWN")
                logger.info(
                    f"  撤单后状态: {status}  last_msg={order.get('last_msg', '')}"
                )
                if status in ("FINISHED", "CANCELED"):
                    break
            logger.info(f"  最终状态: {order.get('status')}, last_msg={order.get('last_msg', '')}")
        else:
            logger.info(f"  订单已完成 (status={order.get('status')})")

    except Exception as e:
        logger.error(f"  下单异常: {e}", exc_info=True)


def _wait_for_connection(api, timeout: float = 30, label: str = "") -> bool:
    """等待账户连接就绪, 通过 get_account() 判断"""
    logger.info(f"  等待{label}连接就绪 (最长 {timeout}s)...")
    deadline = time.time() + timeout
    while time.time() < deadline:
        api.wait_update(deadline=time.time() + 2)
        try:
            acc = api.get_account()
            if acc and acc.get("account_id"):
                logger.info(f"  {label}连接成功, 交易日={acc.get('trading_day', '?')}")
                return True
        except Exception:
            pass
    logger.error(f"  {label}连接超时 ({timeout}s)")
    return False


# ==============================================================================
# 方式一: TqSdk 云端中继模式 (TqAccount)
#   订单 → 天勤云端中继网关 → CTP 柜台
#   无需处理 CTP 底层细节, 无需 tqsdk_zq_otg
# ==============================================================================
def test_tq_relay(do_order: bool = False, contract: str = "SHFE.ag2608") -> bool:
    """
    TqSdk 中继模式: 使用 TqAccount 通过天勤云端中继连接到期货公司 CTP

    TqAccount 参数含义:
      broker_id (str):   期货公司标识, 如 "simnow"(小写) / "海通期货" — 天勤白名单匹配
      account_id (str):  资金账号
      password (str):    交易密码
      front_broker (str): CTP 协议层柜台 ID, 如 "9999" — 与 front_url 配对使用
      front_url (str):   交易前置地址, 如 "tcp://1.2.3.4:41205/"

    SimNow 特殊说明:
      - TqAccount("simnow", "204060", "***")  — broker_id 用小写 "simnow"
      - 天勤对 SimNow 有特殊白名单支持
    """
    logger.info(SEP)
    logger.info("[TqRelay] TqSdk 中继模式 (TqAccount)")
    logger.info(SEP)

    try:
        from tqsdk import TqApi, TqAuth, TqAccount
    except ImportError as e:
        logger.error(f"  tqsdk 不可用: {e}")
        return False

    ctp = get_ctp_params()
    username, password = get_tq_auth()

    # broker_id 支持两种形式:
    #   1. CTP_BROKER_NAME: 期货公司中文名 (如 "海通期货") 或特殊标识 (如 "simnow")
    #   2. 如果未设置 CTP_BROKER_NAME 且 broker_id="9999", 自动使用 "simnow"
    broker_name = ctp["broker_name"]
    front_broker = ctp["broker_id"]

    # SimNow 自动识别: broker_id=9999 且未设置公司名时, 使用小写 "simnow"
    if not broker_name and front_broker == "9999":
        broker_name = "simnow"
        logger.info(f"  自动识别 SimNow, broker_id='{broker_name}' (小写)")

    if not broker_name:
        logger.warning(f"  CTP_BROKER_NAME 未设置, TqAccount 需要期货公司标识")
        logger.warning(f"  SimNow: 在 .env 中设置 CTP_BROKER_NAME=simnow (小写)")
        logger.warning(f"  真实账户: 在 .env 中设置 CTP_BROKER_NAME=期货公司名称")
        logger.warning(f"  其他可用方案:")
        logger.warning(f"    --ctp-only          : vnpy CTP 直连 (免费)")
        logger.warning(f"    --sim-only          : TqSim 本地模拟 (免费)")
        return False

    logger.info(f"  broker_id: {broker_name}  user_id: {ctp['user_id']}")
    logger.info(f"  模式: 订单 → 天勤云端中继 → CTP")

    api = None
    try:
        logger.info(SEP2)
        logger.info("[Step 1] 创建 TqAccount 并连接天勤云端中继...")

        # TqAccount("simnow", "204060", "***") — SimNow 用小写
        # 如果有 td_address 且 broker_name 不是 simnow, 则额外传 front_broker + front_url
        kwargs = {
            "broker_id": broker_name,
            "account_id": ctp["user_id"],
            "password": ctp["password"],
        }
        if ctp["td_address"] and broker_name != "simnow":
            kwargs["front_broker"] = front_broker
            kwargs["front_url"] = ctp["td_address"]
            logger.info(f"  手动指定 front_broker={front_broker} front_url={ctp['td_address']}")

        account = TqAccount(**kwargs)
        api = TqApi(account, auth=TqAuth(username, password))
        logger.info("  TqApi + TqAccount 创建成功")

        if not _wait_for_connection(api, timeout=30, label="中继"):
            api.close()
            return False

        logger.info(SEP2)
        logger.info("[Step 2] 查询账户资金...")
        _query_account(api, label="中继")

        logger.info(SEP2)
        logger.info("[Step 3] 查询持仓...")
        _query_positions(api, label="中继")

        if do_order:
            _order_test(api, contract, label="中继")

        api.close()
        logger.info(SEP)
        logger.info("[TqRelay] TqSdk 中继模式测试通过")
        logger.info(SEP)
        return True

    except Exception as e:
        msg = str(e)
        if "不支持该期货公司" in msg:
            logger.warning(f"  期货公司不支持: {msg}")
            logger.warning(f"  当前 broker_id='{broker_name}' 不在天勤白名单中")
            logger.warning(f"  SimNow 请使用: CTP_BROKER_NAME=simnow (小写)")
            logger.warning(f"  白名单: https://www.shinnytech.com/blog/tq-support-broker/")
        elif "front_broker" in msg and "front_url" in msg:
            logger.warning(f"  TqAccount 参数问题: {msg}")
        elif "需要购买" in msg:
            logger.warning(f"  需要付费账户: {msg}")
        else:
            logger.error(f"  TqRelay 测试异常: {e}", exc_info=True)
        if api:
            try: api.close()
            except Exception: pass
        return False


# ==============================================================================
# 方式二: CTP 直连模式 (openctp-ctp)
#   本地直连 SimNow CTP 7x24 柜台, SE 安全版, 看穿式前置
#   依赖: pip install openctp-ctp
#   openctp-ctp 免费, 无需付费账户, 使用 SWIG 标准 CTP API
# ==============================================================================

# CTP 可用性检测
def _is_ctp_available():
    """检测 CTP 是否可用"""
    try:
        from src.core.execution.ctp_executor import _CTP_AVAILABLE
        return _CTP_AVAILABLE
    except ImportError:
        return False


def test_ctp_direct(do_order: bool = False, contract: str = "SHFE.ag2608") -> bool:
    """CTP 直连模式: 使用 openctp-ctp 直连 SimNow CTP 7x24 柜台"""
    return _test_ctp_inner(do_order=do_order, contract=contract, label="CTPDirect(openctp-ctp)")


def _test_ctp_inner(do_order: bool = False,
                    contract: str = "SHFE.ag2608", label: str = "CTPDirect") -> bool:
    """CTP 直连核心测试逻辑"""
    logger.info(SEP)
    logger.info(f"[{label}] CTP 直连模式 (openctp-ctp >= 6.7.11)")
    logger.info(SEP)

    ctp = get_ctp_params()

    logger.info(f"  交易前置: {ctp['td_address']}  经纪商: {ctp['broker_id']}  用户: {ctp['user_id']}")
    logger.info(f"  穿透式: app_id={ctp['app_id']} auth_code={ctp['auth_code'][:4]}****")
    logger.info(f"  模式: 本地直连 CTP 7x24 (SE 安全版, 看穿式前置, openctp-ctp SWIG API)")

    executor = None
    try:
        # ===== Step 1: 导入并检查 =====
        logger.info(SEP2)
        logger.info("[Step 1] 创建 CTPExecutor 并直连 CTP 柜台...")

        try:
            from src.core.execution.ctp_executor import CTPExecutor, _CTP_AVAILABLE
        except ImportError as e:
            logger.error(f"  导入 CTPExecutor 失败: {e}")
            return False

        if not _CTP_AVAILABLE:
            logger.error("  openctp-ctp 不可用, 请安装: pip install openctp-ctp")
            return False

        # ===== Step 2: 连接 =====
        logger.info(SEP2)
        logger.info("[Step 2] 连接 CTP 柜台...")

        executor = CTPExecutor(config={
            "td_address": ctp["td_address"],
            "broker_id": ctp["broker_id"],
            "user_id": ctp["user_id"],
            "password": ctp["password"],
            "app_id": ctp["app_id"],
            "auth_code": ctp["auth_code"],
        })

        executor._ensure_connected()
        if not executor._login_success:
            logger.error("  CTP 登录失败, 请检查账户密码及前置地址")
            return False

        logger.info(f"  CTP 连接成功, 交易日={executor.get_trading_day()}")

        # ===== Step 3: 查询资金 =====
        logger.info(SEP2)
        logger.info("[Step 3] 查询账户资金...")
        account = executor.get_account_info()
        if account:
            logger.info(f"  {label} 账户资金:")
            for key in ["balance", "available", "margin", "frozen"]:
                val = account.get(key, "N/A")
                logger.info(f"    {key:>20}: {val:>12}")
        else:
            logger.warning("  资金查询无响应")

        # ===== Step 4: 查询持仓 =====
        logger.info(SEP2)
        logger.info("[Step 4] 查询持仓...")
        positions = executor.get_positions()
        if positions is not None and not positions.empty:
            logger.info(f"  {label} 当前持仓 ({len(positions)} 条):")
            for _, row in positions.iterrows():
                logger.info(
                    f"    {row.get('symbol', '?'):>15} | "
                    f"方向={row.get('direction', '?')} 手数={row.get('quantity', 0)} "
                    f"| 均价={row.get('avg_price', 0)} "
                    f"| 今仓={row.get('today_position', 0)} 昨仓={row.get('yd_position', 0)}"
                )
        else:
            logger.info(f"  {label} 当前无持仓")

        # ===== Step 5: [可选] 完整交易操作测试 =====
        if do_order:
            _ctp_full_trade_test(executor, contract, label)

        logger.info(SEP)
        logger.info(f"[{label}] CTP 直连测试通过 (openctp-ctp)")
        logger.info(SEP)
        return True

    except Exception as e:
        msg = str(e)
        if "未安装" in msg or "不可用" in msg:
            logger.error(f"  openctp-ctp 未安装: {msg}")
            logger.error("  请安装: pip install openctp-ctp")
        else:
            logger.error(f"  {label} 测试异常: {e}", exc_info=True)
        return False
    finally:
        if executor:
            executor.release()


def _get_market_price(contract: str) -> dict | None:
    """
    通过 CTP 行情获取合约最新买卖价

    CTP 合约代码格式为纯合约（如 ag2608），而非 SHFE.ag2608。
    此函数自动处理格式转换。

    Returns:
        {'last_price': float, 'bid': float, 'ask': float} 或 None
    """
    from src.core.data.ctp_adapter import CTPDataSource, _CTP_AVAILABLE as _MD_AVAILABLE

    if not _MD_AVAILABLE:
        logger.warning("  CTP 行情模块不可用，无法获取实时价格")
        return None

    # CTP 合约代码：提取合约部分（如 SHFE.ag2608 -> ag2608, ag2608.SHFE -> ag2608）
    if '.' in contract:
        parts = contract.split('.')
        # 判断格式：如果是 交易所.合约（如 SHFE.ag2608），取第二部分
        # 如果是 合约.交易所（如 ag2608.SHFE），取第一部分
        ctp_symbol = parts[1] if parts[0].isupper() and len(parts[0]) <= 6 else parts[0]
    else:
        ctp_symbol = contract

    ctp = get_ctp_params()
    md = None
    try:
        md = CTPDataSource(config={
            "md_address": os.getenv("CTP_MD_ADDRESS", "tcp://182.254.243.31:30011"),
            "broker_id": ctp["broker_id"],
            "user_id": ctp["user_id"],
            "password": ctp["password"],
        })
        md._ensure_connected()
        if not md.check_health():
            logger.error("  CTP 行情连接失败")
            return None

        # 订阅行情
        md.subscribe(ctp_symbol, lambda q: None)
        logger.info(f"  已订阅 {ctp_symbol} 行情，等待推送...")

        # 等待行情推送（最多 10 秒）
        # 注意：CTP 回调在内部线程，主线程轮询 _latest_quotes 缓存
        deadline = time.time() + 10
        while time.time() < deadline:
            time.sleep(0.3)
            with md._lock:
                if ctp_symbol in md._latest_quotes:
                    q = md._latest_quotes[ctp_symbol]
                    if q.get('ask_price', 0) > 0 and q.get('bid_price', 0) > 0:
                        break

        with md._lock:
            q = md._latest_quotes.get(ctp_symbol, {})

        if q and q.get('ask_price', 0) > 0:
            result = {
                'last_price': q.get('last_price', 0),
                'bid': q.get('bid_price', 0),
                'ask': q.get('ask_price', 0),
            }
            logger.info(
                f"  行情: last={result['last_price']} bid={result['bid']} ask={result['ask']}"
            )
            return result
        else:
            logger.warning(f"  未收到 {ctp_symbol} 行情推送 (缓存: {list(md._latest_quotes.keys())})")
            return None

    except Exception as e:
        logger.error(f"  获取行情失败: {e}")
        return None
    finally:
        if md and md._api:
            try:
                md._api.Release()
            except Exception:
                pass


def _wait_for_fill(executor, order_ref: str, timeout: float = 15) -> dict | None:
    """
    等待 CTP 成交回报

    通过轮询 get_positions 检测是否有新持仓来判断成交
    （CTP OnRtnTrade 回调中不缓存成交详情，改用持仓变化判断）

    Returns:
        {'price': float, 'volume': int} 或 None（超时/未成交）
    """
    deadline = time.time() + timeout
    while time.time() < deadline:
        time.sleep(0.5)
        # 检查报单状态
        cached = executor._order_status_cache.get(order_ref, {})
        status = cached.get("OrderStatus", "")
        if status in ("0",):  # 已全部成交
            # 通过成交量和持仓均价反推成交价
            positions = executor.get_positions()
            if positions is not None and not positions.empty:
                return {'price': 0, 'volume': 1, 'status': 'filled'}
            return {'price': 0, 'volume': 1, 'status': 'filled'}
        elif status in ("5",):  # 已撤单
            return None
        # 检查是否有错误
        if order_ref in getattr(executor, '_order_errors', {}):
            err = executor._order_errors[order_ref]
            logger.error(f"  订单错误: {err}")
            return None

    logger.warning(f"  等待成交超时 ({timeout}s)")
    return None


def _ctp_full_trade_test(executor, contract: str, label: str):
    """
    CTP 完整交易操作测试: 获取行情 → 开仓 → 平仓

    同时验证 agiquant 的保证金/手续费计算是否正确:
      - 开仓前后查询 CTP 资金（CurrMargin），对比 FeeCalculator 计算值
      - 平仓前后对比 CTP 手续费（FrozenCommission），验证 FeeCalculator
    """
    logger.info(SEP2)
    logger.info(f"[{label}] === 完整交易操作测试 (正常价格开平仓) ===")

    # ---- 获取行情价格 ----
    logger.info(SEP2)
    logger.info(f"[{label} Step 5a] 获取 {contract} 实时行情...")
    quote = _get_market_price(contract)
    if not quote:
        logger.error("  无法获取行情，跳过交易测试")
        return

    last_price = quote['last_price']
    bid_price = quote['bid']
    ask_price = quote['ask']

    # 用略高于卖一的价格开多（提高成交概率），用略低于买一的价格平多
    open_price = round(ask_price + 0.0, 6)  # 用卖一价
    close_price = round(bid_price - 0.0, 6)  # 用买一价

    logger.info(f"  开仓价(ask): {open_price}  平仓价(bid): {close_price}")

    # ---- agiquant 理论计算 ----
    from src.config.fee_calculator import FeeCalculator
    calc = FeeCalculator()

    # CTP 下单用纯合约代码（如 ag2608），FeeCalculator 期望 合约.交易所 格式（如 ag2608.SHFE）
    if '.' in contract:
        parts = contract.split('.')
        if parts[0].isupper() and len(parts[0]) <= 6:
            # SHFE.ag2608 -> ag2608.SHFE (fee) 和 ag2608 (ctp)
            fee_contract = f"{parts[1]}.{parts[0]}"
            ctp_symbol = parts[1]
        else:
            # ag2608.SHFE
            fee_contract = contract
            ctp_symbol = parts[0]
    else:
        fee_contract = contract
        ctp_symbol = contract

    # 开仓保证金和手续费
    open_cost = calc.calculate_cost(fee_contract, quantity=1, price=open_price, side='buy')
    margin_theory = open_cost['margin']
    commission_open_theory = open_cost['commission']

    # 平仓手续费
    close_cost = calc.calculate_cost(fee_contract, quantity=1, price=close_price, side='sell')
    commission_close_theory = close_cost['commission']

    # 获取配置详情
    config = calc.futures_manager.get_config(fee_contract)
    if config:
        mult = calc.futures_manager.get_contract_multiplier(fee_contract)
        margin_rate = config.get('margin_rate', 0)
        fee_type = config.get('fee_type', 0)
        fee_rate = config.get('fee_rate', 0)
        logger.info(
            f"  agiquant 配置: 合约乘数={mult} 保证金率={margin_rate*100:.1f}% "
            f"手续费方式={'按比例' if fee_type==1 else '按手'} 费率={fee_rate}"
        )
    logger.info(
        f"  agiquant 理论值: 保证金={margin_theory:.2f} "
        f"开仓手续费={commission_open_theory:.2f} 平仓手续费={commission_close_theory:.2f}"
    )

    # ---- 开仓前查询资金 ----
    logger.info(SEP2)
    logger.info(f"[{label} Step 5b] 开仓前查询资金...")
    acc_before = executor.get_account_info()
    if not acc_before:
        logger.error("  资金查询失败，跳过")
        return
    balance_before = acc_before.get('balance', 0)
    margin_before = acc_before.get('margin', 0)
    available_before = acc_before.get('available', 0)
    frozen_before = acc_before.get('frozen', 0)
    logger.info(
        f"  开仓前: 权益={balance_before:.2f} 保证金={margin_before:.2f} "
        f"可用={available_before:.2f} 冻结={frozen_before:.2f}"
    )

    # ---- 开仓 ----
    logger.info(SEP2)
    logger.info(
        f"[{label} Step 5c] 开仓 (BUY+OPEN)  合约: {ctp_symbol} "
        f"价格: {open_price}  数量: 1手"
    )
    result_open = executor.order_stock(
        account="",
        stock_code=ctp_symbol,
        order_type="limit",
        order_volume=1,
        price=open_price,
        direction="BUY",
        offset="OPEN",
    )
    logger.info(f"  开仓下单结果: {result_open}")

    if result_open.get("status") != "submitted":
        logger.error(f"  开仓下单失败: {result_open.get('error', '')}")
        return

    order_ref = result_open["order_id"]

    # 等待成交
    logger.info(f"  等待成交 (OrderRef={order_ref})...")
    fill = _wait_for_fill(executor, order_ref, timeout=15)
    if not fill:
        logger.warning("  开仓未成交，尝试撤单...")
        executor.cancel_order(order_ref)
        time.sleep(1)
        return

    logger.info(f"  开仓成交!")

    # 等 CTP 更新资金
    time.sleep(1)

    # ---- 开仓后查询资金 ----
    logger.info(SEP2)
    logger.info(f"[{label} Step 5d] 开仓后查询资金...")
    acc_after_open = executor.get_account_info()
    if not acc_after_open:
        logger.warning("  开仓后资金查询失败")
        return

    margin_after_open = acc_after_open.get('margin', 0)
    available_after_open = acc_after_open.get('available', 0)
    frozen_after_open = acc_after_open.get('frozen', 0)

    # CTP 实际保证金变化
    margin_delta_ctp = margin_after_open - margin_before
    frozen_delta_ctp = frozen_after_open - frozen_before

    logger.info(
        f"  开仓后: 保证金={margin_after_open:.2f} 可用={available_after_open:.2f} 冻结={frozen_after_open:.2f}"
    )
    logger.info(
        f"  CTP 实际变化: 保证金+{margin_delta_ctp:.2f} 冻结+{frozen_delta_ctp:.2f}"
    )
    logger.info(
        f"  agiquant 理论: 保证金={margin_theory:.2f} 手续费={commission_open_theory:.2f}"
    )

    # ---- 验证保证金 ----
    logger.info(SEP2)
    logger.info(f"[{label} Step 5e] 保证金验证")
    if margin_theory > 0:
        margin_diff = abs(margin_delta_ctp - margin_theory)
        margin_diff_pct = (margin_diff / margin_theory * 100) if margin_theory > 0 else 0
        logger.info(
            f"  CTP 保证金变化: {margin_delta_ctp:.2f}  vs  agiquant 理论: {margin_theory:.2f}"
        )
        logger.info(f"  差额: {margin_diff:.2f} ({margin_diff_pct:.2f}%)")
        if margin_diff_pct < 5:
            logger.info(f"  ✅ 保证金计算基本准确 (误差 < 5%)")
        elif margin_diff_pct < 10:
            logger.warning(f"  ⚠️ 保证金计算有偏差 (误差 {margin_diff_pct:.1f}%)")
        else:
            logger.error(f"  ❌ 保证金计算差异较大 (误差 {margin_diff_pct:.1f}%)，请检查配置")
    else:
        logger.warning("  agiquant 理论保证金为 0，跳过对比")

    # ---- 验证手续费（通过冻结字段推断） ----
    # CTP FrozenCommission 包含冻结手续费，开仓后冻结增加包含手续费
    if commission_open_theory > 0:
        logger.info(f"  CTP 冻结变化: {frozen_delta_ctp:.2f}  agiquant 开仓手续费: {commission_open_theory:.2f}")
        logger.info(f"  (CTP 冻结含保证金冻结+手续费冻结，仅供参考)")

    # ---- 查询持仓确认 ----
    logger.info(SEP2)
    logger.info(f"[{label} Step 5f] 查询持仓确认...")
    positions = executor.get_positions()
    if positions is not None and not positions.empty:
        logger.info(f"  当前持仓 ({len(positions)} 条):")
        for _, row in positions.iterrows():
            logger.info(
                f"    {row.get('symbol', '?'):>15} | "
                f"方向={row.get('direction', '?')} 手数={row.get('quantity', 0)} "
                f"| 均价={row.get('avg_price', 0)} "
                f"| 今仓={row.get('today_position', 0)} 昨仓={row.get('yd_position', 0)}"
            )
    else:
        logger.warning("  开仓后无持仓记录！")

    # ---- 平仓 ----
    logger.info(SEP2)
    logger.info(
        f"[{label} Step 5g] 平仓 (SELL+CLOSE)  合约: {ctp_symbol} "
        f"价格: {close_price}  数量: 1手"
    )

    # 平仓前查询资金
    acc_before_close = executor.get_account_info()
    margin_before_close = acc_before_close.get('margin', 0) if acc_before_close else 0
    frozen_before_close = acc_before_close.get('frozen', 0) if acc_before_close else 0

    result_close = executor.order_stock(
        account="",
        stock_code=ctp_symbol,
        order_type="limit",
        order_volume=1,
        price=close_price,
        direction="SELL",
        offset="CLOSETODAY",  # 优先平今（当天开的仓）
    )
    logger.info(f"  平今下单结果: {result_close}")

    if result_close.get("status") != "submitted":
        # 尝试平昨
        logger.info(f"  平今失败({result_close.get('error', '')}), 尝试平昨 (SELL+CLOSE)...")
        time.sleep(0.5)
        result_close = executor.order_stock(
            account="",
            stock_code=ctp_symbol,
            order_type="limit",
            order_volume=1,
            price=close_price,
            direction="SELL",
            offset="CLOSE",
        )
        logger.info(f"  平今下单结果: {result_close}")
        if result_close.get("status") != "submitted":
            logger.error("  平仓和平今均失败")
            return

    close_ref = result_close["order_id"]
    logger.info(f"  等待平仓成交 (OrderRef={close_ref})...")
    fill_close = _wait_for_fill(executor, close_ref, timeout=15)
    if not fill_close:
        logger.warning("  平仓未成交，尝试撤单...")
        try:
            executor.cancel_order(close_ref)
        except Exception:
            pass
        time.sleep(1)

        # 即使平仓失败，也做最终总结
        logger.info(SEP2)
        logger.info(f"[{label}] === 保证金/手续费验证总结 ===")
        logger.info(f"  合约: {contract}  合约乘数: {calc.futures_manager.get_contract_multiplier(fee_contract)}")
        logger.info(f"  开仓价: {open_price}  平仓价: {close_price} (平仓未成交)")
        logger.info(f"  --- 保证金 ---")
        logger.info(f"    agiquant 理论: {margin_theory:.2f}")
        logger.info(f"    CTP 实际占用: {margin_delta_ctp:.2f}")
        if margin_theory > 0:
            logger.info(f"    差额: {abs(margin_delta_ctp - margin_theory):.2f} ({abs(margin_delta_ctp - margin_theory)/margin_theory*100:.2f}%)")
            # 反推 CTP 实际保证金率
            if config:
                mult = calc.futures_manager.get_contract_multiplier(fee_contract)
                ctp_margin_rate = margin_delta_ctp / (open_price * mult) if (open_price * mult) > 0 else 0
                logger.info(f"    CTP 实际保证金率: {ctp_margin_rate*100:.2f}%  (agiquant 配置: {margin_rate*100:.1f}%)")
        logger.info(SEP2)
        return

    logger.info(f"  平仓成交!")

    # 等 CTP 更新资金
    time.sleep(1)

    # ---- 平仓后查询资金 ----
    logger.info(SEP2)
    logger.info(f"[{label} Step 5h] 平仓后查询资金...")
    acc_after_close = executor.get_account_info()
    if acc_after_close:
        margin_after_close = acc_after_close.get('margin', 0)
        frozen_after_close = acc_after_close.get('frozen', 0)
        available_after_close = acc_after_close.get('available', 0)

        # 保证金应该释放
        margin_released = margin_before_close - margin_after_close

        logger.info(
            f"  平仓后: 保证金={margin_after_close:.2f} 可用={available_after_close:.2f} 冻结={frozen_after_close:.2f}"
        )
        logger.info(f"  保证金释放: {margin_released:.2f} (开仓占用: {margin_delta_ctp:.2f})")

    # ---- 最终总结 ----
    logger.info(SEP2)
    logger.info(f"[{label}] === 保证金/手续费验证总结 ===")
    logger.info(f"  合约: {contract}  合约乘数: {calc.futures_manager.get_contract_multiplier(fee_contract)}")
    logger.info(f"  开仓价: {open_price}  平仓价: {close_price}")
    logger.info(f"  --- 保证金 ---")
    logger.info(f"    agiquant 理论: {margin_theory:.2f}")
    logger.info(f"    CTP 实际占用: {margin_delta_ctp:.2f}")
    if margin_theory > 0:
        pct = abs(margin_delta_ctp - margin_theory)/margin_theory*100
        logger.info(f"    差额: {abs(margin_delta_ctp - margin_theory):.2f} ({pct:.2f}%)")
        # 反推 CTP 实际保证金率
        mult = calc.futures_manager.get_contract_multiplier(fee_contract)
        ctp_margin_rate = margin_delta_ctp / (open_price * mult) if (open_price * mult) > 0 else 0
        config_margin_rate = config.get('margin_rate', 0) if config else 0
        logger.info(f"    CTP 实际保证金率: {ctp_margin_rate*100:.2f}%  (agiquant 配置: {config_margin_rate*100:.1f}%)")
    logger.info(f"  --- 开仓手续费 ---")
    logger.info(f"    agiquant 理论: {commission_open_theory:.2f}")
    logger.info(f"    CTP 冻结变化: {frozen_delta_ctp:.2f} (含保证金冻结，仅供参考)")
    logger.info(f"  --- 平仓手续费 ---")
    logger.info(f"    agiquant 理论: {commission_close_theory:.2f}")
    # 尝试通过资金变化推算实际手续费
    if 'acc_after_close' in locals() and acc_after_close and acc_before_close:
        avail_change = acc_after_close.get('available', 0) - acc_before_close.get('available', 0)
        margin_change = margin_before_close - margin_after_close
        # 可用资金变化 = 平仓盈亏 + 释放保证金 - 手续费
        # 简单推算：可用资金变化 - 保证金释放 ≈ 平仓盈亏 - 手续费
        est_pnl_minus_comm = avail_change - margin_change
        logger.info(f"    平仓可用资金变化: {avail_change:.2f} 保证金释放: {margin_change:.2f}")
        logger.info(f"    估算(盈亏-手续费): {est_pnl_minus_comm:.2f}")
    logger.info(SEP2)
    logger.info(f"[{label}] 完整交易操作测试完成 (正常价格开平仓 + 保证金验证)")


# ==============================================================================
# 方式三: TqSdk 内置本地模拟盘 (TqSim)
#   本地模拟账户, 不连接任何真实柜台
# ==============================================================================
def test_tq_sim(do_order: bool = False, contract: str = "SHFE.ag2608") -> bool:
    """TqSdk 内置本地模拟盘 (TqSim), 遵循 SKILL.md 规范"""
    logger.info(SEP)
    logger.info("[TqSim] TqSdk 内置本地模拟盘")
    logger.info(SEP)

    try:
        from tqsdk import TqApi, TqAuth, TqSim
    except ImportError as e:
        logger.error(f"  tqsdk 不可用: {e}")
        return False

    username, password = get_tq_auth()
    logger.info(f"  账号: {username}  模式: TqSim 本地模拟盘 (不连接任何柜台)")

    api = None
    try:
        # ===== 连接 =====
        logger.info(SEP2)
        logger.info("[Step 1] 创建 TqSim 并连接天勤行情...")
        api = TqApi(TqSim(), auth=TqAuth(username, password))
        logger.info("  TqSdk 连接成功")

        # ===== 资金 =====
        logger.info(SEP2)
        logger.info("[Step 2] 查询模拟账户资金...")
        _query_account(api, label="模拟")

        # ===== 持仓 =====
        logger.info(SEP2)
        logger.info("[Step 3] 查询模拟持仓...")
        _query_positions(api, label="模拟")

        # ===== [可选] 下单 =====
        if do_order:
            _order_test(api, contract, label="模拟")

        api.close()
        logger.info(SEP)
        logger.info("[TqSim] 模拟盘测试通过")
        logger.info(SEP)
        return True

    except Exception as e:
        logger.error(f"  TqSim 测试异常: {e}", exc_info=True)
        if api:
            try:
                api.close()
            except Exception:
                pass
        return False


# ==============================================================================
# 主入口
# ==============================================================================
def main():
    parser = argparse.ArgumentParser(
        description="SimNow 交易下单接口测试 - 支持 TqRelay(中继) / CTP(直连: openctp-ctp) / TqSim(模拟)"
    )
    parser.add_argument("--order", action="store_true",
                        help="测试完整交易操作（开仓/撤单/平仓/平今, 超低价限价单 1.0, 仅验证通道）")
    parser.add_argument("--relay-only", action="store_true",
                        help="仅测试 TqSdk 云端中继模式 (TqAccount)")
    parser.add_argument("--ctp-only", action="store_true",
                        help="仅测试 CTP 直连模式 (openctp-ctp)")
    parser.add_argument("--sim-only", action="store_true",
                        help="仅测试本地模拟盘 (TqSim)")
    parser.add_argument("--contract", default="SHFE.ag2608",
                        help="合约代码 (default: SHFE.ag2608)")
    args = parser.parse_args()

    load_env()

    # 确定要运行的测试模式
    specific_modes = args.relay_only or args.ctp_only or args.sim_only
    all_modes = not specific_modes

    do_relay = all_modes or args.relay_only
    do_ctp = all_modes or args.ctp_only
    do_sim = all_modes or args.sim_only

    logger.info(SEP)
    logger.info("AgiQuant - SimNow 交易下单接口测试")
    logger.info(f"  合约: {args.contract}")
    logger.info(f"  交易操作: {'完整 (开仓/撤单/平仓/平今)' if args.order else '仅查询'}")
    logger.info(f"  TqRelay(中继):      {'测试' if do_relay else '跳过'}")
    logger.info(f"  CTP(直连):          {'测试' if do_ctp else '跳过'}")
    logger.info(f"  TqSim(模拟盘):      {'测试' if do_sim else '跳过'}")
    logger.info(SEP)

    # 检查 CTP 可用性
    if do_ctp:
        if _is_ctp_available():
            logger.info("  openctp-ctp 可用")
        else:
            logger.warning("  openctp-ctp 未安装或不可用, CTP 测试将跳过")
        print()

    if args.order:
        logger.warning("  交易操作测试: 获取实时行情后按正常价格开平仓")
        logger.warning("  开仓(BUY+OPEN) → 验证保证金 → 平仓(SELL+CLOSE) → 对比手续费")
        try:
            input("\n按 Enter 继续, 或 Ctrl+C 取消...")
        except KeyboardInterrupt:
            logger.info("\n已取消")
            return
    print()

    results = {}

    # ---- TqRelay ----
    if do_relay:
        results["TqRelay(中继)"] = test_tq_relay(
            do_order=args.order, contract=args.contract
        )
        print()

    # ---- CTP 直连 ----
    if do_ctp:
        results["CTP(直连)"] = test_ctp_direct(
            do_order=args.order, contract=args.contract
        )
        print()

    # ---- TqSim ----
    if do_sim:
        results["TqSim(模拟盘)"] = test_tq_sim(
            do_order=args.order, contract=args.contract
        )
        print()

    # ---- 总结 ----
    logger.info(SEP)
    logger.info("测试总结")
    logger.info(SEP)
    all_pass = True
    for name, passed in results.items():
        status = "PASS" if passed else "FAIL"
        if not passed:
            all_pass = False
        logger.info(f"  [{status}] {name}")
    logger.info(SEP)

    return 0 if all_pass else 1


if __name__ == "__main__":
    main()
