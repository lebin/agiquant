#!/bin/bash
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# 文件名: agiquant.sh
# 相对路径: sh/agiquant.sh
# 功能: AgiQuant 量化交易系统统一服务管理脚本，管理 FastAPI + Vue3 SPA 服务

# AgiQuant 统一服务管理脚本
# 管理 FastAPI + Vue3 SPA 服务

set -e

# ==================== 配置 ====================
APP_NAME="agiquant"
APP_VERSION="5.3.0"
PID_DIR="$HOME/dev/app/run"
PID_FILE="$PID_DIR/${APP_NAME}.pid"
FRONTEND_PID_FILE="$PID_DIR/${APP_NAME}_frontend.pid"
LOG_DIR="$HOME/dev/app/logs"
LOG_FILE="$LOG_DIR/trading.log"
FRONTEND_LOG_FILE="$LOG_DIR/frontend.log"
HOST="0.0.0.0"
PORT="8000"
FRONTEND_PORT="5173"
PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MAIN_MODULE="src.main:app"
FRONTEND_DIR="$PROJECT_ROOT/src/web"

# ==================== 颜色定义 ====================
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

is_frontend_running() {
    if [ -f "$FRONTEND_PID_FILE" ]; then
        local pid=$(cat "$FRONTEND_PID_FILE")
        if kill -0 "$pid" 2>/dev/null; then
            return 0
        else
            rm -f "$FRONTEND_PID_FILE"
            return 1
        fi
    fi
    # fallback: check port
    if command -v lsof &> /dev/null; then
        if lsof -ti:"$FRONTEND_PORT" &> /dev/null; then
            return 0
        fi
    fi
    return 1
}

get_frontend_pid() {
    if [ -f "$FRONTEND_PID_FILE" ]; then
        cat "$FRONTEND_PID_FILE"
    elif command -v lsof &> /dev/null; then
        lsof -ti:"$FRONTEND_PORT" 2>/dev/null | head -1
    fi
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

check_port_available() {
    local port=$1
    if command -v lsof &> /dev/null; then
        if lsof -ti:"$port" &> /dev/null; then
            return 1
        fi
    elif command -v netstat &> /dev/null; then
        if netstat -tlnp 2>/dev/null | grep -q ":$port "; then
            return 1
        fi
    fi
    return 0
}

# ==================== 检查函数 ====================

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
    
    info "Python 版本: $py_version"
    return 0
}

check_pip() {
    if ! command -v pip3 &> /dev/null && ! command -v pip &> /dev/null; then
        error "pip 未安装"
        return 1
    fi
    return 0
}

