#!/bin/bash

# AgiQuant Web 前端服务管理脚本
# 用法: ./sh/web.sh [start|stop|restart|status|logs|build|install]

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 配置
WEB_DIR="/home/liebin/dev/git/agiquant/src/web"
PID_FILE="$HOME/dev/app/run/agiquant-web.pid"
LOG_FILE="$HOME/dev/app/logs/agiquant-web.log"
PORT=3000

# 打印信息
print_info() {
    echo -e "${GREEN}ℹ $1${NC}"
}

print_warn() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

print_error() {
    echo -e "${RED}✖ $1${NC}"
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

# 检查Node.js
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

# 获取进程ID
get_pid() {
    if [ -f "$PID_FILE" ]; then
        local pid=$(cat "$PID_FILE")
        if ps -p "$pid" > /dev/null 2>&1; then
            echo "$pid"
            return 0
        fi
    fi
    # 尝试通过端口查找
    local pid=$(lsof -ti:$PORT 2>/dev/null || ss -tlnp 2>/dev/null | grep ":$PORT" | grep -oP 'pid=\K[0-9]+' | head -1)
    if [ -n "$pid" ]; then
        echo "$pid"
        return 0
    fi
    return 1
}

# 启动服务
start() {
    check_node
    
    if get_pid > /dev/null 2>&1; then
        local pid=$(get_pid)
        print_warn "前端服务已在运行 (PID: $pid)"
        return 0
    fi
    
    cd "$WEB_DIR"
    
    # 检查依赖
    if [ ! -d "node_modules" ]; then
        print_info "正在安装依赖..."
        npm install --registry=https://registry.npmmirror.com
    fi
    
    print_info "启动 AgiQuant Web v5.2.0 ..."
    
    # 创建日志目录
    mkdir -p "$(dirname "$LOG_FILE")"
    mkdir -p "$(dirname "$PID_FILE")"
    
    # 后台启动
    nohup npm run dev > "$LOG_FILE" 2>&1 &
    local pid=$!
    echo "$pid" > "$PID_FILE"
    
    # 等待服务启动
    sleep 3
    
    if get_pid > /dev/null 2>&1; then
        print_success "前端服务启动成功 (PID: $(get_pid))"
        print_info "访问地址: http://localhost:$PORT"
        print_info "日志文件: $LOG_FILE"
    else
        print_error "前端服务启动失败，请查看日志: $LOG_FILE"
        exit 1
    fi
}

# 停止服务
stop() {
    if ! get_pid > /dev/null 2>&1; then
        print_warn "前端服务未运行"
        return 0
    fi
    
    local pid=$(get_pid)
    print_info "停止服务 (PID: $pid) ..."
    
    # 优雅关闭
    kill "$pid" 2>/dev/null || true
    
    # 等待进程结束
    local count=0
    while ps -p "$pid" > /dev/null 2>&1 && [ $count -lt 10 ]; do
        sleep 1
        count=$((count + 1))
    done
    
    # 强制终止
    if ps -p "$pid" > /dev/null 2>&1; then
        print_warn "等待超时，强制终止进程..."
        kill -9 "$pid" 2>/dev/null || true
    fi
    
    # 清理PID文件
    rm -f "$PID_FILE"
    
    print_success "服务已停止"
}

# 重启服务
restart() {
    print_info "重启服务 ..."
    stop
    sleep 1
    start
}

# 查看状态
status() {
    if get_pid > /dev/null 2>&1; then
        local pid=$(get_pid)
        local uptime=$(ps -o etime= -p "$pid" | xargs)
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

# 查看日志
logs() {
    local lines=${1:-50}
    
    if [ ! -f "$LOG_FILE" ]; then
        print_error "日志文件不存在: $LOG_FILE"
        exit 1
    fi
    
    tail -n "$lines" "$LOG_FILE"
}

# 实时跟踪日志
logs_follow() {
    if [ ! -f "$LOG_FILE" ]; then
        print_error "日志文件不存在: $LOG_FILE"
        exit 1
    fi
    
    tail -f "$LOG_FILE"
}

# 构建生产版本
build() {
    check_node
    
    cd "$WEB_DIR"
    
    print_info "构建生产版本..."
    
    # 检查依赖
    if [ ! -d "node_modules" ]; then
        print_info "正在安装依赖..."
        npm install --registry=https://registry.npmmirror.com
    fi
    
    npm run build
    
    if [ $? -eq 0 ]; then
        print_success "构建成功"
        print_info "输出目录: $WEB_DIR/dist"
    else
        print_error "构建失败"
        exit 1
    fi
}

# 安装依赖
install() {
    check_node
    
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

# 显示帮助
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

# 主函数
main() {
    case "${1:-help}" in
        start)
            start
            ;;
        stop)
            stop
            ;;
        restart)
            restart
            ;;
        status)
            status
            ;;
        logs)
            if [ "$2" = "-f" ]; then
                logs_follow
            else
                logs "${2:-50}"
            fi
            ;;
        build)
            build
            ;;
        install)
            install
            ;;
        help|--help|-h)
            show_help
            ;;
        *)
            print_error "未知命令: $1"
            show_help
            exit 1
            ;;
    esac
}

main "$@"
