#!/bin/bash
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# 文件名: agiquant-bt.sh
# 相对路径: sh/agiquant-bt.sh
# 功能: AgiQuant V9.5 策略回测专用脚本

set -e

# ==================== 配置 ====================
APP_NAME="agiquant-bt"
APP_VERSION="5.3.0"
PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"

# ==================== 颜色定义 ====================
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m'

info()  { echo -e "${BLUE}ℹ${NC} $1"; }
success() { echo -e "${GREEN}✓${NC} $1"; }
warn()  { echo -e "${YELLOW}⚠${NC} $1"; }
error() { echo -e "${RED}✗${NC} $1"; }
header() { echo -e "\n${CYAN}${BOLD}━━━ $1 ━━━${NC}\n"; }

# ==================== 环境检查 ====================
check_python() {
    if ! command -v python3 &> /dev/null; then
        error "Python3 未安装"
        return 1
    fi
    local py_version=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
    local py_major=$(python3 -c 'import sys; print(sys.version_info.major)')
    local py_minor=$(python3 -c 'import sys; print(sys.version_info.minor)')

    if [ "$py_major" -lt 3 ] || ([ "$py_major" -eq 3 ] && [ "$py_minor" -lt 10 ]); then
        error "Python 版本过低: $py_version (需要 3.10+)"
        return 1
    fi
    return 0
}

# 激活虚拟环境（如果存在）
activate_venv() {
    if [ -n "$VIRTUAL_ENV" ]; then
        return 0
    fi
    if [ -f "$PROJECT_ROOT/.venv/bin/activate" ]; then
        source "$PROJECT_ROOT/.venv/bin/activate"
    elif [ -f "$PROJECT_ROOT/venv/bin/activate" ]; then
        source "$PROJECT_ROOT/venv/bin/activate"
    fi
}

# ==================== 帮助信息 ====================
show_help() {
    echo -e "${CYAN}${BOLD}AgiQuant V9.5 策略回测工具${NC} ${GREEN}v${APP_VERSION}${NC}"
    echo ""
    echo "用法:"
    echo "  $0 [命令] [选项]"
    echo ""
    echo "命令:"
    echo "  list              列出所有可用V9.5策略"
    echo "  run               执行回测"
    echo "  help              显示此帮助信息"
    echo ""
    echo "回测选项 (run 命令):"
    echo "  -s, --strategy    策略ID (必需)"
    echo "  -y, --symbol      品种代码 (必需)"
    echo "  --start           开始日期 YYYY-MM-DD (必需)"
    echo "  --end             结束日期 YYYY-MM-DD (必需)"
    echo "  -c, --capital     初始资金 (默认: 100000)"
    echo "  -p, --params      策略参数JSON"
    echo "  -f, --format      输出格式: table|json (默认: table)"
    echo ""
    echo "示例:"
    echo "  $0 list"
    echo "  $0 run -s s_v95_long_rule1_support -y rb2501 --start 2025-01-01 --end 2025-12-31"
    echo "  $0 run -s s_v95_short_rule1_resistance -y IF2506 --start 2025-06-01 --end 2025-06-30 -c 500000"
    echo "  $0 run -s s_v95_long_rule2_trend -y jm2509 --start 2025-01-01 --end 2025-12-31 -p '{\"stop_loss_gann_points\": 3}'"
    echo ""
    echo "可用V9.5策略:"
    echo "  做多: s_v95_long_rule1_support, s_v95_long_rule2_trend, s_v95_long_rule3_breakout,"
    echo "        s_v95_long_rule6_runaway, s_v95_long_rule7_halfback, s_v95_long_rule8_double_bottom,"
    echo "        s_v95_long_rule9_exhaustion"
    echo "  做空: s_v95_short_rule1_resistance, s_v95_short_rule2_trend,"
    echo "        s_v95_short_rule6_breakout, s_v95_short_rule10_limit_reversal"
    echo "  辅助: s_v95_volume, s_v95_market_strength"
}

# ==================== 执行回测 ====================
run_backtest() {
    local strategy=""
    local symbol=""
    local start_date=""
    local end_date=""
    local capital=100000
    local params=""
    local format="table"

    # 解析参数
    while [[ $# -gt 0 ]]; do
        case $1 in
            -s|--strategy)
                strategy="$2"
                shift 2
                ;;
            -y|--symbol)
                symbol="$2"
                shift 2
                ;;
            --start)
                start_date="$2"
                shift 2
                ;;
            --end)
                end_date="$2"
                shift 2
                ;;
            -c|--capital)
                capital="$2"
                shift 2
                ;;
            -p|--params)
                params="$2"
                shift 2
                ;;
            -f|--format)
                format="$2"
                shift 2
                ;;
            *)
                error "未知参数: $1"
                show_help
                return 1
                ;;
        esac
    done

    # 参数验证
    if [ -z "$strategy" ]; then
        error "请指定策略ID: -s <STRATEGY_ID>"
        echo "  使用 '$0 list' 查看所有可用策略"
        return 1
    fi
    if [ -z "$symbol" ]; then
        error "请指定品种代码: -y <CODE>"
        return 1
    fi
    if [ -z "$start_date" ] || [ -z "$end_date" ]; then
        error "请指定回测日期范围: --start YYYY-MM-DD --end YYYY-MM-DD"
        return 1
    fi

    # 构建命令
    local cmd="cd $PROJECT_ROOT && python3 -m src.cli.main backtest"
    cmd="$cmd --strategy $strategy"
    cmd="$cmd --symbol $symbol"
    cmd="$cmd --start $start_date"
    cmd="$cmd --end $end_date"
    cmd="$cmd --capital $capital"
    cmd="$cmd --format $format"

    if [ -n "$params" ]; then
        cmd="$cmd --params '$params'"
    fi

    # 执行
    header "执行回测"
    info "策略: $strategy"
    info "品种: $symbol"
    info "日期: $start_date ~ $end_date"
    info "资金: $capital"
    echo ""

    eval $cmd
}

# ==================== 列出策略 ====================
list_strategies() {
    cd "$PROJECT_ROOT"
    activate_venv
    python3 -m src.cli.main backtest --list
}

# ==================== 主入口 ====================
main() {
    # 环境检查
    if ! check_python; then
        exit 1
    fi

    # 激活虚拟环境
    activate_venv

    # 解析命令
    local cmd="${1:-help}"
    shift || true

    case "$cmd" in
        list)
            list_strategies
            ;;
        run)
            run_backtest "$@"
            ;;
        help|--help|-h)
            show_help
            ;;
        *)
            error "未知命令: $cmd"
            show_help
            exit 1
            ;;
    esac
}

main "$@"
