#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/cli/main.py

"""
AgiQuant CLI 命令行工具入口

用法:
    python -m src.cli kline --symbol rb2510.SHFE --start 2025-01-01
    python -m src.cli kline --symbols 000001.SZ,600000.SH --frequency 1d -n 5
    python -m src.cli kline --symbol 000001.SZ --frequency 5m
    python -m src.cli intraday --symbol 000001.SZ
    python -m src.cli quote --symbols AU2506.SHFE,rb2510.SHFE
    python -m src.cli backtest --strategy s01_trend_follow --symbol rb2510.SHFE
    python -m src.cli backtest --list

设计原则：
- 不依赖 Web 服务（FastAPI/uvicorn），纯 CLI 独立运行
- 日线K线数据从本地CSV文件加载，其他频率通过外部接口获取
- 策略回测使用项目自带的回测引擎
"""

import argparse
import os
import sys


def _setup_env():
    """在导入任何项目模块前设置必要的环境变量"""
    os.environ.setdefault("AITRADING_MASTER_KEY", "cli-mode-key")
    os.environ.setdefault("ENABLE_HEALTH_CHECK", "0")
    os.environ.setdefault("JWT_SECRET", "cli-mode-secret-not-for-production")
    os.environ.setdefault("DATABASE_URL", "sqlite:///data/agiquant.db")
    # 确保项目根目录在 sys.path 中
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)


# 所有可用的 K 线周期
ALL_FREQUENCIES = ["1m", "3m", "5m", "15m", "30m", "45m",
                   "1h", "2h", "4h", "6h", "12h",
                   "1d", "1w", "1M"]

# 分时图可用的周期
INTRADAY_PERIODS = ["1", "5", "15", "30", "60"]


