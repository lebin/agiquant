#!/bin/bash

# AgiQuant 统一服务管理脚本
# 用法: ./sh/manage.sh [start|stop|restart|status|logs] [backend|frontend|all]

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 脚本路径
BACKEND_SCRIPT="/home/liebin/dev/git/agiquant/sh/agiquant.sh"
FRONTEND_SCRIPT="/home/liebin/dev/git/agiquant/sh/web.sh"

# 打印分隔线
print_separator() {
    echo -e "${BLUE}========================================${NC}"
}

# 打印标题
print_title() {
    print_separator
    echo -e "${BLUE}  $1${NC}"
    print_separator
}

# 执行后端命令
run_backend() {
    local cmd=$1
    case "$cmd" in
        start)
            $BACKEND_SCRIPT start
            ;;
        stop)
            $BACKEND_SCRIPT stop
            ;;
        restart)
            $BACKEND_SCRIPT restart
            ;;
        status)
            $BACKEND_SCRIPT status
            ;;
        logs)
            $BACKEND_SCRIPT logs ${2:-50}
            ;;
        *)
            $BACKEND_SCRIPT $cmd
            ;;
    esac
}

# 执行前端命令
run_frontend() {
    local cmd=$1
    case "$cmd" in
        start)
            $FRONTEND_SCRIPT start
            ;;
        stop)
            $FRONTEND_SCRIPT stop
            ;;
        restart)
            $FRONTEND_SCRIPT restart
            ;;
        status)
            $FRONTEND_SCRIPT status
            ;;
        logs)
            $FRONTEND_SCRIPT logs ${2:-50}
            ;;
        build)
            $FRONTEND_SCRIPT build
            ;;
        install)
            $FRONTEND_SCRIPT install
            ;;
        *)
            $FRONTEND_SCRIPT $cmd
            ;;
    esac
}

# 显示帮助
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
    echo "  $0 start frontend     # 只启动前端"
    echo "  $0 status all         # 查看所有服务状态"
    echo "  $0 logs 100 backend   # 查看后端最近100行日志"
    echo "  $0 build frontend     # 构建前端"
    echo ""
    echo "快速启动:"
    echo "  $0 start              # 一键启动前后端"
    echo "  $0 stop               # 一键停止前后端"
}

# 主函数
main() {
    local command=${1:-help}
    local service=${2:-all}
    
    case "$command" in
        help|--help|-h)
            show_help
            ;;
        start|stop|restart|status)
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
                    if [ "$command" = "start" ]; then
                        echo ""
                        echo "启动后端服务..."
                        run_backend start
                        echo ""
                        sleep 2
                        echo "启动前端服务..."
                        run_frontend start
                        echo ""
                        print_separator
                        echo -e "${GREEN}✓ 所有服务已启动${NC}"
                        print_separator
                        echo ""
                        echo "访问地址:"
                        echo "  前端: http://localhost:3000"
                        echo "  后端API: http://localhost:8000"
                        echo "  API文档: http://localhost:8000/docs"
                    else
                        run_backend "$command"
                        echo ""
                        run_frontend "$command"
                    fi
                    ;;
                *)
                    echo "错误: 未知服务 '$service'"
                    show_help
                    exit 1
                    ;;
            esac
            ;;
        logs)
            local lines=${3:-50}
            case "$service" in
                backend)
                    run_backend logs "$lines"
                    ;;
                frontend)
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
                    echo "错误: 未知服务 '$service'"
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
                    echo "错误: build命令仅支持前端服务"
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
                    echo "错误: install命令仅支持前端服务"
                    show_help
                    exit 1
                    ;;
            esac
            ;;
        *)
            echo "错误: 未知命令 '$command'"
            show_help
            exit 1
            ;;
    esac
}

main "$@"
