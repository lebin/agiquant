#!/bin/bash
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: sh/manage.sh

# AgiQuant 统一服务管理脚本
# 用法: ./sh/manage.sh [start|stop|restart|status|logs|build|install] [backend|frontend|all]

set -e

# ==================== 颜色定义 ====================
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# ==================== 路径配置 ====================
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_SCRIPT="$SCRIPT_DIR/agiquant.sh"
FRONTEND_SCRIPT="$SCRIPT_DIR/web.sh"

# ==================== 打印函数 ====================
print_separator() {
    echo -e "${BLUE}========================================${NC}"
}

print_title() {
    print_separator
    echo -e "${BLUE}  $1${NC}"
    print_separator
}

print_error() {
    echo -e "${RED}✖ $1${NC}"
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

# ==================== 后端命令 ====================
run_backend() {
    local cmd="$1"
    shift
    case "$cmd" in
        start|stop|restart|status|info)
            $BACKEND_SCRIPT "$cmd"
            ;;
        logs)
            $BACKEND_SCRIPT logs "$@"
            ;;
        *)
            $BACKEND_SCRIPT "$cmd" "$@"
            ;;
    esac
}

# ==================== 前端命令 ====================
run_frontend() {
    local cmd="$1"
    shift
    case "$cmd" in
        start|stop|restart|status|build|install)
            $FRONTEND_SCRIPT "$cmd"
            ;;
        logs)
            $FRONTEND_SCRIPT logs "$@"
            ;;
        *)
            $FRONTEND_SCRIPT "$cmd" "$@"
            ;;
    esac
}

# ==================== 帮助信息 ====================
show_help() {
    echo "AgiQuant 统一服务管理脚本"
    echo ""
    echo "用法: $0 [命令] [服务]"
    echo ""
    echo "命令:"
    echo "  start       启动服务"
    echo "  stop        停止服务"
    echo "  restart     重启服务"
    echo "  status      查看服务状态"
    echo "  logs [n]    查看日志（默认50行）"
    echo "  build       构建前端生产版本"
    echo "  install     安装前端依赖"
    echo "  info        查看服务信息"
    echo "  help        显示帮助信息"
    echo ""
    echo "服务:"
    echo "  backend     后端服务"
    echo "  frontend    前端服务"
    echo "  all         所有服务（默认）"
    echo ""
    echo "示例:"
    echo "  $0 start              # 启动所有服务"
    echo "  $0 start backend      # 只启动后端"
    echo "  $0 logs 100 backend   # 查看后端最近100行日志"
    echo "  $0 logs -f frontend   # 实时查看前端日志"
}

# ==================== 主入口 ====================
main() {
    local command="${1:-help}"
    local service="${2:-all}"
    local extra_args="${@:3}"

    case "$command" in
        help|--help|-h)
            show_help
            ;;
        start|stop|restart|status|info)
            case "$service" in
                backend)
                    print_title "后端服务 - $command"
                    run_backend "$command"
                    ;;
                frontend)
                    print_title "前端服务 - $command"
                    run_frontend "$command"
                    ;;
                all)
                    print_title "AgiQuant 系统 - $command"
                    run_backend "$command"
                    echo ""
                    run_frontend "$command"
                    ;;
                *)
                    print_error "未知服务: $service"
                    show_help
                    exit 1
                    ;;
            esac
            ;;
        logs)
            local lines="${2:-50}"
            case "$service" in
                backend)
                    print_title "后端日志"
                    run_backend logs "$lines"
                    ;;
                frontend)
                    print_title "前端日志"
                    run_frontend logs "$lines"
                    ;;
                all)
                    print_title "后端日志"
                    run_backend logs "$lines"
                    echo ""
                    print_title "前端日志"
                    run_frontend logs "$lines"
                    ;;
                *)
                    print_error "未知服务: $service"
                    show_help
                    exit 1
                    ;;
            esac
            ;;
        build)
            case "$service" in
                frontend|all)
                    run_frontend build
                    ;;
                *)
                    print_error "build 命令仅支持前端服务"
                    show_help
                    exit 1
                    ;;
            esac
            ;;
        install)
            case "$service" in
                frontend|all)
                    run_frontend install
                    ;;
                *)
                    print_error "install 命令仅支持前端服务"
                    show_help
                    exit 1
                    ;;
            esac
            ;;
        *)
            print_error "未知命令: $command"
            show_help
            exit 1
            ;;
    esac
}

main "$@"