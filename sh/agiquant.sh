#!/bin/bash
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: sh/agiquant.sh
#
# AgiQuant 统一服务管理脚本
# 用法: ./sh/agiquant.sh {start|stop|restart|status|logs|info}

set -e

# ==================== 配置 ====================
APP_NAME="agiquant"
APP_VERSION="5.2.0"
PID_DIR="$HOME/dev/app/run"
PID_FILE="$PID_DIR/${APP_NAME}.pid"
LOG_DIR="$HOME/dev/app/logs"
LOG_FILE="$LOG_DIR/trading.log"
HOST="0.0.0.0"
PORT="8000"
PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MAIN_MODULE="src.main:app"

# ==================== 颜色输出 ====================
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

info() { echo -e "${BLUE}ℹ${NC} $1"; }
success() { echo -e "${GREEN}✓${NC} $1"; }
warn() { echo -e "${YELLOW}⚠${NC} $1"; }
error() { echo -e "${RED}✗${NC} $1"; }

# ==================== 工具函数 ====================

is_running() {
    if [ -f "$PID_FILE" ]; then
        local pid=$(cat "$PID_FILE")
        if kill -0 "$pid" 2>/dev/null; then
            return 0
        else
            rm -f "$PID_FILE"
            return 1
        fi
    fi
    return 1
}

get_uptime() {
    local pid=$1
    local start_time=$(ps -p "$pid" -o lstart= 2>/dev/null)
    if [ -n "$start_time" ]; then
        local start_epoch=$(date -d "$start_time" +%s 2>/dev/null)
        local now_epoch=$(date +%s)
        local diff=$((now_epoch - start_epoch))
        local hours=$((diff / 3600))
        local minutes=$(((diff % 3600) / 60))
        local seconds=$((diff % 60))
        echo "${hours}h ${minutes}m ${seconds}s"
    else
        echo "未知"
    fi
}

check_import() {
    cd "$PROJECT_ROOT"
    if ! python3 -c "from src.main import app" 2>/dev/null; then
        error "项目模块导入失败，请检查依赖安装"
        python3 -c "from src.main import app" 2>&1 || true
        return 1
    fi
    return 0
}

# ==================== 命令实现 ====================

cmd_start() {
    if is_running; then
        warn "服务已在运行中 (PID: $(cat "$PID_FILE"))"
        return 0
    fi

    info "启动 AgiQuant v$APP_VERSION ..."

    mkdir -p "$PID_DIR"
    mkdir -p "$LOG_DIR"

    if [ -d "$PROJECT_ROOT/venv" ]; then
        source "$PROJECT_ROOT/venv/bin/activate"
    elif [ -d "$PROJECT_ROOT/.venv" ]; then
        source "$PROJECT_ROOT/.venv/bin/activate"
    else
        warn "未找到虚拟环境，使用系统 Python"
    fi

    if ! command -v python3 &> /dev/null; then
        error "未找到 Python3"
        return 1
    fi

    if ! python3 -c "import uvicorn" 2>/dev/null; then
        error "未安装 uvicorn，请执行: pip install uvicorn"
        return 1
    fi

    if ! check_import; then
        return 1
    fi

    # ★ 自动初始化数据库
    info "检查数据库..."
    if ! python3 -c "from src.core.storage.database import db_manager; db_manager.create_tables()" 2>/dev/null; then
        warn "数据库表创建失败，尝试使用 init_db.py..."
        python3 sh/init_db.py 2>/dev/null || warn "数据库初始化跳过"
    else
        info "数据库就绪"
    fi

    cd "$PROJECT_ROOT"
    nohup python3 -m uvicorn "$MAIN_MODULE" --host "$HOST" --port "$PORT" \
        > "$LOG_FILE" 2>&1 &

    local pid=$!
    echo $pid > "$PID_FILE"

    sleep 2

    if is_running; then
        success "服务启动成功 (PID: $pid)"
        info "访问地址: http://$HOST:$PORT"
        info "日志文件: $LOG_FILE"
    else
        error "服务启动失败，请检查日志: $LOG_FILE"
        rm -f "$PID_FILE"
        return 1
    fi
}

cmd_stop() {
    if ! is_running; then
        warn "服务未运行"
        return 0
    fi

    local pid=$(cat "$PID_FILE")
    info "停止服务 (PID: $pid) ..."

    kill "$pid" 2>/dev/null

    local count=0
    while kill -0 "$pid" 2>/dev/null && [ $count -lt 30 ]; do
        sleep 1
        count=$((count + 1))
    done

    if kill -0 "$pid" 2>/dev/null; then
        warn "进程未响应，强制终止 ..."
        kill -9 "$pid" 2>/dev/null
    fi

    rm -f "$PID_FILE"
    success "服务已停止"
}

cmd_restart() {
    info "重启服务 ..."
    cmd_stop
    sleep 2
    cmd_start
}

cmd_status() {
    echo ""
    echo "╔═══════════════════════════════════════════════════════════╗"
    echo "║                   AgiQuant 服务状态                      ║"
    echo "╠═══════════════════════════════════════════════════════════╣"

    if is_running; then
        local pid=$(cat "$PID_FILE")
        local uptime=$(get_uptime "$pid")
        echo "║  状态:    ${GREEN}运行中 ✅${NC}"
        echo "║  PID:     $pid"
        echo "║  端口:    $PORT"
        echo "║  运行时间: $uptime"
        echo "║  日志文件: $LOG_FILE"
    else
        echo "║  状态:    ${RED}已停止 ❌${NC}"
    fi
    echo "╚═══════════════════════════════════════════════════════════╝"
    echo ""
}

cmd_logs() {
    if [ ! -f "$LOG_FILE" ]; then
        warn "日志文件不存在: $LOG_FILE"
        return 1
    fi

    if [ "$1" = "-f" ] || [ "$1" = "--follow" ]; then
        tail -f "$LOG_FILE"
    elif [ "$1" = "-n" ] && [ -n "$2" ]; then
        tail -n "$2" "$LOG_FILE"
    else
        tail -50 "$LOG_FILE"
    fi
}

cmd_info() {
    echo ""
    echo "╔═══════════════════════════════════════════════════════════╗"
    echo "║                   AgiQuant 服务信息                      ║"
    echo "╠═══════════════════════════════════════════════════════════╣"
    echo "║  版本:     $APP_VERSION"
    echo "║  项目根目录: $PROJECT_ROOT"
    echo "║  日志目录:   $LOG_DIR"
    echo "║  PID 文件:   $PID_FILE"
    echo "║  监听地址:   $HOST:$PORT"
    echo "╚═══════════════════════════════════════════════════════════╝"
    echo ""
}

usage() {
    echo "用法: $0 {start|stop|restart|status|logs|info}"
    echo ""
    echo "命令:"
    echo "  start       启动服务"
    echo "  stop        停止服务"
    echo "  restart     重启服务"
    echo "  status      查看服务状态"
    echo "  logs        查看日志 (-f 实时跟踪, -n 指定行数)"
    echo "  info        查看服务信息"
    echo ""
    echo "示例:"
    echo "  $0 start"
    echo "  $0 logs -f"
    echo "  $0 logs -n 100"
}

# ==================== 主入口 ====================
case "$1" in
    start)   cmd_start ;;
    stop)    cmd_stop ;;
    restart) cmd_restart ;;
    status)  cmd_status ;;
    logs)    shift; cmd_logs "$@" ;;
    info)    cmd_info ;;
    *)       usage ;;
esac