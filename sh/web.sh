#!/bin/bash
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: sh/web.sh

# AgiQuant Web 前端服务管理脚本
# 用法: ./sh/web.sh [start|stop|restart|status|logs|build|install]

set -e

# ==================== 颜色定义 ====================
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# ==================== 配置 ====================
SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
WEB_DIR="$SCRIPT_DIR/src/web"
PID_FILE="$HOME/dev/app/run/agiquant-web.pid"
LOG_FILE="$HOME/dev/app/logs/agiquant-web.log"
PORT=3000

# ==================== 打印函数 ====================
print_info() { echo -e "${GREEN}ℹ${NC} $1"; }
print_warn() { echo -e "${YELLOW}⚠${NC} $1"; }
print_error() { echo -e "${RED}✖${NC} $1"; }
print_success() { echo -e "${GREEN}✓${NC} $1"; }

# ==================== 工具函数 ====================

check_node() {
    if ! command -v node &> /dev/null; then
        print_error "未找到 Node.js，请先安装 Node.js >= 16.0.0"
        exit 1
    fi

    NODE_VERSION=$(node -v | cut -d'v' -f2 | cut -d'.' -f1)
    if [ "$NODE_VERSION" -lt 16 ]; then
        print_error "Node.js 版本过低，需要 >= 16.0.0，当前版本: $(node -v)"
        exit 1
    fi
}

get_pid() {
    # 1. 从 PID 文件读取
    if [ -f "$PID_FILE" ]; then
        local pid=$(cat "$PID_FILE")
        if ps -p "$pid" > /dev/null 2>&1; then
            echo "$pid"
            return 0
        fi
    fi

    # 2. 通过端口查找（使用 lsof）
    if command -v lsof &> /dev/null; then
        local pid=$(lsof -ti:$PORT 2>/dev/null)
        if [ -n "$pid" ]; then
            echo "$pid"
            return 0
        fi
    fi

    # 3. 通过端口查找（使用 netstat）
    if command -v netstat &> /dev/null; then
        local pid=$(netstat -tlnp 2>/dev/null | grep ":$PORT" | awk '{print $7}' | cut -d'/' -f1)
        if [ -n "$pid" ]; then
            echo "$pid"
            return 0
        fi
    fi

    return 1
}

# ==================== 命令实现 ====================

cmd_start() {
    check_node

    if get_pid > /dev/null 2>&1; then
        local pid=$(get_pid)
        print_warn "前端服务已在运行 (PID: $pid)"
        return 0
    fi

    if [ ! -d "$WEB_DIR" ]; then
        print_error "Web 目录不存在: $WEB_DIR"
        exit 1
    fi

    cd "$WEB_DIR"

    if [ ! -d "node_modules" ]; then
        print_info "正在安装依赖..."
        npm install --registry=https://registry.npmmirror.com
    fi

    print_info "启动 AgiQuant Web ..."
    mkdir -p "$(dirname "$LOG_FILE")" "$(dirname "$PID_FILE")"

    nohup npm run dev > "$LOG_FILE" 2>&1 &
    local pid=$!
    echo "$pid" > "$PID_FILE"

    sleep 3

    if get_pid > /dev/null 2>&1; then
        local running_pid=$(get_pid)
        print_success "前端服务启动成功 (PID: $running_pid)"
        print_info "访问地址: http://localhost:$PORT"
        print_info "日志文件: $LOG_FILE"
    else
        print_error "前端服务启动失败，请查看日志: $LOG_FILE"
        exit 1
    fi
}

cmd_stop() {
    if ! get_pid > /dev/null 2>&1; then
        print_warn "前端服务未运行"
        return 0
    fi

    local pid=$(get_pid)
    print_info "停止服务 (PID: $pid) ..."

    kill "$pid" 2>/dev/null || true

    local count=0
    while ps -p "$pid" > /dev/null 2>&1 && [ $count -lt 10 ]; do
        sleep 1
        count=$((count + 1))
    done

    if ps -p "$pid" > /dev/null 2>&1; then
        print_warn "等待超时，强制终止进程..."
        kill -9 "$pid" 2>/dev/null || true
    fi

    rm -f "$PID_FILE"
    print_success "服务已停止"
}

cmd_restart() {
    print_info "重启服务 ..."
    cmd_stop
    sleep 1
    cmd_start
}

cmd_status() {
    if get_pid > /dev/null 2>&1; then
        local pid=$(get_pid)
        local uptime=$(ps -o etime= -p "$pid" 2>/dev/null | xargs || echo "未知")
        print_success "前端服务运行中"
        echo "  PID: $pid"
        echo "  端口: $PORT"
        echo "  运行时间: $uptime"
        echo "  访问地址: http://localhost:$PORT"
        echo "  日志文件: $LOG_FILE"
    else
        print_warn "前端服务未运行"
    fi
}

cmd_logs() {
    if [ ! -f "$LOG_FILE" ]; then
        print_error "日志文件不存在: $LOG_FILE"
        exit 1
    fi

    case "$1" in
        -f|--follow)
            tail -f "$LOG_FILE"
            ;;
        -n)
            local lines="${2:-50}"
            tail -n "$lines" "$LOG_FILE"
            ;;
        *)
            local lines="${1:-50}"
            tail -n "$lines" "$LOG_FILE"
            ;;
    esac
}

cmd_build() {
    check_node

    if [ ! -d "$WEB_DIR" ]; then
        print_error "Web 目录不存在: $WEB_DIR"
        exit 1
    fi

    cd "$WEB_DIR"

    if [ ! -d "node_modules" ]; then
        print_info "正在安装依赖..."
        npm install --registry=https://registry.npmmirror.com
    fi

    print_info "构建生产版本..."
    npm run build

    if [ $? -eq 0 ]; then
        print_success "构建成功"
        print_info "输出目录: $WEB_DIR/dist"
    else
        print_error "构建失败"
        exit 1
    fi
}

cmd_install() {
    check_node

    if [ ! -d "$WEB_DIR" ]; then
        print_error "Web 目录不存在: $WEB_DIR"
        exit 1
    fi

    cd "$WEB_DIR"
    print_info "安装依赖..."
    npm install --registry=https://registry.npmmirror.com

    if [ $? -eq 0 ]; then
        print_success "依赖安装成功"
    else
        print_error "依赖安装失败"
        exit 1
    fi
}

show_help() {
    echo "AgiQuant Web 前端服务管理脚本"
    echo ""
    echo "用法: $0 [命令]"
    echo ""
    echo "命令:"
    echo "  start       启动前端服务"
    echo "  stop        停止前端服务"
    echo "  restart     重启前端服务"
    echo "  status      查看服务状态"
    echo "  logs [n]    查看最近n行日志（默认50行）"
    echo "  logs -f     实时跟踪日志"
    echo "  build       构建生产版本"
    echo "  install     安装依赖"
    echo "  help        显示帮助信息"
    echo ""
    echo "示例:"
    echo "  $0 start           # 启动服务"
    echo "  $0 logs 100        # 查看最近100行日志"
    echo "  $0 logs -f         # 实时跟踪日志"
    echo "  $0 build           # 构建生产版本"
}

# ==================== 主入口 ====================
case "${1:-help}" in
    start)   cmd_start ;;
    stop)    cmd_stop ;;
    restart) cmd_restart ;;
    status)  cmd_status ;;
    logs)    shift; cmd_logs "$@" ;;
    build)   cmd_build ;;
    install) cmd_install ;;
    help|--help|-h) show_help ;;
    *) print_error "未知命令: $1"; show_help; exit 1 ;;
esac