check_dependencies() {
    local missing=()
    local deps=(
        "fastapi"
        "uvicorn"
        "sqlalchemy"
        "loguru"
        "pydantic"
        "pydantic_settings"
        "jwt"
        "requests"
    )

    info "检查核心依赖..."
    for dep in "${deps[@]}"; do
        if ! python3 -c "import $dep" 2>/dev/null; then
            missing+=("$dep")
        fi
    done

    if [ ${#missing[@]} -gt 0 ]; then
        error "缺少依赖: ${missing[*]}"
        info "请执行: pip install -r requirements.txt"
        return 1
    fi

    success "所有核心依赖已安装"
    return 0
}

check_import() {
    info "检查项目模块导入..."
    local error_output
    error_output=$(python3 -c "from src.main import app" 2>&1)
    local exit_code=$?

    if [ $exit_code -ne 0 ]; then
        error "项目模块导入失败"
        echo ""
        echo "=========================================="
        echo "  详细错误信息:"
        echo "=========================================="
        echo "$error_output"
        echo "=========================================="
        echo ""
        echo "常见问题排查:"
        echo "  1. 缺少依赖包 → pip install -r requirements.txt"
        echo "  2. 语法错误 → 检查上述错误信息中的文件"
        echo "  3. 循环导入 → 检查 __init__.py 文件"
        echo "  4. 环境变量 → 检查 .env 文件是否存在"
        echo ""
        return 1
    fi

    success "项目模块导入成功"
    return 0
}

check_env_file() {
    if [ ! -f "$PROJECT_ROOT/.env" ]; then
        warn ".env 文件不存在，请从 .env.example 复制并配置"
        if [ -f "$PROJECT_ROOT/.env.example" ]; then
            info "执行: cp .env.example .env"
        fi
        return 1
    fi

    # 检查关键环境变量
    if ! grep -q "AITRADING_MASTER_KEY" "$PROJECT_ROOT/.env" 2>/dev/null; then
        warn ".env 文件中缺少 AITRADING_MASTER_KEY"
        return 1
    fi

    success ".env 文件存在"
    return 0
}

check_database() {
    info "检查数据库..."
    local error_output
    error_output=$(python3 -c "
import os
os.environ['AITRADING_MASTER_KEY'] = 'check'
try:
    from src.core.storage.database import db_manager
    db_manager.create_tables()
    print('OK')
except Exception as e:
    print(f'ERROR: {e}')
" 2>&1)

    if echo "$error_output" | grep -q "^ERROR"; then
        warn "数据库初始化失败: ${error_output#ERROR: }"
        info "尝试手动初始化: $0 init-db"
        return 1
    elif echo "$error_output" | grep -q "^OK"; then
        success "数据库就绪"
        return 0
    else
        success "数据库检查完成"
        return 0
    fi
}

check_port() {
    info "检查端口 $PORT..."
    if ! check_port_available "$PORT"; then
        warn "端口 $PORT 已被占用"
        local pid=$(lsof -ti:"$PORT" 2>/dev/null || netstat -tlnp 2>/dev/null | grep ":$PORT " | awk '{print $NF}' | cut -d'/' -f1)
        if [ -n "$pid" ]; then
            info "占用进程 PID: $pid"
        fi
        return 1
    fi
    success "端口 $PORT 可用"
    return 0
}

check_vue3_dist() {
    info "检查前端构建..."
    if [ -f "$PROJECT_ROOT/src/web/dist/index.html" ]; then
        local size=$(du -sh "$PROJECT_ROOT/src/web/dist" 2>/dev/null | cut -f1)
        success "Vue3 前端已构建 ($size)"
        return 0
    else
        warn "Vue3 前端未构建，请执行: cd src/web && npm install && npm run build"
        return 1
    fi
}

check_data_sources() {
    info "检查数据源配置..."
    if [ -f "$PROJECT_ROOT/data/config.json" ]; then
        local futures_source=$(python3 -c "import json; print(json.load(open('$PROJECT_ROOT/data/config.json'))['default_data_source']['futures'])" 2>/dev/null)
        local stock_source=$(python3 -c "import json; print(json.load(open('$PROJECT_ROOT/data/config.json'))['default_data_source']['stock'])" 2>/dev/null)
        info "期货数据源: ${futures_source:-未配置}"
        info "股票数据源: ${stock_source:-未配置}"
        success "数据源配置文件存在"
    else
        warn "数据源配置文件不存在: data/config.json"
        return 1
    fi

    # 提示K线数据检查命令
    if [ -d "$PROJECT_ROOT/data/code/d" ]; then
        info "本地K线数据目录存在，使用 'agiquant-cli.sh data --check' 或 '$0 check' 查看状态"
    fi
    return 0
}

check_disk_space() {
    info "检查磁盘空间..."
    local available=$(df -h "$PROJECT_ROOT" 2>/dev/null | tail -1 | awk '{print $4}')
    if [ -n "$available" ]; then
        info "可用磁盘空间: $available"
    fi
    return 0
}

check_directories() {
    info "检查目录结构..."
    local dirs=(
        "$PROJECT_ROOT/data"
        "$PROJECT_ROOT/src/web/dist"
        "$LOG_DIR"
        "$PID_DIR"
    )
    
    for dir in "${dirs[@]}"; do
        if [ ! -d "$dir" ]; then
            warn "目录不存在: $dir"
        fi
    done
    return 0
}

cmd_check() {
    echo ""
    echo "=========================================="
    echo "  环境检查"
    echo "=========================================="
    echo ""

    local all_ok=0

    check_python || all_ok=1
    check_pip || all_ok=1
    check_env_file || all_ok=1

    if [ $all_ok -eq 0 ]; then
        check_dependencies || all_ok=1
    fi

    if [ $all_ok -eq 0 ]; then
        check_import || all_ok=1
    fi

    if [ $all_ok -eq 0 ]; then
        check_database || all_ok=1
    fi

    if [ $all_ok -eq 0 ]; then
        check_port || all_ok=1
    fi

    check_vue3_dist || true
    check_data_sources || true
    check_disk_space || true
    check_directories || true

    echo ""
    echo "=========================================="
    if [ $all_ok -eq 0 ]; then
        success "环境检查通过"
        return 0
    else
        error "环境检查失败，请根据上述提示修复"
        return 1
    fi
}

# ==================== 数据库命令 ====================

cmd_init_db() {
    echo ""
    echo "=========================================="
    echo "  初始化数据库"
    echo "=========================================="
    echo ""

    info "初始化 FastAPI 表..."
    if [ -f "$PROJECT_ROOT/sh/init_db.py" ]; then
        python3 "$PROJECT_ROOT/sh/init_db.py"
    else
        warn "init_db.py 不存在，跳过"
    fi

    # 初始化用户表
    info "初始化用户认证表..."
    python3 -c "
import os, sys
os.environ['AITRADING_MASTER_KEY'] = 'init'
sys.path.insert(0, '$PROJECT_ROOT')
from src.auth.service import auth_service
print('用户表初始化完成')
" 2>/dev/null || warn "用户表初始化跳过"

    echo ""
    success "数据库初始化完成"
}

cmd_create_user() {
    echo ""
    echo "=========================================="
    echo "  创建管理员用户"
    echo "=========================================="
    echo ""

    python3 -c "
import os, sys
os.environ['AITRADING_MASTER_KEY'] = 'create_user'
sys.path.insert(0, '$PROJECT_ROOT')
from src.auth.service import auth_service

username = input('用户名: ')
password = input('密码: ')
email = input('邮箱 (可选): ') or ''

existing = auth_service.get_user_by_username(username)
if existing:
    print(f'用户 {username} 已存在')
else:
    user = auth_service.create_user(username, password, email, is_superuser=True)
    print(f'用户 {username} 创建成功')
"
}

# ==================== 服务命令 ====================

cmd_start() {
    echo ""
    echo "=========================================="
    echo "  启动 AgiQuant v$APP_VERSION"
    echo "=========================================="
    echo ""

    if is_running; then
        warn "服务已在运行中 (PID: $(cat "$PID_FILE"))"
        return 0
    fi

    # 执行环境检查
    if ! cmd_check; then
        error "环境检查失败，启动中止"
        return 1
    fi

    # 检查数据库
    if [ ! -f "$PROJECT_ROOT/data/trading.db" ]; then
        warn "数据库不存在，自动初始化..."
        cmd_init_db
    fi

    # 创建目录
    mkdir -p "$PID_DIR" "$LOG_DIR"

    # 启动服务
    cd "$PROJECT_ROOT"
    info "启动服务 (日志: $LOG_FILE) ..."

    nohup python3 -m uvicorn "$MAIN_MODULE" --host "$HOST" --port "$PORT" \
        > "$LOG_FILE" 2>&1 &

    local pid=$!
    echo $pid > "$PID_FILE"

    sleep 3

    if is_running; then
        success "服务启动成功 (PID: $pid)"
        echo ""
        info "访问地址:"
        echo "  - 管理后台: http://$HOST:$PORT"
        echo "  - API 文档: http://$HOST:$PORT/docs"
        echo "  - 健康检查: http://$HOST:$PORT/health"
        echo ""
        info "默认账号: admin / admin123"
        echo ""
        info "日志文件: $LOG_FILE"
        info "查看实时日志: $0 logs -f"
        info "查看状态: $0 status"
    else
        error "服务启动失败"
        echo ""
        echo "最近的错误日志:"
        echo "=========================================="
        tail -30 "$LOG_FILE" 2>/dev/null || echo "日志文件不存在"
        echo "=========================================="
        echo ""
        info "完整日志: $LOG_FILE"
        info "执行环境检查: $0 check"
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

# ==================== 前端服务命令 ====================

cmd_frontend_start() {
    echo ""
    echo "=========================================="
    echo "  启动前端开发服务器 (Vue3 + Vite)"
    echo "=========================================="
    echo ""

    if is_frontend_running; then
        warn "前端服务已在运行中 (PID: $(get_frontend_pid))"
        return 0
    fi

    if [ ! -d "$FRONTEND_DIR" ]; then
        error "前端目录不存在: $FRONTEND_DIR"
        return 1
    fi

    if [ ! -f "$FRONTEND_DIR/package.json" ]; then
        error "package.json 不存在，请先执行: cd $FRONTEND_DIR && npm install"
        return 1
    fi

    if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
        warn "node_modules 不存在，自动安装依赖..."
        cd "$FRONTEND_DIR"
        npm install --silent || { error "npm install 失败"; return 1; }
    fi

    mkdir -p "$PID_DIR" "$LOG_DIR"

    cd "$FRONTEND_DIR"
    info "启动前端服务 (日志: $FRONTEND_LOG_FILE) ..."

    nohup npx vite --host "$HOST" --port "$FRONTEND_PORT" \
        > "$FRONTEND_LOG_FILE" 2>&1 &

    local pid=$!
    echo $pid > "$FRONTEND_PID_FILE"

    sleep 3

    if is_frontend_running; then
        success "前端服务启动成功 (PID: $pid, 端口: $FRONTEND_PORT)"
        echo ""
        info "访问地址: http://$HOST:$FRONTEND_PORT"
    else
        error "前端服务启动失败"
        echo ""
        echo "最近的错误日志:"
        echo "=========================================="
        tail -20 "$FRONTEND_LOG_FILE" 2>/dev/null || echo "日志文件不存在"
        echo "=========================================="
        rm -f "$FRONTEND_PID_FILE"
        return 1
    fi
}

cmd_frontend_stop() {
    if ! is_frontend_running; then
        warn "前端服务未运行"
        return 0
    fi

    local pid=$(get_frontend_pid)
    info "停止前端服务 (PID: $pid) ..."

    kill "$pid" 2>/dev/null

    local count=0
    while kill -0 "$pid" 2>/dev/null && [ $count -lt 10 ]; do
        sleep 1
        count=$((count + 1))
    done

    if kill -0 "$pid" 2>/dev/null; then
        warn "进程未响应，强制终止 ..."
        kill -9 "$pid" 2>/dev/null
    fi

    # 清理 node 子进程
    local child_pids=$(lsof -ti:"$FRONTEND_PORT" 2>/dev/null)
    if [ -n "$child_pids" ]; then
        kill -9 $child_pids 2>/dev/null
    fi

    rm -f "$FRONTEND_PID_FILE"
    success "前端服务已停止"
}

cmd_frontend_restart() {
    info "重启前端服务 ..."
    cmd_frontend_stop
    sleep 2
    cmd_frontend_start
}

cmd_frontend_status() {
    if is_frontend_running; then
        local pid=$(get_frontend_pid)
        success "前端服务运行中 (PID: $pid, 端口: $FRONTEND_PORT)"
    else
        warn "前端服务已停止"
    fi
}

# ==================== 前端构建命令 ====================

cmd_build() {
    echo ""
    echo "=========================================="
    echo "  构建前端 (Vue3 + Vite)"
    echo "=========================================="
    echo ""

    # 1. 检查 Node.js
    if ! command -v node &> /dev/null; then
        error "Node.js 未安装，请先安装 Node.js 18+"
        return 1
    fi
    local node_ver=$(node -v)
    info "Node.js 版本: $node_ver"

    if ! command -v npm &> /dev/null; then
        error "npm 未安装"
        return 1
    fi
    local npm_ver=$(npm -v)
    info "npm 版本: $npm_ver"

    # 2. 检查前端目录
    if [ ! -d "$FRONTEND_DIR" ]; then
        error "前端目录不存在: $FRONTEND_DIR"
        return 1
    fi

    if [ ! -f "$FRONTEND_DIR/package.json" ]; then
        error "package.json 不存在: $FRONTEND_DIR/package.json"
        return 1
    fi

    # 3. 安装依赖（如需要）
    cd "$FRONTEND_DIR"

    if [ ! -d "node_modules" ]; then
        info "安装前端依赖..."
        npm install || { error "npm install 失败"; return 1; }
        success "依赖安装完成"
    else
        info "node_modules 已存在，跳过安装"
        info "如需重新安装，请手动执行: cd $FRONTEND_DIR && rm -rf node_modules && npm install"
    fi

    # 4. 构建
    info "开始构建..."
    local start_time=$(date +%s)

    npm run build 2>&1
    local exit_code=$?

    local end_time=$(date +%s)
    local duration=$((end_time - start_time))

    if [ $exit_code -ne 0 ]; then
        echo ""
        error "前端构建失败 (退出码: $exit_code, 耗时: ${duration}s)"
        return 1
    fi

    # 5. 验证产物
    if [ -f "dist/index.html" ]; then
        local dist_size=$(du -sh dist 2>/dev/null | cut -f1)
        success "前端构建成功 (产物: dist/, 大小: $dist_size, 耗时: ${duration}s)"
    else
        error "构建产物 dist/index.html 不存在"
        return 1
    fi

    cd "$PROJECT_ROOT"
}

# ==================== 开发模式命令 ====================

cmd_dev() {
    echo ""
    echo "=========================================="
    echo "  启动开发模式 (后端 + 前端)"
    echo "=========================================="
    echo ""

    # 启动后端（不阻塞，不使用 set -e 的环境检查）
    info "启动后端服务..."
    cmd_start

    echo ""

    # 启动前端
    info "启动前端服务..."
    cmd_frontend_start

    echo ""
    echo "=========================================="
    echo "  开发模式已启动"
    echo "=========================================="
    echo ""
    info "后端:     http://$HOST:$PORT"
    info "前端:     http://$HOST:$FRONTEND_PORT"
    info "API 文档: http://$HOST:$PORT/docs"
    echo ""
    info "停止所有服务: $0 dev-stop"
    info "查看状态:     $0 dev-status"
    echo ""
}

cmd_dev_stop() {
    echo ""
    echo "=========================================="
    echo "  停止开发模式 (后端 + 前端)"
    echo "=========================================="
    echo ""

    cmd_frontend_stop
    cmd_stop

    echo ""
    success "所有服务已停止"
}

cmd_dev_restart() {
    cmd_dev_stop
    sleep 2
    cmd_dev
}

cmd_dev_status() {
    echo ""
    echo "╔═══════════════════════════════════════════════════════════╗"
    echo "║                   开发模式 服务状态                       ║"
    echo "╠═══════════════════════════════════════════════════════════╣"

    # 后端状态
    if is_running; then
        local pid=$(cat "$PID_FILE")
        local uptime=$(get_uptime "$pid")
        echo "║  后端:    ${GREEN}运行中 ✅${NC}  (PID: $pid, 端口: $PORT)"
    else
        echo "║  后端:    ${RED}已停止 ❌${NC}"
    fi

    # 前端状态
    if is_frontend_running; then
        local fpid=$(get_frontend_pid)
        echo "║  前端:    ${GREEN}运行中 ✅${NC}  (PID: $fpid, 端口: $FRONTEND_PORT)"
    else
        echo "║  前端:    ${RED}已停止 ❌${NC}"
    fi

    echo "╚═══════════════════════════════════════════════════════════╝"
    echo ""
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
        echo "╠═══════════════════════════════════════════════════════════╣"
        echo "║  访问地址:                                              ║"
        echo "║  管理后台: http://$HOST:$PORT                          ║"
        echo "║  API 文档: http://$HOST:$PORT/docs                     ║"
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
    echo "║  前端:       Vue3 + Element Plus"
    echo "║  后端:       FastAPI + SQLAlchemy"
    echo "║  认证:       JWT Token"
    echo "║  数据源:     TqSdk(期货) / TickFlow(股票)"
    echo "╚═══════════════════════════════════════════════════════════╝"
    echo ""
}

cmd_help() {
    echo "用法: $0 {start|stop|restart|status|logs|info|check|init-db|create-user|help}"
    echo "       $0 {frontend-start|frontend-stop|frontend-restart|frontend-status|build}"
    echo "       $0 {dev|dev-stop|dev-restart|dev-status}"
    echo ""
    echo "后端服务管理:"
    echo "  start           启动后端服务（自动执行环境检查）"
    echo "  stop            停止后端服务"
    echo "  restart         重启后端服务"
    echo "  status          查看后端服务状态"
    echo "  logs            查看日志 (-f 实时跟踪, -n 指定行数)"
    echo "  info            查看服务信息"
    echo "  check           执行环境检查（不启动服务）"
    echo ""
    echo "前端服务管理:"
    echo "  frontend-start     启动前端开发服务器 (Vite HMR)"
    echo "  frontend-stop      停止前端开发服务器"
    echo "  frontend-restart   重启前端开发服务器"
    echo "  frontend-status    查看前端服务状态"
    echo "  build              构建前端生产产物 (npm install + npm run build)"
    echo ""
    echo "开发模式 (同时启动前后端):"
    echo "  dev                启动开发模式 (后端 + 前端)"
    echo "  dev-stop           停止所有开发服务"
    echo "  dev-restart        重启所有开发服务"
    echo "  dev-status         查看开发模式状态"
    echo ""
    echo "数据库管理:"
    echo "  init-db         初始化数据库（含用户认证表）"
    echo "  create-user     创建管理员用户"
    echo ""
    echo "检查项:"
    echo "  - Python 版本 (3.10+)"
    echo "  - pip 是否安装"
    echo "  - .env 文件配置"
    echo "  - 核心依赖包"
    echo "  - 项目模块导入"
    echo "  - 数据库连接"
    echo "  - 端口可用性"
    echo "  - Vue3 前端构建"
    echo "  - 数据源配置"
    echo "  - 磁盘空间"
    echo ""
    echo "示例:"
    echo "  $0 check            # 环境检查"
    echo "  $0 init-db          # 初始化数据库"
    echo "  $0 create-user      # 创建管理员用户"
    echo "  $0 dev              # 启动开发模式"
    echo "  $0 dev-status       # 查看开发模式状态"
    echo "  $0 build            # 构建前端生产产物"
}

# ==================== 主入口 ====================
case "$1" in
    start)             cmd_start ;;
    stop)              cmd_stop ;;
    restart)           cmd_restart ;;
    status)            cmd_status ;;
    logs)              shift; cmd_logs "$@" ;;
    info)              cmd_info ;;
    check)             cmd_check ;;
    init-db)           cmd_init_db ;;
    create-user)       cmd_create_user ;;
    frontend-start)    cmd_frontend_start ;;
    frontend-stop)     cmd_frontend_stop ;;
    frontend-restart)  cmd_frontend_restart ;;
    frontend-status)   cmd_frontend_status ;;
    build)             cmd_build ;;
    dev)               cmd_dev ;;
    dev-stop)          cmd_dev_stop ;;
    dev-restart)       cmd_dev_restart ;;
    dev-status)        cmd_dev_status ;;
    help|--help|-h)    cmd_help ;;
    *)                 cmd_help ;;
esac