def main():
    """CLI 主入口"""
    _setup_env()

    parser = argparse.ArgumentParser(
        prog="agiquant",
        description="AgiQuant 量化交易系统 CLI 工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  agiquant kline --symbol rb2510.SHFE -n 10             查询最近10条日K线
  agiquant kline --symbols 000001.SZ,600000.SH -n 5     批量查询多品种日K线
  agiquant kline --symbol 000001.SZ --frequency 5m      查询5分钟K线（通过外部接口）
  agiquant intraday --symbol 000001.SZ                   查询分时图行情数据
  agiquant intraday --symbol 000001.SZ --period 5       查询5分钟频分时图
  agiquant quote --symbols AU2506.SHFE,rb2510.SHFE     查询多品种实时行情
  agiquant backtest --list                               列出所有内置策略
  agiquant backtest --strategy s01_trend_follow          运行策略回测
           --symbol rb2510.SHFE --capital 500000
        """,
    )
    subparsers = parser.add_subparsers(dest="command", help="可用子命令")

    # ==================== K线数据查询 ====================
    kline_p = subparsers.add_parser("kline", help="K线历史数据查询（本地日线/外部分钟线）",
                                     formatter_class=argparse.RawDescriptionHelpFormatter,
                                     epilog="示例:\n  agiquant kline --symbol rb2510.SHFE -n 5\n  agiquant kline --symbols 000001.SZ,600000.SH -n 5\n  agiquant kline --symbol 000001.SZ --frequency 5m -n 10\n  agiquant kline --symbol 000001.SZ --start 2025-01-01 --format json")

    # --symbol 和 --symbols 互斥组
    sym_group = kline_p.add_mutually_exclusive_group(required=True)
    sym_group.add_argument("--symbol", "-s", metavar="CODE",
                           help="单品种代码，如 rb2510.SHFE、000001.SZ、IF2506.CFFEX")
    sym_group.add_argument("--symbols", metavar="S1,S2,...",
                           help="批量品种代码，逗号分隔，如 000001.SZ,600000.SH,rb2510.SHFE")

    kline_p.add_argument("--frequency", "-f", default="1d", metavar="FREQ",
                         choices=ALL_FREQUENCIES,
                         help="K线周期（默认 1d）。日线走本地CSV，分钟/小时线走外部接口")
    kline_p.add_argument("--start", metavar="DATE",
                        help="开始日期。支持多种格式: yyyyMMdd(默认), "
                             "yyyy-MM-dd, yyyy/MM/dd, yyyy.MM.dd, yyyyMMddHHMMSS 等")
    kline_p.add_argument("--end", metavar="DATE",
                         help="结束日期，格式同 --start")
    kline_p.add_argument("--limit", "-n", type=int, metavar="N",
                         help="限制显示行数（取最近N条）")
    kline_p.add_argument("--format", choices=["table", "json", "csv"], default="table",
                         help="输出格式（默认 table）")
    kline_p.add_argument("--head", type=int, metavar="N", help="仅显示前N行")
    kline_p.add_argument("--tail", type=int, metavar="N", help="仅显示后N行")
    kline_p.add_argument("--fields", metavar="FLDS",
                         help="指定输出字段，逗号分隔。可用: datetime,open,high,low,close,"
                              "volume,amount,open_interest,turnover_rate,change_rate等")

    # ==================== 分时图数据查询 ====================
    intraday_p = subparsers.add_parser("intraday", help="分时图行情数据查询（通过 akshare）",
                                        formatter_class=argparse.RawDescriptionHelpFormatter,
                                        epilog="示例:\n  agiquant intraday --symbol 000001.SZ\n  agiquant intraday --symbol 000001.SZ --period 5\n  agiquant intraday --symbol sh600519 --format json")
    intraday_p.add_argument("--symbol", "-s", required=True, metavar="CODE",
                            help="品种代码，如 000001.SZ、sh600519、600000.SH")
    intraday_p.add_argument("--period", "-p", default="1", metavar="PERIOD",
                            choices=INTRADAY_PERIODS,
                            help="分时周期（默认 1 分钟），支持 1/5/15/30/60")
    intraday_p.add_argument("--format", choices=["table", "json"], default="table",
                            help="输出格式（默认 table）")
    intraday_p.add_argument("--limit", "-n", type=int, metavar="N",
                            help="限制显示行数（取最后N条）")

    # ==================== 实时行情查询 ====================
    quote_p = subparsers.add_parser("quote", help="实时行情查询（新浪/腾讯）",
                                     formatter_class=argparse.RawDescriptionHelpFormatter,
                                     epilog="示例:\n  agiquant quote --symbols AU2506.SHFE\n  agiquant quote --symbols 000001.SZ,600000.SH")
    quote_p.add_argument("--symbols", "-s", required=True, metavar="S1,S2,...",
                         help="品种代码，逗号分隔，如 AU2506.SHFE,rb2510.SHFE")
    quote_p.add_argument("--format", choices=["table", "json"], default="table",
                         help="输出格式（默认 table）")

    # ==================== 策略回测 ====================
    bt_p = subparsers.add_parser("backtest", help="内置策略回测分析",
                                  formatter_class=argparse.RawDescriptionHelpFormatter,
                                  epilog="示例:\n  agiquant backtest --list\n  agiquant backtest --strategy s01_trend_follow --symbol rb2510.SHFE\n  agiquant backtest --strategy s01 --symbol rb00.SHFE --capital 500000 --compare")
    bt_p.add_argument("--strategy", metavar="ID", help="策略ID，如 s01_trend_follow 或简写 s01")
    bt_p.add_argument("--symbol", "-s", metavar="CODE", help="品种代码")
    bt_p.add_argument("--start", metavar="DATE",
                      help="回测开始日期。支持多种格式: yyyyMMdd(默认), "
                           "yyyy-MM-dd, yyyy/MM/dd, yyyy.MM.dd 等")
    bt_p.add_argument("--end", metavar="DATE",
                      help="回测结束日期，格式同 --start")
    bt_p.add_argument("--frequency", "-f", default="1d", metavar="FREQ",
                      choices=["1d", "1h", "1m", "5m", "15m", "30m"],
                      help="K线周期（默认 1d）")
    bt_p.add_argument("--capital", "-c", type=float, default=100000.0, metavar="AMT",
                      help="初始资金（默认 100000）")
    bt_p.add_argument("--params", metavar="JSON",
                      help='策略参数JSON，如 \'{"fast_ma":10,"slow_ma":30}\'')
    bt_p.add_argument("--list", action="store_true", help="列出所有可用内置策略")
    bt_p.add_argument("--compare", action="store_true",
                      help="对比所有内置策略在同一品种上的表现")
    bt_p.add_argument("--format", choices=["table", "json"], default="table",
                      help="输出格式（默认 table）")
    bt_p.add_argument("--signals", action="store_true", help="显示详细交易信号列表")

    # ==================== 数据下载与更新 ====================
    data_p = subparsers.add_parser(
        "data",
        help="本地K线数据下载与更新（手工执行定时任务）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""示例:
  agiquant data                          全量更新（默认）
  agiquant data --task check             检查本地数据状态
  agiquant data --task morning           早间更新
  agiquant data --task evening           晚间更新
  agiquant data --task future_kline      期货日线下载
  agiquant data --task equity            除权除息更新
  agiquant data --task main_future       主力合约更新
  agiquant data --task stock_kline       股票历史K线
  agiquant data --task stock_kline --market sse            仅下载上交所
  agiquant data --task stock_kline --type fund              仅下载基金
  agiquant data --task stock_kline --market szse --type stock  深交所股票
  agiquant data --task zs_kline          指数历史K线
  agiquant data --task today_stock       今日股票K线
  agiquant data --task today_zs          今日指数K线
  agiquant data --task convert           转换K线数据
        """,
    )
    data_p.add_argument(
        "--task", "-t",
        choices=[
            "all", "check", "morning", "evening",
            "future_kline", "equity", "main_future",
            "stock_kline", "zs_kline", "today_stock", "today_zs",
            "convert",
        ],
        default="all",
        help="要执行的任务类型（默认: all）",
    )
    data_p.add_argument(
        "--prefix", "-p",
        metavar="PREFIX",
        default=None,
        help="仅用于 equity 任务：只更新指定前缀的证券代码（如 600、000、30）。"
             "支持逗号分隔多个前缀（如 600,000,30）",
    )
    data_p.add_argument(
        "--market", "-m",
        metavar="MARKET",
        choices=['sse', 'szse', 'bse'],
        default=None,
        help="仅用于 stock_kline 任务：只下载指定证券交易所的股票/基金。"
             "交易所根据代码前缀判断（60/68/50/51/52/53/56/58=上交所, "
             "00/30/15/16=深交所, 92/82=北交所）。不指定则处理全部",
    )
    data_p.add_argument(
        "--type",
        metavar="ASSET_TYPE",
        choices=['stock', 'fund'],
        default=None,
        help="仅用于 stock_kline 任务：只下载股票或只下载基金。"
             "根据代码前缀判断（00/30/60/68/92/83/87/43=股票, "
             "15/16/50/51/52/53/56/58/82=基金）。不指定则全部下载",
    )
    data_p.add_argument(
        "--exchange", "-e",
        metavar="EXCHANGE",
        choices=['dce', 'czce', 'shfe', 'ine', 'cffex', 'gfex'],
        default=None,
        help="仅用于 future_kline / convert 任务：只处理指定交易所（如 dce、czce）。"
             "不指定则处理全部期货交易所",
    )

    # ==================== 解析并分发 ====================
    args = parser.parse_args()

    if args.command == "kline":
        from src.cli.commands.kline import cmd_kline
        cmd_kline(args)
    elif args.command == "intraday":
        from src.cli.commands.kline import cmd_intraday
        cmd_intraday(args)
    elif args.command == "quote":
        from src.cli.commands.quote import cmd_quote
        cmd_quote(args)
    elif args.command == "backtest":
        from src.cli.commands.backtest import cmd_backtest
        cmd_backtest(args)
    elif args.command == "data":
        from src.cli.commands.data_update import cmd_data
        cmd_data(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
