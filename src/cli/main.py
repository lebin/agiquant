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

设计原则：
- 不依赖 Web 服务（FastAPI/uvicorn），纯 CLI 独立运行
- 日线K线数据从本地CSV文件加载，其他频率通过外部接口获取
"""

import argparse
import os
import sys


def _setup_env():
    """在导入任何项目模块前设置必要的环境变量"""
    os.environ.setdefault("AITRADING_MASTER_KEY", "cli-mode-key")
    os.environ.setdefault("ENABLE_HEALTH_CHECK", "0")
    os.environ.setdefault("JWT_SECRET", "cli-mode-secret-not-for-production")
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

    # ==================== 策略回测 ====================
    bt_p = subparsers.add_parser(
        "backtest",
        help="V9.5策略回测（事件驱动引擎 + 风控管道）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""示例:
  agiquant backtest --strategy s_v95_long_rule1_support --symbol rb2501 --start 2025-01-01 --end 2025-12-31
  agiquant backtest --strategy s_v95_short_rule1_resistance --symbol IF2506 --start 2025-06-01 --end 2025-06-30
  agiquant backtest --strategy s_v95_long_rule2_trend --symbol jm2509 --capital 500000
  agiquant backtest --list                                     列出所有可用V9.5策略
        """,
    )
    bt_p.add_argument("--strategy", "-st", metavar="STRATEGY_ID",
                      help="V9.5策略ID（如 s_v95_long_rule1_support）")
    bt_p.add_argument("--symbol", "-s", metavar="CODE",
                      help="品种代码（如 rb2501, IF2506, jm2509）")
    bt_p.add_argument("--start", metavar="YYYY-MM-DD",
                      help="回测开始日期")
    bt_p.add_argument("--end", metavar="YYYY-MM-DD",
                      help="回测结束日期")
    bt_p.add_argument("--capital", "-c", type=float, default=100000,
                      help="初始资金（默认 100000）")
    bt_p.add_argument("--params", metavar="JSON",
                      help="策略参数JSON字符串，如 '{\"stop_loss_gann_points\": 3}'")
    bt_p.add_argument("--list", "-l", action="store_true",
                      help="列出所有可用V9.5策略")
    bt_p.add_argument("--chart", metavar="TASK_ID",
                      help="生成指定回测任务的净值曲线图")
    bt_p.add_argument("-o", "--output", metavar="PATH",
                      help="图表输出路径（默认 data/reports/{task_id}_equity.png）")
    bt_p.add_argument("--format", choices=["table", "json"], default="table",
                      help="输出格式（默认 table）")
    data_p.add_argument(
        "--task", "-t",
        choices=[
            "all", "check", "morning", "evening",
            "future_kline", "equity", "main_future",
            "stock_kline", "zs_kline", "today_stock", "today_zs",
            "convert", "convert_zs", "convert_stock"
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

    # ==================== 策略管理 ====================
    strategy_p = subparsers.add_parser(
        "strategy",
        help="策略管理（列表/启动/停止/状态）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""示例:
  agiquant strategy list                      列出所有策略
  agiquant strategy list --status running     列出运行中的策略
  agiquant strategy status <strategy_id>      查看策略状态
        """,
    )
    strategy_sub = strategy_p.add_subparsers(dest="strategy_action", help="策略操作")
    strategy_list_p = strategy_sub.add_parser("list", help="列出策略")
    strategy_list_p.add_argument("--status", choices=["running", "stopped", "paused"],
                                 help="按状态筛选")
    strategy_status_p = strategy_sub.add_parser("status", help="查看策略状态")
    strategy_status_p.add_argument("strategy_id", help="策略ID")

    # ==================== 持仓管理 ====================
    position_p = subparsers.add_parser(
        "position",
        help="持仓查询",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="示例:\n  agiquant position list\n  agiquant position list --symbol rb2510"
    )
    position_sub = position_p.add_subparsers(dest="position_action", help="持仓操作")
    position_list_p = position_sub.add_parser("list", help="列出持仓")
    position_list_p.add_argument("--symbol", "-s", help="按品种筛选")

    # ==================== 订单管理 ====================
    order_p = subparsers.add_parser(
        "order",
        help="订单查询",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="示例:\n  agiquant order list\n  agiquant order list --status filled"
    )
    order_sub = order_p.add_subparsers(dest="order_action", help="订单操作")
    order_list_p = order_sub.add_parser("list", help="列出订单")
    order_list_p.add_argument("--status", choices=["pending", "filled", "cancelled"],
                              help="按状态筛选")
    order_list_p.add_argument("-n", "--limit", type=int, default=20, help="显示条数")

    # ==================== 风控查询 ====================
    risk_p = subparsers.add_parser(
        "risk",
        help="风控状态查询",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="示例:\n  agiquant risk status\n  agiquant risk rules"
    )
    risk_sub = risk_p.add_subparsers(dest="risk_action", help="风控操作")
    risk_sub.add_parser("status", help="查看风控状态")
    risk_sub.add_parser("rules", help="列出风控规则")

    # ==================== 报表管理 ====================
    report_p = subparsers.add_parser(
        "report",
        help="报表管理（回测报告/绩效报告/交易分析）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""示例:
  agiquant report summary                        回测汇总统计
  agiquant report backtest <task_id>             查看回测报告
  agiquant report trades                         交易明细列表
  agiquant report trades --symbol rb2501         按品种筛选交易
  agiquant report performance                    账户绩效报告
        """,
    )
    report_sub = report_p.add_subparsers(dest="report_action", help="报表操作")

    # 回测汇总
    report_sub.add_parser("summary", help="回测汇总统计")

    # 回测报告
    report_backtest_p = report_sub.add_parser("backtest", help="查看回测报告")
    report_backtest_p.add_argument("task_id", help="回测任务ID")

    # 交易明细
    report_trades_p = report_sub.add_parser("trades", help="交易明细列表")
    report_trades_p.add_argument("--task-id", help="按回测任务ID筛选")
    report_trades_p.add_argument("--symbol", "-s", help="按品种筛选")
    report_trades_p.add_argument("-n", "--limit", type=int, default=20, help="显示条数")

    # 绩效报告
    report_sub.add_parser("performance", help="账户绩效报告")

    # ==================== 配置管理 ====================
    config_p = subparsers.add_parser(
        "config",
        help="系统配置管理（参数/数据源/交易所）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""示例:
  agiquant config show                           显示配置概览
  agiquant config list                           列出所有参数
  agiquant config list --category trading        按分类筛选
  agiquant config get <param_key>                获取参数值
  agiquant config set <param_key> <value>        设置参数值
  agiquant config datasource                     数据源配置
  agiquant config exchange                       交易所配置
        """,
    )
    config_sub = config_p.add_subparsers(dest="config_action", help="配置操作")

    # 配置概览
    config_sub.add_parser("show", help="显示配置概览")

    # 参数列表
    config_list_p = config_sub.add_parser("list", help="列出系统参数")
    config_list_p.add_argument("--category", "-c", help="按分类筛选")

    # 获取参数
    config_get_p = config_sub.add_parser("get", help="获取参数值")
    config_get_p.add_argument("key", help="参数名")

    # 设置参数
    config_set_p = config_sub.add_parser("set", help="设置参数值")
    config_set_p.add_argument("key", help="参数名")
    config_set_p.add_argument("value", help="参数值")

    # 数据源配置
    config_sub.add_parser("datasource", help="数据源配置")

    # 交易所配置
    config_sub.add_parser("exchange", help="交易所配置")

    # ==================== 仿真/实盘交易管理 ====================
    trade_p = subparsers.add_parser(
        "trade",
        help="仿真/实盘交易管理（计划/仿真/信号/调度器）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""示例:
  agiquant trade plan list                        列出交易计划
  agiquant trade plan create --name "测试" --mode simulation --capital 100000
  agiquant trade plan start <plan_id>             启动交易计划
  agiquant trade plan pause <plan_id>             暂停交易计划
  agiquant trade plan status <plan_id>            查看计划状态
  agiquant trade sim start --strategy s_v95_long_rule1_support --symbol rb2501
  agiquant trade sim status <plan_id>             查看仿真状态
  agiquant trade sim results                      查看仿真结果列表
  agiquant trade signal list                      列出待审批信号
  agiquant trade signal approve <signal_id>       审批通过信号
  agiquant trade signal reject <signal_id>        拒绝信号
  agiquant trade scheduler status                 查看调度器状态
        """,
    )
    trade_sub = trade_p.add_subparsers(dest="trade_action", help="交易操作")

    # 计划管理
    plan_p = trade_sub.add_parser("plan", help="交易计划管理")
    plan_sub = plan_p.add_subparsers(dest="plan_action", help="计划操作")

    # 创建计划
    plan_create_p = plan_sub.add_parser("create", help="创建交易计划")
    plan_create_p.add_argument("--name", "-n", required=True, help="计划名称")
    plan_create_p.add_argument("--mode", "-m", choices=["simulation", "live_auto", "live_manual"],
                               default="simulation", help="交易模式")
    plan_create_p.add_argument("--capital", "-c", type=float, default=100000, help="初始资金")
    plan_create_p.add_argument("--strategies", "-s", help="策略ID列表，逗号分隔")
    plan_create_p.add_argument("--user", "-u", default="default", help="用户ID")

    # 列出计划
    plan_list_p = plan_sub.add_parser("list", help="列出交易计划")
    plan_list_p.add_argument("--status", choices=["draft", "active", "paused", "terminated"],
                             help="按状态筛选")
    plan_list_p.add_argument("--user", "-u", default="default", help="用户ID")

    # 计划状态
    plan_status_p = plan_sub.add_parser("status", help="查看计划状态")
    plan_status_p.add_argument("plan_id", help="计划ID")

    # 启动计划
    plan_start_p = plan_sub.add_parser("start", help="启动交易计划")
    plan_start_p.add_argument("plan_id", help="计划ID")

    # 暂停计划
    plan_pause_p = plan_sub.add_parser("pause", help="暂停交易计划")
    plan_pause_p.add_argument("plan_id", help="计划ID")

    # 停止计划
    plan_stop_p = plan_sub.add_parser("stop", help="终止交易计划")
    plan_stop_p.add_argument("plan_id", help="计划ID")

    # 仿真交易
    sim_p = trade_sub.add_parser("sim", help="仿真交易管理")
    sim_sub = sim_p.add_subparsers(dest="sim_action", help="仿真操作")

    # 启动仿真
    sim_start_p = sim_sub.add_parser("start", help="启动仿真交易")
    sim_start_p.add_argument("--strategy", "-st", required=True, help="策略ID")
    sim_start_p.add_argument("--symbol", "-s", required=True, help="品种代码")
    sim_start_p.add_argument("--capital", "-c", type=float, default=100000, help="初始资金")
    sim_start_p.add_argument("--user", "-u", default="default", help="用户ID")

    # 仿真状态
    sim_status_p = sim_sub.add_parser("status", help="查看仿真状态")
    sim_status_p.add_argument("plan_id", help="仿真计划ID")

    # 仿真结果
    sim_results_p = sim_sub.add_parser("results", help="查看仿真结果列表")
    sim_results_p.add_argument("--user", "-u", default="default", help="用户ID")
    sim_results_p.add_argument("-n", "--limit", type=int, default=10, help="显示条数")

    # 仿真净值曲线图
    sim_chart_p = sim_sub.add_parser("chart", help="生成净值曲线图")
    sim_chart_p.add_argument("plan_id", help="交易计划ID")
    sim_chart_p.add_argument("-o", "--output", help="输出文件路径（默认 data/reports/{plan_id}_equity.png）")

    # 信号审批
    signal_p = trade_sub.add_parser("signal", help="交易信号审批（LIVE_MANUAL模式）")
    signal_sub = signal_p.add_subparsers(dest="signal_action", help="信号操作")

    # 列出待审批信号
    signal_sub.add_parser("list", help="列出待审批信号")

    # 审批信号
    signal_approve_p = signal_sub.add_parser("approve", help="审批通过信号")
    signal_approve_p.add_argument("signal_id", help="信号ID")

    # 拒绝信号
    signal_reject_p = signal_sub.add_parser("reject", help="拒绝信号")
    signal_reject_p.add_argument("signal_id", help="信号ID")
    signal_reject_p.add_argument("--reason", "-r", help="拒绝原因")

    # 调度器管理
    scheduler_p = trade_sub.add_parser("scheduler", help="调度器管理")
    scheduler_sub = scheduler_p.add_subparsers(dest="scheduler_action", help="调度器操作")

    # 调度器状态
    scheduler_sub.add_parser("status", help="查看调度器状态")

    # 手动触发
    scheduler_run_p = scheduler_sub.add_parser("run", help="手动触发阶段任务")
    scheduler_run_p.add_argument("phase", choices=["pre_market", "intraday", "post_market"],
                                  help="要触发的阶段")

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
    elif args.command == "data":
        from src.cli.commands.data_update import cmd_data
        cmd_data(args)
    elif args.command == "backtest":
        from src.cli.commands.backtest import cmd_backtest
        cmd_backtest(args)
    elif args.command == "strategy":
        from src.cli.commands.strategy import cmd_strategy
        cmd_strategy(args)
    elif args.command == "position":
        from src.cli.commands.position import cmd_position
        cmd_position(args)
    elif args.command == "order":
        from src.cli.commands.order import cmd_order
        cmd_order(args)
    elif args.command == "risk":
        from src.cli.commands.risk import cmd_risk
        cmd_risk(args)
    elif args.command == "report":
        from src.cli.commands.report import cmd_report
        cmd_report(args)
    elif args.command == "config":
        from src.cli.commands.config import cmd_config
        cmd_config(args)
    elif args.command == "trade":
        from src.cli.commands.trade import cmd_trade
        cmd_trade(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
