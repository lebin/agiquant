#!/bin/bash
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: sh/agiquant.sh

# AgiQuant 统一服务管理脚本
# 管理 FastAPI + Django Admin 统一服务

set -e

# ==================== 配置 ====================
APP_NAME="agiquant"
APP_VERSION="5.3.0"
PID_DIR="$HOME/dev/app/run"
PID_FILE="$PID_DIR/${APP_NAME}.pid"
LOG_DIR="$HOME/dev/app/logs"
LOG_FILE="$LOG_DIR/trading.log"
HOST="0.0.0.0"
PORT="8000"
PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MAIN_MODULE="src.main:app"

# Django 管理命令
DJANGO_MANAGE="$PROJECT_ROOT/src/admin/manage.py"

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

# ==================== 检查函数 ====================

check_python() {
    if ! command -v python3 &> /dev/null; then
        error "Python3 未安装"
        return 1
    fi
    local py_version=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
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
        "django"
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
        # 其他输出（可能是调试信息）
        success "数据库检查完成"
        return 0
    fi
}

check_django() {
    if ! python3 -c "import django" 2>/dev/null; then
        error "Django 未安装，请执行: pip install django django-simpleui"
        return 1
    fi
    return 0
}

check_django_initialized() {
    info "检查 Django 迁移状态..."
    if [ ! -f "$PROJECT_ROOT/data/trading.db" ]; then
        warn "数据库不存在，请先执行: $0 init-db"
        return 1
    fi

    # 检查 Django 迁移是否已执行（检查 auth_user 表是否存在）
    local table_check
    table_check=$(python3 -c "
import sqlite3
try:
    conn = sqlite3.connect('$PROJECT_ROOT/data/trading.db')
    cursor = conn.cursor()
    cursor.execute(\"SELECT name FROM sqlite_master WHERE type='table' AND name='auth_user'\")
    result = cursor.fetchone()
    conn.close()
    print('OK' if result else 'MISSING')
except Exception as e:
    print(f'ERROR: {e}')
" 2>&1)

    if echo "$table_check" | grep -q "^OK"; then
        success "Django 已初始化"
        return 0
    elif echo "$table_check" | grep -q "^MISSING"; then
        warn "Django 未迁移，请执行: $0 migrate"
        return 1
    else
        warn "Django 检查失败: $table_check"
        return 1
    fi
}

check_django_manage() {
    if [ ! -f "$DJANGO_MANAGE" ]; then
        warn "Django 管理文件不存在: $DJANGO_MANAGE"
        return 1
    fi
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
        check_django || all_ok=1
    fi

    if [ $all_ok -eq 0 ]; then
        check_import || all_ok=1
    fi

    if [ $all_ok -eq 0 ]; then
        check_database || all_ok=1
    fi

    if [ $all_ok -eq 0 ]; then
        check_django_manage || all_ok=1
    fi

    if [ $all_ok -eq 0 ]; then
        check_django_initialized || all_ok=1
    fi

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

cmd_migrate() {
    echo ""
    echo "=========================================="
    echo "  Django 数据库迁移"
    echo "=========================================="
    echo ""

    if ! check_django_manage; then
        return 1
    fi

    cd "$PROJECT_ROOT/src/admin"
    info "执行迁移..."
    python manage.py migrate
    success "迁移完成"
}

cmd_createsuperuser() {
    echo ""
    echo "=========================================="
    echo "  创建 Django 超级管理员"
    echo "=========================================="
    echo ""

    if ! check_django_manage; then
        return 1
    fi

    cd "$PROJECT_ROOT/src/admin"
    info "创建超级管理员..."
    python manage.py createsuperuser
    success "创建完成"
}

cmd_init_db() {
    echo ""
    echo "=========================================="
    echo "  初始化数据库"
    echo "=========================================="
    echo ""

    # 1. FastAPI 表
    info "初始化 FastAPI 表..."
    if [ -f "$PROJECT_ROOT/sh/init_db.py" ]; then
        python3 "$PROJECT_ROOT/sh/init_db.py"
    else
        warn "init_db.py 不存在，跳过"
    fi

    # 2. Django 表
    if check_django_manage; then
        cmd_migrate
    else
        warn "Django 管理文件不存在，跳过迁移"
    fi

    echo ""
    success "数据库初始化完成"
    echo ""
    info "下一步: 创建超级管理员 $0 createsuperuser"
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
        echo "  - Admin 管理后台: http://$HOST:$PORT/admin"
        echo "  - API 文档: http://$HOST:$PORT/docs"
        echo "  - 健康检查: http://$HOST:$PORT/health"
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
        echo "║  Admin:  http://$HOST:$PORT/admin                      ║"
        echo "║  API:    http://$HOST:$PORT/api/v1                    ║"
        echo "║  Docs:   http://$HOST:$PORT/docs                      ║"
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
    echo "║  Admin 路径: /admin"
    echo "║  API 路径:   /api/v1"
    echo "╚═══════════════════════════════════════════════════════════╝"
    echo ""
}

cmd_help() {
    echo "用法: $0 {start|stop|restart|status|logs|info|check|init-db|migrate|createsuperuser|help}"
    echo ""
    echo "服务管理:"
    echo "  start           启动服务（自动执行环境检查）"
    echo "  stop            停止服务"
    echo "  restart         重启服务"
    echo "  status          查看服务状态"
    echo "  logs            查看日志 (-f 实时跟踪, -n 指定行数)"
    echo "  info            查看服务信息"
    echo "  check           执行环境检查（不启动服务）"
    echo ""
    echo "数据库管理:"
    echo "  init-db         初始化数据库（FastAPI + Django）"
    echo "  migrate         执行 Django 迁移"
    echo "  createsuperuser 创建 Django 超级管理员"
    echo ""
    echo "检查项:"
    echo "  - Python 版本"
    echo "  - pip 是否安装"
    echo "  - .env 文件是否存在"
    echo "  - 核心依赖 (fastapi, uvicorn, sqlalchemy, loguru, pydantic, django)"
    echo "  - 项目模块导入"
    echo "  - 数据库连接"
    echo "  - Django 初始化状态"
    echo ""
    echo "示例:"
    echo "  $0 check           # 环境检查"
    echo "  $0 init-db         # 初始化数据库"
    echo "  $0 createsuperuser # 创建管理员账号"
    echo "  $0 start           # 启动服务"
}

# ==================== 主入口 ====================
case "$1" in
    start)           cmd_start ;;
    stop)            cmd_stop ;;
    restart)         cmd_restart ;;
    status)          cmd_status ;;
    logs)            shift; cmd_logs "$@" ;;
    info)            cmd_info ;;
    check)           cmd_check ;;
    init-db)         cmd_init_db ;;
    migrate)         cmd_migrate ;;
    createsuperuser) cmd_createsuperuser ;;
    help|--help|-h)  cmd_help ;;
    *)               cmd_help ;;
esac